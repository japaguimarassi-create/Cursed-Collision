#!/usr/bin/env python3
import json
import unittest
from pathlib import Path

from validate_data import validate_jsonl
from prepare_android import prepare

ROOT = Path(__file__).resolve().parents[2]


class TrainingDataTests(unittest.TestCase):
    def test_training_and_eval_files_are_valid(self):
        train_count = validate_jsonl(ROOT / "ai-training/data/train.jsonl", "train")
        eval_count = validate_jsonl(ROOT / "ai-training/data/eval.jsonl", "eval")
        self.assertGreaterEqual(train_count, 20)
        self.assertGreaterEqual(eval_count, 10)

    def test_evaluation_has_separate_ids(self):
        rows = [
            json.loads(line)
            for line in (ROOT / "ai-training/data/eval.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(rows), len({row["id"] for row in rows}))


class AndroidPreparationTests(unittest.TestCase):
    def test_prepares_upstream_project_fixture(self):
        import tempfile

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "app/src/main/res/values").mkdir(parents=True)
            (root / "lib").mkdir()
            (root / "app/build.gradle.kts").write_text(
                'applicationId = "com.example.llama.aichat"\n', encoding="utf-8"
            )
            (root / "lib/build.gradle.kts").write_text(
                'abiFilters += listOf("arm64-v8a", "x86_64")\n', encoding="utf-8"
            )
            (root / "app/src/main/AndroidManifest.xml").write_text(
                '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
                '<application android:allowBackup="true" android:dataExtractionRules="@xml/rules" '
                'android:fullBackupContent="@xml/backup" /></manifest>', encoding="utf-8"
            )
            (root / "app/src/main/res/values/strings.xml").write_text(
                '<resources><string name="app_name">Sample</string></resources>', encoding="utf-8"
            )
            prepare(root)
            manifest = (root / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
            self.assertIn('allowBackup="false"', manifest)
            self.assertNotIn("dataExtractionRules", manifest)
            self.assertIn("Cursed Local AI", (root / "app/src/main/res/values/strings.xml").read_text(encoding="utf-8"))
            self.assertIn("com.cursedcollision.localai", (root / "app/build.gradle.kts").read_text(encoding="utf-8"))
            self.assertIn('listOf("arm64-v8a")', (root / "lib/build.gradle.kts").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
