#!/usr/bin/env python3
"""Read-only Windows identity preflight for Cognitiva Remote.

A source inspection cannot certify an installer or safe coexistence. This
command explicitly keeps distribution blocked until independent Windows
runtime, installer, signature and uninstall homologation is recorded.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


SOURCES = {
    "cmake": "flutter/windows/CMakeLists.txt",
    "runner": "flutter/windows/runner/main.cpp",
    "windows": "src/platform/windows.rs",
    "msi": "res/msi/Package/Components/RustDesk.wxs",
    "regs": "res/msi/Package/Components/Regs.wxs",
    "preprocess": "res/msi/preprocess.py",
    "core": "src/core_main.rs",
    "updater": "src/updater.rs",
    "verification": "scripts/verify_cognitiva_msi_safety.py",
}


MAX_SOURCE_BYTES = 2 * 1024 * 1024


def read_project_source(root: Path, relative: str) -> str:
    """Read a bounded regular source without following symlinks.

    This is a source-only check, not a defence against concurrent filesystem
    replacement; the final Windows build still requires independent review.
    """
    parts = Path(relative).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        raise ValueError("Invalid relative source path")
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Unsafe project root")
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Symlink source path")
    if not current.is_file() or current.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Missing, oversized or non-regular source")
    with current.open("rb") as handle:
        payload = handle.read(MAX_SOURCE_BYTES + 1)
    if len(payload) > MAX_SOURCE_BYTES:
        raise ValueError("Oversized source")
    return payload.decode("utf-8")


def scan(root: Path) -> dict:
    sources = {}
    unavailable = []
    for key, relative in SOURCES.items():
        try:
            sources[key] = read_project_source(root, relative)
        except (OSError, UnicodeError, ValueError):
            # Missing or unreadable inputs are a failed check, not success by
            # absence. Do not leak absolute host paths into audit reports.
            sources[key] = ""
            unavailable.append(relative)

    cmake = sources["cmake"]
    runner = sources["runner"]
    windows = sources["windows"]
    msi = sources["msi"]
    regs = sources["regs"]
    preprocess = sources["preprocess"]
    core = sources["core"]
    updater = sources["updater"]
    verification = sources["verification"]

    checks = {
        "distinct_executable": bool(re.search(
            r'set\(BINARY_NAME\s+"CognitivaRemote"\)', cmake, re.I)),
        "distinct_native_window": 'L"Cognitiva Remote"' in runner,
        "core_service_independent": all(marker in windows for marker in (
            'const COGNITIVA_SERVICE_NAME: &str = "CognitivaRemote"',
            "windows_service::service_dispatcher::start(windows_service_name(),",
            "service_control_handler::register(windows_service_name(),",
        )),
        "msi_service_independent": all(marker in msi for marker in (
            'Value="$(var.COGNITIVA_SERVICE_NAME);',
            'Property="TryStopDeleteService" Value="$(var.COGNITIVA_SERVICE_NAME)"',
            'Property="AppName" Value="$(var.COGNITIVA_SERVICE_NAME)"',
        )) and "define COGNITIVA_SERVICE_NAME=" in preprocess,
        "msi_upgrade_identity_reviewed": (
            "COGNITIVA_UPGRADE_CODE" in preprocess
            and "verify_cognitiva_msi_safety.py" in preprocess
        ),
        "separate_registry_paths_reviewed": (
            "COGNITIVA_REGISTRY_ROOT" in windows
            and 'format!("{HKLM_PREFIX}{COGNITIVA_REGISTRY_ROOT}")' in windows
            and r'Key="Software\$(var.Product)\InstallState\$(var.Product)"' in regs
        ),
        "upstream_license_preserved": (
            'license_content.replace("RustDesk", app_name)' not in preprocess
            and "def update_license_file" in preprocess
        ),
        "cognitiva_build_opt_in": (
            'COGNITIVA_REMOTE_BUILD' in cmake
            and 'cognitiva-remote' in core
        ),
        "upstream_update_disabled": (
            "Cognitiva Remote updates are disabled" in updater
            and "verified_update_artifact_from_release_page_url" in updater
        ),
        "static_msi_safety_gate_present": (
            "def blockers(root: Path)" in verification
            and "Cognitiva Remote MSI packaging BLOCKED" in verification
        ),
    }
    blocking = [key for key, passed in checks.items() if not passed]
    blocking += ["source_unavailable:" + name for name in unavailable]
    return {
        "product": "Cognitiva Remote",
        "target": "Windows standalone installer / side-by-side operation",
        "checks": checks,
        "unavailable_sources": unavailable,
        "blocking": blocking,
        "static_checks_passed": not blocking,
        # Source inspection cannot certify runtime behavior or distribution.
        "release_ready": False,
        "release_blockers": [
            "Windows build, coexistence and uninstall homologation not verified",
            "Installer signatures and independent update channel not verified",
        ],
        "note": (
            "Static inspection only. Passing source checks never authorizes "
            "installation or distribution."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parent.parent)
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
