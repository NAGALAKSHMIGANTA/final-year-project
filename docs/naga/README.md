# Naga Laxmi — Module 04 & Module 12 Implementation Guide

This directory contains the implementation documentation, sample inventories, schemas, test checklists, and test reports for **Naga Laxmi's** assigned deliverables (Tasks **N1–N6**).

## Quick Start

Run the full automated unit, regression, and fixture test suite (Python 3.11+ stdlib only, zero external dependencies):

```bash
python -m unittest discover -s tests -v
```

Analyze any extracted project directory via CLI:

```bash
python -m project_intelligence samples/projects/fullstack-react-spring --project-id PRJ-001 --pretty
```

Regenerate ZIP test fixtures (valid + invalid/unsafe archives):

```bash
python samples/build_test_zips.py
```

## Integration Interface for Laxmi (Backend) & Leela (Frontend)

```python
from project_intelligence import analyze_project, prepare_codemind_files, scan_project

report = analyze_project("/path/to/extracted/project", project_id="PRJ-001")
indexable_files = prepare_codemind_files("/path/to/extracted/project")
```

## Deliverable Map

| Task | Scope | Location |
| :--- | :--- | :--- |
| **N1** | Sample projects, file-type reference, ZIP test set, expected results | `samples/projects/`, `samples/zips/`, `docs/naga/N1_*.md` |
| **N2** | Safe file scanner, ignore rules, binary/size protection | `project_intelligence/scanner.py`, `project_intelligence/config.py`, `docs/naga/N2_file_scanner_spec.md` |
| **N3** | Modular language & framework detectors + safe manifest parsers | `project_intelligence/parsers.py`, `project_intelligence/detectors/` |
| **N4** | Structure summary, dependency list, entry points, unverified commands | `project_intelligence/summary.py` |
| **N5** | Single API-ready entrypoint, JSON schema, regression tests | `project_intelligence/analyzer.py`, `schemas/detection_result.schema.json`, `tests/` |
| **N6** | Compatibility matrix, E2E test checklist, bug template, test report, developer & user guides | `docs/naga/N6_*.md`, `docs/naga/DEVELOPER_GUIDE.md`, `docs/naga/USER_GUIDE.md` |
