"""Safe manifest parsers for supported project ecosystems (N3 / N4).

No manifest parser executes code or runs package managers. Malformed manifests
record a warning/error instead of crashing the detection service.
"""

from __future__ import annotations

import json
import re
import tomllib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import DependencyInfo

_REQ_LINE_RE = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(?:([=<>!~]{1,3}\s*[^;#\s]+(?:\s*,\s*[=<>!~]{1,3}\s*[^;#\s]+)*))?"
)
_GRADLE_PLUGIN_RE = re.compile(r"""id\s*\(?\s*['"]([^'"]+)['"]\s*\)?""")
_GRADLE_DEP_RE = re.compile(
    r"""\b(implementation|api|compileOnly|runtimeOnly|testImplementation|annotationProcessor)\s*\(?\s*['"]([^:'"]+):([^:'"]+)(?::([^'"]+))?['"]\s*\)?"""
)
_CMAKE_PROJECT_RE = re.compile(r"""project\s*\(\s*([A-Za-z0-9_.-]+)""", re.IGNORECASE)
_CMAKE_FIND_PKG_RE = re.compile(r"""find_package\s*\(\s*([A-Za-z0-9_+-]+)""", re.IGNORECASE)
_CMAKE_EXE_RE = re.compile(r"""add_executable\s*\(\s*([A-Za-z0-9_.-]+)""", re.IGNORECASE)
_GO_MOD_RE = re.compile(r"""^\s*module\s+(\S+)""", re.MULTILINE)
_GO_VER_RE = re.compile(r"""^\s*go\s+(\d+\.\d+(?:\.\d+)?)""", re.MULTILINE)
_GO_REQ_LINE_RE = re.compile(r"""^\s*([^\s/]+(?:/[^\s]+)+)\s+(v[^\s]+)""")
_GEM_RE = re.compile(r"""^\s*gem\s+['"]([A-Za-z0-9_.-]+)['"](?:\s*,\s*['"]([^'"]+)['"])?""", re.MULTILINE)
_MAKE_TARGET_RE = re.compile(r"""^([A-Za-z0-9_.-]+)\s*:""", re.MULTILINE)
_SETUP_INSTALL_REQ_RE = re.compile(r"""install_requires\s*=\s*\[(.*?)\]""", re.DOTALL)
_QUOTED_STR_RE = re.compile(r"""['"]([^'"]+)['"]""")
_PIPFILE_PKG_RE = re.compile(r"""^\s*([A-Za-z0-9_.-]+)\s*=\s*(.+)""")


@dataclass
class ParsedManifest:
    """Normalized output from parsing a single configuration/manifest file."""

    rel_path: str
    manifest_type: str
    ecosystem: str
    dependencies: list[DependencyInfo] = field(default_factory=list)
    scripts: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


def _split_pep508(spec: str, manifest_rel: str, scope: str = "runtime") -> DependencyInfo | None:
    cleaned = spec.split(";", 1)[0].strip()
    if not cleaned:
        return None
    match = _REQ_LINE_RE.match(cleaned)
    if not match:
        return None
    name = match.group(1)
    version = match.group(2).replace(" ", "") if match.group(2) else None
    return DependencyInfo(
        name=name,
        version=version,
        ecosystem="python",
        manifest=manifest_rel,
        scope=scope,
    )


def parse_package_json(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Node.js package.json file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="package.json", ecosystem="node")
    try:
        raw_text = file_path.read_text(encoding="utf-8-sig")
        data = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        manifest.error = f"Malformed or unreadable package.json at '{rel_path}': {exc}"
        return manifest

    if not isinstance(data, dict):
        manifest.error = f"Invalid package.json root type at '{rel_path}': expected object."
        return manifest

    scripts = data.get("scripts")
    if isinstance(scripts, dict):
        manifest.scripts = {
            str(k): str(v) for k, v in scripts.items() if isinstance(k, str) and isinstance(v, str)
        }

    for section, scope in (("dependencies", "runtime"), ("devDependencies", "dev"), ("peerDependencies", "peer")):
        block = data.get(section)
        if isinstance(block, dict):
            for pkg_name, pkg_ver in sorted(block.items()):
                if isinstance(pkg_name, str):
                    manifest.dependencies.append(
                        DependencyInfo(
                            name=pkg_name,
                            version=str(pkg_ver) if pkg_ver is not None else None,
                            ecosystem="node",
                            manifest=rel_path,
                            scope=scope,
                        )
                    )

    if isinstance(data.get("name"), str):
        manifest.metadata["name"] = data["name"]
    if isinstance(data.get("main"), str):
        manifest.metadata["main"] = data["main"]
    if isinstance(data.get("engines"), dict):
        manifest.metadata["engines"] = {
            str(k): str(v) for k, v in data["engines"].items() if isinstance(k, str)
        }
    return manifest


def parse_requirements_txt(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Python requirements.txt file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="requirements.txt", ecosystem="python")
    try:
        lines = file_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        manifest.error = f"Unreadable requirements file at '{rel_path}': {exc}"
        return manifest

    for line in lines:
        stripped = line.split("#", 1)[0].strip()
        if not stripped or stripped.startswith(("-", "--")):
            continue
        dep = _split_pep508(stripped, rel_path)
        if dep is not None:
            manifest.dependencies.append(dep)
    return manifest


def parse_pyproject_toml(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Python pyproject.toml file using stdlib tomllib."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="pyproject.toml", ecosystem="python")
    try:
        data = tomllib.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        manifest.error = f"Malformed or unreadable pyproject.toml at '{rel_path}': {exc}"
        return manifest

    project_tbl = data.get("project")
    if isinstance(project_tbl, dict):
        if isinstance(project_tbl.get("name"), str):
            manifest.metadata["name"] = project_tbl["name"]
        deps = project_tbl.get("dependencies")
        if isinstance(deps, list):
            for spec in deps:
                if isinstance(spec, str):
                    dep = _split_pep508(spec, rel_path, scope="runtime")
                    if dep:
                        manifest.dependencies.append(dep)

        opt_deps = project_tbl.get("optional-dependencies")
        if isinstance(opt_deps, dict):
            for group_name, group_list in sorted(opt_deps.items()):
                if isinstance(group_list, list):
                    for spec in group_list:
                        if isinstance(spec, str):
                            dep = _split_pep508(spec, rel_path, scope=f"optional:{group_name}")
                            if dep:
                                manifest.dependencies.append(dep)

        scripts = project_tbl.get("scripts")
        if isinstance(scripts, dict):
            manifest.scripts = {str(k): str(v) for k, v in scripts.items() if isinstance(v, str)}

    poetry_tbl = data.get("tool", {}).get("poetry") if isinstance(data.get("tool"), dict) else None
    if isinstance(poetry_tbl, dict):
        manifest.metadata["poetry"] = True
        p_deps = poetry_tbl.get("dependencies")
        if isinstance(p_deps, dict):
            for name, ver in sorted(p_deps.items()):
                if name.lower() == "python":
                    continue
                ver_str = ver.get("version") if isinstance(ver, dict) else (str(ver) if ver is not None else None)
                manifest.dependencies.append(
                    DependencyInfo(
                        name=name,
                        version=ver_str,
                        ecosystem="python",
                        manifest=rel_path,
                        scope="runtime",
                    )
                )
    return manifest


def _xml_local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _xml_child_text(element: ET.Element, child_name: str) -> str | None:
    for child in element:
        if _xml_local_tag(child.tag) == child_name and child.text:
            return child.text.strip()
    return None


def parse_pom_xml(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Maven pom.xml file without external network or DTD evaluation."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="pom.xml", ecosystem="java")
    try:
        root = ET.fromstring(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ET.ParseError) as exc:
        manifest.error = f"Malformed or unreadable pom.xml at '{rel_path}': {exc}"
        return manifest

    if _xml_local_tag(root.tag) != "project":
        manifest.error = f"Invalid pom.xml root tag '{root.tag}' at '{rel_path}'."
        return manifest

    artifact_id = _xml_child_text(root, "artifactId")
    if artifact_id:
        manifest.metadata["artifactId"] = artifact_id

    for child in root:
        tag = _xml_local_tag(child.tag)
        if tag == "parent":
            parent_group = _xml_child_text(child, "groupId")
            parent_artifact = _xml_child_text(child, "artifactId")
            parent_version = _xml_child_text(child, "version")
            manifest.metadata["parent"] = {
                "groupId": parent_group,
                "artifactId": parent_artifact,
                "version": parent_version,
            }
        elif tag == "properties":
            props = {
                _xml_local_tag(prop.tag): (prop.text.strip() if prop.text else "")
                for prop in child
            }
            manifest.metadata["properties"] = props
        elif tag == "dependencies":
            for dep_el in child:
                if _xml_local_tag(dep_el.tag) != "dependency":
                    continue
                g_id = _xml_child_text(dep_el, "groupId") or ""
                a_id = _xml_child_text(dep_el, "artifactId") or ""
                ver = _xml_child_text(dep_el, "version")
                scope = _xml_child_text(dep_el, "scope") or "compile"
                if a_id:
                    full_name = f"{g_id}:{a_id}" if g_id else a_id
                    manifest.dependencies.append(
                        DependencyInfo(
                            name=full_name,
                            version=ver,
                            ecosystem="java",
                            manifest=rel_path,
                            scope=scope,
                        )
                    )
    return manifest


def parse_build_gradle(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse build.gradle / build.gradle.kts via static text patterns."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type=Path(rel_path).name, ecosystem="java")
    try:
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, UnicodeDecodeError) as exc:
        manifest.error = f"Unreadable Gradle build file at '{rel_path}': {exc}"
        return manifest

    plugins = _GRADLE_PLUGIN_RE.findall(text)
    if plugins:
        manifest.metadata["plugins"] = plugins

    for match in _GRADLE_DEP_RE.finditer(text):
        scope_kw, group_id, artifact_id, version = match.groups()
        scope = "test" if "test" in scope_kw.lower() else "runtime"
        manifest.dependencies.append(
            DependencyInfo(
                name=f"{group_id}:{artifact_id}",
                version=version,
                ecosystem="java",
                manifest=rel_path,
                scope=scope,
            )
        )
    return manifest


def parse_cmake_lists(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a CMakeLists.txt file for C/C++ project metadata."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="CMakeLists.txt", ecosystem="c_cpp")
    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        manifest.error = f"Unreadable CMakeLists.txt at '{rel_path}': {exc}"
        return manifest

    proj_match = _CMAKE_PROJECT_RE.search(text)
    if proj_match:
        manifest.metadata["name"] = proj_match.group(1)

    executables = _CMAKE_EXE_RE.findall(text)
    if executables:
        manifest.metadata["executables"] = executables

    upper_text = text.upper()
    if "CXX" in upper_text or "CMAKE_CXX_STANDARD" in upper_text:
        manifest.metadata["cxx"] = True
    if "LANGUAGES C" in upper_text or "CMAKE_C_STANDARD" in upper_text:
        manifest.metadata["c"] = True

    for pkg in _CMAKE_FIND_PKG_RE.findall(text):
        manifest.dependencies.append(
            DependencyInfo(
                name=pkg,
                version=None,
                ecosystem="c_cpp",
                manifest=rel_path,
                scope="runtime",
            )
        )
    return manifest


def parse_makefile(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse Makefile targets and compiler hints."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="Makefile", ecosystem="c_cpp")
    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        manifest.error = f"Unreadable Makefile at '{rel_path}': {exc}"
        return manifest

    targets = [t for t in _MAKE_TARGET_RE.findall(text) if not t.startswith(".")]
    if targets:
        manifest.metadata["targets"] = targets
    lower = text.lower()
    compilers = [c for c in ("g++", "clang++", "gcc", "clang", "javac", "go", "cargo", "python") if c in lower]
    if compilers:
        manifest.metadata["compilers"] = compilers
    return manifest


def parse_cargo_toml(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Rust Cargo.toml file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="Cargo.toml", ecosystem="rust")
    try:
        data = tomllib.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        manifest.error = f"Malformed or unreadable Cargo.toml at '{rel_path}': {exc}"
        return manifest

    pkg = data.get("package")
    if isinstance(pkg, dict) and isinstance(pkg.get("name"), str):
        manifest.metadata["name"] = pkg["name"]

    for section, scope in (("dependencies", "runtime"), ("dev-dependencies", "dev")):
        block = data.get(section)
        if isinstance(block, dict):
            for dep_name, ver in sorted(block.items()):
                ver_str = ver.get("version") if isinstance(ver, dict) else (str(ver) if ver is not None else None)
                manifest.dependencies.append(
                    DependencyInfo(
                        name=str(dep_name),
                        version=ver_str,
                        ecosystem="rust",
                        manifest=rel_path,
                        scope=scope,
                    )
                )
    return manifest


def parse_go_mod(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Go go.mod file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="go.mod", ecosystem="go")
    try:
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, UnicodeDecodeError) as exc:
        manifest.error = f"Unreadable go.mod at '{rel_path}': {exc}"
        return manifest

    mod_match = _GO_MOD_RE.search(text)
    if mod_match:
        manifest.metadata["module"] = mod_match.group(1)
    ver_match = _GO_VER_RE.search(text)
    if ver_match:
        manifest.metadata["go_version"] = ver_match.group(1)

    in_require_block = False
    for line in text.splitlines():
        stripped = line.split("//", 1)[0].strip()
        if not stripped:
            continue
        if stripped.startswith("require ("):
            in_require_block = True
            continue
        if in_require_block and stripped == ")":
            in_require_block = False
            continue
        target_line = stripped[len("require "):].strip() if stripped.startswith("require ") else (stripped if in_require_block else "")
        if target_line:
            req_match = _GO_REQ_LINE_RE.match(target_line)
            if req_match:
                manifest.dependencies.append(
                    DependencyInfo(
                        name=req_match.group(1),
                        version=req_match.group(2),
                        ecosystem="go",
                        manifest=rel_path,
                        scope="runtime",
                    )
                )
    return manifest


def parse_composer_json(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a PHP composer.json file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="composer.json", ecosystem="php")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        manifest.error = f"Malformed or unreadable composer.json at '{rel_path}': {exc}"
        return manifest
    if not isinstance(data, dict):
        manifest.error = f"Invalid composer.json root type at '{rel_path}': expected object."
        return manifest
    for section, scope in (("require", "runtime"), ("require-dev", "dev")):
        block = data.get(section)
        if isinstance(block, dict):
            for pkg, ver in sorted(block.items()):
                if str(pkg).lower() == "php":
                    continue
                manifest.dependencies.append(
                    DependencyInfo(
                        name=str(pkg),
                        version=str(ver) if ver is not None else None,
                        ecosystem="php",
                        manifest=rel_path,
                        scope=scope,
                    )
                )
    return manifest


def parse_gemfile(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Ruby Gemfile."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="Gemfile", ecosystem="ruby")
    try:
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except (OSError, UnicodeDecodeError) as exc:
        manifest.error = f"Unreadable Gemfile at '{rel_path}': {exc}"
        return manifest
    for name, ver in _GEM_RE.findall(text):
        manifest.dependencies.append(
            DependencyInfo(
                name=name,
                version=ver or None,
                ecosystem="ruby",
                manifest=rel_path,
                scope="runtime",
            )
        )
    return manifest


def parse_csproj(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a .NET *.csproj XML file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type=Path(rel_path).name, ecosystem="dotnet")
    try:
        root = ET.fromstring(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, ET.ParseError) as exc:
        manifest.error = f"Malformed or unreadable .csproj at '{rel_path}': {exc}"
        return manifest

    sdk = root.attrib.get("Sdk")
    if sdk:
        manifest.metadata["sdk"] = sdk
    for elem in root.iter():
        tag = _xml_local_tag(elem.tag)
        if tag == "PackageReference":
            inc = elem.attrib.get("Include") or elem.attrib.get("Update")
            ver = elem.attrib.get("Version")
            if inc:
                manifest.dependencies.append(
                    DependencyInfo(
                        name=inc,
                        version=ver,
                        ecosystem="dotnet",
                        manifest=rel_path,
                        scope="runtime",
                    )
                )
    return manifest


def parse_setup_py(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse Python setup.py statically without executing it."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="setup.py", ecosystem="python")
    try:
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        manifest.error = f"Unreadable setup.py at '{rel_path}': {exc}"
        return manifest

    req_block = _SETUP_INSTALL_REQ_RE.search(text)
    if req_block:
        for spec in _QUOTED_STR_RE.findall(req_block.group(1)):
            dep = _split_pep508(spec, rel_path, scope="runtime")
            if dep is not None:
                manifest.dependencies.append(dep)
    return manifest


def parse_pipfile(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Python Pipfile."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="Pipfile", ecosystem="python")
    try:
        text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        manifest.error = f"Unreadable Pipfile at '{rel_path}': {exc}"
        return manifest

    section = ""
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip().lower()
            continue
        if section in {"packages", "dev-packages"}:
            m = _PIPFILE_PKG_RE.match(stripped)
            if m:
                pkg = m.group(1)
                raw_ver = m.group(2).strip().strip('"').strip("'")
                ver = None if raw_ver == "*" else raw_ver
                manifest.dependencies.append(
                    DependencyInfo(
                        name=pkg,
                        version=ver,
                        ecosystem="python",
                        manifest=rel_path,
                        scope="dev" if "dev" in section else "runtime",
                    )
                )
    return manifest


def parse_environment_yml(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse a Conda environment.yml file."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type=Path(rel_path).name, ecosystem="python")
    try:
        lines = file_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError as exc:
        manifest.error = f"Unreadable environment file at '{rel_path}': {exc}"
        return manifest

    in_deps = False
    for line in lines:
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        if stripped.startswith("dependencies:"):
            in_deps = True
            continue
        if in_deps and not line.startswith((" ", "\t", "-")):
            in_deps = False
        if in_deps and stripped.startswith("- "):
            item = stripped[2:].strip()
            if item.lower() in {"pip", "pip:"} or item.lower().startswith("python"):
                continue
            dep = _split_pep508(item.replace("=", "=="), rel_path, scope="runtime")
            if dep is not None:
                manifest.dependencies.append(dep)
    return manifest


def parse_pipfile_lock(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse Pipfile.lock JSON dependencies."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="Pipfile.lock", ecosystem="python")
    try:
        data = json.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        manifest.error = f"Malformed or unreadable Pipfile.lock at '{rel_path}': {exc}"
        return manifest
    if not isinstance(data, dict):
        manifest.error = f"Invalid Pipfile.lock root at '{rel_path}'."
        return manifest
    for section, scope in (("default", "runtime"), ("develop", "dev")):
        block = data.get(section)
        if isinstance(block, dict):
            for pkg, meta in sorted(block.items()):
                ver = meta.get("version") if isinstance(meta, dict) else None
                manifest.dependencies.append(
                    DependencyInfo(
                        name=str(pkg),
                        version=str(ver) if ver is not None else None,
                        ecosystem="python",
                        manifest=rel_path,
                        scope=scope,
                    )
                )
    return manifest


def parse_poetry_lock(file_path: Path, rel_path: str) -> ParsedManifest:
    """Safely parse poetry.lock TOML package entries."""
    manifest = ParsedManifest(rel_path=rel_path, manifest_type="poetry.lock", ecosystem="python")
    try:
        data = tomllib.loads(file_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        manifest.error = f"Malformed or unreadable poetry.lock at '{rel_path}': {exc}"
        return manifest
    pkgs = data.get("package")
    if isinstance(pkgs, list):
        for pkg in pkgs:
            if isinstance(pkg, dict) and isinstance(pkg.get("name"), str):
                ver = pkg.get("version")
                cat = str(pkg.get("category") or "main").lower()
                scope = "dev" if cat == "dev" else "runtime"
                manifest.dependencies.append(
                    DependencyInfo(
                        name=pkg["name"],
                        version=str(ver) if ver is not None else None,
                        ecosystem="python",
                        manifest=rel_path,
                        scope=scope,
                    )
                )
    return manifest


def parse_all_manifests(root: Path, rel_paths: list[str]) -> list[ParsedManifest]:
    """Parse all recognized manifest files discovered in the scanned project."""
    parsed: list[ParsedManifest] = []
    for rel_path in rel_paths:
        filename = rel_path.rsplit("/", 1)[-1].lower()
        full_path = root / rel_path
        if filename == "package.json":
            parsed.append(parse_package_json(full_path, rel_path))
        elif filename in {"requirements.txt", "requirements-dev.txt"}:
            parsed.append(parse_requirements_txt(full_path, rel_path))
        elif filename == "pyproject.toml":
            parsed.append(parse_pyproject_toml(full_path, rel_path))
        elif filename == "setup.py":
            parsed.append(parse_setup_py(full_path, rel_path))
        elif filename == "pipfile":
            parsed.append(parse_pipfile(full_path, rel_path))
        elif filename == "pipfile.lock":
            parsed.append(parse_pipfile_lock(full_path, rel_path))
        elif filename == "poetry.lock":
            parsed.append(parse_poetry_lock(full_path, rel_path))
        elif filename in {"environment.yml", "environment.yaml"}:
            parsed.append(parse_environment_yml(full_path, rel_path))
        elif filename == "pom.xml":
            parsed.append(parse_pom_xml(full_path, rel_path))
        elif filename in {"build.gradle", "build.gradle.kts"}:
            parsed.append(parse_build_gradle(full_path, rel_path))
        elif filename == "cmakelists.txt":
            parsed.append(parse_cmake_lists(full_path, rel_path))
        elif filename in {"makefile", "gnumakefile"}:
            parsed.append(parse_makefile(full_path, rel_path))
        elif filename == "cargo.toml":
            parsed.append(parse_cargo_toml(full_path, rel_path))
        elif filename == "go.mod":
            parsed.append(parse_go_mod(full_path, rel_path))
        elif filename == "composer.json":
            parsed.append(parse_composer_json(full_path, rel_path))
        elif filename == "gemfile":
            parsed.append(parse_gemfile(full_path, rel_path))
        elif filename.endswith(".csproj"):
            parsed.append(parse_csproj(full_path, rel_path))
    return parsed
