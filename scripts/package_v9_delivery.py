"""Create and verify a V9 source/data ZIP without local secrets or build caches."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import zipfile
from pathlib import Path


EXCLUDED_DIRS = {
    ".git", ".venv", "venv", "node_modules", "dist", "bin", "obj",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "test-results", "playwright-report", "coverage", "work",
}
SENSITIVE_DIRS = {"secrets", "credentials", ".config", ".ssh"}
SENSITIVE_BASENAMES = {
    "credentials.json", "application_default_credentials.json", "token.json",
    "oauth.json", "service-account.json", "id_rsa", "id_ed25519",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".kdbx"}
PRIVATE_KEY_MARKERS = (
    b"-----BEGIN PRIVATE KEY-----",
    b"-----BEGIN RSA PRIVATE KEY-----",
    b"-----BEGIN EC PRIVATE KEY-----",
    b"-----BEGIN OPENSSH PRIVATE KEY-----",
)
PRIVATE_KEY_LINE = re.compile(
    rb"(?m)^[ \t]*-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----[ \t]*$"
)
SECRET_VALUE = re.compile(
    rb'(?i)["\'](?:client_secret|refresh_token|access_token|private_key|api_key)["\']'
    rb'\s*:\s*["\'](?!YOUR_|REPLACE|<|\$\{)[^"\']{20,}["\']'
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def secret_content(path: Path) -> bool:
    # Inspect only likely text/config files; never include their content in output.
    if path.suffix.lower() not in {".json", ".jsonl", ".txt", ".yaml", ".yml", ".toml", ".xml", ".py", ".ps1", ".conf", ".env"}:
        return False
    try:
        if path.stat().st_size > 64 * 1024 * 1024:
            return False
        content = path.read_bytes()
    except OSError:
        return True
    # Source code and tests can contain literal fake secrets to test redaction.
    # Detect actual PEM blocks there by their own line; apply key/value scanning
    # to configuration and data files.
    if path.suffix.lower() == ".py":
        return bool(PRIVATE_KEY_LINE.search(content))
    return bool(PRIVATE_KEY_LINE.search(content)) or bool(SECRET_VALUE.search(content))


def excluded(path: Path, root: Path) -> bool:
    relative = path.relative_to(root)
    parts = [part.lower() for part in relative.parts]
    if any(part in EXCLUDED_DIRS for part in parts[:-1]):
        return True
    if any(part in SENSITIVE_DIRS for part in parts[:-1]):
        return True
    name = path.name.lower()
    if name == ".env" or name.startswith(".env."):
        return True
    if name in SENSITIVE_BASENAMES or path.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    if name.endswith((".secret", ".credentials", ".token")):
        return True
    if path.suffix.lower() == ".zip":
        return True
    if path.is_symlink() or secret_content(path):
        return True
    return False


def create(root: Path, output: Path) -> dict:
    root = root.resolve()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite archive: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)

    files: list[Path] = []
    skipped = 0
    total_bytes = 0
    for current, dirs, names in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        dirs[:] = [d for d in dirs if d.lower() not in EXCLUDED_DIRS | SENSITIVE_DIRS]
        for name in names:
            path = current_path / name
            if path.resolve() == output:
                continue
            if excluded(path, root):
                skipped += 1
                continue
            files.append(path)
            total_bytes += path.stat().st_size

    with zipfile.ZipFile(output, mode="x", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=5, allowZip64=True) as archive:
        for path in sorted(files, key=lambda p: p.relative_to(root).as_posix().lower()):
            archive.write(path, arcname=path.relative_to(root).as_posix())

    with zipfile.ZipFile(output, mode="r") as archive:
        bad_entry = archive.testzip()
        names = archive.namelist()
    if bad_entry:
        raise ValueError(f"ZIP CRC failed for entry: {bad_entry}")
    if any(any(part.lower() in EXCLUDED_DIRS | SENSITIVE_DIRS for part in Path(n).parts) for n in names):
        raise ValueError("Excluded cache or private directory found in ZIP")
    if any(Path(n).name.lower() == ".env" or Path(n).name.lower().startswith(".env.")
           or Path(n).suffix.lower() in SENSITIVE_SUFFIXES for n in names):
        raise ValueError("Secret-like filename found in ZIP")

    return {
        "archive": str(output),
        "files": len(names),
        "uncompressed_bytes": total_bytes,
        "archive_bytes": output.stat().st_size,
        "skipped_secret_cache_or_zip_files": skipped,
        "sha256": sha256(output),
        "crc_test": "passed",
        "excluded_directory_names": sorted(EXCLUDED_DIRS | SENSITIVE_DIRS),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(create(args.root, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
