"""Solver dan generator langkah penyelesaian untuk Limit Fungsi di Tak Hingga."""

import re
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


def _teks_expr(expr: sp.Expr) -> str:
    """Format ekspresi ringkas untuk teks penjelasan (bukan LaTeX)."""
    return str(expr).replace("**", "^").replace("*", "·")


def _latex_ke_teks(teks: str) -> str:
    """Mengubah LaTeX sederhana keluaran _latex_bagi_pangkat ke teks yang mudah dibaca."""
    hasil = teks.replace(r"\left", "").replace(r"\right", "")
    hasil = re.sub(r"\^\{([^{}]+)\}", r"^\1", hasil)
    hasil = re.sub(r"\\frac\{(\d+)\}\{([^{}]+)\}", r"\1/\2", hasil)
    hasil = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/\2", hasil)

    bagian: List[str] = []
    i = 0
    while i < len(hasil):
        if hasil.startswith(r"\sqrt{", i):
            awal = i + len(r"\sqrt{")
            kedalaman = 1
            j = awal
            while j < len(hasil) and kedalaman > 0:
                if hasil[j] == "{":
                    kedalaman += 1
                elif hasil[j] == "}":
                    kedalaman -= 1
                j += 1
            isi = hasil[awal : j - 1] if kedalaman == 0 else hasil[awal:]
            bagian.append("sqrt(" + isi + ")")
            i = j
        else:
            bagian.append(hasil[i])
            i += 1
    return "".join(bagian).replace(r"\infty", "∞").replace("{", "").replace("}", "")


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


def _ekstrak_kelompok_akar(
    expr: sp.Expr, var: sp.Symbol, titik: sp.Expr
) -> Optional[Tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """
    Memisahkan konstanta dari bentuk A - B (suku A → +∞, suku B → +∞ saat var → titik)
    dengan minimal satu suku akar kuadrat dan A² - B² bebas akar.
    Mendukung dua suku atau lebih pada masing-masing kelompok.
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

    num_raw = sp.expand(a**2 - b**2)
    if _mengandung_akar(num_raw):
        return None

    return a, b, konst


def _aturan_tanda_akar(
    var: sp.Symbol, titik: sp.Expr, p: sp.Rational
) -> Tuple[str, str]:
    pembagi_latex = sp.latex(var**p)
    pembagi_teks = _teks_expr(var**p)
    p_is_odd = p.is_integer and int(p) % 2 == 1
    if titik is -sp.oo and p_is_odd:
        penjelasan = (
            f"Karena {var} → −∞ (bernilai negatif), berlaku √({_teks_expr(var**(2*p))}) "
            f"= |{pembagi_teks}| = −{pembagi_teks}. Saat membagi suku akar dengan "
            f"{pembagi_teks}, muncul tanda negatif di depan akar."
        )
        return pembagi_latex, penjelasan
    penjelasan = (
        f"Karena {var} → {_format_batas(titik)[1]}, berlaku √({_teks_expr(var**(2*p))}) "
        f"= |{pembagi_teks}| = {pembagi_teks}."
    )
    return pembagi_latex, penjelasan


def _langkah_rasionalisasi(
    expr: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah rasionalisasi sekawan per tahap untuk bentuk ∞ - ∞."""
    pasangan = _ekstrak_kelompok_akar(expr, var, titik)
    if pasangan is None:
        return None

    a, b, konst = pasangan
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    soal_latex = rf"\lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(expr)}\right)"
    bentuk_awal = _format_jumlah_selisih(a, b, "-")
    sekawan_expr = a + b
    sekawan_latex = _format_jumlah_selisih(a, b, "+")
    a_sq = sp.expand(a**2)
    b_sq = sp.expand(b**2)
    num_raw = sp.expand(a**2 - b**2)

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi bentuk limit dan teknik yang dipakai",
            f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. "
            "Kedua kelompok akar membesar tanpa batas sehingga selisihnya membentuk tak tentu ∞ − ∞; "
            "substitusi langsung tidak memungkinkan. Teknik: perkalian dengan sekawan (A + B), "
            "lalu pemfaktoran/penyederhanaan. "
            + ("Analisis tanda diperlukan karena x mendekati negatif tak hingga."
               if titik == -sp.oo else ""),
            soal_latex,
        ),
        _buat_langkah(
            "Tentukan kelompok A dan B",
            f"Kelompok positif A = {_teks_expr(a)} dan kelompok negatif B = {_teks_expr(b)}, "
            "sehingga soal dapat ditulis sebagai A − B.",
            rf"A - B = {bentuk_awal}",
        ),
    ]

    if konst != 0:
        langkah.append(
            _buat_langkah(
                "Pisahkan konstanta terlebih dahulu",
                f"Ada suku konstanta {_teks_expr(konst)} yang tidak ikut membesar. "
                "Pisahkan dengan sifat linearitas limit, lalu hitung bagian A − B dahulu: "
                "lim (f + c) = lim f + c.",
                rf"{soal_latex} = \lim_{{{var_latex} \to {titik_latex}}} \left({bentuk_awal}\right) "
                rf"+ {sp.latex(konst)}",
            )
        )

    langkah.extend(
        [
            _buat_langkah(
                "Hitung kuadrat A",
                f"Kuadratkan seluruh kelompok A = {_teks_expr(a)} dan susun ulang hasilnya.",
                rf"A^2 = {sp.latex(a_sq)}",
            ),
            _buat_langkah(
                "Hitung kuadrat B",
                f"Kuadratkan seluruh kelompok B = {_teks_expr(b)} dan susun ulang hasilnya.",
                rf"B^2 = {sp.latex(b_sq)}",
            ),
            _buat_langkah(
                "Kurangkan A² − B² agar akar hilang",
                "Selisih kuadrat menghilangkan bagian akar sehingga pembilang menjadi ekspresi polinomial.",
                rf"A^2 - B^2 = {_teks_expr(a_sq)} - ({_teks_expr(b_sq)}) = {sp.latex(num_raw)}",
            ),
            _buat_langkah(
                "Kalikan pembilang dan penyebut dengan sekawan (A + B)",
                "Gunakan identitas (A − B)(A + B) = A² − B². "
                "Penyebut menjadi A + B yang tetap memuat akar.",
                rf"{bentuk_awal} \cdot \frac{{{sekawan_latex}}}{{{sekawan_latex}}} "
                rf"= \frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}}",
            ),
        ]
    )

    deg_num_info = _derajat_dominan_polinomial(num_raw, var)
    deg_den = _derajat_efektif_akar(sekawan_expr, var)
    try:
        lim_bagian_akar = (
            sp.simplify(hasil_akhir - konst)
            if hasil_akhir not in (sp.oo, -sp.oo, sp.nan, sp.zoo)
            else hasil_akhir
        )
    except Exception:
        lim_bagian_akar = hasil_akhir
    lim_bag_latex, lim_bag_teks = _format_hasil(lim_bagian_akar)

    p = (
        deg_den
        if (deg_den is not None and deg_den > 0)
        else (sp.Rational(deg_num_info[0]) if deg_num_info else None)
    )
    hasil_num = _latex_bagi_pangkat(num_raw, var, p, titik) if p is not None else None
    hasil_den = _latex_bagi_pangkat(sekawan_expr, var, p, titik) if p is not None else None

    if deg_num_info is not None and deg_num_info[0] == 0 and p is not None and hasil_num and hasil_den:
        langkah.extend(
            [
                _buat_langkah(
                    "Tentukan pembagi pangkat dominan",
                    f"Pembilang sudah berupa konstanta {_teks_expr(num_raw)}, sedangkan penyebut "
                    f"membesar tanpa batas. Kita tetap bagi dengan {_teks_expr(var**p)} untuk melihat bentuknya.",
                    rf"\frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}}",
                ),
                _buat_langkah(
                    "Bandingkan konstanta dengan penyebut yang membesar",
                    f"Pembilang tetap {_teks_expr(num_raw)} sedangkan penyebut menuju tak hingga, "
                    "sehingga berlaku sifat k/∞ = 0.",
                    rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}} = 0",
                ),
            ]
        )
    elif p is not None and hasil_num is not None and hasil_den is not None:
        pembagi_latex, aturan_tanda = _aturan_tanda_akar(var, titik, p)
        pembagi_teks = _teks_expr(var**p)
        num_bagi_l, num_sub_l = hasil_num
        den_bagi_l, den_sub_l = hasil_den
        num_bagi_t, den_bagi_t = _latex_ke_teks(num_bagi_l), _latex_ke_teks(den_bagi_l)
        num_sub_t, den_sub_t = _latex_ke_teks(num_sub_l), _latex_ke_teks(den_sub_l)

        langkah.extend(
            [
                _buat_langkah(
                    "Pilih pangkat dominan sebagai pembagi",
                    f"Pangkat dominan pada penyebut A + B adalah {pembagi_teks}. "
                    f"Kita akan membagi pembilang dan penyebut dengan {pembagi_teks}.",
                    rf"\text{{pembagi}} = {pembagi_latex}",
                ),
                _buat_langkah(
                    "Ingat aturan akar terhadap tanda variabel",
                    aturan_tanda,
                    rf"\sqrt{{{_teks_expr(var**(2*p))}}} = \left|{pembagi_latex}\right|",
                ),
                _buat_langkah(
                    "Bagi pembilang dengan pangkat dominan",
                    f"Bagikan {pembagi_teks} ke setiap suku pembilang: "
                    f"diperoleh {num_bagi_t}.",
                    rf"\frac{{{sp.latex(num_raw)}}}{{{pembagi_latex}}} = {num_bagi_l}",
                ),
                _buat_langkah(
                    "Bagi penyebut (A + B) dengan pangkat dominan",
                    f"Keluarkan faktor dominan dari tiap akar pada A + B, lalu bagi dengan "
                    f"{pembagi_teks}: diperoleh {den_bagi_t}.",
                    rf"\frac{{{sekawan_latex}}}{{{pembagi_latex}}} = {den_bagi_l}",
                ),
                _buat_langkah(
                    "Tuliskan pecahan setelah pembagian",
                    "Gabungkan kedua hasil pembagian di atas menjadi satu pecahan yang lebih sederhana.",
                    rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
                ),
                _buat_langkah(
                    "Ingat sifat k/xⁿ → 0 saat menuju tak hingga",
                    f"Untuk setiap pangkat n > 0, berlaku lim({var} → {_format_batas(titik)[1]}) "
                    f"k/{var}ⁿ = 0 karena penyebut membesar tanpa batas.",
                    rf"\lim_{{{var_latex} \to {_format_batas(titik)[0]}}} \frac{{k}}{{{var_latex}^n}} = 0 \quad (n > 0)",
                ),
                _buat_langkah(
                    "Substitusikan nol pada pembilang hasil bagi",
                    f"Setiap suku berbentuk k/{var}ⁿ diganti 0, sehingga pembilang menjadi {num_sub_t}.",
                    rf"{num_bagi_l} \longrightarrow {num_sub_l}",
                ),
                _buat_langkah(
                    "Substitusikan nol pada penyebut hasil bagi",
                    f"Lakukan hal yang sama pada penyebut sehingga menjadi {den_sub_t}.",
                    rf"{den_bagi_l} \longrightarrow {den_sub_l}",
                ),
                _buat_langkah(
                    "Hitung limit bagian akar",
                    f"Bagi {num_sub_t} dengan {den_sub_t} sehingga diperoleh {lim_bag_teks}.",
                    rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {lim_bag_latex}",
                ),
            ]
        )
    else:
        langkah.append(
            _buat_langkah(
                "Bagi dengan pangkat dominan dan evaluasi",
                f"Keluarkan faktor dominan dari akar, bagi pembilang dan penyebut, lalu gunakan "
                f"sifat k/{var}ⁿ → 0 saat {var} → {_format_batas(titik)[1]}.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} "
                rf"\frac{{{sp.latex(num_raw)}}}{{{sekawan_latex}}} = {lim_bag_latex}",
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
                f"Tambahkan kembali konstanta {_teks_expr(konst)} yang dipisahkan di awal.",
                rf"{eksp_konst} = {hasil_latex}",
            )
        )

    langkah.append(
        _buat_langkah(
            "Tulis jawaban akhir",
            f"Nilai limit yang diperoleh adalah {_latex_ke_teks(hasil_latex)}.",
            rf"{soal_latex} = {hasil_latex}",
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
    """Menyusun langkah pembagian pangkat tertinggi penyebut per tahap untuk pecahan polinomial."""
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
    soal_latex = rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"
    pembagi = var**deg_den
    pembagi_latex = sp.latex(pembagi)

    hasil_num = _latex_bagi_pangkat(num, var, sp.Rational(deg_den), titik)
    hasil_den = _latex_bagi_pangkat(den, var, sp.Rational(deg_den), titik)
    if hasil_num is None or hasil_den is None:
        return None
    num_bagi_l, num_sub_l = hasil_num
    den_bagi_l, den_sub_l = hasil_den
    pembagi_teks = _teks_expr(pembagi)
    num_bagi_t, den_bagi_t = _latex_ke_teks(num_bagi_l), _latex_ke_teks(den_bagi_l)
    num_sub_t, den_sub_t = _latex_ke_teks(num_sub_l), _latex_ke_teks(den_sub_l)

    langkah: List[Dict[str, str]] = [
        _buat_langkah(
            "Identifikasi bentuk limit dan teknik yang dipakai",
            f"Kita mencari limit fungsi rasional saat {var} → {_format_batas(titik)[1]}. "
            "Teknik: perbandingan derajat pembilang dan penyebut beserta koefisien utamanya, "
            f"dengan membagi keduanya dengan {_teks_expr(var**deg_den)}."
            + (" Analisis tanda diperlukan karena arah pendekatan negatif tak hingga."
               if titik == -sp.oo else ""),
            soal_latex,
        ),
        _buat_langkah(
            "Tentukan pangkat tertinggi pada pembilang",
            f"Pangkat tertinggi {var} di pembilang adalah {var}^{deg_num} "
            f"dengan koefisien utama {_teks_expr(lc_num)}.",
            rf"{sp.latex(num)} \sim {sp.latex(lc_num * var**deg_num)}",
        ),
        _buat_langkah(
            "Tentukan pangkat tertinggi pada penyebut",
            f"Pangkat tertinggi {var} di penyebut adalah {var}^{deg_den} "
            f"dengan koefisien utama {_teks_expr(lc_den)}. "
            f"Maka pembagi bersama yang dipilih adalah {pembagi_teks}.",
            rf"{sp.latex(den)} \sim {sp.latex(lc_den * var**deg_den)}"
            rf"\quad\Longrightarrow\quad \text{{pembagi}} = {pembagi_latex}",
        ),
        _buat_langkah(
            "Tuliskan bentuk pecahan setelah memilih pembagi",
            f"Bagikan {pembagi_teks} ke pembilang dan ke penyebut: "
            f"bentuknya menjadi (f({var}) / {pembagi_teks}) ÷ (g({var}) / {pembagi_teks}).",
            rf"\frac{{{sp.latex(num)} / {pembagi_latex}}}{{{sp.latex(den)} / {pembagi_latex}}}",
        ),
        _buat_langkah(
            "Bagi setiap suku pada pembilang",
            f"Setiap suku dibagi {pembagi_teks}: suku berpangkat sama menjadi konstanta, "
            f"suku berpangkat lebih kecil menjadi pecahan k/{var}ⁿ. "
            f"Hasilnya: {num_bagi_t}.",
            rf"\frac{{{sp.latex(num)}}}{{{pembagi_latex}}} = {num_bagi_l}",
        ),
        _buat_langkah(
            "Bagi setiap suku pada penyebut",
            f"Lakukan pembagian yang sama pada penyebut sehingga diperoleh {den_bagi_t}.",
            rf"\frac{{{sp.latex(den)}}}{{{pembagi_latex}}} = {den_bagi_l}",
        ),
        _buat_langkah(
            "Gabungkan menjadi pecahan baru",
            "Tuliskan kembali pembilang dan penyebut hasil pembagian sebelum substitusi.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
        ),
        _buat_langkah(
            "Ingat sifat k/xⁿ → 0 saat menuju tak hingga",
            f"Untuk n > 0, berlaku lim({var} → {_format_batas(titik)[1]}) "
            f"k/{var}ⁿ = 0 karena {var} membesar tanpa batas.",
            rf"\lim_{{{var_latex} \to {_format_batas(titik)[0]}}} \frac{{k}}{{{var_latex}^n}} = 0 \quad (n > 0)",
        ),
        _buat_langkah(
            "Substitusikan nol pada pembilang",
            f"Ganti setiap suku k/{var}ⁿ dengan 0; pembilang menjadi {num_sub_t}.",
            rf"{num_bagi_l} \longrightarrow {num_sub_l}",
        ),
        _buat_langkah(
            "Substitusikan nol pada penyebut",
            f"Ganti setiap suku k/{var}ⁿ dengan 0; penyebut menjadi {den_sub_t}.",
            rf"{den_bagi_l} \longrightarrow {den_sub_l}",
        ),
    ]

    if deg_num < deg_den:
        langkah.append(
            _buat_langkah(
                "Hitung hasil limit",
                f"Derajat pembilang ({deg_num}) lebih kecil daripada derajat penyebut ({deg_den}): "
                f"pembilang menuju 0 sedangkan penyebut menuju {_teks_expr(lc_den)}, sehingga hasilnya 0.",
                rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = \frac{{0}}{{{sp.latex(lc_den)}}} = 0",
            )
        )
    elif deg_num == deg_den:
        rasio_latex = rf"\frac{{{sp.latex(lc_num)}}}{{{sp.latex(lc_den)}}}"
        alasan = (
            f"Derajat pembilang ({deg_num}) sama dengan derajat penyebut ({deg_den}), "
            f"sehingga hasilnya perbandingan koefisien utama {_teks_expr(lc_num)} / {_teks_expr(lc_den)} "
            f"= {_latex_ke_teks(hasil_latex)}."
        )
        rumus_akhir = (
            rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {hasil_latex}"
            if rasio_latex == hasil_latex
            else rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} = {rasio_latex} = {hasil_latex}"
        )
        langkah.append(_buat_langkah("Hitung hasil limit", alasan, rumus_akhir))
    else:
        suku_dom = sp.simplify(lc_num / lc_den) * var**(deg_num - deg_den)
        alasan = (
            f"Derajat pembilang ({deg_num}) lebih besar daripada derajat penyebut ({deg_den}). "
            f"Penyebut menjadi {_teks_expr(lc_den)} (konstanta tak nol), sedangkan pembilang "
            f"masih memuat suku dominan {_teks_expr(lc_num * var**(deg_num - deg_den))}. "
            f"Maka perilakunya mengikuti {_teks_expr(suku_dom)} → {_latex_ke_teks(hasil_latex)}."
        )
        rumus_akhir = rf"\frac{{{num_sub_l}}}{{{den_sub_l}}} \sim {sp.latex(suku_dom)} \longrightarrow {hasil_latex}"
        langkah.append(_buat_langkah("Hitung hasil limit", alasan, rumus_akhir))

    langkah.append(
        _buat_langkah(
            "Tulis jawaban akhir",
            f"Nilai limit yang diperoleh adalah {_latex_ke_teks(hasil_latex)}.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} = {hasil_latex}",
        )
    )
    return langkah


def _langkah_akar_rasional_campuran(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_akhir: sp.Expr,
    hasil_latex: str,
    soal_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Langkah rinci untuk pecahan berpangkat akar di pembilang dan pecahan rasional di penyebut."""
    if titik is not sp.oo or not _mengandung_akar(num) or _mengandung_akar(den):
        return None

    ekstrak = _ekstrak_kelompok_akar(num, var, titik)
    if ekstrak is None:
        return None
    a, b, konst = ekstrak
    if konst != 0:
        return None

    den_gabung = sp.together(den)
    dn, dd = sp.fraction(den_gabung)
    if not (dn.is_polynomial(var) and dd.is_polynomial(var)):
        return None
    dn_exp = sp.expand(dn)
    dd_exp = sp.expand(dd)
    info_dn = _derajat_dominan_polinomial(dn_exp, var)
    info_dd = _derajat_dominan_polinomial(dd_exp, var)
    if info_dn is None or info_dd is None:
        return None
    deg_dn, lc_dn = info_dn
    deg_dd, lc_dd = info_dd

    try:
        lim_num = sp.limit(num, var, titik)
        lim_den = sp.limit(den, var, titik)
    except Exception:
        return None
    if any(v in (sp.nan, sp.zoo, sp.oo, -sp.oo) for v in (lim_num, lim_den)):
        return None
    if lim_den == 0 or sp.simplify(lim_num / lim_den - hasil_akhir) != 0:
        return None

    a_sq = sp.expand(a**2)
    b_sq = sp.expand(b**2)
    num_raw = sp.expand(a_sq - b_sq)
    bagi_num = _latex_bagi_pangkat(num_raw, var, sp.Integer(1), titik)
    bagi_sekawan = _latex_bagi_pangkat(a + b, var, sp.Integer(1), titik)
    if bagi_num is None or bagi_sekawan is None:
        return None
    num_bagi_l, num_sub_l = bagi_num
    sek_bagi_l, sek_sub_l = bagi_sekawan

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    return [
        _buat_langkah(
            "Identifikasi bentuk limit dan teknik yang dipakai",
            f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. "
            "Pembilang memuat akar kuadrat yang dikurangi suku linear sehingga membentuk tak tentu "
            "∞ − ∞ dan diselesaikan dengan perkalian sekawan. Penyebut berupa selisih pecahan rasional "
            "sehingga disamakan penyebut lalu dibandingkan derajat dan koefisien utamanya. "
            f"Karena {var} → +∞, berlaku √({var}²) = |{var}| = {var}.",
            soal_latex,
        ),
        _buat_langkah(
            "Pisahkan pembilang N dan penyebut D",
            f"Tulis f({var}) = N / D dengan N = {_teks_expr(num)} dan D = {_teks_expr(den)}.",
            rf"f({var_latex}) = \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
        ),
        _buat_langkah(
            "Pembilang: kenali bentuk ∞ − ∞ lalu pilih sekawan",
            f"Tulis N = A − B dengan A = {_teks_expr(a)} dan B = {_teks_expr(b)}. "
            "Keduanya menuju +∞ sehingga selisihnya tak tentu dan perlu dikalikan sekawan (A + B).",
            rf"A = {sp.latex(a)}, \qquad B = {sp.latex(b)}",
        ),
        _buat_langkah(
            "Pembilang: kalikan dengan sekawan (A + B)",
            "Gunakan identitas (A − B)(A + B) = A² − B² agar akar hilang dari pembilang.",
            rf"N = \left({sp.latex(a)} - {sp.latex(b)}\right) \cdot "
            rf"\frac{{{sp.latex(a)} + {sp.latex(b)}}}{{{sp.latex(a)} + {sp.latex(b)}}} "
            rf"= \frac{{A^2 - B^2}}{{A + B}}",
        ),
        _buat_langkah(
            "Pembilang: hitung A² dan B²",
            f"Kuadratkan masing-masing kelompok: A² = {_teks_expr(a_sq)} dan B² = {_teks_expr(b_sq)}.",
            rf"A^2 = {sp.latex(a_sq)}, \qquad B^2 = {sp.latex(b_sq)}",
        ),
        _buat_langkah(
            "Pembilang: sederhanakan A² − B²",
            f"Kurangkan kedua kuadrat sehingga suku x² saling menghilangkan dan tersisa {_teks_expr(num_raw)}.",
            rf"A^2 - B^2 = {sp.latex(a_sq)} - \left({sp.latex(b_sq)}\right) = {sp.latex(num_raw)}",
        ),
        _buat_langkah(
            "Pembilang: bagi pembilang dan penyebut dengan x",
            f"Pembilang menjadi {_latex_ke_teks(num_bagi_l)} dan penyebut sekawan menjadi "
            f"{_latex_ke_teks(sek_bagi_l)}.",
            rf"N = \frac{{{sp.latex(num_raw)}}}{{{sp.latex(a)} + {sp.latex(b)}}} "
            rf"= \frac{{{num_bagi_l}}}{{{sek_bagi_l}}}",
        ),
        _buat_langkah(
            "Pembilang: substitusikan x → ∞ (k/xⁿ → 0)",
            f"Semua suku berbentuk k/xⁿ menuju 0 sehingga N menjadi "
            f"{_latex_ke_teks(num_sub_l)} / ({_latex_ke_teks(sek_sub_l)}) = {_teks_expr(lim_num)}.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} N = "
            rf"\frac{{{num_sub_l}}}{{{sek_sub_l}}} = {sp.latex(lim_num)}",
        ),
        _buat_langkah(
            "Penyebut: samakan penyebut dua pecahan",
            f"Gabungkan {_teks_expr(den)} memakai penyebut bersama {_teks_expr(sp.factor(dd))}.",
            rf"D = {sp.latex(den_gabung)}",
        ),
        _buat_langkah(
            "Penyebut: sederhanakan pembilang gabungan",
            f"Pembilang gabungan menjadi {_teks_expr(dn_exp)} dan penyebutnya menjadi {_teks_expr(dd_exp)}.",
            rf"D = {sp.latex(den)} = \frac{{{sp.latex(dn_exp)}}}{{{sp.latex(dd_exp)}}}",
        ),
        _buat_langkah(
            "Penyebut: tentukan limit dengan perbandingan derajat",
            f"Derajat pembilang dan penyebut sama-sama {deg_dn}; koefisien utamanya "
            f"{_teks_expr(lc_dn)} dan {_teks_expr(lc_dd)}, sehingga limit D = "
            f"{_teks_expr(lc_dn)}/{_teks_expr(lc_dd)} = {_teks_expr(lim_den)}.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} D = "
            rf"\frac{{{sp.latex(dn_exp)}}}{{{sp.latex(dd_exp)}}} = "
            rf"\frac{{{sp.latex(lc_dn)}}}{{{sp.latex(lc_dd)}}} = {sp.latex(lim_den)}",
        ),
        _buat_langkah(
            "Gabungkan limit pembilang dan penyebut",
            f"Karena limit penyebut {_teks_expr(lim_den)} tidak nol, limit pecahan adalah "
            f"hasil bagi limit pembilang dan limit penyebut: "
            f"{_teks_expr(lim_num)} / {_teks_expr(lim_den)} = {_teks_expr(hasil_akhir)}.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} f({var_latex}) = "
            rf"\frac{{\lim N}}{{\lim D}} = "
            rf"\frac{{{sp.latex(lim_num)}}}{{{sp.latex(lim_den)}}} = {sp.latex(hasil_akhir)}",
        ),
        _buat_langkah(
            "Tulis jawaban akhir",
            f"Nilai limit yang diperoleh adalah {_teks_expr(hasil_akhir)}.",
            rf"{soal_latex} = {hasil_latex}",
        ),
    ]


def _langkah_pecahan_akar(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    hasil_latex: str,
) -> Optional[List[Dict[str, str]]]:
    """Menyusun langkah pecahan bermakar per tahap (memperhatikan |x| saat x -> -∞)."""
    if not (_mengandung_akar(num) or _mengandung_akar(den)):
        return None

    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    soal_latex = rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}"

    deg_num = _derajat_efektif_akar(num, var)
    deg_den = _derajat_efektif_akar(den, var)
    p = deg_den if (deg_den is not None and deg_den > 0) else deg_num

    if p is not None and p > 0:
        hasil_num = _latex_bagi_pangkat(num, var, p, titik)
        hasil_den = _latex_bagi_pangkat(den, var, p, titik)
    else:
        hasil_num = hasil_den = None

    if p is not None and hasil_num is not None and hasil_den is not None:
        pembagi_latex, aturan_tanda = _aturan_tanda_akar(var, titik, p)
        pembagi_teks = _teks_expr(var**p)
        num_bagi_l, num_sub_l = hasil_num
        den_bagi_l, den_sub_l = hasil_den
        num_bagi_t, den_bagi_t = _latex_ke_teks(num_bagi_l), _latex_ke_teks(den_bagi_l)
        num_sub_t, den_sub_t = _latex_ke_teks(num_sub_l), _latex_ke_teks(den_sub_l)
        return [
            _buat_langkah(
                "Tulis soal dan arah pendekatan",
                f"Kita mencari limit pecahan yang memuat akar saat {var} → {_format_batas(titik)[1]}. "
                "Metode yang dipakai: keluarkan faktor dominan dari dalam akar, lalu bagi "
                "pembilang dan penyebut dengan pangkat tersebut.",
                soal_latex,
            ),
            _buat_langkah(
                "Tentukan pangkat dominan di dalam akar",
                f"Pangkat dominan efektif adalah {_teks_expr(var**p)}, sehingga pembagi yang dipilih "
                f"adalah {pembagi_teks}.",
                rf"\text{{pembagi}} = {pembagi_latex}",
            ),
            _buat_langkah(
                "Ingat aturan akar terhadap tanda variabel",
                aturan_tanda,
                rf"\sqrt{{{_teks_expr(var**(2*p))}}} = \left|{pembagi_latex}\right|",
            ),
            _buat_langkah(
                "Bagi pembilang dengan pangkat dominan",
                f"Keluarkan faktor dominan dari akar pada pembilang, lalu bagi dengan "
                f"{pembagi_teks}: diperoleh {num_bagi_t}.",
                rf"\frac{{{sp.latex(num)}}}{{{pembagi_latex}}} = {num_bagi_l}",
            ),
            _buat_langkah(
                "Bagi penyebut dengan pangkat dominan",
                f"Lakukan hal yang sama pada penyebut sehingga diperoleh {den_bagi_t}.",
                rf"\frac{{{sp.latex(den)}}}{{{pembagi_latex}}} = {den_bagi_l}",
            ),
            _buat_langkah(
                "Gabungkan menjadi pecahan baru",
                "Tuliskan hasil pembagian pembilang dan penyebut dalam satu pecahan.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{num_bagi_l}}}{{{den_bagi_l}}}",
            ),
            _buat_langkah(
                "Ingat sifat k/xⁿ → 0 saat menuju tak hingga",
                f"Untuk n > 0, berlaku lim({var} → {_format_batas(titik)[1]}) "
                f"k/{var}ⁿ = 0 karena penyebut membesar tanpa batas.",
                rf"\lim_{{{var_latex} \to {_format_batas(titik)[0]}}} \frac{{k}}{{{var_latex}^n}} = 0 \quad (n > 0)",
            ),
            _buat_langkah(
                "Substitusikan nol pada pembilang",
                f"Setiap suku k/{var}ⁿ diganti 0; pembilang menjadi {num_sub_t}.",
                rf"{num_bagi_l} \longrightarrow {num_sub_l}",
            ),
            _buat_langkah(
                "Substitusikan nol pada penyebut",
                f"Setiap suku k/{var}ⁿ diganti 0; penyebut menjadi {den_sub_t}.",
                rf"{den_bagi_l} \longrightarrow {den_sub_l}",
            ),
            _buat_langkah(
                "Hitung dan tulis jawaban akhir",
                f"Bagi {num_sub_t} dengan {den_sub_t} sehingga diperoleh {_latex_ke_teks(hasil_latex)}.",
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
            "Tulis soal dan identifikasi akar",
            f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. {catatan_tanda}",
            soal_latex,
        ),
        _buat_langkah(
            "Bagi dengan pangkat tertinggi",
            f"Setelah membagi pembilang dan penyebut dengan pangkat dominan, semua suku berbentuk "
            f"k/{var}ⁿ menuju 0.",
            rf"\frac{{{sp.latex(num)}}}{{{sp.latex(den)}}}",
        ),
        _buat_langkah(
            "Tulis jawaban akhir",
            f"Dari penyederhanaan tersebut diperoleh {_latex_ke_teks(hasil_latex)}.",
            rf"{soal_latex} = {hasil_latex}",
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
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)
    batas_teks = _format_batas(titik)[1]

    if isinstance(hasil_akhir, AccumBounds):
        return [
            _buat_langkah(
                "Tulis soal dan arah menuju tak hingga",
                f"Kita mengamati {_teks_expr(expr)} saat {var} → {batas_teks}.",
                soal_latex,
            ),
            _buat_langkah(
                "Kenali sifat osilasi fungsi trigonometri",
                "Nilai sin dan cos terus berosilasi antara −1 dan 1 tanpa pernah menetap pada satu angka "
                "ketika argumennya membesar tanpa batas.",
                rf"-1 \le \sin({var_latex}), \cos({var_latex}) \le 1",
            ),
            _buat_langkah(
                "Tentukan rentang yang dicapai",
                f"Fungsi bergerak di antara {_format_batas(hasil_akhir.min)[1]} "
                f"dan {_format_batas(hasil_akhir.max)[1]}.",
                soal_latex,
            ),
            _buat_langkah(
                "Simpulkan hasil",
                "Karena nilainya tidak menuju satu angka tetap, limit tidak ada.",
                rf"{soal_latex} = {hasil_latex}",
            ),
        ]

    if hasil_akhir == 0 and den != 1:
        batas = _batas_trig_pembilang(num, var)
        if batas is not None:
            lo, hi = batas
            return [
                _buat_langkah(
                    "Tulis soal dan arah menuju tak hingga",
                    f"Kita mencari limit saat {var} → {batas_teks}. Pembilang memuat fungsi "
                    "trigonometri yang nilainya terbatas, jadi kita pakai Teorema Apit.",
                    soal_latex,
                ),
                _buat_langkah(
                    "Tentukan batas pembilang",
                    f"Karena −1 ≤ sin, cos ≤ 1, pembilang {_teks_expr(num)} dibatasi pada "
                    f"[{_teks_expr(lo)}, {_teks_expr(hi)}].",
                    rf"{sp.latex(lo)} \le {sp.latex(num)} \le {sp.latex(hi)}",
                ),
                _buat_langkah(
                    "Bagi ketiga ruas dengan penyebut",
                    f"Bagi ketiga ruas dengan |{_teks_expr(den)}| yang membesar tanpa batas "
                    f"saat {var} → {batas_teks}.",
                    rf"\frac{{{sp.latex(lo)}}}{{|{sp.latex(den)}|}} \le "
                    rf"\frac{{{sp.latex(num)}}}{{|{sp.latex(den)}|}} \le "
                    rf"\frac{{{sp.latex(hi)}}}{{|{sp.latex(den)}|}}",
                ),
                _buat_langkah(
                    "Ambil limit batas bawah dan batas atas",
                    f"Karena pembilang tetap sedangkan |{_teks_expr(den)}| → ∞, "
                    f"kedua batas menuju 0 saat {var} → {batas_teks}.",
                    rf"0 \le {soal_latex} \le 0",
                ),
                _buat_langkah(
                    "Simpulkan hasil dengan Teorema Apit",
                    "Batas bawah dan batas atas sama-sama 0, jadi fungsi diapit menuju 0.",
                    rf"{soal_latex} = {hasil_latex}",
                ),
            ]

    if hasil_akhir in (sp.oo, -sp.oo):
        arah_teks = "+∞" if hasil_akhir is sp.oo else "−∞"
        return [
            _buat_langkah(
                "Tulis soal dan arah menuju tak hingga",
                f"Kita mencari limit {_teks_expr(expr)} saat {var} → {batas_teks}. "
                "Fungsi ini memuat bagian trigonometri yang terbatas ditambah bagian yang membesar tanpa batas.",
                soal_latex,
            ),
            _buat_langkah(
                "Tentukan batas bagian trigonometri",
                "Nilai sin dan cos selalu berada di antara −1 dan 1, sehingga kontribusi bagian "
                "trigonometri tidak melebihi batas tetap berapa pun besar variabelnya.",
                rf"-1 \le \sin({var_latex}), \cos({var_latex}) \le 1",
            ),
            _buat_langkah(
                "Bandingkan dengan suku yang membesar tanpa batas",
                f"Bagian dominan membesar menuju {arah_teks} sedangkan gangguan trigonometri hanya "
                f"terbatas, sehingga nilainya tidak dapat menahan pertumbuhan tersebut.",
                rf"{sp.latex(expr)} \longrightarrow {arah_teks}",
            ),
            _buat_langkah(
                "Tulis jawaban akhir",
                f"Maka limitnya menuju {arah_teks}.",
                rf"{soal_latex} = {hasil_latex}",
            ),
        ]

    u = sp.Symbol("u")
    expr_u = sp.simplify(expr.subs(var, 1 / u))
    if expr_u != expr and not expr_u.has(var) and _mengandung_trig(expr_u):
        arah = "0^+" if titik is sp.oo else "0^-"
        arah_teks = "0 dari kanan (0⁺)" if titik is sp.oo else "0 dari kiri (0⁻)"
        return [
            _buat_langkah(
                "Tulis soal dan arah menuju tak hingga",
                f"Kita mencari limit saat {var} → {batas_teks}.",
                soal_latex,
            ),
            _buat_langkah(
                f"Pilih substitusi u = 1/{var}",
                f"Karena {var} → {batas_teks}, maka u = 1/{var} → {arah_teks}. "
                "Substitusi ini mengubah limit di tak hingga menjadi limit di sekitar 0.",
                rf"{var_latex} \to {titik_latex} \quad\Longrightarrow\quad u \to {arah}",
            ),
            _buat_langkah(
                "Tulis ulang fungsi dalam variabel u",
                f"Ganti setiap {var} dengan 1/u dan sederhanakan.",
                rf"{soal_latex} = \lim_{{u \to {arah}}} \left({sp.latex(expr_u)}\right)",
            ),
            _buat_langkah(
                "Gunakan sifat dasar limit trigonometri di 0",
                "Gunakan lim(u→0) sin(u)/u = 1, tan(u)/u = 1, serta keterbatasan sin dan cos "
                "untuk mengevaluasi limit dalam u.",
                rf"\lim_{{u \to {arah}}} \left({sp.latex(expr_u)}\right) = {hasil_latex}",
            ),
            _buat_langkah(
                "Tulis jawaban akhir",
                f"Nilai limit dalam u sama dengan nilai limit soal awal, yaitu {_latex_ke_teks(hasil_latex)}.",
                rf"{soal_latex} = {hasil_latex}",
            ),
        ]

    return [
        _buat_langkah(
            "Tulis soal dan arah menuju tak hingga",
            f"Kita mencari limit {_teks_expr(expr)} saat {var} → {batas_teks}.",
            soal_latex,
        ),
        _buat_langkah(
            "Gunakan sifat keterbatasan fungsi trigonometri",
            "Fungsi trigonometri tetap terbatas (−1 ≤ sin, cos ≤ 1), sehingga faktor yang membesar "
            "atau mengecil menentukan nilai limit.",
            rf"-1 \le \sin({var_latex}), \cos({var_latex}) \le 1",
        ),
        _buat_langkah(
            "Tulis jawaban akhir",
            "Dari analisis simbolik dengan sifat keterbatasan tersebut, diperoleh hasil akhir:",
            rf"{soal_latex} = {hasil_latex}",
        ),
    ]


def _suku_dominan_umum(expr: sp.Expr, var: sp.Symbol) -> Optional[sp.Expr]:
    info = _derajat_dominan_polinomial(expr, var)
    if info is not None:
        deg, lc = info
        return lc * var**deg
    if expr.is_Pow and expr.base == var:
        return expr
    if expr.is_Mul:
        faktor_var = [f for f in expr.args if f.has(var)]
        if (
            len(faktor_var) == 1
            and isinstance(faktor_var[0], sp.Pow)
            and faktor_var[0].base == var
        ):
            return expr
    return None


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

    num, den = sp.fraction(expr)
    if den == 1:
        num, den = sp.fraction(sp.together(expr))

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

        langkah_campuran = _langkah_akar_rasional_campuran(
            num, den, var, titik, hasil_akhir, hasil_latex, soal_latex
        )
        if langkah_campuran:
            return {
                "berhasil": True,
                "jenis": "Limit Tak Hingga",
                "soal_latex": soal_latex,
                "hasil_latex": hasil_latex,
                "hasil_teks": hasil_teks,
                "langkah": langkah_campuran,
                "error": None,
            }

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

    suku_dom = _suku_dominan_umum(expr, var)
    if suku_dom is not None:
        penjelasan_dom = (
            f"Suku dengan pertumbuhan paling cepat saat {var} → {_format_batas(titik)[1]} "
            f"adalah {_teks_expr(suku_dom)}; suku yang lebih kecil menjadi tidak berpengaruh "
            "dibanding suku dominan ini."
        )
        rumus_dom = rf"{sp.latex(expr)} \sim {sp.latex(suku_dom)}"
    else:
        penjelasan_dom = (
            f"Tentukan bagian yang pertumbuhannya paling cepat ketika {var} → {_format_batas(titik)[1]}; "
            "bagian yang lebih lambat menjadi tidak berpengaruh dibanding bagian dominan."
        )
        rumus_dom = sp.latex(expr)

    langkah = [
        _buat_langkah(
            "Tulis soal dan arah pendekatan",
            f"Kita mencari limit saat {var} → {_format_batas(titik)[1]}. "
            "Metode yang dipakai: analisis suku dominan.",
            soal_latex,
        ),
        _buat_langkah(
            "Tentukan suku yang paling dominan",
            penjelasan_dom,
            rumus_dom,
        ),
        _buat_langkah(
            "Bandingkan laju pertumbuhan",
            f"Karena {var} membesar tanpa batas, suku dominan menentukan nilai limit "
            "sedangkan suku lain dapat diabaikan relatif terhadapnya.",
            rf"\lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(expr)}\right)"
            rf" = \lim_{{{var_latex} \to {titik_latex}}} \left({sp.latex(suku_dom) if suku_dom is not None else sp.latex(expr)}\right)",
        ),
        _buat_langkah(
            "Tulis jawaban akhir",
            f"Dari analisis suku dominan dan penyederhanaan simbolik diperoleh {_latex_ke_teks(hasil_latex)}.",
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
