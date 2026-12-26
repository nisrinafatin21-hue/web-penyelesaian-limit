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


def _mengandung_trig(expr: sp.Expr) -> bool:
    return bool(expr.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc, sp.asin, sp.acos, sp.atan))


def _langkah_aljabar_titik_hingga(
    expr: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    soal_latex: str,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    num, den = sp.fraction(expr)
    if den == 0 or num.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc):
        return None
    try:
        num0 = sp.simplify(num.subs(var, titik))
        den0 = sp.simplify(den.subs(var, titik))
    except Exception:
        return None
    if num0 in (sp.nan, sp.zoo, sp.oo, -sp.oo) or den0 in (sp.nan, sp.zoo, sp.oo, -sp.oo):
        return None
    if num0 == 0 and den0 == 0:
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    titik_teks = _teks_expr(titik)
    bentuk_awal = rf"\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
    langkah = [
        _buat_langkah(
            "Identifikasi bentuk limit",
            f"Kita mencari limit saat {var} → {titik_teks}. Uji substitusi cepat: "
            f"pembilang menuju {_teks_expr(num0)} dan penyebut menuju {_teks_expr(den0)}, "
            f"sehingga bentuknya {_teks_expr(num0)}/{_teks_expr(den0)} "
            "bukan bentuk tak tentu 0/0.",
            soal_latex,
        ),
        _buat_langkah(
            "Tentukan teknik yang dipakai",
            "Teknik: substitusi langsung dengan menyederhanakan pecahan pada penyebut terlebih dahulu. "
            "Perbandingan derajat, faktorisasi, dan perkalian sekawan tidak diperlukan karena "
            "bentuknya bukan 0/0 maupun ∞ − ∞; analisis tanda tidak diperlukan karena "
            "titik pendekatan bukan tak hingga.",
            bentuk_awal,
        ),
        _buat_langkah(
            "Hitung nilai pembilang",
            f"Substitusikan {var} = {titik_teks} ke pembilang: "
            f"{_teks_expr(num)} menjadi {_teks_expr(num0)}.",
            rf"{sp.latex(num)}\big|_{{{var_latex} = {titik_latex}}} = {sp.latex(num0)}",
        ),
    ]

    den_bergabung = sp.together(den)
    den_num_raw, den_den = sp.fraction(den_bergabung)
    ada_pecahan = any(p.exp.is_negative for p in den.atoms(sp.Pow))
    if den.has(sp.Add) and ada_pecahan and den_den != 1:
        den_num = sp.expand(den_num_raw)
        langkah.append(
            _buat_langkah(
                "Samakan penyebut pecahan pada penyebut",
                f"Gabungkan suku-suku penyebut dengan penyebut bersama {_teks_expr(den_den)}.",
                rf"{sp.latex(den)} = {sp.latex(den_bergabung)}",
            )
        )
        langkah.append(
            _buat_langkah(
                "Sederhanakan pembilang hasil penggabungan",
                f"Hitung pembilang gabungannya menjadi {_teks_expr(den_num)}.",
                rf"{sp.latex(den_bergabung)} = \frac{{{sp.latex(den_num)}}}{{{sp.latex(den_den)}}}",
            )
        )
        langkah.append(
            _buat_langkah(
                "Substitusikan nilai pendekatan ke penyebut",
                f"Ganti {var} dengan {titik_teks} pada penyebut gabungan: "
                f"nilainya menjadi {_teks_expr(den0)}.",
                rf"\left.{sp.latex(den_bergabung)}\right|_{{{var_latex} = {titik_latex}}} "
                rf"= \frac{{{sp.latex(den_num.subs(var, titik))}}}{{{sp.latex(den_den.subs(var, titik))}}}"
                rf" = {sp.latex(den0)}",
            )
        )
    else:
        langkah.append(
            _buat_langkah(
                "Substitusikan nilai pendekatan ke penyebut",
                f"Ganti {var} dengan {titik_teks} pada penyebut: "
                f"{_teks_expr(den)} menjadi {_teks_expr(den0)}.",
                rf"{sp.latex(den)}\big|_{{{var_latex} = {titik_latex}}} = {sp.latex(den0)}",
            )
        )

    langkah.extend(
        [
            _buat_langkah(
                "Bagi hasil pembilang dengan penyebut",
                f"Diperoleh {_teks_expr(num0)} / {_teks_expr(den0)} = {_teks_expr(num0 / den0)}.",
                rf"\frac{{{sp.latex(num0)}}}{{{sp.latex(den0)}}} = {sp.latex(sp.simplify(num0 / den0))}",
            ),
            _buat_langkah(
                "Tulis hasil akhir",
                f"Nilai limit yang diperoleh adalah {_teks_expr(sp.simplify(num0 / den0))}.",
                rf"{soal_latex} = {hasil_latex}",
            ),
        ]
    )
    return langkah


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
    if isinstance(kiri, AccumBounds) and isinstance(kanan, AccumBounds):
        return kiri == kanan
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


def _identitas_cos_terapan(expr: sp.Expr) -> Tuple[sp.Expr, List[str]]:
    if not expr.has(sp.cos):
        return expr, []

    a = sp.Wild("a")
    penjelasan: List[str] = []

    def _ubah_node(node: sp.Expr) -> sp.Expr:
        if not isinstance(node, sp.Add):
            return node
        koef, inti = sp.primitive(node)
        if not isinstance(inti, sp.Add):
            return node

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
                return hasil_faktor, list(dict.fromkeys(penjelasan))

    if hasil != expr and penjelasan:
        return hasil, list(dict.fromkeys(penjelasan))
    return expr, []


def _ganti_identitas_cos(expr: sp.Expr) -> Tuple[sp.Expr, Optional[str]]:
    """Menerapkan identitas trigonometri umum untuk bentuk 0/0 yang memuat cos."""
    hasil, daftar = _identitas_cos_terapan(expr)
    return hasil, (" ".join(daftar) if daftar else None)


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
    """Menyusun langkah Aturan L'Hôpital per tahap untuk bentuk tak tentu 0/0."""
    langkah: List[Dict[str, str]] = []
    n_cur, d_cur = num, den
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    for i in range(1, maks_iterasi + 1):
        n_tur = sp.simplify(sp.diff(n_cur, var))
        d_tur = sp.simplify(sp.diff(d_cur, var))
        if d_tur == 0 or n_tur.has(sp.Derivative) or d_tur.has(sp.Derivative):
            return langkah, False

        n_val = _substitusi_aman(n_tur, var, titik)
        d_val = _substitusi_aman(d_tur, var, titik)

        langkah.append(
            _buat_langkah(
                f"Aturan L'Hôpital tahap {i}: pastikan bentuk masih 0/0",
                f"Substitusi {var} = {_teks_expr(titik)} pada pembilang dan penyebut masih menghasilkan 0/0, "
                "sehingga Aturan L'Hôpital boleh diterapkan lagi.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(n_cur)}}}{{{sp.latex(d_cur)}}} "
                r"\longrightarrow \frac{0}{0}",
            )
        )
        langkah.append(
            _buat_langkah(
                f"Aturan L'Hôpital tahap {i}: turunkan pembilang",
                f"Turunkan pembilang secara terpisah terhadap {var}: "
                f"d/d{var} [{_teks_expr(n_cur)}] = {_teks_expr(n_tur)}.",
                rf"f'({var}) = {sp.latex(n_tur)}",
            )
        )
        langkah.append(
            _buat_langkah(
                f"Aturan L'Hôpital tahap {i}: turunkan penyebut",
                f"Turunkan penyebut secara terpisah terhadap {var}: "
                f"d/d{var} [{_teks_expr(d_cur)}] = {_teks_expr(d_tur)}.",
                rf"g'({var}) = {sp.latex(d_tur)}",
            )
        )
        langkah.append(
            _buat_langkah(
                f"Aturan L'Hôpital tahap {i}: tulis pecahan turunan",
                "Ganti pecahan awal dengan perbandingan turunannya (bukan turunan hasil bagi).",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(n_tur)}}}{{{sp.latex(d_tur)}}}",
            )
        )

        if n_val is not None and d_val is not None and d_val != 0:
            hasil_sub = sp.simplify(n_val / d_val)
            langkah.append(
                _buat_langkah(
                    f"Aturan L'Hôpital tahap {i}: substitusi ke pembilang turunan",
                    f"Substitusikan {var} = {_teks_expr(titik)}: f'({var}) = {_teks_expr(n_val)}.",
                    rf"f'({_teks_expr(titik)}) = {sp.latex(n_val)}",
                )
            )
            langkah.append(
                _buat_langkah(
                    f"Aturan L'Hôpital tahap {i}: substitusi ke penyebut turunan",
                    f"Substitusikan {var} = {_teks_expr(titik)}: g'({var}) = {_teks_expr(d_val)} (tidak nol).",
                    rf"g'({_teks_expr(titik)}) = {sp.latex(d_val)}",
                )
            )
            langkah.append(
                _buat_langkah(
                    f"Aturan L'Hôpital tahap {i}: hitung nilai limit",
                    f"Karena penyebut turunan tidak nol, bagikan kedua nilai: "
                    f"{_teks_expr(n_val)} / {_teks_expr(d_val)} = {_teks_expr(hasil_sub)}.",
                    rf"\frac{{{sp.latex(n_val)}}}{{{sp.latex(d_val)}}} = {sp.latex(hasil_sub)}",
                )
            )
            return langkah, True

        if not (n_val == 0 and d_val == 0):
            return langkah, False
        n_cur, d_cur = n_tur, d_tur

    return langkah, False


def _argumen_berosilasi(
    expr: sp.Expr, var: sp.Symbol, titik: sp.Expr
) -> Optional[Tuple[sp.Expr, sp.Expr]]:
    for node in sp.preorder_traversal(expr):
        if isinstance(node, (sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc)):
            arg = node.args[0]
            if not arg.has(var):
                continue
            try:
                lim_arg = sp.limit(arg, var, titik)
            except Exception:
                continue
            if lim_arg in (sp.oo, -sp.oo, sp.zoo, sp.nan) or isinstance(lim_arg, AccumBounds):
                return arg, lim_arg
    return None


def _langkah_apit_terbatas(
    expr: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    soal_latex: str,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    if hasil_akhir != 0 or not expr.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.sec, sp.csc):
        return None
    try:
        if sp.simplify(sp.limit(sp.Abs(expr), var, titik)) != 0:
            return None
    except Exception:
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    faktor_nol: Optional[sp.Expr] = None
    for f in sp.Mul.make_args(expr):
        if _substitusi_aman(f, var, titik) == 0:
            faktor_nol = f
            break
    if faktor_nol is None:
        faktor_nol = expr

    sisa = sp.simplify(expr / faktor_nol)
    try:
        batas_sisa = sp.limit(sp.Abs(sisa), var, titik)
    except Exception:
        batas_sisa = sp.zoo

    m: Optional[sp.Expr] = None
    if batas_sisa.has(AccumBounds):
        akumulasi = next(
            (n for n in sp.preorder_traversal(batas_sisa) if isinstance(n, AccumBounds)),
            None,
        )
        if akumulasi is not None:
            m = sp.simplify(sp.Abs(akumulasi.max))
    elif batas_sisa.is_number and batas_sisa not in (sp.oo, -sp.oo, sp.zoo, sp.nan):
        m = sp.simplify(batas_sisa)

    if m is None or not m.is_number or m in (sp.oo, -sp.oo, sp.zoo, sp.nan):
        faktor_nol, sisa, m = expr, sp.Integer(1), sp.Integer(1)
        keterangan_m = "dibatasi oleh nilai mutlaknya sendiri"
    else:
        keterangan_m = f"nilai mutlaknya tidak melebihi {_teks_expr(m)}"

    batas_atas = sp.Abs(faktor_nol) * m
    return [
        _buat_langkah(
            "Tulis soal dan arah pendekatan",
            f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. "
            "Substitusi langsung tidak bisa dipakai karena fungsi trigonometri berosilasi, "
            "jadi kita gunakan Teorema Apit.",
            soal_latex,
        ),
        _buat_langkah(
            "Tentukan faktor yang menuju nol",
            f"Faktor {_teks_expr(faktor_nol)} menuju 0 saat {var} → {_format_batas(titik)[1]}.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(faktor_nol)}\right) = 0",
        ),
        _buat_langkah(
            "Tentukan batas faktor trigonometri",
            f"Faktor {_teks_expr(sisa)} {keterangan_m} di sekitar titik pendekatan ini, "
            "sehingga dapat dipakai sebagai batas atas nilai mutlaknya.",
            rf"\left|{sp.latex(sisa)}\right| \le {sp.latex(m)}",
        ),
        _buat_langkah(
            "Susun ketidaksamaan untuk Teorema Apit",
            f"Karena |f({var})| ≤ |{_teks_expr(faktor_nol)}| · {_teks_expr(m)}, "
            f"nilai fungsi diapit oleh −|{_teks_expr(faktor_nol)}| · {_teks_expr(m)} "
            f"dan |{_teks_expr(faktor_nol)}| · {_teks_expr(m)}.",
            rf"-{sp.latex(batas_atas)} \le {sp.latex(expr)} \le {sp.latex(batas_atas)}",
        ),
        _buat_langkah(
            "Ambil limit pada batas bawah dan batas atas",
            f"Kedua batas menuju 0 saat {var} → {_format_batas(titik)[1]}, "
            "sehingga menurut Teorema Apit fungsi di tengahnya juga menuju 0.",
            rf"0 \le {soal_latex} \le 0",
        ),
        _buat_langkah(
            "Simpulkan hasil limit",
            "Batas bawah dan batas atas sama, jadi limitnya sama dengan 0.",
            rf"{soal_latex} = {hasil_latex}",
        ),
    ]


def selesaikan_limit_trigonometri(
    ekspresi_str: str,
    titik_str: str = "0",
    variabel_str: str = "x",
) -> Dict[str, Any]:
    """Menyelesaikan limit pada titik hingga (trigonometri maupun aljabar) secara bertahap."""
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
    jenis_label = "Limit Trigonometri" if _mengandung_trig(expr) else "Limit Aljabar"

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
                        "Tulis soal dan arah pendekatan dua arah",
                        f"Kita mencari limit {var} → {_format_batas(titik)[1]} dari kiri dan dari kanan. "
                        f"Fungsi yang diuji adalah {_teks_expr(expr)}.",
                        soal_latex,
                    ),
                    _buat_langkah(
                        "Ingat syarat limit dua arah",
                        f"Limit dua arah di {var} = {_teks_expr(titik)} ada hanya jika limit kiri "
                        f"dan limit kanan bernilai sama: lim({var} → {_teks_expr(titik)}⁻) f({var}) "
                        f"= lim({var} → {_teks_expr(titik)}⁺) f({var}).",
                        rf"\lim_{{{var_latex} \to {titik_latex}^-}} f({var_latex})"
                        rf" = \lim_{{{var_latex} \to {titik_latex}^+}} f({var_latex})",
                    ),
                    _buat_langkah(
                        "Hitung limit kiri",
                        f"Pendekatan dari kiri ({var} < {_teks_expr(titik)}) menghasilkan {kr_teks}.",
                        rf"\lim_{{{var_latex} \to {titik_latex}^-}} \left({sp.latex(expr)}\right) = {kr_latex}",
                    ),
                    _buat_langkah(
                        "Hitung limit kanan",
                        f"Pendekatan dari kanan ({var} > {_teks_expr(titik)}) menghasilkan {kn_teks}.",
                        rf"\lim_{{{var_latex} \to {titik_latex}^+}} \left({sp.latex(expr)}\right) = {kn_latex}",
                    ),
                    _buat_langkah(
                        "Bandingkan limit kiri dan limit kanan",
                        f"Limit kiri ({kr_teks}) berbeda dengan limit kanan ({kn_teks}), "
                        "sehingga syarat limit dua arah tidak terpenuhi.",
                        rf"{kr_latex} \ne {kn_latex}",
                    ),
                    _buat_langkah(
                        "Simpulkan hasil",
                        "Karena kedua arah tidak sama, limit dua arah tidak ada.",
                        rf"{soal_latex} = \text{{Tidak ada}}",
                    ),
                ]
                return {
                    "berhasil": True,
                    "jenis": jenis_label,
                    "soal_latex": soal_latex,
                    "hasil_latex": r"\text{Tidak ada}",
                    "hasil_teks": "Tidak ada",
                    "langkah": langkah,
                    "error": None,
                }
    except Exception as exc:
        return {
            "berhasil": False,
            "jenis": jenis_label,
            "soal_latex": soal_latex,
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": f"Gagal menghitung limit secara simbolik: {exc}",
        }

    if not isinstance(hasil_akhir, AccumBounds) and hasil_akhir.has(sp.I):
        return {
            "berhasil": False,
            "jenis": jenis_label,
            "soal_latex": soal_latex,
            "hasil_latex": "",
            "hasil_teks": "",
            "langkah": [],
            "error": (
                f"Limit tidak terdefinisi dalam bilangan real karena ekspresi memuat akar negatif "
                f"di sekitar {var} → {_teks_expr(titik)}. Periksa kembali nilai pendekatan; "
                "untuk perilaku ujung gunakan oo atau -oo."
            ),
        }

    hasil_latex, hasil_teks = _format_hasil(hasil_akhir)
    langkah: List[Dict[str, str]] = []

    if titik in (sp.oo, -sp.oo):
        if isinstance(hasil_akhir, AccumBounds):
            langkah = [
                _buat_langkah(
                    "Tulis soal dan arah menuju tak hingga",
                    f"Kita mengamati perilaku {_teks_expr(expr)} saat {var} → {_format_batas(titik)[1]}.",
                    soal_latex,
                ),
                _buat_langkah(
                    "Kenali sifat osilasi fungsi trigonometri",
                    f"Saat {var} membesar tanpa batas, argumen fungsi trigonometri terus berputar sehingga "
                    "nilainya berosilasi berulang dan tidak pernah menetap pada satu angka.",
                    rf"-1 \le \sin,\cos \le 1",
                ),
                _buat_langkah(
                    "Tentukan rentang nilai yang dicapai",
                    f"Nilai fungsi tetap berada di antara {_format_batas(hasil_akhir.min)[1]} "
                    f"dan {_format_batas(hasil_akhir.max)[1]}, namun tidak menuju satu nilai tertentu.",
                    soal_latex,
                ),
                _buat_langkah(
                    "Simpulkan hasil",
                    "Karena tidak ada satu nilai yang didekati secara tetap, limit tidak ada.",
                    rf"{soal_latex} = {hasil_latex}",
                ),
            ]
        else:
            langkah = [
                _buat_langkah(
                    "Tulis soal dan arah menuju tak hingga",
                    f"Kita mencari limit {_teks_expr(expr)} saat {var} → {_format_batas(titik)[1]}.",
                    soal_latex,
                ),
                _buat_langkah(
                    "Gunakan keterbatasan fungsi trigonometri",
                    "Nilai sin dan cos selalu berada antara −1 dan 1, sehingga faktor trigonometri tetap "
                    "terbatas sedangkan faktor lain menentukan nilai limit.",
                    rf"-1 \le \sin({var_latex}), \cos({var_latex}) \le 1",
                ),
                _buat_langkah(
                    "Evaluasi hasil limit",
                    "Dengan sifat keterbatasan tersebut dan penyederhanaan simbolik, diperoleh hasil akhir:",
                    rf"{soal_latex} = {hasil_latex}",
                ),
            ]
        return {
            "berhasil": True,
            "jenis": jenis_label,
            "soal_latex": soal_latex,
            "hasil_latex": hasil_latex,
            "hasil_teks": hasil_teks,
            "langkah": langkah,
            "error": None,
        }

    if (
        titik not in (sp.oo, -sp.oo)
        and not isinstance(hasil_akhir, AccumBounds)
        and not _mengandung_trig(expr)
    ):
        aljabar = _langkah_aljabar_titik_hingga(expr, var, titik, soal_latex, hasil_latex)
        if aljabar is not None:
            return {
                "berhasil": True,
                "jenis": jenis_label,
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": aljabar,
                "error": None,
            }

    apit_finite = _langkah_apit_terbatas(expr, var, titik, hasil_akhir, soal_latex, hasil_latex)
    if apit_finite is None and not isinstance(hasil_akhir, AccumBounds):
        langkah.append(
            _buat_langkah(
                "Tulis soal dan arah pendekatan",
                f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. "
                "Langkah pertama yang paling sederhana adalah mencoba substitusi langsung.",
                soal_latex,
            )
        )

    nilai_langsung = _substitusi_aman(expr, var, titik)
    if nilai_langsung is not None and not isinstance(hasil_akhir, AccumBounds):
        if _limit_sama(nilai_langsung, hasil_akhir):
            langkah.append(
                _buat_langkah(
                    "Substitusikan nilai pendekatan ke dalam fungsi",
                    f"Ganti semua {var} dengan {_teks_expr(titik)}: "
                    f"{_teks_expr(expr)} menjadi {_teks_expr(nilai_langsung)}.",
                    rf"\left.{sp.latex(expr)}\right|_{{{var_latex} = {titik_latex}}} = {sp.latex(nilai_langsung)}",
                )
            )
            langkah.append(
                _buat_langkah(
                    "Periksa bentuk hasil dan simpulkan",
                    f"Hasilnya bukan bentuk tak tentu 0/0 maupun pembagian dengan nol, "
                    f"sehingga limitnya langsung {_teks_expr(nilai_langsung)}.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
            return {
                "berhasil": True,
                "jenis": jenis_label,
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": langkah,
                "error": None,
            }

    expr_kerja = expr
    if expr_kerja.has(sp.cot, sp.csc, sp.sec):
        expr_konv = _ubah_kebalikan_trig(expr_kerja)
        num_konv, den_konv = sp.fraction(sp.together(expr_konv))
        if _cek_bentuk_nol_per_nol(num_konv, den_konv, var, titik):
            expr_kerja = expr_konv
            langkah.append(
                _buat_langkah(
                    "Ubah cot, csc, dan sec ke sin/cos",
                    "Gunakan cot(u) = cos(u)/sin(u), csc(u) = 1/sin(u), dan sec(u) = 1/cos(u) "
                    "lalu satukan menjadi satu pecahan.",
                    rf"{_teks_expr(expr)} = \frac{{{sp.latex(num_konv)}}}{{{sp.latex(den_konv)}}}",
                )
            )

    num, den = sp.fraction(sp.together(expr_kerja))
    if _cek_bentuk_nol_per_nol(num, den, var, titik):
        n_val = _substitusi_aman(num, var, titik)
        d_val = _substitusi_aman(den, var, titik)
        langkah.append(
            _buat_langkah(
                "Pisahkan pembilang dan penyebut",
                f"Tulis fungsi sebagai pembilang {_teks_expr(num)} dibagi penyebut {_teks_expr(den)}.",
                rf"{_teks_expr(expr)} = \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
            )
        )
        langkah.append(
            _buat_langkah(
                "Uji substitusi pada pembilang",
                f"Substitusikan {var} = {_teks_expr(titik)} ke pembilang: "
                f"nilainya {_teks_expr(n_val)}.",
                rf"{sp.latex(num)}\big|_{{{var_latex} = {titik_latex}}} = {sp.latex(n_val)}",
            )
        )
        langkah.append(
            _buat_langkah(
                "Uji substitusi pada penyebut",
                f"Substitusikan {var} = {_teks_expr(titik)} ke penyebut: "
                f"nilainya {_teks_expr(d_val)}.",
                rf"{sp.latex(den)}\big|_{{{var_latex} = {titik_latex}}} = {sp.latex(d_val)}",
            )
        )
        langkah.append(
            _buat_langkah(
                "Identifikasi bentuk tak tentu dan pilih metode",
                "Pembilang dan penyebut sama-sama nol, sehingga terbentuk 0/0 (bukan jawaban akhir). "
                "Kita perlu menyederhanakan dengan sifat dasar trigonometri, identitas, atau Aturan L'Hôpital.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} "
                r"\longrightarrow \frac{0}{0} \; (\text{tak tentu})",
            )
        )

        kerja_num, kerja_den, kerja_var = num, den, var
        titik_kerja = titik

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
                            f"Pilih variabel baru {u} = {expr_u_teks}",
                            f"Agar titik pendekatan menjadi 0, misalkan {u} = {expr_u_teks}. "
                            f"Maka {var} = {expr_x_teks}.",
                            rf"{u} = {var_latex} - {titik_latex}",
                        )
                    )
                    langkah.append(
                        _buat_langkah(
                            "Ubah batas pendekatan ke variabel baru",
                            f"Ketika {var} → {_teks_expr(titik)}, berlaku {u} → 0. "
                            "Sekarang kita memakai sifat dasar limit trigonometri di 0.",
                            rf"{var_latex} \to {titik_latex} \quad\Longrightarrow\quad {sp.latex(u)} \to 0",
                        )
                    )
                    langkah.append(
                        _buat_langkah(
                            "Substitusikan variabel baru ke pembilang dan penyebut",
                            f"Setelah mengganti {var} dengan {expr_x_teks} dan menyederhanakan, "
                            f"pembilang menjadi {_teks_expr(num_flat)} dan penyebut menjadi {_teks_expr(den_flat)}.",
                            rf"\lim_{{{sp.latex(u)} \to 0}} \frac{{{sp.latex(num_flat)}}}{{{sp.latex(den_flat)}}}",
                        )
                    )
                    kerja_num, kerja_den, kerja_var = num_flat, den_flat, u
                    titik_kerja = sp.Integer(0)

        if kerja_num.has(sp.tan) or kerja_den.has(sp.tan):
            num_tan, den_tan, info_tan = _ubah_tan_tambah_kurang(kerja_num, kerja_den)
            if info_tan:
                langkah.append(
                    _buat_langkah(
                        "Ubah tan menjadi sin/cos lalu satukan penyebut",
                        f"Ganti tan(u) = sin(u)/cos(u), samakan penyebut, lalu faktorkan. {info_tan}",
                        rf"\lim_{{{sp.latex(kerja_var)} \to {sp.latex(titik_kerja)}}} "
                        rf"\frac{{{sp.latex(num_tan)}}}{{{sp.latex(den_tan)}}}",
                    )
                )
                kerja_num, kerja_den = num_tan, den_tan

        num_id, info_n = _identitas_cos_terapan(kerja_num)
        den_id, info_d = _identitas_cos_terapan(kerja_den)
        for info, bagian, baru in ((info_n, "pembilang", num_id), (info_d, "penyebut", den_id)):
            for satu_info in info:
                langkah.append(
                    _buat_langkah(
                        f"Terapkan identitas trigonometri pada {bagian}",
                        satu_info,
                        rf"\lim_{{{sp.latex(kerja_var)} \to {sp.latex(titik_kerja)}}} "
                        rf"\frac{{{sp.latex(num_id)}}}{{{sp.latex(den_id)}}}",
                    )
                )
        kerja_num, kerja_den = num_id, den_id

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
                langkah.append(
                    _buat_langkah(
                        "Ingat sifat dasar limit trigonometri",
                        f"Bila argumen g({kerja_var}) menuju 0, berlaku sin(g({kerja_var})) ~ g({kerja_var}) "
                        f"dan tan(g({kerja_var})) ~ g({kerja_var}), artinya "
                        "lim(u→0) sin(u)/u = 1 dan lim(u→0) tan(u)/u = 1.",
                        rf"\lim_{{{kv_latex} \to 0}} \frac{{\sin({kv_latex})}}{{{kv_latex}}} = 1,"
                        rf"\quad \lim_{{{kv_latex} \to 0}} \frac{{\tan({kv_latex})}}{{{kv_latex}}} = 1",
                    )
                )
                langkah.append(
                    _buat_langkah(
                        "Ganti setiap faktor sin/tan dengan argumennya",
                        f"Pada pembilang, setiap sin(g({kerja_var})) dan tan(g({kerja_var})) diganti g({kerja_var}), "
                        f"sehingga pembilang menjadi {_teks_expr(n_ek)}.",
                        rf"{sp.latex(kerja_num)} \longrightarrow {sp.latex(n_ek)}",
                    )
                )
                langkah.append(
                    _buat_langkah(
                        "Lakukan hal yang sama pada penyebut",
                        f"Penyebut menjadi {_teks_expr(d_ek)}. Faktor yang tidak nol di "
                        f"{kerja_var} = 0 diganti nilainya.",
                        rf"{sp.latex(kerja_den)} \longrightarrow {sp.latex(d_ek)}",
                    )
                )
                if rasio.has(kerja_var):
                    langkah.append(
                        _buat_langkah(
                            "Sederhanakan rasio hasil penggantian",
                            f"Bagi {_teks_expr(n_ek)} dengan {_teks_expr(d_ek)} lalu sederhanakan "
                            f"menjadi {_teks_expr(rasio)}.",
                            rf"\frac{{{sp.latex(n_ek)}}}{{{sp.latex(d_ek)}}} = {sp.latex(rasio)}",
                        )
                    )
                    langkah.append(
                        _buat_langkah(
                            "Substitusikan angka ke rasio dan simpulkan",
                            f"Substitusikan {kerja_var} = 0 pada {_teks_expr(rasio)} sehingga diperoleh "
                            f"{_teks_expr(nilai_ek)}.",
                            rf"\lim_{{{kv_latex} \to 0}} \left({sp.latex(rasio)}\right) = {sp.latex(nilai_ek)}",
                        )
                    )
                else:
                    langkah.append(
                        _buat_langkah(
                            "Hitung rasio dan simpulkan hasil",
                            f"Bagi {_teks_expr(n_ek)} dengan {_teks_expr(d_ek)} menghasilkan "
                            f"{_teks_expr(nilai_ek)}.",
                            rf"\frac{{{sp.latex(n_ek)}}}{{{sp.latex(d_ek)}}} = {sp.latex(nilai_ek)}",
                        )
                    )
                langkah.append(
                    _buat_langkah(
                        "Tulis jawaban akhir",
                        "Nilai limit yang diperoleh sama dengan hasil penyederhanaan di atas.",
                        rf"{soal_latex} = {hasil_latex}",
                    )
                )
                return {
                    "berhasil": True,
                    "jenis": jenis_label,
                    "soal_latex": soal_latex,
                    "hasil_latex": hasil_latex,
                    "hasil_teks": hasil_teks,
                    "langkah": langkah,
                    "error": None,
                }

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
                            "Pecah pecahan menjadi suku-suku terpisah",
                            f"Karena penyebut tunggal, bagi setiap suku pembilang dengan penyebut "
                            f"sehingga menjadi {len(suku_list)} suku yang dapat dihitung satu per satu.",
                            rf"\lim_{{{sp.latex(kerja_var)} \to 0}} \left({_format_jumlah_latex(suku_list)}\right)",
                        )
                    )
                    for idx, (suku, nilai) in enumerate(zip(suku_list, nilai_suku), 1):
                        langkah.append(
                            _buat_langkah(
                                f"Hitung suku ke-{idx} dengan sifat dasar",
                                f"Ganti sin/tan pada suku ini dengan argumennya, lalu substitusikan "
                                f"{kerja_var} = 0 sehingga nilainya {_teks_expr(nilai)}.",
                                rf"\lim_{{{sp.latex(kerja_var)} \to 0}} \left({sp.latex(suku)}\right) = {sp.latex(nilai)}",
                            )
                        )
                    langkah.append(
                        _buat_langkah(
                            "Jumlahkan seluruh suku",
                            f"Jumlah nilai tiap suku adalah {', '.join(_teks_expr(v) for v in nilai_suku)} "
                            f"= {_teks_expr(sum(nilai_suku))}.",
                            rf"{_format_jumlah_latex(nilai_suku)} = {hasil_latex}",
                        )
                    )
                    langkah.append(
                        _buat_langkah(
                            "Tulis jawaban akhir",
                            "Hasil penjumlahan tersebut adalah nilai limitnya.",
                            rf"{soal_latex} = {hasil_latex}",
                        )
                    )
                    return {
                        "berhasil": True,
                        "jenis": jenis_label,
                        "soal_latex": soal_latex,
                        "hasil_latex": hasil_latex,
                        "hasil_teks": hasil_teks,
                        "langkah": langkah,
                        "error": None,
                    }

        langkah_lh, selesai_lh = _langkah_lhopital(kerja_num, kerja_den, kerja_var, titik_kerja)
        if langkah_lh:
            langkah.extend(langkah_lh)
        if not selesai_lh:
            langkah.append(
                _buat_langkah(
                    "Evaluasi akhir setelah penyederhanaan",
                    "Setelah ekspresi disederhanakan secara simbolik, diperoleh nilai limit sebagai berikut:",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
        else:
            langkah.append(
                _buat_langkah(
                    "Tulis jawaban akhir",
                    "Nilai dari pecahan turunan tersebut adalah nilai limit yang dicari.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
    else:
        if apit_finite is not None:
            langkah.extend(apit_finite)
        elif isinstance(hasil_akhir, AccumBounds):
            langkah.append(
                _buat_langkah(
                    "Tulis soal dan arah pendekatan",
                    f"Kita mencari limit {_teks_expr(expr)} saat {var} → {_format_batas(titik)[1]}. "
                    "Substitusi langsung tidak menghasilkan angka tetap, jadi kita periksa perilaku osilasinya.",
                    soal_latex,
                )
            )
            argumen = _argumen_berosilasi(expr, var, titik)
            langkah.append(
                _buat_langkah(
                    "Kenali argumen yang memicu osilasi",
                    (
                        f"Saat {var} → {_format_batas(titik)[1]}, argumen {_teks_expr(argumen[0])} "
                        "tidak menuju satu nilai tetap, melainkan berubah tanpa batas."
                        if argumen is not None
                        else f"Saat {var} → {_format_batas(titik)[1]}, argumen fungsi trigonometri "
                        "berubah tanpa batas sehingga nilainya berosilasi."
                    ),
                    rf"{soal_latex}",
                )
            )
            langkah.append(
                _buat_langkah(
                    "Tentukan rentang osilasi",
                    f"Fungsi terus bergerak di antara {_format_batas(hasil_akhir.min)[1]} "
                    f"dan {_format_batas(hasil_akhir.max)[1]} tanpa menuju satu angka tetap.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
            langkah.append(
                _buat_langkah(
                    "Simpulkan hasil",
                    "Karena nilainya tidak menetap pada satu angka, limit tidak ada.",
                    rf"{soal_latex} = \text{{Tidak ada}}",
                )
            )
        else:
            langkah.append(
                _buat_langkah(
                    "Cek substitusi langsung",
                    f"Substitusi {var} = {_teks_expr(titik)} tidak menghasilkan angka biasa, "
                    "jadi kita analisis perilaku fungsi di sekitar titik tersebut.",
                    soal_latex,
                )
            )
            langkah.append(
                _buat_langkah(
                    "Evaluasi hasil secara simbolik",
                    f"Dari analisis kiri/kanan dan penyederhanaan simbolik, diperoleh {_teks_expr(hasil_akhir)}.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )

    return {
        "berhasil": True,
        "jenis": jenis_label,
        "soal_latex": soal_latex,
        "hasil_latex": hasil_latex,
        "hasil_teks": hasil_teks,
        "langkah": langkah,
        "error": None,
    }
