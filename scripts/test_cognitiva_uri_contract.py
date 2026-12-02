#!/usr/bin/env python3
"""Static regressions for the opt-in Cognitiva Remote URI integration."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/check_cognitiva_uri_contract.py"
spec = importlib.util.spec_from_file_location("cognitiva_uri_contract", SOURCE)
assert spec and spec.loader
contract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contract)


class CognitivaUriContractTests(unittest.TestCase):
    def test_distinct_schemes_and_no_password(self):
        branded = contract.build_connection_uri(
            "CognitivaRemote", "123456", "support.example.invalid", "PUBLIC_KEY"
        )
        upstream = contract.build_connection_uri(
            "RustDesk", "123456", "support.example.invalid", "PUBLIC_KEY"
        )
        self.assertEqual(
            branded,
            "cognitivaremote://connect/123456@support.example.invalid?key=PUBLIC_KEY",
        )
        self.assertTrue(upstream.startswith("rustdesk://connect/"))
        self.assertNotIn("password", branded)

    def test_invalid_input_is_rejected(self):
        for product, peer, host, key in (
            ("OtherClient", "123456", "support.example.invalid", "key"),
            ("CognitivaRemote", "../config", "support.example.invalid", "key"),
            ("CognitivaRemote", "123456", "localhost/path", "key"),
            ("CognitivaRemote", "123456", "support.example.invalid", ""),
            ("CognitivaRemote", "123456", "support.example.invalid", "a\nb"),
        ):
            with self.subTest(peer=peer, host=host, product=product):
                with self.assertRaises(ValueError):
                    contract.build_connection_uri(product, peer, host, key)

    def test_existing_source_contract_is_read_only(self):
        result = contract.inspect(ROOT)
        self.assertEqual(result["schemes"]["CognitivaRemote"], "cognitivaremote")
        self.assertEqual(result["schemes"]["RustDesk"], "rustdesk")
        self.assertFalse(result["runtime_verified"])
        self.assertFalse(result["session_started"])
        self.assertTrue(result["static_contract_consistent"], result["checks"])

    def test_connection_page_guide_uses_distribution_specific_portal(self):
        connection_page = (
            ROOT / "flutter/lib/desktop/pages/connection_page.dart"
        ).read_text(encoding="utf-8")
        guide = connection_page.split("void onUsePublicServerGuide() {", 1)[1].split(
            "\n  }", 1
        )[0]
        self.assertIn("bind.mainGetAppNameSync() == 'CognitivaRemote'", guide)
        self.assertIn("'https://suporte.cognitivasoftware.com.br'", guide)
        self.assertIn("'https://rustdesk.com/pricing'", guide)
        self.assertNotIn("mainSetOption", guide)
        self.assertNotIn("mainSetConfig", guide)

    def test_logo_and_icon_are_scoped_to_cognitiva_distribution(self):
        common = (ROOT / "flutter/lib/common.dart").read_text(encoding="utf-8")
        start = common.index("bool get isCognitivaRemoteDistribution =>")
        end = common.index("var imcomingOnlyHomeSize", start)
        scoped_assets = common[start:end]
        self.assertIn("!bind.isCustomClient()", scoped_assets)
        self.assertIn("bind.mainGetAppNameSync() == 'CognitivaRemote'", scoped_assets)
        self.assertIn(
            "isCognitivaRemoteDistribution ? const _CognitivaLogo() : const _Logo()",
            scoped_assets,
        )
        self.assertIn("if (isCognitivaRemoteDistribution)", scoped_assets)
        self.assertIn("'assets/cognitiva_remote_icon.svg'", scoped_assets)
        self.assertIn("return Image.asset('assets/icon.png'", scoped_assets)
        self.assertNotIn("if (!bind.isCustomClient())", scoped_assets)

    def test_public_server_guide_requires_verified_standard_client(self):
        page = (ROOT / "flutter/lib/desktop/pages/connection_page.dart").read_text(
            encoding="utf-8"
        )
        self.assertIn("final _svcIsUsingPublicServer = false.obs;", page)
        guide = page.split("setupServerWidget() => Flexible(", 1)[1].split(
            "basicWidget() => Row(", 1
        )[0]
        for condition in (
            "offstage: bind.isCustomClient() ||",
            "_svcStopped.value ||",
            "stateGlobal.svcStatus.value != SvcStatus.ready ||",
            "!_svcIsUsingPublicServer.value,",
            "onTap: onUsePublicServerGuide",
        ):
            self.assertIn(condition, guide)
        self.assertIn(
            "_svcIsUsingPublicServer.value = await bind.mainIsUsingPublicServer();",
            page,
        )
        self.assertNotIn("mainSetOption(", guide)

    def test_imported_api_server_requires_url_validation_before_options_write(self):
        source = (ROOT / "flutter/lib/common.dart").read_text(encoding="utf-8")
        start = source.index("Future<bool> setServerConfig(")
        end = source.index("ColorFilter? svgColor(", start)
        setter = source[start:end]
        for required in (
            "if (config.apiServer.isNotEmpty) {",
            "final apiUri = Uri.tryParse(config.apiServer);",
            "apiUri.scheme != 'http' && apiUri.scheme != 'https'",
            "!apiUri.hasAuthority",
            "apiUri.host.isEmpty",
            "apiUri.userInfo.isNotEmpty",
            "apiUri.hasFragment",
            "if (errMsgs != null && errMsgs.length > 2)",
        ):
            self.assertIn(required, setter)
        self.assertLess(
            setter.index("final apiUri = Uri.tryParse(config.apiServer);"),
            setter.index("final oldApiServer = await bind.mainGetApiServer();"),
        )
        self.assertLess(
            setter.index("apiUri.hasFragment"),
            setter.index("await bind.mainSetOption("),
        )

    def test_rejected_server_import_does_not_replace_form_fields(self):
        source = (ROOT / "flutter/lib/common.dart").read_text(encoding="utf-8")
        start = source.index("Future<bool> setServerConfig(")
        end = source.index("ColorFilter? svgColor(", start)
        setter = source[start:end]
        self.assertIn("if (controllers != null && controllers.length < 4) return false;", setter)
        self.assertIn("if (errMsgs != null && errMsgs.length < 3) return false;", setter)
        self.assertLess(
            setter.index("final apiUri = Uri.tryParse(config.apiServer);"),
            setter.index("controllers[0].text = config.idServer;"),
        )
        self.assertLess(
            setter.index("errMsgs[1].isNotEmpty"),
            setter.index("controllers[0].text = config.idServer;"),
        )
        self.assertLess(
            setter.index("await bind.mainSetOption(key: keys[i], value: values[i]);"),
            setter.index("controllers[0].text = config.idServer;"),
        )

    def test_cognitiva_server_import_verifies_and_recovers_partial_write(self):
        source = (ROOT / "flutter/lib/common.dart").read_text(encoding="utf-8")
        start = source.index("Future<bool> setServerConfig(")
        end = source.index("ColorFilter? svgColor(", start)
        setter = source[start:end]
        for marker in (
            "if (isCognitivaRemoteDistribution) {",
            "if (isOptionFixed(key)) return false;",
            "previous.add(bind.mainGetOptionSync(key: key));",
            "await bind.mainSetOption(key: keys[i], value: values[i]);",
            "bind.mainGetOptionSync(key: keys[i]) != values[i]",
            "for (var i = attempted; i >= 0; i--)",
            "await bind.mainSetOption(key: keys[i], value: previous[i]);",
            "bind.mainGetOptionSync(key: keys[i]) != previous[i]",
            "if (!restored)",
            "return false;",
            "Keep the original sequential storage for upstream",
        ):
            self.assertIn(marker, setter)
        self.assertLess(
            setter.index("previous.add(bind.mainGetOptionSync(key: key));"),
            setter.index("await bind.mainSetOption(key: keys[i], value: values[i]);"),
        )
        self.assertLess(
            setter.index("await bind.mainSetOption(key: keys[i], value: previous[i]);"),
            setter.index("controllers[0].text = config.idServer;"),
        )
        self.assertNotIn("debugPrint(config.key)", setter)

    def test_missing_source_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            result = contract.inspect(Path(directory))
        self.assertFalse(result["static_contract_consistent"])
        self.assertEqual(len(result["missing_sources"]), len(contract.SOURCES))


if __name__ == "__main__":
    unittest.main()
