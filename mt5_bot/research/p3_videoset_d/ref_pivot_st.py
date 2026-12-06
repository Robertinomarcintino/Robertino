# -*- coding: utf-8 -*-
"""Second port of the Pivot Point SuperTrend indicator (Pine v4), written bar by bar from the source with pine_ref. Independent of ind_pivot_st.py."""
from __future__ import annotations

import numpy as np

from . import pine_ref as R

NAN = float("nan")


def _nzr(x, repl):
    return repl if x != x else x


def _tf(x):
    """Pine v4 float used as a condition: false for na and 0."""
    return x == x and x != 0.0


def compute(bars, pivot_period=2, factor=3, atr_period=10, show_pivot=False, show_labels=True, show_center_line=False, show_support_resistance=False, pivot_ties="all"):
    H, L, C = (list(map(float, bars[k])) for k in ("h", "l", "c"))
    n = len(C)
    PH = R.pivothigh(H, pivot_period, pivot_period, ties=pivot_ties)
    PL = R.pivotlow(L, pivot_period, pivot_period, ties=pivot_ties)
    A = R.atr(H, L, C, atr_period)
    names = ("trend", "trail", "line_state", "tup", "tdown", "center", "ph", "pl", "ph_mark", "pl_mark", "resistance", "support", "buy", "sell", "buy_label", "sell_label", "change")
    out = {k: [] for k in names}
    center = NAN                         # var float center = na
    TUp, TDn, Trend, support, resistance = [], [], [], [], []
    for i in range(n):
        ph, pl = PH[i], PL[i]
        last_pivot = ph if _tf(ph) else (pl if _tf(pl) else NAN)
        if _tf(last_pivot):
            if center != center:
                center = last_pivot
            else:
                center = (center * 2 + last_pivot) / 3
        Up = center - factor * A[i]
        Dn = center + factor * A[i]
        tu1, td1 = R.back(TUp, i, 1), R.back(TDn, i, 1)
        tu = (NAN if (Up != Up or tu1 != tu1) else max(Up, tu1)) if R.back(C, i, 1) > tu1 else Up
        td = (NAN if (Dn != Dn or td1 != td1) else min(Dn, td1)) if R.back(C, i, 1) < td1 else Dn
        TUp.append(tu)
        TDn.append(td)
        if C[i] > td1:
            tr_ = 1.0
        elif C[i] < tu1:
            tr_ = -1.0
        else:
            tr_ = _nzr(R.back(Trend, i, 1), 1.0)
        Trend.append(tr_)
        support.append(pl if _tf(pl) else R.back(support, i, 1))
        resistance.append(ph if _tf(ph) else R.back(resistance, i, 1))
        pt = R.back(Trend, i, 1)
        buy = tr_ == 1 and pt == -1
        sell = tr_ == -1 and pt == 1
        ptz = _nzr(pt, 0.0)
        out["trend"].append(tr_)
        out["trail"].append(tu if tr_ == 1 else td)
        out["line_state"].append(1.0 if (tr_ == 1 and ptz == 1) else (-1.0 if (tr_ == -1 and ptz == -1) else 0.0))
        out["tup"].append(tu)
        out["tdown"].append(td)
        out["center"].append(center)
        out["ph"].append(ph)
        out["pl"].append(pl)
        out["ph_mark"].append(ph == ph)
        out["pl_mark"].append(pl == pl)
        out["resistance"].append(resistance[-1])
        out["support"].append(support[-1])
        out["buy"].append(buy)
        out["sell"].append(sell)
        out["buy_label"].append(buy and bool(show_labels))
        out["sell_label"].append(sell and bool(show_labels))
        d = tr_ - pt
        out["change"].append(_tf(d))
    return {k: np.asarray(v, dtype=np.float64) for k, v in out.items()}
