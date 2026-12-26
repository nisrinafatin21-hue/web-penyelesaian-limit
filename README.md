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

## Deploy ke GitHub Pages + API Vercel (disarankan)

Frontend statis di GitHub Pages (`docs/`), perhitungan limit di API Flask pada Vercel serverless. Halaman termuat instan dan solver tetap memakai SymPy yang sama.

1. Buka https://vercel.com → **Add New** → **Project** → import repo GitHub `nisrinafatin21-hue/LimitSolution-v2.0`.
2. Biarkan Framework Preset terdeteksi **Flask**, Root Directory `./`, lalu klik **Deploy**. Konfigurasi ada di `vercel.json` dan `.python-version` (Python 3.12).
3. Setelah selesai, salin URL produksi Vercel, misalnya `https://limit-solution-v2-0.vercel.app`. Cek `https://<url-vercel>/healthz` harus mengembalikan `{"status":"ok"}`.
4. Isi `pages.config.json`:
   ```json
   { "api_base": "https://<url-vercel>" }
   ```
5. Bangun ulang situs statis, lalu commit dan push `docs/` beserta `pages.config.json`:
   ```powershell
   python -B scripts/build_pages.py
   git add docs pages.config.json
   git commit -m "Arahkan GitHub Pages ke API Vercel"
   git push origin fitur-baru
   ```
6. GitHub Pages (branch `fitur-baru`, folder `/docs`) otomatis deploy ulang ke `https://nisrinafatin21-hue.github.io/LimitSolution-v2.0/`.

CORS API diatur di `app.py` (default `*`; batasi lewat env `CORS_ORIGINS` bila perlu). Jika `api_base` kosong, `scripts/build_pages.py` memakai fallback Pyodide yang berjalan di browser — muat awal berat (~25 MB), jadi tidak disarankan.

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
| `CORS_ORIGINS` | `*` | Origin yang diizinkan memanggil API, pisahkan dengan koma (mis. `https://nisrinafatin21-hue.github.io`) |

## Struktur singkat

- `app.py` — routing Flask (`/`, `/api/solve`, `/api/contoh`, `/healthz`, `/sw.js`) + header CORS.
- `core/` — parser, validator, solver limit dan generator langkah.
- `data/` — bank contoh soal.
- `templates/index.html` — halaman utama.
- `static/` — CSS, JS, KaTeX lokal, ikon, manifest PWA, service worker, jembatan Pyodide.
- `scripts/build_pages.py` — generator folder `docs/` untuk GitHub Pages (mode API atau Pyodide).
- `pages.config.json` — URL API backend untuk build GitHub Pages.
- `vercel.json`, `.python-version` — konfigurasi deploy API Flask ke Vercel.
- `docs/` — hasil build statis siap deploy ke GitHub Pages.
- `tests/` — tes unit solver, halaman, API, CORS, dan artefak GitHub Pages.

## Keterbatasan

- Cakupan solver mengikuti pola limit aljabar, tak hingga, dan trigonometri yang ditangani `core/`; tidak semua bentuk limit didukung.
- Hasil non-real (misalnya akar negatif di sekitar titik) ditolak dengan pesan kesalahan.
- Mode GitHub Pages + Vercel membutuhkan koneksi ke API Vercel; cold start serverless bisa beberapa detik saat jarang dipakai.
- Fallback Pyodide (bila `api_base` kosong) mengunduh runtime + SymPy (puluhan MB) pada kunjungan pertama.
- Layanan gratis Render dapat lambat saat cold start karena SymPy berjalan di server.
