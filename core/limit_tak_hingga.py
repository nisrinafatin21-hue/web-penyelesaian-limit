"""Solver dan generator langkah penyelesaian untuk Limit Fungsi di Tak Hingga."""

from typing import Any, Dict, List, Optional, Tuple

import sympy as sp
from sympy.calculus.util import AccumBounds

from .parser import parse_ekspresi, parse_nilai_pendekatan


def _buat_langkah(judul: str, penjelasan: str, rumus_latex: str) -> Dict[str, str]:
    return {
        "judul": judul,
        "penjelasan": penjelasan,
        "rumus_latex": rumus_latex,
    }


def _format_hasil(nilai: sp.Expr) -> Tuple[str, str]:
    if isinstance(nilai, AccumBounds):
        lo, hi = sp.latex(nilai.min), sp.latex(nilai.max)
        return (
            r"\text{Tidak ada (berosilasi di antara } " + lo + r" \text{ dan } " + hi + r")",
            f"Tidak ada (berosilasi di antara {nilai.min} dan {nilai.max})",
        )
    if nilai is sp.nan or nilai is sp.zoo:
        return r"\text{Tidak terdefinisi / Tidak ada}", "Tidak terdefinisi / Tidak ada"
    if nilai is sp.oo:
        return r"\infty", "∞"
    if nilai is -sp.oo:
        return r"-\infty", "-∞"

    sederhana = sp.simplify(nilai)
    return sp.latex(sederhana), str(sederhana)


def _mengandung_akar(expr: sp.Expr) -> bool:
    """Memeriksa apakah ekspresi memuat akar kuadrat (pangkat 1/2 atau -1/2)."""
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow) and node.exp in (sp.Rational(1, 2), sp.Rational(-1, 2)):
            return True
    return False


def _mengandung_trig(expr: sp.Expr) -> bool:
    """Memeriksa apakah ekspresi memuat fungsi trigonometri."""
    return expr.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)


def _derajat_dominan_polinomial(expr: sp.Expr, var: sp.Symbol) -> Optional[Tuple[int, sp.Expr]]:
    """Mengembalikan (derajat, koefisien_tertinggi) jika expr adalah polinomial dalam var."""
    try:
        if not expr.is_polynomial(var):
            return None
        poli = sp.Poly(expr, var)
        return int(poli.degree()), poli.LC()
    except Exception:
        return None


def _ekstrak_dua_suku_akar(expr: sp.Expr, var: sp.Symbol) -> Optional[Tuple[sp.Expr, sp.Expr]]:
    """Mencari bentuk A - B dengan minimal satu suku berupa akar kuadrat."""
    if not isinstance(expr, sp.Add):
        return None

    suku_pos: List[sp.Expr] = []
    suku_neg: List[sp.Expr] = []

    for suku in expr.args:
        if not suku.has(var):
            suku_pos.append(suku)
            continue
        koef, _ = suku.as_coeff_Mul()
        if koef.is_negative:
            suku_neg.append(-suku)
        else:
            suku_pos.append(suku)

    if suku_pos and suku_neg:
        a = sp.Add(*suku_pos)
        b = sp.Add(*suku_neg)
        if _mengandung_akar(a) or _mengandung_akar(b):
            return a, b
    return None


def _langkah_rasionalisasi(
    expr: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah perkalian sekawan untuk bentuk tak tentu ∞ - ∞ yang memuat akar."""
    pasangan = _ekstrak_dua_suku_akar(expr, var)
    if pasangan is None:
        return None

    a, b = pasangan
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    try:
        lim_a = sp.limit(a, var, titik)
        lim_b = sp.limit(b, var, titik)
    except Exception:
        return None

    if not (lim_a is sp.oo and lim_b is sp.oo):
        return None

    num_raw = sp.expand(a**2 - b**2)
    den_raw = a + b
    sekawan_expr = a + b
    eksp_awal_latex = rf"{sp.latex(a)} - {sp.latex(b)}"

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi bentuk tak tentu ∞ − ∞",
            f"Saat {var} → {titik_latex}, kedua suku masing-masing membesar menuju ∞ sehingga selisihnya "
            "menghasilkan bentuk tak tentu ∞ − ∞.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \left({eksp_awal_latex}\right) \longrightarrow \infty - \infty",
        ),
        _buat_langkah(
            "Kalikan dengan bentuk sekawan",
            "Kalikan pembilang dan penyebut dengan sekawannya, lalu gunakan identitas (A − B)(A + B) = A² − B².",
            rf"\lim_{{{var_latex} \to {titik_latex}}} "
            rf"\left({eksp_awal_latex}\right) \cdot \frac{{{sp.latex(sekawan_expr)}}}{{{sp.latex(sekawan_expr)}}} "
            rf"= \lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sp.latex(den_raw)}}}",
        ),
    ]

    if titik is -sp.oo:
        info_pangkat = (
            f"Karena {var} → −∞ (bernilai negatif), berlaku √({var}²) = |{var}| = −{var}, "
            f"sehingga saat dibagi {var}, setiap suku √({var}² + …)/{var} menuju −1."
        )
    else:
        info_pangkat = (
            f"Karena {var} → +∞ (bernilai positif), berlaku √({var}²) = {var}. "
            f"Bagi pembilang dan penyebut dengan pangkat tertinggi dari {var}."
        )

    info_deg = _derajat_dominan_polinomial(num_raw, var)
    if info_deg is not None and info_deg[0] >= 1:
        p = info_deg[0]
        pembagi = var**p
        num_bagi = sp.expand(num_raw / pembagi)
        langkah.append(
            _buat_langkah(
                f"Bagi pembilang dan penyebut dengan {var}^{p}" if p > 1 else f"Bagi pembilang dan penyebut dengan {var}",
                f"{info_pangkat} Setiap suku berbentuk konstanta/{var}ⁿ akan menuju 0 saat {var} → {titik_latex}.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} "
                rf"\frac{{{sp.latex(num_bagi)}}}{{\frac{{{sp.latex(den_raw)}}}{{{sp.latex(pembagi)}}}}} = {hasil_latex}",
            )
        )
    else:
        langkah.append(
            _buat_langkah(
                "Bagi pembilang dan penyebut dengan pangkat tertinggi",
                f"{info_pangkat} Setelah menyederhanakan suku yang menuju 0, diperoleh hasil akhir:",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sp.latex(den_raw)}}} = {hasil_latex}",
            )
        )

    return langkah


def _langkah_pecahan_polinomial(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah pembagian dengan pangkat tertinggi untuk pecahan polinomial."""
    info_num = _derajat_dominan_polinomial(num, var)
    info_den = _derajat_dominan_polinomial(den, var)
    if info_num is None or info_den is None:
        return None

    deg_num, lc_num = info_num
    deg_den, lc_den = info_den
    if deg_den == 0 and deg_num == 0:
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    p = max(deg_num, deg_den)
    pembagi = var**p
    pembagi_label = f"{var}^{p}" if p > 1 else f"{var}"
    num_bagi = sp.expand(num / pembagi)
    den_bagi = sp.expand(den / pembagi)

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi derajat tertinggi pembilang dan penyebut",
            f"Derajat tertinggi pembilang adalah {deg_num} (koefisien utama {lc_num}) "
            f"dan derajat tertinggi penyebut adalah {deg_den} (koefisien utama {lc_den}).",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
        ),
        _buat_langkah(
            f"Bagi pembilang dan penyebut dengan {pembagi_label}",
            f"Bagi setiap suku pada pembilang dan penyebut dengan pangkat tertinggi ({pembagi_label}), "
            f"lalu gunakan sifat lim ({var} → {titik_latex}) k/{var}ⁿ = 0 untuk n > 0.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_bagi)}}}{{{sp.latex(den_bagi)}}}",
        ),
    ]

    if deg_num < deg_den:
        alasan = (
            f"Karena derajat pembilang ({deg_num}) < derajat penyebut ({deg_den}), "
            "pembilang menuju 0 sedangkan penyebut menuju konstanta tak nol sehingga limitnya 0."
        )
        rumus_akhir = rf"\frac{{0}}{{{sp.latex(lc_den)}}} = 0"
    elif deg_num == deg_den:
        alasan = (
            f"Karena derajat pembilang ({deg_num}) = derajat penyebut ({deg_den}), "
            "hasil limit merupakan perbandingan koefisien pangkat tertingginya."
        )
        rumus_akhir = rf"\frac{{{sp.latex(lc_num)}}}{{{sp.latex(lc_den)}}} = {hasil_latex}"
    else:
        alasan = (
            f"Karena derajat pembilang ({deg_num}) > derajat penyebut ({deg_den}), "
            f"nilai fungsi membesar tanpa batas dengan tanda sesuai suku dominan saat {var} → {titik_latex}."
        )
        rumus_akhir = rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} = {hasil_latex}"

    langkah.append(_buat_langkah("Simpulkan hasil limit", alasan, rumus_akhir))
    return langkah


def _langkah_pecahan_akar(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah untuk pecahan yang memuat akar kuadrat (memperhatikan |x| saat x -> -∞)."""
    if not (_mengandung_akar(num) or _mengandung_akar(den)):
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    if titik is -sp.oo:
        catatan_tanda = (
            f"Perhatikan bahwa saat {var} → −∞ (negatif), nilai √({var}²) = |{var}| = −{var}. "
            f"Jadi saat memasukkan pembagi 1/{var} ke dalam akar atau mengeluarkan {var}² dari akar, tanda negatif muncul."
        )
    else:
        catatan_tanda = (
            f"Karena {var} → +∞ (positif), berlaku √({var}²) = |{var}| = {var}. "
            "Keluarkan faktor pangkat tertinggi dari dalam akar, lalu bagi pembilang dan penyebut."
        )

    return [
        _buat_langkah(
            "Identifikasi bentuk pecahan dengan akar",
            catatan_tanda,
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
        ),
        _buat_langkah(
            "Bagi dengan pangkat tertinggi dan evaluasi",
            f"Setelah membagi pembilang dan penyebut dengan pangkat dominan, semua suku berbentuk k/{var}ⁿ "
            f"menuju 0 saat {var} → {titik_latex}, sehingga diperoleh:",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} = {hasil_latex}",
        ),
    ]


def selesaikan_limit_tak_hingga(
    ekspresi_str: str,
    titik_str: str = "oo",
    variabel_str: str = "x",
) -> Dict[str, Any]:
    """Menyelesaikan limit fungsi di tak hingga secara langkah demi langkah."""
    try:
        expr, var = parse_ekspresi(ekspresi_str, variabel=variabel_str)
        titik = parse_nilai_pendekatan(titik_str, mode="tak_hingga")
    except ValueError as err:
        return {
            "berhasil": False,
            "jenis": "Limit Tak Hingga",
            "soal_latex": "",
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": str(err),
        }

    if titik not in (sp.oo, -sp.oo):
        return {
            "berhasil": False,
            "jenis": "Limit Tak Hingga",
            "soal_latex": "",
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": "Untuk Limit Tak Hingga, nilai pendekatan harus berupa oo (+∞) atau -oo (-∞).",
        }

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    soal_latex = rf"\lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(expr)}\right)"

    try:
        hasil_akhir = sp.limit(expr, var, titik)
    except Exception as exc:
        return {
            "berhasil": False,
            "jenis": "Limit Tak Hingga",
            "soal_latex": soal_latex,
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": f"Gagal menghitung limit secara simbolik: {exc}",
        }

    hasil_latex, hasil_teks = _format_hasil(hasil_akhir)

    # 1. Coba pola selisih akar (bentuk tak tentu ∞ - ∞) -> rasionalisasi sekawan
    langkah_akar_selisih = _langkah_rasionalisasi(expr, var, titik, hasil_latex)
    if langkah_akar_selisih:
        return {
            "berhasil": True,
            "jenis": "Limit Tak Hingga",
            "soal_latex": soal_latex,
            "hasil_latex": hasil_latex,
            "hasil_teks": hasil_teks,
            "langkah": langkah_akar_selisih,
            "error": None,
        }

    num, den = sp.fraction(sp.together(expr))

    # 2. Coba pola pecahan polinomial -> bagi pangkat tertinggi
    if den != 1:
        langkah_poli = _langkah_pecahan_polinomial(num, den, var, titik, hasil_akhir, hasil_latex)
        if langkah_poli:
            return {
                "berhasil": True,
                "jenis": "Limit Tak Hingga",
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": langkah_poli,
                "error": None,
            }

        # 3. Coba pola pecahan dengan akar (mis. sqrt(4x^2+1)/(x-3))
        langkah_pecahan_ak = _langkah_pecahan_akar(num, den, var, titik, hasil_latex)
        if langkah_pecahan_ak:
            return {
                "berhasil": True,
                "jenis": "Limit Tak Hingga",
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": langkah_pecahan_ak,
                "error": None,
            }

    # 4. Kasus trigonometri di tak hingga (Teorema Apit atau osilasi)
    if _mengandung_trig(expr):
        if isinstance(hasil_akhir, AccumBounds):
            langkah = [
                _buat_langkah(
                    "Evaluasi perilaku osilasi",
                    f"Saat {var} → {titik_latex}, fungsi trigonometri terus berosilasi sehingga tidak menuju satu nilai tetap.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            ]
        elif hasil_akhir == 0 and den != 1:
            langkah = [
                _buat_langkah(
                    "Terapkan Teorema Apit (Squeeze Theorem)",
                    "Fungsi sinus/kosinus selalu terbatas pada interval [−1, 1], sedangkan penyebut membesar tanpa batas.",
                    rf"\frac{{-1}}{{|{sp.latex(den)}|}} \le \frac{{{sp.latex(num)}}}{{|{sp.latex(den)}|}} \le \frac{{1}}{{|{sp.latex(den)}|}}",
                ),
                _buat_langkah(
                    "Ambil limit di kedua batas",
                    f"Saat {var} → {titik_latex}, batas kiri dan batas kanan sama-sama menuju 0, sehingga limit fungsi bernilai 0.",
                    rf"{soal_latex} = 0",
                ),
            ]
        else:
            langkah = [
                _buat_langkah(
                    "Evaluasi limit fungsi trigonometri di tak hingga",
                    "Gunakan sifat keterbatasan fungsi trigonometri dan analisis simbolik untuk menentukan nilainya.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            ]
        return {
            "berhasil": True,
            "jenis": "Limit Tak Hingga",
            "soal_latex": soal_latex,
            "hasil_latex": hasil_latex,
            "hasil_teks": hasil_teks,
            "langkah": langkah,
            "error": None,
        }

    # 5. Fallback umum (polinomial tunggal, eksponensial, logaritma, dll.)
    langkah = [
        _buat_langkah(
            "Analisis suku dominan saat menuju tak hingga",
            f"Perhatikan suku dengan pertumbuhan paling cepat ketika {var} → {titik_latex}.",
            rf"{soal_latex}",
        ),
        _buat_langkah(
            "Evaluasi hasil limit",
            "Berdasarkan penyederhanaan simbolik, diperoleh hasil akhir:",
            rf"{soal_latex} = {hasil_latex}",
        ),
    ]
    return {
        "berhasil": True,
        "jenis": "Limit Tak Hingga",
        "soal_latex": soal_latex,
        "hasil_latex": hasil_latex,
        "hasil_teks": hasil_teks,
        "langkah": langkah,
        "error": None,
    }
