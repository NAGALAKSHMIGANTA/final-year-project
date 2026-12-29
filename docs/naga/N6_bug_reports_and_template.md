# N6 — Bug Report Template & Sample Defect Record

Every bug reported during testing must include the sample project/input, exact reproduction steps, expected result, and actual result.

## Bug Report Template

```markdown
### Bug ID: BUG-XXX
- **Module**: (e.g., Module 03 Upload / Module 04 Detection / Module 06 Deployment)
- **Severity**: Critical / High / Medium / Low
- **Reporter**: Naga Laxmi
- **Assigned To**: (Laxmi / Leela Prasad / Naga Laxmi)
- **Sample Input / Fixture**: (e.g., `samples/zips/path_traversal.zip` or `samples/projects/java-gradle-spring`)

#### Steps to Reproduce
1. ...
2. ...
3. ...

#### Expected Result
- ...

#### Actual Result
- ...

#### Evidence / Logs / JSON Output
- Paste error traceback, API response, or screenshot path here.

#### Retest Verification
- [ ] Fix verified by Naga Laxmi on (date / commit)
```

## Example Resolved Defect Log (Caught During Unit Testing)

### Bug ID: BUG-001 (Resolved)
- **Module**: Module 04 — Gradle Manifest Parser (`project_intelligence/parsers.py`)
- **Severity**: Medium
- **Reporter**: Naga Laxmi
- **Sample Input**: Single-line Gradle dependency declaration `dependencies { implementation 'org.springframework.boot:spring-boot-starter-web' }`
- **Expected Result**: `parse_build_gradle` extracts `org.springframework.boot:spring-boot-starter-web`.
- **Actual Result**: Regex anchored with `^\s*` missed dependencies declared on the same line as `dependencies {`.
- **Resolution**: Updated `_GRADLE_DEP_RE` to use word-boundary `\b` with `finditer`; verified passing in `test_build_gradle_static_parse`.

### Bug ID: BUG-002 (Resolved)
- **Module**: Module 04 — Snapshot Regression & ZIP Builder (`tests/test_analyzer_regression.py`, `samples/build_test_zips.py`)
- **Severity**: Medium
- **Reporter**: Naga Laxmi
- **Sample Input**: `samples/projects/java-gradle-spring` when IDE/Gradle creates `.gradle/` and `build/` directories
- **Expected Result**: Snapshot regression tests and ZIP fixture generation stay deterministic regardless of IDE cache folders.
- **Actual Result**: `test_expected_snapshots_match_live_analysis` failed on differing `scan_summary.ignored_dirs_encountered`, and `rglob('*')` in `build_test_zips.py` risked packaging `.gradle/`.
- **Resolution**: Normalized `ignored_dirs_encountered` in snapshot comparison and excluded ignored directory names in `zip_project_dir`; verified passing in `test_expected_snapshots_match_live_analysis` and `test_valid_zips_pass_validation_and_extract_safely`.
