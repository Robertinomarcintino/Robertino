# -*- coding: utf-8 -*-
"""Random benchmark of stage 3f: as research/p3_setups/sim/randbench.py (same sampling, seeds, statistics) but on the stage-3f kernel,
so that exit EC (channel trail with the family's k) and EM run in the random sets exactly as in the definition. Random entries are
market entries at the open of random eligible bars with the definition's own realised stop distances (in A), also for the
stop-entry families."""
from __future__ import annotations

import numpy as np
import numba as nb

from research.p3_search import mining as M
from research.p3_setups.sim import core
from research.p3_setups.sim import randbench as R0
from research.p3_setups.sim.core import TRAIL_OFFSET_A, writable

from . import kernel as K

N_SETS, OVERSAMPLE, SEED = R0.N_SETS, R0.OVERSAMPLE, R0.SEED
eligible_pools, percentile_row = R0.eligible_pools, R0.percentile_row
_acc = R0._acc


@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, swh, swl, ecl, ech, A, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, dpool, tpool,
                tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt, floor_a, skip_a, trail_off, comm,
                n_sets, over, seed, SA, NA, SB, NB, agg):
    np.random.seed(seed)
    nA = nlA + nsA
    nB = nlB + nsB
    plA = nlA / nA if nA > 0 else 0.5
    plB = nlB / nB if nB > 0 else 0.5
    nd = len(dpool)
    for s in range(n_sets):
        mA = 0
        mB = 0
        if nA > 0 and len(poolA) > 0:
            mA = min(len(poolA), over * nA)
        if nB > 0 and len(poolB) > 0:
            mB = min(len(poolB), over * nB)
        if mA + mB == 0:
            continue
        cand = np.empty(mA + mB, np.int64)
        for q in range(mA):
            cand[q] = poolA[np.random.randint(0, len(poolA))]
        for q in range(mB):
            cand[mA + q] = poolB[np.random.randint(0, len(poolB))]
        cand = np.unique(cand)
        m = len(cand)
        sig_i = cand - 1
        side = np.empty(m, np.int64)
        stop = np.empty(m)
        Aa = np.empty(m)
        nt = np.full(m, np.nan)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            sd = 1 if np.random.random() < pl else -1
            k = np.random.randint(0, nd)
            a = A[j - 1]
            fill = o[j] + sp[j] if sd > 0 else o[j]
            side[q] = sd
            Aa[q] = a
            stop[q] = fill - sd * dpool[k] * a
            if use_ntgt:
                nt[q] = fill + sd * tpool[k] * a
        etype = np.zeros(m, np.int64)
        eprice = np.full(m, np.nan)
        expire = np.full(m, np.nan)
        clevel = np.full(m, np.nan)
        cside = np.zeros(m, np.int64)
        sdist = np.full(m, np.nan)
        oco = np.zeros(m, np.int64)
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        stop0 = np.full(m, np.nan)
        dist = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        floored = np.zeros(m, np.bool_)
        wrong = np.zeros(m, np.bool_)
        tgt_px = np.full(m, np.nan)
        K._core2(o, h, l, c, sp, ok, swh, swl, ecl, ech, sig_i, side, etype, eprice, stop, expire, clevel, cside, nt, Aa, sdist, oco,
                 tgt_r, be_r, trail_on, ec_on, max_bars, use_ntgt, floor_a, skip_a, trail_off,
                 status, i_ent, i_exit, fill_px, stop0, dist, exit_px, reason, floored, wrong, tgt_px)
        accA = np.empty(m, np.int64)
        accB = np.empty(m, np.int64)
        ca = 0
        cb = 0
        for q in range(m):
            if status[q] == 0:
                if bar_part[i_ent[q]] == 0:
                    accA[ca] = q
                    ca += 1
                else:
                    accB[cb] = q
                    cb += 1
        takeA = min(ca, nA)
        for q in range(takeA):
            r_ = q + np.random.randint(0, ca - q)
            tmp = accA[q]
            accA[q] = accA[r_]
            accA[r_] = tmp
            k = accA[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SA[s, w] += rr
            NA[s, w] += 1
            _acc(agg, rr, reason[k], floored[k])
        takeB = min(cb, nB)
        for q in range(takeB):
            r_ = q + np.random.randint(0, cb - q)
            tmp = accB[q]
            accB[q] = accB[r_]
            accB[r_] = tmp
            k = accB[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist[k] - comm / dist[k]
            w = bar_week[i_ent[k]]
            SB[s, w] += rr
            NB[s, w] += 1
            _acc(agg, rr, reason[k], floored[k])


def run_benchmark(units: list, real: list, dist_a, tgt_a, boundary: int, exit_spec: K.XSpec, ec_k=None, n_sets: int = N_SETS,
                  seed_key=(0, 0), floor_a=0.5, skip_a=4.0, over: int = OVERSAMPLE) -> dict:
    """As stage 3 ``run_benchmark``; ec_k = channel length for exit EC."""
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    W = int(max(w.max() for w in w_all)) - w0 + 1
    agg = np.zeros(12)
    SA, SB = np.zeros((n_sets, W)), np.zeros((n_sets, W))
    NA, NB = np.zeros((n_sets, W), np.int32), np.zeros((n_sets, W), np.int32)
    dpool = writable(dist_a, np.float64)
    tpool = writable(tgt_a, np.float64) if exit_spec.natural else np.zeros_like(dpool)
    if len(dpool) == 0:
        raise ValueError("no realised stop distances to resample")
    for ii, (u, rl) in enumerate(zip(units, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        pA, pB = eligible_pools(t, u["ok"], u["A"], boundary)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= boundary).astype(np.int64))
        seed = int((int(seed_key[0]) * 1000003 + int(seed_key[1]) * 10007 + ii * 101 + SEED) % (2 ** 31 - 1))
        if exit_spec.ec:
            ecl, ech = K.channel(u["l"], u["h"], int(ec_k))
        else:
            ecl = ech = np.full(len(t), np.nan)
        _bench_inst(writable(u["o"], np.float64), writable(u["h"], np.float64), writable(u["l"], np.float64),
                    writable(u["c"], np.float64), writable(u["sp"], np.float64), writable(u["ok"], np.bool_),
                    writable(u["swh"], np.float64), writable(u["swl"], np.float64), writable(ecl, np.float64), writable(ech, np.float64),
                    writable(u["A"], np.float64), bar_week, bar_part, pA, pB, int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]),
                    dpool, tpool, np.nan if exit_spec.target_r is None else float(exit_spec.target_r),
                    np.nan if exit_spec.be_r is None else float(exit_spec.be_r), bool(exit_spec.trail_swing), bool(exit_spec.ec),
                    int(exit_spec.max_bars), bool(exit_spec.natural), float(floor_a), float(skip_a), TRAIL_OFFSET_A,
                    float(u["comm"]), int(n_sets), int(over), seed, SA, NA, SB, NB, agg)
    out = {"agg": agg}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out
