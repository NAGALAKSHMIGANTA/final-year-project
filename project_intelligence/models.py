"""Structured data models for scanning and technology detection."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ScannedFile:
    """Metadata for a single file discovered during scanning."""

    path: str
    extension: str
    size_bytes: int
    category: str
    is_binary: bool = False
    skipped_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ScanResult:
    """Complete output of scanning a project directory."""

    root_path: str
    files: list[ScannedFile] = field(default_factory=list)
    skipped_files: list[ScannedFile] = field(default_factory=list)
    ignored_dirs_encountered: list[str] = field(default_factory=list)
    total_files_scanned: int = 0
    total_size_bytes: int = 0
    truncated: bool = False
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_path": self.root_path,
            "files": [f.to_dict() for f in self.files],
            "skipped_files": [f.to_dict() for f in self.skipped_files],
            "ignored_dirs_encountered": list(self.ignored_dirs_encountered),
            "total_files_scanned": self.total_files_scanned,
            "total_size_bytes": self.total_size_bytes,
            "truncated": self.truncated,
            "warnings": list(self.warnings),
        }


@dataclass
class DependencyInfo:
    """A single declared package/library dependency parsed from a manifest."""

    name: str
    version: str | None
    ecosystem: str
    manifest: str
    scope: str = "runtime"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceItem:
    """Audit trail explaining why a language, framework, or structure was inferred."""

    kind: str
    value: str
    confidence: str
    reason: str
    file: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EntryPoint:
    """Candidate application entry point or key configuration file."""

    path: str
    role: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SuggestedCommand:
    """Build or start command inferred from configuration, always marked unverified."""

    command: str
    working_dir: str
    reason: str
    source_file: str
    verified: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DetectionResult:
    """Stable technology detection output aligned with Section 10 API contract."""

    project_id: str | None
    project_type: str
    languages: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    package_managers: list[str] = field(default_factory=list)
    dependencies: list[DependencyInfo] = field(default_factory=list)
    entry_points: list[EntryPoint] = field(default_factory=list)
    build_commands: list[SuggestedCommand] = field(default_factory=list)
    start_commands: list[SuggestedCommand] = field(default_factory=list)
    evidence: list[EvidenceItem] = field(default_factory=list)
    unknowns: list[str] = field(default_factory=list)
    structure: dict[str, Any] = field(default_factory=dict)
    scan_summary: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "project_type": self.project_type,
            "languages": list(self.languages),
            "frameworks": list(self.frameworks),
            "package_managers": list(self.package_managers),
            "dependencies": [d.to_dict() for d in self.dependencies],
            "entry_points": [e.to_dict() for e in self.entry_points],
            "build_commands": [c.to_dict() for c in self.build_commands],
            "start_commands": [c.to_dict() for c in self.start_commands],
            "evidence": [ev.to_dict() for ev in self.evidence],
            "unknowns": list(self.unknowns),
            "structure": dict(self.structure),
            "scan_summary": dict(self.scan_summary),
            "warnings": list(self.warnings),
        }
