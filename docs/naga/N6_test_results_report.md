# N6 — Test Results Report (Naga Laxmi Deliverables)

- **Environment**: Python 3.14.3 on Windows
- **Command Executed**: `python -m unittest discover -s tests -v`
- **Result**: **33 passed, 0 failed, 0 errors**

## Coverage Summary by Module

| Suite File | Cases | Status | Verified Behaviours |
| :--- | :---: | :---: | :--- |
| `tests/test_scanner.py` | 6 | PASS | Empty dir, nested dirs, unusual/extensionless files, ignored dirs (`node_modules`, `.git`, `dist`, `build`, `__pycache__`, `.venv`), size limit skipping, binary detection without UTF-8 crash, `max_files` truncation, CodeMind secret/binary exclusion |
| `tests/test_parsers.py` | 5 | PASS | Valid & malformed `package.json`, `requirements.txt`, `pyproject.toml`, `pom.xml`, static `build.gradle` parsing |
| `tests/test_detectors.py` | 6 | PASS | Express & Node.js backend detection, Python Flask detection, HTML & CSS web project detection, empty directory returns `unknown`, single random `.py` or uncorroborated `.html` does not guess framework or language |
| `tests/test_summary.py` | 2 | PASS | Full-stack `frontend`/`backend` root mapping, `directories` and `folder_tree` generation, FastAPI entry point + `uvicorn` command suggestion, all suggested commands marked `verified=false` |
| `tests/test_analyzer_regression.py` | 10 | PASS | All 7 sample projects (`react-vite-app`, `python-fastapi-api`, `python-django-app`, `java-spring-boot-app`, `java-gradle-spring`, `fullstack-react-spring`, `unknown-project`), dynamic malformed-manifests test, CLI JSON output, exact snapshot match against `samples/expected/*.json`, schema key invariants |
| `tests/test_zip_fixtures.py` | 2 | PASS | Safe validation & temp extraction of all 7 valid ZIP fixtures (`validate_and_extract_zip`) and strict rejection with expected reasons on all 8 invalid/unsafe ZIP fixtures (`zero_byte`, `empty_archive`, `corrupted`, `not_a_zip_disguised`, `plain_notes.txt`, `path_traversal`, `absolute_path`, `excessive_file_count`) |
| `tests/test_compatibility.py` | 2 | PASS | Deployment compatibility verification across supported stacks (`React`, `Vite`, `FastAPI`, `Django`, `Spring Boot`) and honest incompatibility reporting on `unknown` projects |

## Pending Cross-Team Tests (Blocked on Laxmi's Backend & Leela's Frontend)
- User registration/login API & UI E2E tests (requires Laxmi L2 + Leela P2).
- Live FastAPI ZIP upload HTTP endpoint E2E test (requires Laxmi L3 + Leela P4).
- Live CodeMind LLM Q&A & deployment runner URL/log E2E tests (requires Laxmi L5–L7 + Leela P6–P7).
- Live UI screenshots (requires Leela's frontend screens; CLI/JSON verification outputs are recorded above and via `python demo_naga.py`).
