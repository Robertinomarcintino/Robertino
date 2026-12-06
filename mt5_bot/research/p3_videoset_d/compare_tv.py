# -*- coding: utf-8 -*-
"""Candle-by-candle comparison of a rebuild (module `ind_<short>`) with the platform output of the original (output-only copy).

    python -m research.p3_videoset_d.compare_tv <module> <platform.json> [--history bars.json] [--params '{"len": 10}'] [--rtol 1e-9] [--atol 1e-9] [--skip-first N] [--strict]

 <module>        dotted name (`research.p3_videoset_d.ind_supertrend` or just `ind_supertrend`) or a path to a .py file; it must expose META and compute(bars, **params).
 <platform.json> the platform tool's plot output (rows or columns, see tv_io.py). Plot titles are META output keys, plus `bar_index`, `time`, `o`, `h`, `l`, `c`, `v`.
 --history       optional deeper bar history (rows [{t,o,h,l,c,v}] or columns) put in front of the platform window so that the rebuild can warm up. Bars of the history that fall inside the platform
                 window are NOT used (the platform's own o,h,l,c,v are); their o,h,l,c are compared with the platform's and a difference is reported as a DATA mismatch (exit code 2).
 kinds           line / value / zone: float, tolerance |a-b| <= atol + rtol*|b|, NaN equals NaN; side / event: exact (as numbers; NaN equals NaN only).
 --skip-first N  leave out the first N platform bars from the count (start-up window), listed in the header; default 0 - nothing is skipped silently.
 --strict        a META output key missing from the platform output counts as a failure (default: listed as "absent", not a failure).
Exit code: 0 all compared keys equal; 1 at least one mismatch (or absent key with --strict); 2 data mismatch between history and platform bars (and no value mismatch).
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import tv_io

EXACT_KINDS = ("side", "event")


def load_module(spec: str):
    p = Path(spec)
    if spec.endswith(".py") or p.exists():
        name = "_cmp_" + p.stem
        sp = importlib.util.spec_from_file_location(name, str(p))
        mod = importlib.util.module_from_spec(sp)
        sys.modules[name] = mod
        sp.loader.exec_module(mod)
        return mod
    try:
        return importlib.import_module(spec)
    except ModuleNotFoundError:
        return importlib.import_module("research.p3_videoset_d." + spec)


def fmt_time(t) -> str:
    return datetime.fromtimestamp(int(t), tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def compare_series(tv, py, kind: str = "line", rtol: float = 1e-9, atol: float = 1e-9) -> dict:
    """Compare two equally long arrays. Returns n, n_diff, max_abs (over bars where both are finite), first (index of the first differing bar or -1), diff (bool mask)."""
    tv = np.asarray(tv, dtype=np.float64)
    py = np.asarray(py, dtype=np.float64)
    if tv.shape != py.shape:
        raise ValueError("length mismatch %s vs %s" % (tv.shape, py.shape))
    if kind in EXACT_KINDS:
        same = (tv == py) | (np.isnan(tv) & np.isnan(py))
    else:
        same = np.isclose(py, tv, rtol=rtol, atol=atol, equal_nan=True)
    diff = ~same
    both = np.isfinite(tv) & np.isfinite(py)
    max_abs = float(np.max(np.abs(tv[both] - py[both]))) if both.any() else 0.0
    first = int(np.argmax(diff)) if diff.any() else -1
    return {"n": int(len(tv)), "n_diff": int(diff.sum()), "max_abs": max_abs, "first": first, "diff": diff}


def build_bars(platform: tv_io.PlatformData, history: dict | None):
    """Platform window plus (optional) older history. Returns bars dict, number of history bars put in front, data-mismatch description list."""
    need = ("o", "h", "l", "c")
    missing = [k for k in need if k not in platform.plots]
    if missing:
        raise ValueError("platform output lacks the bar plots %s (output-only copy must plot o,h,l,c,v)" % missing)
    t = platform.t
    n = len(t)
    cur = {"t": t, **{k: platform.plots[k] for k in need}, "v": platform.plots.get("v", np.full(n, np.nan))}
    issues = []
    if "time" in platform.plots:
        tm = platform.plots["time"]
        ok = np.isfinite(tm)
        if ok.any() and not np.all(np.floor(tm[ok] / 1000.0) == t[ok]):
            issues.append("plotted `time` differs from the row times on %d bars" % int((np.floor(tm[ok] / 1000.0) != t[ok]).sum()))
    if history is None:
        return cur, 0, issues
    hist_t = history["t"]
    pre = hist_t < t[0]
    inside = {int(x): i for i, x in enumerate(t)}
    nd = 0
    first = None
    for j in np.nonzero(~pre)[0]:
        i = inside.get(int(hist_t[j]))
        if i is None:
            continue
        for k in need:
            if not np.isclose(history[k][j], cur[k][i], rtol=1e-9, atol=1e-9):
                nd += 1
                first = first or (int(hist_t[j]), k, float(history[k][j]), float(cur[k][i]))
                break
    if nd:
        issues.append("DATA: %d history bars inside the platform window differ in o/h/l/c; first at %s (%s: history %r, platform %r)" % (nd, fmt_time(first[0]), first[1], first[2], first[3]))
    npre = int(pre.sum())
    bars = {k: np.concatenate([history[k][pre], cur[k]]) for k in ("t",) + need}
    bars["v"] = np.concatenate([history["v"][pre], cur["v"]])
    bars["t"] = bars["t"].astype(np.int64)
    return bars, npre, issues


def compare(mod, platform: tv_io.PlatformData, history: dict | None = None, params: dict | None = None, rtol: float = 1e-9, atol: float = 1e-9, skip_first: int = 0, strict: bool = False) -> dict:
    meta = mod.META
    bars, npre, issues = build_bars(platform, history)
    out = mod.compute(bars, **(params or {}))
    rows = []
    for key, spec in meta["outputs"].items():
        kind = spec.get("kind", "line")
        if key not in platform.plots:
            rows.append({"key": key, "kind": kind, "status": "absent"})
            continue
        if key not in out:
            rows.append({"key": key, "kind": kind, "status": "not computed by the module"})
            continue
        py = np.asarray(out[key], dtype=np.float64)[npre:]
        tv = platform.plots[key]
        if len(py) != len(tv):
            raise ValueError("output %r has %d values for %d platform bars" % (key, len(py), len(tv)))
        r = compare_series(tv[skip_first:], py[skip_first:], kind, rtol, atol)
        i = r["first"] + skip_first if r["first"] >= 0 else -1
        rows.append({"key": key, "kind": kind, "status": "ok" if r["n_diff"] == 0 else "MISMATCH", "bars": r["n"], "mismatches": r["n_diff"], "max_abs": r["max_abs"],
                     "first_index": i, "first_time": int(platform.t[i]) if i >= 0 else None, "tv": float(tv[i]) if i >= 0 else None, "py": float(py[i]) if i >= 0 else None})
    n_mis = sum(1 for r in rows if r["status"] == "MISMATCH")
    n_abs = sum(1 for r in rows if r["status"] == "absent")
    data_bad = any(s.startswith("DATA") for s in issues)
    code = 1 if (n_mis or any(r["status"] == "not computed by the module" for r in rows) or (strict and n_abs)) else (2 if data_bad else 0)
    return {"rows": rows, "issues": issues, "exit_code": code, "n_platform_bars": int(len(platform.t)), "n_history_bars": npre, "skip_first": skip_first, "rtol": rtol, "atol": atol,
            "first_platform_time": int(platform.t[0]) if len(platform.t) else None, "last_platform_time": int(platform.t[-1]) if len(platform.t) else None}


def format_report(name: str, rep: dict) -> str:
    L = ["%s: %d platform bars (%s .. %s), %d history bars in front, skip_first=%d, rtol=%g atol=%g" % (
        name, rep["n_platform_bars"], fmt_time(rep["first_platform_time"]) if rep["first_platform_time"] is not None else "-",
        fmt_time(rep["last_platform_time"]) if rep["last_platform_time"] is not None else "-", rep["n_history_bars"], rep["skip_first"], rep["rtol"], rep["atol"])]
    L.append("%-18s %-6s %8s %10s %12s  %-9s %-16s %s" % ("key", "kind", "bars", "mismatches", "max_abs_diff", "status", "first mismatch", "platform / rebuild"))
    for r in rep["rows"]:
        if r["status"] in ("absent", "not computed by the module"):
            L.append("%-18s %-6s %8s %10s %12s  %s" % (r["key"], r["kind"], "-", "-", "-", r["status"].upper()))
            continue
        fm = "-" if r["first_index"] < 0 else "%s #%d" % (fmt_time(r["first_time"]), r["first_index"])
        vals = "" if r["first_index"] < 0 else "%r / %r" % (r["tv"], r["py"])
        L.append("%-18s %-6s %8d %10d %12.3g  %-9s %-16s %s" % (r["key"], r["kind"], r["bars"], r["mismatches"], r["max_abs"], r["status"], fm, vals))
    for s in rep["issues"]:
        L.append("NOTE " + s)
    nm = sum(1 for r in rep["rows"] if r["status"] == "MISMATCH")
    na = sum(1 for r in rep["rows"] if r["status"] == "absent")
    L.append("RESULT: %s (%d keys with mismatches, %d keys not in the platform output)" % ("EQUAL" if rep["exit_code"] == 0 else "NOT EQUAL (exit %d)" % rep["exit_code"], nm, na))
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("module")
    ap.add_argument("platform_json")
    ap.add_argument("--history")
    ap.add_argument("--params", default="{}")
    ap.add_argument("--rtol", type=float, default=1e-9)
    ap.add_argument("--atol", type=float, default=1e-9)
    ap.add_argument("--skip-first", type=int, default=0)
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    mod = load_module(a.module)
    plat = tv_io.load_platform_output(a.platform_json)
    hist = tv_io.load_bars(a.history) if a.history else None
    rep = compare(mod, plat, hist, json.loads(a.params), a.rtol, a.atol, a.skip_first, a.strict)
    for nline in plat.notes:
        print("NOTE loader: " + nline)
    print(format_report(mod.META.get("name", a.module), rep))
    return rep["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
