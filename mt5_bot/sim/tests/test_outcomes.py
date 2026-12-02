"""Tests for sim/outcomes.py. Hand-built series + independent brute-force reference.
SYNTHETIC FIXTURES only (seeded random walks), never market data."""
import numpy as np
import pandas as pd
import pytest

from sim import costs, features
from sim.outcomes import (ExitRule, STANDARD_EXITS, simulate_outcomes, outcomes_for_bars,
                          REASON_STOP, REASON_TARGET, REASON_TIME, REASON_TRAIL, REASON_BE)


# ---------------------------------------------------------------------------------------------
# helpers for hand-built series: signal bar 0, entry bar 1, A(0) = 1
# ---------------------------------------------------------------------------------------------
def series(bars):
    """bars: list of (o, h, l, c); returns arrays."""
    a = np.array(bars, dtype=float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


def run(bars, rule, spread=0.0, comm=0.0, slip=None, atr0=1.0):
    o, h, l, c = series(bars)
    n = len(o)
    atr = np.full(n, np.nan)
    atr[0] = atr0
    sp = np.full(n, spread) if np.isscalar(spread) else np.asarray(spread, float)
    return simulate_outcomes(o, h, l, c, atr, sp, rule, comm, slip)


FLAT = (100, 100, 100, 100)


def test_long_stop_hit_at_stop_level():
    rule = ExitRule(stop_atr=1, time_bars=5)
    res = run([FLAT, (100, 100.5, 99.5, 100), (100, 100.2, 98.9, 99.5)] + [FLAT] * 4, rule).long
    assert res.r[0] == pytest.approx(-1.0)
    assert res.bars_held[0] == 2 and res.exit_reason[0] == REASON_STOP and res.gap[0] == 0
    assert res.mae_r[0] == pytest.approx(1.1)        # exit bar counts for MAE
    assert res.mfe_r[0] == pytest.approx(0.5)        # stop bar's favourable move ignored
    # entries 1.. have NaN A -> NaN
    assert np.isnan(res.r[1:]).all()


def test_long_gap_through_stop_fills_at_open():
    rule = ExitRule(stop_atr=1, time_bars=5)
    res = run([FLAT, (100, 100.5, 99.5, 100), (98, 98.5, 97.5, 98)] + [FLAT] * 4, rule).long
    assert res.r[0] == pytest.approx(-2.0) and res.gap[0] == 1 and res.exit_reason[0] == REASON_STOP


def test_long_target_and_stop_priority():
    rule = ExitRule(stop_atr=1, time_bars=5, target_r=2.0)
    res = run([FLAT, (100, 100.5, 99.5, 100), (100, 102.5, 99.5, 102)] + [FLAT] * 4, rule).long
    assert res.r[0] == pytest.approx(2.0) and res.exit_reason[0] == REASON_TARGET
    assert res.mfe_r[0] == pytest.approx(2.5) and res.mae_r[0] == pytest.approx(0.5)
    # same bar touches both stop (low 98.9) and target (high 102.5): stop wins
    res = run([FLAT, (100, 100.5, 99.5, 100), (100, 102.5, 98.9, 100)] + [FLAT] * 4, rule).long
    assert res.r[0] == pytest.approx(-1.0) and res.exit_reason[0] == REASON_STOP


def test_long_trail_effective_next_bar():
    rule = ExitRule(stop_atr=2, time_bars=6, trail_atr=1.0)       # D = 2, trail distance 1
    bars = [FLAT,
            (100, 103, 99, 102),            # entry bar: high 103 -> trail level 102 from NEXT bar; low 99 > 98 ok
            (102.5, 103, 101.5, 102),       # low 101.5 <= 102 -> trail stop, fill at 102 (open above)
            FLAT, FLAT, FLAT, FLAT]
    res = run(bars, rule).long
    assert res.r[0] == pytest.approx((102 - 100) / 2) and res.exit_reason[0] == REASON_TRAIL
    assert res.bars_held[0] == 2
    # bar 1 (low 99) must not be stopped by the trail it just created, and the trail never loosens:
    bars2 = [FLAT, (100, 103, 99, 102), (102.5, 104, 102.6, 103.5), (103, 103.2, 102.9, 103), FLAT, FLAT, FLAT]
    res2 = run(bars2, rule).long
    # highs: 103, 104 -> level 103 after bar 2; bar 3 low 102.9 <= 103 -> exit at 103 (open 103 not <= stop?)
    assert res2.exit_reason[0] == REASON_TRAIL and res2.bars_held[0] == 3
    assert res2.r[0] == pytest.approx((103 - 100) / 2)


def test_long_breakeven():
    rule = ExitRule(stop_atr=1, time_bars=5, be_r=1.0)
    bars = [FLAT, (100, 101.2, 99.5, 101), (100.5, 100.8, 99.8, 100.2), FLAT, FLAT, FLAT]
    res = run(bars, rule).long
    assert res.exit_reason[0] == REASON_BE and res.r[0] == pytest.approx(0.0) and res.bars_held[0] == 2
    # without breakeven the same path runs to the time exit at the close of the 5th bar (b5 = FLAT)
    res = run(bars, ExitRule(stop_atr=1, time_bars=5)).long
    assert res.exit_reason[0] == REASON_TIME and res.r[0] == pytest.approx(0.0) and res.bars_held[0] == 5
    # breakeven armed in the same bar is NOT effective in that bar: low 99.5 > 99 stop, no exit in bar 1
    assert res.mae_r[0] == pytest.approx(0.5)


def test_long_time_exit_values_and_nan_tail():
    rule = ExitRule(stop_atr=1, time_bars=3)
    bars = [FLAT, (100, 100.6, 99.7, 100.4), (100.4, 100.9, 100.1, 100.7), (100.7, 101.3, 100.5, 101.1), FLAT]
    res = run(bars, rule).long
    assert res.exit_reason[0] == REASON_TIME and res.bars_held[0] == 3
    assert res.r[0] == pytest.approx(1.1)
    assert res.mfe_r[0] == pytest.approx(1.3) and res.mae_r[0] == pytest.approx(0.3)
    # too close to the end: only i with i + T <= n-1 are defined (n=5, T=3 -> i <= 1; others NaN)
    o, h, l, c = series(bars)
    full = simulate_outcomes(o, h, l, c, np.ones(5), np.zeros(5), rule).long
    assert np.isfinite(full.r[:2]).all() and np.isnan(full.r[2:]).all()


def test_costs_long_short_spread_commission_slip():
    sp = 0.1
    # long: pays spread at entry (E = 100.1), exits at bid; stop = 99.1
    rule = ExitRule(stop_atr=1, time_bars=2)
    bars = [FLAT, (100, 100.3, 99.9, 100.2), (100.2, 100.5, 100.1, 100.4)]
    res = run(bars, rule, spread=sp).long
    assert res.r[0] == pytest.approx(100.4 - 100.1)
    # commission 0.05 per round trip / D = 1
    res = run(bars, rule, spread=sp, comm=0.05).long
    assert res.r[0] == pytest.approx(0.3 - 0.05)
    # stress slip 0.02: entry +0.02, exit -0.02 (per bar array)
    res = run(bars, rule, spread=sp, slip=np.full(3, 0.02)).long
    assert res.r[0] == pytest.approx(100.4 - 0.02 - (100.1 + 0.02))
    # short: enters at bid open 100, exits at ask = close + spread
    res = run(bars, rule, spread=sp).short
    assert res.r[0] == pytest.approx(100 - (100.4 + 0.1))
    res = run(bars, rule, spread=sp, slip=np.full(3, 0.02)).short
    assert res.r[0] == pytest.approx((100 - 0.02) - (100.4 + 0.1 + 0.02))


def test_short_stop_uses_ask_high_and_gap():
    sp = 0.1
    rule = ExitRule(stop_atr=1, time_bars=4)                 # short E=100, stop 101 on ask
    # high 100.85 + 0.1 = 100.95 < 101: not hit; time exit later
    ok = run([FLAT, (100, 100.5, 99.8, 100.1), (100.1, 100.85, 100.0, 100.2), FLAT, FLAT], rule, spread=sp).short
    assert ok.exit_reason[0] == REASON_TIME
    # high 100.95 + 0.1 = 101.05 >= 101 -> stop, fill at 101: r = -1
    hit = run([FLAT, (100, 100.5, 99.8, 100.1), (100.1, 100.95, 100.0, 100.2), FLAT, FLAT], rule, spread=sp).short
    assert hit.exit_reason[0] == REASON_STOP and hit.r[0] == pytest.approx(-1.0) and hit.gap[0] == 0
    assert hit.mae_r[0] == pytest.approx(100.95 + 0.1 - 100)
    # gap: open 101.2 -> ask 101.3 >= 101 -> fill at 101.3: r = -1.3
    gp = run([FLAT, (100, 100.5, 99.8, 100.1), (101.2, 101.5, 101.0, 101.2), FLAT, FLAT], rule, spread=sp).short
    assert gp.r[0] == pytest.approx(-1.3) and gp.gap[0] == 1


def test_short_target_trail_breakeven():
    sp = 0.1
    rule = ExitRule(stop_atr=1, time_bars=5, target_r=2.0)   # short target 98 on ask: low + 0.1 <= 98
    near = run([FLAT, (100, 100.2, 98.1, 98.5), (98.5, 98.9, 98.0, 98.4), FLAT, FLAT, FLAT], rule, spread=sp).short
    assert near.exit_reason[0] == REASON_TIME
    hit = run([FLAT, (100, 100.2, 97.85, 98.5), FLAT, FLAT, FLAT, FLAT], rule, spread=sp).short
    assert hit.exit_reason[0] == REASON_TARGET and hit.r[0] == pytest.approx(2.0) and hit.bars_held[0] == 1
    miss = run([FLAT, (100, 100.2, 97.95, 98.5), (98.5, 98.6, 98.4, 98.5), FLAT, FLAT, FLAT], rule, spread=sp).short
    assert miss.exit_reason[0] == REASON_TIME and miss.bars_held[0] == 5
    # trail short: D=2, trail 1, ask-low ext = 98.1 + 0.1... bar1 low 97.0 -> ask 97.1 -> level 98.1 next bar
    tr = ExitRule(stop_atr=2, time_bars=5, trail_atr=1.0)
    res = run([FLAT, (100, 100.4, 97.0, 97.5), (97.6, 98.5, 97.3, 98.3), FLAT, FLAT, FLAT], tr, spread=sp).short
    # bar 2: ask high 98.5+0.1 = 98.6 >= 98.1 -> trail stop at 98.1 -> r = (100 - 98.1)/2
    assert res.exit_reason[0] == REASON_TRAIL and res.r[0] == pytest.approx((100 - 98.1) / 2)
    be = ExitRule(stop_atr=1, time_bars=5, be_r=1.0)
    res = run([FLAT, (100, 100.2, 98.8, 99.5), (99.6, 100.1, 99.5, 99.9), FLAT, FLAT, FLAT], be, spread=sp).short
    # bar 1: ask low 98.9 <= 99 -> armed; bar 2 ask high 100.2 >= 100 -> BE stop at 100 -> r = 0
    assert res.exit_reason[0] == REASON_BE and res.r[0] == pytest.approx(0.0)


def test_both_directions_independent_nan_when_atr_missing():
    o, h, l, c = series([FLAT] * 6)
    res = simulate_outcomes(o, h, l, c, np.full(6, np.nan), np.zeros(6), ExitRule(1, 2))
    assert np.isnan(res.long.r).all() and np.isnan(res.short.r).all()


def test_standard_exits_definition():
    S = STANDARD_EXITS
    assert [S[k].time_bars for k in ("T8", "T32", "T128")] == [8, 32, 128]
    assert all(S[k].stop_atr == 2.0 for k in S)
    assert S["CH3"].trail_atr == 3.0 and S["CH3"].time_bars == 256
    assert S["TG2R"].target_r == 2.0 and S["TG2R"].time_bars == 64
    assert len(S) == 5


# ---------------------------------------------------------------------------------------------
# independent brute-force reference (explicit bid/ask long and short, one trade at a time)
# ---------------------------------------------------------------------------------------------
def ref_trade(i, d, o, h, l, c, sp, slip, A, rule, comm):
    n = len(o)
    T = rule.time_bars
    j = i + 1
    if i + T > n - 1 or not np.isfinite(A[i]) or A[i] <= 0:
        return None
    D = rule.stop_atr * A[i]
    E = o[j] + sp[j] + slip[j] if d == 1 else o[j] - slip[j]
    stop = E - D if d == 1 else E + D
    tgt = (E + d * rule.target_r * D) if rule.target_r is not None else None
    td = rule.trail_atr * A[i] if rule.trail_atr is not None else None
    ext = -np.inf if d == 1 else np.inf
    armed = False
    kind = 1
    mae = mfe = 0.0
    for k in range(j, j + T):
        if d == 1:
            adv, fav = E - l[k], h[k] - E
            gap = o[k] <= stop
            hit = gap or l[k] <= stop
        else:
            adv, fav = h[k] + sp[k] - E, E - (l[k] + sp[k])
            gap = o[k] + sp[k] >= stop
            hit = gap or h[k] + sp[k] >= stop
        mae = max(mae, adv)
        if hit:
            if d == 1:
                fill = (o[k] if gap else stop) - slip[k]
                pnl = fill - E
            else:
                fill = (o[k] + sp[k] if gap else stop) + slip[k]
                pnl = E - fill
            return (pnl / D - comm / D, k - j + 1, kind, mae / D, mfe / D, int(gap))
        mfe = max(mfe, fav)
        tg = tgt is not None and ((h[k] >= tgt) if d == 1 else (l[k] + sp[k] <= tgt))
        if tg:
            pnl = (tgt - slip[k] - E) if d == 1 else (E - (tgt + slip[k]))
            return (pnl / D - comm / D, k - j + 1, REASON_TARGET, mae / D, mfe / D, 0)
        if k == j + T - 1:
            pnl = (c[k] - slip[k] - E) if d == 1 else (E - (c[k] + sp[k] + slip[k]))
            return (pnl / D - comm / D, T, REASON_TIME, mae / D, mfe / D, 0)
        if d == 1:
            ext = max(ext, h[k])
            if td is not None and ext - td > stop:
                stop, kind = ext - td, REASON_TRAIL
            if rule.be_r is not None:
                armed = armed or h[k] >= E + rule.be_r * D
                if armed and E > stop:
                    stop, kind = E, REASON_BE
        else:
            ext = min(ext, l[k] + sp[k])
            if td is not None and ext + td < stop:
                stop, kind = ext + td, REASON_TRAIL
            if rule.be_r is not None:
                armed = armed or (l[k] + sp[k]) <= E - rule.be_r * D
                if armed and E < stop:
                    stop, kind = E, REASON_BE


def make_random(n=900, seed=3, gappy=True):
    """SYNTHETIC random-walk bid bars with spreads and occasional gaps (not market data)."""
    rng = np.random.default_rng(seed)
    ret = rng.normal(0, 0.0007, n)
    c = 1.1 * np.exp(np.cumsum(ret))
    gap = rng.normal(0, 0.0015, n) * (rng.random(n) < 0.05) if gappy else np.zeros(n)
    o = np.concatenate(([1.1], c[:-1])) * (1 + gap)
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0003, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0003, n)))
    sp = rng.uniform(0.00005, 0.0003, n)
    slip = rng.uniform(0, 0.0001, n)
    return o, h, l, c, sp, slip


EXTRA_RULES = [ExitRule(1.5, 40, target_r=1.5, be_r=0.8, trail_atr=2.0, name="mix"),
               ExitRule(1.0, 30, be_r=1.0, name="be"),
               ExitRule(0.7, 20, trail_atr=1.0, name="tight")]


@pytest.mark.parametrize("rule", list(STANDARD_EXITS.values()) + EXTRA_RULES, ids=lambda r: r.name)
@pytest.mark.parametrize("stress", [False, True])
def test_vectorised_equals_bruteforce(rule, stress):
    o, h, l, c, sp, slip = make_random()
    A = features.atr_wilder(pd.DataFrame({"high": h, "low": l, "close": c}))
    comm = 0.00004
    sl = slip if stress else np.zeros(len(o))
    res = simulate_outcomes(o, h, l, c, A, sp, rule, comm, sl if stress else None)
    n_ok = 0
    reasons = set()
    for d, oc in ((1, res.long), (-1, res.short)):
        for i in range(len(o)):
            ref = ref_trade(i, d, o, h, l, c, sp, sl, A, rule, comm)
            if ref is None:
                assert np.isnan(oc.r[i]), (d, i)
                continue
            n_ok += 1
            r, bh, kind, mae, mfe, gap = ref
            assert oc.r[i] == pytest.approx(r, abs=1e-9), (rule.name, d, i)
            assert oc.bars_held[i] == bh and oc.exit_reason[i] == kind and oc.gap[i] == gap, (d, i)
            assert oc.mae_r[i] == pytest.approx(mae, abs=1e-9) and oc.mfe_r[i] == pytest.approx(mfe, abs=1e-9)
            reasons.add(kind)
    assert n_ok > 1000
    assert REASON_STOP in reasons          # the fixture exercises stops for every rule


def test_bruteforce_comparison_exercises_all_paths():
    o, h, l, c, sp, slip = make_random()
    A = features.atr_wilder(pd.DataFrame({"high": h, "low": l, "close": c}))
    seen, gaps = set(), 0
    for rule in EXTRA_RULES + [STANDARD_EXITS["TG2R"], STANDARD_EXITS["CH3"]]:
        res = simulate_outcomes(o, h, l, c, A, sp, rule, 0.0)
        for oc in (res.long, res.short):
            seen |= set(np.unique(oc.exit_reason[np.isfinite(oc.r)]).tolist())
            gaps += int(oc.gap.sum())
    assert {REASON_STOP, REASON_TARGET, REASON_TIME, REASON_TRAIL, REASON_BE} <= seen
    assert gaps > 0


# ---------------------------------------------------------------------------------------------
# no look-ahead
# ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("rule", [STANDARD_EXITS["CH3"], STANDARD_EXITS["TG2R"], EXTRA_RULES[0]], ids=lambda r: r.name)
def test_no_lookahead(rule):
    o, h, l, c, sp, slip = make_random(n=700, seed=9)
    A = features.atr_wilder(pd.DataFrame({"high": h, "low": l, "close": c}))
    base = simulate_outcomes(o, h, l, c, A, sp, rule, 1e-5)
    rng = np.random.default_rng(0)
    for i in (150, 333, 420):
        # (1) changing bars <= i (A(i) held fixed) never changes outcome i
        o2, h2, l2, c2, sp2 = (a.copy() for a in (o, h, l, c, sp))
        for a in (o2, h2, l2, c2):
            a[:i + 1] *= 1 + rng.normal(0, 0.01, i + 1)
        sp2[:i + 1] *= 3
        alt = simulate_outcomes(o2, h2, l2, c2, A, sp2, rule, 1e-5)
        for d in ("long", "short"):
            b, a_ = getattr(base, d), getattr(alt, d)
            np.testing.assert_array_equal([b.r[i], b.bars_held[i], b.exit_reason[i]],
                                          [a_.r[i], a_.bars_held[i], a_.exit_reason[i]])
        # (2) changing bars after the exit bar never changes outcome i
        for d in ("long", "short"):
            b = getattr(base, d)
            if not np.isfinite(b.r[i]):
                continue
            e = i + int(b.bars_held[i])
            o3, h3, l3, c3, sp3 = (a.copy() for a in (o, h, l, c, sp))
            for a in (o3, h3, l3, c3):
                a[e + 1:] *= 1 + rng.normal(0, 0.02, len(a) - e - 1)
            sp3[e + 1:] *= 5
            alt = getattr(simulate_outcomes(o3, h3, l3, c3, A, sp3, rule, 1e-5), d)
            np.testing.assert_array_equal([b.r[i], b.bars_held[i], b.exit_reason[i], b.mae_r[i], b.mfe_r[i]],
                                          [alt.r[i], alt.bars_held[i], alt.exit_reason[i], alt.mae_r[i], alt.mfe_r[i]])


# ---------------------------------------------------------------------------------------------
# bar-level wrapper with the cost table
# ---------------------------------------------------------------------------------------------
def test_outcomes_for_bars_uses_cost_table(tmp_path):
    rows = ["symbol\tweekday\thour\tn_ticks\tn_days\tspread_min\tp25\tmedian\tp75\tp90\tp99\tmax\tpoint\tdigits"]
    for wd in range(7):
        for hr in range(24):
            rows.append(f"XXX\t{wd}\t{hr}\t5\t2\t0\t0\t10\t0\t0\t0\t0\t0.00001\t5")
    p = tmp_path / "sp.tsv"
    p.write_text("\n".join(rows) + "\n")
    st = costs.SpreadTable.from_tsv(p)
    o, h, l, c, _, _ = make_random(n=300, seed=5)
    bars = pd.DataFrame({"time": 3_600_000 * 100 + np.arange(300) * 3600, "open": o, "high": h, "low": l, "close": c})
    rule = STANDARD_EXITS["T8"]
    got = outcomes_for_bars(bars, rule, "XXX", st)
    A = features.atr_wilder(bars)
    want = simulate_outcomes(o, h, l, c, A, np.full(300, 1e-4), rule)
    np.testing.assert_allclose(got.long.r, want.long.r, equal_nan=True, atol=1e-12)
    np.testing.assert_allclose(got.short.r, want.short.r, equal_nan=True, atol=1e-12)
    assert "not yet measured" in got.meta["commission_notice"] and got.meta["cost_model"] == "cm-mt5-0.1"
    stress = outcomes_for_bars(bars, rule, "XXX", st, stress=True)
    assert np.nanmean(stress.long.r) < np.nanmean(got.long.r)
    assert np.nanmean(stress.short.r) < np.nanmean(got.short.r)
    # 50% of 10 points = 5 points but at least 1 point: 5e-5 per fill
    want_s = simulate_outcomes(o, h, l, c, A, np.full(300, 1e-4), rule, 0.0, np.full(300, 5e-5))
    np.testing.assert_allclose(stress.long.r, want_s.long.r, equal_nan=True, atol=1e-12)
