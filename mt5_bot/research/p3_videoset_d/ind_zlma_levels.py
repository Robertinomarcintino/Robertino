# -*- coding: utf-8 -*-
"""Fast port of the 'Zero-Lag MA Trend Levels' overlay (Pine version 5): an EMA, a zero-lag MA built from it, crossings of the two as trend changes, a held level box (top / bottom) drawn at each
change from the zero-lag MA and the ATR(200), and arrow labels when price re-crosses the box edge. Engineering rebuild only: no strategy, no result.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as ta

META = {
    "name": "Zero-Lag MA Trend Levels",
    "author": "ChartPrime (publication handle)",
    "source_file": "/home/user/owner_private/indicators/videos/zero_lag_ma_trend_levels__ChartPrime__vNA_owner_paste.pine",
    "source_sha256": "11fe3b96e098f7bc83c159ba37a55109981deb02255332ee2aa318eeb923b26d",
    "pine_version": 5,
    # atr_len is a literal constant in the source (not an input)
    "defaults": {"length": 15, "show_levels": True, "atr_len": 200},
    "outputs": {
        "zlma": {"kind": "line", "desc": "zero-lag moving average (ema of close + (close - ema))"},
        "ema": {"kind": "line", "desc": "EMA of close"},
        "zlma_dir": {"kind": "side", "desc": "colour of the zero-lag line: +1 if zlma > zlma 3 bars back, -1 if below, 0 if equal or na; direction role"},
        "ema_state": {"kind": "side", "desc": "colour of the EMA line and the fill: +1 if ema < zlma, else -1 (the script has no third colour); direction role"},
        "signal_up": {"kind": "event", "desc": "zlma crosses over ema (diamond at zlma, new box); signal role"},
        "signal_dn": {"kind": "event", "desc": "zlma crosses under ema (diamond at zlma, new box); signal role"},
        "atr_level": {"kind": "value", "desc": "ATR(200) used for the box height"},
        "box_top": {"kind": "zone", "desc": "top edge of the latest box, held from the signal bar until the next signal (NaN before the first signal or if show_levels is false); up box: zlma, down box: zlma + ATR"},
        "box_bottom": {"kind": "zone", "desc": "bottom edge of the latest box, held (up box: zlma - ATR, down box: zlma)"},
        "box_side": {"kind": "side", "desc": "+1 while the latest box is an up box, -1 for a down box, 0 before the first one; direction role"},
        "retest_dn": {"kind": "event", "desc": "down arrow label: high crosses under the box bottom, no signal on this or the previous bar, ema > zlma; the label is drawn on the PREVIOUS bar but created on this bar (event kept on the creating bar); signal role"},
        "retest_up": {"kind": "event", "desc": "up arrow label: low crosses over the box top, no signal on this or the previous bar, ema < zlma; same drawing shift; signal role"},
        "retest_dn_level": {"kind": "line", "desc": "price at which the down arrow is drawn (high of the previous bar) on a retest_dn bar, else NaN"},
        "retest_up_level": {"kind": "line", "desc": "price at which the up arrow is drawn (low of the previous bar) on a retest_up bar, else NaN"},
    },
}


def compute(bars: dict, length: int = 15, show_levels: bool = True, atr_len: int = 200) -> dict:
    h = np.asarray(bars["h"], dtype=np.float64)
    l = np.asarray(bars["l"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    n = len(c)
    atr = ta.atr(h, l, c, atr_len)
    ema = ta.ema(c, length)
    zl = ta.ema(c + (c - ema), length)
    sig_up = ta.crossover(zl, ema)
    sig_dn = ta.crossunder(zl, ema)
    zl3 = ta.shift(zl, 3)
    with np.errstate(invalid="ignore"):
        zdir = np.where(zl > zl3, 1.0, np.where(zl < zl3, -1.0, 0.0))
        ema_state = np.where(ema < zl, 1.0, -1.0)
    top = np.full(n, np.nan)
    bot = np.full(n, np.nan)
    side = np.zeros(n)
    if show_levels:
        t_cur = b_cur = np.nan
        s_cur = 0.0
        for i in range(n):
            if sig_up[i]:
                t_cur, b_cur, s_cur = zl[i], zl[i] - atr[i], 1.0
            elif sig_dn[i]:
                t_cur, b_cur, s_cur = zl[i] + atr[i], zl[i], -1.0
            top[i], bot[i], side[i] = t_cur, b_cur, s_cur
    chk = sig_up | sig_dn
    chk1 = ta.shift(chk, 1, False)
    with np.errstate(invalid="ignore"):
        ret_dn = ta.crossunder(h, bot) & ~chk1 & ~chk & (ema > zl)
        ret_up = ta.crossover(l, top) & ~chk & ~chk1 & (ema < zl) & ~ret_dn
    if not show_levels:
        ret_dn = np.zeros(n, dtype=bool)
        ret_up = np.zeros(n, dtype=bool)
    return {
        "zlma": zl, "ema": ema, "zlma_dir": zdir, "ema_state": ema_state, "signal_up": sig_up, "signal_dn": sig_dn, "atr_level": atr,
        "box_top": top, "box_bottom": bot, "box_side": side, "retest_dn": ret_dn, "retest_up": ret_up,
        "retest_dn_level": np.where(ret_dn, ta.shift(h, 1), np.nan), "retest_up_level": np.where(ret_up, ta.shift(l, 1), np.nan),
    }
