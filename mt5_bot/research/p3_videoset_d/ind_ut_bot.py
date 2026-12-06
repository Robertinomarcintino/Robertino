# -*- coding: utf-8 -*-
"""Fast port of the 'UT Bot Alerts' indicator (Pine v4, source in the private folder). Engineering rebuild only.

Logic (own words): a trailing stop that sits sensitivity * ATR away from the price source, only ratcheting in the favourable direction while the source stays on the same side of it, jumping to
the other side when the source crosses it. Buy / sell marks where the (length-one EMA of the) source crosses the stop with the source on the matching side. The Heikin-Ashi input of the original
goes through a request for another symbol / candle type and is not available in the base: NotImplementedError when it is switched on.
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "UT Bot Alerts (ATR trailing stop)",
    "author": "QuantNomad",
    "source_file": "/home/user/owner_private/indicators/videos/ut_bot_alerts__QuantNomad_per_video__vNA_owner_paste.pine",
    "source_sha256": "0bebd35937ee061fa849e918c47703b5bf770da468fa8d44e7aae6830346e707",
    "pine_version": 4,
    "defaults": {"key_value": 1, "atr_period": 10, "heikin_ashi": False},
    "outputs": {
        "stop": {"kind": "line", "desc": "ATR trailing stop value (the script's own series; NaN while the ATR is not yet defined). Stop / zone role."},
        "pos": {"kind": "side", "desc": "+1 / -1 position state: set to +1 when the source crosses above the previous stop, -1 when it crosses below, otherwise kept (starts 0). Direction role."},
        "bar_state": {"kind": "side", "desc": "+1 when source > stop (green bar colour), -1 when source < stop (red bar colour), else 0. Direction role."},
        "buy": {"kind": "event", "desc": "'Buy' mark and alert 'UT Long': source above the stop and the source crossed over the stop on this bar. Signal role, long."},
        "sell": {"kind": "event", "desc": "'Sell' mark and alert 'UT Short': source below the stop and the stop crossed over the source on this bar. Signal role, short."},
    },
}


def compute(bars, key_value=1, atr_period=10, heikin_ashi=False):
    if heikin_ashi:
        raise NotImplementedError("Heikin-Ashi input goes through a security() request (other candle type); not in the base. See open_points/ut_bot.md")
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    n = len(c)
    src = c
    n_loss = key_value * T.atr(h, l, c, atr_period)
    stop = np.full(n, np.nan)
    pos = np.zeros(n)
    prev_stop = 0.0                       # nz(stop[1], 0)
    prev_pos = 0.0
    for i in range(n):
        s = src[i]
        s1 = src[i - 1] if i > 0 else np.nan
        ps = prev_stop
        if s > ps and s1 > ps:
            v = float(np.maximum(ps, s - n_loss[i]))
        elif s < ps and s1 < ps:
            v = float(np.minimum(ps, s + n_loss[i]))
        elif s > ps:
            v = s - n_loss[i]
        else:
            v = s + n_loss[i]
        if s1 < ps and s > ps:
            p = 1.0
        elif s1 > ps and s < ps:
            p = -1.0
        else:
            p = prev_pos
        stop[i] = v
        pos[i] = p
        prev_stop = v if v == v else 0.0
        prev_pos = p
    e = T.ema(src, 1)
    above = T.crossover(e, stop)
    below = T.crossover(stop, e)
    buy = (src > stop) & above
    sell = (src < stop) & below
    bar_state = np.where(src > stop, 1.0, np.where(src < stop, -1.0, 0.0))
    return {"stop": stop, "pos": pos, "bar_state": bar_state, "buy": buy, "sell": sell}
