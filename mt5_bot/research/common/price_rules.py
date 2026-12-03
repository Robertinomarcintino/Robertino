# -*- coding: utf-8 -*-
"""Price-step rules of the common loader (programme v1.23 data note): pure functions on D1 arrays. Nothing is adjusted or repaired.

D-056 (share and fund instruments): close-to-close change into bar t that (a) is a pure gap: |close-open| of bar t <= 3 x the median
|close-open| of the 20 bars before (at least 5 bars before are needed), (b) has a ratio within 3% of a simple split ratio
(1/2, 1/3, 1/4, 1/5, 2/3, 3/4, n and 1/n for n up to 10; relative distance |ratio/s - 1| <= 0.03), (c) is not reversed by half within 5 bars
(some close t+1..t+5 at least half of the move back).
D-057 (forex, index, commodity, VIX exempt): bar t is a price-level error when |close[t]-close[t-1]| >= 10% of close[t-1], at least 70% of that move
is the gap close[t-1] -> open[t] (same direction), close[t+1] reverses at least half of it, and at least 70% of the move out
(close[t] -> close[t+1]) is the gap close[t] -> open[t+1] (same direction).
Decisions of the Data module where the text is ambiguous (the reading that drops less data): (1) the split set is the programme's list
(no 3/2, 4/3, 4/5, 5/4); (2) fewer than 5 bars before bar t: D-056 not assessable, bar not flagged; (3) a bar without a next bar is not tested; (4) the 'open-to-close move' of D-056 (a) is measured relative to the open, |close/open - 1|,
because an absolute measure would compare the new price level with the old one and could never accept a reverse split of 3 or more.
"""
import numpy as np

SPLIT_RATIOS = tuple(sorted(set([1.0 / n for n in range(2, 11)] + [float(n) for n in range(2, 11)] + [2.0 / 3.0, 3.0 / 4.0])))
SPLIT_TOL = 0.03
PURE_GAP_MULT = 3.0
PURE_GAP_WIN = 20
PURE_GAP_MIN_PRIOR = 5
REV_BARS = 5
JUMP = 0.10
GAP_FRACTION = 0.70


def nearest_split(r):
    d = [abs(r / s - 1.0) for s in SPLIT_RATIOS]
    i = int(np.argmin(d))
    return SPLIT_RATIOS[i], float(d[i])


def d056_bars(o, c):
    """Indices t (>= 1) of bars that are unadjusted price steps under D-056."""
    o = np.asarray(o, np.float64)
    c = np.asarray(c, np.float64)
    n = len(c)
    out = []
    with np.errstate(all="ignore"):
        oc = np.abs(c / o - 1.0)          # relative open-to-close move (decision 4: relative, so forward and reverse splits are treated alike)
    for t in range(PURE_GAP_MIN_PRIOR, n):
        r = c[t] / c[t - 1]
        if not np.isfinite(r) or r <= 0:
            continue
        s, d = nearest_split(r)
        if d > SPLIT_TOL:
            continue
        med = float(np.median(oc[max(0, t - PURE_GAP_WIN):t]))
        if not np.isfinite(oc[t]) or oc[t] > PURE_GAP_MULT * med:
            continue
        mv = c[t] - c[t - 1]
        nxt = c[t + 1:t + 1 + REV_BARS]
        if len(nxt) and np.any((c[t] - nxt) * np.sign(mv) >= 0.5 * abs(mv)):
            continue
        out.append(t)
    return np.asarray(out, np.int64)


def d057_parts(o, c):
    """(t array, gap_in, rev_frac, gap_out) for every bar t=1..n-2 whose move in is >= 10% (descriptive helper, NaN where undefined)."""
    o = np.asarray(o, np.float64)
    c = np.asarray(c, np.float64)
    if len(c) < 3:
        return np.zeros(0, np.int64), np.zeros(0), np.zeros(0), np.zeros(0)
    t = np.arange(1, len(c) - 1)
    mv = c[t] - c[t - 1]
    big = np.abs(mv) >= JUMP * c[t - 1]
    t = t[big]
    mv = c[t] - c[t - 1]
    gin = (o[t] - c[t - 1]) / mv
    out = c[t + 1] - c[t]
    rev = -out / mv                                    # share of the move taken back by close[t+1]
    with np.errstate(all="ignore"):
        gout = np.where(out != 0, (o[t + 1] - c[t]) / out, np.nan)
    return t, gin, rev, gout


def d057_bars(o, c):
    t, gin, rev, gout = d057_parts(o, c)
    ok = (gin >= GAP_FRACTION) & (rev >= 0.5) & (gout >= GAP_FRACTION)
    return t[ok]
