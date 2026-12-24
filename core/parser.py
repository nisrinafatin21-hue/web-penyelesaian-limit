"""Konversi teks input pengguna ke ekspresi simbolik SymPy."""

import re
from typing import Dict, Tuple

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


def _normalisasi_teks(teks: str) -> str:
    """Menyeragamkan notasi matematika Indonesia/Unicode ke sintaks SymPy."""
    hasil = teks.strip()

    # Simbol Unicode umum
    hasil = hasil.replace("π", "pi")
    hasil = hasil.replace("∞", "oo")
    hasil = hasil.replace("×", "*").replace("·", "*").replace("÷", "/")
    hasil = hasil.replace("−", "-").replace("–", "-")
    hasil = hasil.replace("√(", "sqrt(")
    hasil = re.sub(r"√\s*([a-zA-Z0-9]+)", r"sqrt(\1)", hasil)

    # Desimal koma Indonesia (contoh: 0,5 -> 0.5)
    hasil = re.sub(r"(?<=\d),(?=\d)", ".", hasil)

    # Alias kata untuk tak hingga
    hasil = re.sub(r"\btak\s+hingga\b", "oo", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\binfinity\b", "oo", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\binf\b", "oo", hasil, flags=re.IGNORECASE)

    # Alias fungsi bahasa Indonesia / alternatif umum
    hasil = re.sub(r"\bakar\s*\(", "sqrt(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\btg\s*\(", "tan(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\bctg\s*\(", "cot(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\bcosec\s*\(", "csc(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\barcsin\s*\(", "asin(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\barccos\s*\(", "acos(", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"\barctan\s*\(", "atan(", hasil, flags=re.IGNORECASE)

    return _ubah_pangkat_trigonometri(hasil)


def _ubah_pangkat_trigonometri(teks: str) -> str:
    """Mengubah notasi seperti sin^2(3x) atau cos**2(x+1) menjadi (sin(3x))**2."""
    pola = re.compile(
        r"\b(sin|cos|tan|cot|sec|csc)\s*(?:\^|\*\*)\s*(\d+)\s*\(",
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
        pengganti = f"({nama_fungsi}({argumen}))**{pangkat}"
        teks = teks[: cocok.start()] + pengganti + teks[indeks_tutup + 1 :]
        posisi = cocok.start() + len(pengganti)
    return teks


def _buat_local_dict(variabel: str) -> Dict[str, object]:
    """Menyediakan kamus simbol dan fungsi yang aman untuk parse_expr."""
    simbol_var = sp.Symbol(variabel, real=True)
    return {
        variabel: simbol_var,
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
        "Abs": sp.Abs,
        "exp": sp.exp,
        "ln": sp.log,
        "log": sp.log,
        "pi": sp.pi,
        "e": sp.E,
        "E": sp.E,
        "oo": sp.oo,
    }


def parse_ekspresi(teks: str, variabel: str = "x") -> Tuple[sp.Expr, sp.Symbol]:
    """Memvalidasi dan mengubah teks fungsi f(x) menjadi objek ekspresi SymPy.

    Raises:
        ValueError: Jika input tidak valid atau gagal diparse.
    """
    valid, pesan_error = validasi_ekspresi(teks, variabel)
    if not valid:
        raise ValueError(pesan_error)

    normal = _normalisasi_teks(teks)
    local_dict = _buat_local_dict(variabel)
    simbol_var = local_dict[variabel]

    try:
        ekspresi = parse_expr(
            normal,
            local_dict=local_dict,
            transformations=_TRANSFORMASI,
            evaluate=True,
        )
    except Exception as exc:
        raise ValueError(
            "Ekspresi tidak dapat dibaca. Pastikan format penulisan benar, "
            "contoh: (3x^2 + 1)/(2x^2 - 5) atau sin(2x)/x."
        ) from exc

    simbol_asing = ekspresi.free_symbols - {simbol_var}
    if simbol_asing:
        daftar_asing = ", ".join(sorted(str(s) for s in simbol_asing))
        raise ValueError(
            f"Ditemukan simbol tak dikenal: {daftar_asing}. "
            f"Pastikan hanya menggunakan variabel '{variabel}' dan menulis "
            f"argumen fungsi dalam kurung, misalnya sin(2*{variabel})."
        )

    return ekspresi, simbol_var


def parse_nilai_pendekatan(nilai: str, mode: str = "trigonometri") -> sp.Expr:
    """Memvalidasi dan mengubah nilai pendekatan c (pada x -> c) menjadi objek SymPy.

    Raises:
        ValueError: Jika nilai pendekatan tidak valid.
    """
    valid, pesan_error = validasi_pendekatan(nilai, mode=mode)
    if not valid:
        raise ValueError(pesan_error)

    normal = _normalisasi_teks(nilai)
    token = re.sub(r"\s+", "", normal.lower())

    if token in {"oo", "+oo"}:
        return sp.oo
    if token == "-oo":
        return -sp.oo

    local_dict = {
        "pi": sp.pi,
        "e": sp.E,
        "sqrt": sp.sqrt,
        "oo": sp.oo,
    }
    try:
        hasil = parse_expr(
            normal,
            local_dict=local_dict,
            transformations=_TRANSFORMASI,
            evaluate=True,
        )
    except Exception as exc:
        raise ValueError(
            f"Nilai pendekatan '{nilai}' tidak dapat dibaca. "
            "Contoh valid: 0, 2, pi/2, pi/4, oo, atau -oo."
        ) from exc

    if hasil.free_symbols:
        raise ValueError("Nilai pendekatan harus berupa konstanta atau tak hingga, bukan variabel.")

    return sp.simplify(hasil)
