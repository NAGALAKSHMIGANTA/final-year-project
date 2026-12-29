"""Unit tests for polyglot language support and remote project link importer."""

from __future__ import annotations

import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from project_intelligence import (
    LinkImportError,
    analyze_project,
    import_project_from_url,
    resolve_project_url,
)


class TestPolyglotDetection(unittest.TestCase):
    def test_c_cmake_project_detected_with_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CMakeLists.txt").write_text(
                "cmake_minimum_required(VERSION 3.16)\n"
                "project(hello_c LANGUAGES C)\n"
                "add_executable(hello_app src/main.c)\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "main.c").write_text(
                "#include <stdio.h>\nint main(void) { return 0; }\n",
                encoding="utf-8",
            )
            report = analyze_project(root, project_id="PRJ-C")
            self.assertIn("C", report["languages"])
            self.assertIn("CMake", report["package_managers"])
            self.assertEqual(report["project_type"], "backend")
            self.assertIn("src/main.c", [e["path"] for e in report["entry_points"]])
            build_cmds = [c["command"] for c in report["build_commands"]]
            self.assertIn("cmake -B build && cmake --build build", build_cmds)
            start_cmds = [c["command"] for c in report["start_commands"]]
            self.assertIn("./build/hello_app", start_cmds)

    def test_standalone_cpp_and_java_files_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.cpp").write_text(
                "#include <iostream>\nint main() { std::cout << 1; return 0; }\n",
                encoding="utf-8",
            )
            report = analyze_project(root, project_id="PRJ-CPP")
            self.assertIn("C++", report["languages"])
            self.assertIn("g++ -std=c++17 main.cpp -o app", [c["command"] for c in report["build_commands"]])
            self.assertIn("./app", [c["command"] for c in report["start_commands"]])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Main.java").write_text(
                "public class Main { public static void main(String[] args) {} }\n",
                encoding="utf-8",
            )
            report = analyze_project(root, project_id="PRJ-JAVA-SINGLE")
            self.assertIn("Java", report["languages"])
            self.assertIn("javac Main.java", [c["command"] for c in report["build_commands"]])
            self.assertIn("java Main", [c["command"] for c in report["start_commands"]])

    def test_go_and_rust_projects_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "go.mod").write_text(
                "module example.com/api\n\ngo 1.22\n\nrequire github.com/gin-gonic/gin v1.10.0\n",
                encoding="utf-8",
            )
            (root / "main.go").write_text("package main\nfunc main() {}\n", encoding="utf-8")
            report = analyze_project(root, project_id="PRJ-GO")
            self.assertIn("Go", report["languages"])
            self.assertIn("Gin", report["frameworks"])
            self.assertIn("Go Modules", report["package_managers"])
            self.assertIn("go build ./...", [c["command"] for c in report["build_commands"]])
            self.assertIn("go run .", [c["command"] for c in report["start_commands"]])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Cargo.toml").write_text(
                '[package]\nname = "svc"\nversion = "0.1.0"\n\n[dependencies]\naxum = "0.7"\n',
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "main.rs").write_text("fn main() {}\n", encoding="utf-8")
            report = analyze_project(root, project_id="PRJ-RUST")
            self.assertIn("Rust", report["languages"])
            self.assertIn("Axum", report["frameworks"])
            self.assertIn("Cargo", report["package_managers"])
            self.assertIn("cargo build", [c["command"] for c in report["build_commands"]])
            self.assertIn("cargo run", [c["command"] for c in report["start_commands"]])

    def test_jupyter_notebook_detected_as_python(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "demo.ipynb").write_text(
                json.dumps({"nbformat": 4, "nbformat_minor": 5, "cells": [], "metadata": {}}),
                encoding="utf-8",
            )
            report = analyze_project(root, project_id="PRJ-NB")
            self.assertIn("Python", report["languages"])
            self.assertIn("Jupyter / Colab", report["frameworks"])

    def test_manifestless_react_flask_and_setup_py_not_unknown(self) -> None:
        # Manifest-less React app
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<!doctype html><html><body><div id='root'></div></body></html>", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src" / "App.jsx").write_text("import React from 'react';\nexport default function App(){ return <div/>; }\n", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["project_type"], "frontend")
            self.assertIn("React", report["frameworks"])
            self.assertIn("JavaScript", report["languages"])
            self.assertEqual(report["unknowns"], [])

        # Manifest-less single Flask file
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("from flask import Flask\napp = Flask(__name__)\n", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["project_type"], "backend")
            self.assertIn("Python", report["languages"])
            self.assertIn("Flask", report["frameworks"])
            self.assertEqual(report["unknowns"], [])

        # setup.py Python project
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "setup.py").write_text(
                "from setuptools import setup\nsetup(name='demo', install_requires=['fastapi>=0.110'])\n",
                encoding="utf-8",
            )
            (root / "main.py").write_text("import fastapi\napp = fastapi.FastAPI()\n", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["project_type"], "backend")
            self.assertIn("Python", report["languages"])
            self.assertIn("FastAPI", report["frameworks"])
            self.assertEqual(report["unknowns"], [])

        # HTML + CSS + single JS file
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<!doctype html><html><body></body></html>", encoding="utf-8")
            (root / "style.css").write_text("body { color: #fff; }", encoding="utf-8")
            (root / "app.js").write_text("console.log('ready');", encoding="utf-8")
            report = analyze_project(root)
            self.assertEqual(report["project_type"], "frontend")
            self.assertIn("HTML", report["languages"])
            self.assertIn("CSS", report["languages"])
            self.assertIn("JavaScript", report["languages"])
            self.assertEqual(report["unknowns"], [])


class TestLinkImporter(unittest.TestCase):
    def test_resolve_github_gitlab_gdrive_and_colab_urls(self) -> None:
        gh = resolve_project_url("https://github.com/octocat/Hello-World")
        self.assertEqual(gh.provider, "GitHub")
        self.assertIn("https://codeload.github.com/octocat/Hello-World/zip/HEAD", gh.candidate_urls)

        gh_tree = resolve_project_url("https://github.com/octocat/repo/tree/dev/examples/app")
        self.assertEqual(gh_tree.subpath, "examples/app")
        self.assertIn("https://codeload.github.com/octocat/repo/zip/refs/heads/dev", gh_tree.candidate_urls)

        gh_blob = resolve_project_url("https://github.com/octocat/repo/blob/main/src/main.cpp")
        self.assertTrue(gh_blob.is_single_file)
        self.assertEqual(gh_blob.candidate_urls[0], "https://raw.githubusercontent.com/octocat/repo/main/src/main.cpp")

        gl = resolve_project_url("https://gitlab.com/group/myproj")
        self.assertEqual(gl.provider, "GitLab")

        gd = resolve_project_url("https://drive.google.com/file/d/1AbCdEfGhIjK/view?usp=sharing")
        self.assertEqual(gd.provider, "Google Drive")
        self.assertEqual(gd.candidate_urls[0], "https://drive.google.com/uc?export=download&id=1AbCdEfGhIjK")

        colab = resolve_project_url("https://colab.research.google.com/drive/1ColabFileId99")
        self.assertEqual(colab.provider, "Google Colab (Drive)")
        self.assertTrue(colab.is_single_file)

    def test_ssrf_and_drive_folder_blocked(self) -> None:
        with self.assertRaises(LinkImportError) as ctx_local:
            import_project_from_url("http://127.0.0.1:8050/secret.zip", Path(tempfile.gettempdir()) / "unused_1")
        self.assertEqual(ctx_local.exception.reason, "disallowed_host")

        with self.assertRaises(LinkImportError) as ctx_folder:
            resolve_project_url("https://drive.google.com/drive/folders/1AbCdEf")
        self.assertEqual(ctx_folder.exception.reason, "google_drive_folder_unsupported")

    def test_import_zip_unwraps_github_root_and_analyzes(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("my-repo-main/package.json", '{"name":"web","dependencies":{"react":"^18.3.1","vite":"^5.0.0"},"scripts":{"build":"vite build"}}')
            zf.writestr("my-repo-main/index.html", "<!doctype html><html><body></body></html>")
            zf.writestr("my-repo-main/src/main.jsx", "console.log('hi');")
        zip_bytes = buf.getvalue()

        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "project_intelligence.link_importer._download_bytes",
                return_value=(zip_bytes, "application/zip", "", "https://codeload.github.com/u/my-repo/zip/HEAD"),
            ):
                imported = import_project_from_url("https://github.com/u/my-repo", Path(tmp))
                self.assertEqual(imported.extracted_count, 3)
                report = analyze_project(imported.analysis_root, project_id="URL-TEST")
                self.assertEqual(report["project_type"], "frontend")
                self.assertIn("React", report["frameworks"])
                self.assertIn("src", report["structure"]["top_level_dirs"])

    def test_import_tar_gz_rejects_path_traversal(self) -> None:
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            info = tarfile.TarInfo("../evil.txt")
            data = b"bad"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))

        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "project_intelligence.link_importer._download_bytes",
                return_value=(buf.getvalue(), "application/gzip", "", "https://example.com/bad.tar.gz"),
            ):
                with self.assertRaises(LinkImportError) as ctx:
                    import_project_from_url("https://example.com/bad.tar.gz", Path(tmp))
                self.assertEqual(ctx.exception.reason, "path_traversal")


if __name__ == "__main__":
    unittest.main()
