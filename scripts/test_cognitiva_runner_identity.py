#!/usr/bin/env python3
"""Read-only regression checks for the opt-in Windows runner title.

These source assertions do not substitute a C++ build or Windows runtime
coexistence testing. Run during the designated homologation phase.
"""
from __future__ import annotations

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "flutter/windows/runner/main.cpp"
CMAKE = ROOT / "flutter/windows/runner/CMakeLists.txt"

START = "#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && COGNITIVA_REMOTE_DISTRIBUTION"
END = "#endif"


def branded_window_block(source: str) -> str:
    """Extract only the branded window-title clause, not unrelated #if blocks."""
    before_uri = source.split("// Uri links dispatch", 1)[0]
    if before_uri.count(START) != 1:
        raise ValueError("Cognitiva distribution title guard missing or duplicated")
    body = before_uri.split(START, 1)[1]
    if END not in body:
        raise ValueError("Cognitiva distribution title guard not closed")
    return body.split(END, 1)[0]


class CognitivaRunnerIdentityTest(unittest.TestCase):
    def test_title_is_compile_scoped_and_upstream_build_is_unchanged(self):
        source = RUNNER.read_text(encoding="utf-8")
        block = branded_window_block(source)
        self.assertIn('if (app_name == L"CognitivaRemote") {', block)
        self.assertIn('app_name = L"Cognitiva Remote";', block)
        self.assertEqual(source.count('app_name = L"Cognitiva Remote";'), 1)
        self.assertNotIn('app_name = L"Cognitiva Remote";', source.split(START, 1)[0])
        self.assertIn('::FindWindowW(getWindowClassName(), app_name.c_str())', source)

    def test_branded_runner_refuses_unbranded_core(self):
        block = branded_window_block(RUNNER.read_text(encoding="utf-8"))
        error_pos = block.index('if (app_name == L"RustDesk") {')
        abort_pos = block.index("return EXIT_FAILURE;", error_pos)
        branding_pos = block.index('if (app_name == L"CognitivaRemote") {')
        self.assertLess(error_pos, abort_pos)
        self.assertLess(abort_pos, branding_pos)

    def test_compile_definition_is_explicitly_opt_in(self):
        cmake = CMAKE.read_text(encoding="utf-8")
        self.assertIn('STREQUAL "1"', cmake)
        self.assertIn(
            'target_compile_definitions(${BINARY_NAME} PRIVATE COGNITIVA_REMOTE_DISTRIBUTION=1)',
            cmake,
        )

    def test_service_control_identity_guard_is_enabled_only_for_branded_build(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && COGNITIVA_REMOTE_DISTRIBUTION",
            header,
        )
        self.assertIn('if (_wcsicmp(args[3], L"CognitivaRemote") != 0)', header)
        self.assertIn('IsCognitivaExecutablePath(args[4])', header)
        self.assertNotIn(
            "#if defined(COGNITIVA_REMOTE_DISTRIBUTION)\n  return true;",
            header,
        )

    def test_existing_cognitiva_service_requires_matching_binary_path(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        self.assertIn("VerifyExistingServiceBinaryPath(", header)
        self.assertIn("QueryServiceConfigW(service, configuration", header)
        self.assertIn("SERVICE_START | (verify_existing ? SERVICE_QUERY_CONFIG : 0)", header)
        self.assertIn("_wcsicmp(configuration->lpBinaryPathName, expected.c_str())", header)
        self.assertIn("return ERROR_ACCESS_DENIED;", header)
        self.assertIn("if (verify_existing) {", header)
        self.assertIn("return verified;", header)
        self.assertIn("IsCognitivaRunner());", header)

    def test_missing_guard_is_rejected(self):
        with self.assertRaises(ValueError):
            branded_window_block('if (app_name == L"CognitivaRemote") {}')
        with self.assertRaises(ValueError):
            branded_window_block(START + '\n' + '// Uri links dispatch')


if __name__ == "__main__":
    unittest.main()
