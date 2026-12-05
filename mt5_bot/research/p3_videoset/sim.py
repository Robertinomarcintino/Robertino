# -*- coding: utf-8 -*-
"""Trades of one instrument and one definition: signals -> kernel -> trade arrays (R after costs, holding, nights, financing estimate)."""
from __future__ import annotations

import numpy as np

from . import defs as D
from . import kernel as K
from . import signals as S

TRADE_COLS = ("sig_i", "side", "ie", "ix", "fill", "dist", "exit_px", "reason", "held", "r", "stop_a")


def simulate(v: str, o, h, l, c, sp, ok, A, max_bars=None) -> tuple:
    """(sig, res): the signal dict and the kernel result. max_bars overrides the definition's bar limit (tests only)."""
    sig = S.build(v, o, h, l, c, A)
    if max_bars is not None:
        sig["maxb"][:] = int(max_bars)
    res = K.run(o, h, l, c, sp, ok, sig)
    return sig, res


def trades(sig: dict, res: dict, comm: float) -> dict:
    """Taken trades as arrays. r = side * (exit - fill) / dist - commission / dist (round-trip commission in price units)."""
    tk = np.nonzero(res["status"] == D.ST_TAKEN)[0]
    side = sig["side"][tk]
    dist = res["dist"][tk]
    fill = res["fill"][tk]
    r = side * (res["exit_px"][tk] - fill) / dist - float(comm) / dist
    return {"sig_i": sig["sig_i"][tk], "side": side.astype(np.int8), "ie": res["i_ent"][tk], "ix": res["i_exit"][tk], "fill": fill, "dist": dist, "exit_px": res["exit_px"][tk],
            "reason": res["reason"][tk], "held": res["held"][tk], "r": r, "stop_a": dist / sig["A"][tk]}


def fin_index(ix, reason, t, step):
    """Index at which the nights of a trade are counted: the open time of the exit bar, except an exit at a close (bar limit, close in the upper half), which is counted at the open of the next bar
    when that bar follows without a break (the close of bar x is the open of bar x + 1). As research/p3_macross/libma.fin_index."""
    n = len(t)
    nx = np.minimum(ix + 1, n - 1)
    contiguous = (ix + 1 <= n - 1) & ((t[nx] - t[ix]) == step)
    at_close = (reason == D.R_TIME) | (reason == D.R_UPPER)
    return np.where(at_close & contiguous, ix + 1, ix)


def financing(tr: dict, t, c, step, spec) -> dict:
    """nights held per trade and the financing estimate in R by today's swap table as it is (research/p3_trend/trend.financing_price, 'tab'; positive = paid). NaN where the swap mode is not
    calculated or the instrument has no row in the static table."""
    from research.p3_trend import trend as T
    n = len(tr["ie"])
    ratios = spec["ratios"] if spec else [0.0] * 7
    M_, W_, CP_ = T.bar_cumulatives(t, c, ratios)
    fx = fin_index(tr["ix"], tr["reason"], t, step)
    if spec and n:
        fin = T.financing_price(tr["side"].astype(np.int64), tr["ie"], fx, tr["fill"], M_, W_, CP_, spec)
        ft = np.asarray(fin["tab"], np.float64) / tr["dist"]
        nights = np.asarray(fin["nights"]).astype(np.int64)
    else:
        ft = np.full(n, np.nan)
        nights = (M_[fx] - M_[tr["ie"]]).astype(np.int64) if n else np.zeros(0, np.int64)
    return {"nights": nights, "fin_r": ft}
