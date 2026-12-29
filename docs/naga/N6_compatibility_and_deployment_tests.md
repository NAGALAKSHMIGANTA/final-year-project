# N6 — Compatibility Matrix, Deployment Scenarios & CodeMind Test Cases

## 1. First-Release Stack Compatibility Matrix

| Stack | Detection Status | Build Recipe Status (for Modules 06–08) | Health Check Target |
| :--- | :--- | :--- | :--- |
| React + Vite (TypeScript / JS) | Supported & Tested | `npm install` + `npm run build` / `npm run preview` | HTTP 200 on served static `index.html` |
| Python FastAPI (`requirements.txt`) | Supported & Tested | `pip install -r requirements.txt` + `uvicorn app.main:app` | `GET /health` -> `200 {"status": "ok"}` |
| Python Django (`pyproject.toml` / `manage.py`) | Supported & Tested | `pip install .` + `python manage.py runserver` | HTTP 200 on `/` or configured health route |
| Java Spring Boot (Maven `pom.xml`) | Supported & Tested | `mvn package -DskipTests` + `mvn spring-boot:run` | `GET /health` or `/actuator/health` -> `200` |
| Java Spring Boot (Gradle `build.gradle`) | Supported & Tested | `gradle build -x test` + `gradle bootRun` | `GET /health` or `/actuator/health` -> `200` |
| Full-Stack (React + Spring Boot) | Supported & Tested | Separate frontend & backend service recipes | Both frontend & backend health checks pass |
| Unrecognized / No Manifest | Honest `unknown` | **Not deployable in v1** (must not claim support) | N/A |

## 2. Deployment Test Scenarios (Supporting Laxmi L6 / L7)

| Scenario ID | Sample Input | Expected Workflow Result |
| :--- | :--- | :--- |
| `DEP-TC-01` | `python-fastapi-api.zip` | `PENDING -> PREPARING -> BUILDING -> STARTING -> VERIFYING -> DEPLOYED`; `/health` returns 200; URL shown |
| `DEP-TC-02` | `react-vite-app.zip` | Build succeeds; preview/static server passes health check; URL shown |
| `DEP-TC-03` | `java-spring-boot-app.zip` | Maven build succeeds; port 8080 binds; `/health` returns 200 |
| `DEP-TC-04` | `unknown-project.zip` | Rejected before build with unsupported/unknown stack message; no URL shown |
| `DEP-TC-05` | Broken syntax / missing dependency project | Fails during `BUILDING`; state becomes `FAILED` with build stage error; **never marked `DEPLOYED`** |
| `DEP-TC-06` | App crashes on startup or fails `/health` | Fails during `STARTING` or `VERIFYING`; state becomes `FAILED`; **no public URL shown** |

## 3. CodeMind File Preparation & Q&A Test Cases (Supporting Laxmi L5)

| Test ID | Sample Project | Prompt / Check | Expected Grounded Evidence |
| :--- | :--- | :--- | :--- |
| `CM-TC-01` | `python-fastapi-api` | "Where is the health check endpoint implemented?" | References `app/main.py` lines 7–9 (`@app.get("/health")`) |
| `CM-TC-02` | `react-vite-app` | "How is the React root mounted?" | References `src/main.tsx` and `index.html` |
| `CM-TC-03` | `java-spring-boot-app` | "What port is configured for the Spring Boot server?" | References `src/main/resources/application.properties` (`server.port=8080`) |
| `CM-TC-04` | Project containing `.env` & `private.pem` | Verify `prepare_codemind_files` output | `.env` and `private.pem` are **absent** from indexable files; `.env.example` is kept |
| `CM-TC-05` | `python-fastapi-api` | "Where is Stripe billing implemented?" | Model must answer that **no evidence exists in uploaded files** (no hallucination) |
