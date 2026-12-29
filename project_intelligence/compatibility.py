"""Deployment compatibility checker for N6 / Modules 06-08 handoff."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .health_checks import detect_health_endpoints
from .models import ScanResult
from .parsers import ParsedManifest

SUPPORTED_FRAMEWORK_HEALTH_MAP: dict[str, dict[str, str]] = {
    "React": {"stack": "React / Vite Frontend", "health_path": "/"},
    "Vite": {"stack": "Vite Frontend", "health_path": "/"},
    "FastAPI": {"stack": "Python FastAPI", "health_path": "/health"},
    "Django": {"stack": "Python Django", "health_path": "/"},
    "Flask": {"stack": "Python Flask", "health_path": "/health"},
    "Spring Boot": {"stack": "Java Spring Boot", "health_path": "/health"},
    "Express": {"stack": "Node.js Express", "health_path": "/health"},
    "Node.js": {"stack": "Node.js Service", "health_path": "/health"},
    "Next.js": {"stack": "Next.js Full-Stack", "health_path": "/"},
    "Vue": {"stack": "Vue Frontend", "health_path": "/"},
    "Angular": {"stack": "Angular Frontend", "health_path": "/"},
    "NestJS": {"stack": "Node.js NestJS", "health_path": "/health"},
    "Streamlit": {"stack": "Python Streamlit", "health_path": "/"},
    "Gin": {"stack": "Go Gin Service", "health_path": "/health"},
    "Fiber": {"stack": "Go Fiber Service", "health_path": "/health"},
    "Echo": {"stack": "Go Echo Service", "health_path": "/health"},
    "Actix Web": {"stack": "Rust Actix Web", "health_path": "/health"},
    "Axum": {"stack": "Rust Axum Service", "health_path": "/health"},
    "Laravel": {"stack": "PHP Laravel", "health_path": "/"},
    "Ruby on Rails": {"stack": "Ruby on Rails", "health_path": "/"},
    "ASP.NET Core": {"stack": ".NET ASP.NET Core", "health_path": "/health"},
}

_ENV_LINE_RE = re.compile(r"^\s*([A-Z][A-Z0-9_]{1,64})\s*=", re.MULTILINE)
_PY_ENV_RE = re.compile(r"""os\.(?:getenv|environ\.get)\(\s*['"]([A-Z][A-Z0-9_]{1,64})['"]|os\.environ\[['"]([A-Z][A-Z0-9_]{1,64})['"]\]""")
_JS_ENV_RE = re.compile(r"""process\.env\.([A-Z][A-Z0-9_]{1,64})""")
_DOCKER_EXPOSE_RE = re.compile(r"""^\s*EXPOSE\s+(\d{2,5})""", re.MULTILINE | re.IGNORECASE)
_PORT_RE = re.compile(r"""(?:--port\s+|server\.port\s*=\s*|port\s*[:=]\s*)(\d{2,5})""", re.IGNORECASE)


def check_deployment_compatibility(report: dict[str, Any]) -> dict[str, Any]:
    """Assess whether an analyzed project matches a tested first-release deployable stack."""
    project_type = report.get("project_type", "unknown")
    frameworks: list[str] = list(report.get("frameworks") or [])
    build_commands: list[dict[str, Any]] = list(report.get("build_commands") or [])
    start_commands: list[dict[str, Any]] = list(report.get("start_commands") or [])

    matched_stacks = [
        SUPPORTED_FRAMEWORK_HEALTH_MAP[fw]
        for fw in frameworks
        if fw in SUPPORTED_FRAMEWORK_HEALTH_MAP
    ]

    if project_type == "unknown" or not matched_stacks:
        return {
            "compatible": False,
            "project_type": project_type,
            "matched_stacks": [],
            "recommended_health_checks": [],
            "reason": "Project stack is unknown or outside the first-release supported stack list.",
        }

    if not start_commands and not build_commands:
        return {
            "compatible": False,
            "project_type": project_type,
            "matched_stacks": [m["stack"] for m in matched_stacks],
            "recommended_health_checks": [],
            "reason": "Supported stack marker found, but no reliable build or start command could be inferred.",
        }

    return {
        "compatible": True,
        "project_type": project_type,
        "matched_stacks": list(dict.fromkeys(m["stack"] for m in matched_stacks)),
        "recommended_health_checks": list(dict.fromkeys(m["health_path"] for m in matched_stacks)),
        "commands_verified": False,
        "reason": "Matches supported first-release stack; ready for isolated runner build/start/health verification.",
    }


def analyze_deployment_details(
    scan: ScanResult,
    report: dict[str, Any],
    manifests: list[ParsedManifest],
    base_compat: dict[str, Any],
) -> dict[str, Any]:
    """Enrich deployment compatibility with runtime, env vars, ports, health endpoints, and missing config."""
    root = Path(scan.root_path)
    languages: list[str] = list(report.get("languages") or [])
    frameworks: list[str] = list(report.get("frameworks") or [])
    project_type: str = str(report.get("project_type") or "unknown")
    start_cmds: list[dict[str, Any]] = list(report.get("start_commands") or [])
    build_cmds: list[dict[str, Any]] = list(report.get("build_commands") or [])
    file_names = {f.path.rsplit("/", 1)[-1].lower(): f.path for f in scan.files}

    # Static HTML/CSS/JS check when not in SUPPORTED_FRAMEWORK_HEALTH_MAP
    matched_stacks = list(base_compat.get("matched_stacks") or [])
    compatible = bool(base_compat.get("compatible"))
    reason = str(base_compat.get("reason") or "")
    if not compatible and project_type == "frontend" and "HTML" in languages and "index.html" in file_names:
        compatible = True
        matched_stacks = ["Static HTML/CSS/JS"]
        reason = "Static web frontend detected (index.html); ready for static HTTP hosting."

    # Runtime inference
    runtimes: list[str] = []
    if any(m.ecosystem == "node" for m in manifests) or any(l in languages for l in ("JavaScript", "TypeScript")):
        runtimes.append("Node.js 20 LTS")
    if any(m.ecosystem == "python" for m in manifests) or "Python" in languages:
        runtimes.append("Python 3.11+")
    if any(m.ecosystem == "java" for m in manifests) or "Java" in languages:
        runtimes.append("Java 17+ (JVM)")
    if "PHP" in languages:
        runtimes.append("PHP 8.2+")
    if "Go" in languages:
        runtimes.append("Go 1.22+")
    if "Rust" in languages:
        runtimes.append("Rust (Cargo)")
    if not runtimes and "HTML" in languages:
        runtimes.append("Static HTTP / Nginx")

    # Required env vars (names only — never values!)
    env_vars: list[str] = []
    seen_env: set[str] = set()
    for f in scan.files:
        fname = f.path.rsplit("/", 1)[-1].lower()
        if fname in {".env.example", ".env.sample", ".env.template"}:
            try:
                text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")
                for m in _ENV_LINE_RE.finditer(text):
                    var = m.group(1)
                    if var not in seen_env:
                        seen_env.add(var)
                        env_vars.append(var)
            except OSError:
                pass
        elif f.extension in {".py", ".js", ".ts", ".jsx", ".tsx"}:
            try:
                text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")[:16384]
                for m in _PY_ENV_RE.finditer(text):
                    var = m.group(1) or m.group(2)
                    if var and var not in seen_env:
                        seen_env.add(var)
                        env_vars.append(var)
                for m in _JS_ENV_RE.finditer(text):
                    var = m.group(1)
                    if var not in {"NODE_ENV"} and var not in seen_env:
                        seen_env.add(var)
                        env_vars.append(var)
            except OSError:
                pass

    # Ports (explicit from Dockerfile/config/start commands, or clearly labeled framework defaults)
    ports: list[dict[str, str]] = []
    seen_ports: set[str] = set()
    for f in scan.files:
        fname = f.path.rsplit("/", 1)[-1].lower()
        if fname == "dockerfile":
            try:
                text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")
                for m in _DOCKER_EXPOSE_RE.finditer(text):
                    p = m.group(1)
                    if p not in seen_ports:
                        seen_ports.add(p)
                        ports.append({"port": p, "source": f"{f.path} (EXPOSE)"})
            except OSError:
                pass
        elif fname in {"application.properties", "application.yml", "application.yaml"}:
            try:
                text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")
                for m in _PORT_RE.finditer(text):
                    p = m.group(1)
                    if p not in seen_ports:
                        seen_ports.add(p)
                        ports.append({"port": p, "source": f.path})
            except OSError:
                pass
    for cmd in start_cmds:
        for m in _PORT_RE.finditer(str(cmd.get("command") or "")):
            p = m.group(1)
            if p not in seen_ports:
                seen_ports.add(p)
                ports.append({"port": p, "source": f"start command ({cmd.get('source_file')})"})
    if not ports and project_type in {"frontend", "backend", "full_stack"}:
        if "Spring Boot" in frameworks and "8080" not in seen_ports:
            ports.append({"port": "8080", "source": "Spring Boot default"})
        if "FastAPI" in frameworks and "8000" not in seen_ports:
            ports.append({"port": "8000", "source": "Uvicorn/FastAPI default"})
        if "Flask" in frameworks and "5000" not in seen_ports:
            ports.append({"port": "5000", "source": "Flask default"})
        if "Django" in frameworks and "8000" not in seen_ports:
            ports.append({"port": "8000", "source": "Django default"})
        if any(f in frameworks for f in ("Express", "Next.js", "Node.js")) and "3000" not in seen_ports:
            ports.append({"port": "3000", "source": "Node.js default"})
        if "Vite" in frameworks and "5173" not in seen_ports:
            ports.append({"port": "5173", "source": "Vite default"})

    health_info = detect_health_endpoints(scan, project_type, frameworks)

    # Missing configuration detection
    missing_config: list[dict[str, str]] = []
    if project_type in {"backend", "full_stack", "frontend"} and (languages or frameworks):
        if not manifests and "HTML" not in languages:
            missing_config.append(
                {
                    "item": "Dependency Manifest",
                    "file": ".",
                    "severity": "warning",
                    "detail": "No verified dependency manifest (package.json, requirements.txt, pom.xml, etc.) was found.",
                    "how_to_fix": "Add a dependency manifest listing project packages and runtime constraints.",
                }
            )
        if not start_cmds and not (project_type == "frontend" and "HTML" in languages):
            missing_config.append(
                {
                    "item": "Start Command / Script",
                    "file": manifests[0].rel_path if manifests else ".",
                    "severity": "warning",
                    "detail": "No start script or server entry command could be verified.",
                    "how_to_fix": "Define 'scripts.start' in package.json or provide a standard entry point (app.py, main.py, server.js).",
                }
            )
        if project_type in {"backend", "full_stack"} and not health_info["verified_endpoints"]:
            missing_config.append(
                {
                    "item": "Health Check Endpoint",
                    "file": ".",
                    "severity": "info",
                    "detail": "No /health or /status route was detected in backend source code.",
                    "how_to_fix": "Add a GET /health endpoint returning HTTP 200 for container/load-balancer readiness probes.",
                }
            )
        if env_vars and not any(k in file_names for k in (".env.example", ".env.sample", ".env.template")):
            missing_config.append(
                {
                    "item": ".env.example Template",
                    "file": ".",
                    "severity": "info",
                    "detail": f"Code references environment variables ({', '.join(env_vars[:4])}), but no .env.example template exists.",
                    "how_to_fix": "Add .env.example documenting required environment variable names (without real secrets).",
                }
            )
        if "dockerfile" not in file_names and project_type in {"backend", "full_stack"} and build_cmds:
            missing_config.append(
                {
                    "item": "Dockerfile",
                    "file": ".",
                    "severity": "info",
                    "detail": "No Dockerfile detected; container runtime will infer defaults from the stack.",
                    "how_to_fix": "Optionally add a Dockerfile to lock runtime version, build steps, and EXPOSE port.",
                }
            )

    return {
        **base_compat,
        "compatible": compatible,
        "matched_stacks": matched_stacks,
        "reason": reason,
        "runtime": ", ".join(runtimes) if runtimes else "Unknown",
        "required_env_vars": env_vars,
        "required_ports": ports,
        "verified_health_endpoints": health_info["verified_endpoints"],
        "recommended_endpoints": health_info["recommended_endpoints"],
        "missing_config": missing_config,
    }
