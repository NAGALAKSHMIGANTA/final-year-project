"""CLI runner for project_intelligence (`python -m project_intelligence <dir>`)."""

from __future__ import annotations

import argparse
import json
import sys

from .analyzer import analyze_project


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan and detect technologies in an extracted project directory."
    )
    parser.add_argument("project_dir", help="Path to extracted project root directory.")
    parser.add_argument("--project-id", default=None, help="Optional project ID (e.g. PRJ-001).")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    args = parser.parse_args(argv)

    try:
        report = analyze_project(args.project_dir, project_id=args.project_id)
    except (FileNotFoundError, NotADirectoryError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    indent = 2 if args.pretty else None
    print(json.dumps(report, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
