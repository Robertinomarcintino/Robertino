# -*- coding: utf-8 -*-
"""Random entries of section 3az: (1) the block C controls of V2 / V3 rows (addendum 17 section C) and (2) the s3c random benchmark (500 sets) of part-A passers.

Both use the kernel of kernel.py, so the stop rules, fills, spread and commission are those of the definitions; entries are market entries at the open of a random eligible bar (the bar's hour
passes the D-035 test, A of the bar before is defined); one position at a time, so each part and side is over-sampled 4 times and then sub-sampled uniformly to the target count (if fewer
remain, all are used: the set is slightly smaller, as in research/p3_setups/sim/randbench.py). Seeds: numba generator seeded per (base seed, row key, instrument)."""
from __future__ import annotations

import numba as nb
import numpy as np
import pandas as pd

from research.p3_search import mining as M

from . import defs as D
from . import kernel as K

OVERSAMPLE = 4


def seed_for(base: int, key1: int, key2: int, inst: int) -> int:
    return int((int(key1) * 1000003 + int(key2) * 10007 + int(inst) * 101 + int(base)) % (2 ** 31 - 1))


@nb.njit(cache=True)
def side_of(g):
    return 1 if (g == 0 or g == 2) else -1


@nb.njit(cache=True)
def _run_set(o, h, l, c, sp, ok, A, ecl, cand, sdist_c, maxb_c, side_c, xmode, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason):
    m = len(cand)
    sig_i = np.empty(m, np.int64)
    Am = np.empty(m)
    for q in range(m):
        sig_i[q] = cand[q] - 1
        Am[q] = A[cand[q] - 1]
    nanm = np.full(m, np.nan)
    nb_ = np.zeros(len(o), np.bool_)
    K._core(o, h, l, c, sp, ok, sig_i, side_c, Am, nanm, sdist_c, nanm, maxb_c, 0, xmode, nb_, nb_, ecl, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason)


@nb.njit(cache=True)
def _pick(idx, ca, take):
    """Partial Fisher-Yates: idx[:take] becomes a uniform sample without replacement of idx[:ca]."""
    for q in range(take):
        r_ = q + np.random.randint(0, ca - q)
        tmp = idx[q]
        idx[q] = idx[r_]
        idx[r_] = tmp


@nb.njit(cache=True)
def _control_inst(o, h, l, c, sp, ok, A, bar_part, pool_lA, pool_sA, pool_lB, pool_sB, nlA, nsA, nlB, nsB, hpool, sdist_const, comm, n_sets, over, seed, acc):
    """Block C control of one instrument: exact numbers of long and short entries per part drawn from the bars where the filter allows that side; hold times drawn with replacement from
    ``hpool``; stop sdist_const * A; exit = stop or the time exit after the drawn number of bars. acc[s, part, 0..3] += (n, sum R, sum of positive R, sum of negative R)."""
    np.random.seed(seed)
    n = len(o)
    ecl = np.full(n, np.nan)
    npool = len(hpool)
    counts = np.array([nlA, nsA, nlB, nsB])
    for s in range(n_sets):
        tot = 0
        for g in range(4):
            pl = pool_lA if g == 0 else (pool_sA if g == 1 else (pool_lB if g == 2 else pool_sB))
            if counts[g] > 0 and len(pl) > 0:
                tot += over * counts[g]
        if tot == 0:
            continue
        cand = np.empty(tot, np.int64)
        sidev = np.empty(tot, np.int64)
        q = 0
        for g in range(4):
            pl = pool_lA if g == 0 else (pool_sA if g == 1 else (pool_lB if g == 2 else pool_sB))
            if counts[g] > 0 and len(pl) > 0:
                for _ in range(over * counts[g]):
                    cand[q] = pl[np.random.randint(0, len(pl))]
                    sidev[q] = side_of(g)
                    q += 1
        order = np.argsort(cand, kind="mergesort")
        cs = cand[order]
        ss = sidev[order]
        keep = np.ones(tot, np.bool_)
        for q in range(1, tot):
            if cs[q] == cs[q - 1]:
                keep[q] = False
        mm = 0
        for q in range(tot):
            if keep[q]:
                mm += 1
        cb = np.empty(mm, np.int64)
        sb = np.empty(mm, np.int64)
        q2 = 0
        for q in range(tot):
            if keep[q]:
                cb[q2] = cs[q]
                sb[q2] = ss[q]
                q2 += 1
        maxb_c = np.empty(mm, np.int64)
        for q in range(mm):
            maxb_c[q] = hpool[np.random.randint(0, npool)]
        sd = np.full(mm, sdist_const)
        status = np.zeros(mm, np.int8)
        i_ent = np.full(mm, -1, np.int64)
        i_exit = np.full(mm, -1, np.int64)
        fill_px = np.full(mm, np.nan)
        dist_o = np.full(mm, np.nan)
        exit_px = np.full(mm, np.nan)
        reason = np.zeros(mm, np.int8)
        _run_set(o, h, l, c, sp, ok, A, ecl, cb, sd, maxb_c, sb, 0, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason)
        for g in range(4):
            part = 0 if g < 2 else 1
            want = side_of(g)
            idx = np.empty(mm, np.int64)
            ca = 0
            for q in range(mm):
                if status[q] == 0 and sb[q] == want and bar_part[i_ent[q]] == part:
                    idx[ca] = q
                    ca += 1
            take = min(ca, counts[g])
            _pick(idx, ca, take)
            for q in range(take):
                k = idx[q]
                rr = sb[k] * (exit_px[k] - fill_px[k]) / dist_o[k] - comm / dist_o[k]
                acc[s, part, 0] += 1.0
                acc[s, part, 1] += rr
                if rr > 0:
                    acc[s, part, 2] += rr
                elif rr < 0:
                    acc[s, part, 3] += rr


@nb.njit(cache=True)
def _bench_inst(o, h, l, c, sp, ok, A, ecl, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, hpool, dpool, xmode, maxb_const, use_hold, comm,
                n_sets, over, seed, SA, NA, SB, NB):
    """s3c random benchmark of one instrument (as research/p3_setups/sim/randbench._bench_inst): entries at random eligible bars with the part's side mix, stop distance in A drawn with
    replacement from the definition's own realised distances, the definition's exit (use_hold: hold time drawn from hpool; else the exit mode itself, bar limit maxb_const)."""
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
        side = np.empty(m, np.int64)
        sd = np.empty(m)
        mb = np.empty(m, np.int64)
        for q in range(m):
            j = cand[q]
            pl = plA if bar_part[j] == 0 else plB
            side[q] = 1 if np.random.random() < pl else -1
            sd[q] = dpool[np.random.randint(0, nd)]
            if use_hold:
                mb[q] = hpool[np.random.randint(0, len(hpool))]
            else:
                mb[q] = maxb_const
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        dist_o = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        reason = np.zeros(m, np.int8)
        _run_set(o, h, l, c, sp, ok, A, ecl, cand, sd, mb, side, xmode, status, i_ent, i_exit, fill_px, dist_o, exit_px, reason)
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
        _pick(accA, ca, takeA)
        for q in range(takeA):
            k = accA[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist_o[k] - comm / dist_o[k]
            w = bar_week[i_ent[k]]
            SA[s, w] += rr
            NA[s, w] += 1
        takeB = min(cb, nB)
        _pick(accB, cb, takeB)
        for q in range(takeB):
            k = accB[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist_o[k] - comm / dist_o[k]
            w = bar_week[i_ent[k]]
            SB[s, w] += rr
            NB[s, w] += 1


def _w(x, dt):
    return np.ascontiguousarray(x, dtype=dt)


def eligible(t, ok, A, boundary: int, side_ok=None):
    """Entry bars j (1..n-1) usable by a random market entry: the bar's hour passes D-035, A of the bar before is defined; split by part (entry time before / at or after the boundary).
    side_ok: optional boolean array per bar (the signal bar j - 1): the filter of the side."""
    n = len(t)
    j = np.arange(1, n)
    good = ok[j] & np.isfinite(A[j - 1]) & (A[j - 1] > 0)
    if side_ok is not None:
        good &= np.asarray(side_ok, bool)[j - 1]
    j = j[good]
    return j[t[j] < boundary].astype(np.int64), j[t[j] >= boundary].astype(np.int64)


def counts_of(side, t_entry, boundary: int) -> dict:
    side = np.asarray(side)
    a = np.asarray(t_entry) < boundary
    return {"nlA": int(((side > 0) & a).sum()), "nsA": int(((side < 0) & a).sum()), "nlB": int(((side > 0) & ~a).sum()), "nsB": int(((side < 0) & ~a).sum())}


def run_controls(units: list, filters: list, boundaries: list, real: list, hpool, sdist_const: float, n_sets: int, key1: int, base_seed: int = D.CTRL_SEED) -> np.ndarray:
    """units: dicts t, o, h, l, c, A, sp, ok, comm; filters: per unit (long_ok, short_ok) boolean arrays per bar (close above / below EMA200 at the signal bar); real: per unit counts (counts_of);
    returns acc[n_sets, 2 (part A, B), 4 (n, sum R, sum +R, sum -R)] summed over instruments."""
    acc = np.zeros((n_sets, 2, 4))
    hp = np.ascontiguousarray(hpool if len(hpool) else np.ones(1), np.int64)
    for ii, (u, (fl, fs), bnd, rl) in enumerate(zip(units, filters, boundaries, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        lA, lB = eligible(t, u["ok"], u["A"], bnd, fl)
        sA, sB = eligible(t, u["ok"], u["A"], bnd, fs)
        bar_part = np.ascontiguousarray((t >= bnd).astype(np.int64))
        seed = seed_for(base_seed, key1, 1, ii)
        _control_inst(_w(u["o"], np.float64), _w(u["h"], np.float64), _w(u["l"], np.float64), _w(u["c"], np.float64), _w(u["sp"], np.float64), _w(u["ok"], np.bool_), _w(u["A"], np.float64),
                      bar_part, lA, sA, lB, sB, int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), hp, float(sdist_const), float(u["comm"]), int(n_sets), OVERSAMPLE, seed, acc)
    return acc


def control_stats(acc: np.ndarray) -> dict:
    """Per set and part (A, B, all): n, mean R, profit factor."""
    out = {}
    for name, part in (("A", acc[:, 0, :]), ("B", acc[:, 1, :]), ("all", acc[:, 0, :] + acc[:, 1, :])):
        n = part[:, 0]
        with np.errstate(all="ignore"):
            mean = np.where(n > 0, part[:, 1] / n, np.nan)
            pf = np.where(part[:, 3] < 0, part[:, 2] / -part[:, 3], np.where(part[:, 2] > 0, np.inf, np.nan))
        out[name] = {"n": n, "mean": mean, "pf": pf}
    return out


def run_benchmark(units: list, real: list, boundaries: list, dpool, hpool, v: str, n_sets: int, key1: int, key2: int, base_seed: int = D.BENCH_SEED) -> dict:
    """s3c benchmark of a part-A passer. Random entries (any eligible bar, the part's side mix of the definition, per instrument), stop distance in A drawn from ``dpool``, the definition's exit:
    V1 channel trail (10 bars, 256 bars), V4 two-bar exit, V2 / V3 hold times drawn from ``hpool`` (their own exit depends on the signal path). Returns per-set arrays mean_A, t_A, mean_B, t_B, n_A, n_B."""
    t_all = [u["t"] for u in units]
    w_all = [M.week_index(t) for t in t_all]
    w0 = int(min(w.min() for w in w_all))
    W = int(max(w.max() for w in w_all)) - w0 + 1
    SA, SB = np.zeros((n_sets, W)), np.zeros((n_sets, W))
    NA, NB = np.zeros((n_sets, W), np.int32), np.zeros((n_sets, W), np.int32)
    xmode = {"V1": D.XM_TRAIL, "V2": D.XM_NONE, "V3": D.XM_NONE, "V4": D.XM_V4}[v]
    use_hold = v in ("V2", "V3")
    maxb_const = D.DEFS[v]["max_bars"]
    dp = _w(dpool, np.float64)
    hp = np.ascontiguousarray(hpool if len(hpool) else np.ones(1), np.int64)
    for ii, (u, bnd, rl) in enumerate(zip(units, boundaries, real)):
        if rl["nlA"] + rl["nsA"] + rl["nlB"] + rl["nsB"] == 0:
            continue
        t = np.ascontiguousarray(u["t"], np.int64)
        pA, pB = eligible(t, u["ok"], u["A"], bnd)
        bar_week = np.ascontiguousarray(M.week_index(t) - w0, np.int64)
        bar_part = np.ascontiguousarray((t >= bnd).astype(np.int64))
        if v == "V1":
            k = D.DEFS["V1"]["n_trail"]
            ecl = pd.Series(np.asarray(u["l"], float)).rolling(k, min_periods=k).min().to_numpy()
        else:
            ecl = np.full(len(t), np.nan)
        seed = seed_for(base_seed, key1, key2, ii)
        _bench_inst(_w(u["o"], np.float64), _w(u["h"], np.float64), _w(u["l"], np.float64), _w(u["c"], np.float64), _w(u["sp"], np.float64), _w(u["ok"], np.bool_), _w(u["A"], np.float64),
                    _w(ecl, np.float64), bar_week, bar_part, pA, pB, int(rl["nlA"]), int(rl["nsA"]), int(rl["nlB"]), int(rl["nsB"]), hp, dp, int(xmode), int(maxb_const), bool(use_hold),
                    float(u["comm"]), int(n_sets), OVERSAMPLE, seed, SA, NA, SB, NB)
    out = {}
    for p, S, N in (("A", SA, NA), ("B", SB, NB)):
        tot = N.sum(axis=1)
        with np.errstate(all="ignore"):
            mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
        t, _ = M.weekly_t(S, N)
        out["mean_" + p], out["t_" + p], out["n_" + p] = mean, t, tot
    return out
