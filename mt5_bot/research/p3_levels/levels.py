# -*- coding: utf-8 -*-
"""Level census (programme v1.7 section 3d): the level families, one function per family.

Every level series ``L`` has the length of the bar series and ``L[i]`` is computed from bars up to
``i-1`` ONLY (moving values at the close of bar i-1, period levels from completed periods, higher-timeframe
values from the last COMPLETED higher-timeframe bar, swings known three bars after their centre bar).
``NaN`` = the level does not exist at that bar. Prefix invariance (levels for bars < n computed on bars[:n]
equal those computed on the full series) is tested for every family in research/tests/test_p3_levels.py.

Decisions the programme left open are listed in DECISIONS (also written into findings.md).
"""
from __future__ import annotations

import bisect
from collections import OrderedDict

import numba as nb
import numpy as np
import pandas as pd

from sim import features as F

STEP = {"H1": 3600, "H4": 14400, "D1": 86400}
MA_BASE = (9, 20, 50, 100, 200)
MA_HTF = (20, 50, 200)
HTF_FACTORS = (4, 24)
SWING_K = 3                       # 3 bars each side, known 3 bars after the centre bar
MT_WINDOW = 250
MT_TOL = 0.25                     # clustering tolerance in A
MT_MIN_POINTS = 3
NODE_BIN_ATR = 0.25               # volume-node bin width in daily ATR
VWAP_BAND_MIN_BARS = 6
ASIA_END_SEC = 9 * 3600

FAMILY_NAMES = {1: "moving averages", 2: "VWAP", 3: "previous periods, open, Asian range",
                4: "round numbers", 5: "N-bar highs and lows", 6: "multi-touch levels",
                7: "volume nodes", 8: "range midpoint (x24 swings)"}

DECISIONS = [
    "Event de-duplication is on the raw test flag: a bar is an event when the test condition holds there and did not hold in any of the 5 bars before (same level series, same side), not 'no earlier accepted event'.",
    "Levels are held fixed at their value L[i] and A at bar i-1 for the whole outcome window (moving averages do not move after the test bar).",
    "Outcome windows need N=48 bars after the test bar: events in the last 47 bars of a series are dropped for both N (so N=12 and N=48 use the same events).",
    "Maximum favourable / adverse move is measured from the level in A and floored at 0 (never below the level on the favourable side).",
    "'Closing back' = test bar close strictly above L (support test) / strictly below L (resistance test).",
    "Arbitrary-line baseline is side-matched: the pooled shifted-line value is computed per side (support test / resistance test) and re-weighted to the side mix of the real level's events, because some levels (N-bar highs, round-number neighbours) can only be tested from one side while their shifted copies can be tested from both.",
    "Higher-timeframe blocks: H1 x4 = 4-hour blocks, x24 = server days (epoch-aligned); H4 x4 = 16-hour, x24 = 96-hour blocks aligned from the epoch; D1 x4 and x24 = blocks of 4 and 24 consecutive bars counted from the first bar of the series. A block counts as completed at the close of bar j when bar j is its last possible bar by the clock (bar close >= block end) or when a later block has started (then at that later bar).",
    "Higher-timeframe trend at bar i-1: up when close[i-1] is above the EMA20 of x24 blocks (last completed block) and that EMA is higher than at the block before; down is the mirror; otherwise no trend (reported as a third class, not in with/against).",
    "'With trend' = support test in an up-trend or resistance test in a down-trend; 'against' = support test in a down-trend or resistance test in an up-trend.",
    "Swing = bar whose high (low) equals the highest high (lowest low) of the 7-bar window centred on it (ties allowed, so two equal neighbouring extremes are both swings); a swing is usable from the close of its centre bar + 3 (higher-timeframe swings: from the completion of the block 3 blocks later).",
    "Multi-touch: swing highs and lows pooled, swings whose centre bar lies in the last 250 bars before bar i; sorted by price; greedy clusters: a point joins while the cluster (including it) keeps every member within 0.25 A of the cluster mean (A at bar i-1); level = cluster mean; at least 3 points; nearest level above (level > close[i-1]) and nearest at or below. Cross-timeframe version: swings of the series, of x4 and of x24 blocks pooled (a higher-timeframe swing sits at the last base bar of its block for the window test); a cluster needs points from at least two of the three timeframes.",
    "EMA = pandas ewm(span=n, adjust=False, min_periods=n) as in sim/features.py; SMA = rolling mean with min_periods=n; higher-timeframe averages run on the closes of the completed higher-timeframe blocks.",
    "VWAP anchored at the server day / ISO week (Monday 00:00) / calendar month, typical price (H+L+C)/3 weighted by tick volume, value at the close of bar i-1 and only if bar i is in the same period as bar i-1 (the first bar of a period has no VWAP). Day-VWAP +- 2 standard deviations (volume-weighted standard deviation of the typical price about the VWAP) need at least 6 bars in the day (as in S7 of section 3c).",
    "Previous day / week / month = the previous period that has bars in the series (weekends and holidays are skipped); on D1 'previous day' = the previous bar.",
    "Today's open = open of the first bar of the server day, available from the second bar of the day on (the first bar's own open is not known at the close of bar i-1).",
    "Asian range = high / low of the bars of the server day that lie wholly inside 00:00-08:59 (H1: hours 0-8; H4: the 00:00 and 04:00 bars; the 08:00 H4 bar ends at 12:00 and is excluded); used for bars opening at 09:00 or later that day.",
    "Daily ATR (volume-node bin width, round-number step) = ATR(20) Wilder of daily bars built by grouping the unit's own bars by server day (on D1 the series itself) at the previous completed day; not a separately loaded D1 file.",
    "Round numbers: step = largest of 1, 2, 5 x 10^k that is <= 2 x expanding median of the daily ATR up to the previous day; levels = nearest multiple at or below close[i-1] and the next multiple above.",
    "Volume nodes: histogram of tick volume at each bar's typical price in bins of 0.25 x daily ATR (ATR at the previous day); previous-day node = fullest bin of the previous server day's bars, 5-day node = fullest bin of the previous 5 server days that have bars (needs 5 earlier days); node = bin centre, lowest bin wins ties. D1 uses the last 5 D1 bars.",
    "Range midpoint (family 8): (last known swing high + last known swing low) / 2 of the x24 blocks, each the most recent one known at the close of bar i-1.",
    "N-bar high / low: highest high / lowest low of bars i-N..i-1 (N = 20, 55).",
]


# ----------------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------------
def shift1(x):
    x = np.asarray(x, dtype=np.float64)
    out = np.full(len(x), np.nan)
    if len(x) > 1:
        out[1:] = x[:-1]
    return out


def groups(key):
    """(group id per bar, first index per group, last index per group) for a non-decreasing key."""
    key = np.asarray(key)
    n = len(key)
    if n == 0:
        z = np.zeros(0, np.int64)
        return z, z, z
    chg = np.empty(n, bool)
    chg[0] = True
    chg[1:] = key[1:] != key[:-1]
    first = np.nonzero(chg)[0].astype(np.int64)
    gid = (np.cumsum(chg) - 1).astype(np.int64)
    last = np.concatenate((first[1:] - 1, [n - 1])).astype(np.int64)
    return gid, first, last


def prev_group(gid, vals, k=1):
    """vals[g(i) - k]: a value of the k-th previous group, NaN if none."""
    idx = gid - k
    out = np.full(len(gid), np.nan)
    ok = idx >= 0
    out[ok] = np.asarray(vals, dtype=np.float64)[idx[ok]]
    return out


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False, min_periods=n).mean().to_numpy()


def sma(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().to_numpy()


def swing_flags(h, l, k=SWING_K):
    """(is_swing_high, is_swing_low) at the CENTRE bar of a 2k+1 window (needs k bars each side)."""
    w = 2 * k + 1
    hs, ls = pd.Series(h), pd.Series(l)
    mh = hs.rolling(w, center=True, min_periods=w).max().to_numpy()
    ml = ls.rolling(w, center=True, min_periods=w).min().to_numpy()
    return (np.asarray(h) == mh) & np.isfinite(mh), (np.asarray(l) == ml) & np.isfinite(ml)


def expanding_median(x):
    out = np.full(len(x), np.nan)
    lst = []
    for i, v in enumerate(x):
        if np.isfinite(v):
            bisect.insort(lst, float(v))
        m = len(lst)
        if m:
            out[i] = lst[m // 2] if m % 2 else 0.5 * (lst[m // 2 - 1] + lst[m // 2])
    return out


def round_step(med):
    """Largest of 1, 2, 5 x 10^k that is <= 2 x median (NaN where the median is not usable)."""
    x = 2.0 * np.asarray(med, dtype=np.float64)
    out = np.full(len(x), np.nan)
    ok = np.isfinite(x) & (x > 0)
    base = 10.0 ** np.floor(np.log10(x[ok]))
    out[ok] = np.where(5 * base <= x[ok], 5 * base, np.where(2 * base <= x[ok], 2 * base, base))
    return out


# ----------------------------------------------------------------------------------------------
# prepared series
# ----------------------------------------------------------------------------------------------
class Htf:
    """Higher-timeframe blocks of one base series (see DECISIONS)."""

    def __init__(self, P, f):
        n = P.n
        self.f = f
        if P.tf == "D1":
            key = np.arange(n, dtype=np.int64) // f
        else:
            size = f * P.step
            key = P.t // size
        gid, first, last = groups(key)
        self.first, self.last, self.n_blocks = first, last, len(first)
        self.o = P.o[first]
        self.h = np.maximum.reduceat(P.h, first) if n else np.zeros(0)
        self.l = np.minimum.reduceat(P.l, first) if n else np.zeros(0)
        self.c = P.c[last]
        M = self.n_blocks
        if P.tf == "D1":
            ok = (last - first + 1) == f
        else:
            end = (key[first] + 1) * (f * P.step)
            ok = (P.t[last] + P.step) >= end
        avail = np.where(ok, last, last + 1)
        if M:
            avail[-1] = last[-1] if ok[-1] else n          # the final incomplete block is never available
        self.avail = avail.astype(np.int64)
        # m_star[i] = last block completed by the close of bar i-1 (-1 = none)
        self.m_star = np.searchsorted(self.avail, np.arange(n) - 1, side="right") - 1

    def map(self, arr):
        """Value of a per-block array at the last completed block, per base bar."""
        arr = np.asarray(arr, dtype=np.float64)
        out = np.full(len(self.m_star), np.nan)
        ok = self.m_star >= 0
        out[ok] = arr[self.m_star[ok]]
        return out

    def swings(self):
        """(avail base index, position base index, price, is_high) of the swings of this block series."""
        ish, isl = swing_flags(self.h, self.l)
        res = []
        for isx, px, hi in ((ish, self.h, True), (isl, self.l, False)):
            m = np.nonzero(isx)[0]
            m = m[m + SWING_K < self.n_blocks]
            res.append((self.avail[m + SWING_K], self.last[m], px[m], np.full(len(m), hi)))
        return tuple(np.concatenate([r[j] for r in res]) for j in range(4))


class Prep:
    """Bars of one unit plus cached building blocks. Arrays only, no data access."""

    def __init__(self, t, o, h, l, c, v, tf):
        self.t = np.asarray(t, dtype=np.int64)
        self.o, self.h, self.l, self.c, self.v = (np.asarray(x, dtype=np.float64) for x in (o, h, l, c, v))
        self.tf, self.step, self.n = tf, STEP[tf], len(self.t)
        self.tp = (self.h + self.l + self.c) / 3.0
        fr = pd.DataFrame({"high": self.h, "low": self.l, "close": self.c})
        self.A = F.atr_wilder(fr)
        self.Aprev = shift1(self.A)
        self._cache = {}

    @classmethod
    def from_frame(cls, df, tf):
        return cls(df["time"].to_numpy(np.int64), df["open"], df["high"], df["low"], df["close"],
                   df["tick_volume"], tf)

    def memo(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    def period(self, kind):
        """(gid, first, last) of server days / ISO weeks (Monday start) / calendar months."""
        def f():
            if kind == "day":
                key = self.t // 86400
            elif kind == "week":
                key = (self.t // 86400 + 3) // 7
            else:
                key = self.t.astype("datetime64[s]").astype("datetime64[M]").astype(np.int64)
            return groups(key)
        return self.memo(("period", kind), f)

    def htf(self, f):
        return self.memo(("htf", f), lambda: Htf(self, f))

    def daily(self):
        """Daily bars grouped from the unit's own bars: dict with gid, first, last, o,h,l,c,v, datr, med."""
        def f():
            gid, first, last = self.period("day")
            d = {"gid": gid, "first": first, "last": last}
            if self.n:
                d["o"], d["c"] = self.o[first], self.c[last]
                d["h"], d["l"] = np.maximum.reduceat(self.h, first), np.minimum.reduceat(self.l, first)
                d["v"] = np.add.reduceat(self.v, first)
            else:
                for k in "ohlcv":
                    d[k] = np.zeros(0)
            d["datr"] = F.atr_wilder(pd.DataFrame({"high": d["h"], "low": d["l"], "close": d["c"]}))
            d["med"] = expanding_median(d["datr"])
            return d
        return self.memo("daily", f)


def _trend_arrays(P):
    h24 = P.htf(24)
    e = ema(h24.c, 20)
    rising = np.zeros(len(e))
    rising[1:] = (e[1:] > e[:-1]).astype(float)
    falling = np.zeros(len(e))
    falling[1:] = (e[1:] < e[:-1]).astype(float)
    return h24.map(e), h24.map(rising), h24.map(falling)


def trend_series(P):
    """int8 per bar: +1 up-trend, -1 down-trend, 0 none, at bar i-1 (close[i-1] vs EMA20 of x24 blocks,
    last completed block, and that EMA rising / falling)."""
    e, rise, fall = _trend_arrays(P)
    c1 = shift1(P.c)
    up = (c1 > e) & (rise == 1)
    dn = (c1 < e) & (fall == 1)
    return (up.astype(np.int8) - dn.astype(np.int8))


# ----------------------------------------------------------------------------------------------
# family 1: moving averages
# ----------------------------------------------------------------------------------------------
def family_ma(P):
    out = OrderedDict()
    for n in MA_BASE:
        out["EMA%d" % n] = [shift1(ema(P.c, n))]
        out["SMA%d" % n] = [shift1(sma(P.c, n))]
    for f in HTF_FACTORS:
        H = P.htf(f)
        for n in MA_HTF:
            out["EMA%dx%d" % (n, f)] = [H.map(ema(H.c, n))]
            out["SMA%dx%d" % (n, f)] = [H.map(sma(H.c, n))]
    return out


# ----------------------------------------------------------------------------------------------
# family 2: VWAP
# ----------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _vwap_cum(tp, v, gid):
    n = len(tp)
    vw = np.full(n, np.nan)
    sd = np.full(n, np.nan)
    cnt = np.zeros(n, np.int64)
    sv = 0.0
    sx = 0.0
    sx2 = 0.0
    tp0 = 0.0
    last = -1
    k = 0
    for j in range(n):
        if gid[j] != last:
            last = gid[j]
            sv = 0.0
            sx = 0.0
            sx2 = 0.0
            tp0 = tp[j]
            k = 0
        x = tp[j] - tp0
        sv += v[j]
        sx += v[j] * x
        sx2 += v[j] * x * x
        k += 1
        cnt[j] = k
        if sv > 0:
            m = sx / sv
            vw[j] = tp0 + m
            var = sx2 / sv - m * m
            sd[j] = np.sqrt(var) if var > 0 else 0.0
    return vw, sd, cnt


def _same_period_prev(gid, x):
    """x[i-1] where bar i is in the same period as bar i-1, else NaN."""
    out = np.full(len(gid), np.nan)
    if len(gid) > 1:
        same = gid[1:] == gid[:-1]
        out[1:] = np.where(same, np.asarray(x, dtype=np.float64)[:-1], np.nan)
    return out


def family_vwap(P):
    out = OrderedDict()
    kinds = ("week", "month") if P.tf == "D1" else ("day", "week", "month")
    for kind in kinds:
        gid, _, _ = P.period(kind)
        vw, sd, cnt = _vwap_cum(P.tp, P.v, gid)
        out["VWAP_" + kind] = [_same_period_prev(gid, vw)]
        if kind == "day":
            band = np.where(cnt >= VWAP_BAND_MIN_BARS, 2.0 * sd, np.nan)
            out["VWAP_day_p2sd"] = [_same_period_prev(gid, vw + band)]
            out["VWAP_day_m2sd"] = [_same_period_prev(gid, vw - band)]
    return out


# ----------------------------------------------------------------------------------------------
# family 3: previous periods, today's open, Asian range
# ----------------------------------------------------------------------------------------------
def _period_agg(P, kind):
    gid, first, last = P.period(kind)
    hh = np.maximum.reduceat(P.h, first) if P.n else np.zeros(0)
    ll = np.minimum.reduceat(P.l, first) if P.n else np.zeros(0)
    return gid, hh, ll, P.c[last]


def family_prev(P):
    out = OrderedDict()
    gid, hh, ll, cc = _period_agg(P, "day")
    out["PDH"], out["PDL"], out["PDC"] = ([prev_group(gid, hh)], [prev_group(gid, ll)], [prev_group(gid, cc)])
    if P.tf != "D1":
        gid_d, first_d, _ = P.period("day")
        op = P.o[first_d][gid_d]
        out["DayOpen"] = [_same_period_prev(gid_d, op)]
    gid, hh, ll, cc = _period_agg(P, "week")
    out["PWH"], out["PWL"], out["PWC"] = ([prev_group(gid, hh)], [prev_group(gid, ll)], [prev_group(gid, cc)])
    gid, hh, ll, _ = _period_agg(P, "month")
    out["PMH"], out["PML"] = ([prev_group(gid, hh)], [prev_group(gid, ll)])
    if P.tf != "D1":
        gid_d, _, _ = P.period("day")
        tod = P.t % 86400
        asia = (tod + P.step) <= ASIA_END_SEC
        ng = gid_d.max() + 1 if P.n else 0
        ah = np.full(ng, np.nan)
        al = np.full(ng, np.nan)
        if asia.any():
            s = pd.DataFrame({"g": gid_d[asia], "h": P.h[asia], "l": P.l[asia]}).groupby("g")
            ah[s["h"].max().index.to_numpy()] = s["h"].max().to_numpy()
            al[s["l"].min().index.to_numpy()] = s["l"].min().to_numpy()
        known = tod >= ASIA_END_SEC
        out["AsiaH"] = [np.where(known, ah[gid_d], np.nan)]
        out["AsiaL"] = [np.where(known, al[gid_d], np.nan)]
    return out


# ----------------------------------------------------------------------------------------------
# family 4: round numbers
# ----------------------------------------------------------------------------------------------
def family_round(P):
    D = P.daily()
    step_d = round_step(D["med"])                          # per day group, median up to that day
    step = prev_group(D["gid"], step_d)                    # per bar, median up to the previous day
    c1 = shift1(P.c)
    with np.errstate(all="ignore"):
        base = np.floor(c1 / step + 1e-9) * step
    return OrderedDict([("Round", [base, base + step])])


# ----------------------------------------------------------------------------------------------
# family 5: N-bar highs and lows
# ----------------------------------------------------------------------------------------------
def family_range(P):
    out = OrderedDict()
    for w in (20, 55):
        out["HH%d" % w] = [shift1(pd.Series(P.h).rolling(w, min_periods=w).max().to_numpy())]
        out["LL%d" % w] = [shift1(pd.Series(P.l).rolling(w, min_periods=w).min().to_numpy())]
    return out


# ----------------------------------------------------------------------------------------------
# family 6: multi-touch levels
# ----------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _mt_kernel(n, c, Aprev, sw_avail, sw_pos, sw_price, sw_tag, window, tol, min_pts, need_two, out_up, out_dn):
    m = len(sw_avail)
    ap = np.empty(m + 1)
    apos = np.empty(m + 1, np.int64)
    atag = np.empty(m + 1, np.int64)
    cnt = 0
    p = 0
    for i in range(1, n):
        while p < m and sw_avail[p] <= i - 1:
            ap[cnt] = sw_price[p]
            apos[cnt] = sw_pos[p]
            atag[cnt] = sw_tag[p]
            cnt += 1
            p += 1
        k = 0
        for j in range(cnt):
            if apos[j] >= i - window:
                ap[k] = ap[j]
                apos[k] = apos[j]
                atag[k] = atag[j]
                k += 1
        cnt = k
        a = Aprev[i]
        ci = c[i - 1]
        if cnt < min_pts or not np.isfinite(a) or not np.isfinite(ci) or a <= 0:
            continue
        idx = np.argsort(ap[:cnt])
        best_up = np.inf
        best_dn = -np.inf
        s = 0
        while s < cnt:
            first = ap[idx[s]]
            sumv = first
            kk = 1
            mask = 1 << atag[idx[s]]
            e = s + 1
            while e < cnt:
                pp = ap[idx[e]]
                nm = (sumv + pp) / (kk + 1)
                if pp - nm <= tol * a and nm - first <= tol * a:
                    sumv += pp
                    kk += 1
                    mask = mask | (1 << atag[idx[e]])
                    e += 1
                else:
                    break
            if kk >= min_pts:
                two = (mask != 1) and (mask != 2) and (mask != 4)
                if (not need_two) or two:
                    lev = sumv / kk
                    if lev > ci:
                        if lev < best_up:
                            best_up = lev
                    else:
                        if lev > best_dn:
                            best_dn = lev
            s = e
        if best_up < np.inf:
            out_up[i] = best_up
        if best_dn > -np.inf:
            out_dn[i] = best_dn


def _base_swings(P):
    ish, isl = swing_flags(P.h, P.l)
    j = np.nonzero(ish)[0]
    k = np.nonzero(isl)[0]
    avail = np.concatenate((j + SWING_K, k + SWING_K))
    pos = np.concatenate((j, k))
    price = np.concatenate((P.h[j], P.l[k]))
    keep = avail < P.n
    return avail[keep], pos[keep], price[keep]


def _run_mt(P, avail, pos, price, tag, need_two):
    order = np.argsort(avail, kind="stable")
    up = np.full(P.n, np.nan)
    dn = np.full(P.n, np.nan)
    _mt_kernel(P.n, P.c, P.Aprev, avail[order].astype(np.int64), pos[order].astype(np.int64),
               price[order].astype(np.float64), tag[order].astype(np.int64), MT_WINDOW, MT_TOL,
               MT_MIN_POINTS, need_two, up, dn)
    return up, dn


def family_multitouch(P):
    avail, pos, price = _base_swings(P)
    up, dn = _run_mt(P, avail, pos, price, np.zeros(len(avail), np.int64), False)
    out = OrderedDict([("MT", [dn, up])])
    pa, pp, pr, pt = [avail], [pos], [price], [np.zeros(len(avail), np.int64)]
    for tag, f in ((1, 4), (2, 24)):
        a, p_, r, _ = P.htf(f).swings()
        pa.append(a)
        pp.append(p_)
        pr.append(r)
        pt.append(np.full(len(a), tag, np.int64))
    up, dn = _run_mt(P, np.concatenate(pa), np.concatenate(pp), np.concatenate(pr), np.concatenate(pt), True)
    out["MTx"] = [dn, up]
    return out


# ----------------------------------------------------------------------------------------------
# family 7: volume nodes
# ----------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _node(tp, v, lo, hi, w):
    m = hi - lo
    if m <= 0 or not np.isfinite(w) or w <= 0:
        return np.nan
    bins = np.empty(m, np.int64)
    for k in range(m):
        x = np.floor(tp[lo + k] / w)
        # a non-finite or huge value cannot be cast to an integer bin (undefined in compiled
        # code: it becomes the smallest int64 and the node about -1e18 * w); no node then
        if not np.isfinite(x) or abs(x) > 4.0e18:
            return np.nan
        bins[k] = x
    order = np.argsort(bins)
    best = -1.0
    best_bin = 0
    k = 0
    while k < m:
        b = bins[order[k]]
        s = 0.0
        while k < m and bins[order[k]] == b:
            s += v[lo + order[k]]
            k += 1
        if s > best:
            best = s
            best_bin = b
    if best <= 0:
        return np.nan
    return (best_bin + 0.5) * w


@nb.njit(cache=True)
def _nodes_by_day(tp, v, first, datr, bin_atr):
    ng = len(first)
    n = len(tp)
    n1 = np.full(ng, np.nan)
    n5 = np.full(ng, np.nan)
    for g in range(1, ng):
        w = bin_atr * datr[g - 1]
        n1[g] = _node(tp, v, first[g - 1], first[g], w)
        if g >= 5:
            n5[g] = _node(tp, v, first[g - 5], first[g], w)
    return n1, n5


def family_nodes(P):
    D = P.daily()
    n1, n5 = _nodes_by_day(P.tp, P.v, D["first"].astype(np.int64), D["datr"], NODE_BIN_ATR)
    out = OrderedDict()
    if P.tf != "D1":
        out["VN1d"] = [n1[D["gid"]]]
    out["VN5d"] = [n5[D["gid"]]]
    return out


# ----------------------------------------------------------------------------------------------
# family 8: range midpoint of x24 swings
# ----------------------------------------------------------------------------------------------
def _last_known(P, avail, price):
    x = np.full(P.n, np.nan)
    order = np.argsort(avail, kind="stable")
    for a, p in zip(avail[order], price[order]):
        if a < P.n:
            x[a] = p
    return shift1(pd.Series(x).ffill().to_numpy())


def family_mid(P):
    a, _, r, hi = P.htf(24).swings()
    sh = _last_known(P, a[hi], r[hi])
    sl = _last_known(P, a[~hi], r[~hi])
    return OrderedDict([("Mid24", [(sh + sl) / 2.0])])


FAMILIES = (("1", family_ma), ("2", family_vwap), ("3", family_prev), ("4", family_round),
            ("5", family_range), ("6", family_multitouch), ("7", family_nodes), ("8", family_mid))


def level_type_names(tf):
    """Ordered level-type names for a timeframe (computed from a tiny dummy series, so names stay in sync)."""
    names = []
    n = 6 * 24 * 12
    t = (np.arange(n) * STEP[tf]) + 86400 * 400
    px = 100 + np.cumsum(np.sin(np.arange(n) / 7.0))
    P = Prep(t, px, px + 1, px - 1, px, np.full(n, 10.0), tf)
    for _, fn in FAMILIES:
        names += list(fn(P).keys())
    return names


ALL_TYPE_NAMES = None


def all_type_names():
    """Union over the three timeframes, in a fixed order."""
    global ALL_TYPE_NAMES
    if ALL_TYPE_NAMES is None:
        seen = OrderedDict()
        for tf in ("H1", "H4", "D1"):
            for nm in level_type_names(tf):
                seen[nm] = True
        ALL_TYPE_NAMES = list(seen)
    return ALL_TYPE_NAMES


def type_family(name):
    if name.startswith(("EMA", "SMA")):
        return "1"
    if name.startswith("VWAP"):
        return "2"
    if name in ("PDH", "PDL", "PDC", "DayOpen", "PWH", "PWL", "PWC", "PMH", "PML", "AsiaH", "AsiaL"):
        return "3"
    if name == "Round":
        return "4"
    if name[:2] in ("HH", "LL"):
        return "5"
    if name in ("MT", "MTx"):
        return "6"
    if name.startswith("VN"):
        return "7"
    return "8"
