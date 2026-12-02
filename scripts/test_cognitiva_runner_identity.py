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
        self.assertIn("SERVICE_START | (verify_existing ? SERVICE_QUERY_CONFIG | READ_CONTROL : 0)", header)
        self.assertIn("_wcsicmp(configuration->lpBinaryPathName, expected.c_str())", header)
        self.assertIn("return ERROR_ACCESS_DENIED;", header)
        self.assertIn("if (verify_existing) {", header)
        self.assertIn("return verified;", header)
        self.assertIn("IsCognitivaRunner());", header)

    def test_uninstall_verifies_service_before_stop_and_delete(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD RemoveService(")
        end = header.index("inline DWORD InstallService(", start)
        removal = header[start:end]
        self.assertIn("SERVICE_QUERY_CONFIG", removal)
        verify_at = removal.index("VerifyCognitivaMutableService(")
        stop_at = removal.index("StopService(service.get())")
        delete_at = removal.index("DeleteService(service.get())")
        self.assertLess(verify_at, stop_at)
        self.assertLess(stop_at, delete_at)
        self.assertIn("if (verify_existing)", removal)
        self.assertIn("return stopped;", removal)
        self.assertIn("kBrandedRemoveArgumentCount = 5", header)
        self.assertIn("IsCognitivaRunner() ? args[4] : nullptr", header)

    def test_cognitiva_uninstall_uses_explicit_binary_and_no_legacy_sc_fallback(self):
        windows = (ROOT / "src/platform/windows.rs").read_text(
            encoding="utf-8"
        )
        start = windows.index("fn service_control_command(")
        end = windows.index("fn get_import_config(", start)
        command = windows[start:end]
        self.assertIn('operation == "remove"', command)
        self.assertIn('app_name == "CognitivaRemote"', command)
        self.assertIn(r'format!(" \"{exe}\"")', command)
        self.assertIn(
            "Cannot control Cognitiva service from a different executable", command
        )
        self.assertIn("return Ok(legacy);", command)

    def test_msi_service_preflight_is_read_only_and_product_scoped(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD InspectCognitivaService(")
        end = header.index("inline DWORD RemoveService(", start)
        inspect = header[start:end]
        self.assertIn("SERVICE_QUERY_CONFIG", inspect)
        self.assertIn("VerifyStableCognitivaServiceConfig(service.get(), expected)", inspect)
        self.assertIn("allow_absent && error == ERROR_SERVICE_DOES_NOT_EXIST", inspect)
        for forbidden in ("StartServiceW(", "StopService(", "DeleteService(", "CreateServiceW("):
            self.assertNotIn(forbidden, inspect)
        dispatch = header[header.index("inline DWORD RunCommand("):]
        self.assertIn('operation == L"inspect-for-install"', dispatch)
        self.assertIn('operation == L"inspect-for-removal"', dispatch)
        self.assertIn("IsCognitivaRunner() && count == kInstallArgumentCount", dispatch)
        self.assertIn('operation == L"inspect-for-install");', dispatch)

    def test_msi_inspection_rejects_untrusted_executable_paths(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD VerifyCognitivaInspectionExecutable(")
        end = header.index("inline DWORD InspectCognitivaService(", start)
        check = header[start:end]
        self.assertIn("GetModuleFileNameW(nullptr, module_path.data()", check)
        self.assertIn("_wcsicmp(module_path.data(), path) != 0", check)
        self.assertIn("GetFileAttributesW(current.c_str())", check)
        self.assertIn("FILE_ATTRIBUTE_REPARSE_POINT", check)
        self.assertIn("FILE_ATTRIBUTE_DIRECTORY", check)
        self.assertIn('part == L".."', check)
        self.assertIn("path_length < 3 || path_length >= 32768", check)
        self.assertIn("return ERROR_ACCESS_DENIED;", check)
        inspect = header[end:header.index("inline DWORD RemoveService(", end)]
        self.assertLess(
            inspect.index("VerifyCognitivaInspectionExecutable("),
            inspect.index("OpenSCManagerW("),
        )
        self.assertIn("if (verified_file != ERROR_SUCCESS)", inspect)

    def test_msi_inspection_rejects_untrusted_authenticode_signature(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD VerifyCognitivaAuthenticode(")
        end = header.index("inline DWORD InspectCognitivaService(", start)
        signature = header[start:end]
        for marker in (
            "WINTRUST_ACTION_GENERIC_VERIFY_V2",
            "WTD_UI_NONE",
            "WTD_REVOKE_WHOLECHAIN",
            "WTD_CHOICE_FILE",
            "WTD_STATEACTION_VERIFY",
            "WTD_STATEACTION_CLOSE",
            "WTD_REVOCATION_CHECK_CHAIN_EXCLUDE_ROOT",
            "WTD_DISABLE_MD2_MD4",
            "status != ERROR_SUCCESS || !approved_signer ||",
        ):
            self.assertIn(marker, signature)
        self.assertIn("WinVerifyTrust(", signature)
        self.assertNotIn("SUCCEEDED(", signature)
        self.assertNotIn("FAILED(", signature)
        inspect = header[end:header.index("inline DWORD RemoveService(", end)]
        self.assertLess(
            inspect.index("VerifyCognitivaInspectionExecutable("),
            inspect.index("VerifyCognitivaAuthenticode("),
        )
        self.assertLess(
            inspect.index("VerifyCognitivaAuthenticode("),
            inspect.index("OpenSCManagerW("),
        )
        self.assertIn("if (verified_signature != ERROR_SUCCESS)", inspect)
        cmake = CMAKE.read_text(encoding="utf-8")
        self.assertIn("target_link_libraries(${BINARY_NAME} PRIVATE wintrust crypt32)", cmake)

    def test_signer_pin_policy_is_explicit_and_fail_closed(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline bool MatchesCognitivaSignerPin(")
        end = header.index("inline DWORD VerifyCognitivaAuthenticode(", start)
        policy = header[start:end]
        for required in (
            "CERT_SHA256_HASH_PROP_ID",
            "WTHelperProvDataFromStateData",
            "WTHelperGetProvSignerFromChain",
            "WTHelperGetProvCertFromChain",
            "GetProcAddress(library,",
            "COGNITIVA_SIGNER_SHA256_PRIMARY",
            "COGNITIVA_SIGNER_SHA256_NEXT",
            "std::strlen(expected) != 64",
            "return false;",
        ):
            self.assertIn(required, policy)
        signature = header[end:header.index("inline DWORD InspectCognitivaService(", end)]
        self.assertLess(
            signature.index("IsApprovedCognitivaTrustSigner("),
            signature.index("WTD_STATEACTION_CLOSE"),
        )
        self.assertIn("!approved_signer", signature)
        cmake = CMAKE.read_text(encoding="utf-8")
        self.assertIn("COGNITIVA_SIGNER_SHA256_PRIMARY", cmake)
        self.assertIn("COGNITIVA_SIGNER_SHA256_NEXT", cmake)
        self.assertIn("NOT PIN_LENGTH EQUAL 64", cmake)
        self.assertIn('MATCHES "^[0-9A-Fa-f]+$"', cmake)
        self.assertIn("rotation requires an approved primary pin", cmake)

    def test_msi_inspection_holds_verified_executable_handle(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        open_start = header.index("inline DWORD OpenCognitivaInspectionFile(")
        verify_start = header.index("inline DWORD VerifyCognitivaAuthenticode(", open_start)
        inspect_start = header.index("inline DWORD InspectCognitivaService(", verify_start)
        remove_start = header.index("inline DWORD RemoveService(", inspect_start)
        open_body = header[open_start:verify_start]
        verify_body = header[verify_start:inspect_start]
        inspect_body = header[inspect_start:remove_start]
        self.assertIn("CreateFileW(path, GENERIC_READ, FILE_SHARE_READ", open_body)
        self.assertIn("FILE_FLAG_OPEN_REPARSE_POINT", open_body)
        self.assertIn("INVALID_HANDLE_VALUE", open_body)
        self.assertIn("GetFileInformationByHandle(file.get()", open_body)
        self.assertIn("FILE_ATTRIBUTE_REPARSE_POINT", open_body)
        self.assertIn("file.hFile = file_handle;", verify_body)
        self.assertIn("FileHandle file(nullptr, CloseHandle);", inspect_body)
        self.assertLess(
            inspect_body.index("OpenCognitivaInspectionFile("),
            inspect_body.index("VerifyCognitivaAuthenticode("),
        )
        self.assertLess(
            inspect_body.index("VerifyCognitivaAuthenticode("),
            inspect_body.index("OpenSCManagerW("),
        )
        self.assertIn(
            "VerifyCognitivaAuthenticode(expected_executable, file.get())",
            inspect_body,
        )

    def test_read_only_inspection_detects_scm_configuration_changes(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("struct CognitivaServiceSnapshot {")
        end = header.index("inline bool IsCognitivaExecutablePath(", start)
        source = header[start:end]
        for marker in (
            "std::wstring binary_path;",
            "std::wstring account;",
            "std::wstring load_order_group;",
            "std::vector<wchar_t> dependencies;",
            "std::vector<QUERY_SERVICE_CONFIGW> storage(",
            "ReadCognitivaServiceSnapshot(service, first)",
            "ReadCognitivaServiceSnapshot(service, second)",
            "first.binary_path != second.binary_path",
            "first.account != second.account",
            "first.load_order_group != second.load_order_group",
            "first.dependencies != second.dependencies",
            "first.service_type != second.service_type",
            "first.start_type != second.start_type",
            "first.error_control != second.error_control",
            "return ERROR_RETRY;",
        ):
            self.assertIn(marker, source)
        self.assertLess(
            source.index("ReadCognitivaServiceSnapshot(service, first)"),
            source.index("ReadCognitivaServiceSnapshot(service, second)"),
        )
        inspect = header[header.index("inline DWORD InspectCognitivaService("):
                         header.index("inline DWORD RemoveService(")]
        self.assertIn("VerifyStableCognitivaServiceConfig(service.get(), expected)", inspect)
        for forbidden in ("StartServiceW(", "StopService(", "DeleteService(", "ChangeServiceConfigW("):
            self.assertNotIn(forbidden, inspect)

    def test_msi_inspection_checks_service_owner_and_dacl_without_writing(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD ReadCognitivaServiceSecurity(")
        end = header.index("inline bool IsCognitivaExecutablePath(", start)
        security = header[start:end]
        for item in (
            "QueryServiceObjectSecurity(",
            "OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION",
            "GetSecurityDescriptorOwner(",
            "WinLocalSystemSid",
            "WinBuiltinAdministratorsSid",
            "GetSecurityDescriptorDacl(",
            "IsValidAcl(dacl)",
            "GetAce(dacl, i, &ace)",
            "ACCESS_ALLOWED_ACE_TYPE",
            "MapGenericMask(&mask, &service_rights)",
            "SERVICE_CHANGE_CONFIG | SERVICE_STOP",
            "WRITE_DAC | WRITE_OWNER | DELETE",
            "ReadCognitivaServiceSecurity(service, first)",
            "ReadCognitivaServiceSecurity(service, second)",
            "first == second ? ERROR_SUCCESS : ERROR_RETRY",
        ):
            self.assertIn(item, security)
        for item in ("SetServiceObjectSecurity(", "ChangeServiceConfigW(", "SetNamedSecurityInfoW("):
            self.assertNotIn(item, security)
        inspect = header[header.index("inline DWORD InspectCognitivaService("):
                         header.index("inline DWORD RemoveService(")]
        self.assertIn("SERVICE_QUERY_CONFIG | READ_CONTROL", inspect)
        self.assertIn("VerifyStableCognitivaServiceSecurity(service.get())", inspect)
        self.assertLess(
            inspect.index("VerifyStableCognitivaServiceConfig(service.get(), expected)"),
            inspect.index("VerifyStableCognitivaServiceSecurity(service.get())"),
        )

    def test_cognitiva_service_mutations_recheck_identity_and_acl(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        helper = header[header.index("inline DWORD PrepareCognitivaServiceMutation("):
                        header.index("inline DWORD InspectCognitivaService(")]
        for item in (
            "VerifyCognitivaInspectionExecutable(executable)",
            "OpenCognitivaInspectionFile(executable, file)",
            "VerifyCognitivaAuthenticode(executable, file.get())",
            "VerifyStableCognitivaServiceConfig(service, expected)",
            "VerifyStableCognitivaServiceSecurity(service)",
        ):
            self.assertIn(item, helper)

        removal = header[header.index("inline DWORD RemoveService("):
                         header.index("inline DWORD InstallService(")]
        self.assertIn("if (verify_existing)", removal)
        self.assertIn("FileHandle verified_file(nullptr, CloseHandle);", removal)
        self.assertIn("PrepareCognitivaServiceMutation(", removal)
        self.assertIn("SERVICE_QUERY_CONFIG | READ_CONTROL", removal)
        self.assertEqual(removal.count("VerifyCognitivaMutableService("), 2)
        self.assertLess(
            removal.index("PrepareCognitivaServiceMutation("),
            removal.index("StopService(service.get())"),
        )
        self.assertLess(
            removal.rindex("VerifyCognitivaMutableService("),
            removal.index("DeleteService(service.get())"),
        )

        installation = header[header.index("inline DWORD InstallService("):
                              header.index("// This guard runs before")]
        self.assertIn("PrepareCognitivaServiceMutation(executable, verified_file)", installation)
        self.assertIn("SERVICE_QUERY_CONFIG | READ_CONTROL", installation)
        self.assertEqual(installation.count("VerifyCognitivaMutableService("), 2)
        self.assertLess(
            installation.index("PrepareCognitivaServiceMutation("),
            installation.index("CreateServiceW("),
        )
        self.assertLess(
            installation.rindex("VerifyCognitivaMutableService("),
            installation.index("StartServiceW("),
        )
        self.assertIn("if (verify_existing && created)", installation)
        self.assertIn("RollbackCreatedCognitivaService(", installation)
        self.assertIn("if (rollback_on_failure && created", installation)

    def test_cognitiva_rollback_does_not_delete_unverified_service(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        helper = header[header.index("inline DWORD RollbackCreatedCognitivaService("):
                        header.index("inline DWORD InstallService(")]
        self.assertIn("VerifyCognitivaMutableService(service, expected)", helper)
        self.assertLess(
            helper.index("VerifyCognitivaMutableService(service, expected)"),
            helper.index("DeleteService(service)"),
        )
        self.assertIn("if (verified != ERROR_SUCCESS) return verified;", helper)
        installation = header[header.index("inline DWORD InstallService("):
                              header.index("// This guard runs before")]
        self.assertIn("const bool created = service != nullptr;", installation)
        pre_start = installation[installation.index("if (verify_existing && created)"):
                                 installation.index("if (StartServiceW(")]
        self.assertNotIn("DeleteService(", pre_start)
        self.assertIn("left intact", pre_start)
        rollback = installation[installation.index("if (rollback_on_failure && created"):]
        self.assertIn("if (verify_existing)", rollback)
        self.assertIn("RollbackCreatedCognitivaService(", rollback)
        self.assertIn("else if (!DeleteService(service.get()))", rollback)
        self.assertNotIn("if (!DeleteService(service.get())) {", pre_start)

    def test_cognitiva_service_failures_use_fixed_sanitized_stages(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD CognitivaServiceFailure(")
        end = header.index("inline DWORD RemoveService(", start)
        logger = header[start:end]
        self.assertIn("COGNITIVA_SERVICE stage=%ls category=%ls windows_error=%lu", logger)
        self.assertIn("if (error != ERROR_SUCCESS)", logger)
        for forbidden in ("GetCommandLineW(", "expected_executable", "binary_path",
                          "certificate", "password", "token", "FormatMessageW("):
            self.assertNotIn(forbidden, logger)
        removal = header[end:header.index("inline DWORD RollbackCreatedCognitivaService(")]
        installation = header[header.index("inline DWORD InstallService("):
                              header.index("// This guard runs before")]
        for stage in (
            "remove.preflight", "remove.scm_open", "remove.service_open",
            "remove.before_stop", "remove.stop", "remove.before_delete",
            "remove.delete",
        ):
            self.assertIn('CognitivaServiceFailure(L"' + stage + '"', removal)
        for stage in (
            "install.preflight", "install.scm_open", "install.reuse_open",
            "install.reuse_verify", "install.create", "install.created_verify",
            "install.rollback", "install.start",
        ):
            self.assertIn('CognitivaServiceFailure(L"' + stage + '"', installation)
        self.assertIn("verify_existing ? CognitivaServiceFailure", removal)
        self.assertIn("verify_existing ? CognitivaServiceFailure", installation)

    def test_cognitiva_error_classification_is_fail_closed_and_non_automatic(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("enum class CognitivaServiceFailureClass")
        end = header.index("inline DWORD RemoveService(", start)
        classifier = header[start:end]
        for marker in (
            "kRecoverable",
            "kAuthorization",
            "kAdministrative",
            "ERROR_ACCESS_DENIED",
            "ERROR_PRIVILEGE_NOT_HELD",
            "ERROR_RETRY",
            "ERROR_TIMEOUT",
            "ERROR_SERVICE_REQUEST_TIMEOUT",
            "ERROR_SERVICE_DATABASE_LOCKED",
            "ERROR_SHARING_VIOLATION",
            'std::wcscmp(stage, L"install.rollback") == 0',
            'std::wcscmp(stage, L"install.created_verify") == 0',
            'return L"recoverable";',
            'return L"authorization";',
            'return L"administrative";',
            "default:",
            "return CognitivaServiceFailureClass::kAdministrative;",
            "return error;",
        ):
            self.assertIn(marker, classifier)
        for forbidden in ("Sleep(", "StartServiceW(", "DeleteService(",
                          "CreateServiceW(", "ControlService(", "GetCommandLineW("):
            self.assertNotIn(forbidden, classifier)
        self.assertIn(
            "ClassifyCognitivaServiceError(stage, error)", classifier
        )
        self.assertIn("stage, category, error", classifier)

    def test_versioned_command_outcome_preserves_exit_code_and_redacts_arguments(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline const wchar_t* CognitivaServiceOperationLabel(")
        end = header.index("inline std::optional<DWORD> HandleCommand(", start)
        structured = header[start:end]
        for marker in (
            'return L"inspect_install";',
            'return L"inspect_removal";',
            'return L"inspect_recovery";',
            'return L"create_rollback";',
            'return L"create";',
            'return L"remove";',
            'return L"invalid";',
            "struct CognitivaServiceOutcome {",
            "DWORD windows_error;",
            "const wchar_t* evidence;",
            'return {error, operation, L"success", L"none", evidence};',
            'return {error, operation, L"failure", CognitivaServiceFailureCategory(kind),',
            'COGNITIVA_RESULT version=2 operation=%ls status=%ls ',
            "category=%ls evidence=%ls windows_error=%lu",
        ):
            self.assertIn(marker, structured)
        for forbidden in ("std::wstring(args[", "args[4]", "GetCommandLineW(",
                          "CreateServiceW(", "DeleteService("):
            self.assertNotIn(forbidden, structured)
        dispatch = header[end:]
        self.assertIn("const DWORD result = RunCommand(count, args);", dispatch)
        self.assertIn("if (IsCognitivaRunner())", dispatch)
        self.assertIn("EmitCognitivaServiceOutcome(MakeCognitivaServiceOutcome(", dispatch)
        self.assertIn("CognitivaServiceOperationLabel(count, args), result", dispatch)
        self.assertLess(
            dispatch.index("EmitCognitivaServiceOutcome("),
            dispatch.index("LocalFree(args);"),
        )
        self.assertIn("if (result != ERROR_SUCCESS && !IsCognitivaRunner())", dispatch)
        self.assertIn("return result;", dispatch)

    def test_outcome_evidence_separates_success_from_completion(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        begin = header.index("struct CognitivaServiceOutcome {")
        end = header.index("// Keep these commands in the existing runner", begin)
        outcome = header[begin:end]
        self.assertIn("CognitivaServiceOutcomeEvidence(", outcome)
        self.assertIn('if (error != ERROR_SUCCESS) return L"not_confirmed";', outcome)
        for tag in ("running_observed", "preflight_only", "snapshot_only",
                    "not_confirmed"):
            self.assertIn('L"' + tag + '"', outcome)
        for operation in ("create", "create_rollback", "inspect_install",
                          "inspect_removal", "inspect_recovery"):
            self.assertIn('L"' + operation + '"', outcome)
        self.assertIn("const wchar_t* evidence = CognitivaServiceOutcomeEvidence(operation, error);", outcome)
        self.assertIn('return {error, operation, L"success", L"none", evidence};', outcome)
        self.assertIn('COGNITIVA_RESULT version=2 operation=%ls status=%ls', outcome)
        self.assertIn("category=%ls evidence=%ls windows_error=%lu", outcome)
        self.assertNotIn("removal_confirmed", outcome)
        for forbidden in ("DeleteService(", "CreateServiceW(", "ControlService(",
                          "StartServiceW(", "GetCommandLineW("):
            self.assertNotIn(forbidden, outcome)

    def test_partial_service_outcomes_dont_claim_completed_deletion(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline void CognitivaServicePartial(")
        end = header.index("inline DWORD InstallService(", start)
        helper = header[start:end]
        self.assertIn("COGNITIVA_PARTIAL version=1 state=%ls windows_error=%lu", helper)
        self.assertIn("bool* delete_attempted = nullptr", helper)
        self.assertIn("if (delete_attempted) *delete_attempted = false;", helper)
        self.assertLess(
            helper.index("VerifyCognitivaMutableService(service, expected)"),
            helper.index("if (delete_attempted) *delete_attempted = true;"),
        )
        self.assertLess(
            helper.index("if (delete_attempted) *delete_attempted = true;"),
            helper.index("DeleteService(service)"),
        )
        install = header[end:header.index("// This guard runs before", end)]
        for state in (
            "created_unverified", "rollback_delete_failed", "rollback_refused",
            "rollback_requested", "created_start_failed", "reused_start_failed",
        ):
            self.assertIn('L"' + state + '"', install)
        self.assertIn("CognitivaServicePartial(", install)
        self.assertIn("&delete_attempted", install)
        self.assertIn("if (rollback_error != ERROR_SUCCESS)", install)
        self.assertIn("CognitivaServiceFailure(L\"install.rollback\", rollback_error)", install)
        self.assertIn("if (verify_existing && error != ERROR_SERVICE_ALREADY_RUNNING", install)
        self.assertIn("return error == ERROR_SERVICE_ALREADY_RUNNING ? ERROR_SUCCESS :", install)
        self.assertNotIn("rollback_completed", install)
        self.assertNotIn("rollback_succeeded", install)

    def test_running_and_stopping_transitions_are_bounded_and_progress_aware(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        start = header.index("inline DWORD WaitForCognitivaServiceState(")
        end = header.index("inline DWORD RemoveService(", start)
        observer = header[start:end]
        for marker in (
            "QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO,",
            "state.dwCurrentState == desired_state",
            "state.dwCurrentState != pending_state",
            "state.dwCurrentState != alternative_pending_state",
            "state.dwCheckPoint != checkpoint",
            "state.dwWaitHint",
            "now - started >= kStopTimeoutMilliseconds",
            "now - progress_at >= stall_limit",
            "Sleep(static_cast<DWORD>(remaining < poll ? remaining : poll))",
            "return ERROR_TIMEOUT;",
            "SERVICE_RUNNING",
            "SERVICE_START_PENDING",
            "SERVICE_CONTINUE_PENDING",
            "SERVICE_STOPPED",
            "SERVICE_STOP_PENDING",
            "inline DWORD StopCognitivaService(",
        ):
            self.assertIn(marker, observer)
        for forbidden in ("CreateServiceW(", "DeleteService(",
                          "ChangeServiceConfigW("):
            self.assertNotIn(forbidden, observer)
        self.assertEqual(observer.count("ControlService("), 1)
        self.assertIn("return WaitForCognitivaServiceState(", observer)
        removal = header[end:header.index("inline DWORD RollbackCreatedCognitivaService(")]
        self.assertIn("StopCognitivaService(service.get()) : StopService(service.get())", removal)
        self.assertIn('CognitivaServicePartial(L"stopped_confirmed", ERROR_SUCCESS)', removal)
        self.assertIn('CognitivaServicePartial(L"delete_requested", ERROR_SUCCESS)', removal)
        self.assertIn('CognitivaServicePartial(L"delete_pending", error)', removal)
        self.assertLess(
            removal.index('CognitivaServicePartial(L"stopped_confirmed"'),
            removal.index("DeleteService(service.get())"),
        )
        self.assertNotIn('L"delete_completed"', removal)
        install = header[header.index("inline DWORD InstallService("):
                         header.index("// This guard runs before")]
        self.assertIn("SERVICE_QUERY_STATUS | SERVICE_QUERY_CONFIG | READ_CONTROL", install)
        self.assertIn("const DWORD observed = VerifyCognitivaServiceRunning(service.get())", install)
        self.assertIn('CognitivaServicePartial(L"start_unconfirmed", observed)', install)
        self.assertIn('CognitivaServicePartial(L"existing_run_unconfirmed", observed)', install)
        self.assertIn('CognitivaServiceFailure(L"install.start_observation", observed)', install)
        self.assertIn('CognitivaServiceFailure(L"install.existing_observation", observed)', install)

    def test_recovery_inspection_compares_bounded_read_only_snapshots(self):
        header = (ROOT / "flutter/windows/runner/service_control.h").read_text(
            encoding="utf-8"
        )
        begin = header.index("inline const wchar_t* CognitivaRecoveryStateLabel(")
        end = header.index("// Fixed stage identifiers only:", begin)
        probe = header[begin:end]
        for marker in (
            "inline DWORD InspectCognitivaRecovery(",
            "InspectCognitivaService(name, executable, false)",
            "SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS |",
            "VerifyStableCognitivaServiceConfig(service.get(), expected)",
            "VerifyStableCognitivaServiceSecurity(service.get())",
            "SERVICE_STATUS_PROCESS first{};",
            "SERVICE_STATUS_PROCESS second{};",
            "constexpr DWORD kRecoveryObservationMilliseconds = 200;",
            "Sleep(kRecoveryObservationMilliseconds);",
            "final_config",
            "final_security",
            "first.dwCurrentState != second.dwCurrentState",
            "first.dwCheckPoint != second.dwCheckPoint",
            'L"state_changed"',
            'L"checkpoint_changed"',
            'L"unchanged"',
            "COGNITIVA_RECOVERY version=2 state=%ls previous_state=%ls",
            "trend=%ls action=%ls checkpoint=%lu previous_checkpoint=%lu",
            "wait_hint_ms=%lu observation_ms=%lu",
            'L"observe_or_review"',
            'L"manual_review"',
            'return L"unknown";',
        ):
            self.assertIn(marker, probe)
        self.assertEqual(
            probe.count("QueryServiceStatusEx(service.get(), SC_STATUS_PROCESS_INFO,"), 2
        )
        for forbidden in ("ControlService(", "StartServiceW(", "DeleteService(",
                          "CreateServiceW(", "ChangeServiceConfigW("):
            self.assertNotIn(forbidden, probe)
        dispatch = header[header.index("inline DWORD RunCommand("):
                          header.index("inline const wchar_t* CognitivaServiceOperationLabel(")]
        self.assertIn('operation == L"inspect-recovery"', dispatch)
        self.assertIn("InspectCognitivaRecovery(args[3], args[4])", dispatch)
        self.assertIn("IsCognitivaRunner() && count == kInstallArgumentCount", dispatch)

    def test_missing_guard_is_rejected(self):
        with self.assertRaises(ValueError):
            branded_window_block('if (app_name == L"CognitivaRemote") {}')
        with self.assertRaises(ValueError):
            branded_window_block(START + '\n' + '// Uri links dispatch')


if __name__ == "__main__":
    unittest.main()
