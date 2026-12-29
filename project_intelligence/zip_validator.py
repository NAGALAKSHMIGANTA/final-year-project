"""Safe ZIP validation and extraction utility for N6 testing and Module 03 handoff.

Never executes ZIP contents and rejects path-traversal, absolute, empty,
corrupted, disallowed-extension, and oversized/excessive-entry archives.
"""

from __future__ import annotations

import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class ZipValidationError(ValueError):
    """Raised when an uploaded ZIP fails safety or structural validation."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


@dataclass(frozen=True)
class ZipLimits:
    max_archive_bytes: int = 25 * 1024 * 1024
    max_file_count: int = 1000
    max_uncompressed_bytes: int = 100 * 1024 * 1024


def validate_zip_archive(zip_path: str | Path, limits: ZipLimits | None = None) -> list[zipfile.ZipInfo]:
    """Validate a ZIP file without extracting or executing any contents."""
    cfg = limits or ZipLimits()
    path = Path(zip_path)

    if not path.exists() or not path.is_file():
        raise ZipValidationError("missing_file", f"Archive does not exist: {path}")
    if path.suffix.lower() != ".zip":
        raise ZipValidationError("disallowed_extension", f"Only .zip uploads are allowed (got '{path.suffix}').")

    size = path.stat().st_size
    if size == 0:
        raise ZipValidationError("empty_file", "Uploaded ZIP file is 0 bytes.")
    if size > cfg.max_archive_bytes:
        raise ZipValidationError("archive_too_large", f"ZIP exceeds max allowed size ({cfg.max_archive_bytes} bytes).")

    try:
        with zipfile.ZipFile(path, "r") as zf:
            bad_entry = zf.testzip()
            if bad_entry is not None:
                raise ZipValidationError("corrupted_archive", f"CRC check failed for entry '{bad_entry}'.")
            infos = zf.infolist()
    except zipfile.BadZipFile as exc:
        raise ZipValidationError("corrupted_archive", f"Invalid or corrupted ZIP archive: {exc}") from exc

    file_infos = [info for info in infos if not info.is_dir()]
    if not file_infos:
        raise ZipValidationError("empty_archive", "ZIP archive contains no files.")
    if len(file_infos) > cfg.max_file_count:
        raise ZipValidationError(
            "excessive_file_count",
            f"ZIP contains {len(file_infos)} files, exceeding limit of {cfg.max_file_count}.",
        )

    total_uncompressed = 0
    for info in file_infos:
        raw_name = info.filename.replace("\\", "/")
        if raw_name.startswith("/") or (len(raw_name) >= 2 and raw_name[1] == ":"):
            raise ZipValidationError("absolute_entry_path", f"Unsafe absolute path in ZIP: '{info.filename}'.")
        posix_parts = PurePosixPath(raw_name).parts
        if ".." in posix_parts:
            raise ZipValidationError("path_traversal", f"Unsafe path traversal entry in ZIP: '{info.filename}'.")
        # Reject Unix symlink mode bits inside ZIP metadata (0o120000)
        unix_mode = (info.external_attr >> 16) & 0o170000
        if unix_mode == 0o120000:
            raise ZipValidationError("unsafe_symlink", f"Symlink entries are not permitted: '{info.filename}'.")

        total_uncompressed += info.file_size
        if total_uncompressed > cfg.max_uncompressed_bytes:
            raise ZipValidationError(
                "uncompressed_too_large",
                f"Uncompressed contents exceed limit ({cfg.max_uncompressed_bytes} bytes).",
            )

    return file_infos


def validate_and_extract_zip(
    zip_path: str | Path,
    dest_dir: str | Path,
    limits: ZipLimits | None = None,
) -> list[str]:
    """Validate a ZIP archive and safely extract its files into dest_dir."""
    file_infos = validate_zip_archive(zip_path, limits=limits)
    dest_root = Path(dest_dir).resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in file_infos:
            rel_posix = PurePosixPath(info.filename.replace("\\", "/"))
            target_path = (dest_root / rel_posix).resolve()
            try:
                target_path.relative_to(dest_root)
            except ValueError as exc:
                raise ZipValidationError(
                    "path_traversal", f"Target escaped extraction root: '{info.filename}'."
                ) from exc

            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(rel_posix.as_posix())

    return sorted(extracted)
