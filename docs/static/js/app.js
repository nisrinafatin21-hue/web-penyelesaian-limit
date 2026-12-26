/**
 * LimitAlpha — Editor Math Input Visual & Palette Interaktif ala Wolfram|Alpha
 * Mendukung mode Math Input (kotak biru/kuning + tooltip), Natural Language,
 * 7 tab tombol matematika, Undo, navigasi Tab/Panah, auto-routing Tak Hingga/Trigonometri,
 * rendering KaTeX, Step-by-step bertahap, Plain text, Copy LaTeX, dan Riwayat.
 */

(function () {
  "use strict";

  const STORAGE_KEY = "limitalpha_history_v2";
  const MAX_HISTORY = 6;
  const MAX_UNDO = 30;

  function alamatApiSolve() {
    const basis = String(window.LIMITSOLUTION_API_BASE || "").trim().replace(/\/+$/, "");
    return basis + "/api/solve";
  }

  const TOKEN_TAK_HINGGA = new Set([
    "oo", "+oo", "-oo", "inf", "+inf", "-inf",
    "∞", "+∞", "-∞", "takhingga", "+takhingga", "-takhingga",
    "infinity", "+infinity", "-infinity",
  ]);

  const FUNGSI_DIDUKUNG = new Set([
    "sin", "cos", "tan", "cot", "sec", "csc", "sqrt",
  ]);

  /* =========================================================
     DEFINISI 7 TAB PALETTE TOMBOL MATEMATIKA
     Semua tombol menghasilkan ekspresi valid untuk core/parser.py
     ========================================================= */
  const PALETTE_TABS = {
    utama: [
      { title: "Pecahan (pembilang / penyebut)", html: '<span class="pb-frac"><span>□</span><span class="pb-bar"></span><span>□</span></span>', act: "tpl", tpl: "frac" },
      { title: "Pangkat / eksponen", html: '<span class="pb-pow">□<sup>□</sup></span>', act: "tpl", tpl: "pow" },
      { title: "Akar kuadrat", html: '<span class="pb-root"><span class="pb-rad">√</span><span class="pb-over">□</span></span>', act: "tpl", tpl: "sqrt" },
      { title: "Sinus: sin(□)", html: "sin<small>□</small>", act: "fn", fn: "sin" },
      { title: "Kosinus: cos(□)", html: "cos<small>□</small>", act: "fn", fn: "cos" },
      { title: "Tangen: tan(□)", html: "tan<small>□</small>", act: "fn", fn: "tan" },
      { title: "Sinus kuadrat: sin²(□)", html: "sin²<small>□</small>", act: "trigpow", fn: "sin", power: "2" },
      { title: "Kosinus kuadrat: cos²(□)", html: "cos²<small>□</small>", act: "trigpow", fn: "cos", power: "2" },
      { title: "Tanda kurung: (□)", html: "(□)", act: "tpl", tpl: "paren" },
      { title: "Konstanta π", html: "π", act: "text", val: "pi" },
      { title: "Ubah limit menuju +∞", html: '<span class="pb-lim"><span>lim</span><small>→∞</small></span>', act: "limit", val: "oo" },
      { title: "Ubah limit menuju 0", html: '<span class="pb-lim"><span>lim</span><small>→0</small></span>', act: "limit", val: "0" },
    ],
    akar: [
      { title: "Kuadrat (□²)", html: "□²", act: "powconst", exp: "2" },
      { title: "Pangkat 3 (□³)", html: "□³", act: "powconst", exp: "3" },
      { title: "Pangkat bebas (□^□)", html: '<span class="pb-pow">□<sup>□</sup></span>', act: "tpl", tpl: "pow" },
      { title: "Akar kuadrat √□", html: '<span class="pb-root"><span class="pb-rad">√</span><span class="pb-over">□</span></span>', act: "tpl", tpl: "sqrt" },
      { title: "Selisih dua akar: √(□) − √(□)", html: "√−√", act: "snippet", kind: "diff_sqrt" },
      { title: "Akar kuadrat polinomial √(x² + □)", html: "√x²", act: "snippet", kind: "sqrt_quad" },
      { title: "Seper x (1/x)", html: '<span class="pb-frac"><span>1</span><span class="pb-bar"></span><span>x</span></span>', act: "snippet", kind: "one_over_x" },
      { title: "Seper x² (1/x²)", html: '<span class="pb-frac"><span>1</span><span class="pb-bar"></span><span>x²</span></span>', act: "snippet", kind: "one_over_x2" },
    ],
    limit: [
      { title: "Limit menuju +∞", html: '<span class="pb-lim"><span>lim</span><small>→+∞</small></span>', act: "limit", val: "oo" },
      { title: "Limit menuju −∞", html: '<span class="pb-lim"><span>lim</span><small>→−∞</small></span>', act: "limit", val: "-oo" },
      { title: "Limit menuju 0", html: '<span class="pb-lim"><span>lim</span><small>→0</small></span>', act: "limit", val: "0" },
      { title: "Limit menuju π/6", html: '<span class="pb-lim"><span>lim</span><small>→π/6</small></span>', act: "limit", val: "pi/6" },
      { title: "Limit menuju π/4", html: '<span class="pb-lim"><span>lim</span><small>→π/4</small></span>', act: "limit", val: "pi/4" },
      { title: "Limit menuju π/3", html: '<span class="pb-lim"><span>lim</span><small>→π/3</small></span>', act: "limit", val: "pi/3" },
      { title: "Limit menuju π/2", html: '<span class="pb-lim"><span>lim</span><small>→π/2</small></span>', act: "limit", val: "pi/2" },
      { title: "Limit menuju π", html: '<span class="pb-lim"><span>lim</span><small>→π</small></span>', act: "limit", val: "pi" },
      { title: "Limit menuju 2", html: '<span class="pb-lim"><span>lim</span><small>→2</small></span>', act: "limit", val: "2" },
      { title: "Ganti variabel ke x", html: "<em>x</em>", act: "var", val: "x" },
      { title: "Ganti variabel ke t", html: "<em>t</em>", act: "var", val: "t" },
      { title: "Ganti variabel ke n", html: "<em>n</em>", act: "var", val: "n" },
      { title: "Ganti variabel ke y", html: "<em>y</em>", act: "var", val: "y" },
      { title: "Ganti variabel ke h", html: "<em>h</em>", act: "var", val: "h" },
    ],
    aljabar: [
      { title: "Pecahan (□/□)", html: '<span class="pb-frac"><span>□</span><span class="pb-bar"></span><span>□</span></span>', act: "tpl", tpl: "frac" },
      { title: "Tanda kurung (□)", html: "(□)", act: "tpl", tpl: "paren" },
      { title: "Tambah (+)", html: "+", act: "text", val: " + " },
      { title: "Kurang (−)", html: "−", act: "text", val: " - " },
      { title: "Kali (×)", html: "×", act: "text", val: "*" },
      { title: "Bagi (/)", html: "/", act: "text", val: "/" },
      { title: "Variabel x", html: "<em>x</em>", act: "text", val: "x" },
      { title: "x kuadrat (x²)", html: "<em>x</em>²", act: "snippet", kind: "x2" },
      { title: "x pangkat 3 (x³)", html: "<em>x</em>³", act: "snippet", kind: "x3" },
      { title: "Selisih kuadrat: x² − 4", html: "x²−4", act: "snippet", kind: "x2_minus_4" },
      { title: "Pecahan polinomial template", html: '<span class="pb-frac"><span>ax²+b</span><span class="pb-bar"></span><span>cx²+d</span></span>', act: "snippet", kind: "poly_frac" },
    ],
    trig: [
      { title: "Sinus: sin(□)", html: "sin", act: "fn", fn: "sin" },
      { title: "Kosinus: cos(□)", html: "cos", act: "fn", fn: "cos" },
      { title: "Tangen: tan(□)", html: "tan", act: "fn", fn: "tan" },
      { title: "Kotangen: cot(□)", html: "cot", act: "fn", fn: "cot" },
      { title: "Sekan: sec(□)", html: "sec", act: "fn", fn: "sec" },
      { title: "Kosekan: csc(□)", html: "csc", act: "fn", fn: "csc" },
      { title: "Sinus kuadrat: sin²(□)", html: "sin²", act: "trigpow", fn: "sin", power: "2" },
      { title: "Kosinus kuadrat: cos²(□)", html: "cos²", act: "trigpow", fn: "cos", power: "2" },
      { title: "Tangen kuadrat: tan²(□)", html: "tan²", act: "trigpow", fn: "tan", power: "2" },
    ],
    konstanta: [
      { title: "Konstanta π (pi)", html: "π", act: "text", val: "pi" },
      { title: "Tak hingga positif (+∞)", html: "+∞", act: "limit", val: "oo" },
      { title: "Tak hingga negatif (−∞)", html: "−∞", act: "limit", val: "-oo" },
      { title: "Sudut π/6", html: '<span class="pb-frac"><span>π</span><span class="pb-bar"></span><span>6</span></span>', act: "text", val: "pi/6" },
      { title: "Sudut π/4", html: '<span class="pb-frac"><span>π</span><span class="pb-bar"></span><span>4</span></span>', act: "text", val: "pi/4" },
      { title: "Sudut π/3", html: '<span class="pb-frac"><span>π</span><span class="pb-bar"></span><span>3</span></span>', act: "text", val: "pi/3" },
      { title: "Sudut π/2", html: '<span class="pb-frac"><span>π</span><span class="pb-bar"></span><span>2</span></span>', act: "text", val: "pi/2" },
      { title: "√2", html: "√2", act: "snippet", kind: "sqrt2" },
      { title: "√3", html: "√3", act: "snippet", kind: "sqrt3" },
      { title: "1/2", html: '<span class="pb-frac"><span>1</span><span class="pb-bar"></span><span>2</span></span>', act: "text", val: "1/2" },
    ],
    lainnya: [
      { title: "Template cepat: 1 − cos(□)", html: "1−cos", act: "snippet", kind: "one_minus_cos" },
      { title: "Template cepat: sin(□)/□", html: '<span class="pb-frac"><span>sin □</span><span class="pb-bar"></span><span>□</span></span>', act: "snippet", kind: "sin_over_x" },
      { title: "Template cepat: (1 − cos □)/□²", html: '<span class="pb-frac"><span>1−cos</span><span class="pb-bar"></span><span>x²</span></span>', act: "snippet", kind: "trig_half_angle" },
      { title: "Template cepat: tan(□) − sin(□)", html: "tan−sin", act: "snippet", kind: "tan_minus_sin" },
      { title: "Template cepat: √(x²+□) − √(x²+□)", html: "√−√x²", act: "snippet", kind: "diff_sqrt" },
      { title: "Bilangan 0", html: "0", act: "text", val: "0" },
      { title: "Bilangan 1", html: "1", act: "text", val: "1" },
      { title: "Bilangan 2", html: "2", act: "text", val: "2" },
    ],
  };

  function init() {
    const el = {
      brandReset: document.getElementById("brand-reset"),
      form: document.getElementById("solver-form"),
      queryBox: document.getElementById("wa-query-box"),
      jenis: document.getElementById("input-jenis"),
      variabel: document.getElementById("input-variabel"),
      titik: document.getElementById("input-titik"),
      mathStage: document.getElementById("math-input-stage"),
      nlInput: document.getElementById("nl-input"),
      btnUndo: document.getElementById("btn-undo"),
      btnClear: document.getElementById("btn-clear-input"),
      btnHitung: document.getElementById("btn-hitung"),
      modeNatural: document.getElementById("mode-natural"),
      modeMath: document.getElementById("mode-math"),
      paletteTabs: document.getElementById("palette-tabs"),
      paletteButtons: document.getElementById("palette-buttons"),
      livePreview: document.getElementById("live-sympy-preview"),
      liveModeBadge: document.getElementById("live-mode-badge"),
      errorBox: document.getElementById("error-box"),
      errorMessage: document.getElementById("error-message"),
      btnDismissError: document.getElementById("btn-dismiss-error"),
      btnOpenHelp: document.getElementById("btn-open-help"),
      btnCloseHelp: document.getElementById("btn-close-help"),
      helpPanel: document.getElementById("help-panel"),
      resultsArea: document.getElementById("results-area"),
      loadingPod: document.getElementById("loading-pod"),
      resultContent: document.getElementById("result-content"),
      resultJenis: document.getElementById("result-jenis"),
      resultSoal: document.getElementById("result-soal"),
      resultAkhir: document.getElementById("result-akhir"),
      plainTextBox: document.getElementById("plain-text-box"),
      resultTeks: document.getElementById("result-teks"),
      btnTogglePlain: document.getElementById("btn-toggle-plain"),
      btnSalinLatex: document.getElementById("btn-salin-latex"),
      btnToggleSteps: document.getElementById("btn-toggle-steps"),
      stepsPod: document.getElementById("steps-pod"),
      stepsList: document.getElementById("steps-list"),
      stepsCounter: document.getElementById("steps-counter"),
      btnStepMode: document.getElementById("btn-step-mode"),
      btnNextStep: document.getElementById("btn-next-step"),
      historyPod: document.getElementById("history-pod"),
      historyList: document.getElementById("history-list"),
      btnClearHistory: document.getElementById("btn-clear-history"),
    };

    if (!el.form || !el.mathStage || !el.nlInput || !el.paletteButtons || !el.btnHitung) {
      console.error("LimitAlpha: Elemen utama belum lengkap di index.html.");
      return;
    }

    const eqSymbol = el.btnHitung.querySelector(".eq-symbol");
    const eqSpinner = el.btnHitung.querySelector(".eq-spinner");

    let nextId = 1;
    let currentMode = "math"; // "math" | "natural"
    let activeSlotKey = null;
    let lastCaret = { slotKey: null, start: 0, end: 0 };
    let rootNodes = [];
    let undoStack = [];
    let slotOrder = [];
    let slotRegistry = {};

    let hasilTerakhir = null;
    let modeBertahap = false;
    let jumlahTampil = 0;

    function uid(prefix = "n") {
      return `${prefix}_${nextId++}`;
    }

    function mkText(val = "") {
      return { id: uid("t"), type: "text", value: val };
    }

    function mkSeq(initial = "") {
      return [mkText(initial)];
    }

    function normalizeSeq(seq) {
      const out = [];
      for (const node of seq) {
        if (node.type === "text") {
          if (out.length && out[out.length - 1].type === "text") {
            out[out.length - 1].value += node.value;
          } else {
            out.push(node);
          }
        } else {
          if (!out.length || out[out.length - 1].type !== "text") {
            out.push(mkText(""));
          }
          out.push(node);
        }
      }
      if (!out.length || out[out.length - 1].type !== "text") {
        out.push(mkText(""));
      }
      return out;
    }

    function cloneState() {
      return JSON.stringify({
        rootNodes,
        titik: el.titik.value,
        variabel: el.variabel.value,
        activeSlotKey,
      });
    }

    function pushUndo() {
      undoStack.push(cloneState());
      if (undoStack.length > MAX_UNDO) undoStack.shift();
      if (el.btnUndo) el.btnUndo.hidden = undoStack.length === 0;
    }

    function doUndo() {
      if (undoStack.length === 0) return;
      const snap = JSON.parse(undoStack.pop());
      rootNodes = snap.rootNodes;
      el.titik.value = snap.titik;
      el.variabel.value = snap.variabel;
      activeSlotKey = snap.activeSlotKey;
      if (el.btnUndo) el.btnUndo.hidden = undoStack.length === 0;
      renderEditor(activeSlotKey);
      updatePreview();
    }

    function serializeSeq(seq) {
      const parts = [];
      for (const node of seq) {
        if (node.type === "text") {
          parts.push(node.value);
        } else if (node.type === "frac") {
          const n = serializeSeq(node.num).trim();
          const d = serializeSeq(node.den).trim();
          if (!n && !d) continue;
          parts.push(`((${n})/(${d}))`);
        } else if (node.type === "pow") {
          const b = serializeSeq(node.base).trim();
          const e = serializeSeq(node.exp).trim();
          if (!b && !e) continue;
          parts.push(`((${b})^(${e}))`);
        } else if (node.type === "sup") {
          const e = serializeSeq(node.exp).trim();
          if (!e) continue;
          if (parts.length && typeof parts[parts.length - 1] === "string") {
            parts[parts.length - 1] = parts[parts.length - 1].replace(
              /\b(sin|cos|tan|cot|sec|csc)\s+([a-zA-Z0-9]+)$/,
              "$1($2)"
            );
          }
          parts.push(`^(${e})`);
        } else if (node.type === "sqrt") {
          parts.push(`sqrt(${serializeSeq(node.rad).trim()})`);
        } else if (node.type === "cbrt") {
          parts.push(`((${serializeSeq(node.rad).trim()})^(1/3))`);
        } else if (node.type === "nroot") {
          parts.push(`((${serializeSeq(node.rad).trim()})^(1/(${serializeSeq(node.deg).trim()})))`);
        } else if (node.type === "func") {
          const a = serializeSeq(node.arg).trim();
          parts.push(node.name === "log10" ? `log(${a}, 10)` : `${node.name}(${a})`);
        } else if (node.type === "trigpow") {
          parts.push(`${node.fn}^${node.power}(${serializeSeq(node.arg).trim()})`);
        } else if (node.type === "abs") {
          parts.push(`abs(${serializeSeq(node.inner).trim()})`);
        } else if (node.type === "paren") {
          parts.push(`(${serializeSeq(node.inner).trim()})`);
        }
      }
      return parts.join("");
    }

    function stripOuterParens(s) {
      let str = s.trim();
      while (str.length >= 2 && str[0] === "(" && str[str.length - 1] === ")") {
        let depth = 0;
        let wrapsAll = true;
        for (let i = 0; i < str.length; i++) {
          if (str[i] === "(") depth++;
          else if (str[i] === ")") depth--;
          if (depth === 0 && i < str.length - 1) {
            wrapsAll = false;
            break;
          }
        }
        if (wrapsAll && depth === 0) str = str.slice(1, -1).trim();
        else break;
      }
      return str;
    }

    function findMatchingParen(s, openIdx) {
      let depth = 0;
      for (let i = openIdx; i < s.length; i++) {
        if (s[i] === "(") depth++;
        else if (s[i] === ")") {
          depth--;
          if (depth === 0) return i;
        }
      }
      return -1;
    }

    function splitTopLevelDiv(s) {
      let depth = 0;
      const idxList = [];
      for (let i = 0; i < s.length; i++) {
        if (s[i] === "(") depth++;
        else if (s[i] === ")") depth--;
        else if (s[i] === "/" && depth === 0) idxList.push(i);
      }
      if (idxList.length === 1) {
        const cut = idxList[0];
        const left = s.slice(0, cut).trim();
        const right = s.slice(cut + 1).trim();
        if (left && right) return [left, right];
      }
      return null;
    }

    function parseTextToSeq(raw) {
      const s = stripOuterParens(raw || "");
      if (!s) return mkSeq("");

      const div = splitTopLevelDiv(s);
      if (div) {
        return normalizeSeq([
          {
            id: uid("f"),
            type: "frac",
            num: parseTextToSeq(div[0]),
            den: parseTextToSeq(div[1]),
          },
        ]);
      }

      const nodes = [];
      let buf = "";
      let i = 0;

      const flush = () => {
        if (buf) {
          nodes.push(mkText(buf));
          buf = "";
        }
      };

      while (i < s.length) {
        const rest = s.slice(i);

        const mTp = rest.match(/^(sin|cos|tan|cot|sec|csc)\^(\d+)\(/i);
        if (mTp) {
          const openI = i + mTp[0].length - 1;
          const closeI = findMatchingParen(s, openI);
          if (closeI !== -1) {
            flush();
            nodes.push({
              id: uid("tp"),
              type: "trigpow",
              fn: mTp[1].toLowerCase(),
              power: mTp[2],
              arg: parseTextToSeq(s.slice(openI + 1, closeI)),
            });
            i = closeI + 1;
            continue;
          }
        }

        const mFn = rest.match(/^([a-zA-Z]+)\(/);
        if (mFn && FUNGSI_DIDUKUNG.has(mFn[1].toLowerCase())) {
          const fn = mFn[1].toLowerCase();
          const openI = i + mFn[0].length - 1;
          const closeI = findMatchingParen(s, openI);
          if (closeI !== -1) {
            flush();
            const inner = s.slice(openI + 1, closeI);
            if (fn === "sqrt") {
              nodes.push({ id: uid("sq"), type: "sqrt", rad: parseTextToSeq(inner) });
            } else if (fn === "abs") {
              nodes.push({ id: uid("ab"), type: "abs", inner: parseTextToSeq(inner) });
            } else {
              nodes.push({ id: uid("fn"), type: "func", name: fn, arg: parseTextToSeq(inner) });
            }
            i = closeI + 1;
            continue;
          }
        }

        if (s[i] === "^") {
          if (i + 1 < s.length && s[i + 1] === "(") {
            const closeI = findMatchingParen(s, i + 1);
            if (closeI !== -1) {
              flush();
              nodes.push({
                id: uid("sp"),
                type: "sup",
                exp: parseTextToSeq(s.slice(i + 2, closeI)),
              });
              i = closeI + 1;
              continue;
            }
          }
          const mExp = rest.match(/^\^([0-9a-zA-Z]+)/);
          if (mExp) {
            flush();
            nodes.push({
              id: uid("sp"),
              type: "sup",
              exp: mkSeq(mExp[1]),
            });
            i += mExp[0].length;
            continue;
          }
        }

        buf += s[i];
        i++;
      }

      flush();
      return normalizeSeq(nodes);
    }

    function parseInputNatural(rawTeks) {
      const teks = (rawTeks || "").trim();
      const mAs = teks.match(/^(?:limit|lim)\s+(.+?)\s+as\s+([a-zA-Z])\s*(?:->|→)\s*([^\s,]+)\s*$/i);
      if (mAs) {
        return { ekspresi: mAs[1].trim(), variabel: mAs[2].toLowerCase(), titik: mAs[3].trim() };
      }
      const mLim = teks.match(/^(?:limit|lim)\s*(?:_\{|\()?\s*([a-zA-Z])\s*(?:->|→)\s*([^\s})]+)\s*[})]?\s+(.+)$/i);
      if (mLim) {
        return { variabel: mLim[1].toLowerCase(), titik: mLim[2].trim(), ekspresi: mLim[3].trim() };
      }
      return null;
    }

    function normTitik(s) {
      return (s || "").trim().toLowerCase().replace(/\s+/g, "");
    }

    function tentukanJenisLimit(titikStr) {
      return TOKEN_TAK_HINGGA.has(normTitik(titikStr)) ? "tak_hingga" : "trigonometri";
    }

    function formatTitikCantik(titikStr) {
      const t = normTitik(titikStr);
      if (t === "oo" || t === "+oo" || t === "inf" || t === "+inf") return "∞";
      if (t === "-oo" || t === "-inf") return "-∞";
      return (titikStr || "").trim().replace(/\bpi\b/gi, "π");
    }

    function getCurrentExpressionAndPoint() {
      if (currentMode === "natural") {
        const nat = parseInputNatural(el.nlInput.value);
        if (nat) {
          return { ekspresi: nat.ekspresi, titik: nat.titik, variabel: nat.variabel, fromNatural: true };
        }
        return { ekspresi: el.nlInput.value.trim(), titik: el.titik.value.trim(), variabel: el.variabel.value, fromNatural: false };
      }
      return { ekspresi: serializeSeq(rootNodes).trim(), titik: el.titik.value.trim(), variabel: el.variabel.value, fromNatural: false };
    }

    function updatePreview() {
      const cur = getCurrentExpressionAndPoint();
      const jenis = tentukanJenisLimit(cur.titik);
      el.jenis.value = jenis;

      if (el.livePreview) {
        el.livePreview.textContent = `lim ${cur.variabel} → ${formatTitikCantik(cur.titik) || "?"}  ${cur.ekspresi || "…"}`;
      }
      if (el.liveModeBadge) {
        const isInf = jenis === "tak_hingga";
        el.liveModeBadge.textContent = isInf ? "Limit Tak Hingga" : "Limit Trigonometri";
        el.liveModeBadge.classList.toggle("is-inf", isInf);
      }
    }

    function isSeqEmpty(seq) {
      return seq.length === 1 && seq[0].type === "text" && seq[0].value.trim() === "";
    }

    function resizeSlotInput(inp, isStandaloneEmpty) {
      const len = inp.value.length;
      inp.style.width = len === 0 ? (isStandaloneEmpty ? "28px" : "4px") : `${Math.max(1.2, len + 0.65)}ch`;
    }

    function renderSeqInto(container, seq, slotHint, parentInfo = null) {
      const standaloneEmpty = isSeqEmpty(seq);
      for (let idx = 0; idx < seq.length; idx++) {
        const node = seq[idx];
        if (node.type === "text") {
          const slotKey = node.id;
          const wrap = document.createElement("span");
          wrap.className = "m-slot-wrap";
          wrap.dataset.slotKey = slotKey;

          const inp = document.createElement("input");
          inp.type = "text";
          inp.className = "m-slot-input";
          inp.value = node.value;
          inp.autocomplete = "off";
          inp.spellcheck = false;
          inp.dataset.slotKey = slotKey;
          inp.setAttribute("aria-label", slotHint || "Isian rumus");

          const isSingleEmptyBox = standaloneEmpty && node.value === "";
          if (isSingleEmptyBox) {
            wrap.classList.add("is-box", "is-empty");
          } else if (node.value === "") {
            wrap.classList.add("is-caret-gap");
          }

          resizeSlotInput(inp, isSingleEmptyBox);

          if (slotHint && isSingleEmptyBox) {
            const tip = document.createElement("span");
            tip.className = "m-tooltip";
            tip.textContent = slotHint;
            wrap.appendChild(tip);
          }

          slotRegistry[slotKey] = { node, seq, idx, wrap, inp, hint: slotHint, parentInfo };
          slotOrder.push(slotKey);

          inp.addEventListener("focus", () => setActiveSlotVisual(slotKey));
          inp.addEventListener("click", () => {
            setActiveSlotVisual(slotKey);
            lastCaret = { slotKey, start: inp.selectionStart ?? inp.value.length, end: inp.selectionEnd ?? inp.value.length };
          });
          inp.addEventListener("keyup", () => {
            lastCaret = { slotKey, start: inp.selectionStart ?? inp.value.length, end: inp.selectionEnd ?? inp.value.length };
          });

          inp.addEventListener("input", () => {
            node.value = inp.value;
            lastCaret = { slotKey, start: inp.selectionStart ?? inp.value.length, end: inp.selectionEnd ?? inp.value.length };
            const nowEmpty = isSeqEmpty(seq);
            wrap.classList.toggle("is-box", nowEmpty);
            wrap.classList.toggle("is-empty", nowEmpty);
            wrap.classList.toggle("is-caret-gap", !nowEmpty && node.value === "");
            resizeSlotInput(inp, nowEmpty);

            const tipEl = wrap.querySelector(".m-tooltip");
            if (tipEl) tipEl.hidden = !nowEmpty;

            updatePreview();
            sembunyikanError();
          });

          inp.addEventListener("keydown", (ev) => {
            if (ev.key === "Enter") {
              ev.preventDefault();
              hitungLimit(false);
              return;
            }
            if (ev.key === "Tab") {
              ev.preventDefault();
              moveFocusRelative(slotKey, ev.shiftKey ? -1 : 1);
              return;
            }
            if (ev.key === "ArrowRight" && inp.selectionEnd === inp.value.length) {
              if (moveFocusRelative(slotKey, 1)) ev.preventDefault();
              return;
            }
            if (ev.key === "ArrowLeft" && inp.selectionStart === 0) {
              if (moveFocusRelative(slotKey, -1)) ev.preventDefault();
              return;
            }
            if (ev.key === "ArrowDown" && parentInfo && parentInfo.downSlot) {
              ev.preventDefault();
              focusSlot(parentInfo.downSlot);
              return;
            }
            if (ev.key === "ArrowUp" && parentInfo && parentInfo.upSlot) {
              ev.preventDefault();
              focusSlot(parentInfo.upSlot);
              return;
            }
            if (ev.key === "Backspace" && inp.selectionStart === 0 && inp.selectionEnd === 0) {
              if (node.value === "" && parentInfo && parentInfo.containerSeq && parentInfo.nodeRef) {
                if (isTemplateEmpty(parentInfo.nodeRef)) {
                  ev.preventDefault();
                  removeTemplateNode(parentInfo.containerSeq, parentInfo.nodeRef);
                  return;
                }
              }
              if (idx >= 2 && seq[idx - 1] && seq[idx - 1].type !== "text") {
                if (isTemplateEmpty(seq[idx - 1])) {
                  ev.preventDefault();
                  removeTemplateNode(seq, seq[idx - 1]);
                }
              }
            }
          });

          wrap.appendChild(inp);
          container.appendChild(wrap);
        } else {
          container.appendChild(renderTemplateNode(node, seq));
        }
      }
    }

    function isTemplateEmpty(node) {
      const check = (arr) => arr.every((c) => (c.type === "text" ? c.value.trim() === "" : isTemplateEmpty(c)));
      if (node.type === "frac") return check(node.num) && check(node.den);
      if (node.type === "pow") return check(node.base) && check(node.exp);
      if (node.type === "sup") return check(node.exp);
      if (node.type === "sqrt" || node.type === "cbrt") return check(node.rad);
      if (node.type === "nroot") return check(node.deg) && check(node.rad);
      if (node.type === "func" || node.type === "trigpow") return check(node.arg);
      if (node.type === "abs" || node.type === "paren") return check(node.inner);
      return true;
    }

    function removeTemplateNode(containerSeq, targetNode) {
      const pos = containerSeq.indexOf(targetNode);
      if (pos === -1) return;
      pushUndo();
      const prevSlotId = pos > 0 && containerSeq[pos - 1].type === "text" ? containerSeq[pos - 1].id : null;
      containerSeq.splice(pos, 1);
      const merged = normalizeSeq(containerSeq);
      containerSeq.length = 0;
      merged.forEach((m) => containerSeq.push(m));
      renderEditor(prevSlotId || (containerSeq[0] && containerSeq[0].id));
      updatePreview();
    }

    function renderTemplateNode(node, parentSeq) {
      const elNode = document.createElement("span");
      elNode.className = `m-node m-${node.type}`;

      if (node.type === "frac") {
        const numBox = document.createElement("span");
        numBox.className = "m-frac-num";
        const bar = document.createElement("span");
        bar.className = "m-frac-bar";
        const denBox = document.createElement("span");
        denBox.className = "m-frac-den";

        const firstNumId = node.num[0].id;
        const firstDenId = node.den[0].id;

        renderSeqInto(numBox, node.num, "pembilang", { containerSeq: parentSeq, nodeRef: node, downSlot: firstDenId });
        renderSeqInto(denBox, node.den, "penyebut", { containerSeq: parentSeq, nodeRef: node, upSlot: firstNumId });

        elNode.appendChild(numBox);
        elNode.appendChild(bar);
        elNode.appendChild(denBox);
      } else if (node.type === "pow") {
        const baseBox = document.createElement("span");
        baseBox.className = "m-pow-base";
        const expBox = document.createElement("span");
        expBox.className = "m-pow-exp";
        renderSeqInto(baseBox, node.base, "basis", { containerSeq: parentSeq, nodeRef: node });
        renderSeqInto(expBox, node.exp, "exponent", { containerSeq: parentSeq, nodeRef: node });
        elNode.appendChild(baseBox);
        elNode.appendChild(expBox);
      } else if (node.type === "sup") {
        const expBox = document.createElement("span");
        expBox.className = "m-pow-exp m-sup-only";
        renderSeqInto(expBox, node.exp, "exponent", { containerSeq: parentSeq, nodeRef: node });
        elNode.appendChild(expBox);
      } else if (node.type === "sqrt" || node.type === "cbrt" || node.type === "nroot") {
        if (node.type === "cbrt") {
          const deg = document.createElement("span");
          deg.className = "m-root-deg-fixed";
          deg.textContent = "3";
          elNode.appendChild(deg);
        } else if (node.type === "nroot") {
          const deg = document.createElement("span");
          deg.className = "m-root-deg-slot";
          renderSeqInto(deg, node.deg, "akar ke-n", { containerSeq: parentSeq, nodeRef: node });
          elNode.appendChild(deg);
        }
        const radSign = document.createElement("span");
        radSign.className = "m-root-sign";
        radSign.setAttribute("aria-hidden", "true");
        radSign.textContent = "√";
        const body = document.createElement("span");
        body.className = "m-root-body";
        renderSeqInto(body, node.rad, "dalam akar", { containerSeq: parentSeq, nodeRef: node });
        elNode.appendChild(radSign);
        elNode.appendChild(body);
      } else if (node.type === "func") {
        const lbl = document.createElement("span");
        lbl.className = "m-fn-name";
        lbl.innerHTML = node.name === "log10" ? "log<sub>10</sub>" : node.name;
        const pL = document.createElement("span");
        pL.className = "m-paren-ch";
        pL.textContent = "(";
        const arg = document.createElement("span");
        arg.className = "m-fn-arg";
        renderSeqInto(arg, node.arg, "argumen", { containerSeq: parentSeq, nodeRef: node });
        const pR = document.createElement("span");
        pR.className = "m-paren-ch";
        pR.textContent = ")";
        elNode.appendChild(lbl);
        elNode.appendChild(pL);
        elNode.appendChild(arg);
        elNode.appendChild(pR);
      } else if (node.type === "trigpow") {
        const lbl = document.createElement("span");
        lbl.className = "m-fn-name";
        lbl.innerHTML = `${node.fn}<sup>${node.power}</sup>`;
        const pL = document.createElement("span");
        pL.className = "m-paren-ch";
        pL.textContent = "(";
        const arg = document.createElement("span");
        arg.className = "m-fn-arg";
        renderSeqInto(arg, node.arg, "sudut", { containerSeq: parentSeq, nodeRef: node });
        const pR = document.createElement("span");
        pR.className = "m-paren-ch";
        pR.textContent = ")";
        elNode.appendChild(lbl);
        elNode.appendChild(pL);
        elNode.appendChild(arg);
        elNode.appendChild(pR);
      } else if (node.type === "abs") {
        const bL = document.createElement("span");
        bL.className = "m-abs-bar";
        bL.textContent = "|";
        const inner = document.createElement("span");
        inner.className = "m-abs-inner";
        renderSeqInto(inner, node.inner, "isi", { containerSeq: parentSeq, nodeRef: node });
        const bR = document.createElement("span");
        bR.className = "m-abs-bar";
        bR.textContent = "|";
        elNode.appendChild(bL);
        elNode.appendChild(inner);
        elNode.appendChild(bR);
      } else if (node.type === "paren") {
        const pL = document.createElement("span");
        pL.className = "m-paren-ch m-paren-tall";
        pL.textContent = "(";
        const inner = document.createElement("span");
        inner.className = "m-paren-inner";
        renderSeqInto(inner, node.inner, "isi", { containerSeq: parentSeq, nodeRef: node });
        const pR = document.createElement("span");
        pR.className = "m-paren-ch m-paren-tall";
        pR.textContent = ")";
        elNode.appendChild(pL);
        elNode.appendChild(inner);
        elNode.appendChild(pR);
      }

      return elNode;
    }

    function setActiveSlotVisual(slotKey) {
      activeSlotKey = slotKey;
      Object.keys(slotRegistry).forEach((k) => {
        slotRegistry[k].wrap.classList.toggle("is-active", k === slotKey);
      });
    }

    function focusSlot(slotKey, caretPos = null) {
      const info = slotRegistry[slotKey];
      if (!info) return;
      setActiveSlotVisual(slotKey);
      info.inp.focus();
      const pos = caretPos === null ? info.inp.value.length : caretPos;
      try {
        info.inp.setSelectionRange(pos, pos);
      } catch (_e) {
        // Abaikan jika tidak didukung
      }
      lastCaret = { slotKey, start: pos, end: pos };
    }

    function moveFocusRelative(slotKey, delta) {
      const curIdx = slotOrder.indexOf(slotKey);
      if (curIdx === -1) return false;
      const targetIdx = curIdx + delta;
      if (targetIdx < 0 || targetIdx >= slotOrder.length) return false;
      focusSlot(slotOrder[targetIdx], delta > 0 ? 0 : null);
      return true;
    }

    function renderEditor(focusKey = null) {
      slotOrder = [];
      slotRegistry = {};
      el.mathStage.textContent = "";
      rootNodes = normalizeSeq(rootNodes);
      renderSeqInto(el.mathStage, rootNodes, "ekspresi", null);

      const targetKey = focusKey && slotRegistry[focusKey] ? focusKey : slotOrder[0];
      if (targetKey && currentMode === "math") {
        setActiveSlotVisual(targetKey);
      }
    }

    function insertTemplateAtActive(node, focusSlotId) {
      const key = activeSlotKey && slotRegistry[activeSlotKey] ? activeSlotKey : slotOrder[0];
      const info = slotRegistry[key];
      if (!info) return;

      pushUndo();

      const { seq, idx } = info;
      const fullText = info.node.value;
      const start = lastCaret.slotKey === key ? lastCaret.start : fullText.length;
      const end = lastCaret.slotKey === key ? lastCaret.end : fullText.length;

      info.node.value = fullText.slice(0, start);
      const afterNode = mkText(fullText.slice(end));
      seq.splice(idx + 1, 0, node, afterNode);

      const cleaned = normalizeSeq(seq);
      seq.length = 0;
      cleaned.forEach((item) => seq.push(item));

      renderEditor(focusSlotId);
      if (focusSlotId) focusSlot(focusSlotId, null);
      updatePreview();
    }

    function insertTextAtActive(text) {
      if (currentMode === "natural") {
        insertIntoNaturalInput(text);
        return;
      }
      const key = activeSlotKey && slotRegistry[activeSlotKey] ? activeSlotKey : slotOrder[0];
      const info = slotRegistry[key];
      if (!info) return;

      pushUndo();
      const val = info.node.value;
      const start = lastCaret.slotKey === key ? lastCaret.start : val.length;
      const end = lastCaret.slotKey === key ? lastCaret.end : val.length;
      const next = val.slice(0, start) + text + val.slice(end);
      info.node.value = next;
      info.inp.value = next;
      const nowEmpty = isSeqEmpty(info.seq);
      info.wrap.classList.toggle("is-box", nowEmpty);
      info.wrap.classList.toggle("is-empty", nowEmpty);
      resizeSlotInput(info.inp, nowEmpty);
      const tipEl = info.wrap.querySelector(".m-tooltip");
      if (tipEl) tipEl.hidden = !nowEmpty;
      focusSlot(key, start + text.length);
      updatePreview();
    }

    function insertIntoNaturalInput(teks) {
      const start = el.nlInput.selectionStart ?? el.nlInput.value.length;
      const end = el.nlInput.selectionEnd ?? el.nlInput.value.length;
      const sebelum = el.nlInput.value.slice(0, start);
      const terpilih = el.nlInput.value.slice(start, end);
      const sesudah = el.nlInput.value.slice(end);

      let hasil = "";
      let kursor = start + teks.length;

      if (teks.endsWith("()")) {
        const pembuka = teks.slice(0, -1);
        hasil = `${sebelum}${pembuka}${terpilih})${sesudah}`;
        kursor = sebelum.length + pembuka.length + terpilih.length;
      } else {
        hasil = `${sebelum}${teks}${sesudah}`;
        kursor = sebelum.length + teks.length;
      }

      el.nlInput.value = hasil;
      el.nlInput.focus();
      try {
        el.nlInput.setSelectionRange(kursor, kursor);
      } catch (_e) {
        // Abaikan
      }
      updatePreview();
    }

    function handlePaletteAction(btnDef) {
      sembunyikanError();

      if (btnDef.act === "limit") {
        el.titik.value = btnDef.val;
        updatePreview();
        el.titik.focus();
        return;
      }
      if (btnDef.act === "var") {
        const ada = Array.from(el.variabel.options).some((o) => o.value === btnDef.val);
        if (ada) el.variabel.value = btnDef.val;
        updatePreview();
        return;
      }
      if (btnDef.act === "text") {
        insertTextAtActive(btnDef.val);
        return;
      }

      if (currentMode === "natural") {
        const mapTpl = {
          frac: "()/()",
          pow: "()^()",
          sqrt: "sqrt()",
          cbrt: "()^(1/3)",
          nroot: "()^(1/())",
          exp: "e^()",
          abs: "abs()",
          paren: "()",
        };
        if (btnDef.act === "tpl") {
          insertIntoNaturalInput(mapTpl[btnDef.tpl] || "");
        } else if (btnDef.act === "fn") {
          insertIntoNaturalInput(btnDef.fn === "log10" ? "log(, 10)" : `${btnDef.fn}()`);
        } else if (btnDef.act === "trigpow") {
          insertIntoNaturalInput(`${btnDef.fn}^${btnDef.power}()`);
        } else if (btnDef.act === "powconst") {
          insertIntoNaturalInput(`^${btnDef.exp}`);
        } else if (btnDef.act === "snippet") {
          const sn = {
            diff_sqrt: "sqrt() - sqrt()",
            sqrt_quad: "sqrt(x^2 + )",
            one_over_x: "1/x",
            one_over_x2: "1/x^2",
            x2: "x^2",
            x3: "x^3",
            x2_minus_4: "x^2 - 4",
            poly_frac: "(3x^2 + 2x - 1)/(2x^2 - x + 5)",
            sqrt2: "sqrt(2)",
            sqrt3: "sqrt(3)",
            one_minus_cos: "1 - cos()",
            sin_over_x: "sin(x)/x",
            trig_half_angle: "(1 - cos(4x))/x^2",
            tan_minus_sin: "tan(x) - sin(x)",
          };
          insertIntoNaturalInput(sn[btnDef.kind] || "");
        }
        return;
      }

      if (btnDef.act === "tpl") {
        if (btnDef.tpl === "frac") {
          const numSeq = mkSeq("");
          const denSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("f"), type: "frac", num: numSeq, den: denSeq }, numSeq[0].id);
        } else if (btnDef.tpl === "pow") {
          const curInfo = activeSlotKey ? slotRegistry[activeSlotKey] : null;
          const curText = curInfo ? curInfo.node.value : "";
          const caret = curInfo && lastCaret.slotKey === activeSlotKey ? lastCaret.start : curText.length;
          const before = curText.slice(0, caret);
          const hasPrecedingAtom =
            /[a-zA-Z0-9)]$/.test(before) ||
            (curInfo && curInfo.idx >= 2 && curInfo.seq[curInfo.idx - 1].type !== "text" && before === "");

          if (hasPrecedingAtom) {
            const expSeq = mkSeq("");
            insertTemplateAtActive({ id: uid("sp"), type: "sup", exp: expSeq }, expSeq[0].id);
          } else {
            const baseSeq = mkSeq("");
            const expSeq = mkSeq("");
            insertTemplateAtActive({ id: uid("pw"), type: "pow", base: baseSeq, exp: expSeq }, baseSeq[0].id);
          }
        } else if (btnDef.tpl === "sqrt") {
          const radSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("sq"), type: "sqrt", rad: radSeq }, radSeq[0].id);
        } else if (btnDef.tpl === "cbrt") {
          const radSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("cb"), type: "cbrt", rad: radSeq }, radSeq[0].id);
        } else if (btnDef.tpl === "nroot") {
          const degSeq = mkSeq("");
          const radSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("nr"), type: "nroot", deg: degSeq, rad: radSeq }, degSeq[0].id);
        } else if (btnDef.tpl === "exp") {
          const baseSeq = mkSeq("e");
          const expSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("pw"), type: "pow", base: baseSeq, exp: expSeq }, expSeq[0].id);
        } else if (btnDef.tpl === "abs") {
          const innerSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("ab"), type: "abs", inner: innerSeq }, innerSeq[0].id);
        } else if (btnDef.tpl === "paren") {
          const innerSeq = mkSeq("");
          insertTemplateAtActive({ id: uid("pr"), type: "paren", inner: innerSeq }, innerSeq[0].id);
        }
      } else if (btnDef.act === "fn") {
        const argSeq = mkSeq("");
        insertTemplateAtActive({ id: uid("fn"), type: "func", name: btnDef.fn, arg: argSeq }, argSeq[0].id);
      } else if (btnDef.act === "trigpow") {
        const argSeq = mkSeq("");
        insertTemplateAtActive(
          { id: uid("tp"), type: "trigpow", fn: btnDef.fn, power: btnDef.power, arg: argSeq },
          argSeq[0].id
        );
      } else if (btnDef.act === "powconst") {
        const expSeq = mkSeq(btnDef.exp);
        insertTemplateAtActive({ id: uid("sp"), type: "sup", exp: expSeq }, expSeq[0].id);
      } else if (btnDef.act === "snippet") {
        const v = el.variabel.value || "x";
        if (btnDef.kind === "diff_sqrt") {
          const a = mkSeq("");
          const b = mkSeq("");
          pushUndo();
          rootNodes = normalizeSeq([
            { id: uid("sq"), type: "sqrt", rad: a },
            mkText(" - "),
            { id: uid("sq"), type: "sqrt", rad: b },
          ]);
          el.titik.value = "oo";
          renderEditor(a[0].id);
          focusSlot(a[0].id);
          updatePreview();
        } else if (btnDef.kind === "sqrt_quad") {
          const radSeq = parseTextToSeq(`${v}^2 + `);
          const lastTextSlot = radSeq[radSeq.length - 1];
          insertTemplateAtActive({ id: uid("sq"), type: "sqrt", rad: radSeq }, lastTextSlot ? lastTextSlot.id : null);
        } else if (btnDef.kind === "one_over_x") {
          const n = mkSeq("1");
          const d = mkSeq(v);
          insertTemplateAtActive({ id: uid("f"), type: "frac", num: n, den: d }, d[0].id);
        } else if (btnDef.kind === "one_over_x2") {
          const n = mkSeq("1");
          const d = parseTextToSeq(`${v}^2`);
          insertTemplateAtActive({ id: uid("f"), type: "frac", num: n, den: d }, n[0].id);
        } else if (btnDef.kind === "x2") {
          insertTextAtActive(v);
          const expSeq = mkSeq("2");
          insertTemplateAtActive({ id: uid("sp"), type: "sup", exp: expSeq }, expSeq[0].id);
        } else if (btnDef.kind === "x3") {
          insertTextAtActive(v);
          const expSeq = mkSeq("3");
          insertTemplateAtActive({ id: uid("sp"), type: "sup", exp: expSeq }, expSeq[0].id);
        } else if (btnDef.kind === "x2_minus_4") {
          insertTextAtActive(`${v}^2 - 4`);
        } else if (btnDef.kind === "poly_frac") {
          pushUndo();
          rootNodes = parseTextToSeq(`(3${v}^2 + 2${v} - 1)/(2${v}^2 - ${v} + 5)`);
          el.titik.value = "oo";
          renderEditor();
          updatePreview();
        } else if (btnDef.kind === "sqrt2") {
          const rad = mkSeq("2");
          insertTemplateAtActive({ id: uid("sq"), type: "sqrt", rad }, rad[0].id);
        } else if (btnDef.kind === "sqrt3") {
          const rad = mkSeq("3");
          insertTemplateAtActive({ id: uid("sq"), type: "sqrt", rad }, rad[0].id);
        } else if (btnDef.kind === "one_minus_cos") {
          const arg = mkSeq("");
          insertTextAtActive("1 - ");
          insertTemplateAtActive({ id: uid("fn"), type: "func", name: "cos", arg }, arg[0].id);
        } else if (btnDef.kind === "sin_over_x") {
          pushUndo();
          rootNodes = parseTextToSeq(`sin(${v})/${v}`);
          el.titik.value = "0";
          renderEditor();
          updatePreview();
        } else if (btnDef.kind === "trig_half_angle") {
          pushUndo();
          rootNodes = parseTextToSeq(`(1 - cos(4${v}))/${v}^2`);
          el.titik.value = "0";
          renderEditor();
          updatePreview();
        } else if (btnDef.kind === "tan_minus_sin") {
          pushUndo();
          rootNodes = parseTextToSeq(`tan(${v}) - sin(${v})`);
          el.titik.value = "0";
          renderEditor();
          updatePreview();
        }
      }
    }

    function renderPaletteButtons(tabName) {
      const items = PALETTE_TABS[tabName] || PALETTE_TABS.utama;
      el.paletteButtons.textContent = "";

      items.forEach((item) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "wa-pbtn";
        btn.title = item.title;
        btn.setAttribute("aria-label", item.title);
        btn.innerHTML = item.html;
        btn.addEventListener("mousedown", (ev) => ev.preventDefault());
        btn.addEventListener("click", () => handlePaletteAction(item));
        el.paletteButtons.appendChild(btn);
      });

      el.paletteTabs.querySelectorAll(".wa-ptab").forEach((tabBtn) => {
        const isOn = tabBtn.dataset.tab === tabName;
        tabBtn.classList.toggle("is-active", isOn);
        tabBtn.setAttribute("aria-selected", String(isOn));
      });
    }

    function switchMode(newMode) {
      if (newMode === currentMode) return;
      sembunyikanError();

      if (newMode === "natural") {
        el.nlInput.value = serializeSeq(rootNodes).trim();
        currentMode = "natural";
        el.mathStage.hidden = true;
        el.nlInput.hidden = false;
        el.nlInput.focus();
      } else {
        const parsedNat = parseInputNatural(el.nlInput.value);
        let rawExpr = el.nlInput.value.trim();
        if (parsedNat) {
          el.titik.value = parsedNat.titik;
          const ada = Array.from(el.variabel.options).some((o) => o.value === parsedNat.variabel);
          if (ada) el.variabel.value = parsedNat.variabel;
          rawExpr = parsedNat.ekspresi;
        }
        rootNodes = rawExpr
          ? parseTextToSeq(rawExpr)
          : [{ id: uid("f"), type: "frac", num: mkSeq(""), den: mkSeq("") }];
        currentMode = "math";
        el.nlInput.hidden = true;
        el.mathStage.hidden = false;
        renderEditor();
        if (slotOrder[0]) focusSlot(slotOrder[0]);
      }

      el.modeNatural.classList.toggle("is-active", currentMode === "natural");
      el.modeNatural.setAttribute("aria-selected", String(currentMode === "natural"));
      el.modeMath.classList.toggle("is-active", currentMode === "math");
      el.modeMath.setAttribute("aria-selected", String(currentMode === "math"));
      updatePreview();
    }

    function renderLatex(container, latexStr, displayMode = true) {
      if (!container) return;
      container.textContent = "";
      container.classList.remove("is-fallback");
      if (!latexStr) return;

      if (window.katex && typeof window.katex.render === "function") {
        try {
          window.katex.render(latexStr, container, { displayMode, throwOnError: false, strict: "ignore" });
          return;
        } catch (_e) {
          // Fallback teks biasa
        }
      }
      container.classList.add("is-fallback");
      container.textContent = latexStr;
    }

    function tampilkanError(pesan) {
      if (!el.errorBox || !el.errorMessage) return;
      el.errorMessage.textContent = pesan;
      el.errorBox.hidden = false;
    }

    function sembunyikanError() {
      if (!el.errorBox || !el.errorMessage) return;
      el.errorMessage.textContent = "";
      el.errorBox.hidden = true;
    }

    function setLoading(aktif) {
      el.btnHitung.disabled = aktif;
      if (eqSymbol) eqSymbol.hidden = aktif;
      if (eqSpinner) eqSpinner.hidden = !aktif;
      if (el.loadingPod) el.loadingPod.hidden = !aktif;
      if (aktif && el.resultContent) el.resultContent.hidden = true;
    }

    function renderLangkah() {
      if (!el.stepsList || !hasilTerakhir) return;
      const daftar = Array.isArray(hasilTerakhir.langkah) ? hasilTerakhir.langkah : [];
      const total = daftar.length;
      const batas = modeBertahap ? Math.min(jumlahTampil, total) : total;

      el.stepsList.textContent = "";
      for (let i = 0; i < batas; i++) {
        const step = daftar[i];
        const li = document.createElement("li");
        li.className = "step-row";

        const badge = document.createElement("span");
        badge.className = "step-badge";
        badge.textContent = String(i + 1);

        const content = document.createElement("div");
        content.className = "step-content";

        const title = document.createElement("h4");
        title.className = "step-title";
        title.textContent = step.judul || `Langkah ${i + 1}`;

        const desc = document.createElement("p");
        desc.className = "step-desc";
        desc.textContent = step.penjelasan || "";

        const mathBox = document.createElement("div");
        mathBox.className = "step-math";
        renderLatex(mathBox, step.rumus_latex || "", true);

        content.appendChild(title);
        content.appendChild(desc);
        content.appendChild(mathBox);
        li.appendChild(badge);
        li.appendChild(content);
        el.stepsList.appendChild(li);
      }

      if (el.stepsCounter) el.stepsCounter.textContent = `${batas} / ${total} langkah`;
      if (el.btnStepMode) {
        el.btnStepMode.hidden = total <= 1;
        el.btnStepMode.textContent = modeBertahap ? "Tampilkan semua" : "Tampilkan satu per satu";
      }
      if (el.btnNextStep) el.btnNextStep.hidden = !modeBertahap || batas >= total;
    }

    function tampilkanHasil(data) {
      hasilTerakhir = data;
      modeBertahap = false;
      jumlahTampil = Array.isArray(data.langkah) ? data.langkah.length : 0;

      if (el.resultJenis) el.resultJenis.textContent = data.jenis || "Limit Kalkulus";
      renderLatex(el.resultSoal, data.soal_latex, true);
      renderLatex(el.resultAkhir, data.hasil_latex, true);
      if (el.resultTeks) el.resultTeks.textContent = data.hasil_teks || "-";

      renderLangkah();
      if (el.stepsPod) el.stepsPod.hidden = false;
      if (el.btnToggleSteps) {
        el.btnToggleSteps.textContent = "Hide steps";
        el.btnToggleSteps.setAttribute("aria-expanded", "true");
      }
      if (el.resultContent) el.resultContent.hidden = false;
    }

    function bacaRiwayat() {
      try {
        const d = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
        return Array.isArray(d) ? d : [];
      } catch (_e) {
        return [];
      }
    }

    function simpanRiwayat(item) {
      const list = bacaRiwayat().filter(
        (x) => !(x.ekspresi === item.ekspresi && x.titik === item.titik && x.variabel === item.variabel)
      );
      list.unshift(item);
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(list.slice(0, MAX_HISTORY)));
      } catch (_e) {
        // Abaikan jika penyimpanan diblokir
      }
      renderRiwayat();
    }

    function renderRiwayat() {
      if (!el.historyPod || !el.historyList) return;
      const list = bacaRiwayat();
      el.historyList.textContent = "";
      if (list.length === 0) {
        el.historyPod.hidden = true;
        return;
      }
      list.forEach((item) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "history-chip";
        btn.dataset.jenis = item.jenis;
        btn.dataset.ekspresi = item.ekspresi;
        btn.dataset.titik = item.titik;
        btn.dataset.variabel = item.variabel;
        btn.textContent = `lim ${item.variabel}→${formatTitikCantik(item.titik)}  ${item.ekspresi}`;
        el.historyList.appendChild(btn);
      });
      el.historyPod.hidden = false;
    }

    async function hitungLimit(scrollKeHasil = false) {
      sembunyikanError();
      const cur = getCurrentExpressionAndPoint();

      if (cur.fromNatural) {
        el.titik.value = cur.titik;
        const ada = Array.from(el.variabel.options).some((o) => o.value === cur.variabel);
        if (ada) el.variabel.value = cur.variabel;
        el.nlInput.value = cur.ekspresi;
      }

      const jenis = tentukanJenisLimit(cur.titik);
      el.jenis.value = jenis;

      if (!cur.ekspresi || cur.ekspresi === "(()/())" || cur.ekspresi === "(())") {
        tampilkanError("Isi ekspresi fungsi terlebih dahulu (atau klik salah satu contoh soal di bawah).");
        return;
      }
      if (!cur.titik) {
        tampilkanError("Nilai pendekatan limit belum diisi (contoh: 0, pi/4, oo, -oo).");
        el.titik.focus();
        return;
      }

      const payload = { jenis, ekspresi: cur.ekspresi, titik: cur.titik, variabel: cur.variabel };

      const modeApi = Boolean(String(window.LIMITSOLUTION_API_BASE || "").trim());
      setLoading(true);
      const loadingLabel = document.querySelector("#loading-pod span");
      if (loadingLabel) {
        loadingLabel.textContent =
          typeof window.limitSolutionSolve === "function"
            ? "Menghitung limit secara simbolik di browser…"
            : modeApi
              ? "Menghitung limit secara simbolik di server…"
              : "Menghitung secara simbolik dengan SymPy.";
      }
      try {
        let resp;
        let data = {};
        if (modeApi) {
          resp = await fetch(alamatApiSolve(), {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
          try {
            data = await resp.json();
          } catch (_e) {
            throw new Error("Respons server tidak valid.");
          }
        } else if (typeof window.limitSolutionSolve === "function") {
          data = await window.limitSolutionSolve(payload);
          resp = { ok: !!data && data.berhasil };
        } else {
          resp = await fetch("/api/solve", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
          try {
            data = await resp.json();
          } catch (_e) {
            throw new Error("Respons server tidak valid.");
          }
        }

        if (!resp.ok || !data.berhasil) {
          tampilkanError(data.error || "Terjadi kesalahan saat menghitung limit.");
          if (hasilTerakhir && el.resultContent) el.resultContent.hidden = false;
          return;
        }

        tampilkanHasil(data);
        simpanRiwayat(payload);
        if (scrollKeHasil && el.resultsArea) {
          el.resultsArea.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      } catch (_err) {
        tampilkanError(
          typeof window.limitSolutionSolve === "function"
            ? "Mesin matematika browser gagal dimuat. Periksa koneksi internet lalu muat ulang halaman."
            : modeApi
              ? "Server perhitungan tidak dapat dihubungi. Periksa koneksi internet lalu coba lagi."
              : "Tidak dapat terhubung ke server Flask. Pastikan 'python app.py' sedang berjalan di terminal."
        );
        if (hasilTerakhir && el.resultContent) el.resultContent.hidden = false;
      } finally {
        setLoading(false);
      }
    }

    function muatPreset(dataset) {
      const expr = dataset.ekspresi || "";
      const titik = dataset.titik || "0";
      const variabel = dataset.variabel || "x";

      pushUndo();
      el.titik.value = titik;
      const ada = Array.from(el.variabel.options).some((o) => o.value === variabel);
      if (ada) el.variabel.value = variabel;

      if (currentMode === "natural") {
        el.nlInput.value = expr;
      } else {
        rootNodes = parseTextToSeq(expr);
        renderEditor();
      }
      updatePreview();
      hitungLimit(true);
    }

    function resetKeAwal() {
      pushUndo();
      el.titik.value = "0";
      el.variabel.value = "x";
      el.nlInput.value = "";
      rootNodes = [{ id: uid("f"), type: "frac", num: mkSeq(""), den: mkSeq("") }];
      if (currentMode === "math") {
        renderEditor();
        if (slotOrder[0]) focusSlot(slotOrder[0]);
      } else {
        el.nlInput.focus();
      }
      sembunyikanError();
      updatePreview();
    }

    el.form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      hitungLimit(false);
    });

    el.modeNatural.addEventListener("click", () => switchMode("natural"));
    el.modeMath.addEventListener("click", () => switchMode("math"));

    el.paletteTabs.addEventListener("click", (ev) => {
      const btn = ev.target.closest(".wa-ptab");
      if (!btn) return;
      renderPaletteButtons(btn.dataset.tab || "utama");
    });

    el.titik.addEventListener("input", updatePreview);
    el.variabel.addEventListener("change", updatePreview);
    el.nlInput.addEventListener("input", updatePreview);
    el.nlInput.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter") {
        ev.preventDefault();
        hitungLimit(false);
      }
    });

    el.btnClear.addEventListener("click", resetKeAwal);
    el.btnUndo.addEventListener("click", doUndo);

    el.brandReset.addEventListener("click", (ev) => {
      ev.preventDefault();
      hasilTerakhir = null;
      if (el.resultContent) el.resultContent.hidden = true;
      resetKeAwal();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    el.mathStage.addEventListener("click", (ev) => {
      if (ev.target === el.mathStage && slotOrder.length > 0) {
        focusSlot(slotOrder[slotOrder.length - 1]);
      }
    });

    document.addEventListener("click", (ev) => {
      const target = ev.target;
      if (!(target instanceof Element)) return;
      const preset = target.closest(".example-row, .suggestion-chip, .history-chip");
      if (preset) muatPreset(preset.dataset);
    });

    if (el.btnDismissError) el.btnDismissError.addEventListener("click", sembunyikanError);
    if (el.btnOpenHelp && el.helpPanel) {
      el.btnOpenHelp.addEventListener("click", () => {
        el.helpPanel.hidden = !el.helpPanel.hidden;
      });
    }
    if (el.btnCloseHelp && el.helpPanel) {
      el.btnCloseHelp.addEventListener("click", () => {
        el.helpPanel.hidden = true;
      });
    }

    if (el.btnTogglePlain && el.plainTextBox) {
      el.btnTogglePlain.addEventListener("click", () => {
        const buka = el.plainTextBox.hidden;
        el.plainTextBox.hidden = !buka;
        el.btnTogglePlain.classList.toggle("is-active", buka);
      });
    }

    if (el.btnToggleSteps && el.stepsPod) {
      el.btnToggleSteps.addEventListener("click", () => {
        const hiddenNow = el.stepsPod.hidden;
        el.stepsPod.hidden = !hiddenNow;
        el.btnToggleSteps.textContent = hiddenNow ? "Hide steps" : "Step-by-step solution";
        el.btnToggleSteps.setAttribute("aria-expanded", String(hiddenNow));
      });
    }

    if (el.btnStepMode) {
      el.btnStepMode.addEventListener("click", () => {
        if (!hasilTerakhir) return;
        modeBertahap = !modeBertahap;
        jumlahTampil = modeBertahap ? 1 : hasilTerakhir.langkah.length;
        renderLangkah();
      });
    }

    if (el.btnNextStep) {
      el.btnNextStep.addEventListener("click", () => {
        if (!hasilTerakhir) return;
        jumlahTampil = Math.min(jumlahTampil + 1, hasilTerakhir.langkah.length);
        renderLangkah();
      });
    }

    if (el.btnSalinLatex) {
      el.btnSalinLatex.addEventListener("click", async () => {
        if (!hasilTerakhir) return;
        const teks = `${hasilTerakhir.soal_latex} = ${hasilTerakhir.hasil_latex}`;
        const label = el.btnSalinLatex.textContent;
        try {
          if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(teks);
          } else {
            const ta = document.createElement("textarea");
            ta.value = teks;
            ta.style.position = "fixed";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
          }
          el.btnSalinLatex.textContent = "Copied!";
        } catch (_e) {
          el.btnSalinLatex.textContent = "Gagal salin";
        }
        window.setTimeout(() => {
          el.btnSalinLatex.textContent = label;
        }, 1800);
      });
    }

    if (el.btnClearHistory) {
      el.btnClearHistory.addEventListener("click", () => {
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch (_e) {
          // Abaikan
        }
        renderRiwayat();
      });
    }

    window.addEventListener("load", () => {
      if (hasilTerakhir) {
        renderLatex(el.resultSoal, hasilTerakhir.soal_latex, true);
        renderLatex(el.resultAkhir, hasilTerakhir.hasil_latex, true);
        renderLangkah();
      }
    });

    // Tampilan awal: pecahan kosong [biru] / [kuning] seperti tangkapan layar
    rootNodes = [{ id: uid("f"), type: "frac", num: mkSeq(""), den: mkSeq("") }];
    renderPaletteButtons("utama");
    renderEditor();
    if (slotOrder[0]) setActiveSlotVisual(slotOrder[0]);
    updatePreview();
    renderRiwayat();

    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        const swUrl = window.LIMITSOLUTION_STATIC ? "sw.js" : "/sw.js";
        navigator.serviceWorker.register(swUrl).catch(() => {});
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
