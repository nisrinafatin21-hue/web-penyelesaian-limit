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


def _format_batas(val: sp.Expr) -> Tuple[str, str]:
    if val is sp.oo:
        return r"\infty", "∞"
    if val is -sp.oo:
        return r"-\infty", "-∞"
    return sp.latex(val), str(val)


def _format_hasil(nilai: sp.Expr) -> Tuple[str, str]:
    if isinstance(nilai, AccumBounds):
        lo_l, lo_t = _format_batas(nilai.min)
        hi_l, hi_t = _format_batas(nilai.max)
        return (
            r"\text{Tidak ada (berosilasi di antara } " + lo_l + r" \text{ dan } " + hi_l + r")",
            f"Tidak ada (berosilasi di antara {lo_t} dan {hi_t})",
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


def _format_jumlah_selisih(a: sp.Expr, b: sp.Expr, op: str) -> str:
    """Menyusun A - B atau A + B dalam LaTeX rapi dengan kurung bila perlu."""
    a_latex = sp.latex(a)
    b_neg = b.could_extract_minus_sign()
    b_target = -b if b_neg else b
    b_latex = sp.latex(b_target)
    if isinstance(b_target, sp.Add):
        b_latex = rf"\left({b_latex}\right)"
    if op == "-":
        tanda = "+" if b_neg else "-"
    else:
        tanda = "-" if b_neg else "+"
    return rf"{a_latex} {tanda} {b_latex}"


def _gabung_suku_latex(suku_bernilai: List[Tuple[bool, str]]) -> str:
    """Menggabungkan daftar (apakah_negatif, teks_tanpa_tanda) menjadi string LaTeX rapi."""
    if not suku_bernilai:
        return "0"
    bagian: List[str] = []
    for i, (neg, teks) in enumerate(suku_bernilai):
        if i == 0:
            bagian.append(f"-{teks}" if neg else teks)
        else:
            bagian.append(f" - {teks}" if neg else f" + {teks}")
    return "".join(bagian)


def _pisahkan_tanda_latex(expr: sp.Expr) -> Tuple[bool, str]:
    """Mengembalikan (apakah_negatif, latex_tanpa_tanda_minus_depan)."""
    teks = sp.latex(expr)
    if teks.startswith("-"):
        return True, teks[1:].lstrip()
    return False, teks


def _latex_bagi_pangkat(
    expr: sp.Expr, var: sp.Symbol, p: sp.Rational, titik: sp.Expr
) -> Optional[Tuple[str, str]]:
    """
    Membagi expr (polinomial atau jumlah suku akar kuadrat) dengan var^p.
    Mengembalikan (latex_setelah_dibagi, latex_setelah_substitusi_nol) jika berhasil rapi.
    """
    if p <= 0:
        return None

    if p.is_integer and expr.is_polynomial(var):
        poli = sp.Poly(expr, var)
        p_int = int(p)
        suku_bagi: List[Tuple[bool, str]] = []
        suku_sub: List[Tuple[bool, str]] = []
        for (deg,), koef in sorted(poli.terms(), key=lambda t: t[0][0], reverse=True):
            beda = deg - p_int
            term = sp.expand(koef * var**beda)
            neg, teks = _pisahkan_tanda_latex(term)
            suku_bagi.append((neg, teks))
            if beda < 0:
                suku_sub.append((neg, "0"))
            else:
                suku_sub.append((neg, teks))
        return _gabung_suku_latex(suku_bagi), _gabung_suku_latex(suku_sub)

    suku_list = expr.args if isinstance(expr, sp.Add) else (expr,)
    tanda_akar = -1 if (titik is -sp.oo and p.is_integer and int(p) % 2 == 1) else 1

    suku_bagi = []
    suku_sub = []
    for suku in suku_list:
        if not suku.has(var):
            neg, teks = _pisahkan_tanda_latex(suku / var**p)
            suku_bagi.append((neg, teks))
            suku_sub.append((neg, "0"))
            continue

        koef, sisa = suku.as_coeff_Mul()
        if isinstance(sisa, sp.Pow) and sisa.exp == sp.Rational(1, 2) and sisa.base.is_polynomial(var):
            p_in = 2 * p
            if not p_in.is_integer:
                return None
            hasil_dalam = _latex_bagi_pangkat(sp.expand(sisa.base), var, p_in, titik)
            if hasil_dalam is None:
                return None
            dalam_l, dalam_sub = hasil_dalam
            k_eff = koef * tanda_akar
            neg = bool(k_eff.is_negative)
            k_abs = sp.Abs(k_eff)
            pref = "" if k_abs == 1 else sp.latex(k_abs)
            suku_bagi.append((neg, rf"{pref}\sqrt{{{dalam_l}}}"))
            suku_sub.append((neg, rf"{pref}\sqrt{{{dalam_sub}}}"))
        elif suku.is_polynomial(var) and p.is_integer:
            hasil_p = _latex_bagi_pangkat(suku, var, p, titik)
            if hasil_p is None:
                return None
            neg_b = hasil_p[0].startswith("-")
            teks_b = hasil_p[0][1:].lstrip() if neg_b else hasil_p[0]
            neg_s = hasil_p[1].startswith("-")
            teks_s = hasil_p[1][1:].lstrip() if neg_s else hasil_p[1]
            suku_bagi.append((neg_b, teks_b))
            suku_sub.append((neg_s, teks_s))
        else:
            return None

    return _gabung_suku_latex(suku_bagi), _gabung_suku_latex(suku_sub)


def _derajat_efektif_akar(expr: sp.Expr, var: sp.Symbol) -> Optional[sp.Rational]:
    """Menghitung pangkat dominan efektif dari jumlah suku polinomial/akar kuadrat."""
    if not expr.has(var):
        return sp.Rational(0)
    suku_list = expr.args if isinstance(expr, sp.Add) else (expr,)
    max_deg: Optional[sp.Rational] = None
    for suku in suku_list:
        if not suku.has(var):
            d = sp.Rational(0)
        else:
            _, sisa = suku.as_coeff_Mul()
            if isinstance(sisa, sp.Pow) and sisa.exp == sp.Rational(1, 2):
                info = _derajat_dominan_polinomial(sp.expand(sisa.base), var)
                if info is None:
                    return None
                d = sp.Rational(info[0], 2)
            elif suku.is_polynomial(var):
                info = _derajat_dominan_polinomial(suku, var)
                if info is None:
                    return None
                d = sp.Rational(info[0])
            else:
                return None
        if max_deg is None or d > max_deg:
            max_deg = d
    return max_deg


def _ekstrak_dua_suku_akar(
    expr: sp.Expr, var: sp.Symbol, titik: sp.Expr
) -> Optional[Tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """
    Memisahkan konstanta dari bentuk A - B (dengan A -> +∞ dan B -> +∞ saat var -> titik)
    yang minimal satu sukunya berupa akar kuadrat dan A² - B² bebas akar.
    Mengembalikan (a, b, konstanta).
    """
    if not isinstance(expr, sp.Add):
        return None

    suku_pos: List[sp.Expr] = []
    suku_neg: List[sp.Expr] = []
    konst_list: List[sp.Expr] = []

    for suku in expr.args:
        if not suku.has(var):
            konst_list.append(suku)
            continue
        try:
            lim_suku = sp.limit(suku, var, titik)
        except Exception:
            return None
        if lim_suku is sp.oo:
            suku_pos.append(suku)
        elif lim_suku is -sp.oo:
            suku_neg.append(-suku)
        else:
            return None

    if not (suku_pos and suku_neg):
        return None

    a = sp.Add(*suku_pos)
    b = sp.Add(*suku_neg)
    konst = sp.Add(*konst_list) if konst_list else sp.Integer(0)

    if not (_mengandung_akar(a) or _mengandung_akar(b)):
        return None

    # Pastikan hasil A^2 - B^2 benar-benar bebas akar (tidak gagal pada 3 suku akar)
    num_raw = sp.expand(a**2 - b**2)
    if _mengandung_akar(num_raw):
        return None

    return a, b, konst


def _langkah_rasionalisasi(
    expr: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah perkalian sekawan untuk bentuk tak tentu ∞ - ∞ yang memuat akar."""
    pasangan = _ekstrak_dua_suku_akar(expr, var, titik)
    if pasangan is None:
        return None

    a, b, konst = pasangan
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    bentuk_awal = _format_jumlah_selisih(a, b, "-")
    sekawan_expr = a + b
    sekawan_latex = _format_jumlah_selisih(a, b, "+")
    num_raw = sp.expand(a**2 - b**2)

    penjelasan_ident = (
        f"Saat {var} → {titik_latex}, kedua suku membesar dengan tanda berlawanan sehingga "
        f"membentuk bentuk tak tentu ∞ − ∞ (A = {sp.latex(a)} dan B = {sp.latex(b)})."
    )
    if konst != 0:
        penjelasan_ident += (
            f" Pisahkan konstanta {sp.latex(konst)} terlebih dahulu menggunakan sifat linearitas limit: "
            f"lim (f({var}) + c) = lim f({var}) + c."
        )

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi bentuk tak tentu ∞ − ∞",
            penjelasan_ident,
            rf"\lim_{{{var_latex} \to {titik_latex}}} \left({bentuk_awal}\right) \longrightarrow \infty - \infty",
        ),
        _buat_langkah(
            "Kalikan dengan bentuk sekawan",
            "Kalikan pembilang dan penyebut dengan sekawan (A + B), lalu gunakan identitas (A − B)(A + B) = A² − B².",
            rf"\lim_{{{var_latex} \to {titik_latex}}} "
            rf"\left({bentuk_awal}\right) \cdot \frac{{{sekawan_latex}}}{{{sekawan_latex}}} "
            rf"= \lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}}",
        ),
    ]

    deg_num_info = _derajat_dominan_polinomial(num_raw, var)
    deg_den = _derajat_efektif_akar(sekawan_expr, var)
    lim_bagian_akar = (
        sp.simplify(hasil_akhir - konst)
        if hasil_akhir not in (sp.oo, -sp.oo, sp.nan, sp.zoo)
        else hasil_akhir
    )
    lim_bag_latex, _ = _format_hasil(lim_bagian_akar)

    # Kasus pembilang konstan (mis. sqrt(x+1) - sqrt(x) -> 1 / (sqrt(x+1) + sqrt(x)))
    if deg_num_info is not None and deg_num_info[0] == 0:
        lim_bagian_akar = sp.Integer(0)
        lim_bag_latex = "0"
        langkah.append(
            _buat_langkah(
                "Evaluasi limit konstanta dibagi tak hingga",
                f"Pembilang bernilai konstan ({sp.latex(num_raw)}), sedangkan penyebut membesar menuju +∞ "
                f"saat {var} → {titik_latex}, sehingga berlaku sifat k/∞ = 0.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}} = 0",
            )
        )
    else:
        p = (
            deg_den
            if (deg_den is not None and deg_den > 0)
            else (sp.Rational(deg_num_info[0]) if deg_num_info else None)
        )
        hasil_num = _latex_bagi_pangkat(num_raw, var, p, titik) if p is not None else None
        hasil_den = _latex_bagi_pangkat(sekawan_expr, var, p, titik) if p is not None else None

        if p is not None and hasil_num is not None and hasil_den is not None:
            pembagi_latex = sp.latex(var**p)
            p_is_odd_int = p.is_integer and int(p) % 2 == 1
            if titik is -sp.oo and p_is_odd_int:
                info_tanda = (
                    f"Karena {var} → −∞ dan pangkat {pembagi_latex} ganjil (bernilai negatif), "
                    f"berlaku √({sp.latex(var**(2*p))}) = |{pembagi_latex}| = −{pembagi_latex}, "
                    "sehingga tanda negatif muncul di depan akar."
                )
            elif titik is -sp.oo:
                info_tanda = (
                    f"Karena pangkat {pembagi_latex} genap, nilainya tetap positif meski {var} → −∞, "
                    f"sehingga √({sp.latex(var**(2*p))}) = {pembagi_latex}."
                )
            else:
                info_tanda = (
                    f"Karena {var} → +∞ (bernilai positif), berlaku √({sp.latex(var**(2*p))}) = {pembagi_latex}."
                )

            num_bagi_l, num_sub_l = hasil_num
            den_bagi_l, den_sub_l = hasil_den
            langkah.append(
                _buat_langkah(
                    f"Bagi pembilang dan penyebut dengan {pembagi_latex}",
                    f"{info_tanda} Bagi setiap suku dengan pangkat dominan penyebut ({pembagi_latex}).",
                    rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
                )
            )

            if deg_num_info is not None and deg_den is not None and deg_num_info[0] > deg_den:
                alasan_sub = (
                    f"Substitusikan setiap suku k/{var}ⁿ → 0 saat {var} → {titik_latex}. "
                    "Penyebut menuju konstanta tak nol sedangkan pembilang membesar tanpa batas."
                )
                rumus_sub = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} \longrightarrow {lim_bag_latex}"
            else:
                alasan_sub = (
                    f"Substitusikan sifat lim ({var} → {titik_latex}) k/{var}ⁿ = 0 untuk setiap suku pecahan."
                )
                rumus_sub = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {lim_bag_latex}"
            langkah.append(_buat_langkah("Substitusi suku menuju 0", alasan_sub, rumus_sub))
        else:
            langkah.append(
                _buat_langkah(
                    "Bagi dengan pangkat dominan dan evaluasi",
                    f"Sederhanakan dengan membagi pangkat tertinggi dari {var}, lalu substitusi suku k/{var}ⁿ → 0.",
                    rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}} = {lim_bag_latex}",
                )
            )

    if konst != 0:
        if konst.is_negative:
            eksp_konst = rf"{lim_bag_latex} - {sp.latex(-konst)}"
        else:
            eksp_konst = rf"{lim_bag_latex} + {sp.latex(konst)}"
        langkah.append(
            _buat_langkah(
                "Gabungkan kembali konstanta",
                f"Tambahkan kembali konstanta {sp.latex(konst)} yang dipisahkan di awal.",
                rf"{eksp_konst} = {hasil_latex}",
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
    """Menyusun langkah pembagian dengan pangkat tertinggi penyebut untuk pecahan polinomial."""
    info_num = _derajat_dominan_polinomial(num, var)
    info_den = _derajat_dominan_polinomial(den, var)
    if info_num is None or info_den is None:
        return None

    deg_num, lc_num = info_num
    deg_den, lc_den = info_den
    if deg_den == 0:
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    pembagi = var**deg_den
    pembagi_latex = sp.latex(pembagi)

    hasil_num = _latex_bagi_pangkat(num, var, sp.Rational(deg_den), titik)
    hasil_den = _latex_bagi_pangkat(den, var, sp.Rational(deg_den), titik)
    if hasil_num is None or hasil_den is None:
        return None
    num_bagi_l, num_sub_l = hasil_num
    den_bagi_l, den_sub_l = hasil_den

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi derajat tertinggi pembilang dan penyebut",
            f"Derajat pembilang adalah {deg_num} (koefisien utama {sp.latex(lc_num)}) "
            f"dan derajat penyebut adalah {deg_den} (koefisien utama {sp.latex(lc_den)}).",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
        ),
        _buat_langkah(
            f"Bagi pembilang dan penyebut dengan {pembagi_latex}",
            f"Bagi setiap suku dengan pangkat tertinggi penyebut ({pembagi_latex}), "
            f"lalu gunakan sifat lim ({var} → {titik_latex}) k/{var}ⁿ = 0 untuk n > 0.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
        ),
    ]

    if deg_num < deg_den:
        alasan = (
            f"Substitusikan semua suku k/{var}ⁿ → 0. Karena derajat pembilang ({deg_num}) < derajat penyebut ({deg_den}), "
            "pembilang menuju 0 sedangkan penyebut menuju konstanta tak nol sehingga limitnya 0."
        )
        rumus_akhir = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = \frac{{0}}{{{sp.latex(lc_den)}}} = 0"
    elif deg_num == deg_den:
        rasio_latex = rf"\frac{{{sp.latex(lc_num)}}}{{{sp.latex(lc_den)}}}"
        alasan = (
            f"Substitusikan semua suku k/{var}ⁿ → 0. Karena derajat pembilang ({deg_num}) = derajat penyebut ({deg_den}), "
            "hasil limit merupakan perbandingan koefisien pangkat tertingginya."
        )
        if rasio_latex == hasil_latex:
            rumus_akhir = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {hasil_latex}"
        else:
            rumus_akhir = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {rasio_latex} = {hasil_latex}"
    else:
        suku_dom = sp.simplify(lc_num / lc_den) * var**(deg_num - deg_den)
        alasan = (
            f"Substitusikan semua suku k/{var}ⁿ → 0. Penyebut menuju konstanta tak nol ({sp.latex(lc_den)}), "
            f"sedangkan pembilang masih memuat suku dominan {sp.latex(lc_num * var**(deg_num - deg_den))} "
            f"sehingga nilainya mengikuti {sp.latex(suku_dom)} saat {var} → {titik_latex}."
        )
        rumus_akhir = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} \sim {sp.latex(suku_dom)} \longrightarrow {hasil_latex}"

    langkah.append(_buat_langkah("Substitusi dan simpulkan hasil limit", alasan, rumus_akhir))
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

    deg_num = _derajat_efektif_akar(num, var)
    deg_den = _derajat_efektif_akar(den, var)
    p = deg_den if (deg_den is not None and deg_den > 0) else deg_num

    if p is not None and p > 0:
        hasil_num = _latex_bagi_pangkat(num, var, p, titik)
        hasil_den = _latex_bagi_pangkat(den, var, p, titik)
    else:
        hasil_num = hasil_den = None

    if p is not None and hasil_num is not None and hasil_den is not None:
        pembagi_latex = sp.latex(var**p)
        p_is_odd = p.is_integer and int(p) % 2 == 1
        if titik is -sp.oo and p_is_odd:
            catatan_tanda = (
                f"Saat {var} → −∞ (negatif), berlaku √({sp.latex(var**(2*p))}) = |{pembagi_latex}| = −{pembagi_latex}. "
                f"Jadi saat membagi suku akar dengan {pembagi_latex}, muncul tanda negatif di depan akar."
            )
        else:
            catatan_tanda = (
                f"Gunakan aturan √({sp.latex(var**(2*p))}) = |{pembagi_latex}| = {pembagi_latex} "
                f"untuk {var} → {titik_latex}, lalu bagi pembilang dan penyebut dengan {pembagi_latex}."
            )
        num_bagi_l, num_sub_l = hasil_num
        den_bagi_l, den_sub_l = hasil_den
        return [
            _buat_langkah(
                f"Identifikasi pecahan akar dan bagi dengan {pembagi_latex}",
                catatan_tanda,
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} "
                rf"= \lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
            ),
            _buat_langkah(
                "Substitusi suku menuju 0",
                f"Substitusikan sifat lim ({var} → {titik_latex}) k/{var}ⁿ = 0 untuk setiap suku pecahan.",
                rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {hasil_latex}",
            ),
        ]

    catatan_tanda = (
        f"Perhatikan bahwa saat {var} → −∞ (negatif), nilai √({var}²) = |{var}| = −{var}. "
        "Saat mengeluarkan faktor dari dalam akar, tanda negatif muncul."
        if titik is -sp.oo
        else f"Karena {var} → +∞ (positif), berlaku √({var}²) = |{var}| = {var}. "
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


def _batas_trig_pembilang(num: sp.Expr, var: sp.Symbol) -> Optional[Tuple[sp.Expr, sp.Expr]]:
    """
    Menentukan batas konstan [bawah, atas] untuk pembilang terbatas seperti
    k*sin(f(x)), k*cos(f(x)), atau c + k*sin(f(x)).
    """
    def _cek_sin_cos(term: sp.Expr) -> Optional[sp.Expr]:
        koef, sisa = term.as_coeff_Mul()
        if koef.has(var):
            return None
        if isinstance(sisa, (sp.sin, sp.cos)):
            return sp.Abs(koef)
        return None

    amp = _cek_sin_cos(num)
    if amp is not None:
        return -amp, amp

    if isinstance(num, sp.Add):
        konst = sp.Integer(0)
        total_amp = sp.Integer(0)
        ada_trig = False
        for arg in num.args:
            if not arg.has(var):
                konst += arg
            else:
                a = _cek_sin_cos(arg)
                if a is None:
                    return None
                total_amp += a
                ada_trig = True
        if ada_trig:
            return konst - total_amp, konst + total_amp
    return None


def _langkah_trig_tak_hingga(
    expr: sp.Expr,
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    soal_latex: str,
    hasil_latex: str,
) -> List[Dict[str, str]]:
    titik_latex = sp.latex(titik)

    if isinstance(hasil_akhir, AccumBounds):
        return [
            _buat_langkah(
                "Evaluasi perilaku osilasi",
                f"Saat {var} → {titik_latex}, fungsi trigonometri terus berosilasi sehingga tidak menuju satu nilai tetap.",
                rf"{soal_latex} = {hasil_latex}",
            )
        ]

    if hasil_akhir == 0 and den != 1:
        batas = _batas_trig_pembilang(num, var)
        if batas is not None:
            lo, hi = batas
            return [
                _buat_langkah(
                    "Terapkan Teorema Apit (Squeeze Theorem)",
                    f"Pembilang terbatas pada interval [{sp.latex(lo)}, {sp.latex(hi)}], "
                    f"sedangkan penyebut |{sp.latex(den)}| membesar tanpa batas saat {var} → {titik_latex}.",
                    rf"\frac{{{sp.latex(lo)}}}{{|{sp.latex(den)}|}} \le \frac{{{sp.latex(num)}}}{{|{sp.latex(den)}|}} "
                    rf"\le \frac{{{sp.latex(hi)}}}{{|{sp.latex(den)}|}}",
                ),
                _buat_langkah(
                    "Ambil limit di kedua batas",
                    f"Saat {var} → {titik_latex}, batas kiri dan batas kanan sama-sama menuju 0, "
                    "sehingga berdasarkan Teorema Apit limit fungsi bernilai 0.",
                    rf"{soal_latex} = 0",
                ),
            ]

    u = sp.Symbol("u")
    expr_u = sp.simplify(expr.subs(var, 1 / u))
    if expr_u != expr and not expr_u.has(var) and _mengandung_trig(expr_u):
        arah = "0^+" if titik is sp.oo else "0^-"
        return [
            _buat_langkah(
                f"Lakukan substitusi u = 1/{var}",
                f"Karena {var} → {titik_latex}, maka u = 1/{var} → {arah.replace('^', '')}. "
                "Ubah bentuk limit ke dalam variabel u.",
                rf"{soal_latex} = \lim_{{u \to {arah}}} \left({sp.latex(expr_u)}\right)",
            ),
            _buat_langkah(
                "Evaluasi limit trigonometri standar",
                "Gunakan sifat dasar limit trigonometri saat u → 0 untuk memperoleh hasil akhir:",
                rf"\lim_{{u \to {arah}}} \left({sp.latex(expr_u)}\right) = {hasil_latex}",
            ),
        ]

    return [
        _buat_langkah(
            "Evaluasi limit fungsi trigonometri di tak hingga",
            "Gunakan sifat keterbatasan fungsi trigonometri dan analisis simbolik untuk menentukan nilainya.",
            rf"{soal_latex} = {hasil_latex}",
        )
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

    # 1. Pola selisih akar (bentuk tak tentu ∞ - ∞) -> rasionalisasi sekawan
    langkah_akar_selisih = _langkah_rasionalisasi(expr, var, titik, hasil_akhir, hasil_latex)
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

    # Hindari pemfaktoran isi akar oleh sp.together jika expr sudah berupa satu pecahan
    num, den = sp.fraction(expr)
    if den == 1:
        num, den = sp.fraction(sp.together(expr))

    # 2. Pola pecahan polinomial -> bagi pangkat tertinggi penyebut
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

        # 3. Pola pecahan dengan akar (mis. sqrt(4x^2+1)/(x-3))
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

    # 4. Kasus trigonometri di tak hingga (Teorema Apit, substitusi u = 1/x, atau osilasi)
    if _mengandung_trig(expr):
        langkah = _langkah_trig_tak_hingga(
            expr, num, den, var, titik, hasil_akhir, soal_latex, hasil_latex
        )
        return {
            "berhasil": True,
            "jenis": "Limit Tak Hingga",
            "soal_latex": soal_latex,
            "hasil_latex": hasil_latex,
            "hasil_teks": hasil_teks,
            "langkah": langkah,
            "error": None,
        }

    # 5. Fallback umum (polinomial tunggal, eksponensial, logaritma, bentuk e, dll.)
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
