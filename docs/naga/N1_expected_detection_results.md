# N1 — Expected Detection Results

Machine-readable expected outputs are stored in `samples/expected/<sample>.json` and verified automatically by `tests/test_analyzer_regression.py`.

| Sample Project | `project_type` | `languages` | `frameworks` | `package_managers` | Suggested Commands (`verified: false`) | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `react-vite-app` | `frontend` | `TypeScript`, `HTML` | `React`, `Vite` | `npm` | Build: `npm run build`; Start: `npm run preview` | `unknowns` is empty |
| `python-fastapi-api` | `backend` | `Python` | `FastAPI` | `pip` | Build: `pip install -r requirements.txt`; Start: `uvicorn app.main:app --host 0.0.0.0 --port 8000` | Entry point `app/main.py` detected |
| `python-django-app` | `backend` | `Python` | `Django` | `pip` | Start: `python manage.py runserver 0.0.0.0:8000` | Entry point `manage.py` detected |
| `java-spring-boot-app` | `backend` | `Java` | `Spring Boot` | `Maven` | Build: `mvn package -DskipTests`; Start: `mvn spring-boot:run` | Entry point `DemoApplication.java` detected |
| `java-gradle-spring` | `backend` | `Java` | `Spring Boot` | `Gradle` | Build: `gradle build -x test`; Start: `gradle bootRun` | Entry point `GradleAppApplication.java` detected |
| `fullstack-react-spring` | `full_stack` | `JavaScript`, `Java`, `HTML` | `React`, `Vite`, `Spring Boot` | `npm`, `Maven` | Build/Start for `frontend` & `backend` | `frontend_roots: ["frontend"]`, `backend_roots: ["backend"]` |
| `unknown-project` | `unknown` | `[]` | `[]` | `[]` | None | Reports honest `unknowns` (single `.py` without manifest) |
| Dynamic malformed-manifest test (`tests/test_analyzer_regression.py`) | `unknown` | `[]` | `[]` | `[]` | None | Does not crash; records 3 parse errors in `warnings` & `unknowns` |
