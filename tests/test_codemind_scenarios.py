"""Comprehensive 17-scenario test suite for CodeMind analysis, security, and diagnostics (Step 13)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from project_intelligence import (
    ZipValidationError,
    analyze_project_detailed,
    validate_and_extract_zip,
)
from project_intelligence.link_importer import unwrap_single_root


class TestCodeMindScenarios(unittest.TestCase):
    def _analyze_files(self, files: dict[str, str | bytes]) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, content in files.items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(content, bytes):
                    target.write_bytes(content)
                else:
                    target.write_text(content, encoding="utf-8")
            return analyze_project_detailed(root, project_id="TEST-PRJ")

    def test_01_react_vite_project(self) -> None:
        res = self._analyze_files(
            {
                "package.json": json.dumps(
                    {
                        "name": "vite-app",
                        "scripts": {"dev": "vite", "build": "vite build"},
                        "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1"},
                        "devDependencies": {"vite": "^5.4.0"},
                    }
                ),
                "index.html": "<!doctype html><html><body><div id='root'></div></body></html>",
                "src/main.tsx": "import { createRoot } from 'react-dom/client';\nimport App from './App';\ncreateRoot(document.getElementById('root')!).render(<App />);",
                "src/App.tsx": "export default function App(){ return <main>Hello</main>; }",
            }
        )
        rep = res["report"]
        self.assertEqual(rep["project_type"], "frontend")
        self.assertIn("TypeScript", rep["languages"])
        self.assertIn("React", rep["frameworks"])
        self.assertIn("Vite", rep["frameworks"])
        self.assertGreater(res["confidence_breakdown"]["overall_confidence"], 70)
        self.assertTrue(res["compatibility"]["compatible"])
        self.assertEqual(res["compatibility"]["recommended_endpoints"][0]["path"], "/")

    def test_02_nextjs_project(self) -> None:
        res = self._analyze_files(
            {
                "package.json": json.dumps(
                    {
                        "name": "next-app",
                        "scripts": {"dev": "next dev", "build": "next build", "start": "next start"},
                        "dependencies": {"next": "14.2.5", "react": "^18.3.0"},
                    }
                ),
                "next.config.mjs": "export default {};\n",
                "app/page.tsx": "export default function Page(){ return <h1>Next</h1>; }",
            }
        )
        self.assertIn("Next.js", res["report"]["frameworks"])
        self.assertIn("app/page.tsx", [e["path"] for e in res["entry_point_details"]])
        next_fw = next(f for f in res["framework_details"] if f["name"] == "Next.js")
        self.assertEqual(next_fw["version"], "14.2.5")

    def test_03_node_express_with_health_endpoint(self) -> None:
        res = self._analyze_files(
            {
                "package.json": json.dumps(
                    {
                        "name": "node-api",
                        "main": "server.js",
                        "scripts": {"start": "node server.js"},
                        "dependencies": {"express": "^4.19.2"},
                    }
                ),
                "server.js": "const express = require('express');\nconst app = express();\napp.get('/healthz', (req, res) => res.json({ ok: true }));\napp.listen(process.env.PORT || 3000);\n",
            }
        )
        self.assertEqual(res["report"]["project_type"], "backend")
        self.assertIn("Express", res["report"]["frameworks"])
        self.assertIn("/healthz", [h["path"] for h in res["compatibility"]["verified_health_endpoints"]])
        self.assertIn("PORT", res["compatibility"]["required_env_vars"])

    def test_04_python_flask_project(self) -> None:
        res = self._analyze_files(
            {
                "requirements.txt": "flask==3.0.3\ngunicorn==22.0.0\n",
                "app.py": "from flask import Flask\napp = Flask(__name__)\n@app.get('/api/health')\ndef health():\n    return {'ok': True}\n",
            }
        )
        self.assertIn("Python", res["report"]["languages"])
        self.assertIn("Flask", res["report"]["frameworks"])
        self.assertIn("/api/health", [h["path"] for h in res["compatibility"]["verified_health_endpoints"]])

    def test_05_python_fastapi_project(self) -> None:
        res = self._analyze_files(
            {
                "pyproject.toml": '[project]\nname = "api"\ndependencies = ["fastapi>=0.115.0", "uvicorn>=0.30.0"]\n',
                "main.py": "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/health')\ndef ok():\n    return {'status': 'ok'}\n",
            }
        )
        self.assertIn("FastAPI", res["report"]["frameworks"])
        self.assertIn("/health", [h["path"] for h in res["compatibility"]["verified_health_endpoints"]])
        self.assertEqual(res["entry_point_details"][0]["framework"], "FastAPI")

    def test_06_django_project(self) -> None:
        res = self._analyze_files(
            {
                "Pipfile": "[packages]\ndjango = \"==5.1\"\n[dev-packages]\npytest = \"*\"\n",
                "manage.py": "import os\nfrom django.core.management import execute_from_command_line\n",
                "mysite/urls.py": "from django.urls import path\nurlpatterns = [path('health/', lambda r: None)]\n",
            }
        )
        self.assertIn("Django", res["report"]["frameworks"])
        self.assertIn("/health/", [h["path"] for h in res["compatibility"]["verified_health_endpoints"]])
        scopes = {d["name"]: d["scope"] for d in res["report"]["dependencies"]}
        self.assertEqual(scopes["django"], "runtime")
        self.assertEqual(scopes["pytest"], "dev")

    def test_07_java_spring_boot_project(self) -> None:
        res = self._analyze_files(
            {
                "pom.xml": "<project><parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.3.4</version></parent><dependencies><dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency></dependencies></project>",
                "src/main/resources/application.properties": "server.port=9090\nmanagement.endpoints.web.exposure.include=health\n",
                "src/main/java/com/demo/DemoApplication.java": "@org.springframework.boot.autoconfigure.SpringBootApplication\npublic class DemoApplication { public static void main(String[] a){} }\n",
            }
        )
        self.assertIn("Spring Boot", res["report"]["frameworks"])
        self.assertIn("9090", [p["port"] for p in res["compatibility"]["required_ports"]])
        self.assertIn("/actuator/health", [h["path"] for h in res["compatibility"]["verified_health_endpoints"]])

    def test_08_static_html_project(self) -> None:
        res = self._analyze_files(
            {
                "index.html": "<!doctype html><html><body><h1>Static Site</h1></body></html>",
                "styles.css": "body { font-family: sans-serif; }",
                "script.js": "console.log('loaded');",
            }
        )
        self.assertEqual(res["report"]["project_type"], "frontend")
        self.assertIn("HTML", res["report"]["languages"])
        self.assertIn("CSS", res["report"]["languages"])
        self.assertTrue(res["compatibility"]["compatible"])

    def test_09_nested_zip_project_preserves_hierarchy(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("outer-wrapper/my-repo-main/package.json", '{"name":"nested","dependencies":{"react":"^18.3.0"},"scripts":{"build":"vite build"}}')
            zf.writestr("outer-wrapper/my-repo-main/src/main.jsx", "import React from 'react';")
        with tempfile.TemporaryDirectory() as tmp:
            zpath = Path(tmp) / "nested.zip"
            zpath.write_bytes(buf.getvalue())
            edir = Path(tmp) / "out"
            validate_and_extract_zip(zpath, edir)
            root = unwrap_single_root(edir)
            res = analyze_project_detailed(root, project_id="NESTED")
            self.assertIn("React", res["report"]["frameworks"])
            self.assertIn("src", res["report"]["structure"]["top_level_dirs"])

    def test_10_documentation_only_zip_no_fake_app(self) -> None:
        res = self._analyze_files(
            {
                "README.md": "# Project Docs\nOnly documentation here.",
                "docs/architecture.md": "## Architecture",
            }
        )
        self.assertTrue(res["is_documentation_only"])
        self.assertEqual(res["report"]["project_type"], "unknown")
        self.assertEqual(res["report"]["entry_points"], [])
        self.assertEqual(res["report"]["build_commands"], [])
        self.assertIsNone(res["confidence_breakdown"]["overall_confidence"])
        self.assertTrue(res["confidence_breakdown"]["is_documentation_only"])

    def test_11_and_12_empty_and_invalid_zips_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_zip = Path(tmp) / "empty.zip"
            with zipfile.ZipFile(empty_zip, "w"):
                pass
            with self.assertRaises(ZipValidationError) as ctx_empty:
                validate_and_extract_zip(empty_zip, Path(tmp) / "e1")
            self.assertEqual(ctx_empty.exception.reason, "empty_archive")

            bad_zip = Path(tmp) / "bad.zip"
            bad_zip.write_bytes(b"not-a-zip")
            with self.assertRaises(ZipValidationError) as ctx_bad:
                validate_and_extract_zip(bad_zip, Path(tmp) / "e2")
            self.assertEqual(ctx_bad.exception.reason, "corrupted_archive")

    def test_13_multi_framework_project(self) -> None:
        res = self._analyze_files(
            {
                "frontend/package.json": json.dumps({"name": "fe", "dependencies": {"react": "^18.3.1", "vite": "^5.0.0"}, "scripts": {"build": "vite build"}}),
                "frontend/src/main.tsx": "import { createRoot } from 'react-dom/client';",
                "backend/requirements.txt": "fastapi==0.115.0\n",
                "backend/main.py": "from fastapi import FastAPI\napp = FastAPI()\n",
            }
        )
        self.assertEqual(res["report"]["project_type"], "full_stack")
        self.assertEqual(set(res["report"]["frameworks"]), {"React", "Vite", "FastAPI"})

    def test_14_project_with_missing_dependencies_detected_as_error(self) -> None:
        res = self._analyze_files(
            {
                "requirements.txt": "requests==2.32.0\n",
                "app.py": "from fastapi import FastAPI\napp = FastAPI()\n",
            }
        )
        error_types = [e["error_type"] for e in res["errors"]]
        self.assertIn("Missing Dependency", error_types)

    def test_15_project_without_manifest_still_detects_code(self) -> None:
        res = self._analyze_files(
            {
                "app.py": "from flask import Flask\napp = Flask(__name__)\n@app.get('/health')\ndef h():\n    return 'ok'\n",
            }
        )
        self.assertIn("Python", res["report"]["languages"])
        self.assertIn("Flask", res["report"]["frameworks"])
        self.assertEqual(res["report"]["project_type"], "backend")

    def test_16_project_with_binary_files_excluded_from_language_pct_and_indexing(self) -> None:
        res = self._analyze_files(
            {
                "requirements.txt": "flask==3.0.0\n",
                "app.py": "from flask import Flask\napp = Flask(__name__)\n",
                "assets/logo.png": b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
                ".env": "SECRET_TOKEN=do-not-leak\n",
            }
        )
        indexed_paths = [f["path"] for f in res["codemind_files"]]
        self.assertNotIn("assets/logo.png", indexed_paths)
        self.assertNotIn(".env", indexed_paths)
        self.assertIn("app.py", indexed_paths)
        py_stat = next(s for s in res["language_stats"] if s["name"] == "Python")
        self.assertEqual(py_stat["percentage"], 100.0)

    def test_17_project_with_multiple_entry_points(self) -> None:
        res = self._analyze_files(
            {
                "frontend/package.json": json.dumps({"name": "fe", "dependencies": {"react": "^18.3.0"}}),
                "frontend/index.html": "<!doctype html><html><body></body></html>",
                "frontend/src/main.tsx": "import { createRoot } from 'react-dom/client';",
                "frontend/src/App.tsx": "export default function App(){ return null; }",
                "backend/requirements.txt": "fastapi==0.115.0\n",
                "backend/app/main.py": "from fastapi import FastAPI\napp = FastAPI()\n",
            }
        )
        ep_paths = [e["path"] for e in res["entry_point_details"]]
        self.assertGreaterEqual(len(ep_paths), 4)
        self.assertIn("frontend/src/main.tsx", ep_paths)
        self.assertIn("backend/app/main.py", ep_paths)


if __name__ == "__main__":
    unittest.main()
