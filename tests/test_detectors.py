"""Unit tests for modular language and framework detectors (N3)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from project_intelligence import analyze_project


class TestDetectors(unittest.TestCase):
    def test_single_random_file_does_not_guess_framework_or_language(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "random.py").write_text("print('just a script')\n", encoding="utf-8")
            report = analyze_project(root, project_id="PRJ-RAND")
            self.assertEqual(report["project_type"], "unknown")
            self.assertEqual(report["frameworks"], [])
            self.assertEqual(report["languages"], [])
            self.assertTrue(len(report["unknowns"]) >= 1)

    def test_empty_directory_returns_unknown_honestly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = analyze_project(tmp, project_id="PRJ-EMPTY")
            self.assertEqual(report["project_type"], "unknown")
            self.assertEqual(report["languages"], [])
            self.assertEqual(report["frameworks"], [])
            self.assertTrue(any("No programming language" in u for u in report["unknowns"]))

    def test_node_express_backend_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                '{"name":"api","scripts":{"start":"node index.js"},"dependencies":{"express":"^4.19.2"}}',
                encoding="utf-8",
            )
            (root / "index.js").write_text("const express = require('express');\n", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["project_type"], "backend")
            self.assertIn("Express", report["frameworks"])
            self.assertIn("Node.js", report["frameworks"])
            self.assertIn("JavaScript", report["languages"])
            self.assertIn("npm", report["package_managers"])

    def test_python_flask_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "requirements.txt").write_text("flask==3.0.3\n", encoding="utf-8")
            (root / "app.py").write_text("from flask import Flask\napp = Flask(__name__)\n", encoding="utf-8")
            report = analyze_project(root, project_id="PRJ-FLASK")
            self.assertEqual(report["project_type"], "backend")
            self.assertIn("Python", report["languages"])
            self.assertIn("Flask", report["frameworks"])
            self.assertIn("flask --app app run --host 0.0.0.0 --port 5000", [c["command"] for c in report["start_commands"]])

    def test_html_and_css_detected_from_web_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<!doctype html><html><body><h1>Hi</h1></body></html>\n", encoding="utf-8")
            (root / "styles.css").write_text("body { margin: 0; }\n", encoding="utf-8")
            report = analyze_project(root, project_id="PRJ-WEB")
            self.assertIn("HTML", report["languages"])
            self.assertIn("CSS", report["languages"])

    def test_random_empty_html_file_not_guessed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.html").write_text("plain note without html tags\n", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["languages"], [])
            self.assertEqual(report["project_type"], "unknown")


if __name__ == "__main__":
    unittest.main()
