# -*- coding: utf-8 -*-
"""M1 weekend-gap fade, H1, long track, fx_major_minor and fx_cross (programme v1.5 s3b, fixed definitions).

Signal. j = first bar after a break of more than 30 hours between bar open times. A = ATR(20) at bar j-1.
gap = (open[j+1] - close[j-1]) / A, known at the close of bar j. If |gap| > g: trade against the gap (gap > 0 short,
gap < 0 long) at the open of bar j+1; if the hour of bar j+1 fails the D-035 spread test the entry moves to the first of
bars j+2..j+4 whose hour passes (the gap stays as measured at j+1), else no trade. Stop 2 A from the entry price
(A of bar j-1). Exits: T8, T32 (bars counted from the entry bar), TGT = limit at close[j-1] with a 32-bar time exit.
Weekend key of a trade = ISO week of bar j-1 (the last bar before the break).
Random benchmark: same entry bars and exits, direction random per trade. For TGT the target of the opposite direction
is the mirror image of Friday's close about the entry open (2 x open[k] - close[j-1]).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_search2 import bench as B
from research.p3_search2 import conv as V
from research.p3_search2 import tradesim as TS

BREAK_SECONDS = 30 * 3600
G_LIST = (0.5, 1.0)
EXITS = ("T8", "T32", "TGT")
EXIT_BARS = {"T8": 8, "T32": 32, "TGT": 32}
MAX_DELAY_BARS = 4            # entry bars j+1 .. j+4
STOP_A = 2.0
N_SETS = 1000
SEED = 20261206
PARTS = ("A", "B", "all")
GDIRS = ("up", "down", "both")


def find_signals(t, o, c, A, ok, g: float) -> dict:
    """Signals of one series: arrays j, gap, A0 (A at j-1), k (entry bar, -1 = dropped by the spread test),
    plus n_breaks (valid breaks), n_signals (|gap| > g)."""
    t = np.asarray(t, np.int64)
    n = len(t)
    j = np.nonzero(np.diff(t) > BREAK_SECONDS)[0] + 1
    j = j[(j + 1 <= n - 1)]
    a0 = np.asarray(A, float)[j - 1]
    good = np.isfinite(a0) & (a0 > 0)
    j, a0 = j[good], a0[good]
    gap = (np.asarray(o, float)[j + 1] - np.asarray(c, float)[j - 1]) / a0
    sig = np.abs(gap) > g
    n_breaks = int(len(j))
    j, a0, gap = j[sig], a0[sig], gap[sig]
    k = np.full(len(j), -1, np.int64)
    ok = np.asarray(ok, bool)
    for d in range(1, MAX_DELAY_BARS + 1):
        idx = j + d
        inb = idx <= n - 1
        hit = inb & (k < 0)
        hit[hit] = ok[idx[hit]]
        k[hit] = idx[hit]
    return {"j": j, "gap": gap, "A0": a0, "k": k, "n_breaks": n_breaks, "n_signals": int(len(j))}


def simulate_signal_trades(u: V.Unit, sg: dict, exit_name: str):
    """R of the actual (against-gap) direction and of the opposite direction, plus exit reason, for the signals that
    got an entry bar. Returns dict of arrays aligned with the traded signals."""
    tr = sg["k"] >= 0
    k, j, gap, a0 = sg["k"][tr], sg["j"][tr], sg["gap"][tr], sg["A0"][tr]
    dirn = np.where(gap > 0, -1, 1)
    D = STOP_A * a0
    T = EXIT_BARS[exit_name]
    F = u.c[j - 1]
    if exit_name == "TGT":
        t_act, t_alt = F, 2.0 * u.o[k] - F
    else:
        t_act = t_alt = None
    a = TS.simulate_trades(u.o, u.h, u.l, u.c, u.sp, k, dirn, D, T, t_act, u.comm)
    b = TS.simulate_trades(u.o, u.h, u.l, u.c, u.sp, k, -dirn, D, T, t_alt, u.comm)
    if exit_name == "TGT":
        behind = np.where(dirn == 1, F <= a["entry"], F >= a["entry"])
    else:
        behind = np.zeros(len(k), bool)
    return {"r_act": a["r"], "r_alt": b["r"], "reason": a["reason"], "gapfill": a["gap"], "behind": behind}


def cell_trades(units: list, g: float) -> tuple:
    """(trade table with R per exit, counts dict) for one cell and one g."""
    rows, cnt = [], {"n_breaks": 0, "n_signals": 0, "n_moved": 0, "n_dropped": 0}
    for ii, u in enumerate(units):
        sg = find_signals(u.t, u.o, u.c, u.A, u.ok, g)
        cnt["n_breaks"] += sg["n_breaks"]
        cnt["n_signals"] += sg["n_signals"]
        cnt["n_dropped"] += int((sg["k"] < 0).sum())
        cnt["n_moved"] += int(((sg["k"] >= 0) & (sg["k"] != sg["j"] + 1)).sum())
        tr = sg["k"] >= 0
        if not tr.any():
            continue
        d = {"inst": np.full(int(tr.sum()), ii), "symbol": u.symbol, "t_entry": u.t[sg["k"][tr]],
             "wk": M_week(u.t[sg["j"][tr] - 1]), "gap": sg["gap"][tr],
             "moved": (sg["k"][tr] != sg["j"][tr] + 1)}
        for e in EXITS:
            s = simulate_signal_trades(u, sg, e)
            d["r_act_" + e], d["r_alt_" + e] = s["r_act"], s["r_alt"]
            d["reason_" + e], d["behind_" + e], d["gapfill_" + e] = s["reason"], s["behind"], s["gapfill"]
        rows.append(pd.DataFrame(d))
    df = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    return df, cnt


def M_week(t):
    from research.p3_search import mining as M
    return M.week_index(t)


def evaluate(df: pd.DataFrame, cell_id: int, g: float, exit_name: str, boundary: int, g_id: int, e_id: int) -> list:
    """Rows (part x gap direction) for one definition."""
    out = []
    ra, rb = df["r_act_" + exit_name].to_numpy(), df["r_alt_" + exit_name].to_numpy()
    fin = np.isfinite(ra) & np.isfinite(rb)
    part_masks = {"A": df["t_entry"].to_numpy() < boundary, "B": df["t_entry"].to_numpy() >= boundary,
                  "all": np.ones(len(df), bool)}
    gd = {"up": df["gap"].to_numpy() > 0, "down": df["gap"].to_numpy() < 0, "both": np.ones(len(df), bool)}
    for pi, p in enumerate(PARTS):
        for di, dname in enumerate(GDIRS):
            m = fin & part_masks[p] & gd[dname]
            s = V.trade_stats(ra[m], df["wk"].to_numpy()[m], df["inst"].to_numpy()[m])
            row = {"part": p, "gap_dir": dname, **s}
            rsn = df["reason_" + exit_name].to_numpy()[m]
            row["share_stop"] = float((rsn == TS.REASON_STOP).mean()) if m.any() else np.nan
            row["share_target"] = float((rsn == TS.REASON_TARGET).mean()) if m.any() else np.nan
            row["share_gap_fill"] = float(df["gapfill_" + exit_name].to_numpy()[m].mean()) if m.any() else np.nan
            row["n_target_behind_entry"] = int(df["behind_" + exit_name].to_numpy()[m].sum())
            if m.sum() >= 2:
                cand = np.column_stack((ra[m], rb[m])).ravel()
                means, ts = B.random_sets(cand, np.full(int(m.sum()), 2), df["wk"].to_numpy()[m], N_SETS,
                                          [SEED, cell_id, g_id, e_id, pi, di])
                row.update({"rand_mean_r": float(np.nanmean(means)), "rand_mean_p05": float(np.nanpercentile(means, 5)),
                            "rand_mean_p95": float(np.nanpercentile(means, 95)),
                            "pct_mean_r": V.pctile(means, row["mean_r"]),
                            "rand_t_p05": float(np.nanpercentile(ts, 5)) if np.isfinite(ts).any() else np.nan,
                            "rand_t_p95": float(np.nanpercentile(ts, 95)) if np.isfinite(ts).any() else np.nan,
                            "pct_t": V.pctile(ts, row["t_sums"])})
            out.append(row)
    return out


def worker(task: dict) -> dict:
    cell = task["cell"]
    units, errors, bnd, how, share = V.prep_cell(cell, task.get("limit", 0))
    if not units:
        return {"errors": errors, "rows": [], "counts": [], "series": [], "info": None}
    cell_id = task["cell_id"]
    rows, counts, series = [], [], []
    for gi, g in enumerate(G_LIST):
        df, cnt = cell_trades(units, g)
        counts.append({"tf": "H1", "track": cell["track"], "group": cell["group"], "g": g, **cnt,
                       "n_traded": int(len(df))})
        if len(df) == 0:
            continue
        for ei, e in enumerate(EXITS):
            for r in evaluate(df, cell_id, g, e, bnd, gi, ei):
                rows.append({"tf": "H1", "track": cell["track"], "group": cell["group"], "g": g, "exit": e, **r})
            if g == 0.5 and e == "T32":
                s = df[["t_entry", "symbol", "gap"]].copy()
                s["r"] = df["r_act_T32"]
                s["tf"], s["track"], s["group"] = "H1", cell["track"], cell["group"]
                series.append(s)
    info = {"tf": "H1", "track": cell["track"], "group": cell["group"], "n_instruments": len(units),
            "boundary_epoch": bnd, "boundary_rule": how, "share_bars_before_fixed_date": share,
            "n_entry_fail_bars": int(sum(u.n_fail for u in units)),
            "t_first": int(min(u.t[0] for u in units)), "t_last": int(max(u.t[-1] for u in units)),
            "n_spread_only": int(sum(not u.known_comm for u in units))}
    return {"errors": errors, "rows": rows, "counts": counts, "series": series, "info": info}
