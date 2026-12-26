"""Tes artefak situs statis GitHub Pages (folder docs/)."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
KONFIG = ROOT / "pages.config.json"
PY_FILES = [
    "core/__init__.py",
    "core/parser.py",
    "core/validator.py",
    "core/limit_tak_hingga.py",
    "core/limit_trigonometri.py",
]


class TestHalamanStatisGitHubPages(unittest.TestCase):
    def test_index_tidak_berisi_template_atau_path_absolut(self):
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("{{", html)
        self.assertNotIn("{%", html)
        self.assertNotIn('="/static/', html)
        self.assertIn('href="manifest.webmanifest"', html)
        self.assertIn("window.LIMITSOLUTION_STATIC = true;", html)
        self.assertIn('src="static/js/app.js', html)
        self.assertIn("LimitSolution", html)

    def test_mode_pyodide_atau_api_konsisten(self):
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        if "LIMITSOLUTION_API_BASE" in html:
            self.assertNotIn('src="static/js/pyodide-bridge.js"', html)
            self.assertRegex(html, r'window\.LIMITSOLUTION_API_BASE = "https?://[^"]+";')
            self.assertFalse((DOCS / "py").exists())
        else:
            self.assertIn('src="static/js/pyodide-bridge.js"', html)
            pos_bridge = html.index("static/js/pyodide-bridge.js")
            pos_app = html.index("static/js/app.js")
            self.assertLess(pos_bridge, pos_app)
            for rel in PY_FILES:
                self.assertTrue((DOCS / "py" / rel).is_file(), rel)

    def test_sesuai_dengan_pages_config(self):
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        api_base = ""
        if KONFIG.is_file():
            data = json.loads(KONFIG.read_text(encoding="utf-8"))
            api_base = str(data.get("api_base", "")).strip().rstrip("/")
        if api_base:
            m = re.search(r'window\.LIMITSOLUTION_API_BASE = "([^"]+)";', html)
            self.assertIsNotNone(m, "API base tidak ditemukan di docs/index.html")
            self.assertEqual(m.group(1), api_base)
        else:
            self.assertIn('src="static/js/pyodide-bridge.js"', html)

    def test_aset_tersedia(self):
        for rel in (
            ".nojekyll",
            "sw.js",
            "manifest.webmanifest",
            "static/css/style.css",
            "static/js/app.js",
            "static/vendor/katex/katex.min.js",
            "static/vendor/katex/katex.min.css",
            "static/icons/icon-192.png",
            "static/icons/icon-512.png",
        ):
            self.assertTrue((DOCS / rel).is_file(), rel)

    def test_manifest_memakai_path_relatif(self):
        data = json.loads((DOCS / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(data["start_url"], "./")
        self.assertEqual(data["scope"], "./")
        for ikon in data["icons"]:
            self.assertFalse(ikon["src"].startswith("/"), ikon["src"])
            self.assertTrue((DOCS / ikon["src"]).is_file(), ikon["src"])

    def test_service_worker_sadar_scope(self):
        sw = (DOCS / "sw.js").read_text(encoding="utf-8")
        self.assertIn('new URL("./", self.location.href).pathname', sw)
        self.assertIn("static/js/pyodide-bridge.js", sw)

    def test_app_js_mendukung_api_dan_pyodide(self):
        js = (ROOT / "static" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("LIMITSOLUTION_API_BASE", js)
        self.assertIn("limitSolutionSolve", js)
        self.assertIn("LIMITSOLUTION_STATIC", js)


if __name__ == "__main__":
    unittest.main()
