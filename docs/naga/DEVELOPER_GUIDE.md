# Developer & Team Integration Guide (Naga Laxmi — Modules 04 & 12)

## 1. Module Architecture

`project_intelligence` is a zero-external-dependency Python 3.11+ package implementing Naga Laxmi's scanning, technology detection, ZIP security validation, compatibility assessment, and CodeMind file preparation utilities.

```text
project_intelligence/
├── __init__.py          # Public API exports
├── __main__.py          # CLI entry point: python -m project_intelligence <dir>
├── config.py            # Ignored dirs, binary extensions, size/file limits, secret patterns
├── models.py            # Typed dataclasses with .to_dict() JSON serialization
├── scanner.py           # N2 safe directory walker + prepare_codemind_files()
├── parsers.py           # Static manifest parsers (package.json, requirements.txt, pyproject.toml, pom.xml, build.gradle)
├── detectors/
│   ├── languages.py     # Python, JavaScript, TypeScript, Java, HTML, CSS
│   └── frameworks.py    # React, Vite, Next.js, Vue, Angular, Node.js, Express, NestJS, Django, FastAPI, Flask, Spring Boot
├── summary.py           # N4 structure classification, folder_tree, dependencies, entry points, unverified commands
├── analyzer.py          # N5 single API entrypoint: analyze_project(project_dir, project_id)
├── zip_validator.py     # Safe ZIP validation & traversal-proof extraction helper
└── compatibility.py     # First-release deployment stack compatibility checker
```

---

## 2. Backend Integration Instructions for Laxmi (FastAPI / Modules 03–08)

Laxmi's FastAPI backend can import directly from `project_intelligence`:

```python
from project_intelligence import (
    ZipValidationError,
    analyze_project,
    check_deployment_compatibility,
    prepare_codemind_files,
    validate_and_extract_zip,
)
```

### Recommended Backend Call Flow
1. **ZIP Upload & Safe Extraction (Module 03)**:
   ```python
   try:
       extracted_files = validate_and_extract_zip(uploaded_zip_path, project_extract_dir)
   except ZipValidationError as exc:
       # Return HTTP 400 with exc.reason and exc.message
       raise HTTPException(status_code=400, detail={"code": exc.reason, "message": exc.message})
   ```
   Test your upload endpoint against all 8 invalid fixtures in `samples/zips/` (`zero_byte.zip`, `empty_archive.zip`, `corrupted.zip`, `not_a_zip_disguised.zip`, `plain_notes.txt`, `path_traversal.zip`, `absolute_path.zip`, `excessive_file_count.zip`).

2. **Project Scanning & Detection (Module 04)**:
   ```python
   report = analyze_project(project_extract_dir, project_id=project_id)
   compat = check_deployment_compatibility(report)
   ```
   Persist `report` (or its fields) in the `analyses` table and expose it on `GET /projects/{project_id}/analysis`.

3. **CodeMind File Indexing (Module 05)**:
   ```python
   indexable_files = prepare_codemind_files(project_extract_dir)
   # Each item contains: path, extension, category, size_bytes, line_count, truncated, content
   # Binaries, node_modules/.git, .env, and *.pem/*.key are already excluded.
   ```

4. **Deployment Orchestration (Modules 06–08)**:
   - Only trigger isolated runner builds when `compat["compatible"] is True`.
   - Every command in `report["build_commands"]` and `report["start_commands"]` has `verified: false` — never mark a deployment `DEPLOYED` until the isolated runner passes build, startup, and health checks.

---

## 3. Frontend Integration Instructions for Leela Prasad (React + TypeScript / Module P5)

Leela's Project Details screen should render the JSON contract validated by `schemas/detection_result.schema.json`:

| Field in API JSON | Where to Render in UI | UI Safety / Edge-Case Rule |
| :--- | :--- | :--- |
| `project_type` | Project header badge (`frontend`, `backend`, `full_stack`, `unknown`) | Render an explicit neutral badge if `"unknown"` |
| `languages`, `frameworks`, `package_managers` | Technology summary chips | Show fallback `"None detected"` when arrays are empty |
| `structure.frontend_roots` / `backend_roots` | Multi-service folder badges | Handle `["."]` or sub-folders like `["frontend"]` |
| `structure.folder_tree` / `directories` | Interactive or collapsible project tree | Tree is pre-capped safely by backend scanner |
| `dependencies` | Dependencies table (`name`, `version`, `ecosystem`, `manifest`, `scope`) | Handle `version: null` gracefully (`"—"`) |
| `entry_points` | Key entry files list (`path`, `role`, `reason`) | Display relative POSIX paths |
| `build_commands`, `start_commands` | Suggested commands card | **Always display an `"Unverified"` badge** when `verified === false` |
| `evidence` | Expandable "Why this was detected" drawer | Shows `confidence` (`high`/`medium`/`low`), `reason`, and `file` |
| `unknowns`, `warnings` | Warning / notice banner | Never break the page when arrays are non-empty |

Sample JSON payloads for UI mockups live in `samples/expected/*.json`.
