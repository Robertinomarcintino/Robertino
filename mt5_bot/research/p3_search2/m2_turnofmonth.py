# -*- coding: utf-8 -*-
"""M2 turn of the month, D1 cells of programme v1.5 s3b (fixed definitions).

LONG : signal known at the close of the last bar of a calendar month (the previous bar must belong to the preceding
       calendar month); entry at the open of the first bar of the new month; exit at the close of the third bar of that
       month (a month with fewer than 3 bars gives no trade).
SHORT: entry at the open of the bar dated the third-last weekday (Mon-Fri) of its calendar month, computed from the
       calendar alone; exit at the close of the bar dated the last weekday of the month, or of the last bar of that month
       if the last weekday has no bar (holiday). Entry bar missing (holiday): no trade.
Stop 2 A with A at the bar before the entry; a stop jumped by a gap fills at the open. One trade per instrument and
month and side. Month key of the monthly sum = calendar month of the entry.
Random benchmark: the entry day is drawn uniformly among the bars of the same month and instrument that leave the same
number of bars inside the month (same direction, same holding length in bars); the stop uses A of the bar before the drawn day.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_search2 import bench as B
from research.p3_search2 import conv as V
from research.p3_search2 import tradesim as TS

STOP_A = 2.0
N_SETS = 1000
SEED = 20261207
SIDES = ("long", "short")
PARTS = ("A", "B", "all")
# D1 cells of programme s3b: (track, group)
CELLS = [("long", "index"), ("long", "etf_us"), ("long", "share_us"),
         ("recent", "share_us"), ("recent", "etf_us"), ("recent", "share_au"), ("recent", "share_uk"),
         ("recent", "share_de"), ("recent", "share_europe_other"), ("long", "fx_major_minor")]
PLACEBO = ("long", "fx_major_minor")


def month_keys(t) -> np.ndarray:
    """year * 12 + (month - 1) of each bar time (raw server time read as UTC)."""
    d = np.asarray(t, np.int64).astype("datetime64[s]")
    return d.astype("datetime64[M]").astype(np.int64) + 1970 * 12


def month_start_days(ym: int) -> np.int64:
    return np.datetime64(int(ym) - 1970 * 12, "M").astype("datetime64[D]").astype(np.int64)


def weekdays_of_month(ym: int) -> np.ndarray:
    """Epoch-day numbers of the Monday-Friday days of the calendar month ``ym`` (calendar only)."""
    m0 = np.datetime64(int(ym) - 1970 * 12, "M")
    days = np.arange(m0.astype("datetime64[D]"), (m0 + np.timedelta64(1, "M")).astype("datetime64[D]")).astype(np.int64)
    return days[((days + 3) % 7) < 5]


def third_last_and_last_weekday(ym: int) -> tuple:
    w = weekdays_of_month(ym)
    return int(w[-3]), int(w[-1])


def signals(t, A) -> dict:
    """Entry bar k, holding bars T and month key for both sides of one series."""
    t = np.asarray(t, np.int64)
    n = len(t)
    ym = month_keys(t)
    days = t // 86400
    out = {}
    # long
    j = np.nonzero((ym[1:] - ym[:-1]) == 1)[0] + 1
    j = j[(j + 2 <= n - 1)]
    j = j[ym[np.minimum(j + 2, n - 1)] == ym[j]]
    j = j[np.isfinite(np.asarray(A, float)[j - 1])]
    out["long"] = {"k": j, "T": np.full(len(j), 3, np.int64), "ym": ym[j]}
    # short
    ks, Ts, yms, missing = [], [], [], 0
    for m in np.unique(ym):
        ent, ext = third_last_and_last_weekday(int(m))
        k = int(np.searchsorted(days, ent, side="left"))
        if k >= n or days[k] != ent or ym[k] != m or k < 1:
            missing += 1
            continue
        e = int(np.searchsorted(days, ext, side="right")) - 1
        if e < k or ym[e] != m:
            missing += 1
            continue
        if not np.isfinite(A[k - 1]):
            continue
        ks.append(k)
        Ts.append(e - k + 1)
        yms.append(int(m))
    out["short"] = {"k": np.array(ks, np.int64), "T": np.array(Ts, np.int64), "ym": np.array(yms, np.int64),
                    "n_missing": missing}
    return out


def candidates(t, k, T) -> tuple:
    """Candidate entry bars for the random benchmark: (trade index repeated, candidate bar). Same month, k' >= 1,
    k' + T - 1 inside the month."""
    ym = month_keys(t)
    m = ym[k]
    a = np.searchsorted(ym, m, side="left")
    b = np.searchsorted(ym, m, side="right") - 1
    lo = np.maximum(a, 1)
    hi = b - T + 1
    cnt = np.maximum(hi - lo + 1, 1)
    ti = np.repeat(np.arange(len(k)), cnt)
    within = np.arange(int(cnt.sum())) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    return ti, lo[ti] + within


def simulate_side(u: V.Unit, sig: dict, side: str):
    """(R of the trades, candidate R flat, candidate counts)."""
    k, T = sig["k"], sig["T"]
    dirn = np.full(len(k), 1 if side == "long" else -1)
    D = STOP_A * u.A[k - 1]
    res = TS.simulate_trades(u.o, u.h, u.l, u.c, u.sp, k, dirn, D, T, None, u.comm)
    ti, kc = candidates(u.t, k, T)
    rc = TS.simulate_trades(u.o, u.h, u.l, u.c, u.sp, kc, dirn[ti], STOP_A * u.A[np.maximum(kc - 1, 0)], T[ti], None, u.comm)["r"]
    good = np.isfinite(rc)
    counts = np.bincount(ti[good], minlength=len(k))
    return res, rc[good], counts


def unit_trades(u: V.Unit, side: str, ii: int) -> tuple:
    sg = signals(u.t, u.A)[side]
    if len(sg["k"]) == 0:
        return pd.DataFrame(), np.zeros(0), np.zeros(0, np.int64)
    res, cand, counts = simulate_side(u, sg, side)
    df = pd.DataFrame({"inst": ii, "symbol": u.symbol, "t_entry": u.t[sg["k"]], "ym": sg["ym"], "T": sg["T"],
                       "r": res["r"], "reason": res["reason"], "gapfill": res["gap"]})
    keep = np.isfinite(df["r"].to_numpy()) & (counts > 0)
    cand_keep = np.repeat(keep, counts)
    return df[keep].reset_index(drop=True), cand[cand_keep], counts[keep]


def evaluate(df, cand, counts, boundary: int, cell_id: int, side_id: int) -> list:
    rows = []
    t = df["t_entry"].to_numpy()
    pm = {"A": t < boundary, "B": t >= boundary, "all": np.ones(len(df), bool)}
    for pi, p in enumerate(PARTS):
        m = pm[p]
        s = V.trade_stats(df["r"].to_numpy()[m], df["ym"].to_numpy()[m], df["inst"].to_numpy()[m])
        row = {"part": p, **s}
        if m.sum() >= 2:
            keep = np.repeat(m, counts)
            means, ts = B.random_sets(cand[keep], counts[m], df["ym"].to_numpy()[m], N_SETS, [SEED, cell_id, side_id, pi])
            row.update({"rand_mean_r": float(np.nanmean(means)), "rand_mean_p05": float(np.nanpercentile(means, 5)),
                        "rand_mean_p95": float(np.nanpercentile(means, 95)), "pct_mean_r": V.pctile(means, row["mean_r"]),
                        "rand_t_p05": float(np.nanpercentile(ts, 5)) if np.isfinite(ts).any() else np.nan,
                        "rand_t_p95": float(np.nanpercentile(ts, 95)) if np.isfinite(ts).any() else np.nan,
                        "pct_t": V.pctile(ts, row["t_sums"])})
        rows.append(row)
    return rows


def worker(task: dict) -> dict:
    cell = task["cell"]
    units, errors, bnd, how, share = V.prep_cell(cell, task.get("limit", 0))
    if not units:
        return {"errors": errors, "rows": [], "years": [], "series": [], "info": None}
    rows, years, series = [], [], []
    for si, side in enumerate(SIDES):
        parts, cands, cnts, nmiss = [], [], [], 0
        for ii, u in enumerate(units):
            df, cand, counts = unit_trades(u, side, ii)
            if side == "short":
                nmiss += signals(u.t, u.A)["short"]["n_missing"]
            if len(df):
                parts.append(df)
                cands.append(cand)
                cnts.append(counts)
        if not parts:
            continue
        df = pd.concat(parts, ignore_index=True)
        cand, counts = np.concatenate(cands), np.concatenate(cnts)
        for r in evaluate(df, cand, counts, bnd, task["cell_id"], si):
            rows.append({"tf": "D1", "track": cell["track"], "group": cell["group"], "side": side,
                         "placebo": (cell["track"], cell["group"]) == PLACEBO, "n_months_no_entry_bar": nmiss, **r})
        df["year"] = pd.to_datetime(df["t_entry"].to_numpy(np.int64), unit="s").year
        for y, d in df.groupby("year"):
            r = d["r"].to_numpy()
            years.append({"tf": "D1", "track": cell["track"], "group": cell["group"], "side": side, "year": int(y),
                          "part": "A" if d["t_entry"].max() < bnd else ("B" if d["t_entry"].min() >= bnd else "A/B"),
                          "n": len(r), "mean_r": float(r.mean()),
                          "win_rate": float((r > 0).mean())})
        s = df[["t_entry", "symbol", "r"]].copy()
        s["tf"], s["track"], s["group"], s["side"] = "D1", cell["track"], cell["group"], side
        series.append(s)
    info = {"tf": "D1", "track": cell["track"], "group": cell["group"], "n_instruments": len(units),
            "boundary_epoch": bnd, "boundary_rule": how, "share_bars_before_fixed_date": share,
            "t_first": int(min(u.t[0] for u in units)), "t_last": int(max(u.t[-1] for u in units)),
            "n_spread_only": int(sum(not u.known_comm for u in units))}
    return {"errors": errors, "rows": rows, "years": years, "series": series, "info": info}
