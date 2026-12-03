# -*- coding: utf-8 -*-
"""Session gaps on M15 bars (programme v1.29 s3x). Break = pause of more than 45 minutes between the END of a bar and the open of the next one (diff of open
times - 900 s > 2700 s); weekend break = pause of more than 40 hours, every other break is a "daily" break (incl. holidays). g = open of the first bar after the
break - close of the last bar before it. A = ATR(14) (Wilder) of daily bars built from the instrument's own M15 bars, server-day boundary (t // 86400), COMPLETED
DAYS ONLY: a break in server day d uses the ATR through the last existing day before d. r = g / A rounded to 10 decimals; bands B0..B4 as s3t.
Session = the bars between two consecutive breaks. Nothing here looks at a bar after the first bar of the break except the fill / excursion windows of the map,
which are outcomes, never inputs of a classification."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_gaps import gaps as G

STEP = 900
BREAK_PAUSE = 45 * 60
WEEKEND_PAUSE = 40 * 3600
DAY = 86400
SESSIONS = 5
HOR_BARS = (1, 4, 16)
HNAMES = ("bars1", "bars4", "bars16", "nextbreak", "sess5")


def find_breaks(t: np.ndarray):
    """(indices j of the first bar after each break, pause in seconds). pause = open[j] - open[j-1] - 900."""
    t = np.asarray(t, np.int64)
    if len(t) < 2:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    pause = np.diff(t) - STEP
    idx = np.nonzero(pause > BREAK_PAUSE)[0] + 1
    return idx.astype(np.int64), pause[idx - 1]


def sessions(n: int, brk: np.ndarray) -> np.ndarray:
    """send[s] = index of the last bar of session s (session 0 before the first break, session k + 1 after break k)."""
    return np.r_[brk - 1, n - 1].astype(np.int64)


def daily_bars(t, o, h, l, c) -> dict:
    day = np.asarray(t, np.int64) // DAY
    days, first = np.unique(day, return_index=True)
    last = np.r_[first[1:] - 1, len(t) - 1]
    return {"day": days, "o": o[first], "h": np.maximum.reduceat(h, first), "l": np.minimum.reduceat(l, first), "c": c[last]}


def daily_atr_for_bars(t, o, h, l, c, idx) -> np.ndarray:
    """A for the bars ``idx``: Wilder ATR(14) of the daily bars through the last EXISTING day before the server day of the bar. NaN while undefined."""
    d = daily_bars(t, o, h, l, c)
    atr = G.atr14(d["h"], d["l"], d["c"])
    kd = np.searchsorted(d["day"], np.asarray(t, np.int64)[idx] // DAY)
    return np.where(kd >= 1, atr[np.maximum(kd - 1, 0)], np.nan)


def break_arrays(t, o, h, l, c) -> dict:
    """Per break: j, send of its session, weekend flag, cprev, A, r, dir, band (-1 below 0.1 A... dir 0 = ordinary)."""
    n = len(t)
    brk, pause = find_breaks(t)
    sess = sessions(n, brk)
    A = daily_atr_for_bars(t, o, h, l, c, brk) if len(brk) else np.zeros(0)
    cprev = c[brk - 1] if len(brk) else np.zeros(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.round((o[brk] - cprev) / A, 10) if len(brk) else np.zeros(0)
    valid = np.isfinite(r) & (A > 0)
    direction = np.where(valid & (r >= G.EDGE), 1, np.where(valid & (r <= -G.EDGE), -1, 0)).astype(np.int8)
    band = np.where(direction != 0, G.band_of(np.abs(np.where(valid, r, 0.0))), -1).astype(np.int8)
    return {"j": brk, "pause": pause, "weekend": pause > WEEKEND_PAUSE, "send": sess, "cprev": cprev, "A": A, "r": r, "valid": valid, "dir": direction, "band": band,
            "n": n}


@nb.njit(cache=True)
def _fill_adv(o, h, l, j, s_end_arr, k0, win_end, cprev, d):
    """First fill offset in [j, win_end] (-1 none), adverse move before the fill bar (or to the window end when unfilled), and through the fill bar."""
    fill = -1
    adv_b = 0.0
    adv_i = 0.0
    for i in range(j, win_end + 1):
        if d > 0:
            a = h[i] - o[j]
            hit = l[i] <= cprev
        else:
            a = o[j] - l[i]
            hit = h[i] >= cprev
        if a < 0.0:
            a = 0.0
        if a > adv_i:
            adv_i = a
        if hit:
            fill = i - j
            break
        if a > adv_b:
            adv_b = a
    if fill < 0:
        adv_b = adv_i
    return fill, adv_b, adv_i


@nb.njit(cache=True)
def _excursion(o, h, l, j, e):
    lo = l[j]
    hi = h[j]
    for i in range(j + 1, e + 1):
        if l[i] < lo:
            lo = l[i]
        if h[i] > hi:
            hi = h[i]
    return o[j] - lo, hi - o[j]


def window_ends(b: dict) -> dict:
    """End index (inclusive) of each horizon window of every break and whether the 5-session window is complete (the last session of the data is incomplete)."""
    j, send = b["j"], b["send"]
    nbrk = len(j)
    s = np.arange(nbrk) + 1                                      # session after break k
    se = send[np.minimum(s, len(send) - 1)]
    ends = {"bars1": np.minimum(j, se), "bars4": np.minimum(j + 3, se), "bars16": np.minimum(j + 15, se), "nextbreak": se}
    s5 = s + SESSIONS - 1
    complete = s5 <= len(send) - 2                                # the 5th session must itself end with a break
    ends["sess5"] = np.where(complete, send[np.minimum(s5, len(send) - 1)], -1)
    return {"ends": ends, "complete": complete, "sess_len": se - j + 1}


def break_records(t, o, h, l, c, symbol: str = "") -> pd.DataFrame:
    """One row per break with a valid A: dir (-1, 0 ordinary, +1), band, weekend, open move (c - o of the first bar) / A, and for gaps (dir != 0) with a complete
    5-session window: fill offset, adverse moves, window flags; for ordinary breaks the excursions that serve the control."""
    t, o, h, l, c = (np.ascontiguousarray(x) for x in (np.asarray(t, np.int64), np.asarray(o, float), np.asarray(h, float), np.asarray(l, float), np.asarray(c, float)))
    b = break_arrays(t, o, h, l, c)
    j = b["j"]
    if not len(j):
        return pd.DataFrame()
    w = window_ends(b)
    m = len(j)
    rows = {"t": t[j], "year": pd.to_datetime(t[j], unit="s").year.to_numpy(), "weekend": b["weekend"], "dir": b["dir"], "band": b["band"], "valid": b["valid"],
            "absr": np.abs(np.where(b["valid"], b["r"], 0.0)), "A": b["A"], "gap": np.abs(o[j] - b["cprev"]), "complete": w["complete"], "sess_len": w["sess_len"]}
    with np.errstate(invalid="ignore", divide="ignore"):
        rows["open_move_A"] = (c[j] - o[j]) / b["A"]
    fill = np.full(m, -2, np.int64)
    adv_b = np.full(m, np.nan)
    adv_i = np.full(m, np.nan)
    ex = {nm: np.full((m, 2), np.nan) for nm in HNAMES}
    for k in range(m):
        if not (b["valid"][k] and w["complete"][k]):
            continue
        if b["dir"][k] != 0:
            f, ab, ai = _fill_adv(o, h, l, int(j[k]), send_dummy, 0, int(w["ends"]["sess5"][k]), float(b["cprev"][k]), int(b["dir"][k]))
            fill[k], adv_b[k], adv_i[k] = f, ab, ai
        else:
            for nm in HNAMES:
                dn, up = _excursion(o, h, l, int(j[k]), int(w["ends"][nm][k]))
                ex[nm][k] = (dn / b["A"][k], up / b["A"][k])
    rows["fill"] = fill
    rows["adv_before"], rows["adv_through"] = adv_b, adv_i
    for nm in HNAMES:
        rows["exc_dn_" + nm], rows["exc_up_" + nm] = ex[nm][:, 0], ex[nm][:, 1]
    df = pd.DataFrame(rows)
    df = df[df["valid"]].reset_index(drop=True)
    df["symbol"] = symbol
    return df


send_dummy = np.zeros(1, np.int64)


def add_controls(df: pd.DataFrame) -> pd.DataFrame:
    """Control share per gap and horizon: the share of ordinary breaks (|g| < 0.1 A, same instrument, same break type, complete window) whose excursion from the open
    in the filling direction over the same window reaches |g| in A. Columns ctl_<horizon>."""
    df = df.copy()
    for nm in HNAMES:
        df["ctl_" + nm] = np.nan
    ordm = (df["dir"] == 0) & df["complete"]
    for wk in (False, True):
        base = ordm & (df["weekend"] == wk)
        for nm in HNAMES:
            dn = np.sort(df.loc[base, "exc_dn_" + nm].to_numpy(float))
            up = np.sort(df.loc[base, "exc_up_" + nm].to_numpy(float))
            for d, arr in ((1, dn), (-1, up)):
                m = (df["dir"] == d) & df["complete"] & (df["weekend"] == wk)
                if len(arr) and m.any():
                    df.loc[m, "ctl_" + nm] = 1.0 - np.searchsorted(arr, df.loc[m, "absr"].to_numpy(float) - 1e-9, side="left") / len(arr)
    return df
