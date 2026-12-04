# -*- coding: utf-8 -*-
"""s3au: seven exits on the settlement-spike entry (addendum 12, section 3au). Readings: research/p3_settle/readings_3au.txt (RU-n).
Entry, sessions, D, SS / F100 stops, XC and the cost model are those of s3as / s3at (settle.py, settle_at.py, common_st.py). This file adds: M15 bars from M1, completed-bar decisions
(channel, ATR trail, the owner's CZ-3.4 trail), swing targets, the horizon H3 and the M1 trade engine with those exits."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_cz34 import features as FT
from research.p3_cz34 import profiles as PF
from research.p3_settle import settle as ST
from research.p3_settle import settle_at as AT

# exit reasons (RU-16): 0 time, 1 stop, 2 gap over the stop, 3 target, 6 channel, 7 trail stop, 8 gap over the trail stop
R_TIME, R_STOP, R_GAP, R_TARGET, R_CHAN, R_TRAIL, R_TRAILGAP = 0, 1, 2, 3, 6, 7, 8
KIND_OF = {0: "time", 1: "stop", 2: "stop", 3: "target", 6: "channel", 7: "trail", 8: "trail"}
KIND_NAMES = ("stop", "target", "channel", "trail", "time")
X1_MIN, X1_FALL, X2_FALL = 0.10, 0.5, 1.0
ATR_MULT = {"X5": 2.0, "X6": 3.0}
CHAN_N = {"X3": 20, "X4": 40}
SW_SIDE = 3                                   # bars on each side of a swing
M15_SEC = 900
H4_SEC = 14400
NAN = float("nan")


# ------------------------------------------------------------------------------------------ M15 / H4 from M1
def resample(t, o, h, l, c, v, sec):
    """bars of `sec` seconds from M1 arrays, bucket t // sec (RU-4): returns (t_bar, o, h, l, c, v, first_m1_index, bar_of_m1)."""
    key = t // sec
    first = np.flatnonzero(np.concatenate(([True], key[1:] != key[:-1])))
    last = np.concatenate((first[1:] - 1, [len(t) - 1]))
    kof = np.repeat(np.arange(len(first), dtype=np.int64), last - first + 1)
    return (key[first] * sec, o[first].copy(), np.maximum.reduceat(h, first), np.minimum.reduceat(l, first), c[last].copy(), np.add.reduceat(np.asarray(v, np.float64), first), first, kof)


def channel_exit_flags(h15, l15, c15, n):
    """(long exit flag, short exit flag) per M15 bar k: long: close < lowest low of the n bars before k; short: close > highest high of the n bars before k (strict, RU-7)."""
    m = len(c15)
    fl = np.zeros(m, bool)
    fs = np.zeros(m, bool)
    for k in range(n, m):
        fl[k] = c15[k] < l15[k - n:k].min()
        fs[k] = c15[k] > h15[k - n:k].max()
    return fl, fs


def swing_flags(h15, l15, w=SW_SIDE):
    """swing high / low flags at bar i: strictly above (below) the w bars before and the w bars after (RU-10)."""
    m = len(h15)
    sh = np.zeros(m, bool)
    sl = np.zeros(m, bool)
    for i in range(w, m - w):
        a = np.concatenate((h15[i - w:i], h15[i + 1:i + 1 + w]))
        b = np.concatenate((l15[i - w:i], l15[i + 1:i + 1 + w]))
        sh[i] = h15[i] > a.max()
        sl[i] = l15[i] < b.min()
    return sh, sl


class M15Data:
    """M15 bars of one symbol (built from its M1 arrays), the channel flags, the swing flags and the port's features (for X7)."""

    def __init__(self, sd, with_features=True):
        self.sym = sd.sym
        (self.t, self.o, self.h, self.l, self.c, self.v, self.first, self.kof) = resample(sd.t, sd.o, sd.h, sd.l, sd.c, sd.v, M15_SEC)
        self.atr = FT.atr14(self.h, self.l, self.c)
        self.chan = {n: channel_exit_flags(self.h, self.l, self.c, n) for n in (20, 40)}
        self.swh, self.swl = swing_flags(self.h, self.l)
        self.swh_idx, self.swl_idx = np.flatnonzero(self.swh), np.flatnonzero(self.swl)
        self.f = None
        self.views = {}
        if with_features:
            ht, ho, hh, hl, hc, hv, _f, _k = resample(sd.t, sd.o, sd.h, sd.l, sd.c, sd.v, H4_SEC)
            hs = FT.htf_series(self.t, "H4", ht, ho, hh, hl, hc)
            prof, _how = PF.profile_of(sd.sym, "commodity")
            self.profile = prof
            self.mintick = float(sd.point)
            self.f = FT.compute(self.t, self.o, self.h, self.l, self.c, self.v, hs, PF.multipliers(prof), self.mintick)
            for s in (1, -1):
                self.views[s] = FT.mirror_view(self.f, s)


# ------------------------------------------------------------------------------------------ the trail paths (stop in force after each completed M15 bar)
@nb.njit(cache=True)
def build_trail_atr(side, fill, stop0, K0, K1, valid, c15, atr15, mult):
    """flat array of the stop in force after each completed M15 bar K0 .. K1 of every valid trade (RU-9), and the offsets. Never looser than the initial stop or an earlier level."""
    n = len(K0)
    off = np.zeros(n + 1, np.int64)
    for i in range(n):
        off[i + 1] = off[i] + ((K1[i] - K0[i] + 1) if valid[i] else 0)
    flat = np.full(off[n], np.nan)
    for i in range(n):
        if not valid[i]:
            continue
        cur = stop0[i]
        peak = np.nan
        for k in range(K0[i], K1[i] + 1):
            ck = c15[k]
            if np.isnan(peak) or (side > 0 and ck > peak) or (side < 0 and ck < peak):
                peak = ck
            a = atr15[k]
            if a == a:
                cand = peak - side * mult * a
                if side * (cand - cur) > 0:
                    cur = cand
            flat[off[i] + k - K0[i]] = cur
    return flat, off


@nb.njit(cache=True)
def _fmax(a, b):
    if a != a or b != b:
        return np.nan
    return a if a > b else b


@nb.njit(cache=True)
def _fmin(a, b):
    if a != a or b != b:
        return np.nan
    return a if a < b else b


@nb.njit(cache=True)
def build_trail_cz34(side, fill, stop0, K0, K1, valid, hi_a, lo_a, cl_a, op_a, emaF_a, emaFU_a, emaFL_a, swL_a, floor_a, dual_a, cp_a, bos_a, rng_a, atr_a, tick):
    """The owner's 5-stage trailing stop (stages 2 .. 5 of strategy.CZ34._manage, adds off, no opposite-signal exit; RU-17), in the frame where the position is a long (arrays from features.mirror_view(f, side)).
    Returns (flat path of the REAL stop price in force after each completed bar K0 .. K1, offsets, number of times stage 2 lowered the stop per trade)."""
    n = len(K0)
    off = np.zeros(n + 1, np.int64)
    for i in range(n):
        off[i + 1] = off[i] + ((K1[i] - K0[i] + 1) if valid[i] else 0)
    flat = np.full(off[n], np.nan)
    lowered = np.zeros(n, np.int64)
    for i in range(n):
        if not valid[i]:
            continue
        ustop = side * stop0[i]
        avg = side * fill[i]
        entry = side * fill[i]
        peak = side * fill[i]
        risk0 = side * (fill[i] - stop0[i])
        be = False
        pushed = False
        pulled = False
        anchor = np.nan
        for k in range(K0[i], K1[i] + 1):
            atr = atr_a[k]
            hi, lo, cl, op = hi_a[k], lo_a[k], cl_a[k], op_a[k]
            rng = rng_a[k]
            peak = _fmax(peak, hi)
            curR = (hi - entry) / risk0
            emaFU, emaFL, emaF = emaFU_a[k], emaFL_a[k], emaF_a[k]
            if not be:
                if curR >= 0.70:
                    pushed = True
                if pushed and (lo <= peak - atr * 0.35 or lo <= emaFU) and lo > ustop:
                    pulled = True
                ph = hi_a[k - 1] if k > 0 else np.nan
                if pulled and cl > op and (cl > ph or cl >= lo + rng * 0.65) and cl > entry + atr * 0.15:
                    pl = lo_a[k - 1] if k > 0 else np.nan
                    floor_ = _fmin(pl, lo) - atr * 0.25
                    new = _fmax(avg + tick * 2, _fmin(floor_, cl - atr * 0.35))
                    if new < ustop:
                        lowered[i] += 1
                    ustop = new
                    be = True
            if bos_a[k] and curR >= 0.80:
                fl = floor_a[k]
                ref = fl if fl == fl else swL_a[k]
                anchor = ref if anchor != anchor else _fmax(anchor, ref)
                trail = _fmax(anchor - atr * 0.65, emaFL - atr * (0.65 * 0.75))
                if trail > ustop:
                    ustop = trail
            cp = cp_a[k]
            if be and cp == cp and cp > avg and cl > emaF:
                hl = _fmin(cp, emaFL) - atr * 0.65
                if hl > ustop:
                    ustop = hl
            if be and curR >= 2.5 and dual_a[k] and (hi - emaF) > atr * 3.2:
                pl = lo_a[k - 1] if k > 0 else np.nan
                cx = _fmax(emaFL, _fmin(pl, lo) - atr * 0.30)
                if cx > ustop:
                    ustop = cx
            flat[off[i] + k - K0[i]] = side * ustop
    return flat, off, lowered


# ------------------------------------------------------------------------------------------ the M1 engine
@nb.njit(cache=True)
def run_trade_au(o, h, l, sp, kof, e, x, side, stop0, target, chan, trail, K0):
    """One trade on M1 bars e .. x-1 (stop first, then the target, inside a bar; the entry bar included), exit at the open of bar x (long: bid, short: ask = open + spread).
    Completed M15 bar k (the next M1 bar j+1 lies in a later M15 bucket): channel decision `chan[k]` -> exit at the open of bar j+1 (RU-5; if j+1 == x the time exit does the same); the stop in force from bar j+1 on = trail[k - K0].
    Returns (exit index, exit price, reason): 0 time, 1 stop, 2 gap over the stop, 3 target, 6 channel, 7 trail stop, 8 gap over the trail stop. A stop whose level differs from the initial one is a trail stop."""
    cur = stop0
    has_t = np.isfinite(target)
    use_c = chan.shape[0] > 0
    use_t = trail.shape[0] > 0
    trailed = False
    for j in range(e, x):
        if side > 0:
            if l[j] <= cur:
                if o[j] < cur:
                    return j, o[j], (8 if trailed else 2)
                return j, cur, (7 if trailed else 1)
            if has_t and h[j] >= target:
                return j, max(target, o[j]), 3
        else:
            if h[j] + sp[j] >= cur:
                ao = o[j] + sp[j]
                if ao > cur:
                    return j, ao, (8 if trailed else 2)
                return j, cur, (7 if trailed else 1)
            if has_t and l[j] + sp[j] <= target:
                return j, min(target, o[j] + sp[j]), 3
        k = kof[j]
        if kof[j + 1] != k:
            if use_c and j + 1 < x and chan[k]:
                if side > 0:
                    return j + 1, o[j + 1], 6
                return j + 1, o[j + 1] + sp[j + 1], 6
            if use_t:
                v = trail[k - K0]
                if v == v:
                    cur = v
                    trailed = cur != stop0
    if side > 0:
        return x, o[x], 0
    return x, o[x] + sp[x], 0


@nb.njit(cache=True)
def run_many_au(o, h, l, sp, kof, e_arr, x_arr, side, stop, target, chan, trail_flat, trail_off, K0, use_trail, valid):
    n = len(e_arr)
    ix = np.full(n, -1, np.int64)
    px = np.full(n, np.nan)
    rs = np.full(n, -1, np.int8)
    for i in range(n):
        if valid[i]:
            tr = trail_flat[trail_off[i]:trail_off[i + 1]]
            a, b, r = run_trade_au(o, h, l, sp, kof, e_arr[i], x_arr[i], side, stop[i], target[i], chan, tr, K0[i])
            ix[i], px[i], rs[i] = a, b, r
    return ix, px, rs


# ------------------------------------------------------------------------------------------ horizons, swing candidates, targets
def add_horizon3(tab, t):
    """columns x3 (exit index of H3, -1 if the session 3 rows later does not exist), fb3 (fallback used) on the session table (RU-13)."""
    n = len(tab)
    S, E = tab["S"].to_numpy(), tab["E"].to_numpy()
    x3 = np.full(n, -1, np.int64)
    fb3 = np.zeros(n, bool)
    for q in range(n):
        if q + 3 < n:
            xC, _xO, fbC, _fbO, _sh = ST.exit_indices(t, int(S[q + 3]), int(E[q + 3]), int(t[E[q + 3]] + 60))
            x3[q], fb3[q] = xC, fbC
    return tab.assign(x3=x3, fb3=fb3)


def swing_candidates(sd, m15: M15Data, pop):
    """per population row: price arrays of the confirmed swing highs / lows of the X1 window (entry session + previous valid session) and the X2 window (entry session + 4 previous valid sessions); RU-10 .. RU-12.
    A swing at bar i is confirmed before the entry iff i <= K0 - 1 - 3 (its third right-hand bar completed before the entry bar K0 started to be completed)."""
    tab = sd.tab
    vS = tab.loc[tab["n"] >= ST.MIN_BARS, "S"].to_numpy()
    out = {"x1_hi": [], "x1_lo": [], "x2_hi": [], "x2_lo": []}
    e_arr = pop["e"].to_numpy().astype(np.int64)
    S_arr = pop["S"].to_numpy().astype(np.int64)
    for e, S in zip(e_arr, S_arr):
        K0 = int(m15.kof[e])
        pos = int(np.searchsorted(vS, S))
        assert vS[pos] == S
        for name, back in (("x1", 1), ("x2", 4)):
            start = int(vS[max(pos - back, 0)])
            lo_i = int(np.searchsorted(m15.t, sd.t[start], side="left"))
            hi_i = K0 - 1 - SW_SIDE
            ih = m15.swh_idx[(m15.swh_idx >= lo_i) & (m15.swh_idx <= hi_i)]
            il = m15.swl_idx[(m15.swl_idx >= lo_i) & (m15.swl_idx <= hi_i)]
            out[name + "_hi"].append(m15.h[ih])
            out[name + "_lo"].append(m15.l[il])
    return out


def target_prices(exit_kind, side, fill, D, cand) -> np.ndarray:
    """target price per population row for X1 / X2 (RU-12), from the fill of the pass."""
    n = len(fill)
    out = np.full(n, np.nan)
    for i in range(n):
        if not np.isfinite(fill[i]):
            continue
        if exit_kind == "X1":
            if side > 0:
                a = cand["x1_hi"][i]
                v = a[a >= fill[i] + X1_MIN * D[i]]
                out[i] = v.min() if len(v) else fill[i] + X1_FALL * D[i]
            else:
                a = cand["x1_lo"][i]
                v = a[a <= fill[i] - X1_MIN * D[i]]
                out[i] = v.max() if len(v) else fill[i] - X1_FALL * D[i]
        else:
            if side > 0:
                a = cand["x2_hi"][i]
                v = a[a > fill[i]]
                out[i] = v.max() if len(v) else fill[i] + X2_FALL * D[i]
            else:
                a = cand["x2_lo"][i]
                v = a[a < fill[i]]
                out[i] = v.min() if len(v) else fill[i] - X2_FALL * D[i]
    return out


def simulate_au(sd, m15: M15Data, pop, cand, stop_kind, exit_kind, horizon, side, cost) -> dict:
    """Every row of the population `pop` (tradable sessions with DC; columns of the session table plus x3) traded on `side` with the stop `stop_kind` (SS / F100), exit `exit_kind` (none, X1 .. X7) and horizon (H1 / H3).
    cost 'net': cost-model spread and commission; 'zero': none. Returns arrays aligned with pop (valid False = stop not beyond the fill, no exit bar, or no H3)."""
    n = len(pop)
    sp = sd.sp if cost == "net" else sd.zero
    comm = sd.comm if cost == "net" else 0.0
    e = pop["e"].to_numpy().astype(np.int64)
    x = (pop["xC"] if horizon == "H1" else pop["x3"]).to_numpy().astype(np.int64)
    D = pop["D"].to_numpy(float)
    fill = sd.o[e] + sp[e] if side > 0 else sd.o[e].copy()
    stop = AT.stop_levels(stop_kind, side, fill, D, *(pop[k].to_numpy(float) for k in ("ses_hi", "ses_lo", "sw_hi", "sw_lo")))
    dist = side * (fill - stop)
    valid = (dist > 0) & (x > e)
    xs = np.where(valid, x, e + 1)
    K0 = m15.kof[e].astype(np.int64)
    K1 = m15.kof[np.maximum(xs - 1, 0)].astype(np.int64)
    target = np.full(n, np.nan)
    chan = np.zeros(0, bool)
    flat, off, use_trail, lowered = np.zeros(0), np.zeros(n + 1, np.int64), False, np.zeros(n, np.int64)
    if exit_kind in ("X1", "X2"):
        target = target_prices(exit_kind, side, fill, D, cand)
    elif exit_kind in ("X3", "X4"):
        chan = m15.chan[CHAN_N[exit_kind]][0 if side > 0 else 1]
    elif exit_kind in ("X5", "X6"):
        flat, off = build_trail_atr(side, fill, stop, K0, K1, valid, m15.c, m15.atr, ATR_MULT[exit_kind])
        use_trail = True
    elif exit_kind == "X7":
        V = m15.views[side]
        flat, off, lowered = build_trail_cz34(side, fill, stop, K0, K1, valid, V["high"], V["low"], V["close"], V["open"], V["emaF"], V["emaFU"], V["emaFL"], V["swL"], V["floor"],
                                              np.asarray(V["dualOB"], np.bool_), V["cp"], np.asarray(V["bos"], np.bool_), V["rng"], m15.f["atr"], m15.mintick)
        use_trail = True
    elif exit_kind != "none":
        raise ValueError(exit_kind)
    ix, px, rs = run_many_au(sd.o, sd.h, sd.l, sp, m15.kof, e, xs, side, stop, target, chan, flat, off, K0, use_trail, valid)
    pnl = np.where(valid, side * (px - fill), np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        R = np.where(valid, (pnl - comm) / dist, np.nan)
    return {"fill": fill, "stop": stop, "target": target, "dist": np.where(valid, dist, np.nan), "xpx": np.where(valid, px, np.nan), "R": R, "pnl": pnl, "comm": comm, "ix": ix, "reason": rs, "valid": valid,
            "lowered": lowered, "e": e}
