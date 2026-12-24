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


def _format_jumlah_latex(daftar_ekspresi: List[sp.Expr]) -> str:
    """Menggabungkan daftar suku ke LaTeX dengan tanda '+'/'-' yang rapi."""
    bagian: List[str] = []
    for idx, expr in enumerate(daftar_ekspresi):
        negatif = expr.as_coeff_Mul()[0].is_negative
        abs_latex = sp.latex(-expr if negatif else expr)
        if idx == 0:
            bagian.append(f"-{abs_latex}" if negatif else abs_latex)
        else:
            bagian.append(f"- {abs_latex}" if negatif else f"+ {abs_latex}")
    return " ".join(bagian)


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


def _ganti_identitas_cos(expr: sp.Expr) -> Tuple[sp.Expr, Optional[str]]:
    """Menerapkan identitas trigonometri umum untuk bentuk 0/0 yang memuat cos."""
    a = sp.Wild("a")
    penjelasan: List[str] = []
    hasil = expr

    if hasil.has(sp.cos):
        def _ubah_suku(node: sp.Expr) -> sp.Expr:
            if isinstance(node, sp.Add):
                # Pola cos(A) - cos(B) = -2 sin((A+B)/2) sin((A-B)/2)
                suku_cos_pos = []
                suku_cos_neg = []
                sisa = []
                for t in node.args:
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
                        f"untuk cos({sp.latex(u)}) - cos({sp.latex(v)})."
                    )
                    return -2 * sp.sin((u + v) / 2) * sp.sin((u - v) / 2)

                # Pola 1 - cos(u) atau cos(u) - 1
                if len(node.args) == 2:
                    if 1 in node.args:
                        lain = [t for t in node.args if t != 1][0]
                        cocok = lain.match(-sp.cos(a))
                        if cocok:
                            u = cocok[a]
                            penjelasan.append(
                                f"Gunakan identitas setengah sudut: 1 - cos({sp.latex(u)}) = 2 sin²({sp.latex(u / 2)})."
                            )
                            return 2 * sp.sin(u / 2) ** 2
                    if -1 in node.args:
                        lain = [t for t in node.args if t != -1][0]
                        cocok = lain.match(sp.cos(a))
                        if cocok:
                            u = cocok[a]
                            penjelasan.append(
                                f"Gunakan identitas setengah sudut: cos({sp.latex(u)}) - 1 = -2 sin²({sp.latex(u / 2)})."
                            )
                            return -2 * sp.sin(u / 2) ** 2
            return node

        hasil = hasil.replace(lambda n: isinstance(n, sp.Add), _ubah_suku)

    def _ubah_pythagoras(node: sp.Expr) -> sp.Expr:
        if isinstance(node, sp.Add) and len(node.args) == 2 and 1 in node.args:
            lain = [t for t in node.args if t != 1][0]
            cocok = lain.match(-(sp.cos(a) ** 2))
            if cocok:
                u = cocok[a]
                penjelasan.append(
                    f"Gunakan identitas Pythagoras: 1 - cos²({sp.latex(u)}) = sin²({sp.latex(u)})."
                )
                return sp.sin(u) ** 2
        return node

    hasil = hasil.replace(lambda n: isinstance(n, sp.Add), _ubah_pythagoras)

    if hasil != expr and penjelasan:
        return hasil, " ".join(dict.fromkeys(penjelasan))
    return expr, None


def _bisa_pakai_ekuivalensi_sin_tan(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
) -> Optional[Tuple[sp.Expr, sp.Expr, sp.Expr]]:
    """Menerapkan ekuivalensi perkalian sin(k*u) -> k*u dan tan(k*u) -> k*u saat u -> 0.

    Hanya menerima bentuk perkalian/perpangkatan murni dari konstanta, var,
    sin(k*var), tan(k*var), atau faktor yang nilainya konstanta tak nol saat var = 0.
    """
    def _ganti_faktor(eksp: sp.Expr) -> Optional[Tuple[sp.Expr, bool]]:
        faktor_list = sp.Mul.make_args(eksp)
        baru = []
        ada_trig = False
        for f in faktor_list:
            basis, pangkat = f.as_base_exp()
            if isinstance(basis, (sp.sin, sp.tan)) and pangkat.is_Integer and pangkat > 0:
                arg = basis.args[0]
                if arg.subs(var, 0) == 0 and arg.is_polynomial(var) and sp.Poly(arg, var).degree() == 1:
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
    hasil = sp.simplify(n_baru / d_baru)
    if hasil.has(var):
        return None
    return n_baru, d_baru, hasil


def _langkah_lhopital(
    num: sp.Expr,
    den: sp.Expr,
    var: sp.Symbol,
    titik: sp.Expr,
    maks_iterasi: int = 3,
) -> List[Dict[str, str]]:
    """Menyusun langkah Aturan L'Hôpital untuk bentuk tak tentu 0/0 yang lebih kompleks."""
    langkah: List[Dict[str, str]] = []
    n_cur, d_cur = num, den
    var_latex = sp.latex(var)
    titik_latex = sp.latex(titik)

    for i in range(1, maks_iterasi + 1):
        n_tur = sp.simplify(sp.diff(n_cur, var))
        d_tur = sp.simplify(sp.diff(d_cur, var))
        if d_tur == 0:
            break

        langkah.append(
            _buat_langkah(
                f"Terapkan Aturan L'Hôpital (tahap {i})",
                f"Karena masih berbentuk 0/0, turunkan pembilang dan penyebut masing-masing terhadap {var}.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(n_tur)}}}{{{sp.latex(d_tur)}}}",
            )
        )

        nilai = _substitusi_aman(n_tur / d_tur, var, titik)
        if nilai is not None:
            langkah.append(
                _buat_langkah(
                    "Substitusi langsung hasil turunan",
                    f"Substitusikan {var} = {titik_latex} ke hasil turunan.",
                    rf"\frac{{{sp.latex(sp.simplify(n_tur.subs(var, titik)))}}}"
                    rf"{{{sp.latex(sp.simplify(d_tur.subs(var, titik)))}}} = {sp.latex(nilai)}",
                )
            )
            return langkah

        if not _cek_bentuk_nol_per_nol(n_tur, d_tur, var, titik):
            break
        n_cur, d_cur = n_tur, d_tur

    return langkah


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
            if limit_kanan == limit_kiri:
                hasil_akhir = limit_kanan
            else:
                kr_latex, kr_teks = _format_hasil(limit_kiri)
                kn_latex, kn_teks = _format_hasil(limit_kanan)
                langkah = [
                    _buat_langkah(
                        "Periksa limit kiri dan limit kanan",
                        f"Untuk memastikan limit di {var} = {titik_latex} ada, bandingkan nilai pendekatan dari kiri dan kanan.",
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
                    f"Saat {var} → {titik_latex}, fungsi trigonometri terus berosilasi dan tidak menuju satu nilai tertentu.",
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
        if sp.simplify(nilai_langsung - hasil_akhir) == 0:
            eksp_sub_latex = sp.latex(expr.subs(var, titik))
            langkah.append(
                _buat_langkah(
                    "Substitusi langsung",
                    f"Substitusikan {var} = {titik_latex} langsung ke dalam fungsi. "
                    "Karena tidak menghasilkan bentuk tak tentu (0/0), nilainya langsung diperoleh.",
                    rf"{eksp_sub_latex} = {hasil_latex}",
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

    # 2. Pecah menjadi pembilang dan penyebut
    num, den = sp.fraction(sp.together(expr))
    if _cek_bentuk_nol_per_nol(num, den, var, titik):
        langkah.append(
            _buat_langkah(
                "Uji substitusi langsung",
                f"Saat {var} = {titik_latex} disubstitusikan pada bentuk pecahan, pembilang = 0 dan penyebut = 0. "
                "Ini merupakan bentuk tak tentu 0/0 sehingga perlu manipulasi trigonometri atau aljabar.",
                rf"\lim_{{{var_latex} \to {titik_latex}}} \frac{{{sp.latex(num)}}}{{{sp.latex(den)}}} "
                r"\longrightarrow \frac{0}{0} \; (\text{tak tentu})",
            )
        )

        kerja_num, kerja_den, kerja_var = num, den, var
        titik_kerja = titik

        # Pergeseran variabel u = x - c jika titik != 0
        if titik != 0:
            u = sp.Symbol("u" if str(var) != "u" else "v", real=True)
            num_shift = sp.simplify(sp.expand_trig(num.subs(var, u + titik)))
            den_shift = sp.simplify(sp.expand_trig(den.subs(var, u + titik)))
            if num_shift != num.subs(var, u + titik) or num.has(var - titik) or den.has(var - titik):
                label_titik = f"({titik_latex})" if titik.is_negative else titik_latex
                langkah.append(
                    _buat_langkah(
                        f"Substitusi pergeseran variabel {u} = {var} - {label_titik}",
                        f"Misalkan {u} = {var} - {label_titik}, maka {var} = {u} + {label_titik} "
                        f"dan saat {var} → {titik_latex}, berlaku {u} → 0.",
                        rf"\lim_{{{sp.latex(u)} \to 0}} \frac{{{sp.latex(num_shift)}}}{{{sp.latex(den_shift)}}}",
                    )
                )
                kerja_num, kerja_den, kerja_var = num_shift, den_shift, u
                titik_kerja = sp.Integer(0)

        # Ubah tan(u) -> sin(u)/cos(u) jika berbentuk penjumlahan/pengurangan di pembilang
        if kerja_num.has(sp.tan) and kerja_num.is_Add:
            num_sin_cos = kerja_num.replace(sp.tan, lambda arg: sp.sin(arg) / sp.cos(arg))
            num_f, den_extra = sp.fraction(sp.together(num_sin_cos))
            num_faktor = sp.factor(num_f)
            num_f_id, info_extra = _ganti_identitas_cos(num_faktor)
            if info_extra:
                langkah.append(
                    _buat_langkah(
                        "Ubah tan menjadi sin/cos, faktorkan, lalu terapkan identitas",
                        f"Ganti tan(u) = sin(u)/cos(u), samakan penyebut, faktorkan pembilang, lalu {info_extra}",
                        rf"\lim_{{{sp.latex(kerja_var)} \to {sp.latex(titik_kerja)}}} "
                        rf"\frac{{{sp.latex(num_f_id)}}}{{{sp.latex(kerja_den * den_extra)}}}",
                    )
                )
                kerja_num, kerja_den = num_f_id, kerja_den * den_extra

        # Terapkan identitas kosinus (1-cos, cos-1, cos-cos, 1-cos^2)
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
            hasil_ekiv = _bisa_pakai_ekuivalensi_sin_tan(kerja_num, kerja_den, kerja_var)
            if hasil_ekiv is not None:
                n_ek, d_ek, nilai_ek = hasil_ekiv
                langkah.append(
                    _buat_langkah(
                        "Terapkan sifat dasar limit trigonometri",
                        f"Gunakan teorema lim (u → 0) sin(u)/u = 1 dan tan(u)/u = 1 "
                        f"(serta substitusi faktor yang tidak nol di {kerja_var} = 0), "
                        f"sehingga faktor sin(a{kerja_var}) dan tan(a{kerja_var}) ekuivalen dengan a{kerja_var}.",
                        rf"\lim_{{{sp.latex(kerja_var)} \to 0}} \frac{{{sp.latex(n_ek)}}}{{{sp.latex(d_ek)}}} "
                        rf"= {sp.latex(nilai_ek)}",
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
                nilai_suku = []
                semua_valid = True
                for t in kerja_num.args:
                    ek = _bisa_pakai_ekuivalensi_sin_tan(t, kerja_den, kerja_var)
                    if ek is None:
                        semua_valid = False
                        break
                    nilai_suku.append(ek[2])
                if semua_valid and nilai_suku:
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
        langkah_lh = _langkah_lhopital(kerja_num, kerja_den, kerja_var, titik_kerja)
        if langkah_lh:
            langkah.extend(langkah_lh)
        else:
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
                    f"Saat {var} mendekati {titik_latex}, nilai fungsi terus berosilasi tanpa menuju satu angka tetap, sehingga limit tidak ada.",
                    rf"{soal_latex} = {hasil_latex}",
                )
            )
        else:
            langkah.append(
                _buat_langkah(
                    "Evaluasi perilaku limit",
                    f"Substitusi langsung pada {var} = {titik_latex} tidak menghasilkan bentuk terdefinisi biasa (penyebut menuju 0). "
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
