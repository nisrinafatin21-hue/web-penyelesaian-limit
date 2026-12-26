(function () {
  "use strict";

  const PYODIDE_VERSION = "0.29.3";
  const PYODIDE_BASE = "https://cdn.jsdelivr.net/pyodide/v" + PYODIDE_VERSION + "/full/";
  const PY_FILES = [
    "core/__init__.py",
    "core/parser.py",
    "core/validator.py",
    "core/limit_tak_hingga.py",
    "core/limit_trigonometri.py",
  ];

  let pyodidePromise = null;
  let solveFn = null;

  function aturTahap(teks) {
    window.__limitSolutionStage = teks;
    const label = document.querySelector("#loading-pod span");
    if (label) {
      label.textContent = teks;
    }
  }

  function muatSkripPyodide() {
    return new Promise((resolve, reject) => {
      if (typeof window.loadPyodide === "function") {
        resolve();
        return;
      }
      const script = document.createElement("script");
      script.src = PYODIDE_BASE + "pyodide.js";
      script.onload = () => resolve();
      script.onerror = () => reject(new Error("Skrip Pyodide gagal diunduh"));
      document.head.appendChild(script);
    });
  }

  async function siapkanPyodide() {
    aturTahap("Menyiapkan mesin matematika di browser…");
    await muatSkripPyodide();

    aturTahap("Mengunduh runtime Python (pertama kali bisa agak lama)…");
    const pyodide = await window.loadPyodide({ indexURL: PYODIDE_BASE });

    aturTahap("Mengunduh paket SymPy (pertama kali bisa agak lama)…");
    await pyodide.loadPackage("sympy");

    aturTahap("Memuat modul solver LimitSolution…");
    pyodide.FS.mkdirTree("/home/pyodide/core");
    for (const path of PY_FILES) {
      const resp = await fetch("py/" + path);
      if (!resp.ok) {
        throw new Error("Gagal memuat " + path + " (" + resp.status + ")");
      }
      pyodide.FS.writeFile("/home/pyodide/" + path, await resp.text());
    }

    await pyodide.runPythonAsync(`
import json
import sys

if "/home/pyodide" not in sys.path:
    sys.path.insert(0, "/home/pyodide")

from core import selesaikan_limit_tak_hingga, selesaikan_limit_trigonometri


def _limit_solution_solve(payload_json):
    p = json.loads(payload_json)
    jenis = str(p.get("jenis", "tak_hingga")).strip().lower()
    fn = selesaikan_limit_tak_hingga if jenis == "tak_hingga" else selesaikan_limit_trigonometri
    try:
        res = fn(
            str(p.get("ekspresi", "")),
            titik_str=str(p.get("titik", "")),
            variabel_str=str(p.get("variabel", "x")),
        )
    except Exception as exc:
        res = {"berhasil": False, "error": "Gagal menghitung limit: " + str(exc)}
    return json.dumps(res, ensure_ascii=False)
`);

    solveFn = pyodide.globals.get("_limit_solution_solve");
    aturTahap("Mesin matematika siap.");
  }

  window.limitSolutionSolve = async function (payload) {
    try {
      if (!pyodidePromise) {
        pyodidePromise = siapkanPyodide();
      }
      await pyodidePromise;
      return JSON.parse(solveFn(JSON.stringify(payload)));
    } catch (err) {
      pyodidePromise = null;
      solveFn = null;
      const pesan = err && err.message ? err.message : String(err);
      aturTahap("Gagal memuat mesin matematika: " + pesan);
      return {
        berhasil: false,
        error: "Mesin matematika browser gagal dimuat: " + pesan,
      };
    }
  };
})();
