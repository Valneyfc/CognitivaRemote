//! Non-destructive provenance snapshot for Cognitiva's Windows EXE installer.
//!
//! This records what the source bundle contained BEFORE XCOPY, not which files
//! Windows successfully installed. Never use this file as an authorization to
//! delete files without verifying each installed file and safe directory handles.

use hbb_common::{anyhow::anyhow, bail, ResultType};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::{self, Read},
    os::windows::fs::MetadataExt,
    path::{Component, Path},
    collections::HashSet,
};

pub(super) const MANIFEST_FILE: &str = ".cognitivaremote-install-manifest.json";
const MAX_FILES: usize = 100_000;
const MAX_BYTES: u64 = 20 * 1024 * 1024 * 1024;
const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x0400;

pub(super) fn build_source_manifest(source_dir: &Path, source_exe: &Path) -> ResultType<Vec<u8>> {
    // The EXE installer may rename the source executable on the target.
    // Record its installed name, never a path which will not exist afterward.
    if !source_exe.is_absolute() || source_exe.parent() != Some(source_dir) {
        bail!("Cognitiva source executable must be inside the source directory");
    }
    let exe_info = fs::symlink_metadata(source_exe)?;
    if !exe_info.is_file() || exe_info.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
        bail!("Cognitiva source executable is not a regular file");
    }
    let source_exe_name = source_exe.file_name()
        .ok_or_else(|| anyhow!("Cognitiva source executable has no filename"))?;
    let rename_source_exe = source_exe_name != std::ffi::OsStr::new("CognitivaRemote.exe");
    let mut normalized_paths = HashSet::new();
    if !source_dir.is_absolute() {
        bail!("Cognitiva source bundle must have an absolute directory");
    }
    // The source root and all of its parents must be real directories too.
    for ancestor in source_dir.ancestors() {
        let meta = fs::symlink_metadata(ancestor)?;
        if !meta.is_dir() || meta.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
            bail!("Cognitiva source bundle has a redirected ancestor");
        }
    }
    let mut pending = vec![source_dir.to_owned()];
    let mut files = Vec::new();
    let mut total_bytes = 0u64;

    while let Some(dir) = pending.pop() {
        let dir_meta = fs::symlink_metadata(&dir)?;
        if !dir_meta.is_dir() || dir_meta.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
            bail!("Cognitiva source directory is redirected or not a directory: {}", dir.display());
        }
        for entry in fs::read_dir(&dir)? {
            let entry = entry?;
            let path = entry.path();
            let metadata = fs::symlink_metadata(&path)?;
            if metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
                bail!("Cognitiva source bundle contains a redirected entry: {}", path.display());
            }
            if metadata.is_dir() {
                pending.push(path);
                continue;
            }
            if !metadata.is_file() {
                bail!("Cognitiva source bundle contains a non-file entry: {}", path.display());
            }
            let relative = path.strip_prefix(source_dir)?;
            if relative.components().any(|part| !matches!(part, Component::Normal(_))) {
                bail!("Cognitiva source bundle has an unsafe relative path");
            }
            let relative = relative
                .to_str()
                .ok_or_else(|| anyhow!("Cognitiva source path is not Unicode"))?
                .replace('\\', "/");
            if relative.eq_ignore_ascii_case(MANIFEST_FILE) {
                bail!("Cognitiva source bundle may not provide its own ownership manifest");
            }
            // The existing install script renames the source EXE after XCOPY.
            // Track the target name and refuse case-insensitive path collisions.
            let relative = if path == source_exe && rename_source_exe {
                "CognitivaRemote.exe".to_owned()
            } else {
                relative
            };
            if !normalized_paths.insert(relative.to_lowercase()) {
                bail!("Cognitiva source bundle contains colliding installed filenames");
            }
            if files.len() >= MAX_FILES {
                bail!("Cognitiva source manifest exceeded file count limit");
            }
            total_bytes = total_bytes
                .checked_add(metadata.len())
                .ok_or_else(|| anyhow!("Cognitiva source size overflow"))?;
            if total_bytes > MAX_BYTES {
                bail!("Cognitiva source manifest exceeded size limit");
            }
            let mut input = File::open(&path)?;
            let mut hash = Sha256::new();
            let mut buffer = [0u8; 64 * 1024];
            let mut read_bytes = 0u64;
            loop {
                let amount = input.read(&mut buffer)?;
                if amount == 0 {
                    break;
                }
                read_bytes += amount as u64;
                hash.update(&buffer[..amount]);
            }
            if read_bytes != metadata.len() {
                bail!("Cognitiva source file changed while hashing: {}", path.display());
            }
            files.push(serde_json::json!({
                "path": relative,
                "size": read_bytes,
                "sha256": format!("{:x}", hash.finalize()),
            }));
        }
    }
    files.sort_by(|a, b| a["path"].as_str().cmp(&b["path"].as_str()));
    let manifest = serde_json::json!({
        "schema_version": 1,
        "product": "CognitivaRemote",
        "kind": "source-payload-snapshot",
        "file_count": files.len(),
        "total_bytes": total_bytes,
        "files": files,
    });
    Ok(serde_json::to_vec_pretty(&manifest)?)
}

/// Read-only preflight for an EXE update. Refuse files whose existing
/// destination is a directory, a reparse point, or contains an unexpected
/// parent file. Never remove, create, or modify files here.
pub(super) fn preflight_update_destination(root: &Path, manifest_bytes: &[u8]) -> ResultType<()> {
    if !root.is_absolute() {
        bail!("Cognitiva update target must be an absolute path");
    }
    // Existing installations must already be real directories. The owning
    // install record is separately validated by the Windows entrypoint.
    check_regular_ancestors(root, root)?;
    let manifest: serde_json::Value = serde_json::from_slice(manifest_bytes)?;
    if manifest["schema_version"].as_u64() != Some(1)
        || manifest["product"].as_str() != Some("CognitivaRemote")
        || manifest["kind"].as_str() != Some("source-payload-snapshot")
    {
        bail!("Cognitiva update source manifest has an unexpected identity");
    }
    let files = manifest["files"]
        .as_array()
        .ok_or_else(|| anyhow!("Cognitiva update manifest has no file list"))?;
    if files.len() > MAX_FILES || manifest["file_count"].as_u64() != Some(files.len() as u64) {
        bail!("Cognitiva update manifest has an invalid file count");
    }

    let mut names = HashSet::new();
    for file in files {
        let relative = file["path"]
            .as_str()
            .ok_or_else(|| anyhow!("Cognitiva update manifest contains an invalid path"))?;
        let relative_path = Path::new(relative);
        if relative.is_empty() || relative.contains('\\') || relative.contains(':')
            || relative.contains('\0') || relative.eq_ignore_ascii_case(MANIFEST_FILE)
            || relative_path.is_absolute()
            || relative_path.components().any(|c| !matches!(c, Component::Normal(_)))
            || !names.insert(relative.to_lowercase())
        {
            bail!("Cognitiva update manifest path is unsafe or duplicated");
        }
        let target = root.join(relative_path);
        // Check the target and every parent including root and its ancestors.
        // Missing subdirectories may be created by XCOPY later; a missing
        // parent cannot conceal a pre-existing redirected descendant.
        let mut current = Some(target.as_path());
        let mut leaf = true;
        while let Some(path) = current {
            match fs::symlink_metadata(path) {
                Ok(meta) => {
                    if meta.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
                        bail!("Cognitiva update target includes a redirected entry: {}", path.display());
                    }
                    if leaf {
                        if !meta.is_file() {
                            bail!("Cognitiva update target conflicts with a non-file: {}", path.display());
                        }
                    } else if !meta.is_dir() {
                        bail!("Cognitiva update target has a non-directory parent: {}", path.display());
                    }
                }
                Err(error) if error.kind() == io::ErrorKind::NotFound => {}
                Err(error) => return Err(error.into()),
            }
            current = path.parent();
            leaf = false;
        }
    }
    let stored_manifest = root.join(MANIFEST_FILE);
    let manifest_meta = fs::symlink_metadata(&stored_manifest)?;
    if !manifest_meta.is_file()
        || manifest_meta.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0
    {
        bail!("Cognitiva update existing manifest is not a regular file");
    }
    Ok(())
}

/// Guard destinations written by copy_exe_cmd()/rename_exe_cmd() but not
/// necessarily represented in the normalized source-payload manifest:
/// the temporary executable name and the Windows runtime broker copy.
pub(super) fn preflight_update_auxiliary_destinations(
    root: &Path,
    source_exe: &Path,
    broker_filename: &str,
) -> ResultType<()> {
    if !root.is_absolute() || !source_exe.is_absolute() {
        bail!("Cognitiva update auxiliary paths must be absolute");
    }
    if source_exe.extension() != Some(std::ffi::OsStr::new("exe")) {
        bail!("Cognitiva update source must be an EXE");
    }
    let name = source_exe
        .file_name()
        .ok_or_else(|| anyhow!("Cognitiva update executable has no filename"))?;
    let broker = Path::new(broker_filename);
    if broker.components().count() != 1
        || !matches!(broker.components().next(), Some(Component::Normal(_)))
        || broker.extension() != Some(std::ffi::OsStr::new("exe"))
        || broker_filename.eq_ignore_ascii_case(MANIFEST_FILE)
        || name.to_string_lossy().eq_ignore_ascii_case(broker_filename)
    {
        bail!("Cognitiva update broker destination has an unsafe or conflicting name");
    }

    // XCOPY writes the source executable under its original name, even if a
    // subsequent MOVE renames it. Also guard the explicitly copied broker.
    for target in [root.join(name), root.join(broker)] {
        if !target.starts_with(root) {
            bail!("Cognitiva update auxiliary target escapes installation root");
        }
        for component in target.ancestors() {
            match fs::symlink_metadata(component) {
                Ok(meta) => {
                    if meta.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
                        bail!("Cognitiva update auxiliary target contains a reparse point");
                    }
                    if component == target {
                        if !meta.is_file() {
                            bail!("Cognitiva update auxiliary target conflicts with a non-file");
                        }
                    } else if !meta.is_dir() {
                        bail!("Cognitiva update auxiliary parent is not a directory");
                    }
                }
                Err(err) if err.kind() == io::ErrorKind::NotFound => {}
                Err(err) => return Err(err.into()),
            }
        }
    }
    Ok(())
}

#[derive(Debug, Default)]
pub(super) struct ManifestVerification {
    pub files_verified: usize,
    pub bytes_verified: u64,
}

/// Read-only comparison of the installed directory with the source-payload
/// snapshot. Not an ownership proof and never permission to remove files.
pub(super) fn verify_installed_payload(root: &Path) -> ResultType<ManifestVerification> {
    if !root.is_absolute() {
        bail!("Cognitiva installed payload path must be absolute");
    }
    check_regular_ancestors(root, root)?;
    let manifest_path = root.join(MANIFEST_FILE);
    check_regular_ancestors(&manifest_path, root)?;
    let manifest_info = fs::symlink_metadata(&manifest_path)?;
    if !manifest_info.is_file() || manifest_info.len() > 32 * 1024 * 1024 {
        bail!("Cognitiva installed manifest is missing, redirected, or oversized");
    }
    let raw = fs::read(&manifest_path)?;
    let manifest: serde_json::Value = serde_json::from_slice(&raw)?;
    if manifest["schema_version"].as_u64() != Some(1)
        || manifest["product"].as_str() != Some("CognitivaRemote")
        || manifest["kind"].as_str() != Some("source-payload-snapshot")
    {
        bail!("Cognitiva installed manifest has an unsupported identity or version");
    }
    let files = manifest["files"]
        .as_array()
        .ok_or_else(|| anyhow!("Cognitiva installed manifest does not contain files"))?;
    if files.len() > MAX_FILES || manifest["file_count"].as_u64() != Some(files.len() as u64) {
        bail!("Cognitiva installed manifest file count is invalid");
    }
    let mut seen = HashSet::new();
    let mut summary = ManifestVerification::default();
    for entry in files {
        let relative = entry["path"]
            .as_str()
            .ok_or_else(|| anyhow!("Cognitiva manifest entry lacks a path"))?;
        if relative.is_empty() || relative.contains('\\')
            || relative.contains(':') || relative.contains('\0')
            || relative == MANIFEST_FILE
        {
            bail!("Cognitiva manifest contains an invalid file path");
        }
        let relative_path = Path::new(relative);
        if relative_path.components().any(|part| !matches!(part, Component::Normal(_)))
            || relative_path.is_absolute()
            || !seen.insert(relative.to_lowercase())
        {
            bail!("Cognitiva manifest contains a duplicate or unsafe file path");
        }
        let size = entry["size"]
            .as_u64()
            .ok_or_else(|| anyhow!("Cognitiva manifest entry lacks a size"))?;
        let expected_hash = entry["sha256"]
            .as_str()
            .ok_or_else(|| anyhow!("Cognitiva manifest entry lacks a hash"))?;
        if expected_hash.len() != 64 || !expected_hash.bytes().all(|b| b.is_ascii_hexdigit()) {
            bail!("Cognitiva manifest entry has an invalid SHA-256");
        }
        let file_path = root.join(relative_path);
        check_regular_ancestors(&file_path, root)?;
        let info = fs::symlink_metadata(&file_path)?;
        if !info.is_file() || info.len() != size {
            bail!("Cognitiva installed file has an unexpected type or size: {}", relative);
        }
        let mut file = File::open(&file_path)?;
        let mut hash = Sha256::new();
        let mut bytes = 0u64;
        let mut buf = [0u8; 64 * 1024];
        loop {
            let n = file.read(&mut buf)?;
            if n == 0 { break; }
            bytes = bytes.checked_add(n as u64)
                .ok_or_else(|| anyhow!("Cognitiva installed file size overflow"))?;
            if bytes > size {
                bail!("Cognitiva installed file changed during verification: {}", relative);
            }
            hash.update(&buf[..n]);
        }
        if bytes != size || format!("{:x}", hash.finalize()) != expected_hash.to_ascii_lowercase() {
            bail!("Cognitiva installed file hash mismatch: {}", relative);
        }
        summary.files_verified += 1;
        summary.bytes_verified = summary.bytes_verified.checked_add(bytes)
            .ok_or_else(|| anyhow!("Cognitiva installed total size overflow"))?;
        if summary.bytes_verified > MAX_BYTES {
            bail!("Cognitiva installed payload exceeds the verification limit");
        }
    }
    if manifest["total_bytes"].as_u64() != Some(summary.bytes_verified) {
        bail!("Cognitiva installed payload size does not match manifest");
    }
    Ok(summary)
}

/// Bounded, read-only diagnosis after an interrupted EXE update. Only ordinary
/// missing or mismatched files are counted. Redirected paths, malformed
/// manifests and other unsafe states abort the diagnostic without recovery.
#[derive(Debug, Default)]
pub(super) struct RecoveryDiagnosis {
    pub expected: usize,
    pub verified: usize,
    pub missing: usize,
    pub mismatched: usize,
    pub unreadable: usize,
}

pub(super) fn diagnose_partial_update(root: &Path) -> ResultType<RecoveryDiagnosis> {
    if !root.is_absolute() {
        bail!("Cognitiva recovery requires an absolute installation path");
    }
    check_regular_ancestors(root, root)?;
    let manifest_path = root.join(MANIFEST_FILE);
    check_regular_ancestors(&manifest_path, root)?;
    let info = fs::symlink_metadata(&manifest_path)?;
    if !info.is_file() || info.len() > 32 * 1024 * 1024 {
        bail!("Cognitiva recovery manifest is invalid or too large");
    }
    let manifest: serde_json::Value = serde_json::from_slice(&fs::read(&manifest_path)?)?;
    if manifest["schema_version"].as_u64() != Some(1)
        || manifest["product"].as_str() != Some("CognitivaRemote")
        || manifest["kind"].as_str() != Some("source-payload-snapshot")
    {
        bail!("Cognitiva recovery manifest identity is invalid");
    }
    let files = manifest["files"]
        .as_array()
        .ok_or_else(|| anyhow!("Cognitiva recovery manifest has no file list"))?;
    if files.len() > MAX_FILES || manifest["file_count"].as_u64() != Some(files.len() as u64) {
        bail!("Cognitiva recovery manifest file count is invalid");
    }
    let mut seen = HashSet::new();
    let mut expected_total = 0u64;
    let mut diagnosis = RecoveryDiagnosis {
        expected: files.len(),
        ..RecoveryDiagnosis::default()
    };
    for entry in files {
        let relative = entry["path"].as_str()
            .ok_or_else(|| anyhow!("Cognitiva recovery file path is missing"))?;
        let relative_path = Path::new(relative);
        if relative.is_empty() || relative.contains('\\')
            || relative.contains(':') || relative.contains('\0')
            || relative.eq_ignore_ascii_case(MANIFEST_FILE)
            || relative_path.is_absolute()
            || relative_path.components().any(|c| !matches!(c, Component::Normal(_)))
            || !seen.insert(relative.to_lowercase())
        {
            bail!("Cognitiva recovery manifest contains an unsafe or duplicate path");
        }
        let expected_size = entry["size"].as_u64()
            .ok_or_else(|| anyhow!("Cognitiva recovery entry size is missing"))?;
        expected_total = expected_total.checked_add(expected_size)
            .ok_or_else(|| anyhow!("Cognitiva recovery manifest size overflow"))?;
        if expected_total > MAX_BYTES {
            bail!("Cognitiva recovery manifest exceeds payload limit");
        }
        let expected_hash = entry["sha256"].as_str()
            .ok_or_else(|| anyhow!("Cognitiva recovery entry hash is missing"))?;
        if expected_hash.len() != 64 || !expected_hash.bytes().all(|b| b.is_ascii_hexdigit()) {
            bail!("Cognitiva recovery entry hash is invalid");
        }
        let target = root.join(relative_path);
        // A missing leaf is a normal partial-copy outcome; any reparse point
        // or unexpected intermediate entry is unsafe and aborts diagnosis.
        let mut absent = false;
        for ancestor in target.ancestors() {
            match fs::symlink_metadata(ancestor) {
                Ok(metadata) => {
                    if metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
                        bail!("Cognitiva recovery encountered a redirected path");
                    }
                    if ancestor != target && !metadata.is_dir() {
                        bail!("Cognitiva recovery encountered a non-directory ancestor");
                    }
                }
                Err(error) if error.kind() == io::ErrorKind::NotFound => absent = true,
                Err(error) => return Err(error.into()),
            }
        }
        if absent {
            diagnosis.missing += 1;
            continue;
        }
        let metadata = fs::symlink_metadata(&target)?;
        if !metadata.is_file() || metadata.len() != expected_size {
            diagnosis.mismatched += 1;
            continue;
        }
        let mut source = match File::open(&target) {
            Ok(file) => file,
            Err(error) if error.kind() == io::ErrorKind::PermissionDenied => {
                diagnosis.unreadable += 1;
                continue;
            }
            Err(error) => return Err(error.into()),
        };
        let mut digest = Sha256::new();
        let mut count = 0u64;
        let mut buf = [0u8; 64 * 1024];
        loop {
            let n = match source.read(&mut buf) {
                Ok(n) => n,
                Err(error) if error.kind() == io::ErrorKind::PermissionDenied => {
                    diagnosis.unreadable += 1;
                    count = u64::MAX;
                    break;
                }
                Err(error) => return Err(error.into()),
            };
            if n == 0 { break; }
            count = count.checked_add(n as u64)
                .ok_or_else(|| anyhow!("Cognitiva recovery file size overflow"))?;
            if count > expected_size { break; }
            digest.update(&buf[..n]);
        }
        if count == u64::MAX {
            continue;
        }
        if count != expected_size || format!("{:x}", digest.finalize()) != expected_hash.to_ascii_lowercase() {
            diagnosis.mismatched += 1;
        } else {
            diagnosis.verified += 1;
        }
    }
    if manifest["total_bytes"].as_u64() != Some(expected_total) {
        bail!("Cognitiva recovery manifest total size is invalid");
    }
    Ok(diagnosis)
}

/// Validate the two durable backup files without restoring any data.
/// A caller must supply the original, previously recorded manifest digest.
/// This proves only that the EXE and manifest pair remain unchanged, not that
/// the entire former installation can be reconstructed.
pub(super) fn verify_persisted_recovery_pair(
    backup_root: &Path,
    expected_manifest_sha256: &str,
) -> ResultType<()> {
    const MAX_EXE: u64 = 1024 * 1024 * 1024;
    const MAX_MANIFEST: u64 = 32 * 1024 * 1024;
    if !backup_root.is_absolute() || expected_manifest_sha256.len() != 64
        || !expected_manifest_sha256.bytes().all(|byte| byte.is_ascii_hexdigit())
    {
        bail!("Cognitiva recovery location or recorded digest is invalid");
    }
    let manifest_path = backup_root.join(MANIFEST_FILE);
    check_regular_ancestors(&manifest_path, backup_root)?;
    let manifest_meta = fs::symlink_metadata(&manifest_path)?;
    if !manifest_meta.is_file() || manifest_meta.len() > MAX_MANIFEST {
        bail!("Cognitiva recovery manifest is missing or oversized");
    }
    let bytes = fs::read(&manifest_path)?;
    let digest = Sha256::digest(&bytes);
    if format!("{:x}", digest) != expected_manifest_sha256.to_ascii_lowercase() {
        bail!("Cognitiva persistent recovery manifest digest mismatch");
    }
    let manifest: serde_json::Value = serde_json::from_slice(&bytes)?;
    if manifest["schema_version"].as_u64() != Some(1)
        || manifest["product"].as_str() != Some("CognitivaRemote")
        || manifest["kind"].as_str() != Some("source-payload-snapshot")
    {
        bail!("Cognitiva recovery manifest identity is invalid");
    }
    let list = manifest["files"].as_array()
        .ok_or_else(|| anyhow!("Cognitiva recovery manifest has no files"))?;
    let exe = list.iter()
        .find(|entry| entry["path"].as_str() == Some("CognitivaRemote.exe"))
        .ok_or_else(|| anyhow!("Cognitiva recovery manifest lacks its main EXE"))?;
    let expected = exe["sha256"].as_str()
        .ok_or_else(|| anyhow!("Cognitiva recovery main EXE has no SHA-256"))?;
    let exe_size = exe["size"].as_u64()
        .ok_or_else(|| anyhow!("Cognitiva recovery main EXE has no size"))?;
    if expected.len() != 64 || !expected.bytes().all(|byte| byte.is_ascii_hexdigit())
        || exe_size > MAX_EXE
    {
        bail!("Cognitiva recovery executable digest or size is invalid");
    }
    let exe_path = backup_root.join("CognitivaRemote.exe");
    check_regular_ancestors(&exe_path, backup_root)?;
    let exe_info = fs::symlink_metadata(&exe_path)?;
    if !exe_info.is_file() || exe_info.len() != exe_size {
        bail!("Cognitiva recovery executable is missing or changed");
    }
    let mut source = File::open(&exe_path)?;
    let mut hash = Sha256::new();
    let mut read_bytes = 0u64;
    let mut buffer = [0u8; 64 * 1024];
    loop {
        let n = source.read(&mut buffer)?;
        if n == 0 { break; }
        read_bytes += n as u64;
        if read_bytes > exe_size {
            bail!("Cognitiva recovery executable grew during verification");
        }
        hash.update(&buffer[..n]);
    }
    if read_bytes != exe_size
        || format!("{:x}", hash.finalize()) != expected.to_ascii_lowercase()
    {
        bail!("Cognitiva recovery executable SHA-256 differs");
    }
    Ok(())
}

/// Look up the original installed executable digest only after a complete
/// integrity check of the existing installation. This value is used to
/// verify a temporary protected backup, never to authorize deletion.
pub(super) fn verified_original_exe_sha256(root: &Path) -> ResultType<String> {
    verify_installed_payload(root)?;
    let manifest_path = root.join(MANIFEST_FILE);
    check_regular_ancestors(&manifest_path, root)?;
    let manifest: serde_json::Value = serde_json::from_slice(&fs::read(manifest_path)?)?;
    let files = manifest["files"]
        .as_array()
        .ok_or_else(|| anyhow!("Cognitiva previous manifest lacks files"))?;
    let exe = files.iter().find(|entry| {
        entry["path"].as_str() == Some("CognitivaRemote.exe")
    }).ok_or_else(|| anyhow!("Cognitiva previous manifest lacks its main executable"))?;
    let sha = exe["sha256"]
        .as_str()
        .ok_or_else(|| anyhow!("Cognitiva previous executable lacks SHA-256"))?;
    if sha.len() != 64 || !sha.bytes().all(|byte| byte.is_ascii_hexdigit()) {
        bail!("Cognitiva previous executable SHA-256 is invalid");
    }
    Ok(sha.to_ascii_lowercase())
}

/// Digest of a fully verified installed baseline, including manifest contents.
/// The returned digest only identifies this particular on-disk snapshot.
/// It is not a signature and cannot establish ownership or authorise deletion.
pub(super) fn verified_installed_baseline_digest(root: &Path) -> ResultType<String> {
    verify_installed_payload(root)?;
    let manifest_path = root.join(MANIFEST_FILE);
    check_regular_ancestors(&manifest_path, root)?;
    let info = fs::symlink_metadata(&manifest_path)?;
    if !info.is_file()
        || info.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0
        || info.len() > 32 * 1024 * 1024
    {
        bail!("Cognitiva baseline manifest changed or is unsafe");
    }
    let mut file = File::open(&manifest_path)?;
    let mut hash = Sha256::new();
    let mut bytes = 0u64;
    let mut buffer = [0u8; 64 * 1024];
    loop {
        let read = file.read(&mut buffer)?;
        if read == 0 { break; }
        bytes += read as u64;
        if bytes > 32 * 1024 * 1024 {
            bail!("Cognitiva baseline manifest exceeded size limit");
        }
        hash.update(&buffer[..read]);
    }
    if bytes != info.len() {
        bail!("Cognitiva baseline manifest changed during inspection");
    }
    Ok(format!("{:x}", hash.finalize()))
}

fn check_regular_ancestors(path: &Path, root: &Path) -> ResultType<()> {
    if !path.starts_with(root) {
        bail!("Cognitiva manifest path escapes the installation directory");
    }
    for component in path.ancestors() {
        if component.as_os_str().is_empty() { continue; }
        let metadata = fs::symlink_metadata(component)?;
        if metadata.file_attributes() & FILE_ATTRIBUTE_REPARSE_POINT != 0 {
            bail!("Cognitiva installed payload contains a redirected path");
        }
        if component != path && !metadata.is_dir() {
            bail!("Cognitiva installed payload ancestor is not a directory");
        }
    }
    Ok(())
}
