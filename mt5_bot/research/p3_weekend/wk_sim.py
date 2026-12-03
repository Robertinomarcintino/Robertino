# -*- coding: utf-8 -*-
"""Small trade simulator for study A9 part 3: HOLD / FLAT / REENTER on CH3 (stop 2 A, chandelier 3 A, at most
256 bars). Conventions are those of ``sim/outcomes.py`` exactly (see ENGINE.md):

  entry at the OPEN of bar j = i+1 (long: open + spread[j]; short: bid open); A = ATR(20) Wilder at signal bar i;
  D = 2 A is the R unit; stop level = entry fill -/+ D; a stop is hit when low <= stop (short: high + spread >= stop)
  and an open already beyond it fills at that open (gap); the stop is checked before anything else in a bar;
  chandelier = highest high since entry (short: lowest ask-low) minus 3 A(i), updated at each bar's close, effective
  from the next bar, never loosened; time exit at the close of the 256th bar (entry bar = bar 1); long exits at bid,
  short at ask = bid + spread[exit bar]; commission (price units per round trip) is charged as comm / D per leg.
  The short side is run as a long on mirrored prices (p -> -ask), as in outcomes.py.

Additions (A9, section 2b of the programme):
  FLAT     a leg still open at the close of the last bar before a weekend break (step > 30 h) is closed at that close.
  REENTER  after that close, a new leg opens at the open of the first bar after the break, same direction, new stop
           2 A (A of the last bar before the break), fresh chandelier, bar limit = 256 - bars already used, full
           costs again; skipped when that open is beyond the stop that was in force (the stop updated at the last
           close). A leg can be closed again before a later weekend. R per signal = sum of the legs' R, each leg on
           its own risk.
           The re-entry is taken at the open of that bar and charged that bar's spread (D-031 effective spread).
  REENTER_SKIPWIDE  as REENTER, but on H1 the re-entry is NOT taken when the hour of that bar fails the D-031 spread
           test (median spread > 2 x the instrument's all-hours median): the literal reading of "H1 entries in such an
           hour are not taken". Identical to REENTER on H4 (every H4 entry is taken at the first good hour's spread).
"""
from __future__ import annotations

import numpy as np

from sim import screen
from sim.outcomes import Outcome, OutcomeSet

T_MAX = 256
STOP_A = 2.0
TRAIL_A = 3.0
BIG = np.int64(1) << 60
VARIANTS = ("HOLD", "FLAT", "REENTER", "REENTER_SKIPWIDE")
R_STOP, R_TIME, R_FORCED = 1, 3, 6


class Inst:
    """Bars + costs of one instrument on one timeframe, with the four price sets of both directions."""

    def __init__(self, t, o, h, l, c, sp, A, ok_entry, comm, wk_end, symbol=""):
        self.t = np.asarray(t, np.int64)
        self.n = len(self.t)
        o, h, l, c, sp, A = (np.asarray(a, np.float64) for a in (o, h, l, c, sp, A))
        self.o, self.h, self.l, self.c, self.sp, self.A = o, h, l, c, sp, A
        self.ok = np.asarray(ok_entry, bool)
        self.comm = float(comm)
        self.wk_end = np.asarray(wk_end, np.int64)
        self.symbol = symbol
        self.arr = {1: (o + sp, o, h, l, c),
                    -1: (-o, -(o + sp), -(l + sp), -(h + sp), -(c + sp))}


def sim_legs(arr, j, A, T, f, comm):
    """Vectorised legs on one direction's (mirrored) arrays. j: entry bar; A: ATR at the signal (fixes D and the
    trail); T: bar limit (entry bar = bar 1); f: bar index at which a leg still open is closed at its close (BIG =
    never). Returns dict: r, bars, end (exit bar index), reason, gap, s_end (stop in force after the exit bar's close
    update, for forced exits)."""
    EP, O, H, L, C = arr
    j = np.asarray(j, np.int64)
    m = len(j)
    E = EP[j]
    D = STOP_A * np.asarray(A, np.float64)
    S = E - D
    trail_d = TRAIL_A * np.asarray(A, np.float64)
    T = np.asarray(T, np.int64)
    f = np.asarray(f, np.int64)
    hh = np.full(m, -np.inf)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, np.int8)
    bars = np.zeros(m, np.int64)
    gap = np.zeros(m, np.int8)
    s_end = np.full(m, np.nan)
    act = np.arange(m)
    for h in range(int(T.max()) if m else 0):
        if len(act) == 0:
            break
        k = j[act] + h
        o, hi, lo, cl = O[k], H[k], L[k], C[k]
        s = S[act]
        gp = o <= s
        stop_hit = gp | (lo <= s)
        time_hit = ~stop_hit & (h == T[act] - 1)
        cont = ~stop_hit & ~time_hit
        frc = cont & (k == f[act])
        # chandelier update (also for forced legs: the stop in force after this close is needed)
        ca = act[cont]
        if len(ca):
            hh[ca] = np.maximum(hh[ca], hi[cont])
            cand = hh[ca] - trail_d[ca]
            S[ca] = np.where(cand > S[ca], cand, S[ca])
        done = stop_hit | time_hit | frc
        if done.any():
            d_idx = act[done]
            fill = np.where(stop_hit, np.where(gp, o, s), cl)
            exit_px[d_idx] = fill[done]
            reason[d_idx] = np.where(stop_hit[done], R_STOP, np.where(time_hit[done], R_TIME, R_FORCED))
            bars[d_idx] = h + 1
            gap[d_idx] = (stop_hit & gp)[done]
            fi = act[frc]
            s_end[fi] = S[fi]
        act = act[~done]
    r = (exit_px - E) / D - comm / D
    return {"r": r, "bars": bars, "end": j + bars - 1, "reason": reason, "gap": gap, "s_end": s_end}


def _by_dir(inst: Inst, d, fn):
    """Run fn(arr, idx) on each direction's subset of legs (idx = positions) and scatter the results back."""
    m = len(d)
    out = {"r": np.full(m, np.nan), "s_end": np.full(m, np.nan), "bars": np.zeros(m, np.int64),
           "end": np.zeros(m, np.int64), "reason": np.zeros(m, np.int8), "gap": np.zeros(m, np.int8)}
    for dv in (1, -1):
        idx = np.nonzero(d == dv)[0]
        if len(idx):
            res = fn(inst.arr[dv], idx)
            for k in out:
                out[k][idx] = res[k]
    return out


def hold_full(inst: Inst, skip_unok: bool = True):
    """HOLD outcome of every bar and direction (the engine's 'outcome library' for CH3), own implementation.
    Returns {1: (r, bars_held), -1: (r, bars_held)}, NaN where undefined (i + 256 > n - 1, A missing, entry price
    missing) and, when skip_unok, where the entry bar's hour fails the D-031 spread test (H1)."""
    n = inst.n
    out = {}
    ii = np.arange(0, max(n - T_MAX, 0))
    ok = np.isfinite(inst.A[ii]) & (inst.A[ii] > 0) if len(ii) else np.zeros(0, bool)
    ii = ii[ok]
    for dv in (1, -1):
        r = np.full(n, np.nan)
        bh = np.full(n, np.nan)
        if len(ii):
            res = sim_legs(inst.arr[dv], ii + 1, inst.A[ii], np.full(len(ii), T_MAX), np.full(len(ii), BIG), inst.comm)
            r[ii] = res["r"]
            bh[ii] = res["bars"]
        if skip_unok:
            skip = np.zeros(n, bool)
            skip[:-1] = ~inst.ok[1:]
            r[skip] = np.nan
            bh[skip] = np.nan
        out[dv] = (r, bh)
    return out


def as_outcome_set(inst: Inst, full) -> OutcomeSet:
    n = inst.n

    def oc(dv):
        r, bh = full[dv]
        return Outcome(r, bh, np.zeros(n, np.int8), np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, np.int8))
    return OutcomeSet(inst.t, oc(1), oc(-1), None, inst.symbol)


def y1_entries(inst: Inst, full, mask_long, mask_short):
    """(signal bar, direction) list of the one-position-at-a-time walk, exactly as screen.trades_from_mask."""
    tr = screen.trades_from_mask(mask_long, mask_short, as_outcome_set(inst, full))
    return tr["signal_idx"].to_numpy(np.int64), tr["direction"].to_numpy(np.int8)


def random_entries(rng, full, n_long, n_short):
    """One random set: same logic as screen._random_trades (K eligible bars, random direction at the observed mix,
    one-at-a-time walk with HOLD bars_held, then exactly n_long / n_short taken at random) but returning
    (signal bars, directions) sorted by bar. None when impossible."""
    rl, bl = full[1]
    rs, bs = full[-1]
    elig_idx = np.nonzero(np.isfinite(rl) | np.isfinite(rs))[0]
    n_tot = n_long + n_short
    if n_tot == 0 or len(elig_idx) == 0:
        return None
    p_long = n_long / n_tot
    K = int(min(len(elig_idx), max(2 * n_tot, 10)))
    while True:
        sig = np.sort(rng.choice(elig_idx, size=K, replace=False))
        d = np.where(rng.random(K) < p_long, 1, -1)
        r = np.where(d == 1, rl[sig], rs[sig])
        bh = np.where(d == 1, bl[sig], bs[sig])
        ok = np.isfinite(r) & np.isfinite(bh)
        sig, d, bh = sig[ok], d[ok], bh[ok]
        pos = screen._walk(sig, bh)
        sig, d = sig[pos], d[pos]
        li, si = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        if len(li) >= n_long and len(si) >= n_short:
            sel = np.concatenate((rng.choice(li, n_long, replace=False) if n_long else li[:0],
                                  rng.choice(si, n_short, replace=False) if n_short else si[:0]))
            sel = np.sort(sel)
            return sig[sel], d[sel].astype(np.int8)
        if K >= len(elig_idx):
            return None
        K = int(min(len(elig_idx), K * 2))


def run_variant(inst: Inst, sig, d, variant: str):
    """Legs of every signal under one variant. Returns dict:
    total (R per signal), nlegs (per signal), met (leg 1 closed by the weekend rule), leg_r / leg_sid / leg_gap
    (flat arrays over all legs), diag (counts of re-entries taken / skipped)."""
    sig = np.asarray(sig, np.int64)
    d = np.asarray(d, np.int8)
    m = len(sig)
    total = np.zeros(m)
    nlegs = np.zeros(m, np.int64)
    met = np.zeros(m, bool)
    diag = {"reentry_attempts": 0, "skipped_beyond_stop": 0, "skipped_spread_hour": 0, "skipped_no_bars": 0, "taken": 0}
    L_r, L_sid, L_gap = [], [], []
    if m == 0:
        return {"total": total, "nlegs": nlegs, "met": met, "leg_r": np.zeros(0), "leg_sid": np.zeros(0, np.int64),
                "leg_gap": np.zeros(0, np.int8), "diag": diag}
    sid = np.arange(m)
    j = sig + 1
    A = inst.A[sig]
    T = np.full(m, T_MAX, np.int64)
    used = np.zeros(m, np.int64)
    d_cur = d.copy()
    first = True
    while True:
        f = np.full(len(j), BIG, np.int64) if variant == "HOLD" else inst.wk_end[j]

        def fn(arr, idx):
            return sim_legs(arr, j[idx], A[idx], T[idx], f[idx], inst.comm)
        res = _by_dir(inst, d_cur, fn)
        np.add.at(total, sid, res["r"])
        np.add.at(nlegs, sid, 1)
        L_r.append(res["r"]); L_sid.append(sid.copy()); L_gap.append(res["gap"])
        forced = res["reason"] == R_FORCED
        if first:
            met[sid[forced]] = True
            first = False
        if variant in ("HOLD", "FLAT") or not forced.any():
            break
        # --- re-entry of the forced legs
        fi = np.nonzero(forced)[0]
        end = res["end"][fi]
        j2 = end + 1
        used_f = used[fi] + res["bars"][fi]
        rem = T_MAX - used_f
        diag["reentry_attempts"] += len(fi)
        valid = (rem >= 1) & (j2 <= inst.n - 1)
        diag["skipped_no_bars"] += int((~valid).sum())
        keep = valid.copy()
        j2c = np.where(valid, j2, 0)
        beyond = np.zeros(len(fi), bool)
        for dv in (1, -1):
            sel = (d_cur[fi] == dv) & valid
            if sel.any():
                beyond[sel] = inst.arr[dv][1][j2c[sel]] <= res["s_end"][fi][sel]
        diag["skipped_beyond_stop"] += int((beyond & valid).sum())
        keep &= ~beyond
        if variant == "REENTER_SKIPWIDE":
            bad_hour = ~inst.ok[j2c]
            diag["skipped_spread_hour"] += int((bad_hour & keep).sum())
            keep &= ~bad_hour
        a2 = inst.A[end]
        keep &= np.isfinite(a2) & (a2 > 0)
        diag["taken"] += int(keep.sum())
        if not keep.any():
            break
        sel = fi[keep]
        sid = sid[sel]
        j = j2[keep]
        A = a2[keep]
        T = rem[keep]
        used = used_f[keep]
        d_cur = d_cur[sel]
    leg_r = np.concatenate(L_r)
    return {"total": total, "nlegs": nlegs, "met": met, "leg_r": leg_r, "leg_sid": np.concatenate(L_sid),
            "leg_gap": np.concatenate(L_gap), "diag": diag}
