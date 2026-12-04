#!/usr/bin/env python3
import unittest
from pathlib import Path

from prepare_android import prepare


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
                '<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />'
                '<application android:allowBackup="true" android:dataExtractionRules="@xml/rules" '
                'android:fullBackupContent="@xml/backup" /></manifest>', encoding="utf-8"
            )
            (root / "app/src/main/res/values/strings.xml").write_text(
                '<resources><string name="app_name">Sample</string></resources>', encoding="utf-8"
            )
            prepare(root)
            manifest = (root / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
            self.assertIn('xmlns:android=', manifest)
            self.assertIn('android:name="android.permission.POST_NOTIFICATIONS"', manifest)
            self.assertIn('allowBackup="false"', manifest)
            self.assertNotIn("dataExtractionRules", manifest)
            self.assertIn("Cursed Local AI", (root / "app/src/main/res/values/strings.xml").read_text(encoding="utf-8"))
            self.assertIn("com.cursedcollision.localai", (root / "app/build.gradle.kts").read_text(encoding="utf-8"))
            self.assertIn('listOf("arm64-v8a")', (root / "lib/build.gradle.kts").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
