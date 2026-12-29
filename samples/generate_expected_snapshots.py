"""Generate expected JSON detection snapshots for all sample projects (N1 / N5)."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from project_intelligence import analyze_project

PROJECTS_DIR = ROOT / "samples" / "projects"
EXPECTED_DIR = ROOT / "samples" / "expected"

SAMPLE_IDS = {
    "react-vite-app": "SAMPLE-REACT-01",
    "python-fastapi-api": "SAMPLE-FASTAPI-01",
    "python-django-app": "SAMPLE-DJANGO-01",
    "java-spring-boot-app": "SAMPLE-SPRING-01",
    "java-gradle-spring": "SAMPLE-GRADLE-01",
    "fullstack-react-spring": "SAMPLE-FULLSTACK-01",
    "unknown-project": "SAMPLE-UNKNOWN-01",
}


def main() -> None:
    EXPECTED_DIR.mkdir(parents=True, exist_ok=True)
    for folder_name, project_id in SAMPLE_IDS.items():
        report = analyze_project(PROJECTS_DIR / folder_name, project_id=project_id)
        out_path = EXPECTED_DIR / f"{folder_name}.json"
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {out_path.name}: type={report['project_type']}, langs={report['languages']}, fws={report['frameworks']}")


if __name__ == "__main__":
    main()
