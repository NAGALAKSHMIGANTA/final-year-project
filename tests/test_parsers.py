"""Unit tests for safe manifest parsers (N3 / N4)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from project_intelligence.parsers import (
    parse_build_gradle,
    parse_package_json,
    parse_pom_xml,
    parse_pyproject_toml,
    parse_requirements_txt,
)


class TestManifestParsers(unittest.TestCase):
    def test_valid_and_malformed_package_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p_ok = Path(tmp) / "package.json"
            p_ok.write_text(
                '{"name":"demo","scripts":{"build":"vite build"},"dependencies":{"react":"^18.3.1"}}',
                encoding="utf-8",
            )
            ok = parse_package_json(p_ok, "package.json")
            self.assertIsNone(ok.error)
            self.assertEqual(ok.scripts["build"], "vite build")
            self.assertEqual(ok.dependencies[0].name, "react")

            p_bad = Path(tmp) / "bad_package.json"
            p_bad.write_text("{not valid json", encoding="utf-8")
            bad = parse_package_json(p_bad, "bad_package.json")
            self.assertIsNotNone(bad.error)
            self.assertEqual(bad.dependencies, [])

    def test_requirements_txt_handles_comments_extras_and_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            req = Path(tmp) / "requirements.txt"
            req.write_text(
                "# comment\n-r base.txt\nfastapi==0.115.0\nuvicorn[standard]>=0.30.0 ; python_version >= '3.11'\n",
                encoding="utf-8",
            )
            parsed = parse_requirements_txt(req, "requirements.txt")
            self.assertIsNone(parsed.error)
            names = [(d.name, d.version) for d in parsed.dependencies]
            self.assertEqual(names, [("fastapi", "==0.115.0"), ("uvicorn", ">=0.30.0")])

    def test_pyproject_toml_valid_and_malformed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "pyproject.toml"
            good.write_text(
                '[project]\nname = "svc"\ndependencies = ["django>=5.1", "gunicorn"]\n',
                encoding="utf-8",
            )
            parsed = parse_pyproject_toml(good, "pyproject.toml")
            self.assertIsNone(parsed.error)
            self.assertEqual([d.name for d in parsed.dependencies], ["django", "gunicorn"])

            bad = Path(tmp) / "bad.toml"
            bad.write_text("[project\nname = 123\n", encoding="utf-8")
            bad_parsed = parse_pyproject_toml(bad, "bad.toml")
            self.assertIsNotNone(bad_parsed.error)

    def test_pom_xml_valid_and_malformed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pom = Path(tmp) / "pom.xml"
            pom.write_text(
                """<project xmlns="http://maven.apache.org/POM/4.0.0">
                  <parent><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-parent</artifactId><version>3.3.4</version></parent>
                  <dependencies><dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency></dependencies>
                </project>""",
                encoding="utf-8",
            )
            parsed = parse_pom_xml(pom, "pom.xml")
            self.assertIsNone(parsed.error)
            self.assertEqual(parsed.metadata["parent"]["artifactId"], "spring-boot-starter-parent")
            self.assertEqual(parsed.dependencies[0].name, "org.springframework.boot:spring-boot-starter-web")

            bad_pom = Path(tmp) / "bad_pom.xml"
            bad_pom.write_text("<project><unclosed></project>", encoding="utf-8")
            self.assertIsNotNone(parse_pom_xml(bad_pom, "bad_pom.xml").error)

    def test_build_gradle_static_parse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gradle = Path(tmp) / "build.gradle"
            gradle.write_text(
                "plugins { id 'org.springframework.boot' version '3.3.4' }\n"
                "dependencies { implementation 'org.springframework.boot:spring-boot-starter-web' }\n",
                encoding="utf-8",
            )
            parsed = parse_build_gradle(gradle, "build.gradle")
            self.assertIsNone(parsed.error)
            self.assertIn("org.springframework.boot", parsed.metadata["plugins"])
            self.assertEqual(parsed.dependencies[0].name, "org.springframework.boot:spring-boot-starter-web")


if __name__ == "__main__":
    unittest.main()
