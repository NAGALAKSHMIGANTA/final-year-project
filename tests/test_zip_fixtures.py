"""Validation tests for N1 / N6 / Module 03 ZIP test fixtures and safe extraction."""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from project_intelligence import (
    ZipLimits,
    ZipValidationError,
    analyze_project,
    validate_and_extract_zip,
    validate_zip_archive,
)

ZIPS_DIR = Path(__file__).resolve().parent.parent / "samples" / "zips"
MANIFEST_PATH = ZIPS_DIR / "MANIFEST.json"


class TestZipFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_valid_zips_pass_validation_and_extract_safely(self) -> None:
        for entry in self.manifest["valid"]:
            zip_path = ZIPS_DIR / entry["filename"]
            self.assertTrue(zip_path.exists(), f"Missing valid fixture: {zip_path}")
            with tempfile.TemporaryDirectory() as tmp:
                extracted = validate_and_extract_zip(zip_path, tmp)
                self.assertEqual(len(extracted), entry["file_count"])
                report = analyze_project(tmp, project_id=entry["project"])
                self.assertIn("project_type", report)

    def test_invalid_zips_are_rejected_with_expected_reasons(self) -> None:
        expected_reasons = {
            "zero_byte.zip": "empty_file",
            "empty_archive.zip": "empty_archive",
            "corrupted.zip": "corrupted_archive",
            "not_a_zip_disguised.zip": "corrupted_archive",
            "plain_notes.txt": "disallowed_extension",
            "path_traversal.zip": "path_traversal",
            "absolute_path.zip": "absolute_entry_path",
            "excessive_file_count.zip": "excessive_file_count",
        }
        limits = ZipLimits(max_file_count=1000)

        for fname, expected_reason in expected_reasons.items():
            zip_path = ZIPS_DIR / fname
            self.assertTrue(zip_path.exists(), f"Missing invalid fixture: {fname}")
            with self.assertRaises(ZipValidationError) as ctx:
                validate_zip_archive(zip_path, limits=limits)
            self.assertEqual(ctx.exception.reason, expected_reason, f"Mismatch for {fname}")

        # Double check path traversal archive never writes outside extraction dir
        with tempfile.TemporaryDirectory() as tmp:
            extract_target = Path(tmp) / "sandbox_extract"
            with self.assertRaises(ZipValidationError):
                validate_and_extract_zip(ZIPS_DIR / "path_traversal.zip", extract_target)
            self.assertFalse((Path(tmp) / "outside_target.txt").exists())


if __name__ == "__main__":
    unittest.main()
