"""Modular language detection rules (N3).

Languages are inferred from valid configuration manifests and corroborated source
file extensions. A single random filename without manifest evidence does not
trigger confident classification.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ..models import EvidenceItem, ScanResult
from ..parsers import ParsedManifest


def detect_typescript_or_javascript(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect JavaScript and TypeScript using package manifests, tsconfig, and source files."""
    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    valid_node_manifests = [m for m in manifests if m.ecosystem == "node" and m.error is None]
    ext_counts = Counter(f.extension for f in scan.files)
    has_tsconfig = any(f.path.rsplit("/", 1)[-1].lower() == "tsconfig.json" for f in scan.files)
    ts_files = ext_counts[".ts"] + ext_counts[".tsx"]
    js_files = ext_counts[".js"] + ext_counts[".jsx"] + ext_counts[".mjs"] + ext_counts[".cjs"]
    html_files = ext_counts[".html"] + ext_counts[".htm"]

    has_ts_dep = any(
        d.name == "typescript" for m in valid_node_manifests for d in m.dependencies
    )

    has_real_js_or_ts_code = False
    if not valid_node_manifests and not has_tsconfig and (ts_files == 1 or js_files == 1):
        single_js = next(
            (f for f in scan.files if f.extension in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}),
            None,
        )
        if single_js is not None:
            try:
                snippet = (Path(scan.root_path) / single_js.path).read_bytes()[:8192].decode("utf-8", errors="ignore")
                if any(
                    tok in snippet
                    for tok in ("import ", "export ", "require(", "document.", "window.", "function ", "=>", "React", "createRoot")
                ):
                    has_real_js_or_ts_code = True
            except OSError:
                pass

    if valid_node_manifests or has_tsconfig or ts_files >= 2 or js_files >= 2 or (html_files > 0 and (ts_files > 0 or js_files > 0)) or has_real_js_or_ts_code:
        if has_ts_dep or has_tsconfig or ts_files > 0:
            languages.append("TypeScript")
            reason = (
                "Found TypeScript dependency or tsconfig.json"
                if (has_ts_dep or has_tsconfig)
                else f"Found {ts_files} TypeScript source file(s)"
            )
            evidence.append(
                EvidenceItem(
                    kind="language",
                    value="TypeScript",
                    confidence="high" if (has_ts_dep or has_tsconfig) else "medium",
                    reason=reason,
                    file=valid_node_manifests[0].rel_path if valid_node_manifests else None,
                )
            )
        if js_files > 0 or (valid_node_manifests and not (has_ts_dep and ts_files > 0 and js_files == 0)):
            languages.append("JavaScript")
            evidence.append(
                EvidenceItem(
                    kind="language",
                    value="JavaScript",
                    confidence="high" if valid_node_manifests else "medium",
                    reason=(
                        f"Found valid package.json and {js_files} JS file(s)"
                        if valid_node_manifests
                        else f"Found {js_files} JavaScript source file(s)"
                    ),
                    file=valid_node_manifests[0].rel_path if valid_node_manifests else None,
                )
            )
    elif ts_files == 1 or js_files == 1:
        unknowns.append(
            "Single JS/TS file found without package.json or tsconfig.json; language confirmation insufficient."
        )

    return languages, evidence, unknowns


def detect_python(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect Python when backed by Python manifest(s) or multiple Python source files."""
    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    valid_py_manifests = [m for m in manifests if m.ecosystem == "python" and m.error is None]
    py_files = [f for f in scan.files if f.extension == ".py"]

    if valid_py_manifests:
        languages.append("Python")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="Python",
                confidence="high",
                reason=f"Found Python manifest '{valid_py_manifests[0].rel_path}' and {len(py_files)} .py file(s)",
                file=valid_py_manifests[0].rel_path,
            )
        )
    elif len(py_files) >= 2:
        languages.append("Python")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="Python",
                confidence="medium",
                reason=f"Found {len(py_files)} Python source files (no dependency manifest present)",
                file=py_files[0].path,
            )
        )
    elif len(py_files) == 1:
        snippet = ""
        try:
            snippet = (Path(scan.root_path) / py_files[0].path).read_bytes()[:8192].decode("utf-8", errors="ignore")
        except OSError:
            snippet = ""
        has_py_program_signals = any(
            line.lstrip().startswith(("import ", "from ", "class ", "@app.", "@router."))
            for line in snippet.splitlines()
        ) or 'if __name__' in snippet
        if has_py_program_signals:
            languages.append("Python")
            evidence.append(
                EvidenceItem(
                    kind="language",
                    value="Python",
                    confidence="medium",
                    reason=f"Found Python module '{py_files[0].path}' with imports/class/entry signature",
                    file=py_files[0].path,
                )
            )
        else:
            unknowns.append(
                f"Single Python file '{py_files[0].path}' found without requirements.txt or pyproject.toml; insufficient evidence for stack classification."
            )

    return languages, evidence, unknowns


def detect_java(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect Java from Maven/Gradle manifests or multiple .java files."""
    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    valid_java_manifests = [m for m in manifests if m.ecosystem == "java" and m.error is None]
    java_files = [f for f in scan.files if f.extension == ".java"]

    if valid_java_manifests:
        languages.append("Java")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="Java",
                confidence="high",
                reason=f"Found Java build manifest '{valid_java_manifests[0].rel_path}' and {len(java_files)} .java file(s)",
                file=valid_java_manifests[0].rel_path,
            )
        )
    elif len(java_files) >= 2:
        languages.append("Java")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="Java",
                confidence="medium",
                reason=f"Found {len(java_files)} .java source files without pom.xml or build.gradle",
                file=java_files[0].path,
            )
        )
    elif len(java_files) == 1:
        snippet = ""
        try:
            snippet = (Path(scan.root_path) / java_files[0].path).read_bytes()[:4096].decode("utf-8", errors="ignore")
        except OSError:
            snippet = ""
        if "public static void main" in snippet or "class " in snippet:
            languages.append("Java")
            evidence.append(
                EvidenceItem(
                    kind="language",
                    value="Java",
                    confidence="medium",
                    reason=f"Found Java source file '{java_files[0].path}' with class/main signature",
                    file=java_files[0].path,
                )
            )
        else:
            unknowns.append(
                f"Single Java file '{java_files[0].path}' found without pom.xml or build.gradle; insufficient evidence."
            )

    return languages, evidence, unknowns


def detect_html_and_css(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect HTML and CSS when backed by project manifests, markup, or multiple web files."""
    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    valid_node_manifests = [m for m in manifests if m.ecosystem == "node" and m.error is None]
    html_files = [f for f in scan.files if f.extension in {".html", ".htm"}]
    css_files = [f for f in scan.files if f.extension in {".css", ".scss", ".sass", ".less"}]

    has_verified_html_markup = False
    for f in html_files:
        try:
            snippet = (Path(scan.root_path) / f.path).read_bytes()[:4096].decode("utf-8", errors="ignore").lower()
            if "<!doctype html" in snippet or "<html" in snippet or "<body" in snippet or ("<head" in snippet and "</head>" in snippet):
                has_verified_html_markup = True
                break
        except OSError:
            pass

    if html_files and (valid_node_manifests or len(html_files) >= 2 or has_verified_html_markup):
        languages.append("HTML")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="HTML",
                confidence="high" if (valid_node_manifests or has_verified_html_markup) else "medium",
                reason=f"Found {len(html_files)} HTML file(s) in project structure",
                file=html_files[0].path,
            )
        )
    elif len(html_files) == 1:
        unknowns.append(
            f"Single HTML file '{html_files[0].path}' found without manifest or confirmed HTML document markup."
        )

    if css_files and (valid_node_manifests or html_files or len(css_files) >= 2):
        languages.append("CSS")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="CSS",
                confidence="high" if (valid_node_manifests or html_files) else "medium",
                reason=f"Found {len(css_files)} stylesheet file(s) alongside web project files",
                file=css_files[0].path,
            )
        )
    elif len(css_files) == 1:
        unknowns.append(
            f"Single stylesheet '{css_files[0].path}' found without HTML or frontend manifest."
        )

    return languages, evidence, unknowns


def detect_c_and_cpp(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect C and C++ from CMakeLists.txt, Makefile, headers, and source files."""
    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    c_cpp_manifests = [m for m in manifests if m.ecosystem == "c_cpp" and m.error is None]
    c_files = [f for f in scan.files if f.extension == ".c"]
    cpp_files = [f for f in scan.files if f.extension in {".cpp", ".cc", ".cxx", ".hpp", ".hxx"}]
    h_files = [f for f in scan.files if f.extension == ".h"]

    def _has_c_signature(rel_path: str) -> bool:
        try:
            snippet = (Path(scan.root_path) / rel_path).read_bytes()[:4096].decode("utf-8", errors="ignore")
            return "#include" in snippet or "main(" in snippet or "main (" in snippet
        except OSError:
            return False

    has_cpp_manifest = any(
        m.metadata.get("cxx") or any(c in ("g++", "clang++") for c in m.metadata.get("compilers", []))
        for m in c_cpp_manifests
    )
    has_c_manifest = any(
        m.metadata.get("c") or any(c in ("gcc", "clang") for c in m.metadata.get("compilers", []))
        for m in c_cpp_manifests
    )

    if cpp_files and (c_cpp_manifests or len(cpp_files) >= 2 or h_files or _has_c_signature(cpp_files[0].path)):
        languages.append("C++")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="C++",
                confidence="high" if (c_cpp_manifests or len(cpp_files) >= 2) else "medium",
                reason=f"Found {len(cpp_files)} C++ source/header file(s)"
                + (f" and '{c_cpp_manifests[0].rel_path}'" if c_cpp_manifests else ""),
                file=c_cpp_manifests[0].rel_path if c_cpp_manifests else cpp_files[0].path,
            )
        )
    elif has_cpp_manifest:
        languages.append("C++")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="C++",
                confidence="medium",
                reason=f"Found C++ build configuration in '{c_cpp_manifests[0].rel_path}'",
                file=c_cpp_manifests[0].rel_path,
            )
        )

    if c_files and (c_cpp_manifests or len(c_files) >= 2 or h_files or _has_c_signature(c_files[0].path)):
        languages.append("C")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="C",
                confidence="high" if (c_cpp_manifests or len(c_files) >= 2 or h_files) else "medium",
                reason=f"Found {len(c_files)} C source file(s)"
                + (f" and {len(h_files)} header(s)" if h_files else ""),
                file=c_cpp_manifests[0].rel_path if c_cpp_manifests else c_files[0].path,
            )
        )
    elif has_c_manifest and not cpp_files:
        languages.append("C")
        evidence.append(
            EvidenceItem(
                kind="language",
                value="C",
                confidence="medium",
                reason=f"Found C build configuration in '{c_cpp_manifests[0].rel_path}'",
                file=c_cpp_manifests[0].rel_path,
            )
        )

    return languages, evidence, unknowns


def detect_additional_languages(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Detect Go, Rust, C#, PHP, Ruby, Kotlin, and Jupyter/Colab notebooks."""
    import json

    languages: list[str] = []
    evidence: list[EvidenceItem] = []
    unknowns: list[str] = []

    def _add(lang: str, conf: str, reason: str, file_path: str | None) -> None:
        if lang not in languages:
            languages.append(lang)
            evidence.append(EvidenceItem(kind="language", value=lang, confidence=conf, reason=reason, file=file_path))

    # Go
    go_manifests = [m for m in manifests if m.ecosystem == "go" and m.error is None]
    go_files = [f for f in scan.files if f.extension == ".go"]
    if go_manifests or len(go_files) >= 2 or (len(go_files) == 1 and "package main" in (Path(scan.root_path) / go_files[0].path).read_bytes()[:2048].decode("utf-8", errors="ignore")):
        _add(
            "Go",
            "high" if go_manifests else "medium",
            f"Found go.mod and {len(go_files)} .go file(s)" if go_manifests else f"Found {len(go_files)} Go source file(s)",
            go_manifests[0].rel_path if go_manifests else go_files[0].path,
        )

    # Rust
    rust_manifests = [m for m in manifests if m.ecosystem == "rust" and m.error is None]
    rs_files = [f for f in scan.files if f.extension == ".rs"]
    if rust_manifests or len(rs_files) >= 2 or (len(rs_files) == 1 and "fn main" in (Path(scan.root_path) / rs_files[0].path).read_bytes()[:2048].decode("utf-8", errors="ignore")):
        _add(
            "Rust",
            "high" if rust_manifests else "medium",
            f"Found Cargo.toml and {len(rs_files)} .rs file(s)" if rust_manifests else f"Found {len(rs_files)} Rust source file(s)",
            rust_manifests[0].rel_path if rust_manifests else rs_files[0].path,
        )

    # C# / .NET
    dotnet_manifests = [m for m in manifests if m.ecosystem == "dotnet" and m.error is None]
    cs_files = [f for f in scan.files if f.extension == ".cs"]
    if dotnet_manifests or len(cs_files) >= 2:
        _add(
            "C#",
            "high" if dotnet_manifests else "medium",
            f"Found .csproj and {len(cs_files)} .cs file(s)" if dotnet_manifests else f"Found {len(cs_files)} C# source file(s)",
            dotnet_manifests[0].rel_path if dotnet_manifests else cs_files[0].path,
        )

    # PHP
    php_manifests = [m for m in manifests if m.ecosystem == "php" and m.error is None]
    php_files = [f for f in scan.files if f.extension == ".php"]
    if php_manifests or len(php_files) >= 2 or (len(php_files) == 1 and "<?php" in (Path(scan.root_path) / php_files[0].path).read_bytes()[:1024].decode("utf-8", errors="ignore").lower()):
        _add(
            "PHP",
            "high" if php_manifests else "medium",
            f"Found composer.json and {len(php_files)} .php file(s)" if php_manifests else f"Found {len(php_files)} PHP file(s)",
            php_manifests[0].rel_path if php_manifests else php_files[0].path,
        )

    # Ruby
    ruby_manifests = [m for m in manifests if m.ecosystem == "ruby" and m.error is None]
    rb_files = [f for f in scan.files if f.extension == ".rb"]
    if ruby_manifests or len(rb_files) >= 2:
        _add(
            "Ruby",
            "high" if ruby_manifests else "medium",
            f"Found Gemfile and {len(rb_files)} .rb file(s)" if ruby_manifests else f"Found {len(rb_files)} Ruby file(s)",
            ruby_manifests[0].rel_path if ruby_manifests else rb_files[0].path,
        )

    # Kotlin
    kt_files = [f for f in scan.files if f.extension in {".kt", ".kts"}]
    java_manifests = [m for m in manifests if m.ecosystem == "java" and m.error is None]
    if kt_files and (java_manifests or len(kt_files) >= 2):
        _add(
            "Kotlin",
            "high" if java_manifests else "medium",
            f"Found {len(kt_files)} Kotlin source/script file(s)",
            kt_files[0].path,
        )

    # Dart / Flutter
    dart_files = [f for f in scan.files if f.extension == ".dart"]
    has_pubspec = any(f.path.rsplit("/", 1)[-1].lower() == "pubspec.yaml" for f in scan.files)
    if dart_files and (has_pubspec or len(dart_files) >= 2):
        _add(
            "Dart",
            "high" if has_pubspec else "medium",
            f"Found {len(dart_files)} Dart file(s)" + (" and pubspec.yaml" if has_pubspec else ""),
            dart_files[0].path,
        )

    # Swift
    swift_files = [f for f in scan.files if f.extension == ".swift"]
    has_pkg_swift = any(f.path.rsplit("/", 1)[-1].lower() == "package.swift" for f in scan.files)
    if swift_files and (has_pkg_swift or len(swift_files) >= 2):
        _add(
            "Swift",
            "high" if has_pkg_swift else "medium",
            f"Found {len(swift_files)} Swift file(s)",
            swift_files[0].path,
        )

    # Scala
    scala_files = [f for f in scan.files if f.extension == ".scala"]
    if len(scala_files) >= 2 or (scala_files and any(f.path.rsplit("/", 1)[-1].lower() == "build.sbt" for f in scan.files)):
        _add("Scala", "medium", f"Found {len(scala_files)} Scala source file(s)", scala_files[0].path)

    # Shell / SQL when multiple files exist
    sh_files = [f for f in scan.files if f.extension in {".sh", ".bash", ".ps1"}]
    if len(sh_files) >= 2:
        _add("Shell", "medium", f"Found {len(sh_files)} shell script file(s)", sh_files[0].path)
    sql_files = [f for f in scan.files if f.extension == ".sql"]
    if len(sql_files) >= 2:
        _add("SQL", "medium", f"Found {len(sql_files)} SQL schema/query file(s)", sql_files[0].path)

    # Jupyter / Google Colab Notebooks (.ipynb)
    ipynb_files = [f for f in scan.files if f.extension == ".ipynb"]
    for nb in ipynb_files:
        try:
            nb_data = json.loads((Path(scan.root_path) / nb.path).read_text(encoding="utf-8", errors="ignore"))
            if isinstance(nb_data, dict) and "nbformat" in nb_data:
                _add(
                    "Python",
                    "high",
                    f"Found Jupyter/Colab notebook '{nb.path}'",
                    nb.path,
                )
                break
        except (OSError, json.JSONDecodeError):
            continue

    return languages, evidence, unknowns


def detect_languages(
    scan: ScanResult,
    manifests: list[ParsedManifest],
) -> tuple[list[str], list[EvidenceItem], list[str]]:
    """Run all modular language detectors and aggregate deduplicated results."""
    all_langs: list[str] = []
    all_evidence: list[EvidenceItem] = []
    all_unknowns: list[str] = []

    for detector in (
        detect_typescript_or_javascript,
        detect_python,
        detect_java,
        detect_html_and_css,
        detect_c_and_cpp,
        detect_additional_languages,
    ):
        langs, ev, unks = detector(scan, manifests)
        for lang in langs:
            if lang not in all_langs:
                all_langs.append(lang)
        all_evidence.extend(ev)
        all_unknowns.extend(unks)

    return all_langs, all_evidence, all_unknowns
