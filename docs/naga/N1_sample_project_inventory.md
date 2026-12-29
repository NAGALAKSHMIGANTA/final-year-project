# N1 — Sample Project Inventory, File-Type Reference & ZIP Test Set

## 1. Sample Projects (`samples/projects/`)

| Sample Folder | Purpose | Key Configuration Files | Expected Stack |
| :--- | :--- | :--- | :--- |
| `react-vite-app` | Frontend React + TypeScript + Vite sample | `package.json`, `vite.config.ts`, `index.html`, `src/main.tsx`, `src/App.tsx` | Frontend / TypeScript / React, Vite / npm |
| `python-fastapi-api` | Backend Python REST API sample | `requirements.txt`, `app/main.py` | Backend / Python / FastAPI / pip |
| `python-django-app` | Backend Python Django sample | `pyproject.toml`, `manage.py`, `config/settings.py` | Backend / Python / Django / pip |
| `java-spring-boot-app` | Backend Java Spring Boot (Maven) sample | `pom.xml`, `src/main/java/com/example/demo/DemoApplication.java`, `application.properties` | Backend / Java / Spring Boot / Maven |
| `java-gradle-spring` | Backend Java Spring Boot (Gradle) sample | `build.gradle`, `src/main/java/com/example/gradleapp/GradleAppApplication.java` | Backend / Java / Spring Boot / Gradle |
| `fullstack-react-spring` | Multi-folder full-stack sample (matches Section 10 example) | `frontend/package.json`, `frontend/index.html`, `frontend/src/main.jsx`, `frontend/src/App.jsx`, `backend/pom.xml`, `backend/src/.../BackendApplication.java` | Full-stack / JavaScript, Java, HTML / React, Vite, Spring Boot / npm, Maven |
| `unknown-project` | Negative test: ambiguous files without manifest | `notes.txt`, `helper.py` | Unknown (insufficient evidence) |

> Malformed-manifest negative tests (`package.json`, `pom.xml`, `pyproject.toml`) are generated dynamically inside temporary directories during test execution in `tests/test_analyzer_regression.py` and `tests/test_parsers.py` so workspace IDE validators stay clean.

## 2. File-Type & Configuration Reference Sheet

| File / Pattern | Ecosystem | Category | What It Tells the Platform |
| :--- | :--- | :--- | :--- |
| `package.json` | Node.js / Frontend | `configuration` | Project name, `dependencies`, `devDependencies` (e.g. `react`, `vite`, `express`), and `scripts` (`build`, `dev`, `start`) |
| `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml` | Node.js | `configuration` | Confirms exact JS package manager (`npm`, `yarn`, `pnpm`) |
| `tsconfig.json` | TypeScript | `configuration` | Confirms TypeScript usage |
| `requirements.txt` | Python | `configuration` | Python packages (`fastapi`, `uvicorn`, `django`, `flask`) for `pip` |
| `pyproject.toml` | Python | `configuration` | PEP 621 / Poetry metadata and dependencies |
| `pom.xml` | Java (Maven) | `configuration` | Maven project coordinates, `spring-boot-starter-parent`, and starter dependencies |
| `build.gradle`, `build.gradle.kts` | Java (Gradle) | `configuration` | Gradle plugins (`org.springframework.boot`) and dependencies |
| `.env.example` | General | `configuration` | Safe template of required environment variables (indexable) |
| `.env`, `.env.local`, `*.pem`, `*.key` | General | `configuration` (Sensitive) | **Excluded from CodeMind AI indexing** to prevent secret leakage |
| `*.py`, `*.js`, `*.jsx`, `*.ts`, `*.tsx`, `*.java` | Various | `source` / `test` | Application logic or test suites |
| `*.md`, `*.txt`, `*.rst` | General | `documentation` | Human documentation |
| `*.png`, `*.jpg`, `*.pdf`, `*.jar`, `*.pyc`, `*.exe` | Binary | `asset` | **Skipped from text scanning and CodeMind indexing** |

## 3. Excluded Directories (Ignored During Scan & Indexing)

`node_modules`, `.git`, `.hg`, `.svn`, `build`, `dist`, `.next`, `.nuxt`, `out`, `target`, `__pycache__`, `.venv`, `venv`, `env`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.idea`, `.vscode`, `coverage`, `.gradle`, `bin`, `obj`.

## 4. Valid & Invalid ZIP Test Set (`samples/zips/`)

Generated deterministically by `python samples/build_test_zips.py` and cataloged in `samples/zips/MANIFEST.json`.

### Valid Archives (Expected: Accept)
- `react-vite-app.zip` (7 files)
- `python-fastapi-api.zip` (3 files)
- `python-django-app.zip` (3 files)
- `java-spring-boot-app.zip` (3 files)
- `java-gradle-spring.zip` (2 files)
- `fullstack-react-spring.zip` (9 files)
- `unknown-project.zip` (2 files)

### Invalid / Unsafe Archives (Expected: Reject)
- `zero_byte.zip` — 0-byte empty file (`empty_file`)
- `empty_archive.zip` — valid ZIP container with 0 entries (`empty_archive`)
- `corrupted.zip` — truncated/corrupted ZIP payload (`corrupted_archive`)
- `not_a_zip_disguised.zip` — plain text renamed `.zip` (`invalid_zip_magic`)
- `plain_notes.txt` — disallowed non-ZIP extension (`disallowed_extension`)
- `path_traversal.zip` — contains `../../outside_target.txt` (`path_traversal`)
- `absolute_path.zip` — contains `/etc/passwd_simulation` (`absolute_entry_path`)
- `excessive_file_count.zip` — 1,200 entries to test file-count caps (`excessive_file_count`)
