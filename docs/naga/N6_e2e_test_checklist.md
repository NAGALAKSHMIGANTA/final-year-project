# N6 — End-to-End Test Checklist

Use this checklist for weekly integration demos and release sign-off.

## 1. Authentication & Access Control (Modules 01 & 02)
- [ ] Register a new user with valid name, email, and password.
- [ ] Reject duplicate email registration or invalid password format with a readable message.
- [ ] Log in with valid credentials and confirm redirect to Dashboard.
- [ ] Reject invalid password login with clear UI error message.
- [ ] Confirm unauthenticated API requests to protected project endpoints return `401 Unauthorized`.
- [ ] Confirm User A cannot read, analyze, question, or deploy User B's project ID (`403`/`404`).

## 2. ZIP Upload & Extraction Validation (Module 03)
- [ ] Upload `samples/zips/react-vite-app.zip` -> accepted, project ID returned, files extracted safely.
- [ ] Upload `samples/zips/zero_byte.zip` -> rejected with clear empty-file error.
- [ ] Upload `samples/zips/empty_archive.zip` -> rejected with clear empty-archive error.
- [ ] Upload `samples/zips/corrupted.zip` -> rejected without server crash.
- [ ] Upload `samples/zips/not_a_zip_disguised.zip` -> rejected as invalid ZIP.
- [ ] Upload `samples/zips/plain_notes.txt` -> rejected for disallowed file extension.
- [ ] Upload `samples/zips/path_traversal.zip` -> rejected; verify `outside_target.txt` is **not** written outside extract dir.
- [ ] Upload `samples/zips/absolute_path.zip` -> rejected safely.

## 3. Scanning & Technology Detection (Module 04 — Implemented & Verified)
- [x] Verify `react-vite-app` detects `TypeScript`, `React`, `Vite`, `npm`, `frontend`.
- [x] Verify `python-fastapi-api` detects `Python`, `FastAPI`, `pip`, `backend`, `app/main.py`.
- [x] Verify `python-django-app` detects `Python`, `Django`, `pip`, `backend`, `manage.py`.
- [x] Verify `java-spring-boot-app` detects `Java`, `Spring Boot`, `Maven`, `backend`.
- [x] Verify `java-gradle-spring` detects `Java`, `Spring Boot`, `Gradle`, `backend`.
- [x] Verify `fullstack-react-spring` detects `full_stack` with separate `frontend` and `backend` roots.
- [x] Verify `unknown-project` returns `unknown` without guessing frameworks.
- [x] Verify `malformed-manifests` records warnings without crashing.

## 4. CodeMind Q&A (Module 05)
- [x] Verify `prepare_codemind_files` excludes `.env`, `*.pem`, binaries, and `node_modules`.
- [ ] Ask a grounded question on a sample project and verify answer cites exact file paths.
- [ ] Ask about a non-existent feature and verify AI states evidence is unavailable.

## 5. Automated Deployment & Logs (Modules 06–09)
- [ ] Trigger deployment on `python-fastapi-api.zip` and verify job progresses to `DEPLOYED`.
- [ ] Confirm deployment URL only appears after health checks pass.
- [ ] Trigger deployment on a failing build and confirm status is `FAILED` with no public URL.
- [ ] Confirm secrets are redacted and never shown in deployment logs.
