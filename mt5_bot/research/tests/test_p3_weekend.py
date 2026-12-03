"""Study A9 (research/p3_weekend). Synthetic fixtures; the cross-check against the outcome library on real
discovery bars is skipped when the data repository is absent."""
import os

import numpy as np
import pandas as pd
import pytest

from research.p3_weekend import a9_part1_gaps as P1
from research.p3_weekend import a9_part3_trades as P3
from research.p3_weekend import wk_common as W
from research.p3_weekend import wk_sim as S
from sim.features import atr_wilder
from sim.outcomes import STANDARD_EXITS, simulate_outcomes


def make_bars(n_weeks=14, seed=0, per_day=8, spread=0.02):
    """Synthetic random-walk bars: 5 trading days of `per_day` hourly bars per week, 2.5 day break between weeks."""
    rng = np.random.default_rng(seed)
    t = []
    for w in range(n_weeks):
        base = 1_000_000_000 // 86400 * 86400 + w * 7 * 86400
        for dday in range(5):
            for hh in range(per_day):
                t.append(base + dday * 86400 + (8 + hh) * 3600)
    t = np.array(t, np.int64)
    n = len(t)
    ret = rng.normal(0, 0.3, n)
    c = 100 + np.cumsum(ret)
    o = np.concatenate(([100.0], c[:-1])) + rng.normal(0, 0.05, n)
    h = np.maximum(o, c) + rng.random(n) * 0.2
    l = np.minimum(o, c) - rng.random(n) * 0.2
    df = pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": 1})
    sp = np.full(n, spread)
    A = atr_wilder(df)
    inst = S.Inst(t, o, h, l, c, sp, A, np.ones(n, bool), 0.01, W.break_ends(t), "SYN")
    return df, inst


# ---- helpers ------------------------------------------------------------------------------
def test_break_ends_and_week_index():
    t = np.array([0, 3600, 7200, 7200 + 40 * 3600, 7200 + 41 * 3600, 7200 + 90 * 3600], np.int64)
    we = W.break_ends(t)
    assert list(we) == [2, 2, 2, 4, 4, 6]           # 6 = none
    assert W.week_index(np.array([4 * 86400]))[0] == 1     # Monday 1970-01-05 starts week 1
    assert W.week_index(np.array([4 * 86400 - 1]))[0] == 0


def test_h1_start_year_requires_hourly_steps():
    base = pd.Timestamp("2000-01-01").value // 10**9
    daily = base + 86400 * np.arange(1200)               # daily bars: >= 1000 bars in a year? no, 365
    assert W.h1_start_year(daily) is None
    y2 = pd.Timestamp("2001-01-01").value // 10**9
    four = y2 + 4 * 3600 * np.arange(2000)               # 4-hour steps, 2000 bars in 2001 -> not hourly
    assert W.h1_start_year(four) is None
    hourly = y2 + 3600 * np.arange(1500)
    assert W.h1_start_year(np.concatenate((four[:1200], hourly + 4 * 365 * 86400))) is not None
    assert W.h1_start_year(hourly) == 2001


def test_d1_start_year_flat_bars():
    base = pd.Timestamp("2000-01-01").value // 10**9
    t = base + 86400 * np.arange(800)
    hi = np.ones(800); lo = np.ones(800) * 0.9
    lo[:300] = 1.0                                       # year 2000 (366 bars): 300 flat -> excluded
    assert W.d1_start_year(t, hi, lo) == 2001


def test_drop_24():
    g = pd.DataFrame({"symbol": ["AAPL.US", "AAPL.US-24", "XYZ-24", "EURUSD"]})
    f, dropped = W.drop_24(g)
    assert dropped == ["AAPL.US-24"] and list(f["symbol"]) == ["AAPL.US", "XYZ-24", "EURUSD"]


def test_effective_spread_h1_and_h4():
    hourly = np.full(168, 2.0)
    hourly[0] = 50.0                                     # Monday 00 wide
    hourly[1] = 3.0
    t0 = 4 * 86400                                       # Monday 00:00 (epoch day 4)
    t = np.array([t0, t0 + 3600, t0 + 7200], np.int64)
    pts, ok = W.effective_spread(hourly, 2.0, t, "H1")
    assert list(ok) == [False, True, True] and pts[0] == 50.0
    pts4, ok4 = W.effective_spread(hourly, 2.0, t, "H4")     # first hour with median <= 4: hour 1 (3.0)
    assert ok4.all() and pts4[0] == 3.0 and pts4[1] == 3.0 and pts4[2] == 2.0


def test_signed_gaps_kinds():
    c = np.concatenate((np.linspace(100, 130, 140), [130.0]))
    j = np.array([140])
    gap = np.array([-1.5]); a = np.array([1.0])
    sg = P1.signed_gaps(c[:140].tolist() and np.concatenate((c[:140], [131.0])), j, gap, a)
    assert sg["long"][0][0] == -1.5
    assert sg["trend20"][0][0] == -1.5 and sg["trend100"][0][0] == -1.5     # up trend: long, sign +1
    assert len(sg["winning"][0]) == 1                                       # +2 A over 32 bars


# ---- simulator ----------------------------------------------------------------------------
def test_hold_matches_outcome_library_synthetic():
    df, inst = make_bars(n_weeks=30)
    full = S.hold_full(inst, skip_unok=False)
    ref = simulate_outcomes(df.open.values, df.high.values, df.low.values, df.close.values, inst.A, inst.sp,
                            STANDARD_EXITS["CH3"], inst.comm, None, inst.t, "SYN")
    for dv, oc in ((1, ref.long), (-1, ref.short)):
        r, bh = full[dv]
        assert (np.isnan(r) == np.isnan(oc.r)).all()
        m = np.isfinite(r)
        assert m.sum() > 10
        assert np.abs(r[m] - oc.r[m]).max() < 1e-8 and np.abs(bh[m] - oc.bars_held[m]).max() == 0


def ref_leg(inst, d, i, mode, T=256, comm=None, start=None, A_override=None):
    """Independent scalar reference for one signal (explicit long / short, no mirroring). Returns list of leg R."""
    n = inst.n
    comm = inst.comm if comm is None else comm
    legs = []
    j = i + 1 if start is None else start
    A = inst.A[i] if A_override is None else A_override
    used = 0
    while True:
        D = 2 * A
        E = inst.o[j] + inst.sp[j] if d == 1 else inst.o[j]
        stop = E - D if d == 1 else E + D
        hh = -np.inf if d == 1 else np.inf
        out = None
        for h in range(T):
            k = j + h
            if d == 1:
                gap = inst.o[k] <= stop
                hit = gap or inst.l[k] <= stop
                fill = inst.o[k] if gap else stop
                cl = inst.c[k]
            else:
                gap = inst.o[k] + inst.sp[k] >= stop
                hit = gap or inst.h[k] + inst.sp[k] >= stop
                fill = inst.o[k] + inst.sp[k] if gap else stop
                cl = inst.c[k] + inst.sp[k]
            if hit:
                out = (fill, k, "stop"); break
            if h == T - 1:
                out = (cl, k, "time"); break
            if d == 1:
                hh = max(hh, inst.h[k]); stop = max(stop, hh - 3 * A)
            else:
                hh = min(hh, inst.l[k] + inst.sp[k]); stop = min(stop, hh + 3 * A)
            if mode != "HOLD" and k == inst.wk_end[j]:
                out = (cl, k, "forced"); break
        px, k, why = out
        legs.append(((px - E) / D if d == 1 else (E - px) / D) - comm / D)
        used += k - j + 1
        if why != "forced" or mode == "FLAT":
            break
        j2 = k + 1
        rem = T_MAX - used if (T_MAX := 256) else 0
        if rem < 1 or j2 > n - 1:
            break
        beyond = (inst.o[j2] <= stop) if d == 1 else (inst.o[j2] + inst.sp[j2] >= stop)
        if beyond:
            break
        A = inst.A[k]; T = rem; j = j2
    return legs


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_variants_match_scalar_reference(seed):
    df, inst = make_bars(n_weeks=40, seed=seed, per_day=6)
    full = S.hold_full(inst, skip_unok=False)
    rng = np.random.default_rng(seed)
    sig = np.sort(rng.choice(np.arange(30, inst.n - 260), 60, replace=False))
    d = np.where(rng.random(60) < 0.5, 1, -1).astype(np.int8)
    for v in ("HOLD", "FLAT", "REENTER"):
        res = S.run_variant(inst, sig, d, v)
        for k in range(len(sig)):
            legs = ref_leg(inst, int(d[k]), int(sig[k]), v)
            assert abs(sum(legs) - res["total"][k]) < 1e-9, (v, k)
            assert len(legs) == res["nlegs"][k]
    # signals not meeting a weekend are identical under FLAT and HOLD; REENTER sums legs
    h, f = S.run_variant(inst, sig, d, "HOLD"), S.run_variant(inst, sig, d, "FLAT")
    assert np.allclose(h["total"][~f["met"]], f["total"][~f["met"]])
    assert f["met"].any()


def test_reenter_skipped_when_open_beyond_stop():
    df, inst = make_bars(n_weeks=6, per_day=6)
    # force a long gap down on the first bar after the first weekend
    wk = int(inst.wk_end[0])
    inst.o[wk + 1] = inst.c[wk] - 50.0
    inst.arr = S.Inst(inst.t, inst.o, inst.h, inst.l, inst.c, inst.sp, inst.A, inst.ok, inst.comm, inst.wk_end).arr
    sig = np.array([wk - 3]); d = np.array([1], np.int8)
    res = S.run_variant(inst, sig, d, "REENTER")
    flat = S.run_variant(inst, sig, d, "FLAT")
    if flat["met"][0]:
        assert res["diag"]["skipped_beyond_stop"] == 1 and res["nlegs"][0] == 1
        assert abs(res["total"][0] - flat["total"][0]) < 1e-12


def test_random_entries_counts_and_one_at_a_time():
    df, inst = make_bars(n_weeks=60)
    full = S.hold_full(inst, skip_unok=False)
    rng = np.random.default_rng(5)
    sig, d = S.random_entries(rng, full, 7, 5)
    assert (d == 1).sum() == 7 and (d == -1).sum() == 5
    bh = np.where(d == 1, full[1][1][sig], full[-1][1][sig])
    assert (sig[1:] >= sig[:-1] + bh[:-1]).all()


def test_weekly_t_and_acc():
    wk_d = np.zeros((2, 10)); wk_n = np.zeros((2, 10))
    wk_n[0, :5] = 1; wk_d[0, :5] = [1, 2, 3, 4, 5]
    t, nw = P3.weekly_t(wk_d, wk_n)
    assert nw[0] == 5 and abs(t[0] - 3.0 / (np.std([1, 2, 3, 4, 5], ddof=1) / np.sqrt(5))) < 1e-9 and np.isnan(t[1])


# ---- real data cross-check (discovery bars) -----------------------------------------------
REAL = os.path.isdir("/home/user/robertino-mt5-data/mt5bot_export")


@pytest.mark.skipif(not REAL, reason="data repository not present")
@pytest.mark.parametrize("sym,tf", [("EURUSD", "H1"), ("GBPUSD", "H1"), ("XAUUSD", "H4"), ("GER40", "H1")])
def test_hold_equals_outcomes_ch3_real(sym, tf):
    r = P3.hold_crosscheck(sym, tf)
    assert r["n_compared"] > 1000 and r["max_abs_dr"] < 1e-8 and r["max_abs_dbars"] == 0 and r["nan_pattern_equal"]
