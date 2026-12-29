"""Safe remote project link importer (GitHub, GitLab, Bitbucket, Google Drive/Colab, direct archives/files).

Zero external dependencies (Python stdlib only). Never executes downloaded code.
Applies SSRF host/IP checks, download size limits, traversal-proof archive extraction,
and single-file fallback for raw source URLs.
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .zip_validator import ZipLimits, ZipValidationError, validate_and_extract_zip

_USER_AGENT = "Universal-AI-Platform-Scanner/1.0"
_MAX_DOWNLOAD_BYTES = 50 * 1024 * 1024
_MAX_FILE_COUNT = 5000
_MAX_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
_REQUEST_TIMEOUT_SEC = 25

_DRIVE_FILE_ID_RE = re.compile(r"/file/d/([A-Za-z0-9_-]+)")
_COLAB_DRIVE_RE = re.compile(r"/drive/([A-Za-z0-9_-]+)")
_COLAB_GITHUB_RE = re.compile(r"^/github/([^/]+)/([^/]+)/blob/([^/]+)/(.*)$")
_DRIVE_CONFIRM_RE = re.compile(r'name="confirm"\s+value="([^"]+)"')
_DRIVE_UUID_RE = re.compile(r'name="uuid"\s+value="([^"]+)"')
_DRIVE_ACTION_RE = re.compile(r'action="(https://[^"]+)"')


class LinkImportError(ValueError):
    """Raised when a remote project link cannot be resolved, validated, or imported safely."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


@dataclass(frozen=True)
class ResolvedLink:
    """Normalized candidate download plan for a user-supplied URL."""

    provider: str
    project_name: str
    candidate_urls: tuple[str, ...]
    subpath: str | None = None
    suggested_filename: str | None = None
    is_single_file: bool = False


@dataclass(frozen=True)
class ImportedProject:
    """Result of importing and extracting a remote project into a local directory."""

    analysis_root: Path
    source_url: str
    resolved_url: str
    provider: str
    project_name: str
    extracted_count: int


def _normalize_url(raw_url: str) -> str:
    url = raw_url.strip().strip('"').strip("'")
    if not url:
        raise LinkImportError("empty_url", "Please enter a project URL to analyze.")
    if "://" not in url:
        if url.startswith(("github.com/", "gitlab.com/", "bitbucket.org/", "codeberg.org/", "drive.google.com/", "colab.research.google.com/")):
            url = f"https://{url}"
        else:
            raise LinkImportError("invalid_url", "URL must start with https:// or http://.")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise LinkImportError("disallowed_scheme", f"Only http/https URLs are supported (got '{parsed.scheme}').")
    if not parsed.netloc:
        raise LinkImportError("invalid_url", "URL is missing a valid hostname.")
    return url


_NAT64_PREFIX = ipaddress.IPv6Network("64:ff9b::/96")


def _is_restricted_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Return True if IP is loopback, private, link-local, multicast, or unspecified."""
    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj.ipv4_mapped is not None:
            return _is_restricted_ip(ip_obj.ipv4_mapped)
        if ip_obj in _NAT64_PREFIX:
            embedded_v4 = ipaddress.IPv4Address(int(ip_obj) & 0xFFFFFFFF)
            return _is_restricted_ip(embedded_v4)
        return (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_unspecified
        )
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_unspecified
        or ip_obj.is_reserved
    )


def _check_safe_host(url: str) -> None:
    """Prevent SSRF against loopback, private, link-local, or reserved IP addresses."""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise LinkImportError("invalid_url", "URL is missing a hostname.")
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise LinkImportError("disallowed_host", f"Local host '{host}' is blocked for remote URL imports.")

    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None

    if ip_obj is not None:
        if _is_restricted_ip(ip_obj):
            raise LinkImportError("disallowed_host", f"Private or loopback IP '{host}' is not permitted.")
        return

    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise LinkImportError("dns_resolution_failed", f"Could not resolve hostname '{host}': {exc}") from exc

    for _, _, _, _, sockaddr in infos:
        addr_str = sockaddr[0]
        try:
            resolved_ip = ipaddress.ip_address(addr_str)
        except ValueError:
            continue
        if _is_restricted_ip(resolved_ip):
            raise LinkImportError("disallowed_host", f"Host '{host}' resolved to a restricted network address.")


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        next_req = super().redirect_request(req, fp, code, msg, headers, newurl)
        if next_req is not None:
            _check_safe_host(next_req.full_url)
        return next_req


def resolve_project_url(raw_url: str) -> ResolvedLink:
    """Resolve GitHub, GitLab, Bitbucket, Codeberg, Google Drive/Colab, or direct URLs."""
    url = _normalize_url(raw_url)
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/")
    parts = [p for p in path.split("/") if p]

    # Google Drive & Google Docs
    if host in {"drive.google.com", "docs.google.com"}:
        if host == "docs.google.com" and "/document/d/" in path:
            doc_m = re.search(r"/document/d/([A-Za-z0-9_-]+)", path)
            if doc_m:
                doc_id = doc_m.group(1)
                return ResolvedLink(
                    provider="Google Docs",
                    project_name=f"gdoc-{doc_id[:12]}",
                    candidate_urls=(f"https://docs.google.com/document/d/{urllib.parse.quote(doc_id)}/export?format=txt",),
                    suggested_filename=f"document_{doc_id[:10]}.txt",
                    is_single_file=True,
                )
        if "/drive/folders/" in path:
            raise LinkImportError(
                "google_drive_folder_unsupported",
                "Google Drive folder links require authentication/API keys. Share a zipped (.zip) file link from Google Drive instead.",
            )
        file_id = None
        m = _DRIVE_FILE_ID_RE.search(path)
        if m:
            file_id = m.group(1)
        else:
            qs = urllib.parse.parse_qs(parsed.query)
            if "id" in qs and qs["id"]:
                file_id = qs["id"][0]
        if not file_id:
            raise LinkImportError(
                "invalid_google_drive_url",
                "Could not find a Google Drive file ID in this URL. Use a link like https://drive.google.com/file/d/<FILE_ID>/view.",
            )
        dl_url = f"https://drive.google.com/uc?export=download&id={urllib.parse.quote(file_id)}"
        return ResolvedLink(
            provider="Google Drive",
            project_name=f"gdrive-{file_id[:12]}",
            candidate_urls=(dl_url,),
        )

    # Pastebin
    if host == "pastebin.com" and parts:
        paste_id = parts[-1]
        return ResolvedLink(
            provider="Pastebin",
            project_name=f"paste-{paste_id}",
            candidate_urls=(f"https://pastebin.com/raw/{urllib.parse.quote(paste_id)}",),
            suggested_filename=f"{paste_id}.txt",
            is_single_file=True,
        )

    # Google Colab
    if host == "colab.research.google.com":
        gh_m = _COLAB_GITHUB_RE.match(path)
        if gh_m:
            owner, repo, branch, nb_path = gh_m.groups()
            raw_nb = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{nb_path}"
            repo_zip = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}"
            return ResolvedLink(
                provider="Google Colab (GitHub)",
                project_name=repo,
                candidate_urls=(repo_zip, raw_nb),
                subpath=str(PurePosixPath(nb_path).parent) if "/" in nb_path else None,
            )
        dr_m = _COLAB_DRIVE_RE.search(path)
        if dr_m:
            file_id = dr_m.group(1)
            return ResolvedLink(
                provider="Google Colab (Drive)",
                project_name=f"colab-{file_id[:12]}",
                candidate_urls=(f"https://drive.google.com/uc?export=download&id={urllib.parse.quote(file_id)}",),
                suggested_filename=f"notebook_{file_id[:10]}.ipynb",
                is_single_file=True,
            )

    # GitHub
    if host in {"github.com", "www.github.com"} and len(parts) >= 2:
        owner = parts[0]
        repo = parts[1][:-4] if parts[1].endswith(".git") else parts[1]

        if len(parts) >= 4 and parts[2] == "blob":
            branch = parts[3]
            file_rel = "/".join(parts[4:])
            raw_file_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{file_rel}"
            return ResolvedLink(
                provider="GitHub File",
                project_name=Path(file_rel).stem or repo,
                candidate_urls=(raw_file_url,),
                suggested_filename=Path(file_rel).name or "file.txt",
                is_single_file=True,
            )

        if len(parts) >= 4 and parts[2] == "tree":
            branch = parts[3]
            subpath = "/".join(parts[4:]) if len(parts) > 4 else None
            return ResolvedLink(
                provider="GitHub",
                project_name=repo,
                candidate_urls=(
                    f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{branch}",
                    f"https://codeload.github.com/{owner}/{repo}/zip/{branch}",
                ),
                subpath=subpath,
            )

        if len(parts) >= 3 and parts[2] in {"archive", "releases"}:
            return ResolvedLink(
                provider="GitHub Archive",
                project_name=repo,
                candidate_urls=(url,),
            )

        return ResolvedLink(
            provider="GitHub",
            project_name=repo,
            candidate_urls=(
                f"https://codeload.github.com/{owner}/{repo}/zip/HEAD",
                f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/main",
                f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/master",
            ),
        )

    if host == "raw.githubusercontent.com":
        fname = Path(path).name or "source.txt"
        return ResolvedLink(
            provider="GitHub Raw",
            project_name=Path(fname).stem or "github-raw",
            candidate_urls=(url,),
            suggested_filename=fname,
            is_single_file=True,
        )

    if host == "gist.github.com" and len(parts) >= 2:
        gist_id = parts[1]
        return ResolvedLink(
            provider="GitHub Gist",
            project_name=f"gist-{gist_id[:12]}",
            candidate_urls=(f"https://gist.github.com/{parts[0]}/{gist_id}/archive/HEAD.zip",),
        )

    # GitLab
    if host == "gitlab.com" and len(parts) >= 2:
        if "/-/blob/" in path:
            raw_url = url.replace("/-/blob/", "/-/raw/", 1)
            fname = Path(path).name or "file.txt"
            return ResolvedLink(
                provider="GitLab File",
                project_name=Path(fname).stem or "gitlab-file",
                candidate_urls=(raw_url,),
                suggested_filename=fname,
                is_single_file=True,
            )
        if "/-/tree/" in path:
            repo_part, branch_part = path.split("/-/tree/", 1)
            branch_segs = [s for s in branch_part.split("/") if s]
            branch = branch_segs[0] if branch_segs else "main"
            subpath = "/".join(branch_segs[1:]) if len(branch_segs) > 1 else None
            repo_name = repo_part.rsplit("/", 1)[-1]
            return ResolvedLink(
                provider="GitLab",
                project_name=repo_name,
                candidate_urls=(f"https://gitlab.com{repo_part}/-/archive/{branch}/{repo_name}-{branch}.zip",),
                subpath=subpath,
            )
        repo_path = path[:-4] if path.endswith(".git") else path
        repo_name = repo_path.rsplit("/", 1)[-1]
        return ResolvedLink(
            provider="GitLab",
            project_name=repo_name,
            candidate_urls=(
                f"https://gitlab.com{repo_path}/-/archive/main/{repo_name}-main.zip",
                f"https://gitlab.com{repo_path}/-/archive/master/{repo_name}-master.zip",
            ),
        )

    # Bitbucket
    if host == "bitbucket.org" and len(parts) >= 2:
        owner, repo = parts[0], parts[1][:-4] if parts[1].endswith(".git") else parts[1]
        return ResolvedLink(
            provider="Bitbucket",
            project_name=repo,
            candidate_urls=(
                f"https://bitbucket.org/{owner}/{repo}/get/HEAD.zip",
                f"https://bitbucket.org/{owner}/{repo}/get/main.zip",
                f"https://bitbucket.org/{owner}/{repo}/get/master.zip",
            ),
        )

    # Codeberg
    if host == "codeberg.org" and len(parts) >= 2:
        owner, repo = parts[0], parts[1][:-4] if parts[1].endswith(".git") else parts[1]
        return ResolvedLink(
            provider="Codeberg",
            project_name=repo,
            candidate_urls=(
                f"https://codeberg.org/{owner}/{repo}/archive/main.zip",
                f"https://codeberg.org/{owner}/{repo}/archive/master.zip",
            ),
        )

    # Generic direct URL (archive or source file)
    fname = Path(path).name or "download"
    stem = Path(fname).stem or host
    return ResolvedLink(
        provider="Direct URL",
        project_name=stem,
        candidate_urls=(url,),
        suggested_filename=fname if "." in fname else None,
    )


def _download_bytes(url: str, max_bytes: int = _MAX_DOWNLOAD_BYTES) -> tuple[bytes, str, str, str]:
    """Download URL safely with SSRF checks, redirect validation, and byte cap."""
    _check_safe_host(url)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    try:
        with opener.open(req, timeout=_REQUEST_TIMEOUT_SEC) as resp:
            final_url = resp.geturl()
            _check_safe_host(final_url)
            ctype = (resp.headers.get("Content-Type") or "").lower()
            cdisp = resp.headers.get("Content-Disposition") or ""
            clen = resp.headers.get("Content-Length")
            if clen and clen.isdigit() and int(clen) > max_bytes:
                raise LinkImportError(
                    "remote_file_too_large",
                    f"Remote file is {int(clen)} bytes, exceeding max allowed {max_bytes} bytes.",
                )

            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = resp.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise LinkImportError(
                        "remote_file_too_large",
                        f"Remote download exceeded max allowed size ({max_bytes} bytes).",
                    )
                chunks.append(chunk)
            return b"".join(chunks), ctype, cdisp, final_url
    except urllib.error.HTTPError as exc:
        raise LinkImportError("http_error", f"HTTP {exc.code} fetching {url}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise LinkImportError("network_error", f"Failed to fetch {url}: {exc.reason}") from exc


def _extract_filename_from_cd(content_disposition: str) -> str | None:
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";\r\n]+)"?', content_disposition, re.IGNORECASE)
    if not m:
        return None
    return Path(m.group(1).strip()).name or None


def _maybe_follow_gdrive_confirm(payload: bytes, ctype: str, initial_url: str) -> tuple[bytes, str, str, str] | None:
    """Handle Google Drive's large-file virus scan confirmation HTML page when returned."""
    if "text/html" not in ctype:
        return None
    html = payload[:64 * 1024].decode("utf-8", errors="ignore")
    if "drive.google.com" not in initial_url and "drive.usercontent.google.com" not in html:
        return None
    action_m = _DRIVE_ACTION_RE.search(html)
    confirm_m = _DRIVE_CONFIRM_RE.search(html)
    uuid_m = _DRIVE_UUID_RE.search(html)
    if action_m and confirm_m:
        qs_parts = [f"confirm={urllib.parse.quote(confirm_m.group(1))}"]
        id_m = re.search(r'name="id"\s+value="([^"]+)"', html)
        if id_m:
            qs_parts.append(f"id={urllib.parse.quote(id_m.group(1))}")
        if uuid_m:
            qs_parts.append(f"uuid={urllib.parse.quote(uuid_m.group(1))}")
        export_m = re.search(r'name="export"\s+value="([^"]+)"', html)
        if export_m:
            qs_parts.append(f"export={urllib.parse.quote(export_m.group(1))}")
        confirm_url = f"{action_m.group(1)}?{'&'.join(qs_parts)}"
        return _download_bytes(confirm_url)
    return None


def _safe_extract_tar_gz(archive_path: Path, dest_dir: Path) -> int:
    """Safely validate and extract a .tar.gz/.tgz archive without traversal or symlinks."""
    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted = 0
    total_bytes = 0

    try:
        with tarfile.open(archive_path, "r:gz") as tf:
            members = tf.getmembers()
            for member in members:
                if member.issym() or member.islnk() or member.ischr() or member.isblk() or member.isfifo():
                    raise LinkImportError("unsafe_tar_entry", f"Unsafe link/device entry in tar archive: '{member.name}'.")
                if not member.isfile():
                    continue
                raw_name = member.name.replace("\\", "/")
                while raw_name.startswith("./"):
                    raw_name = raw_name[2:]
                if not raw_name:
                    continue
                if raw_name.startswith("/") or (len(raw_name) >= 2 and raw_name[1] == ":"):
                    raise LinkImportError("absolute_entry_path", f"Unsafe absolute path in tar archive: '{member.name}'.")
                posix = PurePosixPath(raw_name)
                if ".." in posix.parts:
                    raise LinkImportError("path_traversal", f"Unsafe traversal path in tar archive: '{member.name}'.")
                extracted += 1
                if extracted > _MAX_FILE_COUNT:
                    raise LinkImportError("excessive_file_count", f"Archive exceeds max file count ({_MAX_FILE_COUNT}).")
                total_bytes += member.size
                if total_bytes > _MAX_UNCOMPRESSED_BYTES:
                    raise LinkImportError("uncompressed_too_large", "Tar archive uncompressed size exceeds limit.")

                target = (dest_root / posix).resolve()
                try:
                    target.relative_to(dest_root)
                except ValueError as exc:
                    raise LinkImportError("path_traversal", f"Target escaped extraction root: '{member.name}'.") from exc

                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is None:
                    continue
                with src, target.open("wb") as dst:
                    dst.write(src.read())
    except tarfile.TarError as exc:
        raise LinkImportError("corrupted_archive", f"Invalid or corrupted .tar.gz archive: {exc}") from exc

    if extracted == 0:
        raise LinkImportError("empty_archive", "Downloaded tar.gz archive contains no files.")
    return extracted


_NON_WRAPPER_DIRS = frozenset({"src", "app", "lib", "pkg", "cmd", "include", "backend", "frontend", "tests", "test", "docs"})


def unwrap_single_root(extract_dir: Path, subpath: str | None = None) -> Path:
    """Unwrap a single top-level archive folder (e.g. repo-main/) and optionally enter subpath."""
    current = extract_dir
    for _ in range(2):
        top_entries = [p for p in current.iterdir() if p.name != "__MACOSX"]
        if (
            len(top_entries) == 1
            and top_entries[0].is_dir()
            and top_entries[0].name.lower() not in _NON_WRAPPER_DIRS
        ):
            current = top_entries[0]
        else:
            break

    if subpath:
        candidate = (current / subpath).resolve()
        try:
            candidate.relative_to(current.resolve())
        except ValueError:
            return current
        if candidate.is_dir():
            return candidate
    return current


def import_project_from_url(raw_url: str, work_dir: Path) -> ImportedProject:
    """Download, validate, and safely extract a project from a remote URL."""
    resolved = resolve_project_url(raw_url)
    work_dir.mkdir(parents=True, exist_ok=True)
    extract_dir = work_dir / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)

    last_error: LinkImportError | None = None
    downloaded: tuple[bytes, str, str, str] | None = None

    for candidate in resolved.candidate_urls:
        try:
            data, ctype, cdisp, final_url = _download_bytes(candidate)
            confirmed = _maybe_follow_gdrive_confirm(data, ctype, candidate)
            if confirmed is not None:
                data, ctype, cdisp, final_url = confirmed
            downloaded = (data, ctype, cdisp, final_url)
            break
        except LinkImportError as exc:
            last_error = exc
            continue

    # GitHub default-branch fallback via GitHub REST API if HEAD/main/master all 404'd
    if downloaded is None and resolved.provider == "GitHub":
        parsed = urllib.parse.urlparse(_normalize_url(raw_url))
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if len(parts) >= 2:
            owner, repo = parts[0], parts[1].removesuffix(".git")
            try:
                api_bytes, _, _, _ = _download_bytes(f"https://api.github.com/repos/{owner}/{repo}", max_bytes=2 * 1024 * 1024)
                meta = json.loads(api_bytes.decode("utf-8", errors="ignore"))
                default_branch = meta.get("default_branch")
                if isinstance(default_branch, str) and default_branch:
                    downloaded = _download_bytes(
                        f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{urllib.parse.quote(default_branch)}"
                    )
            except (LinkImportError, json.JSONDecodeError):
                pass

    if downloaded is None:
        raise last_error or LinkImportError("download_failed", f"Could not download project from {raw_url}.")

    payload, ctype, cdisp, final_url = downloaded
    if not payload:
        raise LinkImportError("empty_response", "The remote URL returned an empty response (0 bytes).")

    cd_name = _extract_filename_from_cd(cdisp)
    url_name = Path(urllib.parse.urlparse(final_url).path).name or None
    filename = cd_name or resolved.suggested_filename or url_name or "project_download"

    # 1. ZIP magic bytes
    if payload[:4] in {b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"} or filename.lower().endswith(".zip"):
        zip_path = work_dir / "remote_project.zip"
        zip_path.write_bytes(payload)
        limits = ZipLimits(
            max_archive_bytes=_MAX_DOWNLOAD_BYTES,
            max_file_count=_MAX_FILE_COUNT,
            max_uncompressed_bytes=_MAX_UNCOMPRESSED_BYTES,
        )
        try:
            extracted = validate_and_extract_zip(zip_path, extract_dir, limits=limits)
        except ZipValidationError as exc:
            raise LinkImportError(exc.reason, exc.message) from exc

        analysis_root = unwrap_single_root(extract_dir, subpath=resolved.subpath)
        return ImportedProject(
            analysis_root=analysis_root,
            source_url=raw_url,
            resolved_url=final_url,
            provider=resolved.provider,
            project_name=resolved.project_name,
            extracted_count=len(extracted),
        )

    # 2. Gzip / .tar.gz magic bytes
    if payload[:2] == b"\x1f\x8b" or filename.lower().endswith((".tar.gz", ".tgz")):
        tar_path = work_dir / "remote_project.tar.gz"
        tar_path.write_bytes(payload)
        count = _safe_extract_tar_gz(tar_path, extract_dir)
        analysis_root = unwrap_single_root(extract_dir, subpath=resolved.subpath)
        return ImportedProject(
            analysis_root=analysis_root,
            source_url=raw_url,
            resolved_url=final_url,
            provider=resolved.provider,
            project_name=resolved.project_name,
            extracted_count=count,
        )

    # 3. Reject HTML error/login pages unless it's an explicit .html source file
    snippet_lower = payload[:2048].decode("utf-8", errors="ignore").lstrip().lower()
    is_html_resp = "text/html" in ctype or snippet_lower.startswith(("<!doctype html", "<html"))
    if is_html_resp and not filename.lower().endswith((".html", ".htm")):
        raise LinkImportError(
            "html_page_returned",
            "The URL returned a webpage (or login/permission page) instead of a downloadable archive or source file. Use a public GitHub/GitLab/Bitbucket repo link, a shared Google Drive .zip link, or a direct raw/ZIP URL.",
        )

    # 4. Single raw source/notebook file download (e.g. GitHub blob, raw file, Colab Drive notebook)
    safe_name = Path(filename).name
    if not safe_name or safe_name in {".", ".."}:
        safe_name = "downloaded_file.txt"
    (extract_dir / safe_name).write_bytes(payload)
    return ImportedProject(
        analysis_root=extract_dir,
        source_url=raw_url,
        resolved_url=final_url,
        provider=resolved.provider,
        project_name=resolved.project_name,
        extracted_count=1,
    )
