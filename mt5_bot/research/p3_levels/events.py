# -*- coding: utf-8 -*-
"""Level census, test events and outcomes (programme v1.7 section 3d).

A level series L (length n, L[i] known from bars <= i-1) and A = ATR(20) at bar i-1 (``Aprev[i]``).
Support test from above at bar i:   close[i-1] > L + 0.25 A  and  low[i]  <= L + 0.1 A.
Resistance test from below at i:    close[i-1] < L - 0.25 A  and  high[i] >= L - 0.1 A.
An event is such a bar with no raw test (same series, same side) in the 5 bars before.
Outcome over N bars from bar i (i included), L and A fixed at their values for bar i:
  bounce = price reaches 1 A away from the level (support: L + A) before 1 A through it (L - A);
  break  = reaches 1 A through the level first (a bar that reaches both counts as a break); else unresolved.
Per event the statistics vector (VEC_LEN = 12) is
  [1, closed_back, (bounce, break, signed_move_A, max_favourable_A, max_adverse_A) for N=12, same for N=48].
Arbitrary lines: the same series shifted by +1.37 A and -1.37 A, run through exactly the same code.
"""
from __future__ import annotations

import numba as nb
import numpy as np

N1, N2 = 12, 48
SHIFT_A = 1.37
TEST_FAR = 0.25
TEST_NEAR = 0.10
MOVE_A = 1.0
SUPPRESS = 5
VEC_LEN = 12
VEC_NAMES = ["n", "closeback"] + ["%s%d" % (k, N) for N in (N1, N2) for k in ("bounce", "break", "signed", "fav", "adv")]
KIND_REAL, KIND_ARB = 0, 1
SHIFTS = ((KIND_REAL, 0.0), (KIND_ARB, SHIFT_A), (KIND_ARB, -SHIFT_A))
SIDE_SUPPORT, SIDE_RESISTANCE = 0, 1


@nb.njit(cache=True)
def raw_flags(c, h, l, Aprev, L, shift, far=TEST_FAR, near=TEST_NEAR):
    n = len(c)
    sup = np.zeros(n, np.bool_)
    res = np.zeros(n, np.bool_)
    for i in range(1, n):
        a = Aprev[i]
        li = L[i] + shift * a
        if np.isfinite(a) and np.isfinite(li) and np.isfinite(c[i - 1]) and a > 0:
            sup[i] = (c[i - 1] > li + far * a) and (l[i] <= li + near * a)
            res[i] = (c[i - 1] < li - far * a) and (h[i] >= li - near * a)
    return sup, res


@nb.njit(cache=True)
def _outcome(c, h, l, i, side, li, a, vec, edge):
    """Fill vec (length 12) for the event at bar i."""
    sg = 1.0 if side == 0 else -1.0
    vec[:] = 0.0
    vec[0] = 1.0
    vec[1] = 1.0 if (sg * (c[i] - li) > 0) else 0.0
    res_k = -1
    typ = 0
    fav = 0.0
    adv = 0.0
    for k in range(i, i + N2):
        if side == 0:
            f_k = h[k] - li
            a_k = li - l[k]
            bounce_hit = h[k] >= li + (edge + MOVE_A) * a
            break_hit = l[k] <= li - (edge + MOVE_A) * a
        else:
            f_k = li - l[k]
            a_k = h[k] - li
            bounce_hit = l[k] <= li - (edge + MOVE_A) * a
            break_hit = h[k] >= li + (edge + MOVE_A) * a
        if res_k < 0:
            if break_hit:
                res_k = k
                typ = -1
            elif bounce_hit:
                res_k = k
                typ = 1
        if f_k > fav:
            fav = f_k
        if a_k > adv:
            adv = a_k
        for j in range(2):
            nn = N1 if j == 0 else N2
            if k == i + nn - 1:
                o = 2 + 5 * j
                if res_k >= 0 and res_k <= k:
                    if typ > 0:
                        vec[o] = 1.0
                    else:
                        vec[o + 1] = 1.0
                vec[o + 2] = sg * (c[k] - li) / a
                vec[o + 3] = fav / a
                vec[o + 4] = adv / a


@nb.njit(cache=True)
def _count(sup, res, n_last):
    cnt = 0
    for i in range(1, n_last + 1):
        for fl in (sup, res):
            if fl[i]:
                ok = True
                for k in range(1, SUPPRESS + 1):
                    if i - k >= 0 and fl[i - k]:
                        ok = False
                if ok:
                    cnt += 1
    return cnt


@nb.njit(cache=True)
def event_records(c, h, l, Aprev, L, shift, far=TEST_FAR, near=TEST_NEAR, edge=0.0):
    """(bar index, side, stats vector) of every event of one level series shifted by ``shift * A``."""
    n = len(c)
    sup, res = raw_flags(c, h, l, Aprev, L, shift, far, near)
    n_last = n - N2                       # last bar index with a full 48-bar window
    cnt = _count(sup, res, n_last) if n_last >= 1 else 0
    idx = np.empty(cnt, np.int64)
    side = np.empty(cnt, np.int8)
    vec = np.zeros((cnt, VEC_LEN))
    e = 0
    for i in range(1, n_last + 1):
        for s in range(2):
            fl = sup if s == 0 else res
            if fl[i]:
                ok = True
                for k in range(1, SUPPRESS + 1):
                    if i - k >= 0 and fl[i - k]:
                        ok = False
                if ok:
                    a = Aprev[i]
                    li = L[i] + shift * a
                    idx[e] = i
                    side[e] = s
                    _outcome(c, h, l, i, s, li, a, vec[e], edge)
                    e += 1
    return idx, side, vec


@nb.njit(cache=True)
def aggregate(idx, side, vec, trend, wk, half, acc_w, acc_t):
    """Add events into acc_w[side, half, week, 12] and acc_t[side, trend class, half, 12].
    Trend class 0 = with the higher-timeframe trend, 1 = against, 2 = no trend."""
    for e in range(len(idx)):
        i = idx[e]
        s = side[e]
        tr = trend[i]
        if tr == 0:
            cls = 2
        elif (s == 0 and tr > 0) or (s == 1 and tr < 0):
            cls = 0
        else:
            cls = 1
        for q in range(VEC_LEN):
            acc_w[s, half[i], wk[i], q] += vec[e, q]
            acc_t[s, cls, half[i], q] += vec[e, q]


def census_series(P, L, trend, wk, half, acc_w, acc_t):
    """Run one real level series and its two shifted copies; acc_w / acc_t have a leading kind axis
    (0 real, 1 arbitrary = both shifted copies pooled). Returns the number of events per kind."""
    n_ev = [0, 0]
    for kind, shift in SHIFTS:
        idx, side, vec = event_records(P.c, P.h, P.l, P.Aprev, L, shift)
        aggregate(idx, side, vec, trend, wk, half, acc_w[kind], acc_t[kind])
        n_ev[kind] += len(idx)
    return n_ev


# ----------------------------------------------------------------------------------------------
# census part 2 (programme v1.8): zone widths, overshoot, volume / rejection splits
# ----------------------------------------------------------------------------------------------
ZONE_WIDTHS = (0.1, 0.25, 0.5)
ZONE_FAR_EXTRA = 0.15            # previous close more than w + 0.15 A beyond the level
OVS_BINS = 101                   # bin 0 = no penetration, bins 1..100 = (0, 1) A in steps of 0.01 A
VOL_LEN = 20
REJ_FRAC = 2.0 / 3.0
SPLITS = ("all", "vol<1", "vol1-2", "vol>=2", "reject", "no reject")
P2_LEN = 7                       # [n, decided_bounce, decided_break, b12, k12, b48, k48]


def zone_events(c, h, l, Aprev, L, shift, w):
    """Zone test with half-width w in A (far = w + 0.15 A, near = w, targets at the zone edge +- 1 A, i.e. L +- (w + 1) A)."""
    return event_records(c, h, l, Aprev, L, shift, w + ZONE_FAR_EXTRA, w, w)       # edge in A, scaled inside


def census_series_zone(P, L, trend, wk, half, acc_w, acc_t, w):
    n_ev = [0, 0]
    for kind, shift in SHIFTS:
        idx, side, vec = zone_events(P.c, P.h, P.l, P.Aprev, L, shift, w)
        aggregate(idx, side, vec, trend, wk, half, acc_w[kind], acc_t[kind])
        n_ev[kind] += len(idx)
    return n_ev


def volume_ratio(v, n=VOL_LEN):
    """Tick volume of bar i over the mean of bars i-20..i-1 (NaN if fewer than 20 or mean 0)."""
    import pandas as pd
    v = np.asarray(v, dtype=np.float64)
    m = pd.Series(v).rolling(n, min_periods=n).mean().to_numpy()
    mp = np.full(len(v), np.nan)
    mp[1:] = m[:-1]
    with np.errstate(all="ignore"):
        r = v / mp
    r[~(mp > 0)] = np.nan
    return r


@nb.njit(cache=True)
def event_records_p2(c, h, l, Aprev, L, shift, vratio):
    """Main-definition events (as event_records, but only bars with i + 49 <= n so the next-open window is
    full). Per event: bar, side, volume class (0 <1, 1 1-2, 2 >=2, 3 n/a), rejection (0/1), overshoot in A of
    a bounce within 48 bars (NaN otherwise), and the 7-vector of the next-open outcome."""
    n = len(c)
    sup, res = raw_flags(c, h, l, Aprev, L, shift, TEST_FAR, TEST_NEAR)
    n_last = n - N2 - 1
    cnt = _count(sup, res, n_last) if n_last >= 1 else 0
    idx = np.empty(cnt, np.int64)
    side = np.empty(cnt, np.int8)
    vcls = np.empty(cnt, np.int8)
    rej = np.empty(cnt, np.int8)
    ovs = np.full(cnt, np.nan)
    vec = np.zeros((cnt, P2_LEN))
    e = 0
    for i in range(1, n_last + 1):
        for s in range(2):
            fl = sup if s == 0 else res
            if not fl[i]:
                continue
            ok = True
            for k in range(1, SUPPRESS + 1):
                if i - k >= 0 and fl[i - k]:
                    ok = False
            if not ok:
                continue
            a = Aprev[i]
            li = L[i] + shift * a
            idx[e] = i
            side[e] = s
            r = vratio[i]
            vcls[e] = 3 if not np.isfinite(r) else (0 if r < 1.0 else (1 if r < 2.0 else 2))
            rng_ = h[i] - l[i]
            if rng_ > 0:
                if s == 0:
                    rej[e] = 1 if (c[i] - l[i]) / rng_ >= REJ_FRAC else 0
                else:
                    rej[e] = 1 if (h[i] - c[i]) / rng_ >= REJ_FRAC else 0
            else:
                rej[e] = 0
            # main definition: first resolution over bars i..i+47 and the deepest penetration before it
            depth = 0.0
            res_k = -1
            typ = 0
            for k in range(i, i + N2):
                if s == 0:
                    pen = li - l[k]
                    bh = h[k] >= li + a
                    kh = l[k] <= li - a
                else:
                    pen = h[k] - li
                    bh = l[k] <= li - a
                    kh = h[k] >= li + a
                if kh:
                    res_k = k
                    typ = -1
                    break
                if pen > depth:
                    depth = pen
                if bh:
                    res_k = k
                    typ = 1
                    break
            if typ > 0:
                ovs[e] = depth / a
            # outcome from the open of bar i+1, thresholds L +- 1 A
            v = vec[e]
            v[0] = 1.0
            if s == 0:
                dbh = h[i] >= li + a
                dkh = l[i] <= li - a
            else:
                dbh = l[i] <= li - a
                dkh = h[i] >= li + a
            if dkh:
                v[2] = 1.0
            elif dbh:
                v[1] = 1.0
            else:
                rk = -1
                ty = 0
                for k in range(i + 1, i + 1 + N2):
                    if s == 0:
                        bh = h[k] >= li + a
                        kh = l[k] <= li - a
                    else:
                        bh = l[k] <= li - a
                        kh = h[k] >= li + a
                    if kh:
                        rk = k
                        ty = -1
                        break
                    if bh:
                        rk = k
                        ty = 1
                        break
                if rk >= 0:
                    if ty > 0:
                        v[5] = 1.0
                        if rk <= i + N1:
                            v[3] = 1.0
                    else:
                        v[6] = 1.0
                        if rk <= i + N1:
                            v[4] = 1.0
            e += 1
    return idx, side, vcls, rej, ovs, vec


@nb.njit(cache=True)
def aggregate_p2(idx, side, vcls, rej, ovs, vec, half, wk, acc_w, hist):
    """acc_w[split, side, half, week, 7]; hist[side, 101] (overshoot histogram)."""
    for e in range(len(idx)):
        i = idx[e]
        s = side[e]
        sp = np.empty(3, np.int64)
        sp[0] = 0
        sp[1] = (1 + vcls[e]) if vcls[e] < 3 else -1
        sp[2] = 4 if rej[e] == 1 else 5
        for j in range(3):
            if sp[j] >= 0:
                for q in range(P2_LEN):
                    acc_w[sp[j], s, half[i], wk[i], q] += vec[e, q]
        if np.isfinite(ovs[e]):
            b = 0 if ovs[e] <= 0 else min(100, 1 + int(np.floor(ovs[e] * 100.0)))
            hist[s, b] += 1.0


def census_series_p2(P, L, vratio, wk, half, acc_w, hist):
    """acc_w / hist carry a leading kind axis (0 real, 1 arbitrary)."""
    n_ev = [0, 0]
    for kind, shift in SHIFTS:
        idx, side, vcls, rej, ovs, vec = event_records_p2(P.c, P.h, P.l, P.Aprev, L, shift, vratio)
        aggregate_p2(idx, side, vcls, rej, ovs, vec, half, wk, acc_w[kind], hist[kind])
        n_ev[kind] += len(idx)
    return n_ev
