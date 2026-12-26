"""Bangun situs statis GitHub Pages di folder docs/.

Dua mode:
- Mode API (disarankan): `api_base` diisi URL backend Flask (mis. Vercel).
  Frontend tetap statis di GitHub Pages, perhitungan dikirim ke backend.
- Mode Pyodide: `api_base` kosong; solver SymPy berjalan di browser via Pyodide.
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
STATIC = ROOT / "static"
KONFIG = ROOT / "pages.config.json"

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


def _tentukan_api_base(cli_value):
    if cli_value is not None:
        kandidat = cli_value
    elif "LIMITSOLUTION_API_BASE" in os.environ:
        kandidat = os.environ["LIMITSOLUTION_API_BASE"]
    elif KONFIG.is_file():
        try:
            data = json.loads(KONFIG.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SystemExit(f"pages.config.json tidak valid: {exc}") from exc
        kandidat = data.get("api_base", "") if isinstance(data, dict) else ""
    else:
        kandidat = ""

    kandidat = str(kandidat or "").strip().rstrip("/")
    if kandidat and not kandidat.startswith(("https://", "http://")):
        raise SystemExit("api_base harus diawali http:// atau https://")
    return kandidat


def main() -> None:
    parser = argparse.ArgumentParser(description="Bangun situs statis GitHub Pages di folder docs/.")
    parser.add_argument(
        "--api-base",
        default=None,
        help="URL backend Flask (mis. https://nama.vercel.app). Kosongkan untuk mode Pyodide.",
    )
    args = parser.parse_args()
    api_base = _tentukan_api_base(args.api_base)

    html = _render_halaman()

    if DOCS.exists():
        shutil.rmtree(DOCS)
    DOCS.mkdir()

    # Cegah GitHub Pages memproses file lewat Jekyll
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    shutil.copytree(STATIC, DOCS / "static", ignore=_abaikan)

    if not api_base:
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

    if api_base:
        suntikan = (
            "  <script>\n"
            "    window.LIMITSOLUTION_STATIC = true;\n"
            f"    window.LIMITSOLUTION_API_BASE = {json.dumps(api_base)};\n"
            "  </script>\n"
        )
    else:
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
    mode = f"API ({api_base})" if api_base else "Pyodide (browser)"
    print(f"GitHub Pages siap di {DOCS} ({jumlah_file} file, mode {mode})")


if __name__ == "__main__":
    main()
