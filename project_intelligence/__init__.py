"""Project Intelligence & Technology Detection package (Module 04 — Naga Laxmi)."""

from .analyzer import analyze_project, analyze_project_detailed
from .compatibility import check_deployment_compatibility
from .config import DEFAULT_BINARY_EXTENSIONS, DEFAULT_IGNORED_DIRS, ScanConfig
from .link_importer import ImportedProject, LinkImportError, import_project_from_url, resolve_project_url
from .scanner import prepare_codemind_files, scan_project
from .zip_validator import ZipLimits, ZipValidationError, validate_and_extract_zip, validate_zip_archive

__all__ = [
    "DEFAULT_BINARY_EXTENSIONS",
    "DEFAULT_IGNORED_DIRS",
    "ImportedProject",
    "LinkImportError",
    "ScanConfig",
    "ZipLimits",
    "ZipValidationError",
    "analyze_project",
    "analyze_project_detailed",
    "check_deployment_compatibility",
    "import_project_from_url",
    "prepare_codemind_files",
    "resolve_project_url",
    "scan_project",
    "validate_and_extract_zip",
    "validate_zip_archive",
]
