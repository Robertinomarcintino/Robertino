# -*- coding: utf-8 -*-
"""s3at: stops, targets and break-even stops after the entry at the close (addendum 11, section 3at). Readings: research/p3_settle/readings_3at.txt (RT-n).
Sessions, D, spike bar, DC, entry bar, SW / SS levels, XC and the cost model are those of s3as (settle.py, common_st.py); this file only adds the trade engine with a target and a break-even stop,
vectorised stop levels, and the bid-path statistics (MFE / MAE, first passage) of part 1."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_settle import settle as ST

BUF = ST.BUF
FIXED_K = {"F025": 0.25, "F050": 0.5, "F075": 0.75, "F100": 1.0, "F150": 1.5}
STOPS = ("SW", "SS", "F025", "F050", "F075", "F100", "F150")
TARGETS = {"T0": 0.0, "T050": 0.5, "T100": 1.0, "T200": 2.0}
BES = {"B0": 0.0, "B025": 0.25, "B050": 0.5}
LEVELS = (0.1, 0.2, 0.3, 0.5, 0.75, 1.0)          # X and Y of the first-passage table
LARGE = 0.15
# exit reasons (RT-8)
X_TIME, X_STOP, X_GAP, X_TARGET, X_BE, X_BEGAP = 0, 1, 2, 3, 4, 5
LOC = ("before_close", "gap", "first_hour", "later")
INF = 1 << 30


# ------------------------------------------------------------------------------------------ engine
@nb.njit(cache=True)
def run_trade_at(o, h, l, c, sp, e, x, side, fill, stop, target, be_trig):
    """One trade. Bars e .. x-1 are scanned (the entry bar included); a time exit at the open of bar x (long: bid, short: ask = open + spread).
    stop = initial stop price (beyond the fill), target = price (nan: none), be_trig = break-even trigger distance in price units (<= 0: none).
    Order inside a bar: the effective stop (initial or break-even, as set at the end of the previous bar) is checked first, then the target; the break-even test uses the CLOSE of the completed bar and acts from the next bar.
    Returns (exit index, exit price, reason, ambiguous): reason 0 time, 1 stop, 2 gap over the stop, 3 target, 4 break-even stop, 5 gap over the break-even stop;
    ambiguous = 1 when the trade is ended by a stop in a bar in which the target was also reached."""
    cur = stop
    be_on = False
    be_done = be_trig <= 0.0
    has_t = np.isfinite(target)
    for j in range(e, x):
        if side > 0:
            if l[j] <= cur:
                amb = 1 if (has_t and h[j] >= target) else 0
                if o[j] < cur:
                    return j, o[j], (5 if be_on else 2), amb
                return j, cur, (4 if be_on else 1), amb
            if has_t and h[j] >= target:
                return j, max(target, o[j]), 3, 0
        else:
            if h[j] + sp[j] >= cur:
                amb = 1 if (has_t and l[j] + sp[j] <= target) else 0
                ao = o[j] + sp[j]
                if ao > cur:
                    return j, ao, (5 if be_on else 2), amb
                return j, cur, (4 if be_on else 1), amb
            if has_t and l[j] + sp[j] <= target:
                return j, min(target, o[j] + sp[j]), 3, 0
        if not be_done:
            if side * (c[j] - fill) >= be_trig:
                be_done = True
                if (side > 0 and fill > cur) or (side < 0 and fill < cur):
                    cur = fill
                    be_on = True
    if side > 0:
        return x, o[x], 0, 0
    return x, o[x] + sp[x], 0, 0


@nb.njit(cache=True)
def run_many(o, h, l, c, sp, e_arr, x_arr, side, fill, stop, target, be_trig, valid):
    n = len(e_arr)
    ix = np.full(n, -1, np.int64)
    px = np.full(n, np.nan)
    rs = np.full(n, -1, np.int8)
    am = np.zeros(n, np.int8)
    for i in range(n):
        if valid[i]:
            a, b, r, m = run_trade_at(o, h, l, c, sp, e_arr[i], x_arr[i], side, fill[i], stop[i], target[i], be_trig[i])
            ix[i], px[i], rs[i], am[i] = a, b, r, m
    return ix, px, rs, am


def stop_levels(kind, side, fill, D, ses_hi, ses_lo, sw_hi, sw_lo) -> np.ndarray:
    """vector version of settle.stop_level for the 3at stops (SW, SS, F025 .. F150). All arrays aligned over sessions."""
    if kind in FIXED_K:
        return fill - side * FIXED_K[kind] * D
    if kind.startswith("FX"):                                  # any fixed distance k D (part 1, gap past the stop)
        return fill - side * float(kind[2:]) * D
    if kind == "SS":
        return ses_hi + BUF * D if side < 0 else ses_lo - BUF * D
    if kind == "SW":
        if side < 0:
            return np.where(np.isfinite(sw_hi), sw_hi, ses_hi) + BUF * D
        return np.where(np.isfinite(sw_lo), sw_lo, ses_lo) - BUF * D
    raise ValueError(kind)


def simulate_at(o, h, l, c, sp, comm, tab, stop_kind, tgt_k, be_k, side) -> dict:
    """Every session of `tab` with status 'ok' traded on `side` (+1 / -1): fill (ask for a long, bid open for a short), stop, optional target tgt_k * D from the fill, break-even trigger be_k * D, exit XC.
    sp = spread per bar in price units (zeros for the zero-cost pass), comm = round-trip commission in price units. valid False = stop not beyond the fill (RD-8) or exit not after the entry.
    R = (pnl - comm) / dist, pnl = side * (exit - fill), dist = side * (fill - stop)."""
    n = len(tab)
    ok = (tab["status"] == "ok").to_numpy()
    e = np.where(ok, tab["e"].to_numpy(), 0).astype(np.int64)
    x = np.where(ok, tab["xC"].to_numpy(), 0).astype(np.int64)
    D = tab["D"].to_numpy(float)
    fill = o[e] + sp[e] if side > 0 else o[e].copy()
    stop = stop_levels(stop_kind, side, fill, D, *(tab[k].to_numpy(float) for k in ("ses_hi", "ses_lo", "sw_hi", "sw_lo")))
    dist = side * (fill - stop)
    valid = ok & (dist > 0) & (x > e)
    target = fill + side * tgt_k * D if tgt_k > 0 else np.full(n, np.nan)
    be = be_k * D
    ix, px, rs, am = run_many(o, h, l, c, sp, e, x, side, fill, stop, target, be, valid)
    pnl = np.where(valid, side * (px - fill), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.where(valid, (pnl - comm) / dist, np.nan)
    return {"fill": np.where(ok, fill, np.nan), "stop": np.where(ok, stop, np.nan), "dist": np.where(valid, dist, np.nan), "xpx": np.where(valid, px, np.nan), "R": R, "pnl": pnl, "ix": ix,
            "reason": rs, "amb": am, "valid": valid}


# ------------------------------------------------------------------------------------------ part 1: bid path statistics
@nb.njit(cache=True)
def path_stats(h, l, o, t, e, x, nS, E, side, ref, thr_up, thr_dn):
    """One trade, bid path from the reference price `ref` (RT-3). Points in order: bars e .. x-1 (high / low), then the open of bar x. The open of bar nS is an extra point before that bar's own range (class 'gap').
    Returns mfe, mae (price units, not floored), location class of each (0 before_close, 1 gap, 2 first_hour, 3 later), first position (bar index) at which favourable >= thr_up[k] and adverse >= thr_dn[k] (INF if never),
    and the number of bars (positions). Position of the exit point is x."""
    nu, nd = len(thr_up), len(thr_dn)
    fu = np.full(nu, INF, np.int64)
    fd = np.full(nd, INF, np.int64)
    mfe, mae = -1e300, -1e300
    lm, la = 0, 0
    hour_end = t[nS] + 3600
    for j in range(e, x + 1):
        if j < x:
            hi, lo = h[j], l[j]
        else:
            hi, lo = o[x], o[x]
        if side > 0:
            fav, adv = hi - ref, ref - lo
        else:
            fav, adv = ref - lo, hi - ref
        cls = 0 if j <= E else (2 if t[j] < hour_end else 3)
        if j == nS:
            go = o[nS]
            gf = side * (go - ref)
            ga = -gf
            if gf > mfe:
                mfe, lm = gf, 1
            if ga > mae:
                mae, la = ga, 1
        if fav > mfe:
            mfe, lm = fav, cls
        if adv > mae:
            mae, la = adv, cls
        for k in range(nu):
            if fu[k] == INF and fav >= thr_up[k]:
                fu[k] = j
        for k in range(nd):
            if fd[k] == INF and adv >= thr_dn[k]:
                fd[k] = j
    return mfe, mae, lm, la, fu, fd


@nb.njit(cache=True)
def path_many(h, l, o, t, e_arr, x_arr, nS_arr, E_arr, side_arr, ref_arr, D_arr, lv_up, lv_dn, valid):
    n = len(e_arr)
    mfe = np.full(n, np.nan)
    mae = np.full(n, np.nan)
    lm = np.full(n, -1, np.int8)
    la = np.full(n, -1, np.int8)
    FU = np.full((n, len(lv_up)), INF, np.int64)
    FD = np.full((n, len(lv_dn)), INF, np.int64)
    for i in range(n):
        if valid[i]:
            a, b, c1, c2, fu, fd = path_stats(h, l, o, t, e_arr[i], x_arr[i], nS_arr[i], E_arr[i], side_arr[i], ref_arr[i], lv_up * D_arr[i], lv_dn * D_arr[i])
            mfe[i], mae[i], lm[i], la[i] = a / D_arr[i], b / D_arr[i], c1, c2
            FU[i, :], FD[i, :] = fu, fd
    return mfe, mae, lm, la, FU, FD


def passage_outcome(FU, FD):
    """codes per trade x X x Y: 1 = +X first, 2 = -Y first (a tie in the same bar counts as -Y first, RT-4), 0 = neither; amb = 1 where both were first reached in the same bar.
    FU: (n, nX) first positions, FD: (n, nY)."""
    u = FU[:, :, None]
    d = FD[:, None, :]
    up = (u < d)
    dn = (d < INF) & (d <= u)
    out = np.where(up, 1, np.where(dn, 2, 0)).astype(np.int8)
    amb = ((u == d) & (u < INF)).astype(np.int8)
    return out, amb
