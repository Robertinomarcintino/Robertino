# -*- coding: utf-8 -*-
"""Number of units expected to classify by luck (PLAN 11.6 point 3).

The neutral benchmark of section 5 is the one the earlier tracks use, research/p3_videoset/control.py (``_bench_inst``, the s3c random benchmark with the kernel of research/p3_videoset/kernel.py, called
unchanged): per zone the SAME number of long and short random entries as the unit made (same direction mix and trade frequency), market entries at the open of a random eligible bar (entry-hour spread test
passed, ATR defined, bar after the unit's warm-up end), stop distance in ATR units drawn with replacement from the unit's own realised distances, hold time drawn with replacement from the unit's own
holding times (the way the earlier tracks run units whose exit depends on the signal path), spread and commission as in the unit (base case). One position at a time: each zone is over-sampled 4 times and
sub-sampled to the target count (a set can be slightly smaller; the share of sets that fell short is reported). Real data only, nothing generated.

Each benchmark set is passed through the SAME three-zone rule (stats.classify rules: mean R > 0, trades >= 60 (30 on D1), weekly t >= 2 in each zone). Per unit: the share of sets that classify. Expected
number for a list = the sum of the shares. A unit with no trades has no benchmark and contributes 0. Seeds: derived from the unit id (stats.seed_from_text), logged in the result.

Setting: n_sets, default 1,000 (PLAN section 5; the earlier tracks' code default research/p3_videoset/defs.BENCH_SETS = 500 is not used for the default; round one used 500 until the lead's review).
"""
from __future__ import annotations

import time

import numpy as np

from research.p3_search import mining as M
from research.p3_videoset import control as CT
from research.p3_videoset import defs as D0

from . import stats as ST
from . import zones as Z

N_SETS = 1000                           # PLAN section 5 (A4); earlier tracks: D0.BENCH_SETS = 500
LUCK_SEED = D0.BENCH_SEED
OVERSAMPLE = CT.OVERSAMPLE


def _pool(t, ok, atr, zone, z: int) -> np.ndarray:
    """Entry bars j (1..n-1) of zone z where the entry hour passes the spread test and the ATR of the signal bar j - 1 is defined."""
    n = len(t)
    j = np.arange(1, n)
    good = np.asarray(ok, bool)[j] & np.isfinite(atr[j - 1]) & (atr[j - 1] > 0) & (zone[j] == z)
    return j[good].astype(np.int64)


def _w(x, dt):
    return np.ascontiguousarray(x, dtype=dt)


def _set_stats(S, N):
    tot = N.sum(axis=1)
    with np.errstate(all="ignore"):
        mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
    t, _ = M.weekly_t(S, N)
    return tot, mean, t


def benchmark_unit(chart, atr, warmup_end: int, trades: dict, unit_id: str, tf: str, n_sets: int = N_SETS, base_seed: int = LUCK_SEED) -> dict:
    """Benchmark sets of one unit through the three-zone rule. Returns {"p_luck", "n_sets", "per_zone": {z: {"n", "mean", "t"}}, "classified" (bool per set), "seeds", "shortfall_share", "seconds"}."""
    t0 = time.time()
    n = len(chart.t)
    res = {"unit_id": unit_id, "n_sets": 0, "p_luck": 0.0, "per_zone": {}, "classified": np.zeros(0, bool), "seeds": [], "shortfall_share": np.nan, "seconds": 0.0, "reason": ""}
    if len(trades["r"]) == 0:
        res["reason"] = "no trades: no benchmark, share 0"
        return res
    t = np.ascontiguousarray(chart.t, np.int64)
    zone = Z.zone_of_times(t, chart.track)
    a = np.asarray(atr, np.float64).copy()
    a[: max(int(warmup_end), -1) + 1] = np.nan                       # random entries start after the unit's warm-up end, as the unit's signals
    w_all = M.week_index(t)
    w0 = int(w_all.min())
    W = int(w_all.max()) - w0 + 1
    bar_week = np.ascontiguousarray(w_all - w0, np.int64)
    dpool = _w(trades["stop_a"][np.isfinite(trades["stop_a"])], np.float64)
    hpool = np.ascontiguousarray(np.maximum(trades["held"], 1), np.int64)
    if len(dpool) == 0:
        res["reason"] = "no finite stop distance in ATR units"
        return res
    tz, ts = trades["zone"], trades["side"]
    cnt = {z: (int(((tz == z) & (ts > 0)).sum()), int(((tz == z) & (ts < 0)).sum())) for z in Z.ZONES}
    seed0 = ST.seed_from_text(unit_id, base_seed)
    ecl = np.full(n, np.nan)
    outs = {}
    seeds = []
    # two calls of the earlier benchmark kernel: zones 1 and 2 as its parts A and B, zone 3 as part A
    for ci, (za, zb) in enumerate(((1, 2), (3, None))):
        SA, SB = np.zeros((n_sets, W)), np.zeros((n_sets, W))
        NA, NB = np.zeros((n_sets, W), np.int32), np.zeros((n_sets, W), np.int32)
        pa = _pool(t, chart.ok, a, zone, za)
        pb = _pool(t, chart.ok, a, zone, zb) if zb else np.zeros(0, np.int64)
        la, sa_ = cnt[za]
        lb, sb_ = cnt[zb] if zb else (0, 0)
        bar_part = np.ascontiguousarray((zone == zb).astype(np.int64) if zb else np.zeros(n, np.int64))
        seed = int((seed0 + 7919 * (ci + 1)) % (2 ** 31 - 1))
        seeds.append(seed)
        if la + sa_ + lb + sb_ > 0:
            CT._bench_inst(_w(chart.o, np.float64), _w(chart.h, np.float64), _w(chart.l, np.float64), _w(chart.c, np.float64), _w(chart.sp, np.float64), _w(chart.ok, np.bool_), _w(a, np.float64),
                           ecl, bar_week, bar_part, pa, pb, la, sa_, lb, sb_, hpool, dpool, 0, int(max(hpool.max(), 1)), True, float(chart.comm), int(n_sets), OVERSAMPLE, seed, SA, NA, SB, NB)
        outs[za] = _set_stats(SA, NA)
        if zb:
            outs[zb] = _set_stats(SB, NB)
    need = Z.min_trades(tf)
    cls = np.ones(n_sets, bool)
    per = {}
    short = np.zeros(n_sets, bool)
    for z in Z.ZONES:
        tot, mean, tt = outs[z]
        target = sum(cnt[z])
        with np.errstate(invalid="ignore"):
            ok_z = (mean > 0) & (tot >= need) & (tt >= ST.T_MIN)
        cls &= ok_z
        short |= tot < target
        per[z] = {"n": tot, "mean": mean, "t": tt, "target": target}
    res.update(n_sets=int(n_sets), p_luck=float(cls.mean()), per_zone=per, classified=cls, seeds=seeds, shortfall_share=float(short.mean()), seconds=time.time() - t0)
    return res


def expected_by_luck(results) -> float:
    """Sum over units of the share of benchmark sets that classify."""
    return float(sum(r["p_luck"] for r in results))
