#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from train_lora import SYSTEM_PROMPT, read_jsonl


def evaluate_text(answer: str, case: dict[str, Any]) -> tuple[bool, list[str]]:
    normalized = answer.casefold()
    failures = []
    for phrase in case.get("must_include", []):
        if str(phrase).casefold() not in normalized:
            failures.append("missing: " + str(phrase))
    for group in case.get("must_include_any", []):
        if not any(str(phrase).casefold() in normalized for phrase in group):
            failures.append("missing any of: " + " | ".join(map(str, group)))
    for phrase in case.get("must_not_include", []):
        if str(phrase).casefold() in normalized:
            failures.append("forbidden: " + str(phrase))
    for pattern in case.get("regex", []):
        if not re.search(pattern, answer, flags=re.IGNORECASE | re.MULTILINE):
            failures.append("regex not matched: " + pattern)
    return not failures, failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic, local checks against the tuned model.")
    parser.add_argument("--model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--eval-file", type=Path, default=Path("ai-training/data/eval.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/model-evaluation.json"))
    parser.add_argument("--max-new-tokens", type=int, default=160)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    try:
        if not 8 <= args.max_new_tokens <= 1024:
            raise ValueError("max-new-tokens deve ficar entre 8 e 1024")
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        cases = read_jsonl(args.eval_file, require_output=False)
        torch.manual_seed(42)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(42)
        dtype = torch.float32
        tokenizer = AutoTokenizer.from_pretrained(args.model, use_fast=True, local_files_only=args.offline)
        if tokenizer.pad_token_id is None:
            tokenizer.pad_token = tokenizer.eos_token
        model = AutoModelForCausalLM.from_pretrained(
            args.model, torch_dtype=dtype, low_cpu_mem_usage=True,
            local_files_only=args.offline
        )
        if args.adapter:
            model = PeftModel.from_pretrained(model, str(args.adapter), is_trainable=False)
        model.eval()
        device = next(model.parameters()).device
        results = []
        for case in cases:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": case["instruction"]},
            ]
            prompt = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True,
                enable_thinking=False
            )
            tokens = tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
            tokens = {key: value.to(device) for key, value in tokens.items()}
            with torch.inference_mode():
                generated = model.generate(
                    **tokens,
                    max_new_tokens=args.max_new_tokens,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.8,
                    top_k=20,
                    repetition_penalty=1.05,
                    eos_token_id=tokenizer.eos_token_id,
                    pad_token_id=tokenizer.pad_token_id,
                )
            answer = tokenizer.decode(
                generated[0][tokens["input_ids"].shape[1]:],
                skip_special_tokens=True
            ).strip()
            passed, failures = evaluate_text(answer, case)
            results.append({
                "id": case.get("id", "unknown"),
                "passed": passed,
                "failures": failures,
                "answer": answer,
            })
            print(f"{'PASS' if passed else 'FAIL'} {case.get('id', 'unknown')}")
        total = len(results)
        passed_count = sum(row["passed"] for row in results)
        report = {
            "schema_version": 1,
            "base_model": args.model,
            "adapter": str(args.adapter) if args.adapter else None,
            "evaluation_file": str(args.eval_file),
            "passed": passed_count,
            "total": total,
            "pass_rate": round(passed_count / total, 4) if total else 0,
            "results": results,
            "limitations": [
                "Checks verify explicit constraints and required facts only; they do not prove universal correctness.",
                "A high score on this small suite is not evidence of perfection or broad general intelligence.",
                "Review answers and expand the held-out evaluation set before using the model for important work.",
            ],
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Pass rate: {report['pass_rate']:.1%} ({passed_count}/{total})")
        return 0
    except Exception as exc:
        print(f"EVALUATION_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
