"""Real route-based health check endpoint detection (Step 4)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .models import ScanResult

_PY_ROUTE_RE = re.compile(
    r"""@(?:app|router|bp|blueprint)\.(?:get|route|api_route)\s*\(\s*['"](/[^'"]*)['"]""",
    re.IGNORECASE,
)
_DJANGO_PATH_RE = re.compile(
    r"""\b(?:path|re_path)\s*\(\s*['"]([^'"]*)['"]""",
    re.IGNORECASE,
)
_JS_ROUTE_RE = re.compile(
    r"""\b(?:app|router|fastify|server)\.(?:get|all)\s*\(\s*['"](/[^'"]*)['"]""",
    re.IGNORECASE,
)
_NEST_GET_RE = re.compile(
    r"""@Get\s*\(\s*['"]([^'"]*)['"]\s*\)""",
    re.IGNORECASE,
)
_JAVA_MAPPING_RE = re.compile(
    r"""@(?:GetMapping|RequestMapping)\s*\(\s*(?:value\s*=\s*)?['"](/[^'"]*)['"]""",
    re.IGNORECASE,
)
_GO_ROUTE_RE = re.compile(
    r"""\.(?:GET|HandleFunc|Handle)\s*\(\s*['"](/[^'"]*)['"]""",
)
_PHP_ROUTE_RE = re.compile(
    r"""Route::get\s*\(\s*['"](/[^'"]*)['"]""",
    re.IGNORECASE,
)

_HEALTH_KEYWORDS = ("health", "healthz", "ready", "readyz", "live", "livez", "ping", "status")


def _is_health_path(route_path: str) -> bool:
    norm = route_path.strip().lower()
    if not norm:
        return False
    segments = [s for s in norm.strip("/").split("/") if s]
    return any(any(kw in seg for kw in _HEALTH_KEYWORDS) for seg in segments)


def detect_health_endpoints(
    scan: ScanResult,
    project_type: str,
    frameworks: list[str],
) -> dict[str, Any]:
    """Inspect source & config files for verified health endpoints and separate recommendations."""
    root = Path(scan.root_path)
    verified: list[dict[str, Any]] = []
    seen_routes: set[tuple[str, str]] = set()

    def _record(route: str, file_path: str, line_no: int, source: str) -> None:
        norm = route if route.startswith("/") else f"/{route}"
        key = (norm, file_path)
        if key not in seen_routes:
            seen_routes.add(key)
            verified.append(
                {
                    "path": norm,
                    "file": file_path,
                    "line": line_no,
                    "source": source,
                }
            )

    for f in scan.files:
        ext = f.extension
        fname = f.path.rsplit("/", 1)[-1].lower()
        if ext not in {".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".java", ".kt", ".go", ".php", ".properties", ".yml", ".yaml"}:
            continue
        try:
            text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue

        if fname in {"application.properties", "application.yml", "application.yaml"}:
            lower_text = text.lower()
            if "management.endpoints" in lower_text or "actuator" in lower_text:
                _record("/actuator/health", f.path, 1, "Spring Boot Actuator config")
            continue

        for line_no, line in enumerate(text.splitlines(), start=1):
            if ext == ".py":
                for m in _PY_ROUTE_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "Python route decorator")
                if fname == "urls.py":
                    for m in _DJANGO_PATH_RE.finditer(line):
                        if _is_health_path(m.group(1)):
                            _record(m.group(1), f.path, line_no, "Django URL pattern")
            elif ext in {".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs"}:
                for m in _JS_ROUTE_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "Node.js route handler")
                for m in _NEST_GET_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "NestJS @Get controller")
            elif ext in {".java", ".kt"}:
                for m in _JAVA_MAPPING_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "Spring MVC/Boot mapping")
            elif ext == ".go":
                for m in _GO_ROUTE_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "Go HTTP handler")
            elif ext == ".php":
                for m in _PHP_ROUTE_RE.finditer(line):
                    if _is_health_path(m.group(1)):
                        _record(m.group(1), f.path, line_no, "PHP route definition")

    recommended: list[dict[str, str]] = []
    verified_paths = {v["path"] for v in verified}

    if project_type == "frontend":
        recommended.append(
            {
                "path": "/",
                "reason": "Frontend-only application: verify HTTP 200 OK on root shell (index.html / static bundle).",
            }
        )
    elif project_type in {"backend", "full_stack"}:
        if "Spring Boot" in frameworks and "/actuator/health" not in verified_paths and "/health" not in verified_paths:
            recommended.append(
                {
                    "path": "/actuator/health",
                    "reason": "No verified health route found in source; enable Spring Boot Actuator or add a GET /health controller.",
                }
            )
        elif not verified:
            recommended.append(
                {
                    "path": "/health",
                    "reason": "No existing health check route was found in backend code; add a lightweight GET /health endpoint returning 200 OK.",
                }
            )
        if project_type == "full_stack":
            recommended.append(
                {
                    "path": "/",
                    "reason": "Verify frontend root availability alongside backend health checks.",
                }
            )

    return {
        "verified_endpoints": verified,
        "recommended_endpoints": recommended,
    }
