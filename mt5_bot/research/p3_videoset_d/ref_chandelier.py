# -*- coding: utf-8 -*-
"""Second port of the Chandelier Exit indicator (Pine v6), written bar by bar from the source with pine_ref. Independent of ind_chandelier.py."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nzr(x, repl):
    return repl if x != x else x


def compute(bars, length=22, mult=3.0, use_close=True, show_labels=True, await_bar_confirmation=True, bar0_change=False):
    H, L, C = (list(map(float, bars[k])) for k in ("h", "l", "c"))
    n = len(C)
    atr_s = R.atr(H, L, C, length)
    hi = R.highest(C if use_close else H, length)
    lo = R.lowest(C if use_close else L, length)
    long_stop, short_stop, dr = [], [], []
    dir_state = 1.0                       # the script's persistent integer
    for i in range(n):
        a = mult * atr_s[i]
        ls = hi[i] - a
        ls_prev = _nzr(R.back(long_stop, i, 1), ls)
        if R.back(C, i, 1) > ls_prev:
            ls = max(ls, ls_prev)
        long_stop.append(ls)
        ss = lo[i] + a
        ss_prev = _nzr(R.back(short_stop, i, 1), ss)
        if R.back(C, i, 1) < ss_prev:
            ss = min(ss, ss_prev)
        short_stop.append(ss)
        if C[i] > ss_prev:
            dir_state = 1.0
        elif C[i] < ls_prev:
            dir_state = -1.0
        dr.append(dir_state)
    out = {k: [] for k in ("dir", "long_stop_line", "short_stop_line", "long_stop", "short_stop", "buy", "sell", "buy_label", "sell_label", "change")}
    for i in range(n):
        pd = R.back(dr, i, 1)
        buy = dr[i] == 1 and pd == -1
        sell = dr[i] == -1 and pd == 1
        chg = bool(bar0_change) if pd != pd else (dr[i] != pd)
        out["dir"].append(dr[i])
        out["long_stop_line"].append(long_stop[i] if dr[i] == 1 else NAN)
        out["short_stop_line"].append(NAN if dr[i] == 1 else short_stop[i])
        out["long_stop"].append(long_stop[i])
        out["short_stop"].append(short_stop[i])
        out["buy"].append(buy)
        out["sell"].append(sell)
        out["buy_label"].append(buy and bool(show_labels))
        out["sell_label"].append(sell and bool(show_labels))
        out["change"].append(chg)
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
