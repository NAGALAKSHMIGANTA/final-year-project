# N5 — Detection Output Schema & Integration Contract

Schema file: `schemas/detection_result.schema.json`
Python entry point: `project_intelligence.analyze_project(project_dir, project_id=None, config=None)`

## Top-Level Fields (Aligned with Section 10)

| Field | Type | Description |
| :--- | :--- | :--- |
| `project_id` | `string \| null` | Platform project identifier passed by backend caller |
| `project_type` | `"frontend" \| "backend" \| "full_stack" \| "unknown"` | High-level project classification |
| `languages` | `string[]` | Confirmed programming languages (`TypeScript`, `JavaScript`, `Python`, `Java`, `HTML`, `CSS`) |
| `frameworks` | `string[]` | Confirmed frameworks (`React`, `Vite`, `Next.js`, `Vue`, `Angular`, `Node.js`, `Express`, `NestJS`, `FastAPI`, `Django`, `Flask`, `Spring Boot`) |
| `package_managers` | `string[]` | Detected package/build managers (`npm`, `yarn`, `pnpm`, `pip`, `Poetry`, `uv`, `Maven`, `Gradle`) |
| `dependencies` | `DependencyInfo[]` | `{name, version, ecosystem, manifest, scope}` |
| `entry_points` | `EntryPoint[]` | `{path, role, reason}` |
| `build_commands` | `SuggestedCommand[]` | `{command, working_dir, reason, source_file, verified}` (`verified` is always `false`) |
| `start_commands` | `SuggestedCommand[]` | `{command, working_dir, reason, source_file, verified}` (`verified` is always `false`) |
| `evidence` | `EvidenceItem[]` | `{kind, value, confidence, reason, file}` |
| `unknowns` | `string[]` | Honest explanations of missing or ambiguous evidence |
| `structure` | `object` | `{frontend_roots, backend_roots, top_level_dirs, directories, folder_tree, file_counts_by_category, manifest_files}` |
| `scan_summary` | `object` | `{total_files_scanned, skipped_files_count, total_size_bytes, ignored_dirs_encountered, truncated}` |
| `warnings` | `string[]` | Non-fatal warnings (e.g. malformed manifests, skipped symlinks, truncation) |

## Safety Guarantees
- Never executes `npm`, `pip`, `mvn`, `gradle`, or any uploaded script during detection.
- All command suggestions are marked `verified: false` until Laxmi's isolated deployment runner (Modules 06–08) executes and verifies them.
