# N2 — File Scanner Specification

Implementation: `project_intelligence/scanner.py` and `project_intelligence/config.py`.

## Functional Rules
1. **Input**: Extracted project directory (`str | Path`) and optional `ScanConfig`.
2. **Normalized Paths**: All returned file paths use forward-slash POSIX relative paths (`src/App.tsx`).
3. **Directory Pruning**: Ignored folders (`node_modules`, `.git`, `dist`, `build`, `__pycache__`, `.venv`, `target`, etc.) are pruned during `os.walk(..., topdown=True)` so large dependency trees are never traversed.
4. **Symlink Safety**: `followlinks=False`. Symlinked directories are skipped with a warning; symlinked files pointing outside the project root are skipped with `skipped_reason="unsafe_symlink"`.
5. **Size & Count Limits**:
   - Default `max_file_size_bytes`: `1_048_576` (1 MiB). Oversized files are recorded in `skipped_files` with `skipped_reason="exceeds_max_file_size"` without reading their contents.
   - Default `max_files`: `10_000`. Exceeding sets `truncated=True` and adds a warning.
6. **Binary Protection**:
   - Known binary extensions (`.png`, `.jpg`, `.pdf`, `.zip`, `.jar`, `.pyc`, `.exe`, etc.) are immediately flagged `is_binary=True`.
   - Other files probe only the first `4096` bytes in binary mode (`rb`): null bytes (`\x00`) or non-UTF-8 binary byte distributions mark `is_binary=True` and skip text decoding.
7. **Classification**: Files are tagged as `source`, `configuration`, `documentation`, `test`, `asset`, or `other`.
8. **CodeMind File Preparation (`prepare_codemind_files`)**:
   - Filters out all `is_binary` / skipped files and sensitive files (`.env`, `.env.local`, `.env.production`, `*.pem`, `*.key`, `credentials.json`, etc.) while keeping safe templates like `.env.example`.
   - Returns text content (capped at `max_chars_per_file=50_000`) and `line_count` for Module 05 indexing tests.
