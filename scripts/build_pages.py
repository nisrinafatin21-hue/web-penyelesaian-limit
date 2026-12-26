"""Bangun situs statis GitHub Pages di folder docs/ (Flask + Pyodide/SymPy di browser)."""

import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STATIC = ROOT / "static"

PY_FILES = [
    "core/__init__.py",
    "core/parser.py",
    "core/validator.py",
    "core/limit_tak_hingga.py",
    "core/limit_trigonometri.py",
]


def _abaikan(_folder, names):
    return {nama for nama in names if nama == "__pycache__" or nama.endswith(".pyc")}


def _render_halaman() -> str:
    sys.path.insert(0, str(ROOT))
    from app import app

    with app.test_client() as client:
        resp = client.get("/")
        if resp.status_code != 200:
            raise SystemExit(f"Gagal merender halaman utama: HTTP {resp.status_code}")
        return resp.get_data(as_text=True)


def main() -> None:
    html = _render_halaman()

    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()

    # Cegah GitHub Pages memproses file lewat Jekyll
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    shutil.copytree(STATIC, DOCS / "static", ignore=_abaikan)

    for rel in PY_FILES:
        tujuan = DOCS / "py" / rel
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, tujuan)

    # Service worker di root situs; SCOPE dihitung otomatis dari lokasi sw.js
    shutil.copy2(STATIC / "sw.js", DOCS / "sw.js")

    # Manifest khusus Pages: path relatif agar jalan di /NamaRepo/
    manifest = json.loads((STATIC / "manifest.webmanifest").read_text(encoding="utf-8"))
    manifest["start_url"] = "./"
    manifest["scope"] = "./"
    for ikon in manifest.get("icons", []):
        ikon["src"] = str(ikon.get("src", "")).lstrip("/")
    (DOCS / "manifest.webmanifest").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Ubah semua aset absolut /static/... menjadi relatif static/...
    html = html.replace('="/static/', '="static/')
    html = html.replace('href="static/manifest.webmanifest"', 'href="manifest.webmanifest"')

    suntikan = (
        "  <script>window.LIMITSOLUTION_STATIC = true;</script>\n"
        '  <script src="static/js/pyodide-bridge.js"></script>\n'
    )
    penanda = '  <script src="static/js/app.js'
    if penanda not in html:
        raise SystemExit("Penanda skrip app.js tidak ditemukan di HTML hasil render.")
    html = html.replace(penanda, suntikan + penanda, 1)

    (DOCS / "index.html").write_text(html, encoding="utf-8")

    jumlah_file = sum(1 for p in DOCS.rglob("*") if p.is_file())
    print(f"GitHub Pages siap di {DOCS} ({jumlah_file} file)")


if __name__ == "__main__":
    main()
