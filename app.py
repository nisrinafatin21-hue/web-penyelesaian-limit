"""Aplikasi web Flask untuk Kalkulator Limit Kalkulus (Langkah demi Langkah).

Jalankan dari folder utama proyek (proyek_kalkulus/):
    python app.py
"""

import os
from typing import Any, Dict, List

from flask import Flask, jsonify, render_template, request

from core import (
    selesaikan_limit_tak_hingga,
    selesaikan_limit_trigonometri,
    validasi_variabel,
)
from data import (
    CONTOH_LIMIT_TAK_HINGGA,
    CONTOH_LIMIT_TRIGONOMETRI,
    ambil_contoh_soal,
)

app = Flask(__name__)


@app.after_request
def _tambah_header_cors(response):
    """Mengizinkan frontend statis (GitHub Pages) memanggil API ini."""
    diizinkan = os.environ.get("CORS_ORIGINS", "*").strip() or "*"
    origin = request.headers.get("Origin", "").strip()
    if diizinkan == "*":
        response.headers["Access-Control-Allow-Origin"] = "*"
    elif origin:
        daftar = {o.strip().rstrip("/") for o in diizinkan.split(",") if o.strip()}
        if origin.rstrip("/") in daftar:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers.add("Vary", "Origin")
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


# Urutan variabel di dropdown, difilter otomatis sesuai aturan core.validator
_KANDIDAT_VARIABEL = ("x", "y", "z", "t", "n", "u", "h", "a")
VARIABEL_LIST: List[str] = [
    v for v in _KANDIDAT_VARIABEL if validasi_variabel(v)[0]
] or ["x"]


@app.route("/", methods=["GET"])
def index():
    """Menampilkan halaman utama kalkulator limit."""
    return render_template(
        "index.html",
        variabel_list=VARIABEL_LIST,
        contoh_tak_hingga=CONTOH_LIMIT_TAK_HINGGA,
        contoh_trigonometri=CONTOH_LIMIT_TRIGONOMETRI,
    )


@app.route("/healthz", methods=["GET"])
def healthz():
    """Endpoint pemeriksaan kesehatan layanan untuk hosting."""
    return jsonify({"status": "ok"})


@app.route("/sw.js", methods=["GET"])
def service_worker():
    """Menyajikan service worker PWA dengan cakupan seluruh aplikasi."""
    resp = app.send_static_file("sw.js")
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/api/contoh", methods=["GET"])
def api_contoh():
    """Mengembalikan daftar contoh soal dalam format JSON."""
    jenis = request.args.get("jenis", "").strip().lower() or None
    return jsonify(ambil_contoh_soal(jenis))


@app.route("/api/solve", methods=["POST"])
def api_solve():
    """Menyelesaikan soal limit berdasarkan input JSON dari frontend."""
    raw_payload = request.get_json(silent=True)
    payload: Dict[str, Any] = raw_payload if isinstance(raw_payload, dict) else {}

    jenis = str(payload.get("jenis", "tak_hingga")).strip().lower()
    ekspresi = str(payload.get("ekspresi", "")).strip()
    variabel = str(payload.get("variabel", "x")).strip() or "x"

    default_titik = "oo" if jenis == "tak_hingga" else "0"
    titik = str(payload.get("titik", default_titik)).strip()

    if not ekspresi:
        return (
            jsonify(
                {
                    "berhasil": False,
                    "error": "Ekspresi fungsi belum diisi.",
                }
            ),
            400,
        )

    if not titik:
        return (
            jsonify(
                {
                    "berhasil": False,
                    "error": "Nilai pendekatan limit belum diisi.",
                }
            ),
            400,
        )

    if jenis == "tak_hingga":
        hasil = selesaikan_limit_tak_hingga(
            ekspresi,
            titik_str=titik,
            variabel_str=variabel,
        )
    elif jenis == "trigonometri":
        hasil = selesaikan_limit_trigonometri(
            ekspresi,
            titik_str=titik,
            variabel_str=variabel,
        )
    else:
        return (
            jsonify(
                {
                    "berhasil": False,
                    "error": f"Jenis limit '{jenis}' tidak dikenali.",
                }
            ),
            400,
        )

    status_code = 200 if hasil.get("berhasil") else 400
    return jsonify(hasil), status_code


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug, host=host, port=port)
