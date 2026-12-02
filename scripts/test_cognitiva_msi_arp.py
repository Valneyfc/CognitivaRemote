#!/usr/bin/env python3
"""Source-level regression tests for MSI support metadata isolation.

Run during the authorized test phase:
    python3 -m unittest scripts/test_cognitiva_msi_arp.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


PREPROCESS_PATH = Path(__file__).resolve().parents[1] / "res" / "msi" / "preprocess.py"
SPEC = importlib.util.spec_from_file_location("cognitiva_msi_preprocess", PREPROCESS_PATH)
assert SPEC is not None and SPEC.loader is not None
preprocess = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preprocess)


class CognitivaMsiArpTest(unittest.TestCase):
    def test_cognitiva_support_links_point_to_cognitiva(self):
        values = preprocess.default_arp_properties("CognitivaRemote")
        self.assertEqual(
            values["Contact"]["v"], "https://suporte.cognitivasoftware.com.br"
        )
        self.assertEqual(
            values["HelpLink"]["v"], "https://suporte.cognitivasoftware.com.br"
        )
        self.assertEqual(
            values["ReadMe"]["v"], "https://github.com/Valneyfc/CognitivaRemote"
        )
        self.assertEqual(values["Contact"]["msi"], "ARPCONTACT")
        self.assertEqual(values["HelpLink"]["msi"], "ARPHELPLINK")
        self.assertEqual(values["ReadMe"]["msi"], "ARPREADME")

    def test_upstream_metadata_remains_unchanged(self):
        original = preprocess.default_arp_properties("RustDesk")
        self.assertEqual(
            original["Contact"]["v"], "https://github.com/rustdesk/rustdesk"
        )
        self.assertEqual(
            original["HelpLink"]["v"], "https://github.com/rustdesk/rustdesk/issues/"
        )
        self.assertEqual(
            original["ReadMe"]["v"], "https://github.com/rustdesk/rustdesk"
        )
        self.assertEqual(
            original["Comments"]["v"], "!(loc.AR_Comment)"
        )

    def test_product_defaults_are_independent_of_previous_mutation(self):
        branded = preprocess.default_arp_properties("CognitivaRemote")
        branded["Contact"]["v"] = "https://example.invalid/changed"
        preprocess.g_arpsystemcomponent["HelpLink"]["v"] = "changed"
        fresh = preprocess.default_arp_properties("CognitivaRemote")
        upstream = preprocess.default_arp_properties("RustDesk")
        self.assertEqual(
            fresh["Contact"]["v"], "https://suporte.cognitivasoftware.com.br"
        )
        self.assertEqual(
            upstream["HelpLink"]["v"], "https://github.com/rustdesk/rustdesk/issues/"
        )

    def test_unrelated_custom_clients_keep_upstream_defaults(self):
        custom = preprocess.default_arp_properties("OtherCustomClient")
        self.assertEqual(
            custom["HelpLink"]["v"], "https://github.com/rustdesk/rustdesk/issues/"
        )


if __name__ == "__main__":
    unittest.main()
