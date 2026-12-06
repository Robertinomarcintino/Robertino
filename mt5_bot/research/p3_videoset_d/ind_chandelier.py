# -*- coding: utf-8 -*-
"""Fast port of the 'Chandelier Exit' indicator (Pine v6, source in the private folder). Engineering rebuild only.

Logic (own words): long stop = highest close (or high) of the look-back minus multiplier * ATR, short stop = lowest close (or low) plus multiplier * ATR. Each stop is only allowed to move in its
favourable direction while the previous close is on the right side of its previous value. The direction is +1 when the close is above the previous short stop, -1 when it is below the previous
long stop, otherwise unchanged (starts at +1).
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as T

META = {
    "name": "Chandelier Exit",
    "author": "everget",
    "source_file": "/home/user/owner_private/indicators/videos/chandelier_exit__everget__vNA_owner_paste.pine",
    "source_sha256": "d505921fb4b9b7933b45a443cd3c13c255b30fa6c6216e7061844d3fb62eceda",
    "pine_version": 6,
    "defaults": {"length": 22, "mult": 3.0, "use_close": True, "show_labels": True, "await_bar_confirmation": True},
    "outputs": {
        "dir": {"kind": "side", "desc": "+1 long state, -1 short state (starts at +1 on bar 0 as the script's own initial value). Direction role."},
        "long_stop_line": {"kind": "line", "desc": "long stop level, only while dir is +1, else NaN (green line). Stop / zone role."},
        "short_stop_line": {"kind": "line", "desc": "short stop level, only while dir is -1, else NaN (red line). Stop / zone role."},
        "long_stop": {"kind": "line", "desc": "long stop value on every bar (after the ratchet)."},
        "short_stop": {"kind": "line", "desc": "short stop value on every bar (after the ratchet)."},
        "buy": {"kind": "event", "desc": "dir turned from -1 to +1 (circle 'Long Stop Start' and alert 'CE Buy', alert confirmed-bar condition true on history). Signal role, long."},
        "sell": {"kind": "event", "desc": "dir turned from +1 to -1 (circle 'Short Stop Start' and alert 'CE Sell'). Signal role, short."},
        "buy_label": {"kind": "event", "desc": "the 'Buy' label mark: buy and the show-labels input (default on)."},
        "sell_label": {"kind": "event", "desc": "the 'Sell' label mark: sell and the show-labels input (default on)."},
        "change": {"kind": "event", "desc": "dir differs from the previous bar (alert 'CE Direction Change'). Signal role, either side."},
    },
}


def compute(bars, length=22, mult=3.0, use_close=True, show_labels=True, await_bar_confirmation=True, bar0_change=False):
    """await_bar_confirmation: the platform's confirmed-bar flag is true on every closed (historical) bar, so it has no effect here; it only matters on a live unfinished bar.
    bar0_change (ASSUMED False): value of the direction-change alert on bar 0 where the previous direction is na (comparison with na taken as false); True = na != x true."""
    h, l, c = (np.asarray(bars[k], dtype=np.float64) for k in ("h", "l", "c"))
    n = len(c)
    a = mult * T.atr(h, l, c, length)
    hi = T.highest(c, length) if use_close else T.highest(h, length)
    lo = T.lowest(c, length) if use_close else T.lowest(l, length)
    ls_raw = hi - a
    ss_raw = lo + a
    ls = np.full(n, np.nan)
    ss = np.full(n, np.nan)
    d = np.ones(n)
    cur = 1.0
    for i in range(n):
        if i > 0:
            lp = ls[i - 1] if ls[i - 1] == ls[i - 1] else ls_raw[i]
            sp = ss[i - 1] if ss[i - 1] == ss[i - 1] else ss_raw[i]
            pc = c[i - 1]
        else:
            lp, sp, pc = ls_raw[i], ss_raw[i], np.nan
        ls[i] = max(ls_raw[i], lp) if pc > lp else ls_raw[i]
        ss[i] = min(ss_raw[i], sp) if pc < sp else ss_raw[i]
        if c[i] > sp:
            cur = 1.0
        elif c[i] < lp:
            cur = -1.0
        d[i] = cur
    prev = T.shift(d, 1)
    buy = (d == 1) & (prev == -1)
    sell = (d == -1) & (prev == 1)
    chg = d != prev
    if not bar0_change and n:
        chg[0] = False
    return {
        "dir": d,
        "long_stop_line": np.where(d == 1, ls, np.nan),
        "short_stop_line": np.where(d == 1, np.nan, ss),
        "long_stop": ls,
        "short_stop": ss,
        "buy": buy,
        "sell": sell,
        "buy_label": buy & bool(show_labels),
        "sell_label": sell & bool(show_labels),
        "change": chg,
    }
