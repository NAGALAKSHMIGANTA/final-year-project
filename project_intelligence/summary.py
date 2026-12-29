"""Project structure, dependency aggregation, entry points, and command suggestions (N4)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from .models import DependencyInfo, EntryPoint, ScanResult, SuggestedCommand
from .parsers import ParsedManifest

FRONTEND_DEPS = frozenset({"react", "react-dom", "next", "vite", "vue", "@angular/core"})
BACKEND_NODE_DEPS = frozenset({"express", "@nestjs/core", "fastify", "koa"})
BACKEND_PYTHON_DEPS = frozenset({"fastapi", "django", "flask"})


def _manifest_dir(rel_path: str) -> str:
    return rel_path.rsplit("/", 1)[0] if "/" in rel_path else "."


def _pm_prefix(package_managers: list[str]) -> str:
    if "pnpm" in package_managers:
        return "pnpm"
    if "yarn" in package_managers:
        return "yarn"
    return "npm"


def summarize_structure(
    scan: ScanResult,
    manifests: list[ParsedManifest],
    frameworks: list[str],
) -> tuple[str, dict[str, Any]]:
    """Classify project_type and identify frontend/backend folders and layout summary."""
    frontend_roots: list[str] = []
    backend_roots: list[str] = []

    for manifest in manifests:
        if manifest.error is not None:
            continue
        folder = _manifest_dir(manifest.rel_path)
        dep_names = {d.name.lower() for d in manifest.dependencies}

        if manifest.ecosystem == "node":
            if dep_names & FRONTEND_DEPS:
                if folder not in frontend_roots:
                    frontend_roots.append(folder)
            if dep_names & BACKEND_NODE_DEPS:
                if folder not in backend_roots:
                    backend_roots.append(folder)
        elif manifest.ecosystem == "python":
            if dep_names & BACKEND_PYTHON_DEPS or folder in {"backend", "api", "server"}:
                if folder not in backend_roots:
                    backend_roots.append(folder)
        elif manifest.ecosystem == "java":
            parent_artifact = str((manifest.metadata.get("parent") or {}).get("artifactId") or "")
            has_spring = "spring-boot" in parent_artifact or any(
                "spring-boot" in d.name for d in manifest.dependencies
            )
            if has_spring or folder in {"backend", "api", "server"}:
                if folder not in backend_roots:
                    backend_roots.append(folder)
        elif manifest.ecosystem in {"go", "rust", "dotnet", "php", "ruby", "c_cpp"}:
            if folder not in backend_roots:
                backend_roots.append(folder)

    # Secondary check using framework list when root manifest didn't differentiate
    if not frontend_roots and any(fw in frameworks for fw in ("React", "Next.js", "Vite", "Vue", "Angular")):
        frontend_roots.append(".")
    if not backend_roots and any(
        fw in frameworks
        for fw in (
            "FastAPI",
            "Django",
            "Flask",
            "Streamlit",
            "Spring Boot",
            "Express",
            "NestJS",
            "Node.js",
            "Gin",
            "Fiber",
            "Echo",
            "Actix Web",
            "Axum",
            "Rocket",
            "Laravel",
            "Symfony",
            "Ruby on Rails",
            "Sinatra",
            "ASP.NET Core",
        )
    ):
        backend_roots.append(".")

    # Plain static HTML/CSS/JS website or standalone C/C++/Java/Go/Rust/Python source project
    if not frontend_roots and not backend_roots:
        exts = {f.extension for f in scan.files}
        names = {f.path.rsplit("/", 1)[-1].lower() for f in scan.files}
        if ("index.html" in names and ".html" in exts) or (
            exts & {".html", ".htm"} and exts & {".css", ".scss", ".js", ".jsx", ".ts", ".tsx"}
        ):
            frontend_roots.append(".")
        elif exts & {".c", ".cpp", ".cc", ".cxx", ".go", ".rs", ".cs", ".php", ".rb", ".swift", ".dart", ".scala"} or "main.java" in names:
            backend_roots.append(".")
        elif manifests:
            # Valid manifest exists (e.g. Python CLI with requirements.txt or Java library with pom.xml)
            for m in manifests:
                if m.error is None:
                    folder = _manifest_dir(m.rel_path)
                    if m.ecosystem == "node":
                        frontend_roots.append(folder)
                    else:
                        backend_roots.append(folder)
                    break
        elif any(
            name in names
            for name in ("main.py", "app.py", "server.py", "run.py", "index.js", "server.js", "main.ts")
        ):
            backend_roots.append(".")

    if frontend_roots and backend_roots:
        project_type = "full_stack"
    elif frontend_roots:
        project_type = "frontend"
    elif backend_roots:
        project_type = "backend"
    else:
        project_type = "unknown"

    all_tree_files = scan.files + scan.skipped_files
    top_level_dirs = sorted(
        {f.path.split("/", 1)[0] for f in all_tree_files if "/" in f.path}
    )
    directories = sorted(
        {
            "/".join(parts[:idx])
            for f in all_tree_files
            for parts in [f.path.split("/")]
            for idx in range(1, len(parts))
        }
    )
    folder_tree = build_folder_tree(scan)
    category_counts = dict(sorted(Counter(f.category for f in scan.files).items()))

    structure = {
        "frontend_roots": frontend_roots,
        "backend_roots": backend_roots,
        "top_level_dirs": top_level_dirs,
        "directories": directories,
        "folder_tree": folder_tree,
        "file_counts_by_category": category_counts,
        "manifest_files": [m.rel_path for m in manifests],
    }
    return project_type, structure


def build_folder_tree(scan: ScanResult, max_entries: int = 2000) -> dict[str, Any]:
    """Build a compact nested dictionary representing the scanned folder and file tree."""
    tree: dict[str, Any] = {}
    combined = list(scan.files) + list(scan.skipped_files)
    for file_info in combined[:max_entries]:
        parts = file_info.path.split("/")
        cursor = tree
        for folder in parts[:-1]:
            node = cursor.setdefault(folder, {})
            if isinstance(node, dict):
                cursor = node
        label = (
            file_info.category
            if file_info.skipped_reason is None
            else ("binary/asset" if file_info.skipped_reason == "binary_file" else file_info.skipped_reason)
        )
        cursor[parts[-1]] = label
    return tree


def collect_dependencies(manifests: list[ParsedManifest]) -> list[DependencyInfo]:
    """Collect all parsed dependencies across valid manifests."""
    deps: list[DependencyInfo] = []
    for manifest in manifests:
        if manifest.error is None:
            deps.extend(manifest.dependencies)
    return deps


def detect_entry_points(scan: ScanResult) -> list[EntryPoint]:
    """Identify likely entry-point and key runtime configuration files."""
    entries: list[EntryPoint] = []
    seen: set[str] = set()

    def add(path: str, role: str, reason: str) -> None:
        if path not in seen:
            seen.add(path)
            entries.append(EntryPoint(path=path, role=role, reason=reason))

    for file_info in scan.files:
        path = file_info.path
        lower = path.lower()
        name = lower.rsplit("/", 1)[-1]

        if name in {"main.tsx", "main.ts", "main.jsx", "index.tsx", "index.jsx"} and "/src/" in f"/{lower}":
            add(path, "frontend_entry", "Frontend application bootstrap module")
        elif name in {"app.tsx", "app.jsx"} and "/src/" in f"/{lower}":
            add(path, "frontend_root_component", "Root frontend UI component")
        elif lower in {"app/page.tsx", "app/page.jsx", "src/app/page.tsx", "src/app/page.jsx", "pages/index.tsx", "pages/index.jsx", "pages/index.js"}:
            add(path, "frontend_entry", "Next.js root page entry point")
        elif name == "index.html":
            add(path, "frontend_html", "HTML entry shell")
        elif name == "manage.py":
            add(path, "backend_cli_entry", "Django management entry script")
        elif lower.endswith(("app/main.py", "src/main.py")) or name == "main.py":
            add(path, "backend_entry", "Python application entry module")
        elif name in {"app.py", "wsgi.py", "asgi.py"}:
            add(path, "backend_server_entry", "Python web/WSGI/ASGI server entry point")
        elif name in {"server.js", "server.ts", "app.js", "index.js", "index.ts"} or lower in {"src/index.ts", "src/index.js", "src/server.ts", "src/server.js"}:
            add(path, "backend_entry", "Node.js / JS application entry module")
        elif name.endswith("application.java") and file_info.extension == ".java":
            add(path, "backend_entry", "Java Spring Boot application main class")
        elif name == "main.java":
            add(path, "backend_entry", "Java main class entry point")
        elif name in {"main.c", "main.cpp", "main.cc", "main.cxx"}:
            add(path, "c_cpp_entry", "C/C++ program entry source file")
        elif name == "main.go":
            add(path, "backend_entry", "Go application main package entry")
        elif lower.endswith("src/main.rs") or name == "main.rs":
            add(path, "backend_entry", "Rust binary crate entry point")
        elif name == "program.cs":
            add(path, "backend_entry", ".NET C# application entry point")
        elif name == "index.php" or lower.endswith("public/index.php"):
            add(path, "backend_entry", "PHP application entry script")
        elif name in {"app.rb", "config.ru"}:
            add(path, "backend_entry", "Ruby web/application entry point")
        elif file_info.extension == ".ipynb":
            add(path, "notebook_entry", "Jupyter / Google Colab Python notebook")
        elif name in {"dockerfile", "docker-compose.yml", "docker-compose.yaml"}:
            add(path, "container_config", "Container build/orchestration configuration")

    return entries


def suggest_commands(
    scan: ScanResult,
    manifests: list[ParsedManifest],
    package_managers: list[str],
    entry_points: list[EntryPoint],
) -> tuple[list[SuggestedCommand], list[SuggestedCommand]]:
    """Suggest unverified build and start commands backed by valid manifest evidence."""
    build_commands: list[SuggestedCommand] = []
    start_commands: list[SuggestedCommand] = []
    file_paths = {f.path for f in scan.files}
    node_pm = _pm_prefix(package_managers)

    for manifest in manifests:
        if manifest.error is not None:
            continue
        wdir = _manifest_dir(manifest.rel_path)

        if manifest.ecosystem == "node":
            scripts = manifest.scripts
            if "build" in scripts:
                build_commands.append(
                    SuggestedCommand(
                        command=f"{node_pm} run build",
                        working_dir=wdir,
                        reason=f"Defined in scripts.build ({scripts['build']})",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
            if "start" in scripts:
                start_commands.append(
                    SuggestedCommand(
                        command=f"{node_pm} start" if node_pm == "npm" else f"{node_pm} run start",
                        working_dir=wdir,
                        reason=f"Defined in scripts.start ({scripts['start']})",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
            elif "preview" in scripts:
                start_commands.append(
                    SuggestedCommand(
                        command=f"{node_pm} run preview",
                        working_dir=wdir,
                        reason=f"Defined in scripts.preview ({scripts['preview']})",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
            elif "dev" in scripts:
                start_commands.append(
                    SuggestedCommand(
                        command=f"{node_pm} run dev",
                        working_dir=wdir,
                        reason=f"Defined in scripts.dev ({scripts['dev']})",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )

        elif manifest.ecosystem == "python":
            dep_names = {d.name.lower() for d in manifest.dependencies}
            if manifest.manifest_type == "requirements.txt":
                build_commands.append(
                    SuggestedCommand(
                        command=f"pip install -r {Path(manifest.rel_path).name}",
                        working_dir=wdir,
                        reason="Python dependency installation from requirements.txt",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )

            if "fastapi" in dep_names:
                prefix = "" if wdir == "." else f"{wdir}/"
                module_path = None
                for candidate in (f"{prefix}app/main.py", f"{prefix}main.py"):
                    if candidate in file_paths:
                        rel_to_wdir = candidate[len(prefix):]
                        module_path = rel_to_wdir[:-3].replace("/", ".")
                        break
                if module_path:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"uvicorn {module_path}:app --host 0.0.0.0 --port 8000",
                            working_dir=wdir,
                            reason="FastAPI dependency with detected Python entry module",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            elif "django" in dep_names:
                manage_rel = "manage.py" if wdir == "." else f"{wdir}/manage.py"
                if manage_rel in file_paths:
                    start_commands.append(
                        SuggestedCommand(
                            command="python manage.py runserver 0.0.0.0:8000",
                            working_dir=wdir,
                            reason="Django dependency with manage.py entry script",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            elif "flask" in dep_names:
                prefix = "" if wdir == "." else f"{wdir}/"
                flask_entry = None
                for candidate in (f"{prefix}app.py", f"{prefix}main.py"):
                    if candidate in file_paths:
                        flask_entry = candidate[len(prefix):-3]
                        break
                if flask_entry:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"flask --app {flask_entry} run --host 0.0.0.0 --port 5000",
                            working_dir=wdir,
                            reason="Flask dependency with detected Python entry script",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            elif "streamlit" in dep_names:
                prefix = "" if wdir == "." else f"{wdir}/"
                st_entry = next(
                    (c[len(prefix):] for c in (f"{prefix}app.py", f"{prefix}main.py") if c in file_paths),
                    None,
                )
                if st_entry:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"streamlit run {st_entry}",
                            working_dir=wdir,
                            reason="Streamlit dependency with detected Python entry script",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            else:
                prefix = "" if wdir == "." else f"{wdir}/"
                py_entry = next(
                    (c[len(prefix):] for c in (f"{prefix}main.py", f"{prefix}app.py") if c in file_paths),
                    None,
                )
                if py_entry:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"python {py_entry}",
                            working_dir=wdir,
                            reason="Python entry script detected alongside Python manifest",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )

        elif manifest.ecosystem == "java":
            is_spring = any("spring-boot" in d.name for d in manifest.dependencies) or "spring-boot" in str(
                (manifest.metadata.get("parent") or {}).get("artifactId") or ""
            ) or "org.springframework.boot" in [str(p) for p in manifest.metadata.get("plugins", [])]

            if manifest.manifest_type == "pom.xml":
                mvn_cmd = "./mvnw" if (f"{wdir}/mvnw" in file_paths or (wdir == "." and "mvnw" in file_paths)) else "mvn"
                build_commands.append(
                    SuggestedCommand(
                        command=f"{mvn_cmd} package -DskipTests",
                        working_dir=wdir,
                        reason="Maven build configuration detected in pom.xml",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
                if is_spring:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"{mvn_cmd} spring-boot:run",
                            working_dir=wdir,
                            reason="Spring Boot Maven project detected",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            elif manifest.manifest_type in {"build.gradle", "build.gradle.kts"}:
                gradle_cmd = "./gradlew" if (f"{wdir}/gradlew" in file_paths or (wdir == "." and "gradlew" in file_paths)) else "gradle"
                build_commands.append(
                    SuggestedCommand(
                        command=f"{gradle_cmd} build -x test",
                        working_dir=wdir,
                        reason=f"Gradle build configuration detected in {manifest.manifest_type}",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
                if is_spring:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"{gradle_cmd} bootRun",
                            working_dir=wdir,
                            reason="Spring Boot Gradle plugin/dependency detected",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )

        elif manifest.ecosystem == "c_cpp":
            if manifest.manifest_type == "CMakeLists.txt":
                build_commands.append(
                    SuggestedCommand(
                        command="cmake -B build && cmake --build build",
                        working_dir=wdir,
                        reason="CMake build configuration detected in CMakeLists.txt",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
                exes = manifest.metadata.get("executables") or []
                if exes:
                    start_commands.append(
                        SuggestedCommand(
                            command=f"./build/{exes[0]}",
                            working_dir=wdir,
                            reason=f"Executable target '{exes[0]}' declared in CMakeLists.txt",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
            elif manifest.manifest_type == "Makefile":
                build_commands.append(
                    SuggestedCommand(
                        command="make",
                        working_dir=wdir,
                        reason="Makefile build rules detected",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
                targets = manifest.metadata.get("targets") or []
                if "run" in targets:
                    start_commands.append(
                        SuggestedCommand(
                            command="make run",
                            working_dir=wdir,
                            reason="Target 'run' defined in Makefile",
                            source_file=manifest.rel_path,
                            verified=False,
                        )
                    )
        elif manifest.ecosystem == "go":
            build_commands.append(
                SuggestedCommand(
                    command="go build ./...",
                    working_dir=wdir,
                    reason="Go module configuration detected in go.mod",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="go run .",
                    working_dir=wdir,
                    reason="Go module detected",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
        elif manifest.ecosystem == "rust":
            build_commands.append(
                SuggestedCommand(
                    command="cargo build",
                    working_dir=wdir,
                    reason="Cargo manifest detected in Cargo.toml",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="cargo run",
                    working_dir=wdir,
                    reason="Rust Cargo crate detected",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
        elif manifest.ecosystem == "dotnet":
            build_commands.append(
                SuggestedCommand(
                    command="dotnet build",
                    working_dir=wdir,
                    reason=f".NET project detected in {manifest.manifest_type}",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="dotnet run",
                    working_dir=wdir,
                    reason=f".NET runnable project detected in {manifest.manifest_type}",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
        elif manifest.ecosystem == "php":
            build_commands.append(
                SuggestedCommand(
                    command="composer install",
                    working_dir=wdir,
                    reason="Composer manifest detected in composer.json",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="php -S 0.0.0.0:8000",
                    working_dir=wdir,
                    reason="PHP built-in development server",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
        elif manifest.ecosystem == "ruby":
            build_commands.append(
                SuggestedCommand(
                    command="bundle install",
                    working_dir=wdir,
                    reason="Ruby Gemfile detected",
                    source_file=manifest.rel_path,
                    verified=False,
                )
            )
            if "rails" in {d.name.lower() for d in manifest.dependencies}:
                start_commands.append(
                    SuggestedCommand(
                        command="bundle exec rails server -b 0.0.0.0 -p 3000",
                        working_dir=wdir,
                        reason="Rails dependency detected in Gemfile",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )
            elif "app.rb" in file_paths:
                start_commands.append(
                    SuggestedCommand(
                        command="bundle exec ruby app.rb",
                        working_dir=wdir,
                        reason="Ruby app.rb entry script detected",
                        source_file=manifest.rel_path,
                        verified=False,
                    )
                )

    # Standalone source-only fallback commands when no manifest produced commands
    if not build_commands and not start_commands:
        c_entries = [f.path for f in scan.files if f.extension == ".c"]
        cpp_entries = [f.path for f in scan.files if f.extension in {".cpp", ".cc", ".cxx"}]
        java_entries = [f.path for f in scan.files if f.extension == ".java"]
        py_entries = [f.path for f in scan.files if f.extension == ".py"]

        if cpp_entries:
            entry = next((p for p in cpp_entries if p.rsplit("/", 1)[-1].lower().startswith("main.")), cpp_entries[0])
            build_commands.append(
                SuggestedCommand(
                    command=f"g++ -std=c++17 {entry} -o app",
                    working_dir=".",
                    reason="Standalone C++ source file(s) without CMake/Makefile",
                    source_file=entry,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="./app",
                    working_dir=".",
                    reason="Compiled C++ binary output",
                    source_file=entry,
                    verified=False,
                )
            )
        elif c_entries:
            entry = next((p for p in c_entries if p.rsplit("/", 1)[-1].lower().startswith("main.")), c_entries[0])
            build_commands.append(
                SuggestedCommand(
                    command=f"gcc {entry} -o app",
                    working_dir=".",
                    reason="Standalone C source file(s) without CMake/Makefile",
                    source_file=entry,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command="./app",
                    working_dir=".",
                    reason="Compiled C binary output",
                    source_file=entry,
                    verified=False,
                )
            )
        elif java_entries:
            entry = next((p for p in java_entries if p.rsplit("/", 1)[-1].lower() == "main.java"), java_entries[0])
            cls_name = Path(entry).stem
            build_commands.append(
                SuggestedCommand(
                    command=f"javac {entry}",
                    working_dir=".",
                    reason="Standalone Java source file without pom.xml or build.gradle",
                    source_file=entry,
                    verified=False,
                )
            )
            start_commands.append(
                SuggestedCommand(
                    command=f"java {cls_name}",
                    working_dir=".",
                    reason=f"Run compiled Java main class {cls_name}",
                    source_file=entry,
                    verified=False,
                )
            )
        elif py_entries:
            entry = next(
                (p for p in py_entries if p.rsplit("/", 1)[-1].lower() in {"main.py", "app.py", "server.py", "run.py"}),
                py_entries[0] if len(py_entries) >= 2 else "",
            )
            if entry:
                start_commands.append(
                    SuggestedCommand(
                        command=f"python {entry}",
                        working_dir=".",
                        reason="Detected Python entry script",
                        source_file=entry,
                        verified=False,
                    )
                )

    return build_commands, start_commands


def analyze_entry_points_detailed(
    scan: ScanResult,
    manifests: list[ParsedManifest],
    frameworks: list[str],
    entry_points: list[EntryPoint],
) -> list[dict[str, Any]]:
    """Verify entry points using source code, imports, initialization, and manifest scripts."""
    root = Path(scan.root_path)
    details: list[dict[str, Any]] = []
    manifest_scripts: list[tuple[str, str]] = [
        (m.rel_path, f"{k}: {v}")
        for m in manifests
        if m.error is None
        for k, v in m.scripts.items()
    ]
    manifest_mains = {
        m.metadata.get("main") for m in manifests if m.error is None and m.metadata.get("main")
    }

    for ep in entry_points:
        path = ep.path
        lower = path.lower()
        ext = Path(path).suffix.lower()
        try:
            content = (root / path).read_text(encoding="utf-8-sig", errors="replace")[:8192]
        except OSError:
            content = ""
        c_lower = content.lower()

        lang = {
            ".py": "Python",
            ".js": "JavaScript",
            ".jsx": "JavaScript",
            ".mjs": "JavaScript",
            ".cjs": "JavaScript",
            ".ts": "TypeScript",
            ".tsx": "TypeScript",
            ".java": "Java",
            ".html": "HTML",
            ".htm": "HTML",
            ".c": "C",
            ".cpp": "C++",
            ".cc": "C++",
            ".cxx": "C++",
            ".go": "Go",
            ".rs": "Rust",
            ".cs": "C#",
            ".php": "PHP",
            ".rb": "Ruby",
            ".ipynb": "Python",
        }.get(ext, "Configuration")

        ev_list: list[str] = [ep.reason]
        fw = "—"
        entry_type = ep.role.replace("_", " ").title()
        confidence = "medium"

        if "createroot" in c_lower or "reactdom" in c_lower or "from 'react'" in c_lower or 'from "react"' in c_lower:
            fw = "React"
            entry_type = "Frontend Bootstrap"
            ev_list.append("Verified React/DOM root mount or React import in source")
            confidence = "high"
        elif lower in {"app/page.tsx", "app/page.jsx", "src/app/page.tsx", "src/app/page.jsx", "pages/index.tsx", "pages/index.jsx", "pages/index.js"}:
            fw = "Next.js"
            entry_type = "Next.js Root Page"
            ev_list.append("Matched Next.js App/Pages router root entry")
            confidence = "high"
        elif "fastapi(" in c_lower or "from fastapi" in c_lower or "import fastapi" in c_lower:
            fw = "FastAPI"
            entry_type = "ASGI Web Application"
            ev_list.append("Verified FastAPI() initialization/import in source")
            confidence = "high"
        elif "flask(" in c_lower or "from flask" in c_lower:
            fw = "Flask"
            entry_type = "WSGI Web Application"
            ev_list.append("Verified Flask(__name__) initialization/import in source")
            confidence = "high"
        elif "django.core.management" in c_lower or lower.endswith("manage.py"):
            fw = "Django"
            entry_type = "Django Management CLI"
            ev_list.append("Verified Django management command execution")
            confidence = "high"
        elif "express(" in c_lower or "require('express')" in c_lower or 'require("express")' in c_lower or "from 'express'" in c_lower or 'from "express"' in c_lower:
            fw = "Express"
            entry_type = "Node.js HTTP Server"
            ev_list.append("Verified Express app initialization in source")
            confidence = "high"
        elif "@springbootapplication" in c_lower or "springapplication.run" in c_lower:
            fw = "Spring Boot"
            entry_type = "Spring Boot Main Class"
            ev_list.append("Verified @SpringBootApplication / SpringApplication.run()")
            confidence = "high"
        elif "public static void main" in c_lower:
            fw = "Spring Boot" if "Spring Boot" in frameworks else "Java SE"
            entry_type = "Java Main Method"
            ev_list.append("Verified public static void main(String[] args)")
            confidence = "high"
        elif "func main(" in c_lower and ext == ".go":
            fw = next((f for f in frameworks if f in {"Gin", "Fiber", "Echo"}), "Go")
            entry_type = "Go Main Package"
            ev_list.append("Verified package main / func main()")
            confidence = "high"
        elif "fn main(" in c_lower and ext == ".rs":
            fw = next((f for f in frameworks if f in {"Actix Web", "Axum", "Rocket"}), "Rust")
            entry_type = "Rust Binary Entry"
            ev_list.append("Verified fn main() entry point")
            confidence = "high"
        elif ("int main(" in c_lower or "void main(" in c_lower) and ext in {".c", ".cpp", ".cc", ".cxx"}:
            fw = "C/C++ Native"
            entry_type = "Native Main Executable"
            ev_list.append("Verified main() function in source")
            confidence = "high"
        elif "<?php" in c_lower and ext == ".php":
            fw = "Laravel" if "Laravel" in frameworks else "PHP"
            entry_type = "PHP Web Entry"
            ev_list.append("Verified PHP entry script")
            confidence = "high"
        elif ext in {".html", ".htm"} and ("<!doctype html" in c_lower or "<html" in c_lower):
            fw = next((f for f in frameworks if f in {"React", "Vite", "Vue", "Angular"}), "HTML Shell")
            entry_type = "Frontend HTML Shell"
            ev_list.append("Verified HTML document root")
            confidence = "high"
        elif "if __name__" in c_lower:
            ev_list.append("Verified __main__ guard in Python module")
            confidence = "high"

        if path in manifest_mains or path.lstrip("./") in manifest_mains:
            ev_list.append("Referenced in package.json 'main' field")
            confidence = "high"
        for m_file, scr in manifest_scripts:
            if path.rsplit("/", 1)[-1] in scr:
                ev_list.append(f"Referenced in {m_file} script ({scr})")
                confidence = "high"
                break

        if fw == "—" and frameworks:
            fw = frameworks[0]

        details.append(
            {
                "path": path,
                "language": lang,
                "framework": fw,
                "entry_type": entry_type,
                "evidence": "; ".join(dict.fromkeys(ev_list)),
                "confidence": confidence,
                "verified": confidence == "high",
            }
        )
    return details


def extract_framework_details(
    manifests: list[ParsedManifest],
    frameworks: list[str],
    evidence: list[EvidenceItem],
) -> list[dict[str, Any]]:
    """Return per-framework version (from manifests when declared), confidence, and evidence files."""
    dep_lookup: dict[str, tuple[str | None, str]] = {}
    for m in manifests:
        if m.error is not None:
            continue
        for d in m.dependencies:
            key = d.name.lower()
            if key not in dep_lookup or (dep_lookup[key][0] is None and d.version is not None):
                dep_lookup[key] = (d.version, d.manifest)

    fw_dep_keys = {
        "React": ("react",),
        "Next.js": ("next",),
        "Vite": ("vite",),
        "Vue": ("vue",),
        "Angular": ("@angular/core",),
        "Express": ("express",),
        "NestJS": ("@nestjs/core",),
        "FastAPI": ("fastapi",),
        "Django": ("django",),
        "Flask": ("flask",),
        "Streamlit": ("streamlit",),
        "PyTorch": ("torch",),
        "TensorFlow": ("tensorflow",),
        "Spring Boot": ("org.springframework.boot:spring-boot-starter-web", "org.springframework.boot:spring-boot-starter", "spring-boot"),
        "Gin": ("github.com/gin-gonic/gin",),
        "Actix Web": ("actix-web",),
        "Axum": ("axum",),
        "Laravel": ("laravel/framework",),
        "Ruby on Rails": ("rails",),
    }

    details: list[dict[str, Any]] = []
    for fw in frameworks:
        ver: str | None = None
        ev_files: list[str] = []
        best_conf = "medium"
        reasons: list[str] = []

        for key in fw_dep_keys.get(fw, (fw.lower(),)):
            if key in dep_lookup:
                ver, manifest_path = dep_lookup[key]
                ev_files.append(manifest_path)
                break
        if ver is None and fw == "Spring Boot":
            for m in manifests:
                parent = m.metadata.get("parent") or {}
                if "spring-boot" in str(parent.get("artifactId") or "") and parent.get("version"):
                    ver = str(parent["version"])
                    ev_files.append(m.rel_path)
                    break

        for ev in evidence:
            if ev.kind == "framework" and ev.value == fw:
                if ev.confidence == "high":
                    best_conf = "high"
                if ev.file and ev.file not in ev_files:
                    ev_files.append(ev.file)
                if ev.reason not in reasons:
                    reasons.append(ev.reason)

        details.append(
            {
                "name": fw,
                "version": ver,
                "confidence": best_conf,
                "evidence_files": ev_files,
                "reason": reasons[0] if reasons else f"Verified {fw} markers",
            }
        )
    return details
