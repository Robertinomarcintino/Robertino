# -*- coding: utf-8 -*-
"""Second port of the Supertrend indicator (Pine v4), written bar by bar from the source with pine_ref. Independent of ind_supertrend.py."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nzr(x, repl):
    return repl if x != x else x


def compute(bars, periods=10, multiplier=3.0, change_atr=True, src="hl2", show_signals=True, bar0_change=False):
    H, L, C, O = (list(map(float, bars[k])) for k in ("h", "l", "c", "o"))
    n = len(C)
    if isinstance(src, str):
        fn = {"hl2": lambda i: (H[i] + L[i]) / 2.0, "close": lambda i: C[i], "open": lambda i: O[i], "high": lambda i: H[i], "low": lambda i: L[i],
              "hlc3": lambda i: (H[i] + L[i] + C[i]) / 3.0, "ohlc4": lambda i: (O[i] + H[i] + L[i] + C[i]) / 4.0}[src]
        S = [fn(i) for i in range(n)]
    else:
        S = list(map(float, src))
    atr_rma = R.atr(H, L, C, periods)
    atr_sma = R.sma(R.tr(H, L, C), periods)
    up, dn, trend = [], [], []
    for i in range(n):
        a = atr_rma[i] if change_atr else atr_sma[i]
        u = S[i] - multiplier * a
        up1 = _nzr(R.back(up, i, 1), u)
        if R.back(C, i, 1) > up1:
            u = max(u, up1)
        up.append(u)
        d = S[i] + multiplier * a
        dn1 = _nzr(R.back(dn, i, 1), d)
        if R.back(C, i, 1) < dn1:
            d = min(d, dn1)
        dn.append(d)
        tr_ = _nzr(R.back(trend, i, 1), 1.0)
        if tr_ == -1 and C[i] > dn1:
            tr_ = 1.0
        elif tr_ == 1 and C[i] < up1:
            tr_ = -1.0
        trend.append(tr_)
    out = {k: [] for k in ("trend", "up_line", "dn_line", "up_band", "dn_band", "buy", "sell", "buy_label", "sell_label", "change")}
    for i in range(n):
        pt = R.back(trend, i, 1)
        buy = trend[i] == 1 and pt == -1
        sell = trend[i] == -1 and pt == 1
        if pt != pt:
            chg = bool(bar0_change)
        else:
            chg = trend[i] != pt
        out["trend"].append(trend[i])
        out["up_line"].append(up[i] if trend[i] == 1 else NAN)
        out["dn_line"].append(NAN if trend[i] == 1 else dn[i])
        out["up_band"].append(up[i])
        out["dn_band"].append(dn[i])
        out["buy"].append(buy)
        out["sell"].append(sell)
        out["buy_label"].append(buy and bool(show_signals))
        out["sell_label"].append(sell and bool(show_signals))
        out["change"].append(chg)
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
