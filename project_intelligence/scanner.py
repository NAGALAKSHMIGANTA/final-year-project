"""Safe project directory scanner (N2) and CodeMind file-preparation helper (N6)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .config import (
    ASSET_EXTENSIONS,
    CONFIG_EXTENSIONS,
    CONFIG_FILENAMES,
    DOC_EXTENSIONS,
    SECRET_EXTENSIONS,
    SECRET_FILENAME_PATTERNS,
    SOURCE_EXTENSIONS,
    ScanConfig,
)
from .models import ScannedFile, ScanResult


def is_binary_file(path: Path, config: ScanConfig) -> bool:
    """Determine if a file is binary using extension check and a small byte probe."""
    ext = path.suffix.lower()
    if ext in config.binary_extensions:
        return True

    try:
        with path.open("rb") as fh:
            chunk = fh.read(config.binary_probe_bytes)
    except OSError:
        return True

    if not chunk:
        return False

    # Allow UTF-16LE / UTF-16BE text files before null-byte binary check
    if chunk.startswith((b"\xff\xfe", b"\xfe\xff")) and not chunk.startswith(b"\xff\xfe\x00\x00"):
        try:
            chunk.decode("utf-16")
            return False
        except UnicodeDecodeError:
            pass

    if b"\x00" in chunk:
        return True

    # Attempt UTF-8 decode on the probe slice; allow incomplete trailing multibyte sequence.
    try:
        chunk.decode("utf-8")
        return False
    except UnicodeDecodeError as exc:
        if exc.reason == "unexpected end of data" and exc.start >= max(0, len(chunk) - 4):
            return False
        # Fall back to checking proportion of non-printable control bytes
        text_chars = set(range(32, 127)) | {9, 10, 13}
        non_text = sum(1 for b in chunk if b not in text_chars)
        return (non_text / len(chunk)) > 0.30


def classify_file(rel_posix_path: str, extension: str, is_binary: bool) -> str:
    """Classify a file into source, configuration, documentation, test, asset, or other."""
    lower_path = rel_posix_path.lower()
    filename = lower_path.rsplit("/", 1)[-1]
    parts = lower_path.split("/")

    if is_binary or extension in ASSET_EXTENSIONS:
        return "asset"

    if filename in CONFIG_FILENAMES or extension in CONFIG_EXTENSIONS:
        return "configuration"

    is_test_path = (
        any(p in {"test", "tests", "__tests__", "spec", "specs"} for p in parts[:-1])
        or filename.startswith("test_")
        or filename.endswith(("_test.py", ".test.js", ".test.ts", ".test.tsx", ".spec.ts", ".spec.js"))
    )
    if is_test_path and extension in SOURCE_EXTENSIONS:
        return "test"

    if extension in DOC_EXTENSIONS or filename.startswith("readme") or filename.startswith("license"):
        return "documentation"

    if extension in SOURCE_EXTENSIONS:
        return "source"

    return "other"


def is_secret_or_sensitive(rel_posix_path: str) -> bool:
    """Return True if a file is likely a secret/credential file excluded from AI indexing."""
    lower_path = rel_posix_path.lower()
    filename = lower_path.rsplit("/", 1)[-1]
    ext = Path(filename).suffix.lower()

    if filename in {".env.example", ".env.sample", ".env.template"}:
        return False
    if filename in SECRET_FILENAME_PATTERNS or filename.startswith(".env."):
        return True
    if ext in SECRET_EXTENSIONS:
        return True
    return False


def scan_project(project_dir: str | Path, config: ScanConfig | None = None) -> ScanResult:
    """Walk an extracted project directory and build a safe file inventory."""
    cfg = config or ScanConfig()
    root = Path(project_dir).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Project directory does not exist: {project_dir}")
    if not root.is_dir():
        raise NotADirectoryError(f"Project path is not a directory: {project_dir}")

    result = ScanResult(root_path=str(root))
    ignored_lower = {d.lower() for d in cfg.ignored_dirs}
    seen_ignored: set[str] = set()
    accepted_count = 0

    for current_dir, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current_dir)

        # Prune ignored directories and symlinked directories safely
        kept_dirs: list[str] = []
        for dname in sorted(dirnames):
            candidate = current_path / dname
            if dname.lower() in ignored_lower:
                rel_ignored = candidate.relative_to(root).as_posix()
                seen_ignored.add(rel_ignored)
                continue
            if candidate.is_symlink():
                rel_sym = candidate.relative_to(root).as_posix()
                result.warnings.append(f"Skipped symlinked directory: {rel_sym}")
                continue
            kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            file_path = current_path / fname
            rel_posix = file_path.relative_to(root).as_posix()
            ext = file_path.suffix.lower()

            if file_path.is_symlink():
                try:
                    resolved = file_path.resolve(strict=True)
                    resolved.relative_to(root)
                except (OSError, ValueError):
                    result.skipped_files.append(
                        ScannedFile(
                            path=rel_posix,
                            extension=ext,
                            size_bytes=0,
                            category="other",
                            is_binary=False,
                            skipped_reason="unsafe_symlink",
                        )
                    )
                    result.warnings.append(f"Skipped unsafe symlink: {rel_posix}")
                    continue

            try:
                size_bytes = file_path.stat().st_size
            except OSError as exc:
                result.warnings.append(f"Could not stat file '{rel_posix}': {exc}")
                continue

            if size_bytes > cfg.max_file_size_bytes:
                result.skipped_files.append(
                    ScannedFile(
                        path=rel_posix,
                        extension=ext,
                        size_bytes=size_bytes,
                        category="other",
                        is_binary=ext in cfg.binary_extensions,
                        skipped_reason="exceeds_max_file_size",
                    )
                )
                continue

            if accepted_count >= cfg.max_files:
                result.truncated = True
                result.warnings.append(
                    f"Scan truncated after reaching max_files limit ({cfg.max_files})."
                )
                break

            binary = is_binary_file(file_path, cfg)
            category = classify_file(rel_posix, ext, binary)
            scanned = ScannedFile(
                path=rel_posix,
                extension=ext,
                size_bytes=size_bytes,
                category=category,
                is_binary=binary,
                skipped_reason="binary_file" if binary else None,
            )
            if binary:
                result.skipped_files.append(scanned)
            else:
                result.files.append(scanned)

            accepted_count += 1
            result.total_size_bytes += size_bytes

        if result.truncated:
            break

    result.ignored_dirs_encountered = sorted(seen_ignored)
    result.total_files_scanned = len(result.files)
    return result


def prepare_codemind_files(
    project_dir: str | Path,
    config: ScanConfig | None = None,
    max_chars_per_file: int = 50_000,
) -> list[dict[str, Any]]:
    """Return indexable non-binary, non-secret text files with line counts for CodeMind prep."""
    cfg = config or ScanConfig()
    scan = scan_project(project_dir, cfg)
    root = Path(scan.root_path)
    prepared: list[dict[str, Any]] = []

    for item in scan.files:
        if item.is_binary or item.skipped_reason is not None:
            continue
        if is_secret_or_sensitive(item.path):
            continue

        full_path = root / item.path
        try:
            text = full_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        truncated = len(text) > max_chars_per_file
        content = text[:max_chars_per_file] if truncated else text
        line_count = len(content.splitlines()) if content else 0

        prepared.append(
            {
                "path": item.path,
                "extension": item.extension,
                "category": item.category,
                "size_bytes": item.size_bytes,
                "line_count": line_count,
                "truncated": truncated,
                "content": content,
            }
        )

    return prepared
