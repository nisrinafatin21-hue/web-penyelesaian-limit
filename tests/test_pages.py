"""Tes artefak situs statis GitHub Pages (folder docs/)."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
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
        self.assertIn('src="static/js/pyodide-bridge.js"', html)
        self.assertIn('src="static/js/app.js', html)
        self.assertIn("LimitSolution", html)

    def test_bridge_dimuat_sebelum_app_js(self):
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        pos_bridge = html.index("static/js/pyodide-bridge.js")
        pos_app = html.index("static/js/app.js")
        self.assertLess(pos_bridge, pos_app)

    def test_file_solver_dan_aset_tersedia(self):
        for rel in PY_FILES:
            self.assertTrue((DOCS / "py" / rel).is_file(), rel)
        for rel in (
            ".nojekyll",
            "sw.js",
            "manifest.webmanifest",
            "static/css/style.css",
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

    def test_service_worker_sadar_scope_dan_pyodide_bridge_ada(self):
        sw = (DOCS / "sw.js").read_text(encoding="utf-8")
        self.assertIn('new URL("./", self.location.href).pathname', sw)
        self.assertIn("static/js/pyodide-bridge.js", sw)
        bridge = (ROOT / "static" / "js" / "pyodide-bridge.js").read_text(encoding="utf-8")
        self.assertIn("window.limitSolutionSolve", bridge)
        self.assertIn("loadPackage(\"sympy\")", bridge)
        self.assertIn("selesaikan_limit_tak_hingga", bridge)


if __name__ == "__main__":
    unittest.main()
