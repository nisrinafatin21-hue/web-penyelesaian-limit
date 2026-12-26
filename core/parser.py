"""Konversi teks input pengguna ke ekspresi simbolik SymPy."""

import re
from typing import Dict, List, Optional, Tuple

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from .validator import validasi_ekspresi, validasi_pendekatan

# Mendukung '^' sebagai pangkat dan perkalian implisit seperti '2x' atau '3sin(x)'
_TRANSFORMASI = standard_transformations + (
    convert_xor,
    implicit_multiplication_application,
)

# Membatasi namespace global agar nama internal SymPy (S, I, N, dll.) tidak membajak input
_GLOBAL_DICT_AMAN = {
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Symbol": sp.Symbol,
    "Function": sp.Function,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
    "__builtins__": {},
}

_SUPERSKRIP_MAP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")

_POLA_FUNGSI_STANDAR = (
    "arcsin|arccos|arctan|asin|acos|atan|cosec|sqrt|akar|"
    "sin|cos|tan|ctg|cot|sec|csc|abs|exp|ln|log|tg"
)

_ALIAS_FUNGSI = {
    "akar": "sqrt",
    "tg": "tan",
    "ctg": "cot",
    "cosec": "csc",
    "arcsin": "asin",
    "arccos": "acos",
    "arctan": "atan",
}


def _konversi_superskrip(teks: str) -> str:
    """Mengubah pangkat Unicode seperti x² atau cos²(x) menjadi x^2 atau cos^2(x)."""
    return re.sub(
        r"([⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda m: "^" + m.group(1).translate(_SUPERSKRIP_MAP),
        teks,
    )


def _normalisasi_pi(teks: str) -> str:
    """Mengubah simbol π menjadi pi dengan '*' jika menempel ke angka, huruf, atau kurung."""
    hasil = re.sub(r"(?<=[0-9a-zA-Z)])π(?=[0-9a-zA-Z(])", "*pi*", teks)
    hasil = re.sub(r"(?<=[0-9a-zA-Z)])π", "*pi", hasil)
    hasil = re.sub(r"π(?=[0-9a-zA-Z(])", "pi*", hasil)
    return hasil.replace("π", "pi")


def _normalisasi_teks(teks: str, variabel: Optional[str] = None) -> str:
    """Menyeragamkan notasi matematika Indonesia/Unicode & huruf kapital ke sintaks SymPy."""
    hasil = teks.strip()

    # Simbol Unicode umum
    hasil = _konversi_superskrip(hasil)
    hasil = _normalisasi_pi(hasil)
    hasil = hasil.replace("∞", "oo")
    hasil = hasil.replace("×", "*").replace("·", "*").replace("÷", "/")
    hasil = hasil.replace("−", "-").replace("–", "-")
    hasil = hasil.replace("√(", "sqrt(")
    hasil = re.sub(r"√\s*([a-zA-Z0-9]+)", r"sqrt(\1)", hasil)

    # Desimal koma Indonesia (contoh: 0,5 -> 0.5)
    hasil = re.sub(r"(?<=\d),(?=\d)", ".", hasil)

    # Seragamkan ke huruf kecil supaya COS(4X)/SIN(2X) sama dengan cos(4x)/sin(2x)
    hasil = hasil.lower()

    # Alias kata untuk tak hingga
    hasil = re.sub(r"\btak\s+hingga\b", "oo", hasil)
    hasil = re.sub(r"\binfinity\b", "oo", hasil)
    hasil = re.sub(r"\binf\b", "oo", hasil)

    # Alias fungsi bahasa Indonesia / alternatif umum (dengan atau tanpa kurung)
    hasil = re.sub(r"(?<![a-z])akar(?![a-z])", "sqrt", hasil)
    hasil = re.sub(r"(?<![a-z])tg(?![a-z])", "tan", hasil)
    hasil = re.sub(r"(?<![a-z])ctg(?![a-z])", "cot", hasil)
    hasil = re.sub(r"(?<![a-z])cosec(?![a-z])", "csc", hasil)
    hasil = re.sub(r"(?<![a-z])arcsin(?![a-z])", "asin", hasil)
    hasil = re.sub(r"(?<![a-z])arccos(?![a-z])", "acos", hasil)
    hasil = re.sub(r"(?<![a-z])arctan(?![a-z])", "atan", hasil)

    if variabel:
        var_kecil = variabel.strip().lower()
        var_esc = re.escape(var_kecil)
        # Ubah bentuk rapat seperti sinx, sin2x, 2sin2x, cos4x -> sin(x), sin(2x), 2sin(2x), cos(4x)
        hasil = re.sub(
            rf"(?<![a-z])({_POLA_FUNGSI_STANDAR})((?:\d+(?:\.\d+)?)?{var_esc})(?![a-z0-9])",
            lambda m: f"{_ALIAS_FUNGSI.get(m.group(1), m.group(1))}({m.group(2)})",
            hasil,
        )
        # Cegah SymPy menganggap x(x+1) sebagai Function('x') tanpa asumsi real=True
        hasil = re.sub(
            rf"(?<![a-z]){var_esc}\s*\(",
            f"{var_kecil}*(",
            hasil,
        )

    return _ubah_pangkat_trigonometri(hasil)


def _ubah_pangkat_trigonometri(teks: str) -> str:
    """Mengubah notasi seperti sin^2(3x) atau cos**2(x+1) menjadi (sin(3x))**2."""
    pola = re.compile(
        r"(?<![a-zA-Z])(sin|cos|tan|cot|sec|csc)\s*(?:\^|\*\*)\s*(-?\d+)\s*\(",
        re.IGNORECASE,
    )
    posisi = 0
    while True:
        cocok = pola.search(teks, posisi)
        if not cocok:
            break
        nama_fungsi = cocok.group(1).lower()
        pangkat = cocok.group(2)
        indeks_buka = cocok.end() - 1

        kedalaman = 0
        indeks_tutup = -1
        for i in range(indeks_buka, len(teks)):
            if teks[i] == "(":
                kedalaman += 1
            elif teks[i] == ")":
                kedalaman -= 1
                if kedalaman == 0:
                    indeks_tutup = i
                    break

        if indeks_tutup == -1:
            break

        argumen = teks[indeks_buka + 1 : indeks_tutup]
        if pangkat == "-1" and nama_fungsi in ("sin", "cos", "tan"):
            pengganti = f"a{nama_fungsi}({argumen})"
        else:
            pengganti = f"({nama_fungsi}({argumen}))**({pangkat})"
        teks = teks[: cocok.start()] + pengganti + teks[indeks_tutup + 1 :]
        posisi = cocok.start() + len(pengganti)
    return teks


def _buat_local_dict(variabel: str) -> Dict[str, object]:
    """Menyediakan kamus simbol dan fungsi yang aman untuk parse_expr."""
    var_kecil = variabel.strip().lower()
    simbol_var = sp.Symbol(var_kecil, real=True)
    return {
        var_kecil: simbol_var,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "cot": sp.cot,
        "sec": sp.sec,
        "csc": sp.csc,
        "asin": sp.asin,
        "acos": sp.acos,
        "atan": sp.atan,
        "sqrt": sp.sqrt,
        "abs": sp.Abs,
        "exp": sp.exp,
        "ln": sp.log,
        "log": sp.log,
        "pi": sp.pi,
        "e": sp.E,
        "oo": sp.oo,
    }


def cek_peringatan_input(teks: str, variabel: str = "x") -> List[str]:
    """Mendeteksi penulisan sah yang rawan salah maksud (tanpa mengubah hasil parsing)."""
    peringatan: List[str] = []
    normal = _normalisasi_teks(teks, variabel)

    if "/" in normal:
        kedalaman = 0
        pos_slash: List[int] = []
        for i, ch in enumerate(normal):
            if ch == "(":
                kedalaman += 1
            elif ch == ")":
                kedalaman -= 1
            elif ch == "/" and kedalaman == 0:
                pos_slash.append(i)

        if pos_slash:
            kiri = normal[: pos_slash[0]]
            kanan = normal[pos_slash[-1] + 1 :]

            def _ada_plus_minus_luar(bagian: str) -> bool:
                d = 0
                for idx, ch in enumerate(bagian):
                    if ch == "(":
                        d += 1
                    elif ch == ")":
                        d -= 1
                    elif ch in "+-" and d == 0:
                        sebelum = bagian[:idx].rstrip()
                        if sebelum and sebelum[-1] not in "+-*/^":
                            return True
                return False

            if _ada_plus_minus_luar(kiri) or _ada_plus_minus_luar(kanan):
                peringatan.append(
                    "Terdeteksi '/' tanpa tanda kurung di sekitar penjumlahan/pengurangan. "
                    "Gunakan (pembilang)/(penyebut) atau mode Math Input agar tidak salah kelompok."
                )

        if re.search(r"/\s*\d+\s*[a-z(]", normal):
            peringatan.append(
                "Penulisan seperti '1/2x' dibaca sebagai '(1/2)*x'. "
                "Tulis '1/(2x)' jika '2x' seharusnya berada di penyebut."
            )

    return peringatan


def parse_ekspresi(teks: str, variabel: str = "x") -> Tuple[sp.Expr, sp.Symbol]:
    """Memvalidasi dan mengubah teks fungsi f(x) menjadi objek ekspresi SymPy.

    Raises:
        ValueError: Jika input tidak valid, tak terdefinisi, atau gagal diparse.
    """
    valid, pesan_error = validasi_ekspresi(teks, variabel)
    if not valid:
        raise ValueError(pesan_error)

    var_kecil = variabel.strip().lower()
    normal = _normalisasi_teks(teks, var_kecil)
    local_dict = _buat_local_dict(var_kecil)
    simbol_var = local_dict[var_kecil]

    try:
        ekspresi = parse_expr(
            normal,
            local_dict=local_dict,
            global_dict=_GLOBAL_DICT_AMAN,
            transformations=_TRANSFORMASI,
            evaluate=True,
        )
    except ZeroDivisionError as exc:
        raise ValueError("Ekspresi mengandung pembagian dengan nol.") from exc
    except Exception as exc:
        raise ValueError(
            "Ekspresi tidak dapat dibaca. Pastikan format penulisan benar, "
            f"contoh: (3{var_kecil}^2 + 1)/(2{var_kecil}^2 - 5) atau sin(2{var_kecil})/{var_kecil}."
        ) from exc

    if not isinstance(ekspresi, sp.Expr):
        raise ValueError("Ekspresi tidak menghasilkan bentuk fungsi matematika yang valid.")

    if ekspresi.has(sp.zoo):
        raise ValueError(
            "Ekspresi mengandung pembagian dengan nol atau nilai tak terdefinisi "
            "(contoh: 1/0, tan(π/2), atau log(0)). Periksa kembali input."
        )
    if ekspresi.has(sp.nan):
        raise ValueError(
            "Ekspresi langsung menyederhana menjadi bentuk tak tentu (0/0). "
            "Periksa kembali penulisan pembilang dan penyebut."
        )
    if ekspresi.has(sp.I):
        raise ValueError(
            "Ekspresi menghasilkan bilangan imajiner/kompleks. "
            "Kalkulator ini hanya mendukung fungsi bilangan real."
        )
    if ekspresi.has(sp.oo, -sp.oo) or any(
        isinstance(sub, sp.AccumBounds) for sub in sp.preorder_traversal(ekspresi)
    ):
        raise ValueError(
            "Ekspresi mengandung nilai tak hingga secara langsung (seperti sin(∞)). "
            "Masukkan 'oo' atau '-oo' pada bagian nilai pendekatan limit di sebelah kiri."
        )

    simbol_asing = ekspresi.free_symbols - {simbol_var}
    if simbol_asing:
        daftar_asing = ", ".join(sorted(str(s) for s in simbol_asing))
        raise ValueError(
            f"Ditemukan simbol tak dikenal: {daftar_asing}. "
            f"Pastikan hanya menggunakan variabel '{var_kecil}' dan menulis "
            f"argumen fungsi dalam kurung, misalnya sin(2*{var_kecil})."
        )

    return ekspresi, simbol_var


def parse_nilai_pendekatan(nilai: str, mode: str = "trigonometri") -> sp.Expr:
    """Memvalidasi dan mengubah nilai pendekatan c (pada x -> c) menjadi objek SymPy.

    Raises:
        ValueError: Jika nilai pendekatan tidak valid atau tak terdefinisi.
    """
    valid, pesan_error = validasi_pendekatan(nilai, mode=mode)
    if not valid:
        raise ValueError(pesan_error)

    normal = _normalisasi_teks(nilai)
    token = re.sub(r"\s+", "", normal)

    if token in {"oo", "+oo"}:
        return sp.oo
    if token == "-oo":
        return -sp.oo

    local_dict = {
        "pi": sp.pi,
        "e": sp.E,
        "sqrt": sp.sqrt,
        "abs": sp.Abs,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "cot": sp.cot,
        "oo": sp.oo,
    }
    try:
        hasil = parse_expr(
            normal,
            local_dict=local_dict,
            global_dict=_GLOBAL_DICT_AMAN,
            transformations=_TRANSFORMASI,
            evaluate=True,
        )
    except Exception as exc:
        raise ValueError(
            f"Nilai pendekatan '{nilai}' tidak dapat dibaca. "
            "Contoh valid: 0, 2, pi/2, pi/4, oo, atau -oo."
        ) from exc

    if not isinstance(hasil, sp.Expr):
        raise ValueError(f"Nilai pendekatan '{nilai}' tidak valid.")

    if hasil.has(sp.zoo, sp.nan):
        raise ValueError(f"Nilai pendekatan '{nilai}' tidak terdefinisi (mengandung pembagian dengan nol).")
    if hasil.has(sp.I):
        raise ValueError(f"Nilai pendekatan '{nilai}' harus berupa bilangan real, bukan bilangan kompleks.")
    if hasil.free_symbols:
        raise ValueError("Nilai pendekatan harus berupa konstanta atau tak hingga, bukan variabel.")

    return sp.simplify(hasil)