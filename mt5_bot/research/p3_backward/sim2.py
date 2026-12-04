# -*- coding: utf-8 -*-
"""s3aa part 2: trades of one definition on one instrument through the screening kernel (p3_indicators/kernel.py).

Market entry at the open of the bar after the decision bar (long at the ask: open + spread, short at the bid), stop 1 A and target 3 A from the actual fill
(A = ATR(14) of the decision bar, the same A as the label), time exit at the close of bar i + h (h bars counted from the entry bar), stop before target in a bar
that holds both, D-035 spread test, hourly spread and commission of cm-mt5-0.1. No financing in the kernel; financing is computed per trade next to it
(none / today's swap table / today's swap as a percentage of the price of the day), with the s3z code."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_trend import libz as Z
from research.p3_trend import trend as T

STOP_A, TARGET_R = 1.0, 3.0


class SimUnit:
    def __init__(self, u, A: np.ndarray):
        self.sym = u.symbol
        self.t, self.o, self.h, self.l, self.c = u.t, u.o, u.h, u.l, u.c
        self.sp, self.ok, self.comm = u.sp, u.ok, float(u.comm)
        self.A = np.ascontiguousarray(A, np.float64)
        self.swh, self.swl = core.swing_known(u.h, u.l)
        self.fs = Z.finance_spec(u.symbol)
        ratios = self.fs["ratios"] if self.fs else [0.0] * 7
        self.M, self.W, self.CP = T.bar_cumulatives(u.t, u.c, ratios)


def exit_spec(h_bars: int):
    return K.XSpec(name="BWD", target_r=TARGET_R, max_bars=int(h_bars))


def run_unit(su: SimUnit, i_sig: np.ndarray, side: int, h_bars: int, zero_cost: bool = False) -> dict:
    """Trades of signals at decision bars ``i_sig`` (sorted, local indices), all of one side (+1 long, -1 short). Returns arrays of the trades that were filled and
    ran to their exit, plus the status counts of every signal."""
    n = len(su.t)
    i_sig = np.asarray(i_sig, np.int64)
    empty = {"loc": np.zeros(0, np.int64), "i_ent": np.zeros(0, np.int64), "i_exit": np.zeros(0, np.int64), "r": np.zeros(0), "dist": np.zeros(0), "reason": np.zeros(0, np.int8),
             "fin_tab": np.zeros(0), "fin_pct": np.zeros(0), "nights": np.zeros(0), "status": np.zeros(len(K.STATUS_NAMES), np.int64), "n_signals": 0}
    if len(i_sig) == 0:
        return empty
    sp = np.zeros_like(su.sp) if zero_cost else su.sp
    comm = 0.0 if zero_cost else su.comm
    nxt = np.minimum(i_sig + 1, n - 1)
    sig = pd.DataFrame({"i_sig": i_sig, "side": np.full(len(i_sig), side, np.int64), "entry_type": "market", "entry_price": np.nan, "stop_price": su.o[nxt],
                        "expire_bars": 0.0, "cancel_level": np.nan, "cancel_side": 0.0, "natural_target": np.nan, "A": su.A[i_sig], "sdist_a": STOP_A, "oco": 0})
    sa = K.signal_arrays(sig)
    res = K.run_arrays(su.o, su.h, su.l, su.c, sp, su.ok, su.swh, su.swl, sa, exit_spec(h_bars))
    tk = np.nonzero(res.status == K.ST_OK)[0]
    status = np.bincount(res.status, minlength=len(K.STATUS_NAMES)).astype(np.int64)
    if not len(tk):
        return {**empty, "status": status, "n_signals": int(len(i_sig))}
    ie, ix, dist = res.i_ent[tk], res.i_exit[tk], res.dist[tk]
    s_ = np.full(len(tk), side, np.int64)
    gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
    if su.fs:
        fin = T.financing_price(s_, ie, ix, res.fill[tk], su.M, su.W, su.CP, su.fs)
        ft, fp, nights = np.asarray(fin["tab"], float) / dist, np.asarray(fin["pct"], float) / dist, np.asarray(fin["nights"], float)
    else:
        ft = fp = np.full(len(tk), np.nan)
        nights = (su.M[ix] - su.M[ie]).astype(float)
    return {"loc": i_sig[tk], "i_ent": ie, "i_exit": ix, "r": gross - comm / dist, "dist": dist, "reason": res.reason[tk].astype(np.int8), "fin_tab": ft, "fin_pct": fp,
            "nights": nights, "status": status, "n_signals": int(len(i_sig))}
