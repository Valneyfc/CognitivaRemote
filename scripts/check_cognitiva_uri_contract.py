#!/usr/bin/env python3
"""Read-only URI integration contract for Cognitiva Remote and RustDesk OSS.

This checks only source conventions. It never launches a remote session,
modifies a protocol registration, or validates a runtime installation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


BRANDED_SCHEME = "cognitivaremote"
UPSTREAM_SCHEME = "rustdesk"
CONNECT_AUTHORITY = "connect"
# Used for documentation / integration checks, not a secret-bearing URL.
EXAMPLE_ID = "123456"
EXAMPLE_SERVER = "support.example.invalid"


def scheme_from_product(product: str) -> str:
    """Match MSI ProductLower for the exact supported product identities."""
    if product == "CognitivaRemote":
        return BRANDED_SCHEME
    if product == "RustDesk":
        return UPSTREAM_SCHEME
    raise ValueError("Unsupported product identity")


def build_connection_uri(product: str, remote_id: str, server: str, key: str) -> str:
    """Illustrative no-password URI, validated before formatting.

    This function is for contract checks only; the web application remains
    responsible for authenticated authorization and user-initiated launching.
    """
    from urllib.parse import quote

    if not re.fullmatch(r"[a-z0-9_-]{3,80}", remote_id):
        raise ValueError("Invalid peer ID")
    if not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]{1,5})?", server):
        raise ValueError("Invalid server")
    if not key or len(key) > 1024 or any(ord(ch) < 33 for ch in key):
        raise ValueError("Invalid public key")
    return (
        f"{scheme_from_product(product)}://{CONNECT_AUTHORITY}/"
        f"{remote_id}@{server}?key={quote(key, safe='')}"
    )


SOURCES = {
    "msi": "res/msi/Package/Components/Regs.wxs",
    "preprocess": "res/msi/preprocess.py",
    "dart": "flutter/lib/common.dart",
    "guard": "flutter/lib/common/cognitiva_uri_guard.dart",
    "core": "src/core_main.rs",
    "runner": "flutter/windows/runner/main.cpp",
}


def inspect(root: Path) -> dict:
    sources = {}
    missing = []
    for name, path in SOURCES.items():
        try:
            sources[name] = (root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            missing.append(path)
            sources[name] = ""

    msi = sources["msi"]
    preprocess = sources["preprocess"]
    dart = sources["dart"]
    guard = sources["guard"]
    core = sources["core"]
    runner = sources["runner"]
    checks = {
        "independent_msi_protocol": (
            'Key="$(var.ProductLower)"' in msi
            and 'Key="$(var.ProductLower)\\shell\\open\\command"' in msi
            and 'Name="URL Protocol"' in msi
            and 'ProductLower="{args.app_name.lower()}"' in preprocess
        ),
        "connect_uri_supported": (
            '"connect",' in dart
            and "options.contains(uri.authority)" in dart
            and 'command = \'--${uri.authority}\'' in dart
            and 'var key = queryParameters["key"];' in dart
        ),
        "branded_links_validated_before_handling": (
            "import 'common/cognitiva_uri_guard.dart';" in dart
            and "isAllowedCognitivaConnectionUri(uri)" in dart
            and "bind.mainGetAppNameSync() == 'CognitivaRemote'" in dart
            and "uri.scheme != 'cognitivaremote'" in guard
            and "uri.authority != 'connect'" in guard
            and "params.length != 1 || !params.containsKey('key')" in guard
            and "uri.hasFragment" in guard
        ),
        "runtime_uri_uses_product_identity": (
            'crate::get_uri_prefix()' in core
            and 'let app_name = crate::get_app_name();' in core
        ),
        "runner_dispatch_keeps_app_identity": (
            'if (app_name == L"CognitivaRemote")' in runner
            and 'app_name = L"Cognitiva Remote";' in runner
            and '::FindWindowW(getWindowClassName(), app_name.c_str())' in runner
            and 'DispatchToUniLinksDesktop(hwnd);' in runner
        ),
    }
    # Never infer operational readiness from these markers.
    return {
        "schemes": {
            "CognitivaRemote": BRANDED_SCHEME,
            "RustDesk": UPSTREAM_SCHEME,
        },
        "example": build_connection_uri(
            "CognitivaRemote", EXAMPLE_ID, EXAMPLE_SERVER, "PUBLIC_KEY_EXAMPLE"
        ),
        "checks": checks,
        "missing_sources": missing,
        "static_contract_consistent": not missing and all(checks.values()),
        "runtime_verified": False,
        "session_started": False,
        "message": (
            "Source-only check. Requires Windows registration, browser handoff "
            "and authenticated, consented remote-session homologation."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    args = parser.parse_args()
    result = inspect(args.root.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["static_contract_consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
