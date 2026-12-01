"""Real-bar resampling (PREREG 2, 16.5).  O first, H max, L min, C last, V sum; no bar is invented, filled
or interpolated.  Bin anchors:
  * session instruments (US region, 'indices', 'stooq stocks indices'): intraday bins start at each calendar
    day's first bar (bin k covers [first + k*bin, first + (k+1)*bin));
  * 24-hour instruments (currencies, cryptocurrencies, indices cfds): fixed clock bins (00, 04, 08 ... on the
    naive Warsaw clock);
  * weekly: Monday-based; non-crypto: Saturday/Sunday bars (rare) join the following Monday's week (Mon-Fri
    trading week, Sunday-evening FX session belongs to the week ahead); crypto: Monday-Sunday;
  * daily from intraday (or daily): calendar day of the bar (00:00).
Each resampled bar carries `close_ts` = start of its last constituent + that constituent's duration, so a
higher-timeframe bar can be made visible only once its close time has passed."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numba import njit

DAY = 86400 * 10**9
TF_NS = {"5m": 300 * 10**9, "15m": 900 * 10**9, "1H": 3600 * 10**9, "4H": 4 * 3600 * 10**9,
         "1D": DAY, "1W": 7 * DAY}


@dataclass
class Bars:
    ts: np.ndarray        # bin start (int64 ns); for native bars the bar start
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    v: np.ndarray
    close_ts: np.ndarray  # end of the last constituent bar
    i0: np.ndarray        # first constituent index in the source arrays
    i1: np.ndarray        # one past the last constituent index

    def __len__(self):
        return len(self.ts)

    def slice(self, a, b):
        return Bars(*(x[a:b] for x in (self.ts, self.o, self.h, self.l, self.c, self.v,
                                       self.close_ts, self.i0, self.i1)))


@njit(cache=True)
def _keys_session(ts, bin_ns):
    n = len(ts)
    key = np.empty(n, np.int64)
    start = np.empty(n, np.int64)
    cur = -(1 << 60)
    first = 0
    for i in range(n):
        d = ts[i] // 86400000000000
        if d != cur:
            cur = d
            first = ts[i]
        k = (ts[i] - first) // bin_ns
        key[i] = d * 100000 + k
        start[i] = first + k * bin_ns
    return key, start


def _native(ts, o, h, l, c, v, bar_ns):
    n = len(ts)
    idx = np.arange(n, dtype=np.int64)
    return Bars(np.asarray(ts, np.int64), np.asarray(o, float), np.asarray(h, float), np.asarray(l, float),
                np.asarray(c, float), np.asarray(v, float), np.asarray(ts, np.int64) + bar_ns, idx, idx + 1)


def resample(ts, o, h, l, c, v, src_ns: int, tf: str, session: bool, crypto: bool = False) -> Bars:
    """Resample source bars (start times `ts`, duration `src_ns`) to timeframe `tf`."""
    ts = np.ascontiguousarray(ts, np.int64)
    tf_ns = TF_NS[tf]
    if tf_ns == src_ns:
        return _native(ts, o, h, l, c, v, src_ns)
    if tf_ns < src_ns:
        raise ValueError(f"cannot resample {src_ns} ns bars to {tf}")
    if len(ts) > 1 and not (np.diff(ts) > 0).all():
        raise ValueError("source timestamps are not strictly increasing")
    if tf == "1W":
        d = ts // DAY
        wd = (d + 3) % 7                         # 0 = Monday
        wk = (d + 3) // 7
        if not crypto:
            wk = wk + (wd >= 5)
        key, start = wk.astype(np.int64), (wk * 7 - 3) * DAY
    elif tf == "1D":
        d = ts // DAY
        key, start = d, d * DAY
    elif session:
        key, start = _keys_session(ts, tf_ns)
    else:
        key = ts // tf_ns
        start = key * tf_ns
    return _agg(key.astype(np.int64), start.astype(np.int64), ts, o, h, l, c, v, src_ns)


def _agg(key, start, ts, o, h, l, c, v, src_ns):
    o, h, l, c, v = (np.ascontiguousarray(x, float) for x in (o, h, l, c, v))
    n = len(key)
    if n == 0:
        z = np.empty(0, np.int64)
        e = np.empty(0)
        return Bars(z, e, e, e, e, e, z, z, z)
    brk = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    if len(key) > 1 and not (np.diff(key) >= 0).all():
        raise ValueError("bin keys are not monotonic")
    i0 = brk.astype(np.int64)
    i1 = np.r_[brk[1:], n].astype(np.int64)
    ob, hb, lb, cb, vb = _reduce(i0, i1, o, h, l, c, v)
    return Bars(np.minimum(start[i0], ts[i0]), ob, hb, lb, cb, vb, ts[i1 - 1] + src_ns, i0, i1)


@njit(cache=True)
def _reduce(i0, i1, o, h, l, c, v):
    m = len(i0)
    oo = np.empty(m)
    hh = np.empty(m)
    ll = np.empty(m)
    cc = np.empty(m)
    vv = np.empty(m)
    for g in range(m):
        a = i0[g]
        b = i1[g]
        oo[g] = o[a]
        cc[g] = c[b - 1]
        mx = h[a]
        mn = l[a]
        s = 0.0
        for i in range(a, b):
            if h[i] > mx:
                mx = h[i]
            if l[i] < mn:
                mn = l[i]
            s += v[i]
        hh[g] = mx
        ll[g] = mn
        vv[g] = s
    return oo, hh, ll, cc, vv


def is_session(region: str, asset_class: str) -> bool:
    return region == "us" or asset_class in ("indices", "stooq stocks indices")


def is_crypto(asset_class: str) -> bool:
    return asset_class == "cryptocurrencies"


def visibility_ts(close_ts: np.ndarray) -> np.ndarray:
    """Timestamps to hand to fastsim as the HTF 'open' array so that its rule (HTF bar j is visible at entry
    open t iff j = k-1, k = last index with ts[k] <= t) becomes: j = last HTF bar with close_ts[j] <= t.
    vis[m] = close_ts[m-1]; vis[0] = close_ts[0] - 1 (strictly increasing)."""
    if len(close_ts) == 0:
        return close_ts.astype(np.int64)
    vis = np.empty(len(close_ts), np.int64)
    vis[1:] = close_ts[:-1]
    vis[0] = close_ts[0] - 1
    return vis
