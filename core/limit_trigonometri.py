"""Solver dan generator langkah penyelesaian untuk Limit Fungsi Trigonometri."""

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


def _format_batas(nilai: sp.Expr) -> Tuple[str, str]:
    if nilai is sp.oo:
        return r"\infty", "∞"
    if nilai is -sp.oo:
        return r"-\infty", "-∞"
    return sp.latex(nilai), str(nilai)


def _format_hasil(nilai: sp.Expr) -> Tuple[str, str]:
    if isinstance(nilai, AccumBounds):
        lo_latex, lo_teks = _format_batas(nilai.min)
        hi_latex, hi_teks = _format_batas(nilai.max)
        return (
            r"\text{Tidak ada (berosilasi di antara } " + lo_latex + r" \text{ dan } " + hi_latex + r")",
            f"Tidak ada (berosilasi di antara {lo_teks} dan {hi_teks})",
        )
    if nilai is sp.nan or nilai is sp.zoo:
        return r"\text{Tidak terdefinisi / Tidak ada}", "Tidak terdefinisi / Tidak ada"
    if nilai is sp.oo:
        return r"\infty", "∞"
    if nilai is -sp.oo:
        return r"-\infty", "-∞"

    sederhana = sp.simplify(nilai)
    return sp.latex(sederhana), str(sederhana)


def _teks_expr(expr: sp.Expr) -> str:
    """Format ekspresi ringkas agar mudah dibaca di teks penjelasan (bukan LaTeX)."""
    return str(expr).replace("**", "^").replace("*", "·")


def _format_jumlah_latex(daftar_ekspresi: List[sp.Expr]) -> str:
    """Menggabungkan daftar suku ke LaTeX dengan tanda '+'/'-' yang rapi."""
    bagian: List[str] = []
    for idx, expr in enumerate(daftar_ekspresi):
        negatif = expr.could_extract_minus_sign()
        abs_expr = -expr if negatif else expr
        abs_latex = sp.latex(abs_expr)
        if negatif and isinstance(abs_expr, sp.Add):
            abs_latex = rf"\left({abs_latex}\right)"
        if idx == 0:
            bagian.append(f"-{abs_latex}" if negatif else abs_latex)
        else:
            bagian.append(f"- {abs_latex}" if negatif else f"+ {abs_latex}")
    return " ".join(bagian)


def _limit_sama(kiri: Any, kanan: Any) -> bool:
    """Membandingkan dua nilai limit secara aman (termasuk bentuk akar berbeda)."""
    if kiri == kanan:
        return True
    if isinstance(kiri, AccumBounds) or isinstance(kanan, AccumBounds):
        return False
    if any(v in (sp.oo, -sp.oo, sp.zoo, sp.nan) for v in (kiri, kanan)):
        return False
    try:
        return sp.simplify(kiri - kanan) == 0
    except Exception:
        return False


def _substitusi_aman(expr: sp.Expr, var: sp.Symbol, titik: sp.Expr) -> Optional[sp.Expr]:
    """Mencoba substitusi langsung; mengembalikan None jika tak tentu/tak terdefinisi."""
    try:
        nilai = sp.simplify(expr.subs(var, titik))
    except Exception:
        return None
    if nilai in (sp.nan, sp.zoo, sp.oo, -sp.oo) or nilai.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        return None
    return nilai


def _cek_bentuk_nol_per_nol(num: sp.Expr, den: sp.Expr, var: sp.Symbol, titik: sp.Expr) -> bool:
    """Memeriksa apakah substitusi langsung menghasilkan 0/0."""
    n_val = _substitusi_aman(num, var, titik)
    d_val = _substitusi_aman(den, var, titik)
    return n_val == 0 and d_val == 0


def _ubah_kebalikan_trig(expr: sp.Expr) -> sp.Expr:
    """Mengubah cot, csc, dan sec menjadi bentuk sin/cos."""
    return (
        expr.replace(sp.cot, lambda arg: sp.cos(arg) / sp.sin(arg))
        .replace(sp.csc, lambda arg: sp.Integer(1) / sp.sin(arg))
        .replace(sp.sec, lambda arg: sp.Integer(1) / sp.cos(arg))
    )


def _ganti_identitas_cos(expr: sp.Expr) -> Tuple[sp.Expr, Optional[str]]:
    """Menerapkan identitas trigonometri umum untuk bentuk 0/0 yang memuat cos."""
    if not expr.has(sp.cos):
        return expr, None

    a = sp.Wild("a")
    penjelasan: List[str] = []

    def _ubah_node(node: sp.Expr) -> sp.Expr:
        if not isinstance(node, sp.Add):
            return node
        koef, inti = sp.primitive(node)
        if not isinstance(inti, sp.Add):
            return node

        # Pola cos(A) - cos(B) = -2 sin((A+B)/2) sin((A-B)/2)
        suku_cos_pos: List[sp.cos] = []
        suku_cos_neg: List[sp.cos] = []
        sisa: List[sp.Expr] = []
        for t in inti.args:
            if isinstance(t, sp.cos):
                suku_cos_pos.append(t)
            elif t.is_Mul and t.args[0] == -1 and len(t.args) == 2 and isinstance(t.args[1], sp.cos):
                suku_cos_neg.append(t.args[1])
            else:
                sisa.append(t)
        if len(suku_cos_pos) == 1 and len(suku_cos_neg) == 1 and not sisa:
            u = suku_cos_pos[0].args[0]
            v = suku_cos_neg[0].args[0]
            penjelasan.append(
                f"Gunakan identitas selisih kosinus: cos(A) - cos(B) = -2 sin((A+B)/2) sin((A-B)/2) "
                f"untuk cos({_teks_expr(u)}) - cos({_teks_expr(v)})."
            )
            return koef * (-2 * sp.sin((u + v) / 2) * sp.sin((u - v) / 2))

        # Pola 1 - cos(u), cos(u) - 1, 1 - cos²(u), cos²(u) - 1 (termasuk kelipatan konstanta)
        if len(inti.args) == 2:
            if 1 in inti.args:
                lain = [t for t in inti.args if t != 1][0]
                cocok = lain.match(-sp.cos(a))
                if cocok:
                    u = cocok[a]
                    penjelasan.append(
                        f"Gunakan identitas setengah sudut: 1 - cos({_teks_expr(u)}) = 2 sin²({_teks_expr(u / 2)})."
                    )
                    return koef * (2 * sp.sin(u / 2) ** 2)
                cocok_sq = lain.match(-(sp.cos(a) ** 2))
                if cocok_sq:
                    u = cocok_sq[a]
                    penjelasan.append(
                        f"Gunakan identitas Pythagoras: 1 - cos²({_teks_expr(u)}) = sin²({_teks_expr(u)})."
                    )
                    return koef * (sp.sin(u) ** 2)
            if -1 in inti.args:
                lain = [t for t in inti.args if t != -1][0]
                cocok = lain.match(sp.cos(a))
                if cocok:
                    u = cocok[a]
                    penjelasan.append(
                        f"Gunakan identitas setengah sudut: cos({_teks_expr(u)}) - 1 = -2 sin²({_teks_expr(u / 2)})."
                    )
                    return koef * (-2 * sp.sin(u / 2) ** 2)
                cocok_sq = lain.match(sp.cos(a) ** 2)
                if cocok_sq:
                    u = cocok_sq[a]
                    penjelasan.append(
                        f"Gunakan identitas Pythagoras: cos²({_teks_expr(u)}) - 1 = -sin²({_teks_expr(u)})."
                    )
                    return koef * (-(sp.sin(u) ** 2))
        return node

    hasil = expr.replace(lambda n: isinstance(n, sp.Add), _ubah_node)
    if hasil == expr and isinstance(expr, sp.Add):
        difaktor = sp.factor(expr)
        if difaktor != expr:
            hasil_faktor = difaktor.replace(lambda n: isinstance(n, sp.Add), _ubah_node)
            if hasil_faktor != difaktor and penjelasan:
                return hasil_faktor, " ".join(dict.fromkeys(penjelasan))

    if hasil != expr and penjelasan:
        return hasil, " ".join(dict.fromkeys(penjelasan))
    return expr, None


def _ubah_tan_tambah_kurang(
    num: sp.Expr,
    den: sp.Expr,
) -> Tuple[sp.Expr, sp.Expr, Optional[str]]:
    """Ubah tan -> sin/cos pada bentuk penjumlahan/pengurangan di pembilang atau penyebut jika memicu identitas cos."""
    n_cur, d_cur = num, den
    info_gabungan: List[str] = []

    if n_cur.has(sp.tan) and n_cur.is_Add:
        n_sc = n_cur.replace(sp.tan, lambda arg: sp.sin(arg) / sp.cos(arg))
        n_f, d_extra = sp.fraction(sp.together(n_sc))
        n_faktor = sp.factor(n_f)
        n_id, info_n = _ganti_identitas_cos(n_faktor)
        if info_n:
            n_cur, d_cur = n_id, d_cur * d_extra
            info_gabungan.append(info_n)

    if d_cur.has(sp.tan) and d_cur.is_Add:
        d_sc = d_cur.replace(sp.tan, lambda arg: sp.sin(arg) / sp.cos(arg))
        d_f, n_extra = sp.fraction(sp.together(d_sc))
        d_faktor = sp.factor(d_f)
        d_id, info_d = _ganti_identitas_cos(d_faktor)
        if info_d:
            n_cur, d_cur = n_cur * n_extra, d_id
            info_gabungan.append(info_d)

    if info_gabungan:
        return n_cur, d_cur, " ".join(dict.fromkeys(info_gabungan))
    return num, den, None


def _bisa_pakai_ekuivalensi_sin_tan(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    target_akhir: Optional[sp.Expr] = None,
) -> Optional[Tuple[sp.Expr, sp.Expr, sp.Expr, sp.Expr]]:
    """Menerapkan ekuivalensi perkalian sin(g(u)) -> g(u) dan tan(g(u)) -> g(u) saat u -> 0.

    Mengembalikan (num_ekiv, den_ekiv, rasio_sederhana, nilai_akhir) atau None.
    """
    def _ganti_faktor(eksp: sp.Expr) -> Optional[Tuple[sp.Expr, bool]]:
        faktor_list = sp.Mul.make_args(eksp)
        baru: List[sp.Expr] = []
        ada_trig = False
        for f in faktor_list:
            basis, pangkat = f.as_base_exp()
            if isinstance(basis, (sp.sin, sp.tan)) and pangkat.is_Integer and pangkat > 0:
                arg = basis.args[0]
                if (
                    arg != 0
                    and arg.is_polynomial(var)
                    and sp.Poly(arg, var).degree() >= 1
                    and arg.subs(var, 0) == 0
                ):
                    baru.append(arg**pangkat)
                    ada_trig = True
                    continue
            if basis == var or not f.has(var):
                baru.append(f)
                continue
            nilai_nol = _substitusi_aman(f, var, sp.Integer(0))
            if nilai_nol is not None and nilai_nol != 0:
                baru.append(nilai_nol)
                continue
            return None
        return sp.Mul(*baru), ada_trig

    res_n = _ganti_faktor(num)
    res_d = _ganti_faktor(den)
    if res_n is None or res_d is None:
        return None
    n_baru, trig_n = res_n
    d_baru, trig_d = res_d
    if not (trig_n or trig_d):
        return None

    rasio = sp.simplify(n_baru / d_baru)
    if rasio.has(var):
        nilai = _substitusi_aman(rasio, var, sp.Integer(0))
        if nilai is None:
            return None
    else:
        nilai = rasio

    if target_akhir is not None and not _limit_sama(nilai, target_akhir):
        return None
    return n_baru, d_baru, rasio, nilai


def _langkah_lhopital(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    maks_iterasi: int = 4,
) -> Tuple[List[Dict[str, str]], bool]:
    """Menyusun langkah Aturan L'Hôpital untuk bentuk tak tentu 0/0 yang lebih kompleks."""
    langkah: List[Dict[str, str]] = []
    n_cur, d_cur = num, den
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    for i in range(1, maks_iterasi + 1):
        n_tur = sp.simplify(sp.diff(n_cur, var))
        d_tur = sp.simplify(sp.diff(d_cur, var))
        if d_tur == 0 or n_tur.has(sp.Derivative) or d_tur.has(sp.Derivative):
            return langkah, False

        langkah.append(
            _buat_langkah(
                f"Terapkan Aturan L'Hôpital (tahap {i})",
                f"Karena masih berbentuk 0/0, turunkan pembilang dan penyebut masing-masing terhadap {var}.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(n_tur)}}}{{{sp.latex(d_tur)}}}",
            )
        )

        n_val = _substitusi_aman(n_tur, var, titik)
        d_val = _substitusi_aman(d_tur, var, titik)
        if n_val is not None and d_val is not None and d_val != 0:
            hasil_sub = sp.simplify(n_val / d_val)
            langkah.append(
                _buat_langkah(
                    "Substitusi langsung hasil turunan",
                    f"Substitusikan {var} = {_teks_expr(titik)} ke hasil turunan.",
                    rf"\frac{{{sp.latex(n_val)}}}{{{sp.latex(d_val)}}} = {sp.latex(hasil_sub)}",
                )
            )
            return langkah, True

        if not (n_val == 0 and d_val == 0):
            return langkah, False
        n_cur, d_cur = n_tur, d_tur

    return langkah, False


def selesaikan_limit_trigonometri(
    ekspresi_str: str,
    titik_str: str = "0",
    variabel_str: str = "x",
) -> Dict[str, Any]:
    """Menyelesaikan limit fungsi trigonometri secara langkah demi langkah."""
    try:
        expr, var = parse_ekspresi(ekspresi_str, variabel=variabel_str)
        titik = parse_nilai_pendekatan(titik_str, mode="trigonometri")
    except ValueError as err:
        return {
            "berhasil": False,
            "jenis": "Limit Trigonometri",
            "soal_latex": "",
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": str(err),
        }

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    soal_latex = rf"\lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(expr)}\right)"

    # Periksa limit kiri dan kanan untuk mendeteksi limit dua arah yang tidak ada
    try:
        if titik in (sp.oo, -sp.oo):
            hasil_akhir = sp.limit(expr, var, titik)
        else:
            limit_kanan = sp.limit(expr, var, titik, dir="+")
            limit_kiri = sp.limit(expr, var, titik, dir="-")
            if _limit_sama(limit_kiri, limit_kanan):
                hasil_akhir = limit_kanan
            else:
                kr_latex, kr_teks = _format_hasil(limit_kiri)
                kn_latex, kn_teks = _format_hasil(limit_kanan)
                langkah = [
                    _buat_langkah(
                        "Periksa limit kiri dan limit kanan",
                        f"Untuk memastikan limit di {var} = {_teks_expr(titik)} ada, bandingkan nilai pendekatan dari kiri dan kanan.",
                        rf"\lim_{{{var_latex} \to {titik_latex}^-}} = {kr_latex}, \quad "
                        rf"\lim_{{{var_latex} \to {titik_latex}^+}} = {kn_latex}",
                    ),
                    _buat_langkah(
                        "Kesimpulan",
                        f"Karena limit kiri ({kr_teks}) ≠ limit kanan ({kn_teks}), maka limit dua arah tidak ada.",
                        r"\text{Limit tidak ada}",
                    ),
                ]
                return {
                    "berhasil": True,
                    "jenis": "Limit Trigonometri",
                    "soal_latex": soal_latex,
                    "hasil_latex": r"\text{Tidak ada}",
                    "hasil_teks": "Tidak ada",
                    "langkah": langkah,
                    "error": None,
                }
    except Exception as exc:
        return {
            "berhasil": False,
            "jenis": "Limit Trigonometri",
            "soal_latex": soal_latex,
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": f"Gagal menghitung limit secara simbolik: {exc}",
        }

    hasil_latex, hasil_teks = _format_hasil(hasil_akhir)
    langkah: List[Dict[str, str]] = []

    if titik in (sp.oo, -sp.oo):
        if isinstance(hasil_akhir, AccumBounds):
            langkah.append(
                _buat_langkah(
                    "Evaluasi perilaku osilasi",
                    f"Saat {var} → {_format_batas(titik)[1]}, fungsi trigonometri terus berosilasi dan tidak menuju satu nilai tertentu.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
        else:
            langkah.append(
                _buat_langkah(
                    "Evaluasi limit saat menuju tak hingga",
                    "Gunakan sifat keterbatasan fungsi trigonometri (-1 ≤ sin, cos ≤ 1) atau penyederhanaan simbolik.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
        return {
            "berhasil": True,
            "jenis": "Limit Trigonometri",
            "soal_latex": soal_latex,
            "hasil_latex": hasil_latex,
            "hasil_teks": hasil_teks,
            "langkah": langkah,
            "error": None,
        }

    # 1. Coba substitusi langsung
    nilai_langsung = _substitusi_aman(expr, var, titik)
    if nilai_langsung is not None and not isinstance(hasil_akhir, AccumBounds):
        if _limit_sama(nilai_langsung, hasil_akhir):
            langkah.append(
                _buat_langkah(
                    "Substitusi langsung",
                    f"Substitusikan {var} = {_teks_expr(titik)} langsung ke dalam fungsi. "
                    "Karena tidak menghasilkan bentuk tak tentu (0/0), nilainya langsung diperoleh.",
                    rf"\left.{sp.latex(expr)}\right|_{{{var_latex} = {titik_latex}}} = {hasil_latex}",
                )
            )
            return {
                "berhasil": True,
                "jenis": "Limit Trigonometri",
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": langkah,
                "error": None,
            }

    # 2. Ubah fungsi kebalikan (cot, csc, sec) ke sin/cos bila membentuk pecahan 0/0
    expr_kerja = expr
    if expr_kerja.has(sp.cot, sp.csc, sp.sec):
        expr_konv = _ubah_kebalikan_trig(expr_kerja)
        num_konv, den_konv = sp.fraction(sp.together(expr_konv))
        if _cek_bentuk_nol_per_nol(num_konv, den_konv, var, titik):
            expr_kerja = expr_konv
            langkah.append(
                _buat_langkah(
                    "Ubah fungsi kebalikan trigonometri",
                    "Konversikan cot, csc, atau sec ke bentuk sin dan cos lalu satukan menjadi satu pecahan.",
                    rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_konv)}}}{{{sp.latex(den_konv)}}}",
                )
            )

    # 3. Pecah menjadi pembilang dan penyebut
    num, den = sp.fraction(sp.together(expr_kerja))
    if _cek_bentuk_nol_per_nol(num, den, var, titik):
        langkah.append(
            _buat_langkah(
                "Uji substitusi langsung",
                f"Saat {var} = {_teks_expr(titik)} disubstitusikan pada bentuk pecahan, pembilang = 0 dan penyebut = 0. "
                "Ini merupakan bentuk tak tentu 0/0 sehingga perlu manipulasi trigonometri atau aljabar.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} "
                r"\longrightarrow \frac{0}{0} \; (\text{tak tentu})",
            )
        )

        kerja_num, kerja_den, kerja_var = num, den, var
        titik_kerja = titik

        # Pergeseran variabel u = x - c jika titik != 0
        if titik != 0 and (kerja_num.has(sp.sin, sp.cos, sp.tan) or kerja_den.has(sp.sin, sp.cos, sp.tan)):
            u = sp.Symbol("u" if str(var) != "u" else "v", real=True)
            num_shift = sp.simplify(sp.expand_trig(kerja_num.subs(var, u + titik)))
            den_shift = sp.simplify(sp.expand_trig(kerja_den.subs(var, u + titik)))
            if den_shift != 0:
                num_flat, den_flat = sp.fraction(sp.together(num_shift / den_shift))
                if den_flat != 0:
                    expr_u_teks = _teks_expr(var - titik)
                    expr_x_teks = _teks_expr(u + titik)
                    langkah.append(
                        _buat_langkah(
                            f"Substitusi pergeseran variabel {u} = {expr_u_teks}",
                            f"Misalkan {u} = {expr_u_teks}, maka {var} = {expr_x_teks} "
                            f"dan saat {var} → {_teks_expr(titik)}, berlaku {u} → 0.",
                            rf"\lim_{{{sp.latex(u)} \to 0}} \frac{{{sp.latex(num_flat)}}}{{{sp.latex(den_flat)}}}",
                        )
                    )
                    kerja_num, kerja_den, kerja_var = num_flat, den_flat, u
                    titik_kerja = sp.Integer(0)

        # Ubah tan(u) -> sin(u)/cos(u) jika berbentuk penjumlahan/pengurangan di pembilang atau penyebut
        if kerja_num.has(sp.tan) or kerja_den.has(sp.tan):
            num_tan, den_tan, info_tan = _ubah_tan_tambah_kurang(kerja_num, kerja_den)
            if info_tan:
                langkah.append(
                    _buat_langkah(
                        "Ubah tan menjadi sin/cos, faktorkan, lalu terapkan identitas",
                        f"Ganti tan(u) = sin(u)/cos(u), samakan penyebut, faktorkan, lalu {info_tan}",
                        rf"\lim_{{{sp.latex(kerja_var)} \to {sp.latex(titik_kerja)}}} "
                        rf"\frac{{{sp.latex(num_tan)}}}{{{sp.latex(den_tan)}}}",
                    )
                )
                kerja_num, kerja_den = num_tan, den_tan

        # Terapkan identitas kosinus (1-cos, cos-1, cos-cos, 1-cos², cos²-1, faktor konstanta)
        num_baru, info_n = _ganti_identitas_cos(kerja_num)
        den_baru, info_d = _ganti_identitas_cos(kerja_den)
        if info_n or info_d:
            penjelasan_id = " ".join(p for p in (info_n, info_d) if p)
            langkah.append(
                _buat_langkah(
                    "Terapkan identitas trigonometri",
                    penjelasan_id,
                    rf"\lim_{{{sp.latex(kerja_var)} \to {sp.latex(titik_kerja)}}} "
                    rf"\frac{{{sp.latex(num_baru)}}}{{{sp.latex(den_baru)}}}",
                )
            )
            kerja_num, kerja_den = num_baru, den_baru

        # Sifat dasar lim (u -> 0) sin(u)/u = 1 dan tan(u)/u = 1
        if titik_kerja == 0:
            hasil_ekiv = _bisa_pakai_ekuivalensi_sin_tan(
                kerja_num,
                kerja_den,
                kerja_var,
                target_akhir=hasil_akhir,
            )
            if hasil_ekiv is not None:
                n_ek, d_ek, rasio, nilai_ek = hasil_ekiv
                kv_latex = sp.latex(kerja_var)
                if rasio.has(kerja_var):
                    rumus_ekiv = (
                        rf"\lim_{{{kv_latex} \to 0}} \frac{{{sp.latex(n_ek)}}}{{{sp.latex(d_ek)}}} "
                        rf"= \lim_{{{kv_latex} \to 0}} \left({sp.latex(rasio)}\right) = {sp.latex(nilai_ek)}"
                    )
                else:
                    rumus_ekiv = (
                        rf"\lim_{{{kv_latex} \to 0}} \frac{{{sp.latex(n_ek)}}}{{{sp.latex(d_ek)}}} "
                        rf"= {sp.latex(nilai_ek)}"
                    )
                langkah.append(
                    _buat_langkah(
                        "Terapkan sifat dasar limit trigonometri",
                        f"Gunakan teorema lim (u → 0) sin(u)/u = 1 dan tan(u)/u = 1 "
                        f"(serta substitusi faktor yang tidak nol di {kerja_var} = 0), "
                        f"sehingga faktor sin(g({kerja_var})) dan tan(g({kerja_var})) dengan g({kerja_var}) → 0 "
                        f"ekuivalen dengan g({kerja_var}).",
                        rumus_ekiv,
                    )
                )
                return {
                    "berhasil": True,
                    "jenis": "Limit Trigonometri",
                    "soal_latex": soal_latex,
                    "hasil_latex": hasil_latex,
                    "hasil_teks": hasil_teks,
                    "langkah": langkah,
                    "error": None,
                }

            # Pecah penjumlahan di pembilang jika setiap suku memiliki limit terhingga
            if isinstance(kerja_num, sp.Add) and not isinstance(kerja_den, sp.Add):
                suku_list = [t / kerja_den for t in kerja_num.args]
                nilai_suku: List[sp.Expr] = []
                semua_valid = True
                for t in kerja_num.args:
                    ek = _bisa_pakai_ekuivalensi_sin_tan(t, kerja_den, kerja_var)
                    if ek is None:
                        semua_valid = False
                        break
                    nilai_suku.append(ek[3])
                if semua_valid and nilai_suku and _limit_sama(sum(nilai_suku), hasil_akhir):
                    langkah.append(
                        _buat_langkah(
                            "Pecah penjumlahan dan gunakan sifat dasar limit",
                            "Pisahkan pecahan menjadi beberapa suku yang masing-masing terhingga, "
                            "lalu terapkan sifat lim (u → 0) sin(u)/u = 1 dan tan(u)/u = 1.",
                            rf"\lim_{{{sp.latex(kerja_var)} \to 0}} \left({_format_jumlah_latex(suku_list)}\right) "
                            rf"= {_format_jumlah_latex(nilai_suku)} = {hasil_latex}",
                        )
                    )
                    return {
                        "berhasil": True,
                        "jenis": "Limit Trigonometri",
                        "soal_latex": soal_latex,
                        "hasil_latex": hasil_latex,
                        "hasil_teks": hasil_teks,
                        "langkah": langkah,
                        "error": None,
                    }

        # Fallback: Aturan L'Hôpital
        langkah_lh, selesai_lh = _langkah_lhopital(kerja_num, kerja_den, kerja_var, titik_kerja)
        if langkah_lh:
            langkah.extend(langkah_lh)
        if not selesai_lh:
            langkah.append(
                _buat_langkah(
                    "Sederhanakan dan evaluasi simbolik",
                    "Setelah menyederhanakan ekspresi trigonometri menggunakan identitas yang sesuai, diperoleh hasil akhir:",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
    else:
        if isinstance(hasil_akhir, AccumBounds):
            langkah.append(
                _buat_langkah(
                    "Analisis perilaku fungsi di sekitar titik pendekatan",
                    f"Saat {var} mendekati {_teks_expr(titik)}, nilai fungsi terus berosilasi tanpa menuju satu angka tetap, sehingga limit tidak ada.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
        else:
            langkah.append(
                _buat_langkah(
                    "Evaluasi perilaku limit",
                    f"Substitusi langsung pada {var} = {_teks_expr(titik)} tidak menghasilkan bentuk terdefinisi biasa (penyebut menuju 0). "
                    "Analisis limit kiri dan kanan memberikan nilai:",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )

    return {
        "berhasil": True,
        "jenis": "Limit Trigonometri",
        "soal_latex": soal_latex,
        "hasil_latex": hasil_latex,
        "hasil_teks": hasil_teks,
        "langkah": langkah,
        "error": None,
    }
