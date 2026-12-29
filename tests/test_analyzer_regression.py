"""Integration and regression tests across all sample projects and schema contract (N5)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from project_intelligence import analyze_project

ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT / "samples" / "projects"
EXPECTED_DIR = ROOT / "samples" / "expected"
SCHEMA_PATH = ROOT / "schemas" / "detection_result.schema.json"


class TestAnalyzerRegression(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.required_keys = set(self.schema["required"])

    def _assert_matches_contract(self, report: dict) -> None:
        self.assertTrue(self.required_keys.issubset(report.keys()))
        self.assertIn(report["project_type"], {"frontend", "backend", "full_stack", "unknown"})
        for cmd in report["build_commands"] + report["start_commands"]:
            self.assertIs(cmd["verified"], False)

    def test_react_vite_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "react-vite-app", project_id="PRJ-REACT")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "frontend")
        self.assertEqual(report["languages"], ["TypeScript", "HTML"])
        self.assertIn("React", report["frameworks"])
        self.assertIn("Vite", report["frameworks"])
        self.assertEqual(report["package_managers"], ["npm"])
        self.assertEqual(report["unknowns"], [])

    def test_python_fastapi_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "python-fastapi-api", project_id="PRJ-FASTAPI")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "backend")
        self.assertEqual(report["languages"], ["Python"])
        self.assertEqual(report["frameworks"], ["FastAPI"])
        self.assertEqual(report["package_managers"], ["pip"])
        self.assertEqual(report["unknowns"], [])

    def test_python_django_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "python-django-app", project_id="PRJ-DJANGO")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "backend")
        self.assertEqual(report["languages"], ["Python"])
        self.assertEqual(report["frameworks"], ["Django"])
        self.assertIn("manage.py", [e["path"] for e in report["entry_points"]])

    def test_java_spring_boot_maven_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "java-spring-boot-app", project_id="PRJ-SPRING")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "backend")
        self.assertEqual(report["languages"], ["Java"])
        self.assertEqual(report["frameworks"], ["Spring Boot"])
        self.assertEqual(report["package_managers"], ["Maven"])

    def test_java_spring_boot_gradle_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "java-gradle-spring", project_id="PRJ-GRADLE")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "backend")
        self.assertEqual(report["languages"], ["Java"])
        self.assertEqual(report["frameworks"], ["Spring Boot"])
        self.assertEqual(report["package_managers"], ["Gradle"])

    def test_fullstack_react_spring_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "fullstack-react-spring", project_id="PRJ-001")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "full_stack")
        self.assertEqual(set(report["languages"]), {"JavaScript", "Java", "HTML"})
        self.assertEqual(set(report["frameworks"]), {"React", "Vite", "Spring Boot"})
        self.assertEqual(set(report["package_managers"]), {"npm", "Maven"})

    def test_unknown_project_sample(self) -> None:
        report = analyze_project(SAMPLES_DIR / "unknown-project", project_id="PRJ-UNK")
        self._assert_matches_contract(report)
        self.assertEqual(report["project_type"], "unknown")
        self.assertEqual(report["frameworks"], [])
        self.assertTrue(len(report["unknowns"]) >= 1)

    def test_malformed_manifests_do_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_dir = Path(tmp)
            (bad_dir / "package.json").write_text(
                '{ "name": "broken-json", "dependencies": { "react": "^18.0.0"\n',
                encoding="utf-8",
            )
            (bad_dir / "pom.xml").write_text("<project><broken></project>\n", encoding="utf-8")
            (bad_dir / "pyproject.toml").write_text('[project\nname = "broken-toml"\n', encoding="utf-8")

            report = analyze_project(bad_dir, project_id="PRJ-BAD")
            self._assert_matches_contract(report)
            self.assertEqual(report["project_type"], "unknown")
            self.assertEqual(report["frameworks"], [])
            self.assertGreaterEqual(len(report["warnings"]), 3)
            self.assertGreaterEqual(len(report["unknowns"]), 3)

    def test_cli_invocation_outputs_valid_json(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "project_intelligence", str(SAMPLES_DIR / "python-fastapi-api"), "--project-id", "CLI-1"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(proc.stdout)
        self._assert_matches_contract(payload)
        self.assertEqual(payload["project_id"], "CLI-1")

    def test_expected_snapshots_match_live_analysis(self) -> None:
        snapshot_files = sorted(EXPECTED_DIR.glob("*.json"))
        self.assertEqual(len(snapshot_files), 7)
        for snap_path in snapshot_files:
            expected = json.loads(snap_path.read_text(encoding="utf-8"))
            actual = analyze_project(
                SAMPLES_DIR / snap_path.stem,
                project_id=expected["project_id"],
            )
            # IDE/runtime tools may create ignored directories (.gradle, build, __pycache__)
            actual_norm = {**actual, "scan_summary": {**actual["scan_summary"], "ignored_dirs_encountered": []}}
            expected_norm = {**expected, "scan_summary": {**expected["scan_summary"], "ignored_dirs_encountered": []}}
            self.assertEqual(actual_norm, expected_norm, f"Snapshot mismatch for {snap_path.name}")


if __name__ == "__main__":
    unittest.main()
