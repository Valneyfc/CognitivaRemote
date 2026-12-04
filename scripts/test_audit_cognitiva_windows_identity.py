#!/usr/bin/env python3
"""Regression cases for the read-only Cognitiva Windows identity preflight.

Run in the later homologation stage with:
python3 -m unittest scripts/test_audit_cognitiva_windows_identity.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


AUDIT_PATH = Path(__file__).resolve().with_name(
    "audit_cognitiva_windows_identity.py"
)
SPEC = importlib.util.spec_from_file_location("cognitiva_identity_audit", AUDIT_PATH)
assert SPEC is not None and SPEC.loader is not None
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class CognitivaWindowsIdentityAuditTest(unittest.TestCase):
    def test_windows_resources_are_scoped_to_distribution(self):
        root = AUDIT_PATH.parents[1]
        resource = (root / "flutter/windows/runner/Runner.rc").read_text(
            encoding="utf-8"
        )
        cmake = (root / "flutter/windows/runner/CMakeLists.txt").read_text(
            encoding="utf-8"
        )
        guard = (
            "#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && "
            "COGNITIVA_REMOTE_DISTRIBUTION"
        )
        self.assertEqual(resource.count(guard), 2)
        for value in (
            'resources\\\\cognitiva_remote.ico',
            'resources\\\\app_icon.ico',
            'VALUE "InternalName", "CognitivaRemote"',
            'VALUE "OriginalFilename", "CognitivaRemote.exe"',
            'VALUE "ProductName", "Cognitiva Remote"',
            'VALUE "OriginalFilename", "rustdesk.exe"',
            'VALUE "ProductName", "RustDesk"',
        ):
            self.assertIn(value, resource)
        self.assertIn(
            'if(DEFINED ENV{COGNITIVA_REMOTE_BUILD}', cmake
        )
        self.assertLess(
            cmake.index('if(DEFINED ENV{COGNITIVA_REMOTE_BUILD}'),
            cmake.index("find_package(Python3 REQUIRED COMPONENTS Interpreter)"),
        )
        self.assertIn(
            'COGNITIVA_REMOTE_DISTRIBUTION=1', cmake
        )

    def test_preview_packager_requires_cognitiva_binary(self):
        preview = (
            AUDIT_PATH.parents[1] / "scripts/package_cognitiva_windows_preview.py"
        ).read_text(encoding="utf-8")
        cmake = (
            AUDIT_PATH.parents[1] / "flutter/windows/CMakeLists.txt"
        ).read_text(encoding="utf-8")
        self.assertIn('set(BINARY_NAME "CognitivaRemote")', cmake)
        self.assertIn('REQUIRED = ("CognitivaRemote.exe", "librustdesk.dll")', preview)
        self.assertIn('p.name.casefold() == "rustdesk.exe"', preview)
        self.assertIn('raise ValueError("Upstream RustDesk executable is not allowed in Cognitiva preview")', preview)
        self.assertIn('"development-preview-not-for-distribution"', preview)
        self.assertIn("NÃO instalar, distribuir a clientes", preview)
        self.assertNotIn('REQUIRED = ("rustdesk.exe"', preview)

    def test_branded_windows_build_checks_bundle_before_staging(self):
        source = (AUDIT_PATH.parents[1] / "build.py").read_text(encoding="utf-8")
        begin = source.index("def build_flutter_windows(")
        end = source.index("\n\ndef main():", begin)
        body = source[begin:end]
        self.assertIn("if windows and os.environ.get('COGNITIVA_REMOTE_BUILD') == '1':", body)
        self.assertIn("(bundle / 'CognitivaRemote.exe').is_file()", body)
        self.assertIn("(bundle / 'librustdesk.dll').is_file()", body)
        self.assertIn("(bundle / 'rustdesk.exe').exists()", body)
        self.assertLess(
            body.index("(bundle / 'CognitivaRemote.exe').is_file()"),
            body.index("shutil.copy2('target/release/deps/dylib_virtual_display.dll'"),
        )
        self.assertLess(
            body.index("(bundle / 'rustdesk.exe').exists()"),
            body.index("if skip_portable_pack:"),
        )

    def test_branded_windows_build_requires_fresh_rust_core(self):
        source = (AUDIT_PATH.parents[1] / "build.py").read_text(encoding="utf-8")
        begin = source.index("    if windows and os.environ.get('COGNITIVA_REMOTE_BUILD') == '1':", source.index("def main():"))
        end = source.index("    if os.path.exists(exe_path):", begin)
        guard = source[begin:end]
        self.assertIn("args.flutter and args.portable and args.skip_portable_pack", guard)
        self.assertIn("if args.skip_cargo:", guard)
        self.assertIn(
            "COGNITIVA_REMOTE_BUILD=1 forbids --skip-cargo:", guard,
        )
        self.assertIn("a fresh Cognitiva Rust core is required", guard)
        self.assertLess(
            source.index("if args.skip_cargo:", begin),
            source.index("if os.path.exists(exe_path):", begin),
        )

    def test_branded_updater_rejects_manual_and_final_install_paths(self):
        updater = (AUDIT_PATH.parents[1] / "src/updater.rs").read_text(
            encoding="utf-8"
        )
        manual = updater.split("pub fn manually_check_update()", 1)[1].split(
            "pub fn stop_auto_update()", 1
        )[0]
        launcher = updater.split("fn update_new_version(", 1)[1].split(
            "log::debug!(", 1
        )[0]
        for source in (manual, launcher):
            self.assertIn('feature = "cognitiva-remote"', source)
            self.assertIn('crate::get_app_name() == "CognitivaRemote"', source)
        self.assertIn(
            'bail!("Cognitiva Remote update channel is not configured")',
            manual,
        )
        self.assertLess(
            manual.index("bail!("),
            manual.index("sender.send(UpdateMsg::CheckUpdate)?;"),
        )
        self.assertIn("remove_update_file(file_path);", launcher)
        self.assertIn("return;", launcher)
        self.assertNotIn("update_me_msi(", launcher)
        self.assertNotIn("launch_privileged_process(", launcher)

    def test_missing_source_files_fail_closed_without_leaking_local_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = audit.scan(Path(temporary))
        self.assertFalse(report["static_checks_passed"])
        self.assertFalse(report["release_ready"])
        self.assertEqual(len(audit.SOURCES), len(report["unavailable_sources"]))
        self.assertIn("source_unavailable:src/platform/windows.rs", report["blocking"])
        self.assertNotIn(temporary, str(report))

    def test_source_symlink_is_reported_unavailable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            outside = root / "outside.txt"
            outside.write_text('set(BINARY_NAME "CognitivaRemote")', encoding="utf-8")
            source = root / audit.SOURCES["cmake"]
            source.parent.mkdir(parents=True, exist_ok=True)
            try:
                source.symlink_to(outside)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"Symlink creation unavailable: {type(error).__name__}")
            report = audit.scan(root)
        self.assertIn(audit.SOURCES["cmake"], report["unavailable_sources"])
        self.assertFalse(report["checks"]["distinct_executable"])
        self.assertFalse(report["static_checks_passed"])
        self.assertFalse(report["release_ready"])

    def test_oversized_source_is_not_examined(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / audit.SOURCES["cmake"]
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(
                b'set(BINARY_NAME "CognitivaRemote")\\n'
                + b' ' * audit.MAX_SOURCE_BYTES
            )
            report = audit.scan(root)
        self.assertIn(audit.SOURCES["cmake"], report["unavailable_sources"])
        self.assertFalse(report["checks"]["distinct_executable"])
        self.assertFalse(report["release_ready"])

    def test_only_display_name_does_not_establish_independent_service(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in audit.SOURCES.values():
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text("", encoding="utf-8")
            (root / audit.SOURCES["cmake"]).write_text(
                'set(BINARY_NAME "CognitivaRemote")\n', encoding="utf-8"
            )
            (root / audit.SOURCES["runner"]).write_text(
                'L"Cognitiva Remote"\n', encoding="utf-8"
            )
            report = audit.scan(root)
        self.assertTrue(report["checks"]["distinct_executable"])
        self.assertTrue(report["checks"]["distinct_native_window"])
        self.assertFalse(report["checks"]["core_service_independent"])
        self.assertFalse(report["checks"]["msi_service_independent"])
        self.assertFalse(report["static_checks_passed"])
        self.assertFalse(report["release_ready"])

    def test_all_textual_source_checks_cannot_certify_distribution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            markers = {
                "cmake": 'set(BINARY_NAME "CognitivaRemote") COGNITIVA_REMOTE_BUILD',
                "runner": 'L"Cognitiva Remote"',
                "windows": (
                    'const COGNITIVA_SERVICE_NAME: &str = "CognitivaRemote"\n'
                    'windows_service::service_dispatcher::start(windows_service_name(),\n'
                    'service_control_handler::register(windows_service_name(),\n'
                    'COGNITIVA_REGISTRY_ROOT\n'
                    'format!("{HKLM_PREFIX}{COGNITIVA_REGISTRY_ROOT}")\n'
                ),
                "msi": (
                    'Value="$(var.COGNITIVA_SERVICE_NAME);\n'
                    'Property="TryStopDeleteService" Value="$(var.COGNITIVA_SERVICE_NAME)"\n'
                    'Property="AppName" Value="$(var.COGNITIVA_SERVICE_NAME)"'
                ),
                "regs": r'Key="Software\$(var.Product)\InstallState\$(var.Product)"',
                "preprocess": (
                    'define COGNITIVA_SERVICE_NAME= COGNITIVA_UPGRADE_CODE '
                    'verify_cognitiva_msi_safety.py def update_license_file'
                ),
                "core": "cognitiva-remote",
                "updater": (
                    "Cognitiva Remote updates are disabled "
                    "verified_update_artifact_from_release_page_url"
                ),
                "verification": (
                    "def blockers(root: Path) "
                    "Cognitiva Remote MSI packaging BLOCKED"
                ),
            }
            for key, relative in audit.SOURCES.items():
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(markers[key], encoding="utf-8")
            report = audit.scan(root)
        self.assertTrue(report["static_checks_passed"])
        self.assertEqual(report["blocking"], [])
        self.assertFalse(report["release_ready"])
        self.assertTrue(report["release_blockers"])


if __name__ == "__main__":
    unittest.main()
