"""Unit tests for structure, dependencies, entry points, and unverified commands (N4)."""

from __future__ import annotations

import unittest
from pathlib import Path

from project_intelligence import analyze_project

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples" / "projects"


class TestProjectSummary(unittest.TestCase):
    def test_fullstack_structure_and_unverified_commands(self) -> None:
        report = analyze_project(SAMPLES_DIR / "fullstack-react-spring", project_id="PRJ-FS")
        self.assertEqual(report["project_type"], "full_stack")
        self.assertEqual(report["structure"]["frontend_roots"], ["frontend"])
        self.assertEqual(report["structure"]["backend_roots"], ["backend"])
        self.assertIn("frontend/src", report["structure"]["directories"])
        self.assertIn("App.jsx", report["structure"]["folder_tree"]["frontend"]["src"])

        all_cmds = report["build_commands"] + report["start_commands"]
        self.assertGreaterEqual(len(all_cmds), 4)
        for cmd in all_cmds:
            self.assertFalse(cmd["verified"], f"Suggested command must be unverified: {cmd}")
            self.assertTrue(cmd["source_file"])

    def test_fastapi_entry_point_and_uvicorn_suggestion(self) -> None:
        report = analyze_project(SAMPLES_DIR / "python-fastapi-api", project_id="PRJ-PY")
        self.assertEqual(report["project_type"], "backend")
        entry_paths = [e["path"] for e in report["entry_points"]]
        self.assertIn("app/main.py", entry_paths)
        start_cmds = [c["command"] for c in report["start_commands"]]
        self.assertIn("uvicorn app.main:app --host 0.0.0.0 --port 8000", start_cmds)


if __name__ == "__main__":
    unittest.main()
