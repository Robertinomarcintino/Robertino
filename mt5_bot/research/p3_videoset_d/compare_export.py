# -*- coding: utf-8 -*-
"""Compares the platform's "Export chart data" CSV (one file, bars + one column per plot of every indicator on the chart) with the Python rebuilds.

    python -m research.p3_videoset_d.compare_export <file.csv> [--only a,b] [--tf-minutes N] [--mintick X] [--rtol R] [--atol A] [--skip-first N] [--report out.md] [--param short.name=value ...]

Columns follow the paste-ready copies (manual_copy.py): `<short>__<key>` per output, `<short>__v` (volume), `<short>__bar_index`; the bars come from the file's own time / open / high / low / close columns.
Per indicator prefix found in the file: bars = the file's bars (volume from `<short>__v`, else the file's Volume column), `ind_<short>.compute(bars, **META defaults + --param overrides)`, then every key present in the file:
  * kinds side / event: equal after rounding the file's value to the nearest integer;  kinds line / value / zone: |file - rebuild| <= tol + rtol*|rebuild|, where tol = half a unit of the last decimal the
    file carries in THAT column (the export may round), or --atol when given;  NaN must meet NaN.
  * per key: bars compared, differing bars, largest absolute difference, first differing bar (row index, UTC time, file value, rebuild value).
  * if `<short>__bar_index` starts above 0 the platform calculated before the file's first row: a notice is printed and the last half of the file is compared separately.
  * verdict: EQUAL (no difference after --skip-first), EQUAL AFTER START-UP (all differences lie in the first half of the compared bars; the length of that stretch is given) or DIFFERENT (keys listed).
 Probe prefixes p1 p2 p3 pha: every probe key is recomputed with probe_check's logic (per-column tolerance from the decimals present) and its table printed, with the reading that matched.
 Also printed: sum, number of zeros, first and last value of the file's volume columns. Our own market data is not loaded here.
Exit code 0 only if every indicator is EQUAL or EQUAL AFTER START-UP and every probe key matches; 1 otherwise; 2 if the file cannot be used or nothing could be compared.
"""
from __future__ import annotations

import argparse
import ast
import importlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path

import numpy as np

from . import compare_tv as C
from . import export_csv as X
from . import manual_copy as MC
from . import probe_check as PC
from . import probe_spec as PS
from . import tv_io

EXACT_KINDS = ("side", "event")
PROBE_PREFIXES = tuple(MC.PROBE_PREFIX.values())
OK_VERDICTS = ("EQUAL", "EQUAL AFTER START-UP")


# ------------------------------------------------------------------------------------------------------------------------------------------------------ helpers
def parse_param(spec: str):
    """`short.name=value` -> (short, name, value); value read as JSON / Python literal, else text."""
    if "=" not in spec or "." not in spec.split("=", 1)[0]:
        raise ValueError("--param needs the form short.name=value, got %r" % spec)
    left, val = spec.split("=", 1)
    short, name = left.split(".", 1)
    for f in (json.loads, ast.literal_eval):
        try:
            return short.strip(), name.strip(), f(val)
        except (ValueError, SyntaxError):
            pass
    return short.strip(), name.strip(), val


def half_unit(decimals: int) -> float:
    return 0.5 * 10.0 ** (-int(decimals))


def compare_key(file_arr, py_arr, kind: str, decimals: int, rtol: float, atol, skip: int = 0, half_from: int | None = None) -> dict:
    """File column vs rebuild. Returns bars, n_diff, max_abs, first (file row index or -1), tol, diff (mask over the whole length, False before `skip`)."""
    f = np.asarray(file_arr, dtype=np.float64)
    p = np.asarray(py_arr, dtype=np.float64)
    if f.shape != p.shape:
        raise ValueError("length mismatch %s vs %s" % (f.shape, p.shape))
    both_nan = np.isnan(f) & np.isnan(p)
    with np.errstate(invalid="ignore"):
        if kind in EXACT_KINDS:
            fr = np.where(np.isnan(f), np.nan, np.rint(f))
            same = (fr == p) | both_nan
            tol = 0.0
        else:
            tol = float(atol) if atol is not None else half_unit(decimals)
            same = (np.abs(f - p) <= tol + rtol * np.abs(p)) | (f == p) | both_nan
    diff = ~same
    diff[:skip] = False
    fin = np.isfinite(f) & np.isfinite(p)
    fin[:skip] = False
    max_abs = float(np.max(np.abs(f[fin] - p[fin]))) if fin.any() else 0.0
    out = {"bars": int(len(f) - skip), "n_diff": int(diff.sum()), "max_abs": max_abs, "first": int(np.argmax(diff)) if diff.any() else -1, "tol": tol, "diff": diff}
    if half_from is not None:
        d2 = diff.copy()
        d2[:half_from] = False
        f2 = fin.copy()
        f2[:half_from] = False
        out["half_from"] = half_from
        out["half_bars"] = int(len(f) - max(half_from, skip))
        out["half_n_diff"] = int(d2.sum())
        out["half_max_abs"] = float(np.max(np.abs(f[f2] - p[f2]))) if f2.any() else 0.0
    return out


def _accepts(mod, name: str) -> bool:
    try:
        ps = inspect.signature(mod.compute).parameters
    except (TypeError, ValueError):
        return False
    if name in ps:
        return True
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in ps.values()):
        try:
            return name in inspect.getsource(mod)
        except (OSError, TypeError):
            return False
    return False


def load_rebuild(short: str):
    spec = "research.p3_videoset_d.ind_" + short
    if importlib.util.find_spec(spec) is None:
        return None
    return importlib.import_module(spec)


def volume_summary(name: str, v) -> dict:
    v = np.asarray(v, dtype=np.float64)
    fin = v[np.isfinite(v)]
    return {"name": name, "n": int(len(v)), "n_nan": int(np.isnan(v).sum()), "sum": float(fin.sum()) if len(fin) else float("nan"), "zeros": int((fin == 0).sum()),
            "first": float(v[0]) if len(v) else float("nan"), "last": float(v[-1]) if len(v) else float("nan")}


# ------------------------------------------------------------------------------------------------------------------------------------------------------ one indicator
def compare_indicator(short: str, mod, keys: dict, decimals: dict, data: X.ExportData, tf_minutes, mintick, rtol: float, atol, skip: int, overrides: dict) -> dict:
    meta = mod.META
    n = len(data.t)
    res = {"short": short, "name": meta.get("name", short), "verdict": "ERROR", "rows": [], "absent": [], "not_exposed": [], "extra": [], "notes": [], "error": None, "n": n, "skip_first": skip,
           "bar_index_first": None, "startup_notice": False, "startup_len": None, "diff_keys": [], "params": {}, "half_ok": None}
    if "bar_index" in keys:
        bi = keys["bar_index"]
        fin = bi[np.isfinite(bi)]
        if len(fin):
            res["bar_index_first"] = int(fin[0])
            res["startup_notice"] = bool(fin[0] != 0)
    if "v" in keys:
        v = keys["v"]
        res["volume_source"] = "%s__v" % short
    elif data.volume is not None:
        v = data.volume
        res["volume_source"] = "Volume column"
        res["notes"].append("no `%s__v` column: volume taken from the file's Volume column" % short)
    else:
        v = np.full(n, np.nan)
        res["volume_source"] = "none"
        res["notes"].append("no volume column in the file: volume is NaN (indicators that use volume will differ)")
    bars = {"t": data.t.astype(np.int64), "o": data.o, "h": data.h, "l": data.l, "c": data.c, "v": np.asarray(v, dtype=np.float64)}
    params = dict(meta.get("defaults", {}))
    ov = overrides.get(short, {})
    if _accepts(mod, "tf_minutes") and "tf_minutes" not in ov:
        if tf_minutes is not None:
            params["tf_minutes"] = tf_minutes
            res["notes"].append("tf_minutes = %g (given)" % tf_minutes)
        else:
            med = float(np.median(np.diff(data.t))) / 60.0 if n > 1 else float("nan")
            params["tf_minutes"] = med
            res["notes"].append("tf_minutes not given: derived %g from the median spacing of the file's times" % med)
    if mintick is not None and _accepts(mod, "mintick") and "mintick" not in ov:
        params["mintick"] = mintick
        res["notes"].append("mintick = %g (given)" % mintick)
    params.update(ov)
    res["params"] = {k: params[k] for k in params if k in ov or k in ("tf_minutes", "mintick")}
    try:
        out = mod.compute(bars, **params)
    except Exception as e:                                           # a failing rebuild is a result, not a crash
        res["error"] = "%s: %s" % (type(e).__name__, e)
        res["verdict"] = "ERROR"
        return res
    half_from = n // 2 if res["startup_notice"] else None
    union = np.zeros(n, dtype=bool)
    from_manual = MC.DOCUMENTED_NOT_EXPOSED.get(short, [])
    for key, spec in meta["outputs"].items():
        kind = spec.get("kind", "line")
        if key not in keys:
            (res["not_exposed"] if key in from_manual else res["absent"]).append(key)
            continue
        if key not in out:
            res["rows"].append({"key": key, "kind": kind, "status": "NOT COMPUTED"})
            res["diff_keys"].append(key)
            continue
        py = np.asarray(out[key], dtype=np.float64)
        if len(py) != n:
            res["rows"].append({"key": key, "kind": kind, "status": "LENGTH %d != %d" % (len(py), n)})
            res["diff_keys"].append(key)
            continue
        r = compare_key(keys[key], py, kind, decimals.get(key, 0), rtol, atol, skip, half_from)
        i = r["first"]
        row = {"key": key, "kind": kind, "status": "ok" if r["n_diff"] == 0 else "DIFF", "decimals": decimals.get(key, 0), "tol": r["tol"], "bars": r["bars"], "n_diff": r["n_diff"],
               "max_abs": r["max_abs"], "first_index": i, "first_time": int(data.t[i]) if i >= 0 else None, "file": float(keys[key][i]) if i >= 0 else None, "rebuild": float(py[i]) if i >= 0 else None,
               "first_bar_index": (int(keys["bar_index"][i]) if i >= 0 and "bar_index" in keys and np.isfinite(keys["bar_index"][i]) else None)}
        if half_from is not None:
            row.update({"half_bars": r["half_bars"], "half_n_diff": r["half_n_diff"], "half_max_abs": r["half_max_abs"]})
        res["rows"].append(row)
        union |= r["diff"]
        if r["n_diff"]:
            res["diff_keys"].append(key)
    res["extra"] = [k for k in keys if k not in meta["outputs"] and k not in ("v", "bar_index")]
    compared = [r for r in res["rows"] if r.get("status") in ("ok", "DIFF")]
    if not compared:
        res["verdict"] = "NOTHING COMPARED"
    elif res["diff_keys"]:
        if union.any() and all(r.get("status") in ("ok", "DIFF") for r in res["rows"]):
            last = int(np.nonzero(union)[0][-1])
            span = n - skip
            if (last - skip + 1) * 2 <= span:
                res["verdict"] = "EQUAL AFTER START-UP"
                res["startup_len"] = last + 1
            else:
                res["verdict"] = "DIFFERENT"
            res["first_diff_row"] = int(np.nonzero(union)[0][0])
            res["last_diff_row"] = last
            res["diff_rows"] = int(union.sum())
        else:
            res["verdict"] = "DIFFERENT"
    else:
        res["verdict"] = "EQUAL"
    if half_from is not None:
        res["half_ok"] = all(r.get("half_n_diff", 0) == 0 for r in compared)
    return res


# ------------------------------------------------------------------------------------------------------------------------------------------------------ probes
def compare_probe(prefix: str, keys: dict, decimals: dict, t, rtol: float, atol) -> dict:
    """probe_check's own `check`, run once per precision level of the file's columns (its tolerance is one number per call)."""
    base = [k for k, _ in PS.BASE]
    miss = [k for k in base if k not in keys]
    if miss:
        return {"prefix": prefix, "ok": False, "error": "base columns missing: %s" % ", ".join("%s__%s" % (prefix, m) for m in miss), "rows": [], "absent": [], "unknown": [], "notes": []}
    probe_keys = {p["key"] for p in PS.PROBES}
    levels = {}
    for k in keys:
        if k in probe_keys:
            levels.setdefault(int(decimals.get(k, 0)), []).append(k)
    rows, notes = [], []
    n_window = skipped = 0
    for d, ks in sorted(levels.items()):
        plots = {k: keys[k] for k in base + ks}
        try:
            rep = PC.check(tv_io.PlatformData(t=np.asarray(t, dtype=np.int64), plots=plots), rtol, atol if atol is not None else half_unit(d))
        except ValueError as e:
            return {"prefix": prefix, "ok": False, "error": "probe check failed: %s" % e, "rows": [], "absent": [], "unknown": [], "notes": []}
        for r in rep["rows"]:
            r["decimals"] = d
        rows.extend(rep["rows"])
        for nt in rep["notes"]:
            if nt not in notes:
                notes.append(nt)
        n_window, skipped = rep["n_window_bars"], rep["skipped_leading_bars"]
    absent = [p["key"] for p in PS.PROBES if p["key"] not in keys]
    unknown = [k for k in keys if k not in base and k not in probe_keys]
    return {"prefix": prefix, "ok": bool(rows) and all(r["key_ok"] for r in rows), "error": None if rows else "no probe key found", "rows": rows, "absent": absent, "unknown": unknown, "notes": notes,
            "n_window_bars": n_window, "skipped_leading_bars": skipped}


# ------------------------------------------------------------------------------------------------------------------------------------------------------ whole file
def run(path, only=None, tf_minutes=None, mintick=None, rtol: float = 1e-9, atol=None, skip_first: int = 0, overrides=None) -> dict:
    data = X.load_export(path)
    from .seal_cut import assert_unsealed                      # lead 2026-12-07 (I-054): no row of the sealed period is compared, shown or kept
    assert_unsealed(data.t)
    groups, rest = X.group_columns(data.columns)
    gdec = X.group_decimals(data)
    overrides = overrides or {}
    res = {"file": str(path) if "\n" not in str(path) else "(text)", "n_rows": int(len(data.t)), "first_time": int(data.t[0]), "last_time": int(data.t[-1]), "time_kind": data.time_kind,
           "loader_notes": list(data.notes), "indicators": [], "probes": [], "unknown_prefixes": [], "ignored_columns": len(rest), "volumes": [], "exit_code": 0, "rtol": rtol, "atol": atol,
           "skip_first": skip_first, "only": only}
    if data.volume is not None:
        res["volumes"].append(volume_summary("Volume (file column)", data.volume))
    for prefix, keys in groups.items():
        if "v" in keys:
            res["volumes"].append(volume_summary("%s__v" % prefix, keys["v"]))
    for prefix, keys in groups.items():
        if only and prefix not in only:
            continue
        if prefix in PROBE_PREFIXES:
            res["probes"].append(compare_probe(prefix, keys, gdec[prefix], data.t, rtol, atol))
            continue
        mod = load_rebuild(prefix)
        if mod is None:
            res["unknown_prefixes"].append(prefix)
            continue
        res["indicators"].append(compare_indicator(prefix, mod, keys, gdec[prefix], data, tf_minutes, mintick, rtol, atol, skip_first, overrides))
    if only:
        res["only_missing"] = [o for o in only if o not in groups]
    bad = [r for r in res["indicators"] if r["verdict"] not in OK_VERDICTS] + [p for p in res["probes"] if not p["ok"]]
    nothing = not res["indicators"] and not res["probes"]
    res["exit_code"] = 2 if nothing else (1 if bad else 0)
    return res


# ------------------------------------------------------------------------------------------------------------------------------------------------------ text / markdown
def _fnum(x) -> str:
    return "-" if x is None else "%.10g" % x


def _first_txt(r: dict) -> str:
    if r.get("first_index", -1) < 0:
        return "-"
    bi = "" if r.get("first_bar_index") is None else " (bar_index %d)" % r["first_bar_index"]
    return "row %d%s %s" % (r["first_index"], bi, C.fmt_time(r["first_time"]))


def _verdict_line(r: dict) -> str:
    v = r["verdict"]
    if v == "EQUAL AFTER START-UP":
        return "EQUAL AFTER START-UP: all differences lie in the first %d bars (rows 0..%d) of %d" % (r["startup_len"], r["startup_len"] - 1, r["n"])
    if v == "DIFFERENT":
        return "DIFFERENT in %s" % (", ".join(r["diff_keys"]) or "?")
    if v == "ERROR":
        return "ERROR in the rebuild: %s" % r["error"]
    return v


def format_text(res: dict) -> str:
    L = ["file: %s" % res["file"], "rows: %d  (%s .. %s UTC; time given as %s)  rtol=%g atol=%s skip_first=%d" % (
        res["n_rows"], C.fmt_time(res["first_time"]), C.fmt_time(res["last_time"]), res["time_kind"], res["rtol"], "per column (half a unit of the last decimal)" if res["atol"] is None else "%g" % res["atol"], res["skip_first"])]
    for nt in res["loader_notes"]:
        L.append("NOTE loader: " + nt)
    for v in res["volumes"]:
        L.append("volume %-22s n=%d nan=%d sum=%.10g zeros=%d first=%s last=%s" % (v["name"], v["n"], v["n_nan"], v["sum"], v["zeros"], _fnum(v["first"]), _fnum(v["last"])))
    if res.get("only_missing"):
        L.append("NOTE --only names without any column in the file: %s" % ", ".join(res["only_missing"]))
    if res["unknown_prefixes"]:
        L.append("NOTE prefixes without a rebuild (not compared): %s" % ", ".join(res["unknown_prefixes"]))
    for r in res["indicators"]:
        L.append("")
        L.append("== %s (%s): %s" % (r["short"], r["name"], _verdict_line(r)))
        if r["startup_notice"]:
            L.append("!! NOTICE: bar_index of the first row is %d, not 0. The platform calculated before the first row of this file; state-dependent keys can differ at the start." % r["bar_index_first"])
        elif r["bar_index_first"] == 0:
            L.append("bar_index of the first row is 0: the file starts at the platform's first calculated bar.")
        else:
            L.append("no bar_index column: cannot tell whether the platform calculated before the first row.")
        for nt in r["notes"]:
            L.append("NOTE " + nt)
        if r["params"]:
            L.append("overrides / derived parameters: " + ", ".join("%s=%r" % kv for kv in r["params"].items()))
        if r["error"]:
            continue
        L.append("volume used: %s" % r.get("volume_source"))
        L.append("%-20s %-6s %4s %10s %6s %6s %12s  %s" % ("key", "kind", "dec", "tol", "bars", "differ", "max_abs_diff", "first differing bar        file / rebuild"))
        for k in r["rows"]:
            if k["status"] not in ("ok", "DIFF"):
                L.append("%-20s %-6s %s" % (k["key"], k["kind"], k["status"]))
                continue
            vals = "" if k["first_index"] < 0 else "%s / %s" % (_fnum(k["file"]), _fnum(k["rebuild"]))
            L.append("%-20s %-6s %4d %10.3g %6d %6d %12.3g  %-30s %s" % (k["key"], k["kind"], k["decimals"], k["tol"], k["bars"], k["n_diff"], k["max_abs"], _first_txt(k), vals))
        if r["startup_notice"]:
            L.append("last half of the file only (rows %d..%d):" % (r["n"] // 2, r["n"] - 1))
            for k in r["rows"]:
                if k.get("status") in ("ok", "DIFF"):
                    L.append("  %-20s bars %6d differ %6d max_abs_diff %.3g" % (k["key"], k["half_bars"], k["half_n_diff"], k["half_max_abs"]))
            L.append("  last half: %s" % ("EQUAL on every key" if r["half_ok"] else "differences remain"))
        if r.get("diff_rows"):
            L.append("differing rows over all keys: %d, first row %d, last row %d" % (r["diff_rows"], r["first_diff_row"], r["last_diff_row"]))
        if r["not_exposed"]:
            L.append("not exposed by the copy (documented): %s" % ", ".join(r["not_exposed"]))
        if r["absent"]:
            L.append("keys absent from the file (not compared): %s" % ", ".join(r["absent"]))
        if r["extra"]:
            L.append("columns of this prefix with no rebuild key (not compared): %s" % ", ".join(r["extra"]))
    for p in res["probes"]:
        L.append("")
        L.append("== probe %s: %s" % (p["prefix"], "ALL KEYS MATCH" if p["ok"] else "MISMATCH or unusable"))
        if p["error"]:
            L.append("ERROR " + p["error"])
            continue
        L.append(PC.format_report({"rows": p["rows"], "absent": p["absent"], "unknown": p["unknown"], "notes": p["notes"], "ok": p["ok"], "n_window_bars": p["n_window_bars"],
                                   "skipped_leading_bars": p["skipped_leading_bars"]}))
    L.append("")
    L.append("SUMMARY: " + "; ".join(["%s %s" % (r["short"], r["verdict"]) for r in res["indicators"]] + ["probe %s %s" % (p["prefix"], "OK" if p["ok"] else "NOT OK") for p in res["probes"]]))
    L.append("EXIT CODE %d" % res["exit_code"])
    return "\n".join(L)


def format_markdown(res: dict) -> str:
    L = ["# Comparison of an exported chart file with the rebuilds", "",
         "- file: `%s`" % res["file"],
         "- rows: %d, from %s to %s (UTC); time column given as %s" % (res["n_rows"], C.fmt_time(res["first_time"]), C.fmt_time(res["last_time"]), res["time_kind"]),
         "- tolerance: relative %g, absolute %s; first %d rows %s" % (res["rtol"], "half a unit of the last decimal present in each column" if res["atol"] is None else "%g" % res["atol"], res["skip_first"], "left out" if res["skip_first"] else "not left out"),
         "- result code: %d (0 = every indicator equal or equal after start-up and every probe key matched)" % res["exit_code"], ""]
    for nt in res["loader_notes"]:
        L.append("- loader note: " + nt)
    if res["volumes"]:
        L += ["", "## Volume columns", "", "| column | rows | NaN | sum | zeros | first | last |", "|---|---|---|---|---|---|---|"]
        for v in res["volumes"]:
            L.append("| %s | %d | %d | %.10g | %d | %s | %s |" % (v["name"], v["n"], v["n_nan"], v["sum"], v["zeros"], _fnum(v["first"]), _fnum(v["last"])))
    if res["unknown_prefixes"]:
        L += ["", "Prefixes without a rebuild (not compared): %s" % ", ".join(res["unknown_prefixes"])]
    for r in res["indicators"]:
        L += ["", "## %s: %s" % (r["short"], _verdict_line(r)), ""]
        if r["startup_notice"]:
            L.append("**Notice:** bar_index of the first row is %d, not 0: the platform calculated before the first row of the file; state-dependent keys can differ at the start. The last half of the file is compared separately below." % r["bar_index_first"])
            L.append("")
        for nt in r["notes"]:
            L.append("- " + nt)
        if r["error"]:
            continue
        L += ["", "| key | kind | decimals | tolerance | bars | differ | max abs diff | first differing bar | file | rebuild |", "|---|---|---|---|---|---|---|---|---|---|"]
        for k in r["rows"]:
            if k["status"] not in ("ok", "DIFF"):
                L.append("| %s | %s | | | | | | %s | | |" % (k["key"], k["kind"], k["status"]))
                continue
            L.append("| %s | %s | %d | %.3g | %d | %d | %.3g | %s | %s | %s |" % (k["key"], k["kind"], k["decimals"], k["tol"], k["bars"], k["n_diff"], k["max_abs"], _first_txt(k), _fnum(k["file"]), _fnum(k["rebuild"])))
        if r["startup_notice"]:
            L += ["", "Last half of the file (rows %d..%d):" % (r["n"] // 2, r["n"] - 1), "", "| key | bars | differ | max abs diff |", "|---|---|---|---|"]
            for k in r["rows"]:
                if k.get("status") in ("ok", "DIFF"):
                    L.append("| %s | %d | %d | %.3g |" % (k["key"], k["half_bars"], k["half_n_diff"], k["half_max_abs"]))
        for lab, key in (("not exposed by the copy (documented)", "not_exposed"), ("absent from the file", "absent"), ("columns with no rebuild key", "extra")):
            if r[key]:
                L.append("")
                L.append("%s: %s" % (lab, ", ".join(r[key])))
    for p in res["probes"]:
        L += ["", "## probe %s: %s" % (p["prefix"], "all keys match" if p["ok"] else "mismatch or unusable"), ""]
        if p["error"]:
            L.append(p["error"])
            continue
        L += ["| key [reading] | bars | differ | max abs diff | first differing bar | file | rebuild |", "|---|---|---|---|---|---|---|"]
        for r in p["rows"]:
            name = r["key"] + (" [%s]" % r["reading"] if r["reading"] else "") + (" (best)" if r["best"] else "")
            fb = "-" if r["first_bar_index"] is None else "bar_index %d, %s" % (r["first_bar_index"], C.fmt_time(r["first_time"]))
            L.append("| %s | %d | %d | %.3g | %s | %s | %s |" % (name, r["bars"], r["n_diff"], r["max_abs"], fb, _fnum(r["tv"]), _fnum(r["py"])))
        if p["absent"]:
            L += ["", "probe keys not in the file: %s" % " ".join(p["absent"])]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("csv")
    ap.add_argument("--only", help="comma separated prefixes")
    ap.add_argument("--tf-minutes", type=float, dest="tf_minutes")
    ap.add_argument("--mintick", type=float)
    ap.add_argument("--rtol", type=float, default=1e-9)
    ap.add_argument("--atol", type=float, default=None, help="absolute tolerance for line / value / zone keys; default: half a unit of the last decimal in each column")
    ap.add_argument("--skip-first", type=int, default=0, dest="skip_first")
    ap.add_argument("--report")
    ap.add_argument("--param", action="append", default=[], help="short.name=value (repeatable)")
    a = ap.parse_args(argv)
    ov = {}
    try:
        for ps in a.param:
            s, k, v = parse_param(ps)
            ov.setdefault(s, {})[k] = v
        res = run(a.csv, a.only.split(",") if a.only else None, a.tf_minutes, a.mintick, a.rtol, a.atol, a.skip_first, ov)
    except (X.ExportFormatError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 2
    print(format_text(res))
    if a.report:
        Path(a.report).write_text(format_markdown(res), encoding="utf-8")
        print("report written: %s" % a.report)
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
