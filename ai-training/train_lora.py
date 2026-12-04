#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

SYSTEM_PROMPT = (
    "Você é um assistente útil, preciso e honesto. Siga todas as restrições explícitas. "
    "Confira cálculos e código antes de responder. Não invente fatos, resultados ou fontes. "
    "Quando faltarem dados, declare a incerteza e explique o que pode ser verificado."
)


def read_jsonl(path: Path, require_output: bool = True) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: JSON inválido: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: cada linha deve ser um objeto JSON")
            if not isinstance(row.get("instruction"), str) or not row["instruction"].strip():
                raise ValueError(f"{path}:{line_number}: campo instruction vazio")
            if require_output and (not isinstance(row.get("output"), str) or not row["output"].strip()):
                raise ValueError(f"{path}:{line_number}: campo output vazio")
            rows.append(row)
    if not rows:
        raise ValueError(f"Nenhum exemplo válido em {path}")
    return rows


class InstructionDataset:
    def __init__(self, rows: list[dict[str, Any]], tokenizer: Any, max_length: int):
        self.items = []
        for row in rows:
            user_content = row["instruction"].strip()
            additional = row.get("input")
            if isinstance(additional, str) and additional.strip():
                user_content += "\n\nContexto:\n" + additional.strip()
            prompt_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ]
            full_messages = prompt_messages + [
                {"role": "assistant", "content": row["output"].strip()}
            ]
            prompt_text = tokenizer.apply_chat_template(
                prompt_messages, tokenize=False, add_generation_prompt=True,
                enable_thinking=False
            )
            full_text = tokenizer.apply_chat_template(
                full_messages, tokenize=False, add_generation_prompt=False,
                enable_thinking=False
            )
            prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
            encoded = tokenizer(
                full_text, add_special_tokens=False,
                truncation=True, max_length=max_length
            )
            input_ids = encoded["input_ids"]
            supervised_from = min(len(prompt_ids), max(0, len(input_ids) - 1))
            labels = list(input_ids)
            labels[:supervised_from] = [-100] * supervised_from
            if not any(token != -100 for token in labels):
                continue
            self.items.append({
                "input_ids": input_ids,
                "attention_mask": encoded["attention_mask"],
                "labels": labels,
            })
        if not self.items:
            raise ValueError("Todos os exemplos ficaram sem tokens de resposta após a tokenização")

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, index: int) -> dict[str, Any]:
        return self.items[index]


class CausalCollator:
    def __init__(self, pad_token_id: int):
        self.pad_token_id = pad_token_id

    def __call__(self, features: list[dict[str, Any]]) -> dict[str, Any]:
        import torch

        max_length = max(len(row["input_ids"]) for row in features)
        max_length = ((max_length + 7) // 8) * 8
        input_ids, attention_masks, labels = [], [], []
        for row in features:
            padding = max_length - len(row["input_ids"])
            input_ids.append(row["input_ids"] + [self.pad_token_id] * padding)
            attention_masks.append(row["attention_mask"] + [0] * padding)
            labels.append(row["labels"] + [-100] * padding)
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(attention_masks, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune a local-capable model with LoRA adapters.")
    parser.add_argument("--model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--train-file", type=Path, default=Path("ai-training/data/train.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/qwen3-local-lora"))
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--learning-rate", type=float, default=1.0e-4)
    parser.add_argument("--rank", type=int, default=8)
    parser.add_argument("--alpha", type=int, default=16)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--max-seq-length", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=4)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--offline", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        if args.epochs <= 0 or args.learning_rate <= 0:
            raise ValueError("epochs e learning-rate precisam ser positivos")
        if not 1 <= args.rank <= 128 or args.alpha <= 0:
            raise ValueError("rank deve estar entre 1 e 128 e alpha deve ser positivo")
        if not 128 <= args.max_seq_length <= 8192:
            raise ValueError("max-seq-length deve estar entre 128 e 8192")
        if not 1 <= args.batch_size <= 8 or not 1 <= args.gradient_accumulation <= 64:
            raise ValueError("batch-size ou gradient-accumulation fora dos limites")
        rows = read_jsonl(args.train_file)
        import torch
        from peft import LoraConfig, TaskType, get_peft_model
        from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

        torch.set_num_threads(max(1, min(args.cpu_threads, 8)))
        torch.manual_seed(args.seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(args.seed)
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            use_bf16 = dtype == torch.bfloat16
            use_fp16 = dtype == torch.float16
        else:
            dtype = torch.float32
            use_bf16 = False
            use_fp16 = False

        tokenizer = AutoTokenizer.from_pretrained(args.model, use_fast=True, local_files_only=args.offline)
        if tokenizer.pad_token_id is None:
            tokenizer.pad_token = tokenizer.eos_token
        tokenizer.padding_side = "right"

        model = AutoModelForCausalLM.from_pretrained(
            args.model,
            torch_dtype=dtype,
            low_cpu_mem_usage=True,
            local_files_only=args.offline,
        )
        model.config.use_cache = False
        model.gradient_checkpointing_enable()
        if hasattr(model, "enable_input_require_grads"):
            model.enable_input_require_grads()

        peft_config = LoraConfig(
            task_type=TaskType.CAUSAL_LM,
            inference_mode=False,
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.dropout,
            bias="none",
            target_modules=[
                "q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
        )
        model = get_peft_model(model, peft_config)
        trainable = sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
        total = sum(parameter.numel() for parameter in model.parameters())
        dataset = InstructionDataset(rows, tokenizer, args.max_seq_length)

        args.output_dir.mkdir(parents=True, exist_ok=True)
        training_args = TrainingArguments(
            output_dir=str(args.output_dir),
            num_train_epochs=args.epochs,
            per_device_train_batch_size=args.batch_size,
            gradient_accumulation_steps=args.gradient_accumulation,
            learning_rate=args.learning_rate,
            warmup_ratio=0.05,
            weight_decay=0.01,
            max_grad_norm=1.0,
            lr_scheduler_type="linear",
            optim="adamw_torch",
            logging_strategy="steps",
            logging_steps=1,
            save_strategy="no",
            report_to=[],
            remove_unused_columns=False,
            dataloader_num_workers=0,
            dataloader_pin_memory=False,
            gradient_checkpointing=True,
            fp16=use_fp16,
            bf16=use_bf16,
            seed=args.seed,
            use_cpu=not torch.cuda.is_available(),
        )
        trainer = Trainer(
            model=model,
            args=training_args,
            train_dataset=dataset,
            data_collator=CausalCollator(tokenizer.pad_token_id),
        )
        result = trainer.train()
        trainer.save_model(str(args.output_dir))
        tokenizer.save_pretrained(args.output_dir)

        metadata = {
            "base_model": args.model,
            "train_file": str(args.train_file),
            "train_sha256": sha256_file(args.train_file),
            "training_examples": len(dataset),
            "epochs": args.epochs,
            "learning_rate": args.learning_rate,
            "lora_rank": args.rank,
            "lora_alpha": args.alpha,
            "lora_dropout": args.dropout,
            "max_sequence_length": args.max_seq_length,
            "trainable_parameters": trainable,
            "total_parameters": total,
            "trainable_fraction": round(trainable / total, 8) if total else 0,
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "train_loss": result.training_loss,
            "seed": args.seed,
            "note": "LoRA adapter weights are trained; base model weights remain frozen.",
        }
        (args.output_dir / "training_metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(metadata, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"TRAINING_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
