# -*- coding: utf-8 -*-
"""Simulation helpers of section 3h on the stage-3f kernel (unchanged): (a) the merged signal table under the one-position rule across
all setups (kernel as it is: signals in table order, so the table order (i_sig, setup number) is the tie rule), (b) every signal
simulated ALONE (H2 sample): the same kernel called once per signal (or OCO pair), so no signal blocks another."""
from __future__ import annotations

import numpy as np
import numba as nb
import pandas as pd

from research.p3_indicators import kernel as K
from research.p3_setups.sim import core
from research.p3_setups.sim.core import writable

from . import base as B


@nb.njit(cache=True)
def _alone(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig_i, side, etype, eprice, sprice, expire, clevel, cside, ntgt, A, sdist, oco,
           tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt, floor_a, skip_a, trail_off,
           status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px):
    m = len(sig_i)
    s = 0
    while s < m:
        nr = 1
        if oco[s] == 1 and s + 1 < m and sig_i[s + 1] == sig_i[s] and oco[s + 1] == 1 and side[s + 1] != side[s]:
            nr = 2
        e = s + nr
        K._core2(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig_i[s:e], side[s:e], etype[s:e], eprice[s:e], sprice[s:e], expire[s:e],
                 clevel[s:e], cside[s:e], ntgt[s:e], A[s:e], sdist[s:e], oco[s:e], tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt,
                 floor_a, skip_a, trail_off, status[s:e], i_ent[s:e], i_exit[s:e], fill_px[s:e], stop0[s:e], dist[s:e], exit_px[s:e],
                 reason[s:e], floored[s:e], wrong[s:e], tgt_px[s:e])
        s = e


def run_alone(o, h, l, c, sp, ok, swh, swl, sig: dict, exit: K.XSpec, floor_a=core.FLOOR_A, skip_a=core.SKIP_A) -> core.RawResult:
    """Every signal (or OCO pair) on its own: same arguments and result as ``kernel.run_arrays`` without the one-position rule."""
    o, h, l, c, sp, swh, swl = (writable(a, np.float64) for a in (o, h, l, c, sp, swh, swl))
    n = len(o)
    ecl = writable(np.full(n, np.nan), np.float64)
    ech = writable(np.full(n, np.nan), np.float64)
    ok = writable(ok, np.bool_)
    sig = {k: writable(v) for k, v in sig.items()}
    m = len(sig["i_sig"])
    st = np.zeros(m, np.int8)
    ie = np.full(m, -1, np.int64)
    ix = np.full(m, -1, np.int64)
    nanf = lambda: np.full(m, np.nan)           # noqa: E731
    fill, stop0, dist, xpx, tgt = nanf(), nanf(), nanf(), nanf(), nanf()
    rs = np.zeros(m, np.int8)
    fl = np.zeros(m, np.bool_)
    wr = np.zeros(m, np.bool_)
    _alone(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig["i_sig"], sig["side"], sig["etype"], sig["entry_price"], sig["stop_price"],
           sig["expire_bars"], sig["cancel_level"], sig["cancel_side"], sig["natural_target"], sig["A"], sig["sdist_a"], sig["oco"],
           np.nan if exit.target_r is None else float(exit.target_r), np.nan if exit.be_r is None else float(exit.be_r),
           bool(exit.trail_swing), bool(exit.ec), int(exit.max_bars), bool(exit.natural), float(floor_a), float(skip_a),
           core.TRAIL_OFFSET_A, st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)
    return core.RawResult(st, ie, ix, fill, stop0, dist, xpx, rs, fl, wr, tgt)


def net_r(res, side, comm: float):
    """(index of filled rows, gross R, net R) of a result."""
    tk = np.nonzero(res.status == core.ST_OK)[0]
    dist = res.dist[tk]
    gross = side[tk] * (res.exit_px[tk] - res.fill[tk]) / dist
    return tk, gross, gross - comm / dist


def sig_arrays(sig: pd.DataFrame) -> dict:
    return K.signal_arrays(sig)
