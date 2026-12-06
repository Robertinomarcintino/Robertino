# -*- coding: utf-8 -*-
"""Fast port of the 'Pivot Point SuperTrend' indicator (Pine v4, source in the private folder). Engineering rebuild only.

Logic (own words): pivot highs / lows (same number of bars left and right) are confirmed that many bars late; a centre line is built as a running weighted average of the confirmed pivots
(old value weight 2, new pivot weight 1, divided by 3; the first pivot starts it). ATR bands around the centre line are ratcheted like a supertrend and the trend flips when the close passes the
previous opposite band. Each pivot value is kept on the CONFIRMING bar (the bar where the script can first know it); the original's plot offsets that move some marks back onto the pivot bar are
display-only and are not reproduced.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "Pivot Point SuperTrend",
    "author": "LonesomeTheBlue",
    "source_file": "/home/user/owner_private/indicators/videos/pivot_point_supertrend__LonesomeTheBlue__vNA_owner_paste.pine",
    "source_sha256": "219a220b335b99f122d80bf811c86540efdaafd220588fea75759893ded4c46c",
    "pine_version": 4,
    "defaults": {"pivot_period": 2, "factor": 3, "atr_period": 10, "show_pivot": False, "show_labels": True, "show_center_line": False, "show_support_resistance": False},
    "outputs": {
        "trend": {"kind": "side", "desc": "+1 / -1 trend (starts +1). Direction role."},
        "trail": {"kind": "line", "desc": "trailing stop line of the current trend: lower band in trend +1, upper band in trend -1 (NaN until the bands exist). Stop / zone role."},
        "line_state": {"kind": "side", "desc": "colour state of the trailing line: +1 lime (trend +1 for two bars in a row), -1 red (same for -1), 0 no colour (flip bar or start)."},
        "tup": {"kind": "line", "desc": "lower band after the ratchet (script's own series)."},
        "tdown": {"kind": "line", "desc": "upper band after the ratchet (script's own series)."},
        "center": {"kind": "line", "desc": "running weighted pivot centre line (NaN until the first pivot is confirmed); drawn only if the centre-line input is on."},
        "ph": {"kind": "value", "desc": "pivot-high price (the high of the bar `pivot_period` bars back), present only on the CONFIRMING bar, else NaN."},
        "pl": {"kind": "value", "desc": "pivot-low price (the low of the bar `pivot_period` bars back), present only on the CONFIRMING bar, else NaN."},
        "ph_mark": {"kind": "event", "desc": "a pivot high is confirmed on this bar (the 'H' mark; the original draws it `pivot_period` bars back, here it stays on the confirming bar; shown only if the pivot input is on)."},
        "pl_mark": {"kind": "event", "desc": "a pivot low is confirmed on this bar (the 'L' mark, same remark)."},
        "resistance": {"kind": "line", "desc": "price of the last confirmed pivot high, carried forward from its confirming bar (NaN before the first). Drawn (shifted back by the period) only if the S/R input is on. Zone role."},
        "support": {"kind": "line", "desc": "price of the last confirmed pivot low, carried forward from its confirming bar. Zone role."},
        "buy": {"kind": "event", "desc": "trend turned from -1 to +1 (alert 'Buy Signal'). Signal role, long."},
        "sell": {"kind": "event", "desc": "trend turned from +1 to -1 (alert 'Sell Signal'). Signal role, short."},
        "buy_label": {"kind": "event", "desc": "the 'Buy' label mark: buy and the show-labels input (default on)."},
        "sell_label": {"kind": "event", "desc": "the 'Sell' label mark: sell and the show-labels input (default on)."},
        "change": {"kind": "event", "desc": "trend differs from the previous bar (alert 'Trend Changed'); false on bar 0 (the change of an na is na)."},
    },
}


def _truthy(x):
    return x == x and x != 0.0


def compute(bars, pivot_period=2, factor=3, atr_period=10, show_pivot=False, show_labels=True, show_center_line=False, show_support_resistance=False, pivot_ties="all"):
    """pivot_ties (ASSUMED 'all'): how equal neighbouring values are treated by the pivot built-in, see pine_ta.pivothigh."""
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    n = len(c)
    ph = T.pivothigh(h, pivot_period, pivot_period, ties=pivot_ties)
    pl = T.pivotlow(l, pivot_period, pivot_period, ties=pivot_ties)
    a = T.atr(h, l, c, atr_period)
    center = np.full(n, np.nan)
    cen = np.nan
    for i in range(n):
        if _truthy(ph[i]):
            lp = ph[i]
        elif _truthy(pl[i]):
            lp = pl[i]
        else:
            lp = np.nan
        if _truthy(lp):
            cen = lp if cen != cen else (cen * 2 + lp) / 3
        center[i] = cen
    up = center - factor * a
    dn = center + factor * a
    tup = np.full(n, np.nan)
    tdn = np.full(n, np.nan)
    trend = np.ones(n)
    for i in range(n):
        pc = c[i - 1] if i > 0 else np.nan
        tu1 = tup[i - 1] if i > 0 else np.nan
        td1 = tdn[i - 1] if i > 0 else np.nan
        tup[i] = float(np.maximum(up[i], tu1)) if pc > tu1 else up[i]
        tdn[i] = float(np.minimum(dn[i], td1)) if pc < td1 else dn[i]
        t1 = trend[i - 1] if i > 0 else 1.0
        if c[i] > td1:
            trend[i] = 1.0
        elif c[i] < tu1:
            trend[i] = -1.0
        else:
            trend[i] = t1
    trail = np.where(trend == 1, tup, tdn)
    prev = T.shift(trend, 1)
    prev0 = np.nan_to_num(prev, nan=0.0)
    line_state = np.where((trend == 1) & (prev0 == 1), 1.0, np.where((trend == -1) & (prev0 == -1), -1.0, 0.0))
    buy = (trend == 1) & (prev == -1)
    sell = (trend == -1) & (prev == 1)
    chg = (trend != prev)
    if n:
        chg[0] = False
    support = np.full(n, np.nan)
    resist = np.full(n, np.nan)
    s = r = np.nan
    for i in range(n):
        if _truthy(pl[i]):
            s = pl[i]
        if _truthy(ph[i]):
            r = ph[i]
        support[i] = s
        resist[i] = r
    return {
        "trend": trend, "trail": trail, "line_state": line_state, "tup": tup, "tdown": tdn, "center": center,
        "ph": ph, "pl": pl, "ph_mark": ~np.isnan(ph), "pl_mark": ~np.isnan(pl),
        "resistance": resist, "support": support,
        "buy": buy, "sell": sell, "buy_label": buy & bool(show_labels), "sell_label": sell & bool(show_labels), "change": chg,
    }
