"""Single API-ready entry point combining scanning, detection, and summary (N5)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .compatibility import analyze_deployment_details, check_deployment_compatibility
from .config import ScanConfig
from .detectors import detect_frameworks_and_package_managers, detect_languages
from .diagnostics import (
    compute_confidence_breakdown,
    compute_language_stats,
    detect_project_errors,
    get_file_language_label,
)
from .models import DetectionResult
from .parsers import parse_all_manifests
from .scanner import prepare_codemind_files, scan_project
from .summary import (
    analyze_entry_points_detailed,
    collect_dependencies,
    detect_entry_points,
    extract_framework_details,
    suggest_commands,
    summarize_structure,
)


def analyze_project(
    project_dir: str | Path,
    project_id: str | None = None,
    config: ScanConfig | None = None,
) -> dict[str, Any]:
    """Scan an extracted project directory and return a stable JSON-serializable detection report."""
    scan = scan_project(project_dir, config=config)
    root = Path(scan.root_path)
    rel_paths = [f.path for f in scan.files]

    manifests = parse_all_manifests(root, rel_paths)
    warnings = list(scan.warnings)
    unknowns: list[str] = []

    for manifest in manifests:
        if manifest.error:
            warnings.append(manifest.error)
            unknowns.append(f"Could not parse manifest '{manifest.rel_path}' cleanly.")

    languages, lang_evidence, lang_unknowns = detect_languages(scan, manifests)
    frameworks, package_managers, fw_evidence = detect_frameworks_and_package_managers(
        scan, manifests
    )
    unknowns.extend(lang_unknowns)

    if not languages:
        unknowns.append("No programming language could be confirmed from the scanned files.")
    if not frameworks and not languages:
        unknowns.append("No supported framework detected from verified project manifests.")

    project_type, structure = summarize_structure(scan, manifests, frameworks)
    dependencies = collect_dependencies(manifests)
    entry_points = detect_entry_points(scan)
    build_commands, start_commands = suggest_commands(
        scan, manifests, package_managers, entry_points
    )

    scan_summary = {
        "total_files_scanned": scan.total_files_scanned,
        "skipped_files_count": len(scan.skipped_files),
        "total_size_bytes": scan.total_size_bytes,
        "ignored_dirs_encountered": scan.ignored_dirs_encountered,
        "truncated": scan.truncated,
    }

    result = DetectionResult(
        project_id=project_id,
        project_type=project_type,
        languages=languages,
        frameworks=frameworks,
        package_managers=package_managers,
        dependencies=dependencies,
        entry_points=entry_points,
        build_commands=build_commands,
        start_commands=start_commands,
        evidence=lang_evidence + fw_evidence,
        unknowns=unknowns,
        structure=structure,
        scan_summary=scan_summary,
        warnings=warnings,
    )
    return result.to_dict()


def analyze_project_detailed(
    project_dir: str | Path,
    project_id: str | None = None,
    config: ScanConfig | None = None,
) -> dict[str, Any]:
    """Run full project analysis returning the stable Section 10 report plus rich diagnostics."""
    scan = scan_project(project_dir, config=config)
    root = Path(scan.root_path)
    rel_paths = [f.path for f in scan.files]

    manifests = parse_all_manifests(root, rel_paths)
    warnings = list(scan.warnings)
    unknowns: list[str] = []

    for manifest in manifests:
        if manifest.error:
            warnings.append(manifest.error)
            unknowns.append(f"Could not parse manifest '{manifest.rel_path}' cleanly.")

    languages, lang_evidence, lang_unknowns = detect_languages(scan, manifests)
    frameworks, package_managers, fw_evidence = detect_frameworks_and_package_managers(
        scan, manifests
    )
    unknowns.extend(lang_unknowns)

    if not languages:
        unknowns.append("No programming language could be confirmed from the scanned files.")
    if not frameworks and not languages:
        unknowns.append("No supported framework detected from verified project manifests.")

    project_type, structure = summarize_structure(scan, manifests, frameworks)
    dependencies = collect_dependencies(manifests)
    entry_points = detect_entry_points(scan)
    build_commands, start_commands = suggest_commands(
        scan, manifests, package_managers, entry_points
    )
    all_evidence = lang_evidence + fw_evidence

    scan_summary = {
        "total_files_scanned": scan.total_files_scanned,
        "skipped_files_count": len(scan.skipped_files),
        "total_size_bytes": scan.total_size_bytes,
        "ignored_dirs_encountered": scan.ignored_dirs_encountered,
        "truncated": scan.truncated,
    }

    report = DetectionResult(
        project_id=project_id,
        project_type=project_type,
        languages=languages,
        frameworks=frameworks,
        package_managers=package_managers,
        dependencies=dependencies,
        entry_points=entry_points,
        build_commands=build_commands,
        start_commands=start_commands,
        evidence=all_evidence,
        unknowns=unknowns,
        structure=structure,
        scan_summary=scan_summary,
        warnings=warnings,
    ).to_dict()

    is_docs_or_assets_only = (
        project_type == "unknown"
        and not languages
        and not frameworks
        and (len(scan.files) > 0 or len(scan.skipped_files) > 0)
        and all(f.category in {"documentation", "asset", "other"} for f in scan.files)
    )

    base_compat = check_deployment_compatibility(report)
    compatibility = analyze_deployment_details(scan, report, manifests, base_compat)
    language_stats = compute_language_stats(scan, languages, all_evidence)
    framework_details = extract_framework_details(manifests, frameworks, all_evidence)
    entry_point_details = analyze_entry_points_detailed(scan, manifests, frameworks, entry_points)
    confidence_breakdown = compute_confidence_breakdown(
        scan=scan,
        manifests=manifests,
        languages=languages,
        frameworks=frameworks,
        entry_points=entry_points,
        build_commands=build_commands,
        start_commands=start_commands,
        compatibility=compatibility,
        evidence=all_evidence,
        is_docs_or_assets_only=is_docs_or_assets_only,
    )
    errors = detect_project_errors(
        scan=scan,
        manifests=manifests,
        languages=languages,
        frameworks=frameworks,
        entry_points=entry_points,
        build_commands=build_commands,
        start_commands=start_commands,
        compatibility=compatibility,
    )

    codemind_items = prepare_codemind_files(target_dir := root, config=config)
    codemind_files = [
        {
            "name": item["path"].rsplit("/", 1)[-1],
            "path": item["path"],
            "language": get_file_language_label(item["path"], item["extension"]),
            "category": item["category"],
            "size_bytes": item["size_bytes"],
            "line_count": item["line_count"],
            "indexing_status": "indexed",
        }
        for item in codemind_items
    ]

    from collections import Counter

    counts = Counter(
        (item.extension or "(no ext)", item.skipped_reason or "skipped")
        for item in scan.skipped_files
    )
    skipped_summary = [
        {"extension": ext, "reason": reason, "count": cnt}
        for (ext, reason), cnt in counts.most_common(12)
    ]

    # Note: keep target_dir variable clean
    del target_dir

    return {
        "report": report,
        "compatibility": compatibility,
        "codemind_files": codemind_files,
        "skipped_summary": skipped_summary,
        "language_stats": language_stats,
        "framework_details": framework_details,
        "entry_point_details": entry_point_details,
        "confidence_breakdown": confidence_breakdown,
        "errors": errors,
        "is_documentation_only": is_docs_or_assets_only,
    }
