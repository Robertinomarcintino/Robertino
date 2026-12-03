"""A8b: follow-up description of study A8 (gaps). Is the move back after a weekend gap in FX a
property of prices, or of the first bid quote after the reopen (bars are bid prices; a wide spread
at the first tick lowers the bid)?

Fixed definitions (written before the run):
  - units: long-track fx_major_minor and fx_cross, H1, discovery, as in A8 (C.load_unit).
  - events: weekend/holiday breaks (step > 30 h) with a valid A = ATR(20) at the last bar before.
  - anchor 0: gap0 = open[j] - close[j-1]; forward return from open[j] to close[j+N-1].
  - anchor 1: gap1 = open[j+1] - close[j-1]; forward return from open[j+1] to close[j+N]
    (one hour after the reopen, when the spread is back to normal).
  - split by the sign of the gap (up / down), thresholds |gap| > 0.5 A and > 1 A, N = 8 and 32,
    first / second half of each instrument's discovery period.
  - reported: n, mean and median of the forward return signed by the gap (negative = moves back),
    share continuing, and the mean in R of a 2 A stop.
Descriptive only: no trading rule, nothing counts toward N.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas2 import common2 as C2  # noqa: E402
from research.p3_atlas2.a8_gaps import gap_events  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

GROUPS = ("fx_major_minor", "fx_cross")


RANGE = [None, None]


def unit_rows(row, grp):
    u = C.load_unit(row["file_name"], "H1")
    t = u["time"].to_numpy(np.int64)
    RANGE[0] = int(t[0]) if RANGE[0] is None else min(RANGE[0], int(t[0]))
    RANGE[1] = int(t[-1]) if RANGE[1] is None else max(RANGE[1], int(t[-1]))
    o, c = u["open"].to_numpy(np.float64), u["close"].to_numpy(np.float64)
    ev = gap_events(t, o, c, atr_wilder(u))
    keep = ev["cls"] == 2
    j, a = ev["j"][keep], ev["a"][keep]
    half = C.half_index(t)[j]
    out = []
    n = len(t)
    for anchor in (0, 1):
        k = j + anchor
        ok = k + 32 <= n - 1
        kk, aa, hh, jj = k[ok], a[ok], half[ok], j[ok]
        gap = (o[kk] - c[jj - 1]) / aa
        for N in (8, 32):
            fwd = (c[kk + N - 1] - o[kk]) / aa
            out.append(pd.DataFrame({"group": grp, "symbol": row["symbol"], "anchor": anchor, "N": N,
                                     "gap": gap, "fwd": fwd, "half": hh, "hour": (t[kk] // 3600) % 24}))
    return pd.concat(out, ignore_index=True)


def main():
    ctx = C2.Ctx2("A8b gap sign and anchor", __file__)
    g = C.universe_table()
    g = g[(g["track"] == "long") & g["group"].isin(GROUPS) & (pd.to_numeric(g["affordable_H1"], errors="coerce") == 1)]
    ev = pd.concat([unit_rows(r, r["group"]) for r in g.sort_values("symbol").to_dict("records")], ignore_index=True)
    ctx.set_range(RANGE[0], RANGE[1])
    rows = []
    for (grp, anchor, N), d in ev.groupby(["group", "anchor", "N"]):
        for thr in (0.5, 1.0):
            for sign, name in ((1, "up"), (-1, "down")):
                for hf, hname in ((None, "all"), (0, "first_half"), (1, "second_half")):
                    m = (np.sign(d["gap"]) == sign) & (d["gap"].abs() > thr)
                    if hf is not None:
                        m &= d["half"] == hf
                    x = d.loc[m, "fwd"].to_numpy() * sign
                    if len(x) == 0:
                        continue
                    rows.append({"group": grp, "anchor_bars_after_reopen": anchor, "horizon_bars": N, "gap_gt_A": thr,
                                 "gap_sign": name, "part": hname, "n": len(x), "n_instruments": d.loc[m, "symbol"].nunique(),
                                 "mean_signed_A": x.mean(), "median_signed_A": np.median(x),
                                 "share_continue": float((x > 0).mean()), "mean_signed_R_2A_stop": x.mean() / 2.0,
                                 "t_naive": x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan})
    res = pd.DataFrame(rows)
    ctx.table(res, "a8b_gap_sign_anchor.csv")
    hours = ev[(ev["N"] == 8)].groupby(["group", "anchor", "hour"]).size().rename("n").reset_index()
    ctx.table(hours, "a8b_reopen_hours.csv")
    ctx.finish()
    pd.set_option("display.width", 250)
    print(ctx.run.run_id if hasattr(ctx, "run") else "")
    print(res[(res["part"] == "all")].to_string(index=False))
    print(res[(res["part"] != "all") & (res["gap_gt_A"] == 1.0) & (res["horizon_bars"] == 8)].to_string(index=False))
    print(hours.pivot_table(index="hour", columns=["group", "anchor"], values="n", fill_value=0).to_string())


if __name__ == "__main__":
    main()
