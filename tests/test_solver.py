"""Pengujian otomatis untuk solver, parser, validator, dan bank contoh soal.

Cara menjalankan dari folder utama (proyek_kalkulus/):
    python -m unittest discover -s tests -v
atau langsung:
    python tests/test_solver.py
"""

from pathlib import Path
import sys
import unittest

import sympy as sp

# Pastikan folder utama proyek selalu terbaca di sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core import (
    parse_ekspresi,
    parse_nilai_pendekatan,
    selesaikan_limit_tak_hingga,
    selesaikan_limit_trigonometri,
    validasi_ekspresi,
    validasi_pendekatan,
    validasi_variabel,
)
from data import (
    CONTOH_LIMIT_TAK_HINGGA,
    CONTOH_LIMIT_TRIGONOMETRI,
    SEMUA_CONTOH_SOAL,
    ambil_contoh_soal,
    cari_contoh_by_id,
)


def _samakan_hasil(hasil_teks: str, target: str) -> bool:
    """Membandingkan teks hasil solver dengan target (teks langsung atau simbolik)."""
    bersih_hasil = hasil_teks.strip()
    bersih_target = target.strip()
    if bersih_hasil == bersih_target:
        return True

    peta_inf = {
        "∞": sp.oo,
        "oo": sp.oo,
        "+oo": sp.oo,
        "-∞": -sp.oo,
        "-oo": -sp.oo,
    }
    if bersih_hasil in peta_inf and bersih_target in peta_inf:
        return peta_inf[bersih_hasil] == peta_inf[bersih_target]

    try:
        selisih = sp.simplify(sp.sympify(bersih_hasil) - sp.sympify(bersih_target))
        return selisih == 0
    except Exception:
        return False


class TestValidator(unittest.TestCase):
    """Pengujian keamanan dan validitas input."""

    def test_variabel_valid_dan_tidak_valid(self) -> None:
        for var in ("x", "y", "t", "n", "u"):
            ok, err = validasi_variabel(var)
            self.assertTrue(ok, f"Variabel '{var}' seharusnya valid (error: {err})")

        for var_salah in ("", "   ", "k", "x1", "sin"):
            ok, err = validasi_variabel(var_salah)
            self.assertFalse(ok, f"Variabel '{var_salah}' seharusnya ditolak")
            self.assertIsNotNone(err)

    def test_ekspresi_berbahaya_dan_rusak_ditolak(self) -> None:
        kasus_ditolak = [
            "",
            "   ",
            "__import__('os').system('ls')",
            "eval('1+1')",
            "(sin(x) + 1",
            "sin()",
            "x @ 2",
        ]
        for teks in kasus_ditolak:
            ok, err = validasi_ekspresi(teks, variabel="x")
            self.assertFalse(ok, f"Input '{teks}' seharusnya ditolak")
            self.assertIsNotNone(err)

    def test_pendekatan_valid_dan_kosong(self) -> None:
        ok_empty, err_empty = validasi_pendekatan("", mode="trigonometri")
        self.assertFalse(ok_empty)
        self.assertIsNotNone(err_empty)

        ok_valid, err_valid = validasi_pendekatan("oo", mode="tak_hingga")
        self.assertTrue(ok_valid, f"Error tidak terduga: {err_valid}")


class TestParser(unittest.TestCase):
    """Pengujian normalisasi notasi matematika (pangkat, akar, trig, tak hingga)."""

    def test_parse_ekspresi_umum(self) -> None:
        expr, var = parse_ekspresi("sin^2(3x) + sqrt(4x^2 + 1)", variabel="x")
        self.assertEqual(str(var), "x")
        self.assertEqual(
            sp.simplify(expr - (sp.sin(3 * var) ** 2 + sp.sqrt(4 * var**2 + 1))),
            0,
        )

        expr_id, var_id = parse_ekspresi("tg(2x) + akar(x)", variabel="x")
        self.assertEqual(
            sp.simplify(expr_id - (sp.tan(2 * var_id) + sp.sqrt(var_id))),
            0,
        )

    def test_parse_nilai_pendekatan(self) -> None:
        self.assertEqual(parse_nilai_pendekatan("oo", mode="tak_hingga"), sp.oo)
        self.assertEqual(parse_nilai_pendekatan("-∞", mode="tak_hingga"), -sp.oo)
        self.assertEqual(parse_nilai_pendekatan("pi/4", mode="trigonometri"), sp.pi / 4)
        self.assertEqual(parse_nilai_pendekatan("0", mode="trigonometri"), 0)


class TestBankContohSoal(unittest.TestCase):
    """Memastikan seluruh contoh soal di data/contoh_soal.py selesai dengan hasil tepat."""

    def test_jumlah_dan_fungsi_helper_data(self) -> None:
        self.assertGreaterEqual(len(CONTOH_LIMIT_TAK_HINGGA), 8)
        self.assertGreaterEqual(len(CONTOH_LIMIT_TRIGONOMETRI), 8)
        self.assertEqual(
            len(SEMUA_CONTOH_SOAL),
            len(CONTOH_LIMIT_TAK_HINGGA) + len(CONTOH_LIMIT_TRIGONOMETRI),
        )
        self.assertIn("tak_hingga", ambil_contoh_soal("tak_hingga"))
        self.assertIn("trigonometri", ambil_contoh_soal("trigonometri"))
        self.assertIsNotNone(cari_contoh_by_id("inf-1"))
        self.assertIsNotNone(cari_contoh_by_id("trig-1"))
        self.assertIsNone(cari_contoh_by_id("tidak-ada"))

    def test_semua_contoh_limit_tak_hingga(self) -> None:
        for soal in CONTOH_LIMIT_TAK_HINGGA:
            with self.subTest(id=soal["id"], ekspresi=soal["ekspresi"]):
                hasil = selesaikan_limit_tak_hingga(
                    soal["ekspresi"],
                    titik_str=soal["titik"],
                    variabel_str=soal["variabel"],
                )
                self.assertTrue(hasil["berhasil"], f"Gagal pada {soal['id']}: {hasil['error']}")
                self.assertGreater(len(hasil["langkah"]), 0, f"Langkah kosong pada {soal['id']}")
                self.assertTrue(
                    _samakan_hasil(hasil["hasil_teks"], soal["hasil_diharapkan"]),
                    f"{soal['id']}: dapat '{hasil['hasil_teks']}', diharapkan '{soal['hasil_diharapkan']}'",
                )

    def test_semua_contoh_limit_trigonometri(self) -> None:
        for soal in CONTOH_LIMIT_TRIGONOMETRI:
            with self.subTest(id=soal["id"], ekspresi=soal["ekspresi"]):
                hasil = selesaikan_limit_trigonometri(
                    soal["ekspresi"],
                    titik_str=soal["titik"],
                    variabel_str=soal["variabel"],
                )
                self.assertTrue(hasil["berhasil"], f"Gagal pada {soal['id']}: {hasil['error']}")
                self.assertGreater(len(hasil["langkah"]), 0, f"Langkah kosong pada {soal['id']}")
                self.assertTrue(
                    _samakan_hasil(hasil["hasil_teks"], soal["hasil_diharapkan"]),
                    f"{soal['id']}: dapat '{hasil['hasil_teks']}', diharapkan '{soal['hasil_diharapkan']}'",
                )


class TestKasusKhusus(unittest.TestCase):
    """Pengujian kasus tepi: substitusi langsung, osilasi, tidak ada, variabel lain, & error."""

    def test_limit_trigonometri_substitusi_langsung(self) -> None:
        hasil = selesaikan_limit_trigonometri("cos(x)", titik_str="0", variabel_str="x")
        self.assertTrue(hasil["berhasil"])
        self.assertTrue(_samakan_hasil(hasil["hasil_teks"], "1"))
        self.assertGreater(len(hasil["langkah"]), 0)

    def test_limit_trigonometri_berosilasi_tak_hingga(self) -> None:
        hasil = selesaikan_limit_trigonometri("sin(x)", titik_str="oo", variabel_str="x")
        self.assertTrue(hasil["berhasil"])
        self.assertIn("berosilasi", hasil["hasil_teks"].lower())

    def test_limit_trigonometri_tidak_ada_kiri_kanan_beda(self) -> None:
        hasil = selesaikan_limit_trigonometri("1/sin(x)", titik_str="0", variabel_str="x")
        self.assertTrue(hasil["berhasil"])
        self.assertEqual(hasil["hasil_teks"], "Tidak ada")

    def test_limit_tak_hingga_variabel_selain_x(self) -> None:
        hasil = selesaikan_limit_tak_hingga("(4t^2 - 1)/(2t^2 + 3)", titik_str="oo", variabel_str="t")
        self.assertTrue(hasil["berhasil"])
        self.assertTrue(_samakan_hasil(hasil["hasil_teks"], "2"))

    def test_input_tidak_valid_mengembalikan_berhasil_false(self) -> None:
        hasil_trig = selesaikan_limit_trigonometri("eval(x)", titik_str="0", variabel_str="x")
        self.assertFalse(hasil_trig["berhasil"])
        self.assertIsNotNone(hasil_trig["error"])

        hasil_inf = selesaikan_limit_tak_hingga("(sin(x)", titik_str="oo", variabel_str="x")
        self.assertFalse(hasil_inf["berhasil"])
        self.assertIsNotNone(hasil_inf["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
