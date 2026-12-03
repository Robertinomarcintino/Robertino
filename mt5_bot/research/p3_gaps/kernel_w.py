# -*- coding: utf-8 -*-
"""Trade kernel of s3w (buying gaps down). Same position manager as the gap rules (stage-3f ``_position``, unchanged); the entry fill price and the first
bar of the position are given per signal, so one loop serves E0 / E0x3 / E0x5 (D1 open + k x spread), E1 (open of the second H4 bar + spread, H4 arrays)
and E2 (close of the gap day + spread of the gap day, first bar = the next D1 bar). Long only. Optional fixed target ``nt`` (NaN = none).
A signal is blocked when its first bar is not after the exit bar of the previous position of the definition."""
from __future__ import annotations

import numba as nb
import numpy as np

from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable


@nb.njit(cache=True)
def _core_w(o, h, l, c, sp, ok, nanarr, start, fillp, nt, A, maxb, floor_a,
            status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    n = len(o)
    free_from = -1
    for s in range(len(start)):
        j = start[s]
        status[s] = K.ST_OK
        if j <= free_from:
            status[s] = K.ST_BLOCKED
            continue
        if j < 1 or j > n - 1:
            status[s] = K.ST_NOBAR
            continue
        a = A[s]
        if not (a > 0.0) or not np.isfinite(a) or not np.isfinite(fillp[s]):
            status[s] = K.ST_BAD
            continue
        if not ok[j]:
            status[s] = K.ST_SPREAD
            continue
        use_nt = np.isfinite(nt[s])
        res = K._position(o, h, l, c, sp, nanarr, nanarr, nanarr, nanarr, 1, j, fillp[s], nt[s], a, 1.0, False, False, np.nan, np.nan, False, False,
                          maxb[s], use_nt, nt[s], floor_a, 0.0)
        code = res[0]
        if code == 1:
            status[s] = K.ST_BEHIND
        elif code == 2:
            status[s] = K.ST_INCOMPLETE
            free_from = n
        else:
            status[s] = K.ST_OK
            i_ent[s] = j
            i_exit[s] = res[1]
            fill_px[s] = fillp[s]
            stop0[s] = res[4]
            dist[s] = res[5]
            exit_px[s] = res[2]
            reason[s] = res[3]
            floored[s] = res[6]
            wrong[s] = res[7]
            tgt_px[s] = res[8]
            free_from = res[1]


def run_w(o, h, l, c, sp, ok, start, fillp, nt, A, maxb, floor_a=core.FLOOR_A) -> core.RawResult:
    o, h, l, c, sp = (writable(a, np.float64) for a in (o, h, l, c, sp))
    ok = writable(ok, np.bool_)
    nanarr = writable(np.full(len(o), np.nan), np.float64)
    start = writable(np.asarray(start, np.int64), np.int64)
    if len(start) > 1 and (np.diff(start) < 0).any():
        raise ValueError("signals must be sorted by start bar")
    fillp = writable(np.asarray(fillp, np.float64), np.float64)
    nt = writable(np.asarray(nt, np.float64), np.float64)
    A = writable(np.asarray(A, np.float64), np.float64)
    maxb = writable(np.asarray(maxb, np.int64), np.int64)
    m = len(start)
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop0, dist, xpx, tgt = nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    _core_w(o, h, l, c, sp, ok, nanarr, start, fillp, nt, A, maxb, float(floor_a), st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
