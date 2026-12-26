# LimitSolution

Aplikasi web kalkulator limit langkah demi langkah untuk:

- limit tak hingga fungsi rasional,
- limit bentuk akar (perkalian sekawan),
- limit trigonometri dasar.

Antarmuka dibuat menyerupai Wolfram|Alpha Math Input, mendukung KaTeX lokal, serta dapat di-install sebagai PWA.

## Menjalankan di lokal

```powershell
pip install -r requirements.txt
python app.py
```

Buka `http://127.0.0.1:5000`. Untuk mode debug Flask: `set FLASK_DEBUG=1` sebelum `python app.py`.
Untuk produksi lokal di Windows: `waitress-serve --listen=127.0.0.1:5000 app:app`.

## Menjalankan tes

```powershell
python -B -m unittest discover -s tests -v
node --check static/js/app.js
node --check static/js/pyodide-bridge.js
node --check static/sw.js
```

## Deploy ke GitHub Pages (tanpa server)

Situs statis siap pakai ada di folder `docs/`. Semua perhitungan berjalan di browser memakai Pyodide + SymPy (WebAssembly), jadi tidak perlu server Python.

1. Push kode ke branch `fitur-baru`.
2. Buka repo GitHub → **Settings** → **Pages** → **Build and deployment**.
3. **Source**: `Deploy from a branch`; **Branch**: `fitur-baru`; folder: `/docs`; klik **Save**.
4. Tunggu 1–2 menit, lalu buka `https://nisrinafatin21-hue.github.io/LimitSolution-v2.0/`.

Jika mengubah `core/`, `static/`, atau `templates/`, bangun ulang folder `docs/`:

```powershell
python -B scripts/build_pages.py
```

Catatan: kunjungan pertama mengunduh runtime Pyodide + SymPy dari CDN (puluhan MB), sehingga butuh internet dan waktu muat lebih lama (pesan progres tampil di layar); setelah itu browser meng-cache-nya. GitHub Pages hanya menyajikan file statis.

## Deploy alternatif ke Render (server Flask)

1. Push kode ke branch `fitur-baru` (atau `main` bila sudah di-merge).
2. Buka https://dashboard.render.com → tombol **New +** → pilih **Blueprint** bila ingin memakai `render.yaml`, atau **Web Service** untuk pengaturan manual.
3. Hubungkan repo GitHub `nisrinafatin21-hue/LimitSolution-v2.0`.
4. Pengaturan manual:
   - Branch: `fitur-baru`
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60`
   - Plan: Free
5. Klik **Create Web Service** dan tunggu build selesai. Aplikasi tersedia di `https://<nama-layanan>.onrender.com`.
6. Cek kesehatan layanan di `/healthz`.

Catatan: layanan free Render tidur saat tidak dipakai dan bangun lagi saat ada permintaan pertama (bisa 20–50 detik).

## Deploy alternatif

- **Railway**: Start Command sama seperti Render (`gunicorn ...`), port mengikuti variabel `PORT`.
- **Fly.io**: gunakan `Procfile` atau Dockerfile Python + gunicorn.
- Hindari menjalankan `python app.py` dengan `debug=True` di server publik.

## Variabel lingkungan

| Variabel | Default | Keterangan |
| --- | --- | --- |
| `PORT` | `5000` | Port server produksi |
| `HOST` | `127.0.0.1` | Host saat `python app.py` |
| `FLASK_DEBUG` | `0` | `1` untuk mode debug Flask |

## Struktur singkat

- `app.py` — routing Flask (`/`, `/api/solve`, `/api/contoh`, `/healthz`, `/sw.js`).
- `core/` — parser, validator, solver limit dan generator langkah.
- `data/` — bank contoh soal.
- `templates/index.html` — halaman utama.
- `static/` — CSS, JS, KaTeX lokal, ikon, manifest PWA, service worker, jembatan Pyodide.
- `scripts/build_pages.py` — generator folder `docs/` untuk GitHub Pages.
- `docs/` — hasil build statis siap deploy ke GitHub Pages.
- `tests/` — tes unit solver, halaman, API, dan artefak GitHub Pages.

## Keterbatasan

- Cakupan solver mengikuti pola limit aljabar, tak hingga, dan trigonometri yang ditangani `core/`; tidak semua bentuk limit didukung.
- Hasil non-real (misalnya akar negatif di sekitar titik) ditolak dengan pesan kesalahan.
- Mode GitHub Pages mengunduh runtime Pyodide + SymPy (puluhan MB) pada kunjungan pertama; perhitungan di browser bisa lebih lambat daripada server Flask.
- Layanan gratis Render dapat lambat saat cold start karena SymPy berjalan di server.
