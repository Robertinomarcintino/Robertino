# -*- coding: utf-8 -*-
"""Per-trade bid/ask simulator for M1 and M2 (entry bar and stop reference chosen by the mechanism, not the next-bar
rule of ``sim/outcomes.py``). Same price conventions as the outcome library (checked against it in the tests):

  long : fills at open[k] + spread[k]; stop when low <= stop; target when high >= target; exits at bid.
  short: fills at bid open[k]; stop when high + spread >= stop; target when low + spread <= target
         (target level is compared with the ASK); exits at ask = bid + spread[exit bar].
  stop = fill -/+ D. A stop gap (open already beyond the stop) fills at that bar's open. Stop and target in the same
  bar: the stop is taken. Target fills at the target price (a favourable gap is not credited). Time exit at the CLOSE
  of the T-th bar counting the entry bar as bar 1. R = (exit - entry) / D - commission / D (commission: round trip,
  price units). No financing.
"""
from __future__ import annotations

import numpy as np

REASON_STOP, REASON_TARGET, REASON_TIME = 1, 2, 3


def simulate_trades(o, h, l, c, sp, k, dirn, D, T, tgt=None, comm: float = 0.0) -> dict:
    """Vectorised over trades. k: entry bar index; dirn: +1 long / -1 short; D: stop distance (price); T: holding
    bars (int, >= 1); tgt: target price (NaN = none). Trades that cannot complete inside the series get R = NaN."""
    o, h, l, c, sp = (np.asarray(a, np.float64) for a in (o, h, l, c, sp))
    k = np.asarray(k, np.int64)
    m = len(k)
    dirn = np.asarray(dirn, np.int64)
    D = np.asarray(D, np.float64)
    T = np.broadcast_to(np.asarray(T, np.int64), (m,)).copy()
    tg = np.full(m, np.nan) if tgt is None else np.broadcast_to(np.asarray(tgt, np.float64), (m,)).copy()
    n = len(o)
    r = np.full(m, np.nan)
    reason = np.zeros(m, np.int8)
    bars = np.zeros(m, np.int64)
    gap = np.zeros(m, bool)
    if m == 0:
        return {"r": r, "reason": reason, "bars": bars, "gap": gap, "entry": np.zeros(0), "stop": np.zeros(0)}
    kc = np.clip(k, 0, n - 1)
    lg = dirn == 1
    E = np.where(lg, o[kc] + sp[kc], o[kc])
    S = np.where(lg, E - D, E + D)
    valid = (k >= 0) & (k + T - 1 <= n - 1) & np.isfinite(D) & (D > 0) & np.isfinite(E) & (T >= 1)
    act = np.nonzero(valid)[0]
    for step in range(int(T[valid].max()) if valid.any() else 0):
        act = act[T[act] > step]
        if len(act) == 0:
            break
        kk = k[act] + step
        oo, hh, ll, cc, ss = o[kk], h[kk], l[kk], c[kk], sp[kk]
        s_, e_, d_, lg_ = S[act], E[act], D[act], lg[act]
        gp = np.where(lg_, oo <= s_, oo + ss >= s_)
        stop_hit = gp | np.where(lg_, ll <= s_, hh + ss >= s_)
        with np.errstate(invalid="ignore"):
            tg_hit = ~stop_hit & np.where(lg_, hh >= tg[act], ll + ss <= tg[act])
        time_hit = ~stop_hit & ~tg_hit & (step == T[act] - 1)
        done = stop_hit | tg_hit | time_hit
        if done.any():
            stop_fill = np.where(gp, np.where(lg_, oo, oo + ss), s_)
            time_fill = np.where(lg_, cc, cc + ss)
            px = np.where(stop_hit, stop_fill, np.where(tg_hit, tg[act], time_fill))
            res = np.where(lg_, px - e_, e_ - px) / d_ - comm / d_
            di = act[done]
            r[di] = res[done]
            reason[di] = np.where(stop_hit[done], REASON_STOP, np.where(tg_hit[done], REASON_TARGET, REASON_TIME))
            bars[di] = step + 1
            gap[di] = (stop_hit & gp)[done]
        act = act[~done]
    return {"r": r, "reason": reason, "bars": bars, "gap": gap, "entry": E, "stop": S}
