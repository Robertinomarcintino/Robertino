# -*- coding: utf-8 -*-
"""Check of the Pine built-ins (pine_ta) against the platform's output of a probe script.

    python -m research.p3_videoset_d.probe_check <platform.json> [--rtol 1e-9] [--atol 1e-9] [--titles titles.json]

The probe plots bar_index, time, o, h, l, c, v and one plot per built-in (keys in probe_spec.py). Every plotted built-in is recomputed here with pine_ta from the o/h/l/c/v series the probe itself
plotted (the window is cut at the first bar with a finite close, i.e. the first bar the platform calculated), and compared bar by bar. Printed per key: bars compared, bars with a difference, max abs
difference (where both finite), first differing bar (bar_index and time). Where a start-up rule is ASSUMED the probe lists candidate readings (rows `key [reading]`); the best one is marked `<= best`.
Exit code 0 if every key (for a key with readings: at least one reading) matches, else 1.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

from . import compare_tv as C
from . import probe_spec as PS
from . import tv_io

BASE_KEYS = [k for k, _ in PS.BASE]


def _series(data: tv_io.PlatformData):
    miss = [k for k in BASE_KEYS if k not in data.plots]
    if miss:
        raise ValueError("platform output lacks the base plots %s" % miss)
    c = data.plots["c"]
    ok = np.isfinite(c)
    if not ok.any():
        raise ValueError("close is empty")
    s = int(np.argmax(ok))                           # first calculated bar
    S = {k: data.plots[k][s:].astype(np.float64) for k in BASE_KEYS}
    S["t"] = data.t[s:]
    return S, s


def check(data: tv_io.PlatformData, rtol: float = 1e-9, atol: float = 1e-9) -> dict:
    S, start = _series(data)
    D = PS.derived(S)
    notes = []
    if (np.diff(S["bi"]) != 1).any():
        notes.append("bar_index is not consecutive in the window: recursive built-ins cannot match")
    tm_bad = int((np.floor(S["tm"] / 1000.0) != S["t"]).sum()) if np.isfinite(S["tm"]).all() else -1
    if tm_bad:
        notes.append("plotted time differs from the row time on %s bars" % ("?" if tm_bad < 0 else tm_bad))
    rows = []
    present = set(data.plots)
    for p in PS.PROBES:
        key = p["key"]
        if key not in present:
            continue
        tv = data.plots[key][start:]
        cands = {"": p["fn"]}
        if p["variants"]:
            cands = dict(p["variants"])
        res = []
        for vname, fn in cands.items():
            py = np.asarray(fn(D), dtype=np.float64)
            r = C.compare_series(tv, py, "line", rtol, atol)
            i = r["first"]
            res.append({"key": key, "reading": vname, "bars": r["n"], "n_diff": r["n_diff"], "max_abs": r["max_abs"], "first_bar_index": int(S["bi"][i]) if i >= 0 else None,
                        "first_time": int(S["t"][i]) if i >= 0 else None, "tv": float(tv[i]) if i >= 0 else None, "py": float(py[i]) if i >= 0 else None,
                        "nan_tv": int(np.isnan(tv).sum()), "nan_py": int(np.isnan(py).sum())})
        best = min(res, key=lambda r: r["n_diff"])
        for r in res:
            r["best"] = r is best and len(res) > 1
            r["key_ok"] = best["n_diff"] == 0
        rows.extend(res)
    absent = [p["key"] for p in PS.PROBES if p["key"] not in present]
    unknown = [k for k in present if k not in BASE_KEYS and k not in {p["key"] for p in PS.PROBES}]
    ok = bool(rows) and all(r["key_ok"] for r in rows)
    return {"rows": rows, "absent": absent, "unknown": unknown, "notes": notes, "ok": ok, "n_window_bars": int(len(S["t"])), "skipped_leading_bars": start}


def format_report(rep: dict) -> str:
    L = ["window: %d bars (%d leading bars before the first calculated bar skipped)" % (rep["n_window_bars"], rep["skipped_leading_bars"]),
         "%-22s %6s %7s %12s  %-22s %s" % ("key [reading]", "bars", "differ", "max_abs_diff", "first differing bar", "platform / pine_ta   (nan counts platform/pine_ta)")]
    for r in rep["rows"]:
        name = r["key"] + (" [%s]" % r["reading"] if r["reading"] else "")
        fb = "-" if r["first_bar_index"] is None else "#%d %s" % (r["first_bar_index"], C.fmt_time(r["first_time"]))
        vals = "" if r["tv"] is None else "%r / %r" % (r["tv"], r["py"])
        L.append("%-22s %6d %7d %12.3g  %-22s %s  (%d/%d)%s" % (name, r["bars"], r["n_diff"], r["max_abs"], fb, vals, r["nan_tv"], r["nan_py"], "  <= best" if r["best"] else ""))
    if rep["absent"]:
        L.append("not in the platform output (%d): %s" % (len(rep["absent"]), " ".join(rep["absent"])))
    if rep["unknown"]:
        L.append("plots without a probe definition: " + " ".join(sorted(rep["unknown"])))
    for n in rep["notes"]:
        L.append("NOTE " + n)
    bad = sorted({r["key"] for r in rep["rows"] if not r["key_ok"]})
    L.append("RESULT: %s%s" % ("ALL KEYS MATCH" if rep["ok"] else "MISMATCH", "" if rep["ok"] else " in: " + " ".join(bad)))
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("platform_json")
    ap.add_argument("--rtol", type=float, default=1e-9)
    ap.add_argument("--atol", type=float, default=1e-9)
    ap.add_argument("--titles", help="optional JSON file with id->title (or list of titles in plot order)")
    a = ap.parse_args(argv)
    titles = None
    if a.titles:
        import json
        titles = json.load(open(a.titles, encoding="utf-8"))
    data = tv_io.load_platform_output(a.platform_json, titles)
    for n in data.notes:
        print("NOTE loader: " + n)
    rep = check(data, a.rtol, a.atol)
    print(format_report(rep))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
