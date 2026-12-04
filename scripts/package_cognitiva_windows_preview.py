#!/usr/bin/env python3
"""Package a compiled Windows Flutter directory for internal review.

This script packages only a compiled Cognitiva Windows runner, never renames
an executable, installs services or creates an MSI. The resulting ZIP is NOT
approved for installation or distribution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ALLOWED_ARCHES = ("x64", "arm64")
REQUIRED = ("CognitivaRemote.exe", "librustdesk.dll")
NOTICE = """Cognitiva Remote — pacote de avaliação técnica

Este pacote é uma prévia, sem homologação, assinatura ou instalador.
NÃO instalar, distribuir a clientes, executar em computadores com RustDesk
existente ou utilizar em produção antes da validação de coexistência,
autenticação, licenciamento e segurança.

O executável deve ter identidade técnica CognitivaRemote.exe e a biblioteca
continua denominada librustdesk.dll. Este ZIP não renomeia arquivos.
Projeto original: https://github.com/rustdesk/rustdesk
Fork: https://github.com/Valneyfc/CognitivaRemote
Licença principal: AGPL-3.0; consultar LICENCE no repositório.
"""


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package(source: Path, destination: Path, version: str, arch: str) -> Path:
    source = source.resolve(strict=True)
    if not source.is_dir():
        raise ValueError("Source must be a directory")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}(?:[-+][A-Za-z0-9.]+)?", version):
        raise ValueError("Invalid version")
    if arch not in ALLOWED_ARCHES:
        raise ValueError("Unsupported architecture")
    missing = [name for name in REQUIRED if not (source / name).is_file()]
    if missing:
        raise ValueError("Compiled Windows bundle is incomplete: " + ", ".join(missing))
    # A RustDesk executable in this bundle would make the identity ambiguous.
    # Do not turn an upstream build into a Cognitiva-labelled preview.
    if any(p.name.casefold() == "rustdesk.exe" for p in source.rglob("*") if p.is_file()):
        raise ValueError("Upstream RustDesk executable is not allowed in Cognitiva preview")
    files = sorted(p for p in source.rglob("*") if p.is_file())
    if any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("Links are not accepted in portable package inputs")
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / f"CognitivaRemote-PREVIEW-{version}-windows-{arch}.zip"
    if archive.resolve() in files:
        raise ValueError("Output archive cannot be inside input files")
    manifest = {
        "product": "Cognitiva Remote",
        "stage": "development-preview-not-for-distribution",
        "version": version,
        "architecture": arch,
        "upstream": "RustDesk OSS",
        "files": {
            p.relative_to(source).as_posix(): file_hash(p) for p in files
        },
    }
    # No user-controlled absolute paths are placed in the artifact.
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("AVISO-NAO-DISTRIBUIR.txt", NOTICE)
        z.writestr("cognitiva-manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        for p in files:
            z.write(p, arcname="app/" + p.relative_to(source).as_posix())
    return archive


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--arch", choices=ALLOWED_ARCHES, required=True)
    args = parser.parse_args()
    print(package(args.source, args.output_dir, args.version, args.arch))


if __name__ == "__main__":
    main()
