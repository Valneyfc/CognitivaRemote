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
};

pub(super) const MANIFEST_FILE: &str = ".cognitivaremote-install-manifest.json";
const MAX_FILES: usize = 100_000;
const MAX_BYTES: u64 = 20 * 1024 * 1024 * 1024;
const FILE_ATTRIBUTE_REPARSE_POINT: u32 = 0x0400;

pub(super) fn build_source_manifest(source_dir: &Path) -> ResultType<Vec<u8>> {
    if !source_dir.is_absolute() {
        bail!("Cognitiva source bundle must have an absolute directory");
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
