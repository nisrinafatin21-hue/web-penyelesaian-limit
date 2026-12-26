import json
import unittest

import app as web


class TestHalamanDanAset(unittest.TestCase):
    def setUp(self) -> None:
        self.client = web.app.test_client()

    def test_beranda_judul_dan_aset_lokal(self) -> None:
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn("<title>LimitSolution</title>", html)
        self.assertNotIn("cdn.jsdelivr.net", html)
        self.assertIn("/static/vendor/katex/katex.min.js", html)
        self.assertIn("/static/vendor/katex/katex.min.css", html)
        self.assertIn("/static/manifest.webmanifest", html)

    def test_manifest_pwa_valid(self) -> None:
        resp = self.client.get("/static/manifest.webmanifest")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.get_data(as_text=True))
        self.assertEqual(data["name"], "LimitSolution")
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(len(data["icons"]), 2)

    def test_service_worker_dan_ikon(self) -> None:
        sw = self.client.get("/sw.js")
        self.assertEqual(sw.status_code, 200)
        self.assertEqual(sw.headers.get("Service-Worker-Allowed"), "/")
        for path in ("/static/icons/icon-192.png", "/static/icons/icon-512.png"):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_katex_lokal_dan_healthz(self) -> None:
        self.assertEqual(self.client.get("/static/vendor/katex/katex.min.js").status_code, 200)
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()["status"], "ok")

    def test_api_solve_tetap_berfungsi(self) -> None:
        resp = self.client.post(
            "/api/solve",
            json={
                "jenis": "tak_hingga",
                "ekspresi": "(3x^2 + 2x - 1)/(2x^2 - x + 5)",
                "titik": "oo",
                "variabel": "x",
            },
            headers={"Origin": "https://nisrinafatin21-hue.github.io"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
        data = resp.get_json()
        self.assertTrue(data["berhasil"])
        self.assertEqual(data["hasil_teks"], "3/2")

    def test_preflight_cors_untuk_github_pages(self) -> None:
        resp = self.client.options(
            "/api/solve",
            headers={
                "Origin": "https://nisrinafatin21-hue.github.io",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        self.assertIn(resp.status_code, (200, 204))
        self.assertEqual(resp.headers.get("Access-Control-Allow-Origin"), "*")
        self.assertIn("POST", resp.headers.get("Access-Control-Allow-Methods", ""))
        self.assertIn("Content-Type", resp.headers.get("Access-Control-Allow-Headers", ""))

    def test_healthz_untuk_cek_vercel(self) -> None:
        resp = self.client.get("/healthz")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json(), {"status": "ok"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
