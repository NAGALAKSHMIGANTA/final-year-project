"""Tests for deployment compatibility checks (N6)."""

from __future__ import annotations

import unittest
from pathlib import Path

from project_intelligence import analyze_project, check_deployment_compatibility

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples" / "projects"


class TestCompatibilityChecks(unittest.TestCase):
    def test_supported_samples_are_compatible(self) -> None:
        for sample in (
            "react-vite-app",
            "python-fastapi-api",
            "python-django-app",
            "java-spring-boot-app",
            "java-gradle-spring",
            "fullstack-react-spring",
        ):
            report = analyze_project(SAMPLES_DIR / sample, project_id=sample)
            compat = check_deployment_compatibility(report)
            self.assertTrue(compat["compatible"], f"Expected {sample} compatible: {compat}")
            self.assertFalse(compat["commands_verified"])
            self.assertTrue(len(compat["recommended_health_checks"]) >= 1)

    def test_unknown_project_is_marked_incompatible(self) -> None:
        report = analyze_project(SAMPLES_DIR / "unknown-project", project_id="PRJ-UNK")
        compat = check_deployment_compatibility(report)
        self.assertFalse(compat["compatible"])
        self.assertEqual(compat["matched_stacks"], [])


if __name__ == "__main__":
    unittest.main()
