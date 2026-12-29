"""Real confidence scoring, language statistics, and static error diagnostics."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from .config import SOURCE_EXTENSIONS
from .models import EntryPoint, EvidenceItem, ScanResult, SuggestedCommand
from .parsers import ParsedManifest

_EXT_TO_LANGUAGE: dict[str, str] = {
    ".py": "Python",
    ".ipynb": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".sass": "CSS",
    ".less": "CSS",
    ".php": "PHP",
    ".go": "Go",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".hh": "C++",
    ".hxx": "C++",
    ".cs": "C#",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".dart": "Dart",
    ".swift": "Swift",
    ".scala": "Scala",
    ".sh": "Shell",
    ".bash": "Shell",
    ".ps1": "Shell",
    ".sql": "SQL",
    ".vue": "JavaScript",
    ".svelte": "JavaScript",
}

_FILENAME_TO_LANGUAGE: dict[str, str] = {
    ".py": "Python",
    ".ipynb": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "CSS",
    ".sass": "CSS",
    ".less": "CSS",
    ".php": "PHP",
    ".go": "Go",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".json": "JSON",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".md": "Markdown",
    ".rst": "reStructuredText",
    ".txt": "Plain Text",
    ".sql": "SQL",
    ".sh": "Shell",
    ".ps1": "PowerShell",
    ".vue": "Vue",
    ".svelte": "Svelte",
}

_IMPORT_PACKAGE_MAP: dict[str, tuple[str, str]] = {
    "fastapi": ("fastapi", "FastAPI"),
    "flask": ("flask", "Flask"),
    "django": ("django", "Django"),
    "streamlit": ("streamlit", "Streamlit"),
    "uvicorn": ("uvicorn", "Uvicorn"),
    "torch": ("torch", "PyTorch"),
    "tensorflow": ("tensorflow", "TensorFlow"),
}

_PY_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+([A-Za-z0-9_.]+)", re.MULTILINE)
_JS_IMPORT_RE = re.compile(r"""(?:import\s+.*?\s+from\s+|require\s*\(\s*)['"](\.[^'"]+)['"]""")
_NODE_CMD_FILE_RE = re.compile(r"""\bnode\s+([A-Za-z0-9_./-]+\.(?:js|mjs|cjs))""")


def get_file_language_label(rel_path: str, extension: str) -> str:
    """Return human-readable language/format label for an indexable file."""
    fname = rel_path.rsplit("/", 1)[-1].lower()
    if fname == "dockerfile":
        return "Docker"
    if fname in {"makefile", "gnumakefile"}:
        return "Makefile"
    if fname == "cmakelists.txt":
        return "CMake"
    return _FILENAME_TO_LANGUAGE.get(extension.lower(), extension.lstrip(".").upper() or "Text")


def compute_language_stats(
    scan: ScanResult,
    detected_languages: list[str],
    evidence: list[EvidenceItem],
) -> list[dict[str, Any]]:
    """Compute file counts and source-file percentages for detected languages (excluding binaries)."""
    source_files = [
        f for f in scan.files if not f.is_binary and f.extension in SOURCE_EXTENSIONS
    ]
    total_source = len(source_files)
    counts: Counter[str] = Counter()

    # Use C++ for .h headers if C++ files exist and C files don't
    has_cpp = any(f.extension in {".cpp", ".cc", ".cxx", ".hpp"} for f in source_files)
    has_c = any(f.extension == ".c" for f in source_files)

    for f in source_files:
        lang = _EXT_TO_LANGUAGE.get(f.extension)
        if f.extension == ".h" and has_cpp and not has_c:
            lang = "C++"
        if lang:
            counts[lang] += 1

    ev_by_lang: dict[str, list[str]] = {}
    for ev in evidence:
        if ev.kind == "language":
            ev_by_lang.setdefault(ev.value, []).append(ev.reason)

    stats: list[dict[str, Any]] = []
    ordered_langs = list(dict.fromkeys(detected_languages + [k for k, _ in counts.most_common() if k in detected_languages]))
    for lang in ordered_langs:
        f_count = counts.get(lang, 0)
        pct = round((f_count / total_source) * 100, 1) if total_source > 0 and f_count > 0 else 0.0
        stats.append(
            {
                "name": lang,
                "file_count": f_count,
                "percentage": pct,
                "evidence": ev_by_lang.get(lang, ["Detected via project scan"]),
            }
        )
    return stats


def compute_confidence_breakdown(
    scan: ScanResult,
    manifests: list[ParsedManifest],
    languages: list[str],
    frameworks: list[str],
    entry_points: list[EntryPoint],
    build_commands: list[SuggestedCommand],
    start_commands: list[SuggestedCommand],
    compatibility: dict[str, Any],
    evidence: list[EvidenceItem],
    is_docs_or_assets_only: bool,
) -> dict[str, Any]:
    """Calculate transparent, documented confidence sub-scores separated from deployment readiness."""
    if is_docs_or_assets_only or (not scan.files and scan.skipped_files):
        return {
            "is_documentation_only": True,
            "overall_confidence": None,
            "language_confidence": 0,
            "framework_confidence": 0,
            "entry_point_confidence": 0,
            "deployment_confidence": 0,
            "deployment_readiness": "not_applicable",
            "explanation": "Archive contains only documentation and/or binary assets without an executable codebase; confidence percentages are omitted rather than fabricated.",
            "factors": [],
        }

    valid_manifests = [m for m in manifests if m.error is None]

    # Language confidence
    lang_factors: list[str] = []
    lang_score = 0
    if languages:
        if valid_manifests:
            lang_score += 55
            lang_factors.append(f"Verified manifest(s): {', '.join(m.rel_path for m in valid_manifests[:3])}")
        high_lang_ev = [e for e in evidence if e.kind == "language" and e.confidence == "high"]
        med_lang_ev = [e for e in evidence if e.kind == "language" and e.confidence == "medium"]
        if high_lang_ev:
            lang_score += 30
            lang_factors.append(f"{len(high_lang_ev)} high-confidence language signal(s)")
        elif med_lang_ev:
            lang_score += 45
            lang_factors.append(f"{len(med_lang_ev)} source-level language signal(s)")
        source_count = sum(1 for f in scan.files if f.extension in SOURCE_EXTENSIONS)
        if source_count >= 2:
            lang_score += 15
            lang_factors.append(f"{source_count} corroborated non-binary source files")
    lang_score = min(100, lang_score)

    # Framework confidence
    fw_factors: list[str] = []
    fw_score = 0
    if frameworks:
        high_fw = [e for e in evidence if e.kind == "framework" and e.confidence == "high"]
        med_fw = [e for e in evidence if e.kind == "framework" and e.confidence == "medium"]
        if high_fw:
            fw_score += 75
            fw_factors.append(f"Manifest/config verified: {', '.join(dict.fromkeys(e.value for e in high_fw))}")
        elif med_fw:
            fw_score += 55
            fw_factors.append(f"Source import verified: {', '.join(dict.fromkeys(e.value for e in med_fw))}")
        if valid_manifests:
            fw_score += 20
    fw_score = min(100, fw_score)

    # Entry point confidence
    ep_factors: list[str] = []
    ep_score = 0
    if entry_points:
        ep_score = 65 if len(entry_points) == 1 else 80
        if valid_manifests:
            ep_score += 15
        ep_factors.append(f"Identified {len(entry_points)} entry point(s): {', '.join(e.path for e in entry_points[:3])}")
    ep_score = min(100, ep_score)

    # Deployment confidence (separate from readiness)
    dep_factors: list[str] = []
    dep_score = 0
    if build_commands:
        dep_score += 35
        dep_factors.append(f"{len(build_commands)} build command(s) backed by manifest/source")
    if start_commands:
        dep_score += 40
        dep_factors.append(f"{len(start_commands)} start command(s) backed by manifest/source")
    if compatibility.get("compatible"):
        dep_score += 20
        dep_factors.append("Matched supported deployment stack")
    if compatibility.get("verified_health_endpoints"):
        dep_score += 5
        dep_factors.append("Verified existing health check route")
    dep_score = min(100, dep_score)

    weights = [
        (lang_score, 0.35),
        (fw_score, 0.25),
        (ep_score, 0.20),
        (dep_score, 0.20),
    ]
    overall = round(sum(score * w for score, w in weights))
    readiness = (
        "ready"
        if compatibility.get("compatible") and not compatibility.get("missing_config")
        else ("needs_config" if compatibility.get("compatible") else "not_ready")
    )

    return {
        "is_documentation_only": False,
        "overall_confidence": overall,
        "language_confidence": lang_score,
        "framework_confidence": fw_score,
        "entry_point_confidence": ep_score,
        "deployment_confidence": dep_score,
        "deployment_readiness": readiness,
        "explanation": "Weighted score across confirmed languages (35%), frameworks (25%), entry points (20%), and deployment commands (20%).",
        "factors": lang_factors + fw_factors + ep_factors + dep_factors,
    }


def detect_project_errors(
    scan: ScanResult,
    manifests: list[ParsedManifest],
    languages: list[str],
    frameworks: list[str],
    entry_points: list[EntryPoint],
    build_commands: list[SuggestedCommand],
    start_commands: list[SuggestedCommand],
    compatibility: dict[str, Any],
) -> list[dict[str, str]]:
    """Detect real, verifiable code, dependency, manifest, and deployment errors without modifying files."""
    errors: list[dict[str, str]] = []
    root = Path(scan.root_path)
    file_paths = {f.path for f in scan.files}

    # 1. Invalid / malformed manifests
    for m in manifests:
        if m.error:
            errors.append(
                {
                    "error_type": "Invalid Configuration File",
                    "affected_file": m.rel_path,
                    "description": m.error,
                    "severity": "error",
                    "suggested_fix": f"Fix syntax errors in {m.rel_path} so dependencies and scripts can be parsed.",
                }
            )

    # 2. Missing dependencies (imported in code but missing from valid manifests)
    declared_py_deps = {
        d.name.lower().replace("_", "-")
        for m in manifests
        if m.error is None and m.ecosystem == "python"
        for d in m.dependencies
    }
    has_valid_py_manifest = any(m.error is None and m.ecosystem == "python" for m in manifests)

    declared_node_deps = {
        d.name.lower()
        for m in manifests
        if m.error is None and m.ecosystem == "node"
        for d in m.dependencies
    }
    has_valid_node_manifest = any(m.error is None and m.ecosystem == "node" for m in manifests)

    seen_missing: set[tuple[str, str]] = set()
    for f in scan.files[:80]:
        if f.extension not in {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
            continue
        try:
            text = (root / f.path).read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue

        if f.extension == ".py":
            for m in _PY_IMPORT_RE.finditer(text):
                top_mod = m.group(1).split(".", 1)[0].lower()
                if top_mod in _IMPORT_PACKAGE_MAP:
                    pkg_name, label = _IMPORT_PACKAGE_MAP[top_mod]
                    if pkg_name not in declared_py_deps and (pkg_name, f.path) not in seen_missing:
                        seen_missing.add((pkg_name, f.path))
                        fix = (
                            f"Add '{pkg_name}' to requirements.txt or pyproject.toml."
                            if has_valid_py_manifest
                            else f"Create requirements.txt containing '{pkg_name}'."
                        )
                        errors.append(
                            {
                                "error_type": "Missing Dependency",
                                "affected_file": f.path,
                                "description": f"Source imports '{label}' ({pkg_name}), which is not declared in a Python dependency manifest.",
                                "severity": "warning" if has_valid_py_manifest else "error",
                                "suggested_fix": fix,
                            }
                        )
            # Check unresolved explicit relative Python imports (from .module import x)
            rel_dir = f.path.rsplit("/", 1)[0] if "/" in f.path else ""
            for rel_m in re.finditer(r"^\s*from\s+\.([A-Za-z0-9_]+)\s+import\b", text, re.MULTILINE):
                mod = rel_m.group(1)
                prefix = f"{rel_dir}/" if rel_dir else ""
                if f"{prefix}{mod}.py" not in file_paths and f"{prefix}{mod}/__init__.py" not in file_paths:
                    errors.append(
                        {
                            "error_type": "Unresolved Import",
                            "affected_file": f.path,
                            "description": f"Relative import '.{mod}' could not be matched to '{prefix}{mod}.py' or '{prefix}{mod}/__init__.py'.",
                            "severity": "warning",
                            "suggested_fix": f"Ensure module '{prefix}{mod}.py' exists in the uploaded archive.",
                        }
                    )
        else:
            # Node/React missing framework dependency check
            for pkg, label in (("react", "React"), ("express", "Express"), ("next", "Next.js")):
                if (
                    f"from '{pkg}" in text
                    or f'from "{pkg}' in text
                    or f"require('{pkg}')" in text
                    or f'require("{pkg}")' in text
                ):
                    if pkg not in declared_node_deps and (pkg, f.path) not in seen_missing:
                        seen_missing.add((pkg, f.path))
                        fix = (
                            f"Add '{pkg}' to dependencies in package.json."
                            if has_valid_node_manifest
                            else f"Create package.json declaring '{pkg}' in dependencies."
                        )
                        errors.append(
                            {
                                "error_type": "Missing Dependency",
                                "affected_file": f.path,
                                "description": f"Source imports '{label}' ('{pkg}'), which is missing from package.json.",
                                "severity": "warning" if has_valid_node_manifest else "error",
                                "suggested_fix": fix,
                            }
                        )
            # Unresolved relative JS/TS imports (excluding style/asset/extensionless probes carefully)
            rel_dir = f.path.rsplit("/", 1)[0] if "/" in f.path else ""
            for jm in _JS_IMPORT_RE.finditer(text):
                rel_target = jm.group(1)
                base_path = Path(rel_dir, rel_target).as_posix() if rel_dir else rel_target.lstrip("./")
                # Normalize simple ./ and ../ safely within PurePosixPath
                parts: list[str] = []
                for p in base_path.split("/"):
                    if p in {"", "."}:
                        continue
                    if p == ".." and parts:
                        parts.pop()
                    elif p != "..":
                        parts.append(p)
                norm_target = "/".join(parts)
                candidates = [
                    norm_target,
                    f"{norm_target}.js",
                    f"{norm_target}.jsx",
                    f"{norm_target}.ts",
                    f"{norm_target}.tsx",
                    f"{norm_target}.css",
                    f"{norm_target}.json",
                    f"{norm_target}/index.js",
                    f"{norm_target}/index.jsx",
                    f"{norm_target}/index.ts",
                    f"{norm_target}/index.tsx",
                ]
                if not any(c in file_paths for c in candidates):
                    errors.append(
                        {
                            "error_type": "Unresolved Import",
                            "affected_file": f.path,
                            "description": f"Relative import '{rel_target}' does not resolve to an indexed file in the project.",
                            "severity": "warning",
                            "suggested_fix": f"Verify '{rel_target}' exists and was not excluded from the archive.",
                        }
                    )

    # 3. Missing entry points on confirmed code projects
    if (languages or frameworks) and not entry_points:
        has_docs_only = all(f.category in {"documentation", "asset"} for f in scan.files)
        if not has_docs_only:
            errors.append(
                {
                    "error_type": "Missing Entry Point",
                    "affected_file": ".",
                    "description": "Programming languages were detected, but no application entry point (e.g. main.py, index.js, Main.java, src/main.tsx) was found.",
                    "severity": "warning",
                    "suggested_fix": "Verify the main startup file is included or configure 'main' / 'scripts.start' in your manifest.",
                }
            )

    # 4. Invalid start script referencing nonexistent JS file
    for m in manifests:
        if m.error is None and m.ecosystem == "node":
            wdir = m.rel_path.rsplit("/", 1)[0] if "/" in m.rel_path else ""
            for script_name, script_cmd in m.scripts.items():
                if script_name in {"start", "dev"}:
                    match = _NODE_CMD_FILE_RE.search(script_cmd)
                    if match:
                        rel_target = match.group(1).lstrip("./")
                        full_rel = f"{wdir}/{rel_target}" if wdir else rel_target
                        if full_rel not in file_paths:
                            errors.append(
                                {
                                    "error_type": "Invalid Start Script",
                                    "affected_file": m.rel_path,
                                    "description": f"Script '{script_name}' references '{rel_target}', which does not exist in the project.",
                                    "severity": "error",
                                    "suggested_fix": f"Create '{full_rel}' or update scripts.{script_name} in {m.rel_path}.",
                                }
                            )

    # 5. Deployment configuration issues
    for missing in compatibility.get("missing_config") or []:
        errors.append(
            {
                "error_type": "Deployment Configuration",
                "affected_file": missing.get("file") or ".",
                "description": missing.get("detail") or "Missing deployment setting.",
                "severity": missing.get("severity") or "warning",
                "suggested_fix": missing.get("how_to_fix") or "Add required deployment configuration.",
            }
        )

    # 6. Localhost-bound start commands warning for containerized deployment
    for cmd in start_commands:
        if "127.0.0.1" in cmd.command or "localhost" in cmd.command:
            errors.append(
                {
                    "error_type": "Runtime Compatibility",
                    "affected_file": cmd.source_file,
                    "description": f"Start command '{cmd.command}' binds to loopback instead of 0.0.0.0, which can block container health checks.",
                    "severity": "info",
                    "suggested_fix": "Bind the server host to 0.0.0.0 in production deployment environments.",
                }
            )

    if scan.truncated:
        errors.append(
            {
                "error_type": "Scan Limit Reached",
                "affected_file": ".",
                "description": "Project exceeded the max file scan limit and was truncated.",
                "severity": "warning",
                "suggested_fix": "Remove large generated artifacts before uploading.",
            }
        )

    return errors
