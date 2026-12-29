"""One-command live demonstration script for Naga Laxmi's deliverables (N1-N6)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from project_intelligence import (
    analyze_project,
    check_deployment_compatibility,
    prepare_codemind_files,
)

ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = ROOT / "samples" / "projects"
ZIPS_MANIFEST = ROOT / "samples" / "zips" / "MANIFEST.json"


def print_banner(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main() -> int:
    print_banner("1. SAMPLE PROJECTS & ZIP TEST SET SUMMARY (N1)")
    manifest = json.loads(ZIPS_MANIFEST.read_text(encoding="utf-8"))
    print(f"Valid ZIP fixtures  : {len(manifest['valid'])}")
    print(f"Invalid ZIP fixtures: {len(manifest['invalid'])}")

    print_banner("2. SCANNING & TECHNOLOGY DETECTION DEMO (N2-N5)")
    demo_samples = [
        ("fullstack-react-spring", "PRJ-001"),
        ("react-vite-app", "PRJ-REACT"),
        ("python-fastapi-api", "PRJ-FASTAPI"),
        ("python-django-app", "PRJ-DJANGO"),
        ("java-spring-boot-app", "PRJ-SPRING"),
        ("java-gradle-spring", "PRJ-GRADLE"),
        ("unknown-project", "PRJ-UNK"),
    ]
    for folder, project_id in demo_samples:
        report = analyze_project(SAMPLES_DIR / folder, project_id=project_id)
        compat = check_deployment_compatibility(report)
        print(
            f"- {folder:<24} | type={report['project_type']:<10} "
            f"| langs={report['languages']} | frameworks={report['frameworks']} "
            f"| deploy_compat={compat['compatible']}"
        )

    print_banner("3. FULL JSON OUTPUT FOR FULL-STACK SAMPLE (SECTION 10 CONTRACT)")
    fullstack_report = analyze_project(SAMPLES_DIR / "fullstack-react-spring", project_id="PRJ-001")
    print(json.dumps(fullstack_report, indent=2))

    print_banner("4. CODEMIND FILE PREPARATION DEMO (N6 / MODULE 05 SUPPORT)")
    prepared = prepare_codemind_files(SAMPLES_DIR / "python-fastapi-api")
    for item in prepared:
        print(f"- {item['path']} ({item['line_count']} lines, {item['size_bytes']} bytes)")

    print_banner("5. RUNNING AUTOMATED TEST SUITE (N5 / N6)")
    suite = unittest.defaultTestLoader.discover(start_dir=str(ROOT / "tests"), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
