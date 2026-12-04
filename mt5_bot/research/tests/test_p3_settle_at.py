"""s3at (addendum 11): stops, targets, break-even stops, bid-path statistics. Hand-made arrays; the engine of research/p3_settle/settle_at.py."""
import itertools
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_settle_numba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_settle import settle as ST  # noqa: E402
from research.p3_settle import settle_at as AT  # noqa: E402

MIN = 60
T0 = 1262563200 + 2 * 3600


def flat(n=30, price=100.0, spread=0.2):
    t = T0 + MIN * np.arange(n, dtype=np.int64)
    o = np.full(n, price)
    return t, o.copy(), o + 0.5, o - 0.5, o.copy(), np.full(n, spread)


def run(o, h, l, c, sp, e, x, side, stop, target=np.nan, be=0.0, fill=None):
    if fill is None:
        fill = o[e] + sp[e] if side > 0 else o[e]
    return AT.run_trade_at(o, h, l, c, sp, e, x, side, fill, stop, target, be)


# ------------------------------------------------------------------------------------------ the counts
def test_672_definitions():
    n = len(AT.STOPS) * len(AT.TARGETS) * len(AT.BES) * 2 * 2 * 2
    assert (len(AT.STOPS), len(AT.TARGETS), len(AT.BES)) == (7, 4, 3)
    assert n == 672
    combos = list(itertools.product(AT.STOPS, AT.TARGETS, AT.BES, ("with", "against"), ("all", "large"), ("cocoa", "soft")))
    assert len(set(combos)) == 672


# ------------------------------------------------------------------------------------------ stop levels
def test_stop_levels_equal_the_s3as_scalar_rule():
    rng = np.random.default_rng(1)
    n = 40
    fill = 100 + rng.normal(size=n)
    D = rng.uniform(1, 3, n)
    hi = fill + rng.uniform(0.1, 2, n)
    lo = fill - rng.uniform(0.1, 2, n)
    swh = np.where(rng.random(n) < 0.5, hi + 0.3, np.nan)
    swl = np.where(rng.random(n) < 0.5, lo - 0.3, np.nan)
    for kind in ("SW", "SS"):
        for side in (1, -1):
            v = AT.stop_levels(kind, side, fill, D, hi, lo, swh, swl)
            for i in range(n):
                s = ST.stop_level(kind, side, fill[i], D[i], {"ses_hi": hi[i], "ses_lo": lo[i], "sw_hi": swh[i], "sw_lo": swl[i]})
                assert v[i] == pytest.approx(s)
    for kind, k in AT.FIXED_K.items():
        for side in (1, -1):
            v = AT.stop_levels(kind, side, fill, D, hi, lo, swh, swl)
            assert np.allclose(v, fill - side * k * D)
    # F050 is the SA stop of s3as
    assert np.allclose(AT.stop_levels("F050", 1, fill, D, hi, lo, swh, swl), [ST.stop_level("SA", 1, f, d, {}) for f, d in zip(fill, D)])


# ------------------------------------------------------------------------------------------ stops, long and short, gaps
def test_long_stop_short_stop_on_the_ask_and_gap_fills():
    t, o, h, l, c, sp = flat()
    l[6] = 98.0
    assert run(o, h, l, c, sp, 2, 20, 1, 99.0)[:3] == (6, 99.0, AT.X_STOP)
    t, o, h, l, c, sp = flat()
    h[5] = 100.9                                              # ask high 101.1 >= 101
    assert run(o, h, l, c, sp, 2, 20, -1, 101.0)[:3] == (5, 101.0, AT.X_STOP)
    h[5] = 100.7                                              # ask high 100.9 < 101
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 101.0)
    assert (j, rs) == (20, AT.X_TIME) and px == pytest.approx(100.2)
    o[9], h[9], l[9], c[9] = 103.0, 103.5, 102.5, 103.0       # gap over the short stop at the reopening: fills at the ask open
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 101.0)
    assert (j, rs) == (9, AT.X_GAP) and px == pytest.approx(103.2)
    t, o, h, l, c, sp = flat()
    o[9], h[9], l[9], c[9] = 97.0, 97.5, 96.5, 97.0
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, 1, 99.0)
    assert (j, px, rs) == (9, 97.0, AT.X_GAP)


# ------------------------------------------------------------------------------------------ targets
def test_long_target_hit_by_the_bid_high_and_gap_in_favour_fills_at_the_open():
    t, o, h, l, c, sp = flat()
    h[7] = 102.0
    j, px, rs, am = run(o, h, l, c, sp, 2, 20, 1, 98.0, target=101.5)
    assert (j, px, rs, am) == (7, 101.5, AT.X_TARGET, 0)
    t, o, h, l, c, sp = flat()
    o[7], h[7], l[7], c[7] = 103.0, 103.5, 102.8, 103.0
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, 1, 98.0, target=101.5)
    assert (j, px, rs) == (7, 103.0, AT.X_TARGET)


def test_short_target_is_hit_by_the_ask_not_the_bid():
    t, o, h, l, c, sp = flat()
    l[7] = 98.6                                               # bid low 98.6, ask low 98.8
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 102.0, target=98.7)
    assert rs == AT.X_TIME                                    # ask low 98.8 > target 98.7: not hit
    l[7] = 98.4                                               # ask low 98.6 <= 98.7
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 102.0, target=98.7)
    assert (j, rs) == (7, AT.X_TARGET) and px == pytest.approx(98.7)
    o[8], h[8], l[8], c[8] = 97.0, 97.3, 96.8, 97.0           # gap in favour: fills at the ask open
    l[7] = 99.5
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 102.0, target=98.7)
    assert (j, rs) == (8, AT.X_TARGET) and px == pytest.approx(97.2)


def test_stop_counts_before_target_in_one_bar_and_the_ambiguous_bar_is_flagged():
    t, o, h, l, c, sp = flat()
    h[6], l[6] = 103.0, 97.0                                  # both reached in the same bar
    j, px, rs, am = run(o, h, l, c, sp, 2, 20, 1, 98.0, target=102.0)
    assert (j, px, rs, am) == (6, 98.0, AT.X_STOP, 1)
    j, px, rs, am = run(o, h, l, c, sp, 2, 20, -1, 102.0, target=98.0)       # short: ask high 103.2 >= 102, ask low 97.2 <= 98
    assert (j, px, rs, am) == (6, 102.0, AT.X_STOP, 1)
    t, o, h, l, c, sp = flat()
    l[6] = 97.0                                               # stop only: not ambiguous
    assert run(o, h, l, c, sp, 2, 20, 1, 98.0, target=102.0)[3] == 0


# ------------------------------------------------------------------------------------------ break-even
def up_series(price=100.6, n=30, spread=0.2):
    t = T0 + MIN * np.arange(n, dtype=np.int64)
    o = np.full(n, price)
    return t, o.copy(), o + 0.4, o - 0.1, o.copy(), np.full(n, spread)          # lows stay above the fill 100.2 and the stop 98


def test_break_even_activates_after_a_close_and_acts_from_the_next_bar():
    t, o, h, l, c, sp = up_series()
    fill = 100.2
    c[2:5] = 100.6                                            # 0.4 in profit: below the 0.5 trigger
    c[5] = 100.8                                              # bar 5 closes 0.6 in profit: trigger
    l[5] = 99.0                                               # bar 5 itself trades below the fill: no exit, the break-even stop is not active yet (initial stop 98)
    l[6] = 100.1                                              # bar 6 opens at 100.6 and trades down through the fill
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, 1, 98.0, be=0.5, fill=fill)
    assert (j, rs) == (6, AT.X_BE) and px == pytest.approx(fill)               # exit at the break-even price, in the bar AFTER the activation bar
    o[6] = 100.0                                              # gap through the break-even stop
    h[6], l[6] = 100.1, 99.9
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, 1, 98.0, be=0.5, fill=fill)
    assert (j, rs) == (6, AT.X_BEGAP) and px == pytest.approx(100.0)


def test_break_even_not_activated_below_the_trigger_and_never_loosens():
    t, o, h, l, c, sp = up_series()
    c[2:] = 100.69                                            # 0.49 in profit, never 0.5
    l[6] = 100.1
    assert run(o, h, l, c, sp, 2, 20, 1, 98.0, be=0.5, fill=100.2)[2] == AT.X_TIME
    l[6] = 100.5
    c[2:] = 101.0                                             # profit 0.8: trigger; but the stop (100.4) is already tighter than the fill 100.2 -> it stays
    l[8] = 100.3
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, 1, 100.4, be=0.25, fill=100.2)
    assert (j, rs) == (8, AT.X_STOP) and px == pytest.approx(100.4)
    # short mirror: stop 99.8 below the fill 100.0 stays
    t, o, h, l, c, sp = up_series(price=99.0)
    c[2:] = 98.5
    h[8] = 99.9                                               # ask high 100.1 >= 99.8
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 99.8, be=0.25, fill=100.0)
    assert (j, rs) == (8, AT.X_STOP) and px == pytest.approx(99.8)


def test_break_even_entry_bar_close_counts_and_short_uses_the_ask_for_the_stop():
    t, o, h, l, c, sp = up_series(price=99.0)                 # short fill 100.0 (explicit); bars trade around 99
    h[:] = 99.5
    c[2] = 99.0                                               # the entry bar closes 1.0 in profit: trigger 0.5
    h[3] = 99.8                                               # ask high 100.0 >= break-even stop 100.0
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 102.0, be=0.5, fill=100.0)
    assert (j, rs) == (3, AT.X_BE) and px == pytest.approx(100.0)
    h[3] = 99.7                                               # ask high 99.9 < 100.0: stays open
    assert run(o, h, l, c, sp, 2, 20, -1, 102.0, be=0.5, fill=100.0)[2] == AT.X_TIME
    o[3], h[3] = 100.0, 100.3                                 # opens at 100.0 (ask 100.2) above the break-even stop: gap, fills at the ask open
    j, px, rs, _ = run(o, h, l, c, sp, 2, 20, -1, 102.0, be=0.5, fill=100.0)
    assert (j, rs) == (3, AT.X_BEGAP) and px == pytest.approx(100.2)


def test_break_even_levels_0_25_and_0_5():
    t, o, h, l, c, sp = up_series()
    c[2:] = 100.5                                             # 0.3 in profit: triggers 0.25 but not 0.5
    l[5] = 100.1
    r25 = run(o, h, l, c, sp, 2, 20, 1, 98.0, be=0.25, fill=100.2)
    r50 = run(o, h, l, c, sp, 2, 20, 1, 98.0, be=0.5, fill=100.2)
    assert (r25[0], r25[2]) == (5, AT.X_BE)
    assert r50[2] == AT.X_TIME


# ------------------------------------------------------------------------------------------ bars after the exit do not matter
def test_bars_after_the_exit_do_not_change_a_trade():
    rng = np.random.default_rng(3)
    t, o, h, l, c, sp = flat(60)
    o = 100 + np.cumsum(rng.normal(0, 0.1, 60))
    c = o + rng.normal(0, 0.05, 60)
    h = np.maximum(o, c) + 0.1
    l = np.minimum(o, c) - 0.1
    for side in (1, -1):
        base = run(o, h, l, c, sp, 2, 40, side, 100 - side * 1.5, target=100 + side * 1.0, be=0.3)
        j = base[0]
        o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
        o2[j + 1:] += 50
        h2[j + 1:] += 50
        l2[j + 1:] -= 50
        c2[j + 1:] -= 50
        if base[2] == AT.X_TIME:
            continue
        assert run(o2, h2, l2, c2, sp, 2, 40, side, 100 - side * 1.5, target=100 + side * 1.0, be=0.3) == base


def test_simulate_at_r_in_units_of_the_stop_distance_and_zero_cost():
    n = 400
    t, o, h, l, c, sp = flat(n)
    E = n - 1
    o[E] = 101.0
    tab = pd.DataFrame({"status": ["ok"], "e": [E - 1], "xC": [E], "D": [2.0], "ses_hi": [100.5], "ses_lo": [99.5], "sw_hi": [np.nan], "sw_lo": [np.nan]})
    net = AT.simulate_at(o, h, l, c, sp, 0.0, tab, "F050", 0.0, 0.0, 1)
    zero = AT.simulate_at(o, h, l, c, np.zeros(n), 0.0, tab, "F050", 0.0, 0.0, 1)
    assert net["dist"][0] == pytest.approx(1.0) and net["fill"][0] == pytest.approx(100.2)
    assert net["R"][0] == pytest.approx(0.8) and zero["R"][0] == pytest.approx(1.0)
    # equals the s3as simulation for the same stop (SA = 0.5 D)
    ref = ST.simulate(o, h, l, sp, 0.0, tab.assign(xO=[E]), "SA", "XC", 1)
    assert ref["R"][0] == pytest.approx(net["R"][0])
    # target: 1.0 D = 2.0 above the fill is never reached; 0.5 D = 1.0 above 100.2 = 101.2: high 100.5, not reached
    t2 = AT.simulate_at(o, h, l, c, sp, 0.0, tab, "F100", 0.5, 0.0, 1)
    assert t2["reason"][0] == AT.X_TIME
    h[E - 1] = 101.5
    t3 = AT.simulate_at(o, h, l, c, sp, 0.0, tab, "F100", 0.5, 0.0, 1)
    assert t3["reason"][0] == AT.X_TARGET and t3["R"][0] == pytest.approx((101.2 - 100.2) / 2.0)
    bad = tab.assign(ses_hi=99.0)
    r = AT.simulate_at(o, h, l, c, sp, 0.0, bad, "SS", 0.0, 0.0, -1)
    assert not r["valid"][0] and np.isnan(r["R"][0])


# ------------------------------------------------------------------------------------------ MFE / MAE, locations, first passage
def path_case(side=1, ref=100.0):
    """entry session bars 0..9 (E = 9), next session 10..29 (nS = 10), exit x = 28; first hour = bars 10..69 (all of them with 1-minute bars): use a gap in time so that 'later' exists."""
    n = 30
    t = T0 + MIN * np.arange(n, dtype=np.int64)
    t[10:] += 600 * MIN                                       # a break of 10 hours between the sessions
    t[10 + 15:] += 120 * MIN                                  # a 2-hour hole inside the next session: bars 25.. are 'later'
    o = np.full(n, 100.0)
    h = o + 0.1
    l = o - 0.1
    return t, o, h, l


def pstat(t, o, h, l, side, ref, up=(0.5,), dn=(0.5,), e=2, x=28):
    return AT.path_stats(h, l, o, t, e, x, 10, 9, side, ref, np.array(up), np.array(dn))


def test_mfe_mae_and_location_classes():
    t, o, h, l = path_case()
    h[5] = 101.0                                              # extreme favourable before the close
    l[12] = 98.0                                              # extreme adverse in the first hour
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert (mfe, mae) == (pytest.approx(1.0), pytest.approx(2.0)) and (lm, la) == (0, 2)
    # gap at the reopening: the open of bar nS is the adverse extreme (nothing lower afterwards, the bar's own low equals its open)
    t, o, h, l = path_case()
    o[10:], h[10:], l[10:] = 98.0, 98.2, 98.0
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert la == 1 and mae == pytest.approx(2.0)
    # the bar's own low goes further than its open: first hour
    l[10] = 97.9
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert la == 2 and mae == pytest.approx(2.1)
    # a 'later' extreme: after the first hour
    t, o, h, l = path_case()
    h[27] = 103.0
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert lm == 3 and mfe == pytest.approx(3.0)
    # exit point open as extreme
    t, o, h, l = path_case()
    o[28] = 105.0
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert lm == 3 and mfe == pytest.approx(5.0)


def test_gap_beats_the_first_bar_range_when_equal_and_loses_when_the_bar_goes_further():
    t, o, h, l = path_case()
    o[10], h[10], l[10] = 102.0, 102.0, 101.0                 # high equals the open: tie -> gap
    h[11:] = 100.1
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert lm == 1 and mfe == pytest.approx(2.0)
    h[10] = 102.5
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0)
    assert lm == 2 and mfe == pytest.approx(2.5)


def test_short_path_mirror():
    t, o, h, l = path_case()
    l[5] = 99.0
    h[12] = 102.0
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, -1, 100.0)
    assert mfe == pytest.approx(1.0) and lm == 0 and mae == pytest.approx(2.0) and la == 2


def test_first_passage_up_down_neither_and_tie():
    t, o, h, l = path_case()
    h[4] = 100.6                                              # +0.5 in bar 4
    l[6] = 99.4                                               # -0.5 in bar 6
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0, up=(0.5, 5.0), dn=(0.5, 5.0))
    out, amb = AT.passage_outcome(fu[None, :], fd[None, :])
    assert out[0, 0, 0] == 1 and amb[0, 0, 0] == 0            # +0.5 before -0.5
    assert out[0, 1, 1] == 0                                  # neither +5 nor -5
    assert out[0, 0, 1] == 1                                  # +0.5 reached, -5 never
    assert out[0, 1, 0] == 2                                  # -0.5 reached, +5 never
    # both in the same bar: adverse first, flagged
    t, o, h, l = path_case()
    h[4], l[4] = 100.6, 99.4
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0, up=(0.5,), dn=(0.5,))
    out, amb = AT.passage_outcome(fu[None, :], fd[None, :])
    assert out[0, 0, 0] == 2 and amb[0, 0, 0] == 1
    # the exit point counts: favourable reached only at the open of x
    t, o, h, l = path_case()
    o[28] = 100.7
    mfe, mae, lm, la, fu, fd = pstat(t, o, h, l, 1, 100.0, up=(0.5,), dn=(0.5,))
    assert fu[0] == 28 and fd[0] == AT.INF


def test_path_many_matches_path_stats_and_reference_price_matters():
    t, o, h, l = path_case()
    h[5] = 101.0
    D = np.array([2.0])
    args = (h, l, o, t, np.array([2]), np.array([28]), np.array([10]), np.array([9]), np.array([1]))
    m0 = AT.path_many(*args, np.array([100.0]), D, np.array([0.1, 0.5]), np.array([0.1, 0.5]), np.array([True]))
    m1 = AT.path_many(*args, np.array([100.2]), D, np.array([0.1, 0.5]), np.array([0.1, 0.5]), np.array([True]))
    assert m0[0][0] == pytest.approx(0.5) and m1[0][0] == pytest.approx(0.4)      # 1.0/2 and 0.8/2
    assert m0[1][0] == pytest.approx(0.05) and m1[1][0] == pytest.approx(0.15)    # 0.1/2 and 0.3/2


def test_changing_bars_after_the_entry_does_not_change_the_entry_inputs():
    # everything at the entry (D, stop levels, fill) is built from bars before the entry bar: the levels() function of s3as is reused; check once more for the 3at stop vector
    t, o, h, l, c, sp = flat(60)
    S, e = 0, 40
    lv1 = ST.levels(h, l, o, S, e)
    h2, l2 = h.copy(), l.copy()
    h2[e:] += 5
    l2[e:] -= 5
    lv2 = ST.levels(h2, l2, o, S, e)
    assert lv1["ses_hi"] == lv2["ses_hi"] and lv1["ses_lo"] == lv2["ses_lo"]


# ------------------------------------------------------------------------------------------ population, frames, benchmark
class FakeSym:
    def __init__(self, n1=400, n2=400, gap=1000):
        t1 = T0 + MIN * np.arange(n1, dtype=np.int64)
        t2 = t1[-1] + gap * MIN + MIN * np.arange(n2, dtype=np.int64)
        self.t = np.r_[t1, t2]
        n = n1 + n2
        self.o = np.full(n, 100.0)
        self.h = self.o + 0.5
        self.l = self.o - 0.5
        self.c = self.o.copy()
        self.sp = np.full(n, 0.2)
        self.zero = np.zeros(n)
        self.comm = 0.0
        self.sym = "Cocoa"
        e = n1 - 2
        self.pop = pd.DataFrame({"q": [0], "part": ["A"], "year": [2018], "large": [True], "DC": [1], "D": [2.0], "e": [e], "nS": [n1], "E": [n1 - 1], "xC": [n - 6], "status": ["ok"],
                                 "ses_hi": [100.5], "ses_lo": [99.5], "sw_hi": [np.nan], "sw_lo": [np.nan]})


def test_with_and_against_are_opposite_sides_with_their_own_fills_and_stops():
    from research.p3_settle import at_part2lib as P2
    sd = FakeSym()
    sd.o[400:] = 101.5                                        # the next session reopens 1.5 higher, flat afterwards
    sd.h[400:], sd.l[400:], sd.c[400:] = 101.6, 101.4, 101.5
    f = P2.simulate_symbol(sd, sd.pop)
    w = f[(f["kind"] == "with") & (f["stop"] == "F150") & (f["target"] == "T0") & (f["be"] == "B0")].iloc[0]
    a = f[(f["kind"] == "against") & (f["stop"] == "F150") & (f["target"] == "T0") & (f["be"] == "B0")].iloc[0]
    assert (w["side"], a["side"]) == (1, -1)
    # long: ask 100.2 -> exit bid 101.5: +1.3 = 0.65 D; the stop at 100.2 - 3.0 is never hit.  short: bid 100.0 -> ask exit 101.7: -1.7 = 0.85 D against the stop at 100 + 3.0
    assert w["D_net"] == pytest.approx(1.3 / 2.0) and w["D_zero"] == pytest.approx(1.5 / 2.0)
    assert a["D_net"] == pytest.approx(-1.7 / 2.0) and a["D_zero"] == pytest.approx(-1.5 / 2.0)
    assert w["R_net"] == pytest.approx(1.3 / 3.0) and a["R_net"] == pytest.approx(-1.7 / 3.0)
    assert w["R_altL"] == pytest.approx(w["R_net"]) and w["R_altS"] == pytest.approx(a["R_net"])        # the same session on both sides
    assert len(f) == 84 * 2                                   # 84 rule combinations x with / against (this session is valid for all of them)


def test_large_flag_and_population_rules():
    from research.p3_settle import at_part1lib as P1
    tab = pd.DataFrame({"status": ["ok", "ok", "ok", "short", "ok"], "DC": [1, -1, 0, 1, 1], "cluster": [0.3, -0.29, 0.5, 1.0, np.nan], "D": [2.0, 2.0, 2.0, 2.0, 2.0]})
    sd = type("S", (), {"tab": tab})()
    p = P1.population(sd)
    assert list(p["large"]) == [True, False, False]           # |0.3| / 2 = 0.15 counts, 0.145 does not, an undefined cluster is not large; DC = 0 and short sessions are out


def test_random_benchmark_beats_a_definition_that_picks_the_better_side_and_not_a_blind_one():
    from research.p3_settle import at_part2lib as P2
    rng = np.random.default_rng(5)
    n = 400
    rl = rng.normal(0, 1, n)
    rs = -rl + rng.normal(0, 0.1, n)
    side = np.where(rl > rs, 1, -1)                           # hindsight side: the definition always picks the better one
    base = {"symbol": "Cocoa", "kind": "with", "stop": "SW", "target": "T0", "be": "B0", "part": "A", "large": True, "t_entry": 1500000000 + 86400 * np.arange(n), "R_altL": rl, "R_altS": rs}
    good = pd.DataFrame({**base, "side": side})
    blind = pd.DataFrame({**base, "side": np.where(rng.random(n) < 0.5, 1, -1)})
    for fr_df, expect in ((good, True), (blind, False)):
        fr = {("SW", "T0", "B0", "with"): fr_df}
        rb = P2.benchmark_one(fr, "with", "all", "SW", "T0", "B0", "cocoa", 100, 7)
        obs_r = np.where(fr_df["side"] > 0, rl, rs)
        from research.p3_search import mining as M
        t, w, m = M.weekly_t_events(M.week_index(fr_df["t_entry"].to_numpy()), obs_r)
        row = P2.percentile_row({"mean_A": m, "t_A": t, "mean_B": np.nan, "t_B": np.nan}, rb)
        assert row["beats_random_partA"] == expect
