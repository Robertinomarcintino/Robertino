# -*- coding: utf-8 -*-
"""Number of units expected to classify by luck (PLAN 11.6 point 3).

The neutral benchmark of section 5 is the one the earlier tracks use, research/p3_videoset/control.py (``_bench_inst``, the s3c random benchmark with the kernel of research/p3_videoset/kernel.py, called
unchanged): per zone the SAME number of long and short random entries as the unit made (same direction mix and trade frequency), market entries at the open of a random eligible bar (entry-hour spread test
passed, ATR defined, bar after the unit's warm-up end), stop distance in ATR units drawn with replacement from the unit's own realised distances, hold time drawn with replacement from the unit's own
holding times (the way the earlier tracks run units whose exit depends on the signal path), spread and commission as in the unit (base case). One position at a time: each zone is over-sampled 4 times and
sub-sampled to the target count (a set can be slightly smaller; the share of sets that fell short is reported). Real data only, nothing generated.

Each benchmark set is passed through the SAME three-zone rule (stats.classify rules: mean R > 0, trades >= 60 (30 on D1), weekly t >= 2 in each zone). Per unit: the share of sets that classify. Expected
number for a list = the sum of the shares. A unit with no trades has no benchmark and contributes 0. Seeds: derived from the unit id (stats.seed_from_text), logged in the result.

fill_at (C10): with "signal_close" (the owner's definition, the default of units) the random entries are filled with the same rule as the unit: AT THE CLOSE of the random signal bar i (long at close + the
spread at the close time, short at the bid close; spread test at the close time), the stop distance and hold time drawn as above, the first bar on which the stop can act is bar i + 1, a bar limit of H bars
exits at the close of bar i + H, a stop hit in bar k frees the position for an entry at the close of bar k. The earlier tracks' kernel is used unchanged for fill_at "next_open".

Setting: n_sets, default 1,000 (PLAN section 5; the earlier tracks' code default research/p3_videoset/defs.BENCH_SETS = 500 is not used for the default; round one used 500 until the lead's review).
"""
from __future__ import annotations

import math
import time

import numba as nb
import numpy as np

from research.p3_search import mining as M
from research.p3_videoset import control as CT
from research.p3_videoset import defs as D0

from . import kernel as K
from . import stats as ST
from . import zones as Z

N_SETS = 1000                           # PLAN section 5 (A4); earlier tracks: D0.BENCH_SETS = 500
LUCK_SEED = D0.BENCH_SEED
S_FLOOR = 0.5                           # D-146: floor of the spread of the weekly t over the benchmark sets
SIGNAL_PATH_REASONS = (K.R_XC, K.R_OWN, K.R_XCC, K.R_OWNC)      # exits that depend on the signal path (opposite signal, own / state exit)
OVERSAMPLE = CT.OVERSAMPLE


@nb.njit(cache=True)
def _core_close(o, h, l, c, sp, ok_c, sp_c, A, cand, sdist_c, maxb_c, side_c, status, i_ent, i_exit, fill_px, dist_o, exit_px):
    """Random entries at the close of signal bar i = cand[s] (signal_close mode), stop / bar-limit exits only (the benchmark's exit), bid prices, base case (no slippage). One position at a time: an entry
    at the close of bar i is blocked while the previous position's exit bar is after i."""
    n = len(o)
    m = len(cand)
    free_from = -1
    for s in range(m):
        i = cand[s]
        status[s] = 0
        if i < free_from:
            status[s] = 1
            continue
        if i < 0 or i > n - 2:
            status[s] = 2
            continue
        a = A[i]
        d = side_c[s]
        if not (a > 0.0) or not np.isfinite(a) or (d != 1 and d != -1):
            status[s] = 3
            continue
        if not ok_c[i]:
            status[s] = 4
            continue
        if d > 0:
            fill = c[i] + sp_c[i]
        else:
            fill = c[i]
        dist = sdist_c[s] * a
        stop = fill - d * dist
        kend = i + maxb_c[s]
        last = min(kend, n - 1)
        kx = -1
        xpx = 0.0
        rs = 0
        k = i + 1
        while k <= last:
            if d > 0:
                if o[k] <= stop:
                    kx = k
                    xpx = o[k]
                    rs = 2
                    break
                if l[k] <= stop:
                    kx = k
                    xpx = stop
                    rs = 1
                    break
            else:
                ao = o[k] + sp[k]
                if ao >= stop:
                    kx = k
                    xpx = ao
                    rs = 2
                    break
                if h[k] + sp[k] >= stop:
                    kx = k
                    xpx = stop
                    rs = 1
                    break
            if k == kend:
                kx = k
                xpx = c[k] if d > 0 else c[k] + sp[k]
                rs = 4
                break
            k += 1
        if kx < 0:
            status[s] = 9
            free_from = n
            continue
        i_ent[s] = i
        i_exit[s] = kx
        fill_px[s] = fill
        dist_o[s] = dist
        exit_px[s] = xpx
        free_from = kx


@nb.njit(cache=True)
def _bench_close(o, h, l, c, sp, ok_c, sp_c, A, bar_week, bar_part, poolA, poolB, nlA, nsA, nlB, nsB, hpool, dpool, comm, n_sets, over, seed, SA, NA, SB, NB):
    """Same sampling as research/p3_videoset/control._bench_inst (same draws in the same order), with entries at the CLOSE of the drawn signal bar (``_core_close``)."""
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
            mb[q] = hpool[np.random.randint(0, len(hpool))]
        status = np.zeros(m, np.int8)
        i_ent = np.full(m, -1, np.int64)
        i_exit = np.full(m, -1, np.int64)
        fill_px = np.full(m, np.nan)
        dist_o = np.full(m, np.nan)
        exit_px = np.full(m, np.nan)
        _core_close(o, h, l, c, sp, ok_c, sp_c, A, cand, sd, mb, side, status, i_ent, i_exit, fill_px, dist_o, exit_px)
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
        CT._pick(accA, ca, takeA)
        for q in range(takeA):
            k = accA[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist_o[k] - comm / dist_o[k]
            w = bar_week[i_ent[k]]
            SA[s, w] += rr
            NA[s, w] += 1
        takeB = min(cb, nB)
        CT._pick(accB, cb, takeB)
        for q in range(takeB):
            k = accB[q]
            rr = side[k] * (exit_px[k] - fill_px[k]) / dist_o[k] - comm / dist_o[k]
            w = bar_week[i_ent[k]]
            SB[s, w] += rr
            NB[s, w] += 1


@nb.njit(cache=True)
def _draw_zone(pool, nl, ns, over, ev_l, ev_s, hold, hpool, use_hold, chosen, nchosen):
    """Candidate random entries of one zone: ``over`` x the unit's own number of trades drawn from the pool with replacement (unique bars), the side long with the share of the unit's own long trades,
    the bar limit drawn from ``hpool`` where the frame has a signal-path exit. Returns the new number of chosen bars (written to ``chosen``)."""
    tgt = nl + ns
    if tgt <= 0 or len(pool) == 0:
        return nchosen
    m = min(len(pool), over * tgt)
    pl = nl / tgt
    for q in range(m):
        j = pool[np.random.randint(0, len(pool))]
        if ev_l[j] or ev_s[j]:
            continue
        if np.random.random() < pl:
            ev_l[j] = True
        else:
            ev_s[j] = True
        if use_hold:
            hold[j] = hpool[np.random.randint(0, len(hpool))]
        chosen[nchosen] = j
        nchosen += 1
    return nchosen


@nb.njit(cache=True)
def _bench_frame(o, h, l, c, sp, ok, sp_c, ok_c, atr, sl_l, sl_s, tg_l, tg_s, bar_zone, bar_week, pool1, pool2, pool3, nl, ns, hpool, use_hold, stop_mode, stop_mult, trail_as_is, tgt_mode, trig_r, tgt_r,
                 xq_l, xq_s, comm, n_sets, over, seed, S, NN, lock_r=0.0):
    """Frame-exact benchmark (F1): per set random entries at the CLOSE of random signal bars (fill_at signal_close), run through the SAME kernel (``kernel._run``) with the unit's exit frame: stop mode and
    multiple, break-even, trailing band line, R-multiple target, own levels (a bar where the level is missing or on the wrong side is skipped by the kernel: not eligible). A signal-path exit (opposite
    signal, state exit, own exit mark) is replaced by a bar limit per entry (``hold``, drawn from ``hpool``); the opposite events of the random entries are ignored (one position at a time). The structure
    exit (Part S, chart-only) is applied to the random entries as it is (xq_l / xq_s); the entry is always the close of the random candle (a pullback unit is compared with the same kind of random entries).
    Per zone the accepted trades are sub-sampled to the unit's own number of trades in that zone and added to the weekly sums S[zone - 1, set, week] / NN."""
    np.random.seed(seed)
    n = len(o)
    zero_b = np.zeros(n, np.bool_)
    slip = np.zeros(n)
    ev_l = np.zeros(n, np.bool_)
    ev_s = np.zeros(n, np.bool_)
    hold = np.zeros(n, np.int64)
    cap = n + 1
    t_sig = np.full(cap, -1, np.int64)
    t_side = np.zeros(cap, np.int64)
    t_ie = np.full(cap, -1, np.int64)
    t_ix = np.full(cap, -1, np.int64)
    t_fill = np.full(cap, np.nan)
    t_dist = np.full(cap, np.nan)
    t_exit = np.full(cap, np.nan)
    t_mae = np.full(cap, np.nan)
    t_mfe = np.full(cap, np.nan)
    t_reason = np.zeros(cap, np.int64)
    skips = np.zeros(K.N_SK, np.int64)
    tot_target = 0
    for z in range(3):
        tot_target += nl[z] + ns[z]
    chosen = np.empty(max(over * tot_target, 1) + 3, np.int64)
    acc = np.empty((3, cap), np.int64)
    ca = np.zeros(3, np.int64)
    for s in range(n_sets):
        nch = 0
        nch = _draw_zone(pool1, nl[0], ns[0], over, ev_l, ev_s, hold, hpool, use_hold, chosen, nch)
        nch = _draw_zone(pool2, nl[1], ns[1], over, ev_l, ev_s, hold, hpool, use_hold, chosen, nch)
        nch = _draw_zone(pool3, nl[2], ns[2], over, ev_l, ev_s, hold, hpool, use_hold, chosen, nch)
        if nch > 0:
            for q in range(len(skips)):
                skips[q] = 0
            nt = K._run(o, h, l, c, sp, slip, ok, True, sp_c, slip, ok_c, atr, ev_l, ev_s, zero_b, zero_b, True, True, False, stop_mode, stop_mult, sl_l, sl_s, trail_as_is, tgt_mode, tg_l, tg_s,
                        trig_r, tgt_r, lock_r, 0, hold, use_hold, xq_l, xq_s, 0, 0.5, 5, t_sig, t_side, t_ie, t_ix, t_fill, t_dist, t_exit, t_reason, t_mae, t_mfe, skips)
            ca[0] = 0
            ca[1] = 0
            ca[2] = 0
            for q in range(nt):
                z = bar_zone[t_ie[q]]
                if z >= 1 and z <= 3:
                    acc[z - 1, ca[z - 1]] = q
                    ca[z - 1] += 1
            for zi in range(3):
                target = nl[zi] + ns[zi]
                take = min(ca[zi], target)
                if take > 0:
                    CT._pick(acc[zi], ca[zi], take)
                    for u in range(take):
                        k = acc[zi, u]
                        rr = t_side[k] * (t_exit[k] - t_fill[k]) / t_dist[k] - comm / t_dist[k]
                        w = bar_week[t_ie[k]]
                        S[zi, s, w] += rr
                        NN[zi, s, w] += 1
            for q in range(nch):
                j = chosen[q]
                ev_l[j] = False
                ev_s[j] = False


def _pool(t, ok, atr, zone, z: int) -> np.ndarray:
    """Entry bars j (1..n-1) of zone z where the entry hour passes the spread test and the ATR of the signal bar j - 1 is defined."""
    n = len(t)
    j = np.arange(1, n)
    good = np.asarray(ok, bool)[j] & np.isfinite(atr[j - 1]) & (atr[j - 1] > 0) & (zone[j] == z)
    return j[good].astype(np.int64)


def _pool_close(ok_c, atr, zone_c, z: int, n: int) -> np.ndarray:
    """Signal bars i (0..n-2) of fill-time zone z whose close-time entry-hour test passes and whose ATR is defined."""
    i = np.arange(0, n - 1)
    good = np.asarray(ok_c, bool)[i] & np.isfinite(atr[i]) & (atr[i] > 0) & (zone_c[i] == z)
    return i[good].astype(np.int64)


def _w(x, dt):
    return np.ascontiguousarray(x, dtype=dt)


def _set_stats(S, N):
    tot = N.sum(axis=1)
    with np.errstate(all="ignore"):
        mean = np.where(tot > 0, S.sum(axis=1) / tot, np.nan)
    t, _ = M.weekly_t(S, N)
    return tot, mean, t


def benchmark_unit(chart, atr, warmup_end: int, trades: dict, unit_id: str, tf: str, n_sets: int = N_SETS, base_seed: int = LUCK_SEED, fill_at: str = "next_open") -> dict:
    """Benchmark sets of one unit through the three-zone rule. Returns {"p_luck", "n_sets", "per_zone": {z: {"n", "mean", "t"}}, "classified" (bool per set), "seeds", "shortfall_share", "seconds"}."""
    t0 = time.time()
    n = len(chart.t)
    res = {"unit_id": unit_id, "n_sets": 0, "p_luck": 0.0, "per_zone": {}, "classified": np.zeros(0, bool), "seeds": [], "shortfall_share": np.nan, "seconds": 0.0, "reason": "",
           "p_zone_product": 0.0, "p_emp_product": 0.0, "p_count_product": 0.0, "hold_pool": ""}
    if len(trades["r"]) == 0:
        res["reason"] = "no trades: no benchmark, share 0"
        return res
    t = np.ascontiguousarray(chart.t, np.int64)
    fc = fill_at == "signal_close"
    if fc:
        from .units import TF_SECONDS
        t_fill = t + TF_SECONDS[tf]                                  # the fill time of an entry at the close of bar i
        sp_c, ok_c, _ = chart.close_costs(False)
    else:
        t_fill = t
    zone = Z.zone_of_times(t_fill, chart.track)
    a = np.asarray(atr, np.float64).copy()
    a[: max(int(warmup_end), -1) + 1] = np.nan                       # random entries start after the unit's warm-up end, as the unit's signals
    w_all = M.week_index(t_fill)
    w0 = int(w_all.min())
    W = int(w_all.max()) - w0 + 1
    bar_week = np.ascontiguousarray(w_all - w0, np.int64)
    dpool = _w(trades["stop_a"][np.isfinite(trades["stop_a"])], np.float64)
    held_all = np.maximum(np.asarray(trades["held"]), 1)
    by_signal = np.isin(np.asarray(trades["reason"]), SIGNAL_PATH_REASONS)
    # D-146: the bar limit that stands in for a signal-path exit is drawn from the holding times of the unit's trades that ended that way; if it has none, from all its holding times
    hpool = np.ascontiguousarray(held_all[by_signal] if by_signal.any() else held_all, np.int64)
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
        if fc:
            pa = _pool_close(ok_c, a, zone, za, n)
            pb = _pool_close(ok_c, a, zone, zb, n) if zb else np.zeros(0, np.int64)
        else:
            pa = _pool(t, chart.ok, a, zone, za)
            pb = _pool(t, chart.ok, a, zone, zb) if zb else np.zeros(0, np.int64)
        la, sa_ = cnt[za]
        lb, sb_ = cnt[zb] if zb else (0, 0)
        bar_part = np.ascontiguousarray((zone == zb).astype(np.int64) if zb else np.zeros(n, np.int64))
        seed = int((seed0 + 7919 * (ci + 1)) % (2 ** 31 - 1))
        seeds.append(seed)
        if la + sa_ + lb + sb_ > 0:
            if fc:
                _bench_close(_w(chart.o, np.float64), _w(chart.h, np.float64), _w(chart.l, np.float64), _w(chart.c, np.float64), _w(chart.sp, np.float64), _w(ok_c, np.bool_), _w(sp_c, np.float64),
                             _w(a, np.float64), bar_week, bar_part, pa, pb, la, sa_, lb, sb_, hpool, dpool, float(chart.comm), int(n_sets), OVERSAMPLE, seed, SA, NA, SB, NB)
            else:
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
        per[z] = {"n": tot, "mean": mean, "t": tt, "target": target, "emp": float(ok_z.mean()), "k_pass": int(ok_z.sum()),
                  "p_count": zone_chance_counted(int(ok_z.sum()), int(n_sets), target, need)}
        per[z].update(zone_chance(tt, target, need))
    res.update(n_sets=int(n_sets), p_luck=float(cls.mean()), per_zone=per, classified=cls, seeds=seeds, shortfall_share=float(short.mean()), seconds=time.time() - t0,
               p_zone_product=float(np.prod([per[z]["p_norm"] for z in Z.ZONES])), p_emp_product=float(np.prod([per[z]["emp"] for z in Z.ZONES])),
               p_count_product=float(np.prod([per[z]["p_count"] for z in Z.ZONES])),
               hold_pool="signal-path exits (%d of %d trades)" % (int(by_signal.sum()), len(by_signal)) if by_signal.any() else "all holding times (no signal-path exit)")
    return res


def needs_frame_benchmark(unit) -> bool:
    """R1 (round six, the lead's rule): the frame-exact benchmark (``benchmark_frame``) is for units with a NEW exit frame (the 44 of D-145 other than F15_OPP, the structure frames XS) or a pullback entry. Every other
    unit, i.e. the standard frame F15_OPP, the OWN own-level frame, direction / zone units with their state exits, one-sided and same-size pair units with the default entry, keeps the benchmark of the main copy
    (``benchmark_unit``: two seeds, stop_a pool, bar limit, independent candidates), so that the luck numbers of old lists stay reproducible. A unit is of an old frame when its exit block uses only what existed before
    round four: the stop atr (ATR 14, 1.5), own_fixed or own_trailing; no target or an own_fixed target; the opposite signal closes; no structure exit."""
    if unit.entry_mode_json:
        return True
    ex = unit.exit
    st, tg = ex["stop"], ex["target"]
    if "structure" in ex or not ex["opposite_exits"] or tg["mode"] not in ("none", "own_fixed"):
        return True
    if st["mode"] == "atr":
        return not (int(st.get("atr_len", 14)) == 14 and float(st.get("mult", 1.5)) == 1.5)
    return st["mode"] not in ("own_fixed", "own_trailing")


def benchmark_frame(chart, ev: dict, exit_rule: dict, warmup_end: int, trades: dict, unit_id: str, tf: str, n_sets: int = N_SETS, base_seed: int = LUCK_SEED) -> dict:
    """F1: the benchmark sets of one unit through the unit's OWN exit frame (``_bench_frame``, the same kernel as the unit). ``ev`` = engine.unit_events of the unit (ATR of the first stop, own / band
    levels), ``exit_rule`` = the unit's normalised exit rule. Only fill_at signal_close (the owner's definition); the earlier benchmark_unit remains for next_open. Same result dict as benchmark_unit
    (p_luck, per-zone counted chance first: p_count_product, then the bell-shape and the old joint share)."""
    t0 = time.time()
    from .units import TF_SECONDS
    if int(exit_rule.get("max_bars", 0)) > 0:                       # R7: refused, not silently ignored (the list maker never writes a bar limit; the earlier benchmark did not honour one either)
        raise ValueError("benchmark_frame: unit %s has max_bars %d; the frame-exact benchmark does not honour a bar limit of the unit and refuses it" % (unit_id, int(exit_rule["max_bars"])))
    n = len(chart.t)
    res = {"unit_id": unit_id, "n_sets": 0, "p_luck": 0.0, "per_zone": {}, "classified": np.zeros(0, bool), "seeds": [], "shortfall_share": np.nan, "seconds": 0.0, "reason": "",
           "p_zone_product": 0.0, "p_emp_product": 0.0, "p_count_product": 0.0, "hold_pool": ""}
    if len(trades["r"]) == 0:
        res["reason"] = "no trades: no benchmark, share 0"
        return res
    t = np.ascontiguousarray(chart.t, np.int64)
    t_fill = t + TF_SECONDS[tf]
    sp_c, ok_c, _ = chart.close_costs(False)
    zone = Z.zone_of_times(t_fill, chart.track)
    a = np.asarray(ev["atr"], np.float64).copy()
    a[: max(int(warmup_end), -1) + 1] = np.nan
    w_all = M.week_index(t_fill)
    w0 = int(w_all.min())
    W = int(w_all.max()) - w0 + 1
    bar_week = np.ascontiguousarray(w_all - w0, np.int64)
    tz, ts = trades["zone"], trades["side"]
    cnt = {z: (int(((tz == z) & (ts > 0)).sum()), int(((tz == z) & (ts < 0)).sum())) for z in Z.ZONES}
    has_signal_exit = bool(exit_rule["opposite_exits"] or exit_rule["own_exits"] or exit_rule["state_exits"])
    held_all = np.maximum(np.asarray(trades["held"]), 1)
    by_signal = np.isin(np.asarray(trades["reason"]), SIGNAL_PATH_REASONS)
    hpool = np.ascontiguousarray(held_all[by_signal] if by_signal.any() else held_all, np.int64)
    st, tg = exit_rule["stop"], exit_rule["target"]
    from . import engine as E
    xq_l = np.zeros(n, bool) if ev.get("xq_l") is None else np.asarray(ev["xq_l"], bool)
    xq_s = np.zeros(n, bool) if ev.get("xq_s") is None else np.asarray(ev["xq_s"], bool)
    sl_l = np.full(n, np.nan) if ev["stop_l"] is None else np.asarray(ev["stop_l"], np.float64)
    sl_s = np.full(n, np.nan) if ev["stop_s"] is None else np.asarray(ev["stop_s"], np.float64)
    tg_l = np.full(n, np.nan) if ev["tgt_l"] is None else np.asarray(ev["tgt_l"], np.float64)
    tg_s = np.full(n, np.nan) if ev["tgt_s"] is None else np.asarray(ev["tgt_s"], np.float64)
    pools = [_pool_close(ok_c, a, zone, z, n) for z in Z.ZONES]
    seed = int((ST.seed_from_text(unit_id, base_seed) + 7919) % (2 ** 31 - 1))
    S = np.zeros((3, n_sets, W))
    NN = np.zeros((3, n_sets, W), np.int32)
    nl = np.asarray([cnt[z][0] for z in Z.ZONES], np.int64)
    ns = np.asarray([cnt[z][1] for z in Z.ZONES], np.int64)
    if (nl + ns).sum() > 0:
        _bench_frame(_w(chart.o, np.float64), _w(chart.h, np.float64), _w(chart.l, np.float64), _w(chart.c, np.float64), _w(chart.sp, np.float64), _w(chart.ok, np.bool_), _w(sp_c, np.float64), _w(ok_c, np.bool_),
                     _w(a, np.float64), _w(sl_l, np.float64), _w(sl_s, np.float64), _w(tg_l, np.float64), _w(tg_s, np.float64), np.ascontiguousarray(zone, np.int64), bar_week, pools[0], pools[1], pools[2], nl, ns,
                     hpool, bool(has_signal_exit), int(K.STOP_MODES[st["mode"]]), float(E.first_stop_mult(st)), bool(st.get("follow_as_is", False)), int(K.TARGET_MODES[tg["mode"]]), float(st.get("trigger_r", 1.0)),
                     float(tg.get("r", 0.0)), _w(xq_l, np.bool_), _w(xq_s, np.bool_), float(chart.comm), int(n_sets), OVERSAMPLE, seed, S, NN, float(st.get("lock_r", 0.0)))
    need = Z.min_trades(tf)
    cls = np.ones(n_sets, bool)
    per = {}
    short = np.zeros(n_sets, bool)
    for zi, z in enumerate(Z.ZONES):
        tot, mean, tt = _set_stats(S[zi], NN[zi])
        target = sum(cnt[z])
        with np.errstate(invalid="ignore"):
            ok_z = (mean > 0) & (tot >= need) & (tt >= ST.T_MIN)
        cls &= ok_z
        short |= tot < target
        per[z] = {"n": tot, "mean": mean, "t": tt, "target": target, "emp": float(ok_z.mean()), "k_pass": int(ok_z.sum()),
                  "p_count": zone_chance_counted(int(ok_z.sum()), int(n_sets), target, need)}
        per[z].update(zone_chance(tt, target, need))
    res.update(n_sets=int(n_sets), p_luck=float(cls.mean()), per_zone=per, classified=cls, seeds=[seed], shortfall_share=float(short.mean()), seconds=time.time() - t0,
               p_zone_product=float(np.prod([per[z]["p_norm"] for z in Z.ZONES])), p_emp_product=float(np.prod([per[z]["emp"] for z in Z.ZONES])),
               p_count_product=float(np.prod([per[z]["p_count"] for z in Z.ZONES])),
               hold_pool=("signal-path exits (%d of %d trades)" % (int(by_signal.sum()), len(by_signal)) if by_signal.any() else "all holding times (no signal-path exit)") if has_signal_exit else "no bar limit (the frame has no signal-path exit)")
    return res


def zone_chance(tt, own_n: int, need: int) -> dict:
    """D-146: the chance that a unit of random entries passes ONE zone, from the weekly t of the benchmark sets of that zone. m_t / s_t = mean and standard deviation (ddof 1, floored at S_FLOOR) of the
    finite t values; p_norm = P(N(m_t, s_t) >= stats.T_MIN). p_norm = 0 when the unit's own number of trades in the zone is below the minimum (it cannot classify there) or when fewer than two sets
    have a t value. Assumes a bell shape of the weekly t of random entries; with few sets it leans to the high side."""
    f = np.asarray(tt, np.float64)
    f = f[np.isfinite(f)]
    out = {"m_t": float("nan"), "s_t": float("nan"), "p_norm": 0.0, "n_t": int(len(f))}
    if len(f) >= 2:
        m = float(f.mean())
        s = max(float(f.std(ddof=1)), S_FLOOR)
        out.update(m_t=m, s_t=s)
        if int(own_n) >= int(need):
            out["p_norm"] = 0.5 * math.erfc((ST.T_MIN - m) / (s * math.sqrt(2.0)))
    return out


def zone_chance_counted(k_pass: int, n_sets: int, own_n: int, need: int) -> float:
    """D-153: the chance that a unit of random entries passes ONE zone, by counting: (sets that pass the zone's rule + 1) / (sets + 2). No assumption on the shape of the scores; a unit whose sets never
    passed is not counted as exactly zero. 0 when the unit's own number of trades in the zone is below the minimum (it cannot classify there) or when there are no sets."""
    if int(n_sets) <= 0 or int(own_n) < int(need):
        return 0.0
    return (int(k_pass) + 1.0) / (int(n_sets) + 2.0)


def expected_by_luck_counted(results) -> float:
    """D-153: sum over units of the product over the three zones of the counted per-zone chance (zone_chance_counted). The random entries of the three zones are drawn separately, so the product holds."""
    return float(sum(r.get("p_count_product", 0.0) for r in results))


def expected_by_luck_zone_product(results) -> float:
    """D-146: sum over units of the product over the three zones of the per-zone chance (zone_chance)."""
    return float(sum(r.get("p_zone_product", 0.0) for r in results))


def expected_by_luck(results) -> float:
    """Sum over units of the share of benchmark sets that classify."""
    return float(sum(r["p_luck"] for r in results))
