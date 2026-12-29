"""Modular framework and package-manager detectors (N3)."""

from __future__ import annotations

from pathlib import Path

from ..models import EvidenceItem, ScanResult
from ..parsers import ParsedManifest


def detect_node_frameworks(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Detect frontend/Node frameworks and JS package managers from package.json & lockfiles."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    file_names = {f.path.rsplit("/", 1)[-1].lower() for f in scan.files}
    valid_node = [m for m in manifests if m.ecosystem == "node" and m.error is None]

    if not valid_node:
        return frameworks, package_managers, evidence

    # Package managers
    if "pnpm-lock.yaml" in file_names:
        package_managers.append("pnpm")
        evidence.append(
            EvidenceItem("package_manager", "pnpm", "high", "Found pnpm-lock.yaml", "pnpm-lock.yaml")
        )
    elif "yarn.lock" in file_names:
        package_managers.append("yarn")
        evidence.append(
            EvidenceItem("package_manager", "yarn", "high", "Found yarn.lock", "yarn.lock")
        )
    else:
        package_managers.append("npm")
        evidence.append(
            EvidenceItem(
                "package_manager",
                "npm",
                "high" if "package-lock.json" in file_names else "medium",
                "Found package-lock.json" if "package-lock.json" in file_names else "Found package.json (default npm)",
                valid_node[0].rel_path,
            )
        )

    framework_markers = [
        ("react", "React"),
        ("next", "Next.js"),
        ("vite", "Vite"),
        ("vue", "Vue"),
        ("@angular/core", "Angular"),
        ("express", "Express"),
        ("@nestjs/core", "NestJS"),
    ]

    backend_node_deps = {"express", "@nestjs/core", "fastify", "koa"}
    for manifest in valid_node:
        dep_names = {d.name.lower() for d in manifest.dependencies}
        start_script = manifest.scripts.get("start", "").lower()
        engines = manifest.metadata.get("engines") or {}
        has_node_runtime_marker = (
            bool(dep_names & backend_node_deps)
            or "node" in engines
            or start_script.startswith("node ")
        )
        if has_node_runtime_marker and "Node.js" not in frameworks:
            frameworks.append("Node.js")
            evidence.append(
                EvidenceItem(
                    kind="framework",
                    value="Node.js",
                    confidence="high",
                    reason=f"Found Node.js runtime/backend markers in {manifest.rel_path}",
                    file=manifest.rel_path,
                )
            )
        for dep_key, label in framework_markers:
            if dep_key in dep_names:
                if label not in frameworks:
                    frameworks.append(label)
                evidence.append(
                    EvidenceItem(
                        kind="framework",
                        value=label,
                        confidence="high",
                        reason=f"Found '{dep_key}' in {manifest.rel_path}",
                        file=manifest.rel_path,
                    )
                )

    return frameworks, package_managers, evidence


def detect_python_frameworks(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Detect Python frameworks (FastAPI, Django, Flask) and package managers."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    file_names = {f.path.rsplit("/", 1)[-1].lower() for f in scan.files}
    valid_py = [m for m in manifests if m.ecosystem == "python" and m.error is None]

    if not valid_py:
        return frameworks, package_managers, evidence

    if "uv.lock" in file_names:
        package_managers.append("uv")
        evidence.append(EvidenceItem("package_manager", "uv", "high", "Found uv.lock", "uv.lock"))
    elif "poetry.lock" in file_names or any(m.metadata.get("poetry") for m in valid_py):
        package_managers.append("Poetry")
        evidence.append(
            EvidenceItem(
                "package_manager",
                "Poetry",
                "high",
                "Found Poetry lockfile or [tool.poetry] section",
                valid_py[0].rel_path,
            )
        )
    else:
        package_managers.append("pip")
        evidence.append(
            EvidenceItem(
                "package_manager",
                "pip",
                "medium",
                f"Found Python manifest '{valid_py[0].rel_path}'",
                valid_py[0].rel_path,
            )
        )

    py_markers = [
        ("fastapi", "FastAPI"),
        ("django", "Django"),
        ("flask", "Flask"),
        ("streamlit", "Streamlit"),
    ]

    for manifest in valid_py:
        dep_names = {d.name.lower() for d in manifest.dependencies}
        for dep_key, label in py_markers:
            if dep_key in dep_names:
                if label not in frameworks:
                    frameworks.append(label)
                extra = " (manage.py also present)" if (dep_key == "django" and "manage.py" in file_names) else ""
                evidence.append(
                    EvidenceItem(
                        kind="framework",
                        value=label,
                        confidence="high",
                        reason=f"Found '{dep_key}' in {manifest.rel_path}{extra}",
                        file=manifest.rel_path,
                    )
                )

    return frameworks, package_managers, evidence


def detect_java_frameworks(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Detect Java build tools (Maven, Gradle) and Spring Boot markers."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    valid_java = [m for m in manifests if m.ecosystem == "java" and m.error is None]
    for manifest in valid_java:
        if manifest.manifest_type == "pom.xml":
            if "Maven" not in package_managers:
                package_managers.append("Maven")
            evidence.append(
                EvidenceItem(
                    kind="package_manager",
                    value="Maven",
                    confidence="high",
                    reason=f"Found Maven pom.xml at '{manifest.rel_path}'",
                    file=manifest.rel_path,
                )
            )
        elif manifest.manifest_type in {"build.gradle", "build.gradle.kts"}:
            if "Gradle" not in package_managers:
                package_managers.append("Gradle")
            evidence.append(
                EvidenceItem(
                    kind="package_manager",
                    value="Gradle",
                    confidence="high",
                    reason=f"Found Gradle build file at '{manifest.rel_path}'",
                    file=manifest.rel_path,
                )
            )

        parent = manifest.metadata.get("parent") or {}
        parent_group = str(parent.get("groupId") or "")
        parent_artifact = str(parent.get("artifactId") or "")
        plugins = [str(p) for p in manifest.metadata.get("plugins", [])]
        has_spring_parent = "org.springframework.boot" in parent_group or "spring-boot-starter-parent" in parent_artifact
        has_spring_plugin = "org.springframework.boot" in plugins
        has_spring_dep = any(
            "org.springframework.boot" in d.name or "spring-boot-starter" in d.name
            for d in manifest.dependencies
        )

        if has_spring_parent or has_spring_plugin or has_spring_dep:
            if "Spring Boot" not in frameworks:
                frameworks.append("Spring Boot")
            evidence.append(
                EvidenceItem(
                    kind="framework",
                    value="Spring Boot",
                    confidence="high",
                    reason=f"Found Spring Boot parent/plugin/starter dependency in {manifest.rel_path}",
                    file=manifest.rel_path,
                )
            )

    return frameworks, package_managers, evidence


def detect_polyglot_frameworks(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Detect build tools and frameworks for C/C++, Go, Rust, .NET, PHP, Ruby, and Notebooks."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    def _add_pm(pm: str, conf: str, reason: str, file_path: str | None) -> None:
        if pm not in package_managers:
            package_managers.append(pm)
            evidence.append(EvidenceItem("package_manager", pm, conf, reason, file_path))

    def _add_fw(fw: str, conf: str, reason: str, file_path: str | None) -> None:
        if fw not in frameworks:
            frameworks.append(fw)
            evidence.append(EvidenceItem("framework", fw, conf, reason, file_path))

    for m in manifests:
        if m.error is not None:
            continue
        dep_names = {d.name.lower() for d in m.dependencies}

        if m.ecosystem == "c_cpp":
            if m.manifest_type == "CMakeLists.txt":
                _add_pm("CMake", "high", f"Found CMakeLists.txt at '{m.rel_path}'", m.rel_path)
            elif m.manifest_type == "Makefile":
                _add_pm("Make", "high", f"Found Makefile at '{m.rel_path}'", m.rel_path)
        elif m.ecosystem == "rust":
            _add_pm("Cargo", "high", f"Found Cargo.toml at '{m.rel_path}'", m.rel_path)
            if "actix-web" in dep_names:
                _add_fw("Actix Web", "high", f"Found 'actix-web' in {m.rel_path}", m.rel_path)
            elif "axum" in dep_names:
                _add_fw("Axum", "high", f"Found 'axum' in {m.rel_path}", m.rel_path)
            elif "rocket" in dep_names:
                _add_fw("Rocket", "high", f"Found 'rocket' in {m.rel_path}", m.rel_path)
        elif m.ecosystem == "go":
            _add_pm("Go Modules", "high", f"Found go.mod at '{m.rel_path}'", m.rel_path)
            if any("gin-gonic/gin" in d for d in dep_names):
                _add_fw("Gin", "high", f"Found Gin web framework in {m.rel_path}", m.rel_path)
            elif any("gofiber/fiber" in d for d in dep_names):
                _add_fw("Fiber", "high", f"Found Fiber web framework in {m.rel_path}", m.rel_path)
            elif any("labstack/echo" in d for d in dep_names):
                _add_fw("Echo", "high", f"Found Echo web framework in {m.rel_path}", m.rel_path)
        elif m.ecosystem == "php":
            _add_pm("Composer", "high", f"Found composer.json at '{m.rel_path}'", m.rel_path)
            if "laravel/framework" in dep_names:
                _add_fw("Laravel", "high", f"Found 'laravel/framework' in {m.rel_path}", m.rel_path)
            elif any(d.startswith("symfony/") for d in dep_names):
                _add_fw("Symfony", "high", f"Found Symfony dependency in {m.rel_path}", m.rel_path)
        elif m.ecosystem == "ruby":
            _add_pm("Bundler", "high", f"Found Gemfile at '{m.rel_path}'", m.rel_path)
            if "rails" in dep_names:
                _add_fw("Ruby on Rails", "high", f"Found 'rails' in {m.rel_path}", m.rel_path)
            elif "sinatra" in dep_names:
                _add_fw("Sinatra", "high", f"Found 'sinatra' in {m.rel_path}", m.rel_path)
        elif m.ecosystem == "dotnet":
            _add_pm("NuGet / dotnet", "high", f"Found .csproj at '{m.rel_path}'", m.rel_path)
            sdk = str(m.metadata.get("sdk") or "")
            if "Microsoft.NET.Sdk.Web" in sdk:
                _add_fw("ASP.NET Core", "high", f"Found Web SDK in {m.rel_path}", m.rel_path)

    if any(f.extension == ".ipynb" for f in scan.files):
        _add_fw("Jupyter / Colab", "medium", "Found .ipynb notebook file(s)", None)

    return frameworks, package_managers, evidence


def detect_fallback_frameworks(
    scan: ScanResult,
    existing_frameworks: set[str],
    existing_package_managers: set[str],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Infer frameworks from config files and source imports only when not already detected."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    def _add_pm(pm: str, conf: str, reason: str, file_path: str | None) -> None:
        if pm not in existing_package_managers and pm not in package_managers:
            package_managers.append(pm)
            evidence.append(EvidenceItem("package_manager", pm, conf, reason, file_path))

    def _add_fw(fw: str, conf: str, reason: str, file_path: str | None) -> None:
        if fw not in existing_frameworks and fw not in frameworks:
            frameworks.append(fw)
            evidence.append(EvidenceItem("framework", fw, conf, reason, file_path))

    file_names = {f.path.rsplit("/", 1)[-1].lower(): f.path for f in scan.files}
    for cfg_prefix, fw_name in (
        ("vite.config.", "Vite"),
        ("next.config.", "Next.js"),
        ("nuxt.config.", "Vue"),
        ("svelte.config.", "Svelte"),
        ("tailwind.config.", "Tailwind CSS"),
    ):
        matched_cfg = next((p for name, p in file_names.items() if name.startswith(cfg_prefix)), None)
        if matched_cfg:
            _add_fw(fw_name, "high", f"Found framework config '{matched_cfg}'", matched_cfg)
    if "angular.json" in file_names:
        _add_fw("Angular", "high", "Found angular.json configuration", file_names["angular.json"])
    if "pubspec.yaml" in file_names:
        _add_pm("Pub", "high", "Found Dart/Flutter pubspec.yaml", file_names["pubspec.yaml"])
        _add_fw("Flutter / Dart", "medium", "Found pubspec.yaml project manifest", file_names["pubspec.yaml"])

    source_files = [
        f for f in scan.files
        if f.extension in {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".vue", ".svelte"}
    ][:40]

    for sf in source_files:
        try:
            snippet = (Path(scan.root_path) / sf.path).read_bytes()[:8192].decode("utf-8", errors="ignore")
        except OSError:
            continue
        lower = snippet.lower()
        if sf.extension == ".py":
            if "fastapi" in lower and ("import fastapi" in lower or "from fastapi" in lower):
                _add_fw("FastAPI", "medium", f"Found FastAPI import in '{sf.path}'", sf.path)
            if "flask" in lower and ("import flask" in lower or "from flask" in lower):
                _add_fw("Flask", "medium", f"Found Flask import in '{sf.path}'", sf.path)
            if "django" in lower and ("import django" in lower or "from django" in lower):
                _add_fw("Django", "medium", f"Found Django import in '{sf.path}'", sf.path)
            if "streamlit" in lower and ("import streamlit" in lower or "from streamlit" in lower):
                _add_fw("Streamlit", "medium", f"Found Streamlit import in '{sf.path}'", sf.path)
            if "import torch" in lower or "from torch" in lower:
                _add_fw("PyTorch", "medium", f"Found PyTorch import in '{sf.path}'", sf.path)
            if "import tensorflow" in lower or "from tensorflow" in lower:
                _add_fw("TensorFlow", "medium", f"Found TensorFlow import in '{sf.path}'", sf.path)
        elif sf.extension in {".js", ".jsx", ".ts", ".tsx"}:
            if "from 'react'" in lower or 'from "react"' in lower or "require('react')" in lower or 'require("react")' in lower:
                _add_fw("React", "medium", f"Found React import in '{sf.path}'", sf.path)
            if "from 'express'" in lower or 'from "express"' in lower or "require('express')" in lower or 'require("express")' in lower:
                _add_fw("Express", "medium", f"Found Express import in '{sf.path}'", sf.path)
                _add_fw("Node.js", "medium", f"Found Express Node.js usage in '{sf.path}'", sf.path)
            if "from 'next/" in lower or 'from "next/' in lower:
                _add_fw("Next.js", "medium", f"Found Next.js import in '{sf.path}'", sf.path)
            if "from 'vue'" in lower or 'from "vue"' in lower:
                _add_fw("Vue", "medium", f"Found Vue import in '{sf.path}'", sf.path)
        elif sf.extension == ".java":
            if "@springbootapplication" in lower or "org.springframework.boot" in lower:
                _add_fw("Spring Boot", "medium", f"Found Spring Boot annotation/import in '{sf.path}'", sf.path)
        elif sf.extension == ".vue":
            _add_fw("Vue", "medium", f"Found Vue single-file component '{sf.path}'", sf.path)
        elif sf.extension == ".svelte":
            _add_fw("Svelte", "medium", f"Found Svelte component '{sf.path}'", sf.path)

    return frameworks, package_managers, evidence


def detect_frameworks_and_package_managers(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[str], list[EvidenceItem]]:
    """Run all framework and package-manager detectors."""
    frameworks: list[str] = []
    package_managers: list[str] = []
    evidence: list[EvidenceItem] = []

    for detector in (
        detect_node_frameworks,
        detect_python_frameworks,
        detect_java_frameworks,
        detect_polyglot_frameworks,
    ):
        fws, pms, ev = detector(scan, manifests)
        for fw in fws:
            if fw not in frameworks:
                frameworks.append(fw)
        for pm in pms:
            if pm not in package_managers:
                package_managers.append(pm)
        evidence.extend(ev)

    fb_fws, fb_pms, fb_ev = detect_fallback_frameworks(
        scan, set(frameworks), set(package_managers)
    )
    for fw in fb_fws:
        if fw not in frameworks:
            frameworks.append(fw)
    for pm in fb_pms:
        if pm not in package_managers:
            package_managers.append(pm)
    evidence.extend(fb_ev)

    return frameworks, package_managers, evidence
