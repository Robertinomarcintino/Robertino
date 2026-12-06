# -*- coding: utf-8 -*-
"""The wrapper of V2 / V3 (EMA200 filter, entry at the next open, stop k x unit from the fill, exit at the open after the opposite signal with or without the filter, reversal only if its own signal
passes the filter, at most 1,024 bars) with the stop unit as an INPUT ARRAY, so that V7 can use the indicator's range and V3 can be reproduced with ATR(20). The position kernel is that of
research/p3_videoset/kernel.py, unchanged."""
from __future__ import annotations

import numpy as np

from research.p3_videoset import defs as D0
from research.p3_videoset import kernel as K
from research.p3_videoset import signals as S
from research.p3_videoset import sim as SM

from . import defs as D
from . import alphatrend as AT


def build(o, h, l, c, unit, long_sig, short_sig, exit_long, exit_short, ema_span=D.EMA_SPAN, stop_k=D.STOP_K, max_bars=D.MAX_BARS, warmup=0) -> dict:
    """Signal dict for the kernel. long_sig / short_sig: boolean arrays per bar (signal at this close); the side's filter (close above / below EMA of closes) is applied here.
    exit_long / exit_short: the opposite signal of a long / short (not filtered). unit: stop unit per bar (the unit of the signal bar is used)."""
    c = np.asarray(c, np.float64)
    unit = np.asarray(unit, np.float64)
    n = len(c)
    e = S.ema(c, ema_span)
    okU = np.isfinite(unit) & (unit > 0)
    idx = np.arange(n)
    with np.errstate(invalid="ignore"):
        sl = np.asarray(long_sig, bool) & (c > e) & okU & (idx >= warmup)
        ss = np.asarray(short_sig, bool) & (c < e) & okU & (idx >= warmup)
    i, side = S._merge(np.nonzero(sl)[0], np.nonzero(ss)[0])
    m = len(i)
    xl = np.asarray(exit_long, bool).copy()
    xs = np.asarray(exit_short, bool).copy()
    if warmup:
        xl[:warmup] = False
        xs[:warmup] = False
    return {"sig_i": i.astype(np.int64), "side": side.astype(np.int64), "A": unit[i] if m else np.zeros(0), "ent_px": np.full(m, np.nan), "sdist": np.full(m, stop_k),
            "stop_px": np.full(m, np.nan), "maxb": np.full(m, max_bars, np.int64), "etype": D0.ET_MARKET, "xmode": D0.XM_SIG, "xl": xl, "xs": xs, "ecl": np.full(n, np.nan)}


def v7_signals(u, offset=D.LABEL_OFFSET_PUBLICATION) -> dict:
    """AlphaTrend of a prepared unit (tick volume of the loader's frame, aligned bar for bar) and the signal dict of V7."""
    f = u.frame
    assert len(f) == len(u.t) and (f["time"].to_numpy(np.int64) == u.t).all(), "tick volume is not aligned with the unit"
    tv = f["tick_volume"].to_numpy(np.float64)
    assert np.isfinite(tv).all() and (tv > 0).all(), "tick volume of %s %s is missing or not positive" % (u.symbol, u.tf)
    a = AT.alphatrend(u.h, u.l, u.c, tv, D.AT_PERIOD, D.AT_MULT, offset)
    sig = build(u.o, u.h, u.l, u.c, a["rng"], a["buy"], a["sell"], a["sell"], a["buy"], warmup=D.WARMUP)
    return {"at": a, "sig": sig}


def simulate(u, sig) -> tuple:
    res = K.run(u.o, u.h, u.l, u.c, u.sp, u.ok, sig)
    return sig, res


def trades(sig, res, comm, unit_alt=None, sig_unit=None) -> dict:
    """Taken trades (R after costs in the stop distance, as sim.trades). stop_a = distance in stop units (1.5 by construction); with unit_alt (e.g. ATR(20)) 'stop_in_alt' = distance / that unit at the signal bar."""
    tr = SM.trades(sig, res, comm)
    if unit_alt is not None:
        tk = np.nonzero(res["status"] == D0.ST_TAKEN)[0]
        tr["stop_in_alt"] = tr["dist"] / np.asarray(unit_alt, float)[sig["sig_i"][tk]]
    return tr
