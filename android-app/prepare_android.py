#!/usr/bin/env python3
from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
ET.register_namespace("android", "http://schemas.android.com/apk/res/android")


def replace_once(path: Path, old: str, new: str) -> None:
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        raise ValueError(f"{path}: expected exactly one occurrence of {old!r}; found {count}")
    path.write_text(content.replace(old, new), encoding="utf-8")


def prepare(project: Path) -> None:
    app_gradle = project / "app/build.gradle.kts"
    library_gradle = project / "lib/build.gradle.kts"
    manifest_path = project / "app/src/main/AndroidManifest.xml"
    strings_path = project / "app/src/main/res/values/strings.xml"

    replace_once(
        app_gradle,
        'applicationId = "com.example.llama.aichat"',
        'applicationId = "com.cursedcollision.localai"',
    )
    replace_once(
        library_gradle,
        'abiFilters += listOf("arm64-v8a", "x86_64")',
        'abiFilters += listOf("arm64-v8a")',
    )

    tree = ET.parse(manifest_path)
    root = tree.getroot()
    application = root.find("application")
    if application is None:
        raise ValueError("AndroidManifest.xml is missing the application element")
    application.set(ANDROID_NS + "allowBackup", "false")
    application.set(ANDROID_NS + "usesCleartextTraffic", "false")
    application.attrib.pop(ANDROID_NS + "dataExtractionRules", None)
    application.attrib.pop(ANDROID_NS + "fullBackupContent", None)
    ET.indent(tree, space="    ")
    tree.write(manifest_path, encoding="utf-8", xml_declaration=True)

    strings = ET.parse(strings_path)
    resources = strings.getroot()
    app_name = resources.find("string[@name='app_name']")
    if app_name is None:
        app_name = ET.SubElement(resources, "string", {"name": "app_name"})
    app_name.text = "Cursed Local AI"
    ET.indent(strings, space="    ")
    strings.write(strings_path, encoding="utf-8", xml_declaration=True)

    for required in (app_gradle, library_gradle, manifest_path, strings_path):
        if not required.is_file():
            raise ValueError(f"Missing required Android file: {required}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply private, arm64-only branding to the pinned llama.cpp Android app.")
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.project)
    print("Android project prepared: Cursed Local AI, arm64-v8a only, backups disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
