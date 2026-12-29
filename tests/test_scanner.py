"""Unit tests for safe file scanner (N2) and CodeMind file preparation (N6)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from project_intelligence import ScanConfig, prepare_codemind_files, scan_project


class TestFileScanner(unittest.TestCase):
    def test_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = scan_project(tmp)
            self.assertEqual(res.files, [])
            self.assertEqual(res.skipped_files, [])
            self.assertEqual(res.total_files_scanned, 0)
            self.assertFalse(res.truncated)

    def test_nested_and_unusual_extensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "nested").mkdir(parents=True)
            (root / "src" / "nested" / "app.py").write_text("print('hi')\n", encoding="utf-8")
            (root / "Makefile").write_text("all:\n\techo ok\n", encoding="utf-8")
            (root / "notes.customxyz").write_text("custom data\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_app.py").write_text("assert True\n", encoding="utf-8")

            res = scan_project(root)
            by_path = {f.path: f for f in res.files}

            self.assertEqual(set(by_path.keys()), {"Makefile", "notes.customxyz", "src/nested/app.py", "tests/test_app.py"})
            self.assertEqual(by_path["src/nested/app.py"].category, "source")
            self.assertEqual(by_path["src/nested/app.py"].extension, ".py")
            self.assertEqual(by_path["tests/test_app.py"].category, "test")
            self.assertEqual(by_path["Makefile"].extension, "")
            self.assertEqual(by_path["Makefile"].category, "other")
            self.assertEqual(by_path["notes.customxyz"].extension, ".customxyz")

    def test_ignored_directories_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for ignored in ("node_modules/pkg", ".git/objects", "dist", "build", "__pycache__", ".venv/lib"):
                d = root / ignored
                d.mkdir(parents=True)
                (d / "ignored.js").write_text("console.log('skip');\n", encoding="utf-8")

            (root / "src").mkdir()
            (root / "src" / "index.js").write_text("console.log('keep');\n", encoding="utf-8")

            res = scan_project(root)
            paths = [f.path for f in res.files]
            self.assertEqual(paths, ["src/index.js"])
            self.assertIn("node_modules", res.ignored_dirs_encountered)
            self.assertIn(".git", res.ignored_dirs_encountered)
            self.assertIn("dist", res.ignored_dirs_encountered)

    def test_large_and_binary_files_skipped_safely(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "small.txt").write_text("hello\n", encoding="utf-8")
            (root / "huge.txt").write_text("A" * 500, encoding="utf-8")
            (root / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            (root / "mystery.dat").write_bytes(b"\x00\x01\x02\xff\xfe\xfdbinary")

            cfg = ScanConfig(max_file_size_bytes=100)
            res = scan_project(root, config=cfg)

            kept = [f.path for f in res.files]
            skipped = {f.path: f.skipped_reason for f in res.skipped_files}
            self.assertEqual(kept, ["small.txt"])
            self.assertEqual(skipped["huge.txt"], "exceeds_max_file_size")
            self.assertEqual(skipped["logo.png"], "binary_file")
            self.assertEqual(skipped["mystery.dat"], "binary_file")

    def test_max_files_limit_truncates_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(10):
                (root / f"f{i}.txt").write_text("x\n", encoding="utf-8")

            res = scan_project(root, config=ScanConfig(max_files=4))
            self.assertTrue(res.truncated)
            self.assertEqual(len(res.files), 4)
            self.assertTrue(any("max_files" in w for w in res.warnings))

    def test_codemind_file_preparation_excludes_secrets_and_binaries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("API_KEY=super-secret\n", encoding="utf-8")
            (root / ".env.example").write_text("API_KEY=changeme\n", encoding="utf-8")
            (root / "private.pem").write_text("-----BEGIN PRIVATE KEY-----\n", encoding="utf-8")
            (root / "app.py").write_text("line1\nline2\n", encoding="utf-8")
            (root / "icon.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00")

            prepared = prepare_codemind_files(root)
            paths = [item["path"] for item in prepared]
            self.assertEqual(paths, [".env.example", "app.py"])
            app_entry = next(item for item in prepared if item["path"] == "app.py")
            self.assertEqual(app_entry["line_count"], 2)


if __name__ == "__main__":
    unittest.main()
