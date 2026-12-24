"""Kumpulan contoh soal Limit Fungsi Tak Hingga dan Limit Fungsi Trigonometri."""

from typing import Any, Dict, List, Optional

CONTOH_LIMIT_TAK_HINGGA: List[Dict[str, str]] = [
    {
        "id": "inf-1",
        "jenis": "tak_hingga",
        "judul": "Pecahan Polinomial (Derajat Sama)",
        "ekspresi": "(3x^2 + 2x - 1)/(2x^2 - x + 5)",
        "titik": "oo",
        "variabel": "x",
        "label_tampilan": "lim (x→∞) (3x² + 2x - 1)/(2x² - x + 5)",
        "hasil_diharapkan": "3/2",
    },
    {
        "id": "inf-2",
        "jenis": "tak_hingga",
        "judul": "Pecahan Polinomial (Pembilang lebih kecil)",
        "ekspresi": "(5x + 1)/(x^2 - 4)",
        "titik": "oo",
        "variabel": "x",
        "label_tampilan": "lim (x→∞) (5x + 1)/(x² - 4)",
        "hasil_diharapkan": "0",
    },
    {
        "id": "inf-3",
        "jenis": "tak_hingga",
        "judul": "Pecahan Polinomial (Pembilang lebih besar, -∞)",
        "ekspresi": "(2x^3 - x)/(x^2 + 1)",
        "titik": "-oo",
        "variabel": "x",
        "label_tampilan": "lim (x→-∞) (2x³ - x)/(x² + 1)",
        "hasil_diharapkan": "-∞",
    },
    {
        "id": "inf-4",
        "jenis": "tak_hingga",
        "judul": "Selisih Akar (x → +∞)",
        "ekspresi": "sqrt(x^2 + 4x + 1) - sqrt(x^2 - 2x + 3)",
        "titik": "oo",
        "variabel": "x",
        "label_tampilan": "lim (x→∞) √(x² + 4x + 1) - √(x² - 2x + 3)",
        "hasil_diharapkan": "3",
    },
    {
        "id": "inf-5",
        "jenis": "tak_hingga",
        "judul": "Selisih Akar (x → -∞)",
        "ekspresi": "sqrt(x^2 + 4x + 1) - sqrt(x^2 - 2x + 3)",
        "titik": "-oo",
        "variabel": "x",
        "label_tampilan": "lim (x→-∞) √(x² + 4x + 1) - √(x² - 2x + 3)",
        "hasil_diharapkan": "-3",
    },
    {
        "id": "inf-6",
        "jenis": "tak_hingga",
        "judul": "Selisih Akar dengan Polinomial",
        "ekspresi": "sqrt(4x^2 + 6x) - 2x",
        "titik": "oo",
        "variabel": "x",
        "label_tampilan": "lim (x→∞) √(4x² + 6x) - 2x",
        "hasil_diharapkan": "3/2",
    },
    {
        "id": "inf-7",
        "jenis": "tak_hingga",
        "judul": "Pecahan Akar (x → -∞)",
        "ekspresi": "sqrt(4x^2 + 1)/(x - 3)",
        "titik": "-oo",
        "variabel": "x",
        "label_tampilan": "lim (x→-∞) √(4x² + 1)/(x - 3)",
        "hasil_diharapkan": "-2",
    },
    {
        "id": "inf-8",
        "jenis": "tak_hingga",
        "judul": "Teorema Apit (Trigonometri di Tak Hingga)",
        "ekspresi": "sin(x)/x",
        "titik": "oo",
        "variabel": "x",
        "label_tampilan": "lim (x→∞) sin(x)/x",
        "hasil_diharapkan": "0",
    },
]

CONTOH_LIMIT_TRIGONOMETRI: List[Dict[str, str]] = [
    {
        "id": "trig-1",
        "jenis": "trigonometri",
        "judul": "Sifat Dasar Sinus",
        "ekspresi": "sin(3x)/(2x)",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) sin(3x)/(2x)",
        "hasil_diharapkan": "3/2",
    },
    {
        "id": "trig-2",
        "jenis": "trigonometri",
        "judul": "Perbandingan Tangen dan Sinus",
        "ekspresi": "tan(4x)/sin(2x)",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) tan(4x)/sin(2x)",
        "hasil_diharapkan": "2",
    },
    {
        "id": "trig-3",
        "jenis": "trigonometri",
        "judul": "Pangkat Sinus",
        "ekspresi": "sin^2(3x)/(x*tan(2x))",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) sin²(3x)/(x·tan(2x))",
        "hasil_diharapkan": "9/2",
    },
    {
        "id": "trig-4",
        "jenis": "trigonometri",
        "judul": "Identitas Setengah Sudut Kosinus",
        "ekspresi": "(1 - cos(4x))/x^2",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) (1 - cos(4x))/x²",
        "hasil_diharapkan": "8",
    },
    {
        "id": "trig-5",
        "jenis": "trigonometri",
        "judul": "Selisih Kosinus",
        "ekspresi": "(cos(2x) - cos(6x))/x^2",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) (cos(2x) - cos(6x))/x²",
        "hasil_diharapkan": "16",
    },
    {
        "id": "trig-6",
        "jenis": "trigonometri",
        "judul": "Pengurangan Tangen dan Sinus",
        "ekspresi": "(tan(x) - sin(x))/x^3",
        "titik": "0",
        "variabel": "x",
        "label_tampilan": "lim (x→0) (tan(x) - sin(x))/x³",
        "hasil_diharapkan": "1/2",
    },
    {
        "id": "trig-7",
        "jenis": "trigonometri",
        "judul": "Pergeseran Titik (x → 2)",
        "ekspresi": "sin(x - 2)/(x^2 - 4)",
        "titik": "2",
        "variabel": "x",
        "label_tampilan": "lim (x→2) sin(x - 2)/(x² - 4)",
        "hasil_diharapkan": "1/4",
    },
    {
        "id": "trig-8",
        "jenis": "trigonometri",
        "judul": "Sudut Istimewa (Aturan L'Hôpital)",
        "ekspresi": "cos(2x)/(cos(x) - sin(x))",
        "titik": "pi/4",
        "variabel": "x",
        "label_tampilan": "lim (x→π/4) cos(2x)/(cos(x) - sin(x))",
        "hasil_diharapkan": "sqrt(2)",
    },
]

SEMUA_CONTOH_SOAL: List[Dict[str, str]] = (
    CONTOH_LIMIT_TAK_HINGGA + CONTOH_LIMIT_TRIGONOMETRI
)


def ambil_contoh_soal(jenis: Optional[str] = None) -> Dict[str, Any]:
    """Mengembalikan daftar contoh soal berdasarkan kategori ('tak_hingga' / 'trigonometri')."""
    if jenis == "tak_hingga":
        return {"tak_hingga": CONTOH_LIMIT_TAK_HINGGA}
    if jenis == "trigonometri":
        return {"trigonometri": CONTOH_LIMIT_TRIGONOMETRI}
    return {
        "tak_hingga": CONTOH_LIMIT_TAK_HINGGA,
        "trigonometri": CONTOH_LIMIT_TRIGONOMETRI,
    }


def cari_contoh_by_id(soal_id: str) -> Optional[Dict[str, str]]:
    """Mencari satu contoh soal berdasarkan ID-nya."""
    for soal in SEMUA_CONTOH_SOAL:
        if soal["id"] == soal_id:
            return soal
    return None
