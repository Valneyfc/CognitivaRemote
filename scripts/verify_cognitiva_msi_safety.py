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
    package_wxs = source("res/msi/Package/Package.wxs")
    regs_wxs = source("res/msi/Package/Components/Regs.wxs")
    preprocess = source("res/msi/preprocess.py")
    native = source("flutter/windows/runner/main.cpp")
    windows = source("src/platform/windows.rs")
    ownership_manifest = source("src/platform/windows/ownership_manifest.rs")
    build = source("build.py")
    broker = source("src/privacy_mode/win_topmost_window.rs")
    core = source("src/core_main.rs")
    cargo = source("Cargo.toml")
    common = source("src/common.rs")
    updater = source("src/updater.rs")
    runner_cmake = source("flutter/windows/runner/CMakeLists.txt")
    service_control = source("flutter/windows/runner/service_control.h")

    problems = []
    # Migration of legacy MSI/EXE uninstall entries must not remove entries
    # owned by another RustDesk installation in the branded distribution.
    for component_id in (
        "Product.Registry.RemoveLegacyUninstall64",
        "Product.Registry.RemoveLegacyUninstall32",
    ):
        component = re.search(
            rf'<Component\b[^>]*\bId="{re.escape(component_id)}"[^>]*>',
            regs_wxs,
        )
        if not component or (
            not re.search(
                r'Condition="[^"]*\$\(var\.Product\)[^"]*&lt;&gt;[^"]*CognitivaRemote',
                component.group(0),
            )
        ):
            problems.append(f"Unscoped MSI legacy registry deletion: {component_id}")

    # Generated payload components must not take random GUIDs or depend on the
    # order in which os.walk/glob enumerates files on a build host.
    if not (
        "rustdesk-msi-generated-file/" in preprocess
        and "relative.casefold()" in preprocess
        and 'Guid="{file_guid}"' in preprocess
        and 'Guid="{uuid.uuid4()}"' not in preprocess
    ):
        problems.append("Generated MSI payload components do not have stable GUIDs")

    # Pending EXE updates may have partially copied files. Recovery inspection
    # is read-only, bounded, and refuses redirected or malformed paths.
    if not (
        'pub(super) fn diagnose_partial_update(root: &Path)' in ownership_manifest
        and 'pub(super) struct RecoveryDiagnosis' in ownership_manifest
        and 'diagnosis.missing += 1' in ownership_manifest
        and 'diagnosis.mismatched += 1' in ownership_manifest
        and 'diagnosis.unreadable += 1' in ownership_manifest
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in ownership_manifest
        and 'expected_total > MAX_BYTES' in ownership_manifest
        and 'files.len() > MAX_FILES' in ownership_manifest
        and 'fs::remove_dir_all' not in ownership_manifest
        and 'fs::remove_file' not in ownership_manifest
        and 'ownership_manifest::diagnose_partial_update(std::path::Path::new(&path))' in windows
        and 'only a new verified update can repair the payload' in windows
    ):
        problems.append("Cognitiva interrupted update read-only recovery diagnostics are missing")

    # A source-payload manifest must be generated BEFORE EXE installation,
    # staged as a protected handoff file and copied into the branded install
    # directory. This is an inventory snapshot, never deletion authority.
    if not (
        'mod ownership_manifest;' in windows
        and 'ownership_manifest::build_source_manifest(source_dir, std::path::Path::new(&src_exe))?' in windows
        and 'installer_files::ProtectedInstallFile::new(' in windows
        and 'installer_handoff::directory::path()?.with_extension("json")' in windows
        and 'copy_ownership_manifest' in windows
        and 'ownership_manifest::MANIFEST_FILE' in windows
        and 'staged_files.push(file);' in windows
        and 'pub(super) fn build_source_manifest(' in ownership_manifest
        and 'Sha256::new()' in ownership_manifest
        and 'serde_json::to_vec_pretty(&manifest)?' in ownership_manifest
        and '"kind": "source-payload-snapshot"' in ownership_manifest
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in ownership_manifest
        and 'MAX_FILES' in ownership_manifest
        and 'MAX_BYTES' in ownership_manifest
        and 'fs::remove_file' not in ownership_manifest
        and 'fs::remove_dir_all' not in ownership_manifest
    ):
        problems.append("Cognitiva EXE ownership manifest source snapshot is missing or unsafe")

    # The update executable can have a package-specific filename. The EXE
    # installer renames it to CognitivaRemote.exe, so manifests must record
    # the destination name rather than incorrectly hashing an absent path.
    if not (
        'pub(super) fn build_source_manifest(source_dir: &Path, source_exe: &Path)' in ownership_manifest
        and 'source_exe.parent() != Some(source_dir)' in ownership_manifest
        and 'rename_source_exe' in ownership_manifest
        and '"CognitivaRemote.exe".to_owned()' in ownership_manifest
        and '!normalized_paths.insert(relative.to_lowercase())' in ownership_manifest
        and 'source_exe_name != std::ffi::OsStr::new("CognitivaRemote.exe")' in ownership_manifest
    ):
        problems.append("Cognitiva source EXE rename is not safely represented in its manifest")

    # A successful EXE handoff must be followed by a read-only comparison
    # of the installed files to the staged SHA-256 source snapshot. This does
    # not authorize removal and does not cover subsequent updates.
    if not (
        'pub(super) fn verify_installed_payload(root: &Path)' in ownership_manifest
        and 'check_regular_ancestors(&file_path, root)?' in ownership_manifest
        and 'fs::symlink_metadata(&file_path)?' in ownership_manifest
        and 'expected_hash.to_ascii_lowercase()' in ownership_manifest
        and 'manifest["total_bytes"].as_u64()' in ownership_manifest
        and 'MAX_FILES' in ownership_manifest
        and 'MAX_BYTES' in ownership_manifest
        and 'HashSet' in ownership_manifest
        and 'ownership_manifest::verify_installed_payload(' in windows
        and 'result.files_verified' in windows
        and 'result.bytes_verified' in windows
    ):
        problems.append("Cognitiva installed payload SHA-256 verification is not integrated")

    # Reject destination reparse points and type conflicts BEFORE a Cognitiva
    # EXE upgrade attempts an elevated file copy or service interruption.
    if not (
        'pub(super) fn preflight_update_destination(root: &Path, manifest_bytes: &[u8])' in ownership_manifest
        and 'check_regular_ancestors(root, root)?;' in ownership_manifest
        and 'let target = root.join(relative_path);' in ownership_manifest
        and 'fs::symlink_metadata(path)' in ownership_manifest
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in ownership_manifest
        and 'Cognitiva update target conflicts with a non-file' in ownership_manifest
        and 'Cognitiva update target has a non-directory parent' in ownership_manifest
        and 'fs::remove_file' not in ownership_manifest
        and 'fs::remove_dir_all' not in ownership_manifest
    ):
        problems.append("Cognitiva update destination preflight missing or unsafe")

    # The source manifest records the renamed installed EXE, so it does not
    # cover the intermediate original filename or the separately copied broker.
    # Both are elevated write targets and must be checked before the handoff.
    if not (
        'pub(super) fn preflight_update_auxiliary_destinations(' in ownership_manifest
        and 'root.join(name), root.join(broker)' in ownership_manifest
        and 'source_exe.extension()' in ownership_manifest
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in ownership_manifest
        and 'Cognitiva update auxiliary target conflicts with a non-file' in ownership_manifest
        and 'ownership_manifest::preflight_update_auxiliary_destinations(' in windows
        and 'win_topmost_window::INJECTED_PROCESS_EXE' in windows
    ):
        problems.append("Cognitiva update auxiliary EXE and broker targets are not preflighted")

    # An invalid payload or denied UAC prompt must not terminate Cognitiva
    # windows. Process shutdown is performed only in the elevated BAT.
    update_start = windows.find("pub fn update_me(debug: bool) -> ResultType<()> {")
    update_end = windows.find("fn normalize_msi_product_code(", update_start)
    update_body = windows[update_start:update_end] if update_end > update_start >= 0 else ""
    staging_index = update_body.find('Some(installer_files::ProtectedInstallFile::new(&staging_path, &bytes)?)')
    kill_guard_index = update_body.find('if !(cfg!(feature = "cognitiva-remote") && app_name == "CognitivaRemote")')
    elevated_kill_index = update_body.find('taskkill /F /IM {app_name}.exe{filter}')
    if not (
        staging_index >= 0
        and kill_guard_index > staging_index
        and elevated_kill_index > kill_guard_index
        and 'kill_process_by_pids(&app_exe_name, main_window_pids)?;' in update_body[kill_guard_index:elevated_kill_index]
        and 'kill_process_by_pids(&app_exe_name, tray_pids)?;' in update_body[kill_guard_index:elevated_kill_index]
    ):
        problems.append("Cognitiva updater shuts down UI before staging and elevation")

    # A Cognitiva partial update must not launch an unchecked payload.
    # Restart of service / UI is only allowed after manifest verification,
    # checked version writes, and the UpdatePending marker clear.
    update_start = windows.find("pub fn update_me(debug: bool) -> ResultType<()> {")
    update_end = windows.find("fn normalize_msi_product_code(", update_start)
    update_body = windows[update_start:update_end] if update_end > update_start >= 0 else ""
    if not (
        'let (early_service_restart, deferred_service_restart)' in update_body
        and '(String::new(), restore_service_cmd)' in update_body
        and '{early_service_restart}' in update_body
        and '{restore_service_cmd}' not in update_body
        and 'let allow_ui_restore = Arc::new(std::sync::atomic::AtomicBool::new(false));' in update_body
        and 'if cognitiva_update && !restore_when_committed.load(Ordering::SeqCst)' in update_body
        and 'format!("{deferred_service_restart} || exit /b 28")' in update_body
        and 'reg delete {subkey} /v UpdatePending /f || exit /b 27' in update_body
        and update_body.find('format!("{deferred_service_restart} || exit /b 28")')
            < update_body.find('reg delete {subkey} /v UpdatePending /f || exit /b 27')
        and update_body.find('reg delete {subkey} /v UpdatePending /f || exit /b 27')
            < update_body.find('allow_ui_restore.store(true, Ordering::SeqCst);')
        and update_body.find('ownership_manifest::verify_installed_payload(')
            < update_body.find('format!("{deferred_service_restart} || exit /b 28")')
    ):
        problems.append("Cognitiva EXE update restarts unverified files or loses pending-state recovery")

    # A failed update may reactivate the original service/UI ONLY when the
    # entire old payload and manifest digest still match the pre-update state.
    # This is not rollback and must never clear the pending update marker.
    if not (
        'pub(super) fn verified_installed_baseline_digest(root: &Path)' in ownership_manifest
        and 'verify_installed_payload(root)?;' in ownership_manifest
        and 'let previous_baseline_digest = if app_name == "CognitivaRemote"' in update_body
        and 'get_reg_of(&subkey, "UpdatePending").is_empty()' in update_body
        and 'ownership_manifest::verified_installed_baseline_digest(' in update_body
        and 'if let Err(error) = first_stage {' in update_body
        and 'Ok(ref digest) if digest == previous_digest' in update_body
        and 'sc start CognitivaRemote || exit /b 29' in update_body
        and 'return Err(error);' in update_body
        and update_body.find('if let Err(error) = first_stage {')
            < update_body.find('sc start CognitivaRemote || exit /b 29')
        and 'fs::remove_dir_all' not in ownership_manifest
        and 'fs::remove_file' not in ownership_manifest
    ):
        problems.append("Cognitiva failed EXE update cannot safely retain its verified original service")

    # Persist a previously verified baseline before setting UpdatePending.
    # Retries of an interrupted transaction must preserve the old reference;
    # diagnostics are read-only and never silently restart or delete files.
    inspect_start = windows.find("fn inspect_cognitiva_pending_update()")
    inspect_end = windows.find("pub fn bootstrap() -> bool {", inspect_start)
    inspect_body = windows[inspect_start:inspect_end] if inspect_end > inspect_start >= 0 else ""
    if not (
        'UpdatePreviousManifestSha256' in update_body
        and 'previous_baseline_digest.as_ref()' in update_body
        and 'get_reg_of(&subkey, "UpdatePending").is_empty()' in update_body
        and 'reg add {subkey} /f /v UpdatePending /t REG_SZ /d 1 || exit /b 26' in update_body
        and update_body.find('let baseline_record = if let Some(digest)')
            < update_body.find('reg add {subkey} /f /v UpdatePending /t REG_SZ /d 1 || exit /b 26')
        and 'UpdatePreviousManifestSha256 /f > nul 2>&1' in update_body
        and 'get_reg_of(&subkey, "UpdatePreviousManifestSha256")' in inspect_body
        and 'ownership_manifest::verified_installed_baseline_digest(' in inspect_body
        and 'operator verification is required before resuming services' in inspect_body
    ):
        problems.append("Cognitiva interrupted update lacks persistent verified baseline diagnostics")

    # Verified temporary recovery inputs: copy only the branded executable
    # and its previously validated manifest into protected handoff staging.
    # They are NOT persistent and must never be automatically restored.
    if not (
        'pub(super) fn verified_original_exe_sha256(root: &Path)' in ownership_manifest
        and 'verify_installed_payload(root)?;' in ownership_manifest
        and 'Some("CognitivaRemote.exe")' in ownership_manifest
        and 'let previous_staged_files = if app_name == "CognitivaRemote"' in update_body
        and 'ownership_manifest::verified_original_exe_sha256(root)?' in update_body
        and 'installer_files::ProtectedInstallFile::copy_verified(' in update_body
        and 'root.join("CognitivaRemote.exe")' in update_body
        and '&root.join(ownership_manifest::MANIFEST_FILE)' in update_body
        and 'files.extend(previous_staged_files);' in update_body
        and 'Vec::new()' in update_body
        and 'fs::remove_file' not in ownership_manifest
        and 'fs::remove_dir_all' not in ownership_manifest
    ):
        problems.append("Cognitiva temporary recovery inputs are not individually verified")

    # Durable EXE+manifest recovery pair must be created with the protected
    # Windows staging ACL, verified by SHA-256, recorded only for Cognitiva,
    # and diagnosed without automatic restoration or recursive deletion.
    installer_files = source("src/platform/windows/installer_files.rs")
    staging = source("src/platform/windows/installer_files/staging.rs")
    if not (
        'pub(super) fn preserve_verified_recovery_pair(' in installer_files
        and 'staging::StagingDirectory::new(&backup_path)?' in installer_files
        and 'create_protected_file(&dest_path)?' in installer_files
        and 'crate::update_hash::verify_sha256_reader(&mut target, expected)' in installer_files
        and 'backup.persist();' in installer_files
        and 'pub(super) fn persist(&mut self)' in staging
        and 'if self.persistent {' in staging
        and 'pub(super) fn verify_persisted_recovery_pair(' in ownership_manifest
        and 'Cognitiva recovery executable SHA-256 differs' in ownership_manifest
        and 'let persistent_recovery_path = if app_name == "CognitivaRemote"' in update_body
        and 'installer_files::preserve_verified_recovery_pair(original, &exe_sha, baseline_sha)' in update_body
        and 'UpdateRecoveryPath' in update_body
        and update_body.find('UpdateRecoveryPath /t REG_SZ')
            < update_body.find('UpdatePending /t REG_SZ')
        and 'get_reg_of(&subkey, "UpdateRecoveryPath")' in inspect_body
        and 'ownership_manifest::verify_persisted_recovery_pair(' in inspect_body
        and 'fs::remove_dir_all' not in ownership_manifest
    ):
        problems.append("Cognitiva durable recovery pair is missing or not verified")

    # The EXE updater must stage a NEW manifest, copy it after payload files
    # and only then write version metadata. MSI upgrades remain a separate path.
    update_start = windows.find("pub fn update_me(debug: bool) -> ResultType<()> {")
    update_end = windows.find("fn normalize_msi_product_code(", update_start)
    update_body = (
        windows[update_start:update_end]
        if update_start >= 0 and update_end > update_start else ""
    )
    if not (
        'is_msi != Some(false)' in update_body
        and 'ownership_manifest::build_source_manifest(source_dir, std::path::Path::new(&src_exe))?' in update_body
        and 'ownership_manifest::preflight_update_destination(' in update_body
        and 'ownership_manifest::preflight_update_auxiliary_destinations(' in update_body
        and update_body.find('ownership_manifest::preflight_update_auxiliary_destinations(')
            < update_body.find('let staging_path = installer_handoff::directory::path()?.with_extension("json");')
        and update_body.find('ownership_manifest::preflight_update_destination(')
            < update_body.find('let staging_path = installer_handoff::directory::path()?.with_extension("json");')
        and 'installer_files::ProtectedInstallFile::new(&staging_path, &bytes)?' in update_body
        and 'let copy_update_manifest = if let Some(file)' in update_body
        and 'ownership_manifest::MANIFEST_FILE' in update_body
        and 'let update_files = update_manifest_file.into_iter().collect::<Vec<_>>();' in update_body
        and 'files: update_files' in update_body
        and 'ownership_manifest::verify_installed_payload(' in update_body
        and update_body.find('{copy_exe}') < update_body.find('{copy_update_manifest}')
        < update_body.find('{early_registry_update}')
        and 'deferred_registry_update' in update_body
        and update_body.find('ownership_manifest::verify_installed_payload(')
        < update_body.find('run_cmds(checked_registry_commands, debug, "update_registry")?;')
    ):
        problems.append("Cognitiva EXE updater does not safely refresh its payload manifest")

    # Keep a durable, branded update-pending marker if any payload copy,
    # SHA-256 verification, or version metadata write fails. Retries must be
    # visible, and only the final successful registry commit may clear it.
    if not (
        'match get_reg_of(&subkey, "UpdatePending").as_str()' in update_body
        and 'Cognitiva Remote update blocked: unexpected persisted update state' in update_body
        and 'let begin_update_marker =' in update_body
        and 'reg add {subkey} /f /v UpdatePending /t REG_SZ /d 1 || exit /b 26' in update_body
        and '{begin_update_marker}' in update_body
        and 'reg delete {subkey} /v UpdatePending /f || exit /b 27' in update_body
        and update_body.find('{begin_update_marker}') < update_body.find('sc stop {app_name}')
        and update_body.find('ownership_manifest::verify_installed_payload(')
            < update_body.find('reg delete {subkey} /v UpdatePending /f')
        and update_body.find('format!("{line} || exit /b 25")')
            < update_body.find('reg delete {subkey} /v UpdatePending /f')
    ):
        problems.append("Cognitiva update pending marker is not reliably preserved on failure")

    # At each Windows startup, inspect interrupted updates in read-only mode:
    # check the owned install record and its SHA-256 payload before logging
    # either a consistent-but-uncommitted state or an integrity failure.
    inspect_start = windows.find("fn inspect_cognitiva_pending_update()")
    inspect_end = windows.find("pub fn bootstrap() -> bool {", inspect_start)
    inspect_body = (
        windows[inspect_start:inspect_end]
        if inspect_start >= 0 and inspect_end > inspect_start else ""
    )
    if not (
        'inspect_cognitiva_pending_update();' in windows
        and 'if crate::get_app_name() != "CognitivaRemote"' in inspect_body
        and 'get_reg_of(&subkey, "UpdatePending")' in inspect_body
        and 'if marker.is_empty()' in inspect_body
        and 'if marker != "1"' in inspect_body
        and 'verify_cognitiva_own_installation()' in inspect_body
        and 'ownership_manifest::verify_installed_payload(' in inspect_body
        and 'registry version commit remains unconfirmed' in inspect_body
        and 'pending update payload is not verified' in inspect_body
        and 'std::fs::remove_file' not in inspect_body
        and 'std::fs::remove_dir_all' not in inspect_body
    ):
        problems.append("Cognitiva startup does not safely diagnose interrupted EXE updates")

    # XCOPY /C silently ignores errors. For the Cognitiva distribution
    # copying a payload, broker or renamed EXE must exit with a nonzero code;
    # Windows version registry entries are deferred until SHA-256 validation.
    if not (
        'main_exe = main_exe.replace(" /C /I ", " /I ");' in windows
        and 'main_exe.push_str("\\r\\nif errorlevel 1 exit /b 21");' in windows
        and 'broker_copy_check = " || exit /b 22";' in windows
        and '" || exit /b 23"' in windows
        and 'let (early_registry_update, deferred_registry_update)' in update_body
        and 'if !deferred_registry_update.is_empty()' in update_body
        and 'format!("{line} || exit /b 25")' in update_body
        and 'run_cmds(checked_registry_commands, debug, "update_registry")?;' in update_body
    ):
        problems.append("Cognitiva EXE copy/update does not fail closed or defers version incorrectly")

    # XCOPY does not record payload ownership. The Cognitiva uninstall can
    # inventory residues, but must not delete unproven files or follow links.
    inventory_start = windows.find("fn inventory_cognitiva_residual_files()")
    inventory_end = windows.find("fn verify_cognitiva_own_installation()", inventory_start)
    inventory_body = (
        windows[inventory_start:inventory_end]
        if inventory_start >= 0 and inventory_end > inventory_start else ""
    )
    if not (
        'verify_cognitiva_own_installation()?;' in inventory_body
        and 'std::fs::read_dir(&dir)?' in inventory_body
        and 'std::fs::symlink_metadata(item.path())?' in inventory_body
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in inventory_body
        and 'MAX_INVENTORY_ENTRIES' in inventory_body
        and 'inventory_cognitiva_residual_files()?;' in windows
        and 'std::fs::remove_dir_all' not in inventory_body
        and 'std::fs::remove_file' not in inventory_body
    ):
        problems.append("Cognitiva residual inventory is missing or unsafe")

    # Even with reparse-point checks, a cmd.exe "rd /s /q" can race against
    # path replacement. The branded EXE must never emit recursive deletion
    # from its uninstall format template. Residual files are intentional until
    # a handle-based cleanup can establish ownership safely.
    uninstall_start = windows.find("fn get_uninstall(kill_self: bool, uninstall_printer: bool)")
    uninstall_end = windows.find("pub fn uninstall_me(", uninstall_start)
    uninstall_body = (
        windows[uninstall_start:uninstall_end]
        if uninstall_start >= 0 and uninstall_end > uninstall_start else ""
    )
    if not (
        'let (remove_install_tree, remove_start_menu_tree)' in uninstall_body
        and 'cfg!(feature = "cognitiva-remote")' in uninstall_body
        and 'crate::get_app_name() == "CognitivaRemote"' in uninstall_body
        and '{remove_install_tree}' in uninstall_body
        and '{remove_start_menu_tree}' in uninstall_body
        and 'rd /s /q' in uninstall_body
        and 'residual files require a verified cleanup' in uninstall_body
        and '    if exist \\"{path}\\" rd /s /q' not in uninstall_body
    ):
        problems.append("Cognitiva EXE recursive uninstall deletion is not safely disabled")

    # Standalone administrative entrypoints must validate the Cognitiva
    # installation record, not merely use a default installation directory.
    ownership_checks = (
        ("run_before_uninstall", "pub fn run_before_uninstall() -> ResultType<()> {"),
        ("update_me", "pub fn update_me(debug: bool) -> ResultType<()> {"),
        ("get_uninstall", "fn get_uninstall(kill_self: bool, uninstall_printer: bool) -> ResultType<String> {"),
        ("uninstall_service", "pub fn uninstall_service(show_new_window: bool, _: bool) -> bool {"),
        ("install_service", "pub fn install_service() -> bool {"),
    )
    for label, signature in ownership_checks:
        position = windows.find(signature)
        prefix = windows[position:position + 600] if position >= 0 else ""
        if position < 0 or "verify_cognitiva_own_installation()" not in prefix:
            problems.append(f"Cognitiva administrative ownership check missing: {label}")
    if not (
        'fn verify_cognitiva_own_installation() -> ResultType<()>' in windows
        and 'get_reg_of(&key, "InstallLocation")' in windows
        and 'let installed_exe = install_dir.join("CognitivaRemote.exe");' in windows
        and 'std::fs::symlink_metadata(&installed_exe)?' in windows
        and 'FILE_ATTRIBUTE_REPARSE_POINT' in windows
        and 'for ancestor in install_dir.ancestors()' in windows
        and 'install_dir.is_absolute()' in windows
        and 'std::path::Component::ParentDir' in windows
    ):
        problems.append("Cognitiva installation ownership verifier missing")

    # Do not override Windows SAS security policy in the Cognitiva runtime.
    # The branded path may only invoke SendSAS under an already-permissive
    # services policy, and must return before the legacy registry write path.
    sas_start = windows.find("pub fn send_sas() {")
    sas_end = windows.find("lazy_static::lazy_static!", sas_start)
    sas_body = windows[sas_start:sas_end] if sas_start >= 0 and sas_end > sas_start else ""
    if not (
        'if crate::get_app_name() == "CognitivaRemote"' in sas_body
        and 'KEY_READ,' in sas_body
        and 'Ok(1 | 3) => unsafe' in sas_body
        and 'SendSAS(FALSE);' in sas_body
        and 'return;' in sas_body.split('unsafe {\n        log::info!("SAS received");', 1)[0]
    ):
        problems.append("Cognitiva SAS runtime does not respect existing Windows policy")

    cert_start = windows.find("pub fn uninstall_cert() -> ResultType<()> {")
    cert_end = windows.find("mod cert {", cert_start)
    cert_body = windows[cert_start:cert_end] if cert_start >= 0 and cert_end > cert_start else ""
    if not (
        'if crate::get_app_name() == "CognitivaRemote"' in cert_body
        and 'return Ok(());' in cert_body
        and 'cert::uninstall_cert()' in cert_body
    ):
        problems.append("Cognitiva may remove shared RustDesk test certificates")

    # Direct administrative CLI entrypoints can run independently of the MSI
    # or EXE installation scripts; block all shared driver changes at dispatch.
    for option in (
        "--install-idd",
        "--uninstall-amyuni-idd",
        "--install-remote-printer",
        "--uninstall-remote-printer",
    ):
        start = core.find(f'args[0] == "{option}"')
        if start < 0 or not all(
            item in core[start:start + 510]
            for item in (
                'feature = "cognitiva-remote"',
                'crate::get_app_name() == "CognitivaRemote"',
                'return None;',
            )
        ):
            problems.append(f"Unprotected Cognitiva shared-driver CLI: {option}")

    if not (
        'let set_sas_policy = if cfg!(feature = "cognitiva-remote")' in windows
        and '{set_sas_policy}' in windows
        and 'uninstall_amyuni_idd=if cfg!(feature = "cognitiva-remote")' in windows
        and 'if cfg!(feature = "cognitiva-remote") && app_name == "CognitivaRemote"' in windows
        and 'if uninstall_printer' in windows
        and '&& !(cfg!(feature = "cognitiva-remote")' in windows
    ):
        problems.append("Cognitiva EXE install/update/uninstall still changes shared drivers or SAS policy")

    # The Windows EXE installation path must be safe on first installation;
    # unlike upgrades, no own uninstall registry entry exists yet. The EXE
    # must also avoid installing or removing an upstream shared printer driver.
    if not (
        'get_reg_of(&get_valid_subkey(), "InstallLocation").is_empty()' in windows
        and 'let uninstall_str = get_uninstall(false, false)?;' in windows
        and 'let install_remote_printer = if cfg!(feature = "cognitiva-remote")' in windows
        and '&& crate::get_app_name() == "CognitivaRemote"' in windows
        and 'String::new()' in windows
    ):
        problems.append("Cognitiva EXE first-install or shared-printer safeguard missing")

    # The legacy cleanup action recursively removes generated files from the
    # installation directory. Do not run it for the branded distribution until
    # that directory's ownership and cleanup scope have been reviewed.
    for action in ("RemoveRuntimeGeneratedFiles", "RemoveRuntimeGeneratedFiles.SetParam"):
        match = re.search(
            rf'<Custom Action="{re.escape(action)}"[^>]*Condition="([^"]+)"',
            msi,
        )
        if not match or not (
            '$(var.Product)' in match.group(1)
            and '&lt;&gt;' in match.group(1)
            and 'CognitivaRemote' in match.group(1)
        ):
            problems.append(f"Unscoped MSI generated-file cleanup: {action}")

    # Existing MSI custom actions use unverified service names and process
    # filenames. Keep them disabled for Cognitiva until per-installation
    # ownership checks are implemented in the MSI custom action itself.
    for action in (
        "CreateStartService",
        "CreateStartService.SetParam",
        "TryStopDeleteService",
        "TryStopDeleteService.SetParam",
        "TerminateProcesses",
        "TerminateProcesses.SetParam",
        "TerminateBrokers",
        "TerminateBrokers.SetParam",
    ):
        match = re.search(
            rf'<Custom Action="{re.escape(action)}"[^>]*Condition="([^"]+)"',
            msi,
        )
        if not match or not all(
            marker in match.group(1)
            for marker in ('$(var.Product)', '&lt;&gt;', 'CognitivaRemote')
        ):
            problems.append(f"Unverified Cognitiva MSI service/process action: {action}")

    # Staged MSI-to-runner probes must remain impossible to execute until
    # installation/removal transaction ownership and sequencing are reviewed.
    # This checks declarations AND sequence conditions, not runtime behavior.
    for action, operation, placement in (
        ("CognitivaInspectServiceForInstall", "inspect-for-install", 'After="InstallFiles"'),
        ("CognitivaInspectServiceForRemoval", "inspect-for-removal", 'Before="RemoveFiles"'),
    ):
        declaration = re.search(
            rf'<CustomAction\s+Id="{action}"[^>]*>', msi, re.S
        )
        sequence = re.search(
            rf'<Custom\s+Action="{action}"[^>]*>', msi, re.S
        )
        if not declaration or not sequence or not all(
            marker in declaration.group(0) for marker in (
                'FileRef="App.exe"',
                f'--service-control {operation}',
                '&quot;CognitivaRemote&quot;',
                '[INSTALLFOLDER_INNER]CognitivaRemote.exe',
                'Return="check"',
            )
        ) or not all(
            marker in sequence.group(0) for marker in (
                placement, 'Condition="0"'
            )
        ):
            problems.append(f"Cognitiva MSI read-only service probe is missing or enabled: {action}")

    # Re-running the WiX preprocessor must not produce different component
    # GUIDs for the same product and component Id.
    if not (
        "id_match.group(1).casefold()" in preprocess
        and "relative_path.casefold()" in preprocess
        and "uuid.uuid5(uuid.NAMESPACE_URL, identity)" in preprocess
        and 'start_marker = "<!--$AutoComonentStart$-->"' in preprocess
        and 'end_marker = "<!--$AutoComponentEnd$-->"' in preprocess
        and "component_tag.sub(rewrite_component, content[:start])" in preprocess
        and "original_guid" not in preprocess[
            preprocess.index("def replace_component_guids_in_wxs("):
            preprocess.index('if __name__ == "__main__":')
        ]
    ):
        problems.append("Branded MSI component GUIDs are not derived from stable component IDs")
    # Shared Windows components can belong to an existing RustDesk install.
    # Their installation/removal must remain disabled for the Cognitiva MSI
    # until ownership and coexistence have been tested.
    shared_actions = (
        "InstallPrinter",
        "InstallPrinter.SetParam",
        "UninstallPrinter",
        "UninstallPrinter.SetParam",
        "RemoveAmyuniIdd",
        "RemoveAmyuniIdd.SetParam",
        "AddRegSoftwareSASGeneration",
    )
    for action in shared_actions:
        match = re.search(
            rf'<Custom Action="{re.escape(action)}"[^>]*Condition="([^"]+)"',
            msi,
        )
        if not match or not (
            '$(var.Product)' in match.group(1)
            and '&lt;&gt;' in match.group(1)
            and 'CognitivaRemote' in match.group(1)
        ):
            problems.append(f"Shared MSI action {action} is not scoped away from Cognitiva")
    if not (
        'Name="$(var.ProductDisplayName)"' in package_wxs
        and 'define ProductDisplayName=' in preprocess
        and 'app_name != "CognitivaRemote"' in preprocess
        and 'args.manufacturer != "Cognitiva Software"' in preprocess
    ):
        problems.append("MSI display identity is not separated from technical identifiers")
    # Windows Programs and Features must use Cognitiva-owned support links,
    # not route branded client support to the RustDesk upstream tracker.
    # Keep the upstream baseline intact for the original RustDesk package.
    if not all(
        needle in preprocess
        for needle in (
            'BASE_ARP_PROPERTIES = {',
            'COGNITIVA_ARP_LINKS = {',
            'https://suporte.cognitivasoftware.com.br',
            'https://github.com/Valneyfc/CognitivaRemote',
            'def default_arp_properties(app_name):',
            'if app_name == "CognitivaRemote":',
            'g_arpsystemcomponent.update(default_arp_properties(args.app_name))',
            'g_arpsystemcomponent.update(custom_arp)',
        )
    ):
        problems.append("Cognitiva MSI support links are not product-scoped")

    # No branded MSI should be able to use Add/Remove Programs metadata to
    # hide the installation, suppress its uninstall option or spoof support.
    if not all(
        needle in preprocess
        for needle in (
            "def validate_cognitiva_custom_arp(custom_arp):",
            '"ARPCOMMENTS",',
            '"ARPHELPLINK",',
            '"ARPREADME",',
            'entry["msi"] not in COGNITIVA_ALLOWED_ARP_PROPERTIES',
            'if key in COGNITIVA_ARP_LINKS and value != COGNITIVA_ARP_LINKS[key]:',
            'args.app_name == "CognitivaRemote" and not validate_cognitiva_custom_arp(custom_arp)',
        )
    ):
        problems.append("Branded MSI permits unsafe or unrelated ARP property overrides")
    if not re.search(r'set\(BINARY_NAME\s+"cognitivaremote"\)', cmake, re.I):
        problems.append("Executable is not independently named cognitivaremote.exe")
    # The branded runner must never rename upstream RustDesk windows in an
    # ordinary build, and a Cognitiva EXE may not accept an upstream Rust core.
    # Otherwise URI dispatch could target a different product's existing window.
    if not (
        '#if defined(COGNITIVA_REMOTE_DISTRIBUTION) && COGNITIVA_REMOTE_DISTRIBUTION' in native
        and 'if (app_name == L"RustDesk") {' in native
        and 'Cognitiva Remote: incompatible RustDesk core identity.' in native
        and 'return EXIT_FAILURE;' in native
        and 'if (app_name == L"CognitivaRemote") {' in native
        and 'app_name = L"Cognitiva Remote";' in native
        and '#endif' in native
    ):
        problems.append("Cognitiva runner window identity is not compile-scoped or rejects no upstream core")
    if 'LoadLibraryA("librustdesk.dll")' not in native:
        problems.append("Native loader dependencies changed; re-audit before packaging")
    if 'RuntimeBroker_$(var.BrokerExecutableStem).exe' not in msi:
        problems.append("MSI still targets a shared runtime broker or uses an unreviewed broker name")
    if not (
        '#[cfg(all(windows, feature = "cognitiva-remote"))]' in broker
        and 'WIN_TOPMOST_INJECTED_PROCESS_EXE: &\'static str = "RuntimeBroker_cognitivaremote.exe"' in broker
    ):
        problems.append("Cognitiva privacy-mode broker must have a dedicated filename")
    if not (
        'cognitiva-remote = []' in cargo
        and '*name = "CognitivaRemote".to_owned();' in core
        and 'COGNITIVA_REMOTE_BUILD' in build
    ):
        problems.append("Cognitiva runtime build identity feature is not synchronized")
    if not (
        'feature = "cognitiva-remote"' in common
        and 'clear_software_update_url();' in common
        and 'feature = "cognitiva-remote"' in updater
        and 'Cognitiva Remote updates are disabled' in updater
    ):
        problems.append("Cognitiva update channel is not isolated from upstream")
    if not (
        "COGNITIVA_REMOTE_DISTRIBUTION=1" in runner_cmake
        and "defined(COGNITIVA_REMOTE_DISTRIBUTION)" in service_control
        and '_wcsicmp(args[3], L"CognitivaRemote")' in service_control
        and 'IsCognitivaExecutablePath(args[4])' in service_control
    ):
        problems.append("Native Cognitiva service-control guard is missing or not compile-scoped")
    # Future MSI service operations must first use a read-only, product-scoped
    # SCM check. This does not enable any custom action or authorize packaging.
    if not all(marker in service_control for marker in (
        'inline DWORD InspectCognitivaService(',
        'SERVICE_QUERY_CONFIG',
        'VerifyStableCognitivaServiceConfig(service.get(), expected)',
        'allow_absent && error == ERROR_SERVICE_DOES_NOT_EXIST',
        'operation == L"inspect-for-install"',
        'operation == L"inspect-for-removal"',
        'IsCognitivaRunner() && count == kInstallArgumentCount',
    )):
        problems.append("Cognitiva read-only MSI service preflight is missing")

    # The read-only MSI inspection must reject service configuration changes
    # observed between two independent SCM queries. This is detection, not
    # an SCM configuration lock or an authorization for follow-on operations.
    if not all(marker in service_control for marker in (
        'struct CognitivaServiceSnapshot {',
        'inline DWORD ReadCognitivaServiceSnapshot(',
        'inline DWORD VerifyStableCognitivaServiceConfig(',
        'std::vector<QUERY_SERVICE_CONFIGW> storage(',
        'ReadCognitivaServiceSnapshot(service, first)',
        'ReadCognitivaServiceSnapshot(service, second)',
        'SERVICE_WIN32_OWN_PROCESS',
        'first.account != second.account',
        'first.dependencies != second.dependencies',
        'first.start_type != second.start_type',
        'first.error_control != second.error_control',
        'return ERROR_RETRY;',
        'VerifyStableCognitivaServiceConfig(service.get(), expected)',
    )):
        problems.append("Cognitiva MSI stable service configuration check is missing")

    # Service ownership and access control must be inspected, not modified.
    # Refuse service records whose DACL permits untrusted principals to
    # reconfigure, stop, delete, or change service permissions.
    if not all(marker in service_control for marker in (
        'inline DWORD ReadCognitivaServiceSecurity(',
        'QueryServiceObjectSecurity(',
        'OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION',
        'GetSecurityDescriptorOwner(',
        'WinLocalSystemSid',
        'WinBuiltinAdministratorsSid',
        'GetSecurityDescriptorDacl(',
        'IsValidAcl(dacl)',
        'GetAce(dacl, i, &ace)',
        'ACCESS_ALLOWED_ACE_TYPE',
        'SERVICE_CHANGE_CONFIG | SERVICE_STOP',
        'WRITE_DAC | WRITE_OWNER | DELETE',
        'MapGenericMask(&mask, &service_rights)',
        'ReadCognitivaServiceSecurity(service, first)',
        'ReadCognitivaServiceSecurity(service, second)',
        'VerifyStableCognitivaServiceSecurity(service.get())',
        'SERVICE_QUERY_CONFIG | READ_CONTROL',
    )):
        problems.append("Cognitiva MSI service owner/DACL read-only preflight is missing")

    # Service mutations invoked from the runner, not just MSI inspection,
    # must retain the signed file handle and reject foreign service ACL/config.
    # Removal repeats the checks after stopping, before deletion.
    mutate_start = service_control.find("inline DWORD RemoveService(")
    install_start = service_control.find("inline DWORD InstallService(", mutate_start)
    end_mutations = service_control.find("// This guard runs before", install_start)
    removal = service_control[mutate_start:install_start] if mutate_start >= 0 and install_start > mutate_start else ""
    installation = service_control[install_start:end_mutations] if install_start >= 0 and end_mutations > install_start else ""
    if not all(marker in service_control for marker in (
        "inline DWORD PrepareCognitivaServiceMutation(",
        "inline DWORD VerifyCognitivaMutableService(",
        "VerifyCognitivaInspectionExecutable(executable)",
        "OpenCognitivaInspectionFile(executable, file)",
        "VerifyCognitivaAuthenticode(executable, file.get())",
        "VerifyStableCognitivaServiceConfig(service, expected)",
        "VerifyStableCognitivaServiceSecurity(service)",
    )) or not (
        "FileHandle verified_file(nullptr, CloseHandle);" in removal
        and "PrepareCognitivaServiceMutation(" in removal
        and removal.count("VerifyCognitivaMutableService(") == 2
        and "SERVICE_QUERY_CONFIG | READ_CONTROL" in removal
        and removal.index("PrepareCognitivaServiceMutation(") < removal.index("StopService(service.get())")
        and removal.rindex("VerifyCognitivaMutableService(") < removal.index("DeleteService(service.get())")
        and "PrepareCognitivaServiceMutation(executable, verified_file)" in installation
        and installation.count("VerifyCognitivaMutableService(") == 2
        and "if (verify_existing && created)" in installation
        and installation.index("PrepareCognitivaServiceMutation(") < installation.index("CreateServiceW(")
        and installation.rindex("VerifyCognitivaMutableService(") < installation.index("StartServiceW(")
    ):
        problems.append("Cognitiva service mutation ownership and ACL guard is missing")

    # Rollback must never delete a service whose identity/ACL verification
    # failed, nor any registration merely reused from an older installation.
    rollback_begin = service_control.find("inline DWORD RollbackCreatedCognitivaService(")
    install_begin = service_control.find("inline DWORD InstallService(", rollback_begin)
    rollback_helper = service_control[rollback_begin:install_begin] if rollback_begin >= 0 and install_begin > rollback_begin else ""
    installation_start = service_control.find("inline DWORD InstallService(")
    installation_end = service_control.find("// This guard runs before", installation_start)
    installed_service = service_control[installation_start:installation_end] if installation_start >= 0 and installation_end > installation_start else ""
    if not (
        "VerifyCognitivaMutableService(service, expected)" in rollback_helper
        and "if (verified != ERROR_SUCCESS) return verified;" in rollback_helper
        and "DeleteService(service)" in rollback_helper
        and rollback_helper.index("VerifyCognitivaMutableService(") < rollback_helper.index("DeleteService(")
        and "const bool created = service != nullptr;" in installed_service
        and "if (verify_existing && created)" in installed_service
        and "RollbackCreatedCognitivaService(" in installed_service
        and "if (rollback_on_failure && created" in installed_service
        and "else if (!DeleteService(service.get()))" in installed_service
    ):
        problems.append("Cognitiva service rollback may delete an unverified or reused service")

    # Error reporting must use fixed diagnostic stages and numeric Windows
    # codes, without forwarding untrusted paths or arbitrary command content.
    diagnostic_start = service_control.find("inline DWORD CognitivaServiceFailure(")
    diagnostic_end = service_control.find("inline DWORD RemoveService(", diagnostic_start)
    diagnostic = service_control[diagnostic_start:diagnostic_end] if diagnostic_start >= 0 and diagnostic_end > diagnostic_start else ""
    if not (
        "COGNITIVA_SERVICE stage=%ls category=%ls windows_error=%lu" in diagnostic
        and "if (error != ERROR_SUCCESS)" in diagnostic
        and not any(forbidden in diagnostic for forbidden in (
            "GetCommandLineW(", "expected_executable", "binary_path",
            "password", "token", "FormatMessageW(",
        ))
        and all(f'CognitivaServiceFailure(L"{stage}"' in removal for stage in (
            "remove.preflight", "remove.scm_open", "remove.service_open",
            "remove.before_stop", "remove.stop", "remove.before_delete", "remove.delete",
        ))
        and all(f'CognitivaServiceFailure(L"{stage}"' in installation for stage in (
            "install.preflight", "install.scm_open", "install.reuse_open",
            "install.reuse_verify", "install.create", "install.created_verify",
            "install.rollback", "install.start",
        ))
    ):
        problems.append("Cognitiva service diagnostic stages missing or unsafe")

    # Classification is advisory only. Transient Windows errors are distinct
    # from authorization denials and ambiguous failures; neither automatic
    # retry nor service mutation is allowed in the logger/classifier.
    if not all(marker in diagnostic for marker in (
        "enum class CognitivaServiceFailureClass",
        "inline CognitivaServiceFailureClass ClassifyCognitivaServiceError(",
        "ERROR_ACCESS_DENIED",
        "ERROR_PRIVILEGE_NOT_HELD",
        "ERROR_RETRY",
        "ERROR_TIMEOUT",
        "ERROR_SERVICE_REQUEST_TIMEOUT",
        "ERROR_SERVICE_DATABASE_LOCKED",
        "ERROR_SHARING_VIOLATION",
        'std::wcscmp(stage, L"install.rollback") == 0',
        'std::wcscmp(stage, L"install.created_verify") == 0',
        "return CognitivaServiceFailureClass::kAdministrative;",
        'return L"recoverable";',
        'return L"authorization";',
        'return L"administrative";',
        "ClassifyCognitivaServiceError(stage, error)",
    )) or any(marker in diagnostic for marker in (
        "Sleep(", "StartServiceW(", "DeleteService(", "CreateServiceW(",
        "ControlService(", "GetCommandLineW(",
    )):
        problems.append("Cognitiva service error categories are missing or unsafe")

    # Structured command result is a bounded, versioned diagnostic contract;
    # it must not replace Win32 exit codes or authorize any MSI custom action.
    outcome_start = service_control.find("inline const wchar_t* CognitivaServiceOperationLabel(")
    outcome_end = service_control.find("inline std::optional<DWORD> HandleCommand(", outcome_start)
    outcome_source = service_control[outcome_start:outcome_end] if outcome_start >= 0 and outcome_end > outcome_start else ""
    command_handler = service_control[outcome_end:] if outcome_end >= 0 else ""
    if not (
        'COGNITIVA_RESULT version=2 operation=%ls status=%ls ' in outcome_source
        and 'category=%ls evidence=%ls windows_error=%lu' in outcome_source
        and 'struct CognitivaServiceOutcome {' in outcome_source
        and 'const wchar_t* evidence;' in outcome_source
        and 'CognitivaServiceOutcomeEvidence(' in outcome_source
        and 'if (error != ERROR_SUCCESS) return L"not_confirmed";' in outcome_source
        and all(f'L"{label}"' in outcome_source for label in (
            "running_observed", "preflight_only", "snapshot_only", "not_confirmed",
        ))
        and "const wchar_t* evidence = CognitivaServiceOutcomeEvidence(operation, error);" in outcome_source
        and "removal_confirmed" not in outcome_source
        and 'return {error, operation, L"success", L"none", evidence};' in outcome_source
        and 'return {error, operation, L"failure", CognitivaServiceFailureCategory(kind),' in outcome_source
        and all(f'return L"{item}";' in outcome_source for item in (
            "inspect_install", "inspect_removal", "inspect_recovery", "create_rollback",
            "create", "remove", "invalid",
        ))
        and "const DWORD result = RunCommand(count, args);" in command_handler
        and "EmitCognitivaServiceOutcome(MakeCognitivaServiceOutcome(" in command_handler
        and "CognitivaServiceOperationLabel(count, args), result" in command_handler
        and "if (result != ERROR_SUCCESS && !IsCognitivaRunner())" in command_handler
        and "return result;" in command_handler
        and not any(item in outcome_source for item in (
            "GetCommandLineW(", "args[4]", "std::wstring(args[",
            "CreateServiceW(", "DeleteService(",
        ))
    ):
        problems.append("Cognitiva versioned service outcome contract missing or unsafe")

    # A partial failure must not be flattened into the command's primary
    # result, nor described as a completed service removal. DeleteService
    # accepts a request; it does not wait for the SCM to remove the service.
    partial_start = service_control.find("inline void CognitivaServicePartial(")
    partial_end = service_control.find("inline DWORD InstallService(", partial_start)
    partial_source = service_control[partial_start:partial_end] if partial_start >= 0 and partial_end > partial_start else ""
    partial_install = installation
    if not (
        "COGNITIVA_PARTIAL version=1 state=%ls windows_error=%lu" in partial_source
        and "bool* delete_attempted = nullptr" in partial_source
        and "if (delete_attempted) *delete_attempted = false;" in partial_source
        and "VerifyCognitivaMutableService(service, expected)" in partial_source
        and "if (delete_attempted) *delete_attempted = true;" in partial_source
        and all(f'L"{state}"' in partial_install for state in (
            "created_unverified", "rollback_delete_failed", "rollback_refused",
            "rollback_requested", "created_start_failed", "reused_start_failed",
        ))
        and "&delete_attempted" in partial_install
        and "if (rollback_error != ERROR_SUCCESS)" in partial_install
        and "CognitivaServiceFailure(L\"install.rollback\", rollback_error)" in partial_install
        and "return error == ERROR_SERVICE_ALREADY_RUNNING ? ERROR_SUCCESS :" in partial_install
        and "rollback_completed" not in partial_install
    ):
        problems.append("Cognitiva partial service result or rollback status safety is missing")

    # A start request is not enough to prove RUNNING, nor does a stop
    # request prove STOPPED. The branded SCM wait is read-only and bounded
    # by a global deadline plus checkpoint/wait-hint stall detection.
    observer_start = service_control.find("inline DWORD WaitForCognitivaServiceState(")
    observer_end = service_control.find("inline DWORD RemoveService(", observer_start)
    observer = service_control[observer_start:observer_end] if observer_start >= 0 and observer_end > observer_start else ""
    if not (
        "QueryServiceStatusEx(service, SC_STATUS_PROCESS_INFO," in observer
        and "state.dwCurrentState == desired_state" in observer
        and "state.dwCurrentState != pending_state" in observer
        and "state.dwCurrentState != alternative_pending_state" in observer
        and "state.dwCheckPoint != checkpoint" in observer
        and "state.dwWaitHint" in observer
        and "now - started >= kStopTimeoutMilliseconds" in observer
        and "now - progress_at >= stall_limit" in observer
        and "Sleep(static_cast<DWORD>(remaining < poll ? remaining : poll))" in observer
        and "inline DWORD VerifyCognitivaServiceRunning(" in observer
        and "inline DWORD StopCognitivaService(" in observer
        and "SERVICE_RUNNING" in observer
        and "SERVICE_STOPPED" in observer
        and "SERVICE_STOP_PENDING" in observer
        and not any(item in observer for item in ("CreateServiceW(", "DeleteService(", "ChangeServiceConfigW("))
        and "StopCognitivaService(service.get()) : StopService(service.get())" in removal
        and 'CognitivaServicePartial(L"stopped_confirmed", ERROR_SUCCESS)' in removal
        and 'CognitivaServicePartial(L"delete_requested", ERROR_SUCCESS)' in removal
        and 'CognitivaServicePartial(L"delete_pending", error)' in removal
        and "SERVICE_QUERY_STATUS | SERVICE_QUERY_CONFIG | READ_CONTROL" in installation
        and "VerifyCognitivaServiceRunning(service.get())" in installation
        and 'CognitivaServicePartial(L"start_unconfirmed", observed)' in installation
        and 'CognitivaServicePartial(L"existing_run_unconfirmed", observed)' in installation
        and 'CognitivaServiceFailure(L"install.start_observation", observed)' in installation
        and 'CognitivaServiceFailure(L"install.existing_observation", observed)' in installation
        and 'L"delete_completed"' not in removal
    ):
        problems.append("Cognitiva bounded SCM observation or pending deletion guard missing")

    # Two short read-only samples allow comparison, not proof of a recurring
    # fault or authorization for automated recovery/service mutation.
    recovery_start = service_control.find("inline const wchar_t* CognitivaRecoveryStateLabel(")
    recovery_end = service_control.find("// Fixed stage identifiers only:", recovery_start)
    recovery = service_control[recovery_start:recovery_end] if recovery_start >= 0 and recovery_end > recovery_start else ""
    if not (
        "inline DWORD InspectCognitivaRecovery(" in recovery
        and "InspectCognitivaService(name, executable, false)" in recovery
        and "SERVICE_QUERY_CONFIG | SERVICE_QUERY_STATUS |" in recovery
        and "VerifyStableCognitivaServiceConfig(service.get(), expected)" in recovery
        and "VerifyStableCognitivaServiceSecurity(service.get())" in recovery
        and recovery.count("QueryServiceStatusEx(service.get(), SC_STATUS_PROCESS_INFO,") == 2
        and "constexpr DWORD kRecoveryObservationMilliseconds = 200;" in recovery
        and "Sleep(kRecoveryObservationMilliseconds);" in recovery
        and "first.dwCurrentState != second.dwCurrentState" in recovery
        and "first.dwCheckPoint != second.dwCheckPoint" in recovery
        and all(f'L"{trend}"' in recovery for trend in (
            "state_changed", "checkpoint_changed", "unchanged",
        ))
        and "COGNITIVA_RECOVERY version=2 state=%ls previous_state=%ls" in recovery
        and "trend=%ls action=%ls checkpoint=%lu previous_checkpoint=%lu" in recovery
        and "wait_hint_ms=%lu observation_ms=%lu" in recovery
        and not any(item in recovery for item in (
            "ControlService(", "StartServiceW(", "DeleteService(",
            "CreateServiceW(", "ChangeServiceConfigW(",
        ))
        and 'operation == L"inspect-recovery"' in service_control
        and "InspectCognitivaRecovery(args[3], args[4])" in service_control
        and 'return L"inspect_recovery";' in service_control
    ):
        problems.append("Cognitiva two-sample recovery inspection is missing or unsafe")

    # The MSI probe must inspect the running EXE, not an arbitrary filename
    # supplied by a package action or a redirected filesystem ancestor.
    if not all(marker in service_control for marker in (
        'inline DWORD VerifyCognitivaInspectionExecutable(',
        'GetModuleFileNameW(nullptr, module_path.data()',
        '_wcsicmp(module_path.data(), path) != 0',
        'GetFileAttributesW(current.c_str())',
        'FILE_ATTRIBUTE_REPARSE_POINT',
        'FILE_ATTRIBUTE_DIRECTORY',
        'part == L".."',
        'VerifyCognitivaInspectionExecutable(expected_executable)',
    )):
        problems.append("Cognitiva MSI executable inspection path guard is missing")

    # A branded MSI preflight must refuse unsigned or Windows-untrusted
    # executables before querying SCM. Trust alone does not pin the publisher.
    if not all(marker in service_control for marker in (
        '#include <wintrust.h>',
        '#include <softpub.h>',
        'inline DWORD VerifyCognitivaAuthenticode(',
        'WINTRUST_ACTION_GENERIC_VERIFY_V2',
        'WTD_UI_NONE',
        'WTD_REVOKE_WHOLECHAIN',
        'WTD_STATEACTION_VERIFY',
        'WTD_STATEACTION_CLOSE',
        'status != ERROR_SUCCESS || !approved_signer ||',
        'VerifyCognitivaAuthenticode(expected_executable, file.get())',
    )) or 'target_link_libraries(${BINARY_NAME} PRIVATE wintrust crypt32)' not in runner_cmake:
        problems.append("Cognitiva MSI executable Authenticode trust guard is missing")

    # A trusted Authenticode signature is not sufficient. Pin the verified
    # certificate's SHA-256; rotation requires a separate approved next pin.
    if not all(marker in service_control for marker in (
        'inline bool IsApprovedCognitivaSigner(',
        'inline bool IsApprovedCognitivaTrustSigner(',
        'CERT_SHA256_HASH_PROP_ID',
        'WTHelperProvDataFromStateData',
        'WTHelperGetProvSignerFromChain',
        'WTHelperGetProvCertFromChain',
        'COGNITIVA_SIGNER_SHA256_PRIMARY',
        'COGNITIVA_SIGNER_SHA256_NEXT',
        'IsApprovedCognitivaTrustSigner(trust.hWVTStateData)',
        '!approved_signer',
    )) or not all(marker in runner_cmake for marker in (
        'COGNITIVA_SIGNER_SHA256_PRIMARY',
        'COGNITIVA_SIGNER_SHA256_NEXT',
        'NOT PIN_LENGTH EQUAL 64',
        'rotation requires an approved primary pin',
        'target_link_libraries(${BINARY_NAME} PRIVATE wintrust crypt32)',
    )):
        problems.append("Cognitiva trusted signer SHA-256 pin policy is missing")

    # Hold a non-write/non-delete-shared handle to the candidate binary while
    # WinTrust and read-only SCM configuration checks run. This reduces, but
    # cannot eliminate, filesystem or service-configuration races.
    if not all(marker in service_control for marker in (
        'using FileHandle = std::unique_ptr',
        'inline DWORD OpenCognitivaInspectionFile(',
        'CreateFileW(path, GENERIC_READ, FILE_SHARE_READ',
        'FILE_FLAG_OPEN_REPARSE_POINT',
        'GetFileInformationByHandle(file.get()',
        'file.hFile = file_handle;',
        'FileHandle file(nullptr, CloseHandle);',
        'OpenCognitivaInspectionFile(expected_executable, file)',
        'VerifyCognitivaAuthenticode(expected_executable, file.get())',
    )):
        problems.append("Cognitiva MSI executable handle integrity guard is missing")

    # Keep the upstream rustdesk:// registration separate from the
    # cognitivaremote:// handler; the SaaS currently opens only RustDesk.
    # Source markers are an integration guard, not proof of runtime routing.
    if not (
        'Key="$(var.ProductLower)"' in regs_wxs
        and 'Key="$(var.ProductLower)\\\\shell\\\\open\\\\command"' in regs_wxs
        and 'Name="URL Protocol"' in regs_wxs
        and 'ProductLower="{args.app_name.lower()}"' in preprocess
        and '::FindWindowW(getWindowClassName(), app_name.c_str())' in native
        and 'DispatchToUniLinksDesktop(hwnd);' in native
    ):
        problems.append("Cognitiva and RustDesk URI protocol identities are not independent")
    # Service dispatcher and MSI service installer MUST agree on one distinct
    # product-specific service identity. A display-only rename does not count.
    if not (
        'const COGNITIVA_SERVICE_NAME: &str = "CognitivaRemote"' in windows
        and 'windows_service::service_dispatcher::start(windows_service_name(),' in windows
        and 'service_control_handler::register(windows_service_name(),' in windows
        and 'app_name = windows_service_name()' in windows
        and 'define COGNITIVA_SERVICE_NAME=' in preprocess
    ):
        problems.append("Rust service identity is not consistently defined and used")
    if not all(
        needle in msi
        for needle in (
            'Value="$(var.COGNITIVA_SERVICE_NAME);',
            'Property="TryStopDeleteService" Value="$(var.COGNITIVA_SERVICE_NAME)"',
            'Property="AppName" Value="$(var.COGNITIVA_SERVICE_NAME)"',
        )
    ):
        problems.append("MSI install, removal and service-status identities disagree")
    # Inspect both helper locations: portable service-logon cache and the
    # public update staging directory. Neither may be shared with RustDesk
    # when the Cognitiva compile-time profile is selected.
    if not (
        '.join("cognitivaremote-sciter")' in windows
        and 'dir.join("CognitivaRemote.exe")' in windows
        and '.join("CognitivaRemoteCustomClientStaging")' in windows
        and 'if crate::get_app_name() == "CognitivaRemote"' in windows
    ):
        problems.append("Cognitiva helper and staging directories are not isolated")
    if not (
        'const COGNITIVA_REGISTRY_ROOT: &str = "Software\\\\CognitivaRemote\\\\InstallState\\\\CognitivaRemote"' in windows
        and 'format!("{HKLM_PREFIX}{COGNITIVA_REGISTRY_ROOT}")' in windows
        and 'Key="Software\\\\$(var.Product)\\\\InstallState\\\\$(var.Product)"' in regs_wxs
    ):
        problems.append("Cognitiva Windows runtime and MSI install-state registry paths disagree")
    if 'get_subkey(IS1' in windows:
        problems.append("Legacy RustDesk install registry fallback remains active")
    if not (
        'Cognitiva Remote uninstall blocked: no own installation record' in windows
        and 'Cognitiva Remote uninstall blocked: unexpected installation directory' in windows
        and 'std::fs::symlink_metadata(&installed_exe)?' in windows
        and 'Cognitiva Remote uninstall blocked: redirected installation directory' in windows
        and 'Cognitiva Remote uninstall blocked: redirected executable' in windows
    ):
        problems.append("Cognitiva uninstall has no own-installation guard")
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
    # Passing source checks does not authorize a distributable MSI. The
    # preprocessing step treats exit code 0 as permission to generate WiX
    # resources, so keep the release gate closed until Windows runtime,
    # coexistence, Authenticode publisher and installer lifecycle are approved.
    print("Cognitiva Remote MSI packaging BLOCKED: source checks passed, but Windows build, signature and coexistence homologation are not approved")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
