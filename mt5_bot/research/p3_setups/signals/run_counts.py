# -*- coding: utf-8 -*-
"""Descriptive signal counts of the stage-3 setups per stage-1 cell (programme v1.6 s3c). COUNTS ONLY: no trade
outcome, no performance statistic is computed here.

DISCOVERY DATA ONLY: bars come through ``research.p3_search.harness.load_unit`` (D-034 history start, discovery
period via ``dataloader.load_bars``); H4 is a resampling of real H1 bars. Cells and the exclusion of "-24" share copies
are those of stage 1 (``research/p3_search/tables/s1_cells.csv``, ``p3_search2.conv.cell_rows``).

Output: research/p3_setups/tables/signal_counts.csv (first line: run ID | data hash | date range | cost model | date).
Stop distance: distance from the entry reference to the structural stop in units of A, BEFORE the 0.5 A floor and the
4 A cap; entry reference = limit price, or the open of bar i_sig+1 for market signals (the bar the simulator fills on).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv  # noqa: E402
from research.p3_setups import signals as S  # noqa: E402

OUT = HERE.parent / "tables"


def stop_dist_A(d: pd.DataFrame, bars: pd.DataFrame) -> np.ndarray:
    """Geometry of the structural stop in A units (see module docstring)."""
    if len(d) == 0:
        return np.zeros(0)
    o = bars["open"].to_numpy(np.float64)
    i = d["i_sig"].to_numpy()
    ref = np.where(d["entry_type"].to_numpy() == "limit", d["entry_price"].to_numpy(),
                   o[np.minimum(i + 1, len(o) - 1)])
    dist = (ref - d["stop_price"].to_numpy()) * d["side"].to_numpy() / d["A"].to_numpy()
    last_market = (d["entry_type"].to_numpy() != "limit") & (i + 1 >= len(o))      # no next bar: no reference
    return np.where(last_market, np.nan, dist)


def unit_task(task):
    tf, track, group, row = task
    try:
        u = H.load_unit(row["file_name"], tf)
    except H.NoHistory as e:
        return {"task": task, "error": "NoHistory (D-034): %s" % e}
    except Exception as e:      # noqa: BLE001 - recorded, instrument skipped
        return {"task": task, "error": "%s: %s" % (type(e).__name__, e)}
    if len(u) < 50:
        return {"task": task, "error": "fewer than 50 bars"}
    out = {"task": task, "n_bars": int(len(u)), "t0": int(u["time"].iloc[0]), "t1": int(u["time"].iloc[-1]),
           "setups": {}}
    t0 = time.time()
    for s in S.SETUPS:
        if not S.applicable(s, tf, group):
            continue
        d = S.build(u, tf, s)
        sd = stop_dist_A(d, u)
        out["setups"][s] = {
            "n": int(len(d)), "n_long": int((d.side == 1).sum()), "n_short": int((d.side == -1).sum()),
            "n_trend": int(d.trend_ok.sum()), "n_session": int(d.session_ok.sum()),
            "n_trend_session": int((d.trend_ok & d.session_ok).sum()), "sd": sd.astype(np.float32)}
    out["sec"] = time.time() - t0
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--nproc", type=int, default=C.NPROC)
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--runs-root", default=None)
    a = ap.parse_args(argv)
    t_all = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_setups/signals/run_counts.py",
                         args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT,
                         runs_root=a.runs_root)
    run["study"] = "stage 3 signal counts (descriptive)"
    cells = conv.stage1_cell_set()
    tasks, cell_rows_by_key = [], {}
    for tf in ("H1", "H4", "D1"):
        for c in conv.cell_rows(tf, {k for k in cells if k[0] == tf}):
            rows = c["rows"][:a.limit] if a.limit else c["rows"]
            cell_rows_by_key[(tf, c["track"], c["group"])] = {"dropped": list(c["dropped"]), "n": len(rows)}
            tasks += [(tf, c["track"], c["group"], r) for r in rows]
    print("run %s: %d cells, %d instruments" % (run.run_id, len(cell_rows_by_key), len(tasks)), flush=True)
    res = C.pool_map(unit_task, tasks, nproc=a.nproc)
    errors = [e for v in cell_rows_by_key.values() for e in v["dropped"]]
    by_cell = {}
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"tf": tk[0], "track": tk[1], "group": tk[2], "symbol": tk[3]["symbol"], "error": r["error"]})
            continue
        by_cell.setdefault(tk[:3], []).append((tk[3]["symbol"], r))
    rows_out = []
    pooled = {}
    t_min, t_max = None, None
    for (tf, track, group), lst in sorted(by_cell.items()):
        if len(lst) < C.MIN_GROUP and not a.limit:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": "(cell)",
                           "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(lst), C.MIN_GROUP)})
            continue
        nb = sum(r["n_bars"] for _, r in lst)
        for _, r in lst:
            t_min = r["t0"] if t_min is None else min(t_min, r["t0"])
            t_max = r["t1"] if t_max is None else max(t_max, r["t1"])
        for s in S.SETUPS:
            if not S.applicable(s, tf, group):
                continue
            parts = [r["setups"][s] for _, r in lst]
            row = agg(tf, track, group, s, len(lst), nb, parts, sum(1 for p in parts if p["n"] > 0))
            rows_out.append(row)
            pk = (tf, s)
            pooled.setdefault(pk, {"n_inst": 0, "n_bars": 0, "parts": []})
            pooled[pk]["n_inst"] += len(lst)
            pooled[pk]["n_bars"] += nb
            pooled[pk]["parts"] += parts
    for (tf, s), v in sorted(pooled.items()):
        rows_out.append(agg(tf, "ALL", "ALL", s, v["n_inst"], v["n_bars"], v["parts"],
                            sum(1 for p in v["parts"] if p["n"] > 0)))
    df = pd.DataFrame(rows_out)
    order = {s: i for i, s in enumerate(S.SETUPS)}
    df = df.assign(_o=df["setup"].map(order), _a=(df["track"] == "ALL")).sort_values(
        ["tf", "_a", "track", "group", "_o"]).drop(columns=["_o", "_a"]).reset_index(drop=True)
    rng = "%s .. %s (discovery bars of the cells, D-034 history start; long track to 2018-12-31, recent to 2021-12-31)" % (
        dl.epoch_text(t_min, True), dl.epoch_text(t_max, True))
    footer = runlog.figure_footer(run.run_id, dh, rng)
    C.write_table(df, out / "signal_counts.csv", footer)
    ex = pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"])
    ex.to_csv(run.dir / "skipped_units.csv", index=False)
    runlog.finish_run(run, outputs=[str(out / "signal_counts.csv"), str(run.dir / "skipped_units.csv")],
                      notes="descriptive signal counts only; %d units skipped; %.0f s" % (len(ex), time.time() - t_all))
    print("done in %.0f s; %d rows; %d skipped units; footer: %s" % (time.time() - t_all, len(df), len(ex), footer))
    return run.run_id


def agg(tf, track, group, s, n_inst, n_bars, parts, n_inst_with):
    n = sum(p["n"] for p in parts)
    sd = np.concatenate([p["sd"] for p in parts]) if parts else np.zeros(0)
    sd = sd[np.isfinite(sd)]
    f = (lambda x: x / n) if n else (lambda x: np.nan)
    return {
        "tf": tf, "track": track, "group": group, "setup": s, "n_instruments": n_inst, "n_bars": n_bars,
        "n_signals": n, "per_1000_bars": 1000.0 * n / n_bars if n_bars else np.nan,
        "n_long": sum(p["n_long"] for p in parts), "n_short": sum(p["n_short"] for p in parts),
        "share_long": f(sum(p["n_long"] for p in parts)),
        "share_trend_ok": f(sum(p["n_trend"] for p in parts)),
        "share_session_ok": f(sum(p["n_session"] for p in parts)) if tf == "H1" else np.nan,
        "share_trend_and_session": f(sum(p["n_trend_session"] for p in parts)) if tf == "H1" else np.nan,
        "n_instruments_with_signal": n_inst_with,
        "median_stop_A": float(np.median(sd)) if len(sd) else np.nan,
        "share_stop_lt_0p5A": float((sd < 0.5).mean()) if len(sd) else np.nan,
        "share_stop_gt_4A": float((sd > 4.0).mean()) if len(sd) else np.nan}


if __name__ == "__main__":
    main()
