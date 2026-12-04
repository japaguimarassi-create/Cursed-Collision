#!/usr/bin/env python3
import unittest
from pathlib import Path

from validate_data import validate_jsonl


class TrainingDataTests(unittest.TestCase):
    def test_training_and_eval_files_are_valid(self):
        root = Path(__file__).resolve().parent
        train_count = validate_jsonl(root / "data/train.jsonl", "train")
        eval_count = validate_jsonl(root / "data/eval.jsonl", "eval")
        self.assertGreaterEqual(train_count, 20)
        self.assertGreaterEqual(eval_count, 10)


if __name__ == "__main__":
    unittest.main()
