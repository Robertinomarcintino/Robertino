# -*- coding: utf-8 -*-
"""Paste-ready copies of the held indicators (and of our four probe scripts) for the MANUAL platform route: the owner pastes a copy into the chart's script editor and uses the chart's
"Export chart data" function. Writes ONLY into the private folder (default <private>/manual/).

    python -m research.p3_videoset_d.manual_copy [--out DIR] [--only a,b] [--no-notes]

Per indicator `<short>`: file `<short>.txt` = the source text byte for byte, then appended plot lines
  * one plot per META output key (mapping in `<private>/instrumented/<short>.plots.txt`; events as `(expr) ? 1 : 0`), title `<short>__<key>`;
  * `plot(volume, title="<short>__v")` and (not for sources without a version line) `plot(bar_index, title="<short>__bar_index")`;
  * no plots of time / open / high / low / close (the export carries them).
 Keys whose mapping is a constant empty value (`float(na)` or `false`) are left out and recorded as "not exposed" (DOCUMENTED_NOT_EXPOSED below; the build refuses a mismatch).
 A source without a version line runs as version 1: no `bar_index`, and the plainest call form `plot(<expr>, title="..")`, checked against the way the source itself calls `plot`.
Probe copies: `probe_1.txt`, `probe_2.txt`, `probe_3.txt`, `probe_ha.txt`, generated from probe_spec / gen_probes, every plot title prefixed `p1__`, `p2__`, `p3__`, `pha__`.
`NOTES_FOR_LEAD.md` (private): per copy the plot counts, keys not exposed and the appended lines that might not compile, most risky first (a text heuristic, no compiler is available here).
Third-party text is never written inside the repository: this module contains none, its outputs go to the private folder only.
"""
from __future__ import annotations

import argparse
import importlib
import re
import sys
from pathlib import Path

from . import gen_probes
from . import harness as H
from . import instrument as I

MANUAL_DIR = H.PRIVATE_DIR / "manual"
REPO_ROOT = I.REPO_ROOT
PKG_DIR = Path(__file__).resolve().parent
MAX_PLOTS = 64
SHORTS = ["supertrend", "alphatrend", "chandelier", "cm_ultima", "cm_slingshot", "ott", "hull_suite", "nw_rqk", "zlma_levels", "pro_scalper", "pattern_scan", "ai_neural_trend", "ai_st_knn",
          "sr_logreg", "ml_nn_engine", "ict_turtle", "ict_unicorn", "ut_bot", "tma_overlay", "ml_adaptive_st", "pivot_st"]
PROBE_PREFIX = {1: "p1", 2: "p2", 3: "p3", 4: "pha"}
PROBE_FILE = {1: "probe_1.txt", 2: "probe_2.txt", 3: "probe_3.txt", 4: "probe_ha.txt"}
# keys that are NOT exposed (mapping = constant empty value); the build checks that exactly these are detected.
DOCUMENTED_NOT_EXPOSED = {
    "sr_logreg": ["res_score_all", "sup_score_all", "sup_near", "sup_far", "res_near", "res_far", "sup_open_n", "res_open_n"],
    "ict_unicorn": ["bb_bull_new", "bb_bear_new"],
}
CONSTANT_EMPTY = {"float(na)": "mapping is a constant empty value: the number lives in a local scope (loop / function) of the source and cannot be plotted from outside; the column would be empty",
                  "false": "mapping is the constant false: the condition is list-wide inside the source and cannot be plotted from outside; the column would be all zero"}
VERSION_RE = re.compile(r"^\s*//\s*@version\s*=\s*(\d+)", re.M)
NAME_RE = re.compile(r"^\w+$")


def check_out_dir(out_dir: Path, _allow_any_dir: bool = False) -> Path:
    out_dir = Path(out_dir)
    r = out_dir.resolve()
    if r == REPO_ROOT or REPO_ROOT in r.parents:
        raise ValueError("refusing to write third-party text inside the repository (%s)" % r)
    if not _allow_any_dir and r != MANUAL_DIR.resolve():
        raise ValueError("output goes only to %s" % MANUAL_DIR)
    return out_dir


# ------------------------------------------------------------------------------------------------------------------------------------------------------ plot counting
_CONS = re.compile(r"(?<![\w.])(plotcandle|plotbar|plotshape|plotchar|plotarrow|plot|bgcolor|barcolor|fill|alertcondition)\s*\(")
_CONS_W = {"plotcandle": 7, "plotbar": 7}


def conservative_plot_count(src: str) -> int:
    """Pessimistic estimate of the platform's plot count of the source's own text (plot-like calls, bgcolor / barcolor / fill / alertcondition as 1 each, candle / bar as 7). Approximate."""
    n = 0
    for line in src.splitlines():
        code = line.split("//", 1)[0]
        for m in _CONS.finditer(code):
            n += _CONS_W.get(m.group(1), 1)
    return n


def pine_version(src: str) -> int:
    m = VERSION_RE.search(src)
    return int(m.group(1)) if m else 1


# ------------------------------------------------------------------------------------------------------------------------------------------------------ build one copy
def load_inputs(short: str):
    mod = importlib.import_module("research.p3_videoset_d.ind_" + short)
    plots = I.parse_plots((H.INSTRUMENTED_DIR / ("%s.plots.txt" % short)).read_text(encoding="utf-8"))
    return mod.META, plots


def detect_not_exposed(meta: dict, plots: dict) -> dict:
    return {k: CONSTANT_EMPTY[plots[k].strip()] for k in meta["outputs"] if plots[k].strip() in CONSTANT_EMPTY}


def build_copy(short: str, meta: dict | None = None, plots: dict | None = None) -> dict:
    """Returns a dict: text, version, exposed (list of (key, kind, expr, appended line)), not_exposed {key: reason}, counts. Raises on any inconsistency."""
    if meta is None or plots is None:
        meta, plots = load_inputs(short)
    H.verify_source(meta)
    raw = Path(meta["source_file"]).read_bytes()
    src = raw.decode("utf-8")
    ver = pine_version(src)
    if ver != int(meta["pine_version"]):
        raise ValueError("%s: version line says %d, META says %s" % (short, ver, meta["pine_version"]))
    keys = list(meta["outputs"])
    miss = [k for k in keys if k not in plots]
    extra = [k for k in plots if k not in meta["outputs"]]
    if miss or extra:
        raise ValueError("%s: plots file and META outputs differ: missing %s, surplus %s" % (short, miss, extra))
    ne = detect_not_exposed(meta, plots)
    if sorted(ne) != sorted(DOCUMENTED_NOT_EXPOSED.get(short, [])):
        raise ValueError("%s: constant-empty mappings %s differ from the documented list %s" % (short, sorted(ne), DOCUMENTED_NOT_EXPOSED.get(short, [])))
    for k in keys:
        if not NAME_RE.match(k):
            raise ValueError("%s: key %r is not a plain word" % (short, k))
    if ver == 1:
        # follow the source's own call style: the source must itself call plot with a named title argument
        own = [l.split("//", 1)[0] for l in src.splitlines()]
        if not any(re.search(r"(?<![\w.])plot\s*\(.*\btitle\s*=", l) for l in own):
            raise ValueError("%s: the version-1 source does not call plot with `title=`; call style unknown, refusing to guess" % short)
    eol = "\r\n" if "\r\n" in src else "\n"
    tail = ["", "// appended output plots for the rebuild check; everything above is the source text unchanged"]
    exposed = []
    for k in keys:
        if k in ne:
            continue
        e, kind = plots[k].strip(), meta["outputs"][k]["kind"]
        x = "(%s) ? 1 : 0" % e if kind == "event" else e
        line = 'plot(%s, title="%s__%s")' % (x, short, k)
        tail.append(line)
        exposed.append((k, kind, e, line))
    tail.append('plot(volume, title="%s__v")' % short)
    if ver >= 2:
        tail.append('plot(bar_index, title="%s__bar_index")' % short)
    n_app = len(tail) - 2
    n_src = I.existing_plot_calls(src)
    total = n_src + n_app
    if total > MAX_PLOTS:
        raise ValueError("%s: %d plot calls in total (source %d + appended %d), limit %d" % (short, total, n_src, n_app, MAX_PLOTS))
    text = src + ("" if src.endswith(("\n", "\r")) else eol) + eol.join(tail) + eol
    if not text.encode("utf-8").startswith(raw):
        raise AssertionError("%s: source prefix changed" % short)
    titles = re.findall(r'title="([^"]*)"\)\s*$', "\n".join(tail[2:]), re.M)
    if len(titles) != n_app or any(not t.startswith(short + "__") for t in titles) or len(set(titles)) != len(titles):
        raise AssertionError("%s: appended titles wrong" % short)
    return {"short": short, "version": ver, "text": text, "exposed": exposed, "not_exposed": ne, "n_source_plots": n_src, "n_appended": n_app, "n_total": total,
            "n_conservative": conservative_plot_count(src) + n_app, "keys": keys, "titles": titles, "source_len": len(raw), "meta": meta, "plots": plots, "src": src}


# ------------------------------------------------------------------------------------------------------------------------------------------------------ probe copies
def probe_copy(no: int) -> str:
    """The probe script `no` (1, 2, 3 or 4 = ha) with every plot title prefixed (generated; the repository's probe files are not touched)."""
    pre = PROBE_PREFIX[no]
    base = gen_probes.render(no)
    out, n = [], 0
    for line in base.split("\n"):
        if line.startswith("plot("):
            line, k = re.subn(r'title = "(\w+)"\)$', lambda m: 'title = "%s__%s")' % (pre, m.group(1)), line)
            if k != 1:
                raise ValueError("probe %d: plot line without a recognised title: %r" % (no, line[:60]))
            n += 1
        out.append(line)
    if n > MAX_PLOTS:
        raise ValueError("probe %d has %d plots" % (no, n))
    return "\n".join(out)


# ------------------------------------------------------------------------------------------------------------------------------------------------------ risk heuristic (for the notes)
NAMESPACES = {"math", "ta", "array", "str", "color", "request", "syminfo", "timeframe", "barstate", "input", "strategy", "matrix", "map", "chart", "session", "ticker", "log", "runtime",
              "label", "line", "box", "table", "polyline", "linefill", "location", "shape", "size", "display", "extend", "format", "currency", "dayofweek", "position", "scale", "text", "alert"}
BUILTIN_VARS = {"open", "high", "low", "close", "volume", "time", "time_close", "bar_index", "last_bar_index", "hl2", "hlc3", "ohlc4", "hlcc4", "na", "true", "false", "timenow", "n"}
CALLS_ALWAYS = {"na", "nz", "float", "int", "bool", "string", "not"}
V4_ONLY_CALLS = {"abs", "round", "sqrt", "max", "min", "avg", "sum", "ema", "sma", "rma", "wma", "vwma", "hma", "atr", "rsi", "mfi", "cross", "crossover", "crossunder", "change", "highest", "lowest",
                 "stdev", "linreg", "barssince", "iff", "security", "cum", "pivothigh", "pivotlow", "tr"}
KEYWORDS = {"if", "for", "while", "switch", "else", "type", "method", "import", "export", "indicator", "strategy", "library", "study", "var", "varip", "and", "or", "not", "to", "by", "in", "int",
            "float", "bool", "string", "color"}
DECL = re.compile(r"^(?:(?:var|varip)\s+)?(?:(?:const|simple|series|input)\s+)?(?:[A-Za-z_][\w.]*(?:<[^>]*>)?(?:\[\])?\s+)?([A-Za-z_]\w*)\s*(?::=|=)(?!=)\s*(.*)$")
TUPLE = re.compile(r"^\[([^\]]+)\]\s*=")
FUNCDEF = re.compile(r"^(?:export\s+)?(?:method\s+)?([A-Za-z_]\w*)\s*\(([^)]*)\)\s*=>")
IDENT = re.compile(r"(?<![\w.#])[A-Za-z_]\w*")


def _mask(e: str) -> str:
    """Expression with string literals and everything inside brackets blanked (to see top-level operators)."""
    out, depth, q = [], 0, None
    for ch in e:
        if q:
            out.append("_")
            if ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
            out.append("_")
        elif ch in "([":
            out.append(ch if depth == 0 else "_")
            depth += 1
        elif ch in ")]":
            depth -= 1
            out.append(ch if depth == 0 else "_")
        else:
            out.append("_" if depth > 0 else ch)
    return "".join(out)


def scan_decls(src: str) -> dict:
    """Own text scan of the source's declarations (heuristic). Returns {'glob': {name: rhs}, 'local': set, 'funcs': {name: body_text}}."""
    glob, local, funcs = {}, set(), {}
    lines = src.splitlines()
    for i, raw in enumerate(lines):
        line = raw.split("//", 1)[0].rstrip()
        if not line.strip():
            continue
        top = not line[0].isspace()
        s = line.strip()
        if top:
            m = FUNCDEF.match(s)
            if m:
                body = [s.split("=>", 1)[1]]
                j = i + 1
                while j < len(lines) and (not lines[j].strip() or lines[j][0].isspace()):
                    body.append(lines[j].split("//", 1)[0])
                    j += 1
                funcs[m.group(1)] = "\n".join(body)
                continue
            mt = TUPLE.match(s)
            if mt:
                for nm in mt.group(1).split(","):
                    glob.setdefault(nm.strip(), "")
                continue
        first = s.split(None, 1)[0] if s.split() else ""
        if first in ("if", "for", "while", "switch", "else", "type", "import", "export", "indicator", "strategy", "library", "study"):
            if first == "for" and not top:
                m2 = re.match(r"for\s+(\w+)\s*=", s)
                if m2:
                    local.add(m2.group(1))
            continue
        m = DECL.match(s)
        if m and m.group(1) not in KEYWORDS:
            extra = re.findall(r",\s*(?:[A-Za-z_][\w.]*\s+)?([A-Za-z_]\w*)\s*(?::=|=)(?!=)", _mask(s))        # `float a = 0, float b = 0` declares both
            for nm in [m.group(1)] + extra:
                if top:
                    glob.setdefault(nm, m.group(2) if nm == m.group(1) else "")
                else:
                    local.add(nm)
    return {"glob": glob, "local": local - set(glob), "funcs": funcs}


def guess_type(expr: str, decls: dict, depth: int = 0) -> str:
    """'bool' / 'num' / 'unknown' by a text heuristic."""
    e = expr.strip()
    while e.startswith("(") and e.endswith(")") and _mask(e) == "(" + "_" * (len(e) - 2) + ")":
        e = e[1:-1].strip()
    m = _mask(e)
    q = m.find("?")
    if q >= 0:
        cnt, split = 0, -1
        for i in range(q + 1, len(m)):
            if m[i] == "?":
                cnt += 1
            elif m[i] == ":":
                if cnt == 0:
                    split = i
                    break
                cnt -= 1
        if split < 0:
            return "unknown"
        a, b = guess_type(e[q + 1:split], decls, depth + 1), guess_type(e[split + 1:], decls, depth + 1)
        return "bool" if "bool" in (a, b) else ("num" if "num" in (a, b) else "unknown")
    if re.search(r"(?<![<>=!:])(==|!=|<=|>=|<|>)(?![=>])", m) or re.search(r"\b(and|or)\b", m) or m.startswith("not ") or e in ("true", "false"):
        return "bool"
    if re.fullmatch(r"(?:ta\.)?(?:cross|crossover|crossunder)\(.*\)", e) and m.endswith(")") and m.count("(") == 1:
        return "bool"
    if re.fullmatch(r"na\(.*\)", e):
        return "bool"
    if re.fullmatch(r"[-+]?[\d.]+(?:[eE][-+]?\d+)?", e):
        return "num"
    if re.fullmatch(r"[A-Za-z_]\w*", e):
        rhs = decls["glob"].get(e)
        if rhs and depth < 4:
            return guess_type(rhs, decls, depth + 1)
        return "unknown"
    if re.match(r"(?:math|ta)\.\w+\(", e) or re.match(r"(?:nz|float|int)\(", e):
        return "num"
    return "unknown"


def analyse_line(short: str, key: str, kind: str, expr: str, version: int, decls: dict) -> list:
    """Returns [(score 0..100, reason)] for one appended expression; empty = nothing suspicious found."""
    r = []
    e = expr
    bare = re.sub(r'"[^"]*"', '""', e)
    # object members / methods
    chains = [m for m in re.finditer(r"(?<![\w.#])([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*(?:\([^()]*\))?)+)", bare) if m.group(1) not in NAMESPACES]
    if chains:
        deep = any(m.group(2).count(".") >= 2 for m in chains)
        r.append((95 if deep else 90, "reads %s of an object / list inside `plot` (member or method access on a variable, e.g. `%s`): the platform may refuse object access in a plot expression"
                  % ("nested fields" if deep else "a field or method", "<var>" + chains[0].group(2)[:24])))
    # names
    ns_used = set(re.findall(r"(?<![\w.#])(ta|math|array|str|request|color|input)\.", bare))
    if version <= 4 and ns_used & {"ta", "math", "array", "str", "request"}:
        r.append((88, "uses namespaced built-ins (%s.) in a version-%d script: those exist only from version 5" % ("., ".join(sorted(ns_used & {"ta", "math", "array", "str", "request"})), version)))
    seen = set()
    for m in IDENT.finditer(bare):
        nm = m.group(0)
        after = bare[m.end():].lstrip()[:1]
        if nm in seen or nm in KEYWORDS or nm in NAMESPACES and after == ".":
            continue
        seen.add(nm)
        if after == "(":
            if nm in decls["funcs"]:
                body = decls["funcs"][nm]
                mem = re.search(r"\b(ta\.|nz\(|barssince|crossover|crossunder|ema\(|sma\(|rma\()|\bvar\b|\[\d", body)
                r.append((70 if mem else 50, "calls the source's own function `%s(..)` inside `plot`%s" % (nm, " (its body uses built-ins with memory / history: the value can depend on how often the function is called)" if mem else " (series history of a function is kept per call site)")))
            elif nm in V4_ONLY_CALLS and version >= 5:
                r.append((88, "calls `%s(` without a namespace in a version-%d script (needs `ta.` / `math.` there)" % (nm, version)))
            continue
        if nm in BUILTIN_VARS or nm in decls["glob"] or nm in CALLS_ALWAYS or nm in decls["funcs"]:
            if nm == "tr" and version >= 5 and nm not in decls["glob"]:
                r.append((88, "uses the bare variable `tr` in a version-%d script (`ta.tr` there)" % version))
            continue
        if after == "." and nm in NAMESPACES:
            continue
        if nm in decls["local"]:
            r.append((85, "uses `%s`, which the text scan finds only inside an indented block / function (local scope), not at the top level" % nm))
        elif re.fullmatch(r"[a-z]{1,2}", nm) is None:
            r.append((45, "uses `%s`, not found as a top-level declaration by the text scan (may be a built-in the scan does not know, a function parameter, or a typo in the mapping)" % nm))
    # types
    t = guess_type(e, decls)
    if kind != "event" and t == "bool":
        r.append((75, "kind %s but the expression looks like a bool series; `plot` needs a number (version 5/6 do not convert bool)" % kind))
    if kind == "event" and version >= 6 and t == "num":
        r.append((65, "event wrapped as `(expr) ? 1 : 0`, but the expression looks numeric; version 6 does not convert a number to a condition"))
    if kind == "event" and version == 5 and t == "num":
        r.append((35, "event wrapped as `(expr) ? 1 : 0` with a numeric-looking expression (version 5 converts it, with a warning)"))
    # ta in conditional positions
    if re.search(r"\bta\.\w+\(", bare) and re.search(r"\?|\band\b|\bor\b", bare):
        r.append((40, "built-in with memory (`ta.`) inside a conditional branch / short-circuit part: allowed, but the platform warns and the value can differ from a call on every bar"))
    if len(e) > 600:
        r.append((55, "very long expression (%d characters), repeated sub-expressions: compile-size / compile-time limit possible" % len(e)))
    if version == 1:
        r.append((50 if (kind == "event" or "?" in e) else 30, "version-1 script: conditional operator %s; the source itself uses the same form in its own plot lines" % ("`? :` in the appended line" if (kind == "event" or "?" in e) else "not used; plain expression")))
    return sorted(r, key=lambda x: -x[0])


def risk_report(c: dict) -> list:
    """List of dicts {score, short, key, reason, line} for one built copy, from the heuristic. Includes copy-level items."""
    decls = scan_decls(c["src"])
    out = []
    for k, kind, e, line in c["exposed"]:
        for sc, why in analyse_line(c["short"], k, kind, e, c["version"], decls):
            out.append({"score": sc, "short": c["short"], "key": k, "reason": why, "line": line})
    if c["n_conservative"] > MAX_PLOTS:
        out.append({"score": 70, "short": c["short"], "key": "(whole copy)", "line": "", "reason": "pessimistic plot count %d exceeds 64 (the source's own `bgcolor` / `barcolor` / `fill` / candle calls may count against the limit)" % c["n_conservative"]})
    elif c["n_total"] > 56:
        out.append({"score": 35, "short": c["short"], "key": "(whole copy)", "line": "", "reason": "plot count %d is close to the limit of 64 (counted from text)" % c["n_total"]})
    if c["version"] == 1:
        out.append({"score": 60, "short": c["short"], "key": "(whole copy)", "line": "", "reason": "source has no version line (runs as version 1): the appended `plot(<expr>, title=\"..\")` lines follow the source's own call style, but nothing here proves version 1 accepts the appended comment line, the `volume` plot or the plot title with a double underscore"})
    return out


def earlier_notes(short: str) -> list:
    p = PKG_DIR / "open_points" / ("%s.md" % short)
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if re.search(r"output-only copy|plot count|plot limit|platform limit|not yet tried", l, re.I)]


def grouped(risks: list) -> list:
    """Merge items of one copy with the same score and the same kind of reason into one entry listing the keys."""
    g = {}
    for d in risks:
        k = (d["short"], d["score"], d["reason"][:55])
        if k not in g:
            g[k] = {"score": d["score"], "short": d["short"], "keys": [], "reason": d["reason"], "line": d["line"]}
        g[k]["keys"].append(d["key"])
    return sorted(g.values(), key=lambda x: (-x["score"], x["short"]))


def render_notes(copies: list) -> str:
    allr = []
    per = {}
    for c in copies:
        per[c["short"]] = risk_report(c)
        allr.extend(per[c["short"]])
    L = ["# Notes for the lead: manual copies (private; names source details)", "",
         "Generated by `manual_copy.py`. Nothing here was compiled: the risk list is a text heuristic (scores 0..100, higher = more likely not to compile or to plot something else than intended).", "",
         "Reminders: the chart allows at most 5 indicators; every plot title is `<short>__<key>` so several copies on one chart give unique column names; the export carries time / open / high / low / close itself;",
         "the sources' own plots appear in the export under their own titles (untouched columns). Copies of the two sources without a version line carry no `bar_index` column.",
         "Keys that several lines share one reason for are listed together; one example appended line is shown.", "",
         "## Risk list, most risky first (score >= 40)", ""]
    n = 0
    for d in grouped(allr):
        if d["score"] < 40:
            continue
        n += 1
        L.append("%d. [%d] **%s** (%d key%s: %s): %s" % (n, d["score"], d["short"], len(d["keys"]), "" if len(d["keys"]) == 1 else "s", ", ".join(d["keys"]), d["reason"]))
        if d["line"]:
            L.append("   example: `%s`" % (d["line"] if len(d["line"]) <= 300 else d["line"][:300] + " ..."))
    L += ["", "## Per copy (most risky copy first)", ""]
    order = sorted(copies, key=lambda c: -max([d["score"] for d in per[c["short"]]] or [0]))
    for c in order:
        L.append("### %s (%s; version %s)" % (c["short"], c["meta"]["name"], c["version"]))
        L.append("- file `%s.txt`; plot calls: source %d + appended %d = %d (limit 64); pessimistic count %d" % (c["short"], c["n_source_plots"], c["n_appended"], c["n_total"], c["n_conservative"]))
        L.append("- keys exposed: %d of %d" % (len(c["exposed"]), len(c["keys"])))
        if c["not_exposed"]:
            L.append("- NOT exposed (%d): %s" % (len(c["not_exposed"]), ", ".join("`%s`" % k for k in c["not_exposed"])))
            for why in sorted(set(c["not_exposed"].values())):
                L.append("  - reason: " + why)
        else:
            L.append("- not exposed: none")
        for d in grouped(per[c["short"]]):
            L.append("- risk [%d] %s: %s" % (d["score"], ", ".join("`%s`" % k for k in d["keys"]), d["reason"]))
        for l in earlier_notes(c["short"]):
            L.append("- earlier builder's note: " + l)
        L.append("")
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------------------------------ write everything
def write_all(out_dir: Path | None = None, only: list | None = None, notes: bool = True, _allow_any_dir: bool = False, verbose: bool = True) -> dict:
    out_dir = check_out_dir(Path(out_dir) if out_dir is not None else MANUAL_DIR, _allow_any_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    copies = []
    for short in (only or SHORTS):
        c = build_copy(short)
        (out_dir / ("%s.txt" % short)).write_bytes(c["text"].encode("utf-8"))
        copies.append(c)
        if verbose:
            print("%-16s version %d  plot calls: source %2d + appended %2d = %2d (limit 64, pessimistic %d)  keys exposed %d/%d%s" % (
                short, c["version"], c["n_source_plots"], c["n_appended"], c["n_total"], c["n_conservative"], len(c["exposed"]), len(c["keys"]),
                "  not exposed: " + ",".join(c["not_exposed"]) if c["not_exposed"] else ""))
    probes = {}
    if only is None:
        for no in PROBE_PREFIX:
            txt = probe_copy(no)
            (out_dir / PROBE_FILE[no]).write_bytes(txt.encode("utf-8"))
            probes[no] = txt.count("\nplot(")
            if verbose:
                print("%-16s %d plots, titles prefixed %s__" % (PROBE_FILE[no], probes[no], PROBE_PREFIX[no]))
    if notes and only is None:
        (out_dir / "NOTES_FOR_LEAD.md").write_text(render_notes(copies), encoding="utf-8")
    return {"copies": copies, "probes": probes, "out_dir": out_dir}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", help="output folder (default: the private manual folder; folders inside the repository are refused)")
    ap.add_argument("--only", help="comma separated shorts (no probes, no notes)")
    ap.add_argument("--no-notes", action="store_true")
    a = ap.parse_args(argv)
    write_all(a.out, a.only.split(",") if a.only else None, not a.no_notes, _allow_any_dir=a.out is not None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
