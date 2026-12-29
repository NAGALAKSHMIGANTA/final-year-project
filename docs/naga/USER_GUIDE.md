# User & Beginner Guide — Naga Laxmi's Scanner & Testing Suite

## Prerequisites
- **Python 3.11+** (verified on Python 3.14.3; uses only the Python standard library—no `pip install` required for Naga Laxmi's modules).
- Optional: `jsonschema` if you want to run extra schema validation against `schemas/detection_result.schema.json`.

## 1. Run the Complete Demonstration Script
From the project root (`c:\Users\ganta\Desktop\Universal Ai`):

```cmd
python demo_naga.py
```

This prints:
- Valid/invalid ZIP fixture counts (`7` valid, `8` invalid)
- Detection summary and deployment compatibility across all 7 sample projects
- Full JSON analysis output for `fullstack-react-spring`
- CodeMind safe file preparation output for `python-fastapi-api`
- Live execution of all 33 automated tests

## 2. Analyze Any Project Folder via CLI

```cmd
python -m project_intelligence samples/projects/fullstack-react-spring --project-id PRJ-001 --pretty
```

Replace `samples/projects/fullstack-react-spring` with any extracted project directory path.

## 3. Run All Automated Tests

```cmd
python -m unittest discover -s tests -v
```

## 4. Regenerate ZIP Fixtures or Expected Snapshots (Optional)

```cmd
python samples/build_test_zips.py
python samples/generate_expected_snapshots.py
```
