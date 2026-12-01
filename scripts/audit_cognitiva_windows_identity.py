#!/usr/bin/env python3
"""Read-only Windows installation identity audit for Cognitiva Remote.

A branded title or ZIP filename is not proof of coexistence with RustDesk OSS.
This gate fails closed until executable, runtime identity and MSI identifiers
are independently separated and verified.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


def scan(root: Path) -> dict:
    def read(relative: str) -> str:
        return (root / relative).read_text(encoding="utf-8")

    cmake = read("flutter/windows/CMakeLists.txt")
    runner = read("flutter/windows/runner/main.cpp")
    windows = read("src/platform/windows.rs")
    msi = read("res/msi/Package/Components/RustDesk.wxs")
    preprocess = read("res/msi/preprocess.py")

    # These markers capture dependencies, not a complete security audit.
    checks = {
        "distinct_executable": bool(re.search(
            r'set\(BINARY_NAME\s+"cognitivaremote"\)', cmake, re.I)),
        "distinct_native_window": 'L"Cognitiva Remote"' in runner,
        "core_service_independent": (
            'get_app_name()' not in windows or
            "COGNITIVA_SERVICE_NAME" in windows
        ),
        "msi_service_independent": (
            'Value="$(var.Product)"' not in msi and
            "COGNITIVA_SERVICE_NAME" in msi
        ),
        "msi_upgrade_identity_reviewed": (
            "COGNITIVA_UPGRADE_CODE" in preprocess
        ),
        "separate_registry_paths_reviewed": (
            "COGNITIVA_REGISTRY_ROOT" in windows
        ),
        "upstream_license_preserved": (
            'license_content.replace("RustDesk", app_name)' not in preprocess
            and "def update_license_file" in preprocess
        ),
    }
    blocking = [key for key, passed in checks.items() if not passed]
    return {
        "product": "Cognitiva Remote",
        "target": "Windows standalone installer / side-by-side operation",
        "checks": checks,
        "blocking": blocking,
        "release_ready": not blocking,
        "note": (
            "Static gate only; release_ready does not replace signing, "
            "runtime, installation or security homologation."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--output", type=Path, help="Optional JSON audit report path")
    args = parser.parse_args()
    report = scan(args.root.resolve())
    data = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    print(data, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(data, encoding="utf-8")
    return 0 if report["release_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
