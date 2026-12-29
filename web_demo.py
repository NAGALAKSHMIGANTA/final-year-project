"""Zero-dependency local web demo UI for Naga Laxmi's Modules 04 & 12.

Run: python web_demo.py
Open: http://127.0.0.1:8050/
"""

from __future__ import annotations

import base64
import io
import json
import mimetypes
import tempfile
import unittest
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from project_intelligence import (
    LinkImportError,
    ZipLimits,
    ZipValidationError,
    analyze_project,
    analyze_project_detailed,
    check_deployment_compatibility,
    import_project_from_url,
    prepare_codemind_files,
    validate_and_extract_zip,
    validate_zip_archive,
)
from project_intelligence.link_importer import unwrap_single_root

ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = ROOT / "samples" / "projects"
ZIPS_DIR = ROOT / "samples" / "zips"
MANIFEST_PATH = ZIPS_DIR / "MANIFEST.json"
UI_DIST_DIR = ROOT / "ui" / "dist"

HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Naga Laxmi — Project Intelligence &amp; Testing Demo</title>
  <style>
    :root {
      --bg: #0b1120;
      --panel: #111827;
      --panel-2: #1e293b;
      --border: #334155;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --ok: #22c55e;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    header {
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      padding: 18px 24px;
    }
    header h1 { margin: 0 0 4px; font-size: 20px; }
    header p { margin: 0; color: var(--muted); font-size: 13px; }
    main { max-width: 1180px; margin: 0 auto; padding: 24px; display: grid; gap: 20px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 18px;
    }
    .card h2 { margin: 0 0 12px; font-size: 16px; color: var(--accent); }
    .row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }
    select, input[type="text"], input[type="file"] {
      background: var(--panel-2);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 8px 10px;
      font-size: 14px;
    }
    select, input[type="text"] { flex: 1; min-width: 220px; }
    button {
      background: #0284c7;
      color: #fff;
      border: 0;
      border-radius: 6px;
      padding: 9px 14px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover { background: #0369a1; }
    button.secondary { background: var(--panel-2); border: 1px solid var(--border); }
    button.secondary:hover { background: #293548; }
    .badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      margin: 2px 4px 2px 0;
      background: var(--panel-2);
      border: 1px solid var(--border);
    }
    .badge.ok { color: var(--ok); border-color: rgba(34,197,94,0.4); }
    .badge.warn { color: var(--warn); border-color: rgba(245,158,11,0.4); }
    .badge.err { color: var(--err); border-color: rgba(239,68,68,0.4); }
    pre {
      background: #020617;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      overflow: auto;
      max-height: 360px;
      font-size: 12px;
      margin: 8px 0 0;
    }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid var(--border); }
    th { color: var(--muted); font-weight: 600; }
    .muted { color: var(--muted); font-size: 13px; }
  </style>
</head>
<body>
  <header>
    <h1>Universal AI Platform — Naga Laxmi Module Demo (Modules 04 &amp; 12)</h1>
    <p>Safe file scanning, technology detection, ZIP security validation, CodeMind file preparation, and automated tests. (Laxmi's FastAPI backend &amp; Leela's full UI are separate team modules.)</p>
  </header>
  <main>
    <div class="grid">
      <section class="card">
        <h2>1. Scan &amp; Detect Sample Project</h2>
        <div class="row">
          <select id="sampleSelect"></select>
          <button onclick="analyzeSample()">Analyze Sample</button>
        </div>
        <div class="row">
          <input id="customDir" type="text" placeholder="Or enter local folder path (e.g. samples/projects/react-vite-app)" />
          <button class="secondary" onclick="analyzeCustomDir()">Scan Folder</button>
        </div>
        <p class="muted">Never executes uploaded project code or package managers.</p>
      </section>

      <section class="card">
        <h2>2. Upload &amp; Validate Project ZIP</h2>
        <div class="row">
          <input id="zipInput" type="file" accept=".zip" />
          <button onclick="uploadZip()">Validate &amp; Analyze ZIP</button>
        </div>
        <div id="zipUploadStatus" class="muted">Try valid or unsafe ZIPs from <code>samples/zips/</code> (e.g. <code>path_traversal.zip</code>, <code>corrupted.zip</code>).</div>
      </section>
    </div>

    <section class="card" id="resultCard" style="display:none;">
      <h2>Analysis Report</h2>
      <div id="summaryBadges" class="row"></div>
      <div class="grid">
        <div>
          <strong>Detected Stack &amp; Commands</strong>
          <div id="commandsBox" class="muted"></div>
        </div>
        <div>
          <strong>CodeMind Indexable Files (Secrets &amp; Binaries Excluded)</strong>
          <div id="codemindBox" class="muted"></div>
        </div>
      </div>
      <details style="margin-top:12px;" open>
        <summary style="cursor:pointer;font-weight:600;">Full Detection JSON (Section 10 Contract)</summary>
        <pre id="rawJson"></pre>
      </details>
    </section>

    <div class="grid">
      <section class="card">
        <h2>3. ZIP Security Matrix (15 Fixtures)</h2>
        <div class="row">
          <button onclick="runZipMatrix()">Validate All ZIP Fixtures</button>
        </div>
        <div id="zipMatrixOut" class="muted">Click to validate all 7 valid and 8 invalid/unsafe ZIPs in <code>samples/zips/</code>.</div>
      </section>

      <section class="card">
        <h2>4. Automated Regression Test Suite</h2>
        <div class="row">
          <button onclick="runTests()">Run All Unittest Suites</button>
        </div>
        <div id="testOut" class="muted">Click to execute <code>python -m unittest discover -s tests -v</code>.</div>
      </section>
    </div>
  </main>

  <script>
    async function loadSamples() {
      const res = await fetch('/api/samples');
      const data = await res.json();
      const sel = document.getElementById('sampleSelect');
      sel.innerHTML = data.samples.map(s => `<option value="${s}">${s}</option>`).join('');
    }

    function renderAnalysis(data) {
      document.getElementById('resultCard').style.display = 'block';
      const r = data.report;
      const c = data.compatibility;
      const badges = [];
      badges.push(`<span class="badge">Type: ${r.project_type}</span>`);
      (r.languages || []).forEach(l => badges.push(`<span class="badge ok">${l}</span>`));
      (r.frameworks || []).forEach(f => badges.push(`<span class="badge ok">${f}</span>`));
      (r.package_managers || []).forEach(p => badges.push(`<span class="badge">${p}</span>`));
      badges.push(c.compatible
        ? `<span class="badge ok">Deploy Compatible</span>`
        : `<span class="badge warn">Not Deployable (v1)</span>`);
      document.getElementById('summaryBadges').innerHTML = badges.join('');

      const cmds = [...(r.build_commands || []), ...(r.start_commands || [])];
      document.getElementById('commandsBox').innerHTML = cmds.length
        ? cmds.map(cmd => `<div><code>${cmd.command}</code> <span class="badge warn">Unverified</span> <span class="muted">(${cmd.working_dir})</span></div>`).join('')
        : '<p class="muted">No build/start commands suggested.</p>';

      const cm = data.codemind_files || [];
      document.getElementById('codemindBox').innerHTML = cm.length
        ? cm.map(f => `<div><code>${f.path}</code> (${f.line_count} lines)</div>`).join('')
        : '<p class="muted">No indexable text files found.</p>';

      document.getElementById('rawJson').textContent = JSON.stringify(r, null, 2);
    }

    async function analyzeSample() {
      const name = document.getElementById('sampleSelect').value;
      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({sample: name})
      });
      const data = await res.json();
      if (!res.ok) return alert(data.error || 'Analysis failed');
      renderAnalysis(data);
    }

    async function analyzeCustomDir() {
      const path = document.getElementById('customDir').value.trim();
      if (!path) return alert('Please enter a directory path.');
      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({directory: path})
      });
      const data = await res.json();
      if (!res.ok) return alert(data.error || 'Analysis failed');
      renderAnalysis(data);
    }

    async function uploadZip() {
      const file = document.getElementById('zipInput').files[0];
      if (!file) return alert('Choose a .zip file first.');
      const buf = await file.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let binary = '';
      for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
      const res = await fetch('/api/upload-zip', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({filename: file.name, data_b64: btoa(binary)})
      });
      const data = await res.json();
      const box = document.getElementById('zipUploadStatus');
      if (!res.ok) {
        box.innerHTML = `<span class="badge err">REJECTED (${data.reason || 'error'})</span> ${data.error}`;
        return;
      }
      box.innerHTML = `<span class="badge ok">ACCEPTED</span> Extracted ${data.extracted_count} file(s) safely.`;
      renderAnalysis(data);
    }

    async function runZipMatrix() {
      const res = await fetch('/api/zip-matrix');
      const data = await res.json();
      const rows = data.results.map(item => `
        <tr>
          <td><code>${item.filename}</code></td>
          <td>${item.expected}</td>
          <td><span class="badge ${item.passed ? 'ok' : 'err'}">${item.actual}</span></td>
          <td>${item.detail}</td>
        </tr>`).join('');
      document.getElementById('zipMatrixOut').innerHTML =
        `<table><thead><tr><th>Archive</th><th>Expected</th><th>Actual</th><th>Detail</th></tr></thead><tbody>${rows}</tbody></table>`;
    }

    async function runTests() {
      document.getElementById('testOut').innerHTML = 'Running automated test suite...';
      const res = await fetch('/api/run-tests', {method: 'POST'});
      const data = await res.json();
      const badge = data.ok ? 'ok' : 'err';
      document.getElementById('testOut').innerHTML =
        `<span class="badge ${badge}">${data.ok ? 'ALL PASSED' : 'FAILED'}</span> Ran ${data.tests_run} tests (${data.failures} failures, ${data.errors} errors)<pre>${data.output}</pre>`;
    }

    loadSamples();
  </script>
</body>
</html>
"""


def _safe_sample_path(sample_name: str) -> Path:
    target = (SAMPLES_DIR / sample_name).resolve()
    target.relative_to(SAMPLES_DIR.resolve())
    if not target.is_dir():
        raise FileNotFoundError(f"Unknown sample: {sample_name}")
    return target


def _analyze_path(target_dir: Path, project_id: str) -> dict[str, Any]:
    return analyze_project_detailed(target_dir, project_id=project_id)


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 40 * 1024 * 1024:
            raise ValueError("Request payload too large.")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _try_serve_ui_asset(self, req_path: str) -> bool:
        dist_root = UI_DIST_DIR.resolve()
        if not dist_root.is_dir():
            return False

        rel = req_path.lstrip("/") or "index.html"
        candidate = (dist_root / rel).resolve()
        try:
            candidate.relative_to(dist_root)
        except ValueError:
            return False

        if candidate.is_file():
            ctype, _ = mimetypes.guess_type(candidate.name)
            if candidate.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif candidate.suffix == ".css":
                ctype = "text/css; charset=utf-8"
            elif candidate.suffix == ".html":
                ctype = "text/html; charset=utf-8"
            self._send_bytes(HTTPStatus.OK, ctype or "application/octet-stream", candidate.read_bytes())
            return True
        return False

    def do_GET(self) -> None:
        req_path = unquote(urlparse(self.path).path)

        if req_path == "/":
            if self._try_serve_ui_asset("index.html"):
                return
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", HTML_PAGE.encode("utf-8"))
            return

        if req_path == "/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "module": "naga-demo"})
            return

        if req_path == "/api/samples":
            samples = sorted(p.name for p in SAMPLES_DIR.iterdir() if p.is_dir())
            self._send_json(HTTPStatus.OK, {"samples": samples})
            return

        if req_path == "/api/zip-matrix":
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            results: list[dict[str, Any]] = []
            limits = ZipLimits(max_file_count=1000)

            for entry in manifest["valid"]:
                path = ZIPS_DIR / entry["filename"]
                try:
                    infos = validate_zip_archive(path, limits=limits)
                    results.append({
                        "filename": entry["filename"],
                        "expected": "accept",
                        "actual": "accepted",
                        "passed": True,
                        "detail": f"{len(infos)} safe file(s)",
                    })
                except ZipValidationError as exc:
                    results.append({
                        "filename": entry["filename"],
                        "expected": "accept",
                        "actual": f"rejected ({exc.reason})",
                        "passed": False,
                        "detail": exc.message,
                    })

            for entry in manifest["invalid"]:
                path = ZIPS_DIR / entry["filename"]
                try:
                    validate_zip_archive(path, limits=limits)
                    results.append({
                        "filename": entry["filename"],
                        "expected": "reject",
                        "actual": "accepted",
                        "passed": False,
                        "detail": "Unexpectedly accepted invalid archive",
                    })
                except ZipValidationError as exc:
                    results.append({
                        "filename": entry["filename"],
                        "expected": f"reject ({entry['reason']})",
                        "actual": f"rejected ({exc.reason})",
                        "passed": True,
                        "detail": exc.message,
                    })

            self._send_json(HTTPStatus.OK, {"results": results})
            return

        if self._try_serve_ui_asset(req_path):
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        req_path = unquote(urlparse(self.path).path)
        if req_path == "/api/analyze":
            try:
                body = self._read_json()
                if body.get("sample"):
                    target = _safe_sample_path(str(body["sample"]))
                    pid = f"SAMPLE-{target.name.upper()}"
                elif body.get("directory"):
                    raw_dir = Path(str(body["directory"]))
                    target = (raw_dir if raw_dir.is_absolute() else (ROOT / raw_dir)).resolve()
                    pid = f"DIR-{target.name.upper()}"
                else:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Provide 'sample' or 'directory'."})
                    return
                self._send_json(HTTPStatus.OK, _analyze_path(target, pid))
            except (FileNotFoundError, NotADirectoryError, ValueError, json.JSONDecodeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        if req_path == "/api/upload-zip":
            try:
                body = self._read_json()
                filename = Path(str(body.get("filename") or "upload.zip")).name
                raw_bytes = base64.b64decode(str(body.get("data_b64") or ""), validate=True)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid upload payload: {exc}"})
                return

            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                zip_file = tmp_path / filename
                zip_file.write_bytes(raw_bytes)
                extract_dir = tmp_path / "extracted"
                try:
                    extracted = validate_and_extract_zip(zip_file, extract_dir)
                except ZipValidationError as exc:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"reason": exc.reason, "error": exc.message},
                    )
                    return

                analysis_root = unwrap_single_root(extract_dir)
                payload = _analyze_path(analysis_root, f"ZIP-{zip_file.stem.upper()}")
                payload["extracted_count"] = len(extracted)
                self._send_json(HTTPStatus.OK, payload)
            return

        if req_path == "/api/analyze-url":
            try:
                body = self._read_json()
                raw_url = str(body.get("url") or "").strip()
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"reason": "invalid_payload", "error": f"Invalid request payload: {exc}"})
                return

            if not raw_url:
                self._send_json(HTTPStatus.BAD_REQUEST, {"reason": "empty_url", "error": "Provide a project 'url'."})
                return

            with tempfile.TemporaryDirectory() as tmp:
                try:
                    imported = import_project_from_url(raw_url, Path(tmp))
                except LinkImportError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"reason": exc.reason, "error": exc.message})
                    return
                except Exception as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"reason": "import_error", "error": str(exc)})
                    return

                safe_pid = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in imported.project_name.upper()).strip("-") or "REMOTE"
                payload = _analyze_path(imported.analysis_root, f"URL-{safe_pid}")
                payload["extracted_count"] = imported.extracted_count
                payload["source_url"] = imported.source_url
                payload["resolved_url"] = imported.resolved_url
                payload["provider"] = imported.provider
                self._send_json(HTTPStatus.OK, payload)
            return

        if req_path == "/api/run-tests":
            buf = io.StringIO()
            suite = unittest.defaultTestLoader.discover(start_dir=str(ROOT / "tests"), pattern="test_*.py")
            runner = unittest.TextTestRunner(stream=buf, verbosity=2)
            result = runner.run(suite)
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": result.wasSuccessful(),
                    "tests_run": result.testsRun,
                    "failures": len(result.failures),
                    "errors": len(result.errors),
                    "output": buf.getvalue(),
                },
            )
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 8050), DemoHandler)
    print("Naga Laxmi Web Demo running at http://127.0.0.1:8050/")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
