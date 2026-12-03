# -*- coding: utf-8 -*-
"""Random benchmark for part-A passers (s3c "Judging"): N_SETS sets of random entries that use the definition's own exit,
costs and realised stop distances.

One set = per instrument and part, the same number of entries as the definition produced there, at random eligible bars
(market entry at the open of the bar; eligible = the bar's hour passes the D-035 test, ATR defined, entry time inside the part),
sides drawn with the part's long/short mix (probability = share of longs), stop distance in A drawn with replacement from the
definition's own realised stop distances (all instruments, parts and sides of that definition in the cell; for EN the
natural-target distance is drawn jointly with it). The set runs through the same simulator (floor, skip, one position at a
time, exits, spread, commission). One-position blocking removes some random entries, so each part is over-sampled 4x and then
subsampled uniformly to the target count (if fewer remain, all are used: the set is slightly smaller). Statistics per set: mean R
of all random trades of the part and the weekly t of their sums (pooled over the cell's instruments), compared with the
definition's observed value as a percentile (share of sets strictly below, ties half).
Seeds: numba generator seeded per (SEED, cell, definition, instrument); the base seed is logged in the run record."""
from __future__ import annotations

import numpy as np
import numba as nb

from research.p3_search import mining as M
from research.p3_search2 import conv as V

from .core import RS_NONE, TRAIL_OFFSET_A, _core, ExitSpec, writable  # noqa: F401

N_SETS = 500
OVERSAMPLE = 4
SEED = 20261207


@nb.njit(cache=True)
def _acc(agg, rr, rs, fl):
    agg[0] += 1
    if rr > 0:
        agg[1] += 1
        agg[2] += rr
    elif rr < 0:
        agg[3] += 1
        agg[4] += rr
    if fl:
        agg[5] += 1
    agg[5 + rs] += 1


@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, swh, swl, A, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, dpool, tpool,
                tgt_r, be_r, trail_on, max_bars, use_ntgt, floor_a, skip_a, trail_off, comm,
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
        _core(o, h, l, c, sp, ok, swh, swl, sig_i, side, etype, eprice, stop, expire, clevel, cside, nt, Aa,
              tgt_r, be_r, trail_on, max_bars, use_ntgt, floor_a, skip_a, trail_off,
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


def eligible_pools(t, ok, A, boundary):
    """Entry bars j (1..n-2) usable by a random market entry, split by part."""
    n = len(t)
    j = np.arange(1, n - 1)
    good = ok[j] & np.isfinite(A[j - 1]) & (A[j - 1] > 0)
    j = j[good]
    return j[t[j] < boundary].astype(np.int64), j[t[j] >= boundary].astype(np.int64)


def run_benchmark(units: list, real: list, dist_a, tgt_a, boundary: int, exit_spec: ExitSpec, n_sets: int = N_SETS,
                  seed_key=(0, 0), floor_a=0.5, skip_a=4.0, over: int = OVERSAMPLE) -> dict:
    # out['agg'] (pooled over all sets, parts and instruments): n, wins, sum_win, n_loss, sum_loss, floor, then trades by exit reason code 1..6
    """units: dicts with t, o, h, l, c, A, sp, ok, swh, swl, comm (one per instrument, same order as ``real``);
    real: per instrument dict(nlA, nsA, nlB, nsB) = realised trade counts by part and side. dist_a / tgt_a: realised stop
    (and natural-target) distances in A, aligned. Returns per-set arrays mean_A, t_A, mean_B, t_B (length n_sets)."""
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
        _bench_inst(writable(u["o"], np.float64), writable(u["h"], np.float64), writable(u["l"], np.float64),
                    writable(u["c"], np.float64), writable(u["sp"], np.float64), writable(u["ok"], np.bool_),
                    writable(u["swh"], np.float64), writable(u["swl"], np.float64), writable(u["A"], np.float64),
                    bar_week, bar_part, pA, pB, int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), dpool, tpool,
                    np.nan if exit_spec.target_r is None else float(exit_spec.target_r),
                    np.nan if exit_spec.be_r is None else float(exit_spec.be_r), bool(exit_spec.trail_swing),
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


def percentile_row(obs: dict, rb: dict) -> dict:
    """obs: observed mean_A, t_A, mean_B, t_B. Percentiles of the observed values among the random sets."""
    row = {"n_sets": int(len(rb["mean_A"]))}
    for p in ("A", "B"):
        m, t = rb["mean_" + p], rb["t_" + p]
        row["pct_mean_" + p] = V.pctile(m, obs["mean_" + p])
        row["pct_t_" + p] = V.pctile(t, obs["t_" + p])
        fm = m[np.isfinite(m)]
        ft = t[np.isfinite(t)]
        row["rand_mean_mean_" + p] = float(np.mean(fm)) if len(fm) else np.nan
        row["rand_mean_p05_" + p] = float(np.percentile(fm, 5)) if len(fm) else np.nan
        row["rand_mean_p50_" + p] = float(np.median(fm)) if len(fm) else np.nan
        row["rand_mean_p95_" + p] = float(np.percentile(fm, 95)) if len(fm) else np.nan
        row["rand_t_p50_" + p] = float(np.median(ft)) if len(ft) else np.nan
        row["rand_t_p95_" + p] = float(np.percentile(ft, 95)) if len(ft) else np.nan
        row["rand_n_trades_mean_" + p] = float(rb["n_" + p].mean())
    return row
