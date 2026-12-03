# -*- coding: utf-8 -*-
"""S15, confirmed exhaustion (programme v1.21 s3p): signal tables for the four entry variants and the descriptive events.

Long side described; the short side runs the same code on the mirrored series (o,h,l,c -> -o,-l,-h,-c, EMA negated, trend flags swapped) and the
prices are negated back, exactly as the stage-3 signal library does. A = ATR(20) at bar X (also used as A of every row, whatever the signal bar).
Conditions at X use bars <= X only: stretch EMA20[X] - low[X] >= k A (D2 k = 2, D3 k = 3); range >= 1.5 A; low[X] <= every low of bars X-19..X
(ties allowed); close >= (high + low) / 2 (the midpoint counts); V1: tick volume[X] >= 2 x mean of the 20 bars before X (zero mean: false).
Entry variants (one row per X and variant; the stop is low[X] - 0.25 A for all):
  N0 market, i_sig = X.
  N1 stop order at high[X] + 0.1 A, i_sig = X, valid on bars X+1..X+3; the order lives up to and including the first bar that trades below low[X]
     (``expire_bars`` = min(3, that bar - X)); in that bar the fill is checked first ("unless an EARLIER bar traded below").
  N2 first bar k in X+1..X+3 with close > high[X] + 0.1 A and no bar X+1..k trading below low[X]; market, i_sig = k (enter next open).
  N3 limit at high[X], i_sig = k (the N2 bar), valid on bars k+1..k+6, living up to and including the first bar after k that trades below low[X]
     (the fill is checked first in that bar, as for s3c limits).
``expire_bars`` is the only field that reads bars after i_sig: it only encodes the cancellation rule, the simulator reveals the same information
bar by bar (tested at trade level with twin series). Columns d3 / v1 flag the variants, ``x_idx`` is the bar X, ``trend_ok`` is read at i_sig."""
from __future__ import annotations

import numpy as np
import pandas as pd

STRETCH = {"D2": 2.0, "D3": 3.0}
RANGE_A = 1.5
LOOK = 20
VOL_MULT = 2.0
ORDER_A = 0.1
STOP_A = 0.25
N1_BARS, N2_BARS, N3_BARS = 3, 3, 6
WIN = 10                                   # bars after X that matter (k + 6 <= X + 9)
HOLD_SHORT, HOLD_LONG, MEAN_WIN = 3, 32, 32
ENTRIES = ("N0", "N1", "N2", "N3")
COLUMNS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "A", "trend_ok", "d3", "v1", "x_idx", "entry"]


def x_flags(o, h, l, c, A, ema, v) -> dict:
    """Boolean arrays over bars (long orientation): the stretch, range, extreme, close-half and volume conditions at each bar."""
    n = len(c)
    with np.errstate(invalid="ignore"):
        fin = np.isfinite(A) & np.isfinite(ema) & (A > 0)
        low20 = pd.Series(l).rolling(LOOK, min_periods=LOOK).min().to_numpy()
        mv = pd.Series(v).rolling(LOOK, min_periods=LOOK).mean().shift(1).to_numpy()
        d2 = fin & (ema - l >= STRETCH["D2"] * A)
        d3 = fin & (ema - l >= STRETCH["D3"] * A)
        rng = fin & (h - l >= RANGE_A * A)
        ext = np.isfinite(low20) & (l <= low20)
        half = c >= (h + l) / 2.0
        v1 = np.isfinite(mv) & (mv > 0) & (v >= VOL_MULT * mv)
    return {"d2": d2, "d3": d3, "range": rng, "extreme": ext, "upper_half": half, "v1": v1, "is_x": d2 & rng & ext & half,
            "stretched_extreme": d2 & ext}


def _after(arr, x, fill, width=WIN):
    """Matrix [len(x), width]: arr[x + 1 .. x + width], ``fill`` beyond the data."""
    n = len(arr)
    idx = x[:, None] + np.arange(1, width + 1)[None, :]
    out = np.full(idx.shape, fill, dtype=np.float64)
    ok = idx < n
    out[ok] = arr[idx[ok]]
    return out


def rows_long(o, h, l, c, A, ema, v, trend_ok) -> pd.DataFrame:
    """All S15 rows (every entry variant, every X with D2 and V0; the d3 / v1 columns flag the narrower variants), long side."""
    f = x_flags(o, h, l, c, A, ema, v)
    x = np.nonzero(f["is_x"])[0]
    if not len(x):
        return pd.DataFrame(columns=COLUMNS)
    ax = A[x]
    hx, lx = h[x], l[x]
    stop = lx - STOP_A * ax
    lows = _after(l, x, np.inf)
    cls = _after(c, x, -np.inf)
    broke = lows < lx[:, None]                                         # [x, m-1] bar X+m trades below low[X]
    kb = np.where(broke.any(axis=1), broke.argmax(axis=1) + 1, WIN + 1)    # first breaking bar offset (WIN + 1: none within the window)
    base = {"side": np.ones(len(x), np.int8), "stop_price": stop, "A": ax, "d3": f["d3"][x], "v1": f["v1"][x], "x_idx": x}
    out = []

    def add(i_sig, sel, entry, etype, price, expire):
        d = {k: (vv[sel] if isinstance(vv, np.ndarray) else vv) for k, vv in base.items()}
        i_sig = np.asarray(i_sig)[sel] if not np.isscalar(i_sig) else i_sig
        df = pd.DataFrame({"i_sig": i_sig, **d})
        df["entry_type"] = etype
        df["entry_price"] = price[sel] if isinstance(price, np.ndarray) else price
        df["expire_bars"] = expire[sel] if isinstance(expire, np.ndarray) else expire
        df["entry"] = entry
        out.append(df)

    allx = np.ones(len(x), bool)
    add(x, allx, "N0", "market", np.nan, 0)
    add(x, allx, "N1", "stop", hx + ORDER_A * ax, np.minimum(N1_BARS, kb))
    # N2: first of the 3 bars after X that closes above high[X] + 0.1 A with no bar X+1..k below low[X]
    cond = (cls[:, :N2_BARS] > (hx + ORDER_A * ax)[:, None]) & (np.arange(1, N2_BARS + 1)[None, :] < kb[:, None])
    has = cond.any(axis=1)
    m = np.where(has, cond.argmax(axis=1) + 1, 0)                      # offset of the confirmation bar
    k_sig = x + m
    add(k_sig, has, "N2", "market", np.nan, 0)
    kb_after = kb                                                       # first break offset from X; > m by construction
    exp3 = np.minimum(N3_BARS, kb_after - m)
    add(k_sig, has, "N3", "limit", hx, exp3)
    df = pd.concat(out, ignore_index=True)
    ti = np.asarray(trend_ok, bool)
    df["trend_ok"] = ti[df["i_sig"].to_numpy(np.int64)]
    df["i_sig"] = df["i_sig"].astype(np.int64)
    return df[COLUMNS]


def build(frame: pd.DataFrame, A, ema20, trend_long, trend_short) -> pd.DataFrame:
    """Both sides, sorted by (i_sig, side desc, entry). ``A``, ``ema20`` per bar (engine ATR(20), pandas ewm span 20 min_periods 20)."""
    o, h, l, c = (frame[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    v = np.nan_to_num(frame["tick_volume"].to_numpy(np.float64)) if "tick_volume" in frame.columns else np.zeros(len(c))
    lo = rows_long(o, h, l, c, A, ema20, v, trend_long)
    sh = rows_long(-o, -l, -h, -c, A, -ema20, v, trend_short)
    if len(sh):
        sh["side"] = np.int8(-1)
        sh["stop_price"] = -sh["stop_price"]
        sh["entry_price"] = -sh["entry_price"]
    df = pd.concat([lo, sh], ignore_index=True)
    if not len(df):
        return pd.DataFrame(columns=COLUMNS)
    df["side"] = df["side"].astype(np.int8)
    df = df.sort_values(["i_sig", "side", "entry"], ascending=[True, False, True], kind="stable").reset_index(drop=True)
    df["expire_bars"] = df["expire_bars"].astype(np.float64)
    return df


def descriptive_events(frame: pd.DataFrame, A, ema20) -> pd.DataFrame:
    """One row per candle X (D2, V0) and per comparison bar (same stretch D2 and 20-bar extreme, but range < 1.5 A or close in the wrong half), both
    sides: time, group, holds for 3 and 32 bars, mean reached within 32 bars before the extreme breaks, N2 confirmation. Bars with fewer than 32
    bars after them are left out. The mean = EMA20 at the candle."""
    o, h, l, c = (frame[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    t = frame["time"].to_numpy(np.int64)
    n = len(c)
    parts = []
    for side, (oo, hh, ll, cc, ee) in ((1, (o, h, l, c, ema20)), (-1, (-o, -l, -h, -c, -ema20))):
        f = x_flags(oo, hh, ll, cc, A, ee, np.zeros(n))
        for grp, mask in (("X", f["is_x"]), ("comparison", f["stretched_extreme"] & ~f["is_x"])):
            x = np.nonzero(mask & (np.arange(n) + MEAN_WIN < n))[0]
            if not len(x):
                continue
            lows = _after(ll, x, np.inf, MEAN_WIN)
            highs = _after(hh, x, -np.inf, MEAN_WIN)
            cls = _after(cc, x, -np.inf, MEAN_WIN)
            lx, hx, ax, mean = ll[x], hh[x], A[x], ee[x]
            broke = lows < lx[:, None]
            kb = np.where(broke.any(axis=1), broke.argmax(axis=1) + 1, MEAN_WIN + 1)
            reach = highs >= mean[:, None]
            first_reach = np.where(reach.any(axis=1), reach.argmax(axis=1) + 1, MEAN_WIN + 1)
            cond = (cls[:, :N2_BARS] > (hx + ORDER_A * ax)[:, None]) & (np.arange(1, N2_BARS + 1)[None, :] < kb[:, None])
            parts.append(pd.DataFrame({"t": t[x], "side": side, "group": grp, "hold3": kb > HOLD_SHORT, "hold32": kb > HOLD_LONG,
                                       "mean_before_break": first_reach < kb, "n2": cond.any(axis=1)}))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["t", "side", "group", "hold3", "hold32", "mean_before_break", "n2"])
