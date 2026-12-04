#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge a trained LoRA adapter into the base model.")
    parser.add_argument("--model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--adapter", type=Path, default=Path("artifacts/qwen3-local-lora"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/qwen3-merged"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer

        base = AutoModelForCausalLM.from_pretrained(
            args.model, torch_dtype=torch.float32, low_cpu_mem_usage=True,
            local_files_only=args.offline
        )
        tuned = PeftModel.from_pretrained(base, str(args.adapter), is_trainable=False)
        merged = tuned.merge_and_unload(safe_merge=True)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(args.output_dir, safe_serialization=True, max_shard_size="2GB")
        AutoTokenizer.from_pretrained(
            args.model, use_fast=True, local_files_only=args.offline
        ).save_pretrained(args.output_dir)
        print(f"Merged model saved to {args.output_dir}")
        return 0
    except Exception as exc:
        print(f"MERGE_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
