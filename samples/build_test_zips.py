"""Build deterministic valid and invalid ZIP test fixtures for N1 / Module 03 testing."""

from __future__ import annotations

import json
import os
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = ROOT / "projects"
ZIPS_DIR = ROOT / "zips"
IGNORED_DIR_NAMES = {"node_modules", ".git", "build", "dist", ".gradle", "__pycache__", ".venv", "venv", "target"}


def zip_project_dir(source_dir: Path, zip_path: Path) -> int:
    """Create a ZIP archive from a sample project directory and return file count."""
    count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for current_dir, dirnames, filenames in os.walk(source_dir, topdown=True):
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIR_NAMES)
            for fname in sorted(filenames):
                item = Path(current_dir) / fname
                arcname = item.relative_to(source_dir).as_posix()
                zf.write(item, arcname=arcname)
                count += 1
    return count


def build_all() -> dict:
    ZIPS_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, list[dict]] = {"valid": [], "invalid": []}

    valid_projects = [
        "react-vite-app",
        "python-fastapi-api",
        "python-django-app",
        "java-spring-boot-app",
        "java-gradle-spring",
        "fullstack-react-spring",
        "unknown-project",
    ]
    for name in valid_projects:
        proj_dir = PROJECTS_DIR / name
        zip_path = ZIPS_DIR / f"{name}.zip"
        file_count = zip_project_dir(proj_dir, zip_path)
        manifest["valid"].append(
            {
                "filename": zip_path.name,
                "project": name,
                "expected_upload_result": "accept",
                "file_count": file_count,
                "notes": f"Valid ZIP archive for sample project '{name}'.",
            }
        )

    # 1. Zero-byte empty file
    zero_byte = ZIPS_DIR / "zero_byte.zip"
    zero_byte.write_bytes(b"")
    manifest["invalid"].append(
        {
            "filename": zero_byte.name,
            "expected_upload_result": "reject",
            "reason": "empty_file",
            "notes": "0-byte file with .zip extension; not a valid ZIP archive.",
        }
    )

    # 2. Valid ZIP structure with zero entries
    empty_archive = ZIPS_DIR / "empty_archive.zip"
    with zipfile.ZipFile(empty_archive, "w", compression=zipfile.ZIP_DEFLATED):
        pass
    manifest["invalid"].append(
        {
            "filename": empty_archive.name,
            "expected_upload_result": "reject",
            "reason": "empty_archive",
            "notes": "Valid ZIP container containing 0 files.",
        }
    )

    # 3. Corrupted ZIP bytes
    corrupted = ZIPS_DIR / "corrupted.zip"
    corrupted.write_bytes(b"PK\x03\x04\x14\x00corrupted-truncated-payload-0000")
    manifest["invalid"].append(
        {
            "filename": corrupted.name,
            "expected_upload_result": "reject",
            "reason": "corrupted_archive",
            "notes": "Truncated/corrupted ZIP header and payload.",
        }
    )

    # 4. Non-ZIP text disguised as .zip
    fake_zip = ZIPS_DIR / "not_a_zip_disguised.zip"
    fake_zip.write_text("This is plain text, not a ZIP archive.\n", encoding="utf-8")
    manifest["invalid"].append(
        {
            "filename": fake_zip.name,
            "expected_upload_result": "reject",
            "reason": "invalid_zip_magic",
            "notes": "Plain text file renamed to .zip.",
        }
    )

    # 5. Non-ZIP extension
    wrong_ext = ZIPS_DIR / "plain_notes.txt"
    wrong_ext.write_text("Not an allowed upload file extension.\n", encoding="utf-8")
    manifest["invalid"].append(
        {
            "filename": wrong_ext.name,
            "expected_upload_result": "reject",
            "reason": "disallowed_extension",
            "notes": "File extension is .txt instead of .zip.",
        }
    )

    # 6. Path traversal entry (must NEVER be extracted without sanitization!)
    traversal = ZIPS_DIR / "path_traversal.zip"
    with zipfile.ZipFile(traversal, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("../../outside_target.txt", "path traversal test payload\n")
        zf.writestr("safe_readme.txt", "normal file alongside unsafe entry\n")
    manifest["invalid"].append(
        {
            "filename": traversal.name,
            "expected_upload_result": "reject",
            "reason": "path_traversal",
            "notes": "Contains '../../outside_target.txt'; extraction service must reject.",
        }
    )

    # 7. Absolute path entry
    abs_path_zip = ZIPS_DIR / "absolute_path.zip"
    with zipfile.ZipFile(abs_path_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("/etc/passwd_simulation", "absolute path test payload\n")
    manifest["invalid"].append(
        {
            "filename": abs_path_zip.name,
            "expected_upload_result": "reject",
            "reason": "absolute_entry_path",
            "notes": "Contains leading slash entry '/etc/passwd_simulation'; must reject.",
        }
    )

    # 8. Excessive file count test fixture (1,200 tiny entries)
    too_many = ZIPS_DIR / "excessive_file_count.zip"
    with zipfile.ZipFile(too_many, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx in range(1200):
            zf.writestr(f"bulk/file_{idx:04d}.txt", f"item {idx}\n")
    manifest["invalid"].append(
        {
            "filename": too_many.name,
            "expected_upload_result": "reject_if_limit_under_1200",
            "reason": "excessive_file_count",
            "file_count": 1200,
            "notes": "Contains 1,200 files to test file-count limits in upload/scanner.",
        }
    )

    manifest_path = ZIPS_DIR / "MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = build_all()
    print(
        f"Generated {len(result['valid'])} valid and {len(result['invalid'])} invalid ZIP fixtures in {ZIPS_DIR}"
    )
