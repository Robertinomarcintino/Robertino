# -*- coding: utf-8 -*-
"""s3as: the volume spike before the close and the next session, on 1-minute (bid) bars.
Definitions: library/00_phase3_programme_addendum10.md section 3as; readings: research/p3_settle/readings.txt (RD-n numbers in the comments).
Pure functions on arrays (t = epoch seconds, strictly increasing, o/h/l/c bid prices, v = tick volume); S / E = first / last array index of a session; Lt = L = t[E] + 60."""
from __future__ import annotations

import numpy as np
import pandas as pd
import numba as nb
from numpy.lib.stride_tricks import sliding_window_view

MIN_BARS = 300                    # RD-1
WIN_FAR, WIN_NEAR = 150 * 60, 20 * 60      # spike window: open time in [L-150 min, L-20 min]
NPREV_RV = 60
BUF = 0.05                        # stop buffer in D
SA_MULT = 0.5
RULES = ("DC", "DP", "DH")        # counted direction rules; DD = control (part 1 only)
STOPS = ("SW", "SS", "SA")
EXITS = ("XC", "XO")
R_TIME, R_STOP, R_GAP = 0, 1, 2


def sign(x) -> int:
    return 0 if (x is None or not np.isfinite(x) or x == 0) else (1 if x > 0 else -1)


# ------------------------------------------------------------------------------------------ bars of a session
def find_bar(t, S, E, when) -> int:
    """index of the bar of the session that opens exactly at `when`, else -1."""
    k = S + int(np.searchsorted(t[S:E + 1], when))
    return k if (k <= E and t[k] == when) else -1


def spike_bar(t, v, S, E, Lt) -> int:
    """P: the bar with the highest tick volume among the bars whose open time lies in [L-150 min, L-20 min] (borders included), the earliest if tied; -1 if the window is empty."""
    ts = t[S:E + 1]
    lo = S + int(np.searchsorted(ts, Lt - WIN_FAR, side="left"))
    hi = S + int(np.searchsorted(ts, Lt - WIN_NEAR, side="right"))
    if hi <= lo:
        return -1
    return lo + int(np.argmax(v[lo:hi]))          # argmax returns the first maximum


def rv_of(v, S, p) -> float:
    """RV = volume of P / median volume of the 60 bars (array neighbours) before it in the session; nan when fewer than 60 or a median of 0."""
    if p - S < NPREV_RV:
        return np.nan
    m = float(np.median(v[p - NPREV_RV:p]))
    return float(v[p] / m) if m > 0 else np.nan


def directions(t, o, c, S, E, p, Lt) -> dict:
    """DC, DP, DH, DD in {-1, 0, +1} (0 = none) and the raw cluster move c[P+1] - o[P-1] (nan if undefined); b3 = index of the bar that opens at L-3 min (-1 if none)."""
    out = {"DC": 0, "DP": 0, "DH": 0, "DD": 0, "cluster": np.nan, "b3": -1}
    out["DP"] = sign(c[p] - o[p])
    b3 = find_bar(t, S, E, Lt - 180)
    out["b3"] = b3
    if p - 1 >= S and p + 1 <= E:
        out["cluster"] = float(c[p + 1] - o[p - 1])
        out["DC"] = sign(out["cluster"])
    if b3 >= 0:
        out["DD"] = sign(c[b3] - o[S])
        if p - 1 >= S:
            out["DH"] = sign(c[b3] - o[p - 1])
    return out


def entry_index(t, S, E, Lt) -> int:
    """the bar that opens at L-2 min, else the bar that opens at L-1 min, else -1."""
    k = find_bar(t, S, E, Lt - 120)
    return k if k >= 0 else find_bar(t, S, E, Lt - 60)


# ------------------------------------------------------------------------------------------ stops
def swing_index(x, S, e, ref, high=True) -> int:
    """array index of the last swing high (high=True: x = highs, strictly above the 5 bars before and the 5 after, all in the session and completed before the entry bar e, and above `ref`)
    or the last swing low (high=False: strictly below, and below `ref`). -1 when there is none."""
    seg = x[S:e]
    if len(seg) < 11:
        return -1
    w = sliding_window_view(seg, 11)
    cen = w[:, 5]
    oth = np.concatenate([w[:, :5], w[:, 6:]], axis=1)
    if high:
        ok = (cen > oth.max(axis=1)) & (cen > ref)
    else:
        ok = (cen < oth.min(axis=1)) & (cen < ref)
    j = np.flatnonzero(ok)
    return int(S + j[-1] + 5) if len(j) else -1


def last_swing(x, S, e, ref, high=True) -> float:
    """price of the swing found by swing_index; nan when there is none."""
    k = swing_index(x, S, e, ref, high)
    return float(x[k]) if k >= 0 else np.nan


def levels(h, l, o, S, e) -> dict:
    """everything the stop rules need, known at the open of the entry bar e: session extremes over [S, e) and the last swing high / low relative to the bid open of the entry bar."""
    ref = float(o[e])
    kh, kl = swing_index(h, S, e, ref, True), swing_index(l, S, e, ref, False)
    return {"ses_hi": float(h[S:e].max()), "ses_lo": float(l[S:e].min()),
            "sw_hi": float(h[kh]) if kh >= 0 else np.nan, "sw_lo": float(l[kl]) if kl >= 0 else np.nan, "sw_hi_k": kh, "sw_lo_k": kl}


def stop_level(kind, side, fill, D, lv) -> float:
    """stop price for a position of `side` (+1 long, -1 short) with fill price `fill`; D = daily ATR at the entry session."""
    if kind == "SA":
        return fill - side * SA_MULT * D
    if kind == "SS":
        return lv["ses_hi"] + BUF * D if side < 0 else lv["ses_lo"] - BUF * D
    if kind == "SW":
        if side < 0:
            b = lv["sw_hi"] if np.isfinite(lv["sw_hi"]) else lv["ses_hi"]
            return b + BUF * D
        b = lv["sw_lo"] if np.isfinite(lv["sw_lo"]) else lv["ses_lo"]
        return b - BUF * D
    raise ValueError(kind)


# ------------------------------------------------------------------------------------------ exits
def exit_indices(t, nS, nE, Ln) -> tuple:
    """(xC, xO, fallback_C, fallback_O, short_next) for the next session [nS, nE] with close Ln. RD-1 / RD-11."""
    nb_ = nE - nS + 1
    if nb_ < MIN_BARS:
        return nE, nE, False, False, True
    ts = t[nS:nE + 1]
    k = int(np.searchsorted(ts, Ln - 300, side="right")) - 1          # last bar with open <= L'-5 min
    xC = nS + max(k, 0)
    fbC = bool(t[xC] != Ln - 300)
    k2 = int(np.searchsorted(ts, ts[0] + 3600, side="left"))          # first bar with open >= first + 60 min
    if k2 >= len(ts):
        xO, fbO = nE, True
    else:
        xO = nS + k2
        fbO = bool(t[xO] != ts[0] + 3600)
    return xC, xO, fbC, fbO, False


@nb.njit(cache=True)
def run_trade(o, h, l, sp, e, x, side, stop):
    """bars e .. x-1 are checked for the stop (stop first, entry bar included); then a time exit at the open of bar x. Returns (exit index, exit price, reason 0 time / 1 stop / 2 gap over the stop).
    Long: bid low <= stop, fill min(stop, open). Short: ask high (high + spread) >= stop, fill max(stop, open + spread). Time exit: long at the bid open, short at the ask (open + spread)."""
    for j in range(e, x):
        if side > 0:
            if l[j] <= stop:
                if o[j] < stop:
                    return j, o[j], 2
                return j, stop, 1
        else:
            if h[j] + sp[j] >= stop:
                ao = o[j] + sp[j]
                if ao > stop:
                    return j, ao, 2
                return j, stop, 1
    if side > 0:
        return x, o[x], 0
    return x, o[x] + sp[x], 0


def wr(a, dtype=np.float64):
    return np.array(a, dtype=dtype, copy=True, order="C")


# ------------------------------------------------------------------------------------------ session table
def build_sessions(t, o, h, l, c, v, atr14) -> pd.DataFrame:
    """One row per session of the data (all sizes). `status`: 'ok' (tradable), 'short' (< 300 bars), 'no_D' (one of the first 14 valid sessions), 'no_spike', 'no_next' (last session of the data).
    Columns for tradable and non-tradable valid sessions: S, E, n, Lt, date (days), D, p, rv, DC, DP, DH, DD, cluster, e, next session and exit indices."""
    from research.common import m1loader
    sid, first, last = m1loader.sessions(t)
    n = last - first + 1
    ns = len(first)
    valid = n >= MIN_BARS
    qv = np.flatnonzero(valid)
    dO = np.array([o[first[q]] for q in qv])
    dH = np.array([h[first[q]:last[q] + 1].max() for q in qv])
    dL = np.array([l[first[q]:last[q] + 1].min() for q in qv])
    dC = np.array([c[last[q]] for q in qv])
    dD = atr14(dH, dL, dC)
    Dq = np.full(ns, np.nan)
    for k, q in enumerate(qv):
        if k >= 1:
            Dq[q] = dD[k - 1]                         # ATR through the previous valid session only (RD-2)
    rows = []
    for q in range(ns):
        S, E = int(first[q]), int(last[q])
        r = {"q": q, "S": S, "E": E, "n": int(n[q]), "Lt": int(t[E] + 60), "date": int(t[E] // 86400), "D": float(Dq[q]), "status": "ok",
             "p": -1, "rv": np.nan, "DC": 0, "DP": 0, "DH": 0, "DD": 0, "cluster": np.nan, "b3": -1, "e": -1,
             "nS": -1, "nE": -1, "Ln": -1, "xC": -1, "xO": -1, "fbC": False, "fbO": False, "short_next": False, "p2": -1}
        if not valid[q]:
            r["status"] = "short"
            rows.append(r)
            continue
        p = spike_bar(t, v, S, E, r["Lt"])
        if p >= 0:
            r["p"] = p
            r["rv"] = rv_of(v, S, p)
            d = directions(t, o, c, S, E, p, r["Lt"])
            r.update({k: d[k] for k in ("DC", "DP", "DH", "DD", "cluster", "b3")})
        r["e"] = entry_index(t, S, E, r["Lt"])
        if q + 1 < ns:
            nS, nE = int(first[q + 1]), int(last[q + 1])
            xC, xO, fbC, fbO, sh = exit_indices(t, nS, nE, int(t[nE] + 60))
            r.update({"nS": nS, "nE": nE, "Ln": int(t[nE] + 60), "xC": xC, "xO": xO, "fbC": fbC, "fbO": fbO, "short_next": sh})
            if valid[q + 1]:
                r["p2"] = spike_bar(t, v, nS, nE, int(t[nE] + 60))
        if not np.isfinite(r["D"]) or not r["D"] > 0:
            r["status"] = "no_D"
        elif p < 0:
            r["status"] = "no_spike"
        elif q + 1 >= ns:
            r["status"] = "no_next"
        elif r["e"] < 0:
            r["status"] = "no_entry"
        rows.append(r)
    return pd.DataFrame(rows)


def add_levels(tab, h, l, o) -> pd.DataFrame:
    """ses_hi, ses_lo, sw_hi, sw_lo for every tradable session (nan elsewhere)."""
    cols = {k: np.full(len(tab), np.nan) for k in ("ses_hi", "ses_lo", "sw_hi", "sw_lo", "sw_hi_k", "sw_lo_k")}
    for i, r in enumerate(tab.itertuples(index=False)):
        if r.status != "ok":
            continue
        lv = levels(h, l, o, r.S, r.e)
        for k in cols:
            cols[k][i] = lv[k]
    return tab.assign(**cols)


# ------------------------------------------------------------------------------------------ simulation of every session, one (stop, exit, side, cost) at a time
def simulate(o, h, l, sp, comm, tab, stop_kind, exit_kind, side) -> dict:
    """Arrays aligned with `tab` (only status 'ok' rows are simulated). `sp` = spread per bar in price units (zeros for the zero-cost pass); comm = round-trip commission in price units.
    valid False = stop not beyond the fill (RD-8). R = (side * (exit price - fill) - comm) / |fill - stop|."""
    n = len(tab)
    out = {k: np.full(n, np.nan) for k in ("fill", "stop", "dist", "xpx", "R", "pnl")}
    out["ix"] = np.full(n, -1, np.int64)
    out["reason"] = np.full(n, -1, np.int8)
    out["valid"] = np.zeros(n, bool)
    xs = tab["xC"].to_numpy() if exit_kind == "XC" else tab["xO"].to_numpy()
    st = tab["status"].to_numpy()
    for i in np.flatnonzero(st == "ok"):
        e, x, D = int(tab["e"].iat[i]), int(xs[i]), float(tab["D"].iat[i])
        fill = o[e] + sp[e] if side > 0 else o[e]
        lv = {k: float(tab[k].iat[i]) for k in ("ses_hi", "ses_lo", "sw_hi", "sw_lo")}
        stop = stop_level(stop_kind, side, fill, D, lv)
        dist = side * (fill - stop)
        out["fill"][i], out["stop"][i] = fill, stop
        if not dist > 0 or x <= e:
            continue
        j, px, rs = run_trade(o, h, l, sp, e, x, side, stop)
        pnl = side * (px - fill)
        out["valid"][i] = True
        out["dist"][i], out["ix"][i], out["xpx"][i], out["reason"][i], out["pnl"][i] = dist, j, px, rs, pnl
        out["R"][i] = (pnl - comm) / dist
    return out
