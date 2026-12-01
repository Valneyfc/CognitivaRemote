#!/usr/bin/env python3
"""Fail-closed source preflight for a standalone Cognitiva Remote MSI.

This is a static preflight, NOT proof of safe coexistence or installation.
The source currently uses shared RustDesk runtime identifiers. It must not be
packaged as a standalone Cognitiva Remote MSI until those are separated.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re

PRODUCT = "Cognitiva Remote"
EXECUTABLE = "cognitivaremote.exe"
INTERNAL_NAME = "CognitivaRemote"
UPSTREAM_BROKER = "RuntimeBroker_rustdesk.exe"


def blockers(root: Path) -> list[str]:
    def source(path: str) -> str:
        return (root / path).read_text(encoding="utf-8")

    cmake = source("flutter/windows/CMakeLists.txt")
    msi = source("res/msi/Package/Components/RustDesk.wxs")
    native = source("flutter/windows/runner/main.cpp")
    windows = source("src/platform/windows.rs")
    build = source("build.py")

    problems = []
    if not re.search(r'set\(BINARY_NAME\s+"cognitivaremote"\)', cmake, re.I):
        problems.append("Executable is not independently named cognitivaremote.exe")
    if 'LoadLibraryA("librustdesk.dll")' not in native:
        problems.append("Native loader dependencies changed; re-audit before packaging")
    if 'RuntimeBroker_$(var.BrokerExecutableStem).exe' not in msi:
        problems.append("MSI still targets a shared runtime broker or uses an unreviewed broker name")
    # Service dispatcher and MSI service installer MUST agree on one distinct
    # product-specific service identity. A display-only rename does not count.
    if "COGNITIVA_SERVICE_NAME" not in windows:
        problems.append("Rust Windows service identity has not been separated")
    if "COGNITIVA_SERVICE_NAME" not in msi:
        problems.append("MSI service identity has not been synchronized")
    if "COGNITIVA_REGISTRY_ROOT" not in windows:
        problems.append("Windows registry/configuration isolation has not been audited")
    if 'get_subkey(IS1' in windows:
        problems.append("Legacy RustDesk install registry fallback remains active")
    if 'rustdesk.exe' in build and "COGNITIVA_EXECUTABLE" not in build:
        problems.append("Build/packaging scripts still assume rustdesk.exe")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args()
    issues = blockers(args.root.resolve())
    if issues:
        print("Cognitiva Remote MSI packaging BLOCKED:")
        for issue in issues:
            print(" - " + issue)
        return 1
    print("Source preflight passed; compilation, runtime and coexistence testing are still required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
