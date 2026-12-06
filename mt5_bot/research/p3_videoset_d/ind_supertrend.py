# -*- coding: utf-8 -*-
"""Fast port of the 'Supertrend' indicator (Pine v4, source in the private folder). Engineering rebuild only.

Logic (own words): two bands from a price source +/- multiplier * ATR; the lower band only ratchets up while the previous close is above its previous value, the upper band only ratchets down
while the previous close is below its previous value; the trend flips to +1 when it was -1 and the close is above the previous upper band, to -1 when it was +1 and the close is below the previous
lower band. The ATR has two selectable methods (built-in ATR = RMA of true range, or a plain SMA of the true range).
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "Supertrend (ATR bands, trend flips on the previous band)",
    "author": "KivancOzbilgic",
    "source_file": "/home/user/owner_private/indicators/videos/supertrend__KivancOzbilgic__v3.0.pine",
    "source_sha256": "0e856ec4b920f2adc6adac2efc69e9d875b0d556cd3fbb1ef245141ec64eee2b",
    "pine_version": 4,
    "defaults": {"periods": 10, "multiplier": 3.0, "change_atr": True, "src": "hl2", "show_signals": True},
    "outputs": {
        "trend": {"kind": "side", "desc": "+1 up-trend, -1 down-trend (starts at +1 on bar 0, as the script's own initial value). Direction role."},
        "up_line": {"kind": "line", "desc": "lower band, only on bars with trend +1, else NaN (plotted green line). Stop / zone role."},
        "dn_line": {"kind": "line", "desc": "upper band, only on bars with trend -1, else NaN (plotted red line). Stop / zone role."},
        "up_band": {"kind": "line", "desc": "lower band value on every bar (after the ratchet), the script's own series."},
        "dn_band": {"kind": "line", "desc": "upper band value on every bar (after the ratchet), the script's own series."},
        "buy": {"kind": "event", "desc": "trend turned from -1 to +1 on this bar (circle 'UpTrend Begins' and alert 'SuperTrend Buy'). Signal role, long."},
        "sell": {"kind": "event", "desc": "trend turned from +1 to -1 on this bar (circle 'DownTrend Begins' and alert 'SuperTrend Sell'). Signal role, short."},
        "buy_label": {"kind": "event", "desc": "the 'Buy' label mark: buy and the show-signals input (default on)."},
        "sell_label": {"kind": "event", "desc": "the 'Sell' label mark: sell and the show-signals input (default on)."},
        "change": {"kind": "event", "desc": "trend differs from the previous bar (alert 'Direction Change'). Signal role, either side."},
    },
}

_SRC = ("hl2", "close", "open", "high", "low", "hlc3", "ohlc4")


def _source(bars, src):
    if not isinstance(src, str):
        return np.asarray(src, dtype=np.float64)
    if src not in _SRC:
        raise ValueError("src must be one of %s" % (_SRC,))
    if src == "hl2":
        return T.hl2(bars["h"], bars["l"])
    if src == "hlc3":
        return T.hlc3(bars["h"], bars["l"], bars["c"])
    if src == "ohlc4":
        return T.ohlc4(bars["o"], bars["h"], bars["l"], bars["c"])
    return np.asarray(bars[{"close": "c", "open": "o", "high": "h", "low": "l"}[src]], dtype=np.float64)


def compute(bars, periods=10, multiplier=3.0, change_atr=True, src="hl2", show_signals=True, bar0_change=False):
    """bar0_change (ASSUMED False): value of the direction-change alert on bar 0, where the previous trend is na (a comparison with na is taken as false). True = IEEE reading (na != x is true)."""
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    n = len(c)
    s = _source(bars, src)
    atrv = T.atr(h, l, c, periods) if change_atr else T.sma(T.tr(h, l, c), periods)
    up_raw = s - multiplier * atrv
    dn_raw = s + multiplier * atrv
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    trend = np.ones(n)
    for i in range(n):
        u0 = up_raw[i]
        d0 = dn_raw[i]
        if i > 0:
            u1 = up[i - 1] if up[i - 1] == up[i - 1] else u0
            d1 = dn[i - 1] if dn[i - 1] == dn[i - 1] else d0
            pc = c[i - 1]
        else:
            u1, d1, pc = u0, d0, np.nan
        # NaN comparisons are false, so the band stays raw while anything is na
        up[i] = max(u0, u1) if (pc > u1) else u0
        dn[i] = min(d0, d1) if (pc < d1) else d0
        t = trend[i - 1] if i > 0 else 1.0
        if t == -1 and c[i] > d1:
            t = 1.0
        elif t == 1 and c[i] < u1:
            t = -1.0
        trend[i] = t
    prev = T.shift(trend, 1)
    buy = (trend == 1) & (prev == -1)
    sell = (trend == -1) & (prev == 1)
    chg = trend != prev
    if not bar0_change and n:
        chg[0] = False
    return {
        "trend": trend,
        "up_line": np.where(trend == 1, up, np.nan),
        "dn_line": np.where(trend == 1, np.nan, dn),
        "up_band": up,
        "dn_band": dn,
        "buy": buy,
        "sell": sell,
        "buy_label": buy & bool(show_signals),
        "sell_label": sell & bool(show_signals),
        "change": chg,
    }
