#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def validate_jsonl(path: Path, kind: str) -> int:
    seen = set()
    count = 0
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                item: Any = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
            if not isinstance(item, dict):
                raise ValueError(f"{path}:{line_number}: expected JSON object")
            key = "instruction"
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"{path}:{line_number}: instruction is required")
            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id.strip() or item_id in seen:
                raise ValueError(f"{path}:{line_number}: id must be unique and non-empty")
            seen.add(item_id)
            if kind == "train":
                if not isinstance(item.get("output"), str) or not item["output"].strip():
                    raise ValueError(f"{path}:{line_number}: output is required")
                if not isinstance(item.get("category"), str) or not item["category"].strip():
                    raise ValueError(f"{path}:{line_number}: category is required")
            elif not any(item.get(name) for name in ("must_include", "must_include_any", "must_not_include", "regex")):
                raise ValueError(f"{path}:{line_number}: at least one deterministic check is required")
            count += 1
    if count == 0:
        raise ValueError(f"{path}: no records")
    return count


def main() -> int:
    train_count = validate_jsonl(Path("ai-training/data/train.jsonl"), "train")
    eval_count = validate_jsonl(Path("ai-training/data/eval.jsonl"), "eval")
    print(f"Validated {train_count} training records and {eval_count} held-out evaluation records.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
