# -*- coding: utf-8 -*-
"""Hand-made bar tests of the s3y build (programme v1.33): event at the K x A edge, the 3-bar limit, the re-arm rule, each retrace level, FADE-1 confirmation, limit fills,
cancellation by the 1 A excess, stops and targets on the screening kernel, mirror symmetry, no look-ahead (twin series)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_impulse import descriptive as DS  # noqa: E402
from research.p3_impulse import events as EV  # noqa: E402
from research.p3_impulse import signals as SG  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402


def flat(n, p=100.0):
    """n bars with true range exactly 1: A = ATR(14) = 1.0 from bar 13 on."""
    return [(p, p + 0.5, p - 0.5, p)] * n


def arrays(bars):
    a = np.array(bars, float)
    return a[:, 0].copy(), a[:, 1].copy(), a[:, 2].copy(), a[:, 3].copy()


def evs(bars, k=2, side=1):
    o, h, l, c = arrays(bars)
    atr = EV.atr14(h, l, c)
    return EV.find_events(o, h, l, c, atr, k, side), atr


def up_bar(o, move, wick_lo=0.0, wick_hi=0.0):
    """bar that closes `move` above its open with the given wicks; true range = move + wicks."""
    return (o, o + move + wick_hi, o - wick_lo, o + move)


def test_atr_of_flat_bars_is_one():
    o, h, l, c = arrays(flat(30))
    a = EV.atr14(h, l, c)
    assert np.isnan(a[:13]).all() and np.allclose(a[13:], 1.0)


def test_event_exactly_at_k_times_a():
    e, _ = evs(flat(20) + [up_bar(100, 2.0)], k=2)
    assert list(e["i"]) == [20] and e["A"][0] == pytest.approx(1.0)
    e, _ = evs(flat(20) + [up_bar(100, 1.999)], k=2)
    assert len(e["i"]) == 0
    e3, _ = evs(flat(20) + [up_bar(100, 2.0)], k=3)
    assert len(e3["i"]) == 0                       # K = 3 needs 3 A


def test_a_is_the_atr_of_the_bar_before_the_run_not_of_the_event_bar():
    # first bar of the run is large (true range 3): A for the event is still 1.0 (bar before the run)
    bars = flat(20) + [up_bar(100, 1.0, 0.0, 0.0), up_bar(101, 1.2)]
    e, atr = evs(bars, k=2)
    assert list(e["i"]) == [21] and list(e["i0"]) == [20] and e["A"][0] == pytest.approx(1.0) and atr[21] > 1.0


def test_run_is_one_to_three_bars_only():
    e, _ = evs(flat(20) + [up_bar(100, 0.7), up_bar(100.7, 0.7), up_bar(101.4, 0.7)], k=2)          # 3 bars, 2.1 >= 2 at the third
    assert list(e["i"]) == [22]
    e, _ = evs(flat(20) + [up_bar(100, 0.55)] * 1 + [up_bar(100.55, 0.55), up_bar(101.1, 0.55), up_bar(101.65, 0.55)], k=2)          # 4 bars of 0.55: 2.2 only at the 4th
    assert len(e["i"]) == 0


def test_event_at_the_first_bar_that_reaches_the_threshold():
    e, _ = evs(flat(20) + [up_bar(100, 1.0), up_bar(101, 1.5), up_bar(102.5, 3.0)], k=2)
    assert list(e["i"]) == [21] and list(e["i0"]) == [20]            # 2.5 >= 2 at the second bar; the third bar gives no second event


def test_a_bar_that_does_not_close_above_its_open_ends_the_run():
    e, _ = evs(flat(20) + [up_bar(100, 1.0), (101.0, 101.7, 100.8, 101.0), up_bar(101.0, 1.5)], k=2)          # the doji between: the run restarts at bar 22 with only 1.5
    assert len(e["i"]) == 0


def test_rearm_needs_a_bar_that_closed_below_its_open():
    big = lambda o: up_bar(o, 2.5)          # noqa: E731
    bars = flat(20) + [big(100), big(102.5)]                   # event at 20; bar 21 continues the same streak: no second event
    assert list(evs(bars)[0]["i"]) == [20]
    bars = flat(20) + [big(100), (102.5, 102.9, 102.1, 102.5), big(102.5)]          # a doji does not re-arm
    assert list(evs(bars)[0]["i"]) == [20]
    bars = flat(20) + [big(100), (102.5, 102.9, 101.9, 102.0), big(102.0)]          # a bar closing below its open re-arms
    assert list(evs(bars)[0]["i"]) == [20, 22]


def test_event_table_run_high_origin_and_zone():
    bars = flat(20) + [(100.0, 100.9, 99.7, 100.8), (100.8, 102.6, 100.7, 102.4)]          # event at the second bar: 102.4 - 100 = 2.4 >= 2
    e, _ = evs(bars)
    assert list(e["i"]) == [21]
    assert e["run_ext"][0] == pytest.approx(102.6) and e["origin"][0] == 100.0 and e["zone_end"][0] == pytest.approx(99.7)          # run high up to the event bar; zone low..origin


def test_run_high_does_not_include_bars_after_the_event():
    bars = flat(20) + [up_bar(100, 2.0, 0.0, 0.1), (102.0, 105.0, 101.9, 102.1)]
    e, _ = evs(bars)
    assert e["run_ext"][0] == pytest.approx(102.1)


def test_mirror_symmetry_of_events_and_signals():
    up = flat(20) + [up_bar(100, 2.4, 0.2, 0.1)] + [(102.4, 102.6, 101.6, 101.9), (101.9, 102.0, 100.9, 101.0), (101.0, 101.2, 100.4, 100.6), (100.6, 100.7, 99.9, 100.0)] + flat(10, 100.0)
    mir = [(400 - o, 400 - l, 400 - h, 400 - c) for (o, h, l, c) in up]
    eu, _ = evs(up, side=1)
    em, _ = evs(mir, side=-1)
    assert list(eu["i"]) == list(em["i"]) and np.allclose(eu["A"], em["A"])
    assert eu["run_ext"][0] == pytest.approx(400 - em["run_ext"][0]) and eu["origin"][0] == pytest.approx(400 - em["origin"][0]) and eu["zone_end"][0] == pytest.approx(400 - em["zone_end"][0])
    refs = {}
    for bars, side, evt in ((up, 1, eu), (mir, -1, em)):
        o, h, l, c = arrays(bars)
        hr = np.zeros(len(o), int)
        for d in SG.definitions():
            if d[0] != 2 or d[1] != "none":
                continue
            sg, _ = SG.build_signals(d, {k: v for k, v in evt.items()}, o, h, l, c, hr)
            if side == 1:
                refs[d] = sg
                continue
            ref = refs[d]
            assert (sg is None) == (ref is None)
            if sg is None:
                continue
            assert list(sg["i_sig"]) == list(ref["i_sig"]) and list(sg["side"]) == list(-ref["side"])
            assert np.allclose(sg["stop_price"], 400 - ref["stop_price"])
            assert np.allclose(np.nan_to_num(sg["entry_price"], nan=0.0), np.where(np.isnan(ref["entry_price"]), 0.0, 400 - ref["entry_price"]))
            assert np.allclose(np.nan_to_num(sg["natural_target"], nan=0.0), np.where(np.isnan(ref["natural_target"]), 0.0, 400 - ref["natural_target"]))
    assert len(refs) == 8 and sum(v is not None for v in refs.values()) >= 6


def test_no_look_ahead_twin_series():
    rng = np.random.default_rng(3)
    n = 800
    c = 100 + np.cumsum(rng.normal(0, 0.9, n))
    o = np.concatenate([[100.0], c[:-1]]) + rng.normal(0, 0.1, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.2, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.2, n))
    atr = EV.atr14(h, l, c)
    full = {(k, s): EV.find_events(o, h, l, c, atr, k, s) for k in (2, 3) for s in (1, -1)}
    assert sum(len(v["i"]) for v in full.values()) > 10
    cut = 500
    o2, h2, l2, c2 = (a.copy() for a in (o, h, l, c))
    rs = np.random.default_rng(9)
    o2[cut + 1:], h2[cut + 1:], l2[cut + 1:], c2[cut + 1:] = (a[cut + 1:] + rs.normal(0, 5, n - cut - 1) for a in (o, h, l, c))          # different future
    atr2 = EV.atr14(h2, l2, c2)
    for (k, s), v in full.items():
        v2 = EV.find_events(o2, h2, l2, c2, atr2, k, s)
        a = v["i"][v["i"] <= cut]
        b = v2["i"][v2["i"] <= cut]
        assert list(a) == list(b)
        m = v["i"] <= cut
        assert np.allclose(v["run_ext"][m], v2["run_ext"][v2["i"] <= cut]) and np.allclose(v["A"][m], v2["A"][v2["i"] <= cut])
    # truncated series: the same events up to the cut
    atr3 = EV.atr14(h[:cut + 1], l[:cut + 1], c[:cut + 1])
    for (k, s), v in full.items():
        v3 = EV.find_events(o[:cut + 1], h[:cut + 1], l[:cut + 1], c[:cut + 1], atr3, k, s)
        assert list(v["i"][v["i"] <= cut]) == list(v3["i"])


def ev_arrays(bars, k=2):
    o, h, l, c = arrays(bars)
    atr = EV.atr14(h, l, c)
    parts = [EV.find_events(o, h, l, c, atr, k, s) for s in (1, -1)]
    ev = {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}
    order = np.argsort(ev["i"], kind="stable")
    return {key: v[order] for key, v in ev.items()}, (o, h, l, c)


def test_retrace_levels_bars_excess_and_before_flag():
    # run: open 100, bar closes 103, high 103.2, low of the first bar 99.8; A = 1; D = 3.2
    run = [(100.0, 103.2, 99.8, 103.0)]
    after = [(103.0, 103.3, 102.9, 103.0),          # bar +1: excess 0.1 A
             (103.0, 103.1, 102.5, 102.6),          # +2: low 102.5 (not yet 38.2% = 101.9776)
             (102.6, 102.7, 101.95, 102.0),         # +3: low 101.95 <= 101.9776: 38.2% reached
             (102.0, 102.1, 101.5, 101.6),          # +4: low 101.5 <= 101.6 (50% level 101.6)
             (101.6, 101.7, 101.0, 101.1),          # +5: 61.8% level = 103.2 - 1.9776 = 101.2224: low 101.0 reached
             (101.1, 101.2, 99.9, 100.0)]          # +6: 100% (origin 100.0): low 99.9
    bars = flat(20) + run + after + flat(70, 100.0)
    ev, (o, h, l, c) = ev_arrays(bars)
    assert list(ev["i"]) == [20] and ev["run_ext"][0] == pytest.approx(103.2)
    tab = DS.retrace_table(h, l, c, {"i": ev["i"], "A": ev["A"], "R": ev["run_ext"], "O": ev["origin"]}, {(w, q): np.array([]) for w in range(4) for q in range(4)}, np.zeros(1, int))
    bars_of = {lev: int(tab["bars_64_%d" % int(round(lev * 1000))][0]) for lev in DS.LEVELS}
    assert bars_of == {0.382: 3, 0.5: 4, 0.618: 5, 1.0: 6}
    assert all(bool(tab["all_8_%d" % int(round(lev * 1000))][0]) for lev in DS.LEVELS)
    assert tab["exc_8_1000"][0] == pytest.approx(0.1)             # the largest excess over the run high before / at the reach bar: 103.3 - 103.2 = 0.1 A
    assert bool(tab["before_8_1000"][0])                         # never above 103.2 + 0.5 A = 103.7


def test_retrace_before_flag_is_false_when_price_exceeds_the_run_high_by_half_an_a_first():
    run = [(100.0, 103.2, 99.8, 103.0)]
    after = [(103.0, 103.9, 103.0, 103.8), (103.8, 103.9, 99.9, 100.0)]          # high 103.9 > 103.2 + 0.5: exceeded first; the origin is reached on bar +2
    ev, (o, h, l, c) = ev_arrays(flat(20) + run + after + flat(70))
    tab = DS.retrace_table(h, l, c, {"i": ev["i"], "A": ev["A"], "R": ev["run_ext"], "O": ev["origin"]}, {(w, q): np.array([]) for w in range(4) for q in range(4)}, np.zeros(1, int))
    assert bool(tab["all_8_1000"][0]) and not bool(tab["before_8_1000"][0])
    assert tab["exc_8_1000"][0] == pytest.approx(0.7)
    # the exceeding bar that also reaches the level counts as NOT before (order inside a bar unknown)
    after2 = [(103.0, 103.9, 99.9, 100.0)]
    ev, (o, h, l, c) = ev_arrays(flat(20) + run + after2 + flat(70))
    tab = DS.retrace_table(h, l, c, {"i": ev["i"], "A": ev["A"], "R": ev["run_ext"], "O": ev["origin"]}, {(w, q): np.array([]) for w in range(4) for q in range(4)}, np.zeros(1, int))
    assert bool(tab["all_8_1000"][0]) and not bool(tab["before_8_1000"][0])


def test_control_share_counts_falls_of_at_least_the_same_number_of_a():
    tabs = {(w, q): np.sort(np.array([0.5, 1.0, 1.5, 2.0])) for w in range(4) for q in range(4)}
    run = [(100.0, 103.2, 99.8, 103.0)]
    ev, (o, h, l, c) = ev_arrays(flat(20) + run + flat(80, 103.0))
    tab = DS.retrace_table(h, l, c, {"i": ev["i"], "A": ev["A"], "R": ev["run_ext"], "O": ev["origin"]}, tabs, np.zeros(1, int))
    # 100% level = 100: the price falls (103.0 - 100.0) / 1 = 3 A: no control case falls that far
    assert tab["ctrl_8_1000"][0] == pytest.approx(0.0)
    # 61.8% level = 101.2224: 1.7776 A: two of four control cases (2.0 and 1.5? 1.5 < 1.7776) -> only 2.0
    assert tab["ctrl_8_618"][0] == pytest.approx(0.25)
    # 38.2% level = 101.9776: 1.0224 A: cases 1.5 and 2.0
    assert tab["ctrl_8_382"][0] == pytest.approx(0.5)


# ---------------------------------------------------------------- signals and kernel
def run_def(bars, name, **kw):
    ev, (o, h, l, c) = ev_arrays(bars)
    d = (2, "none", name)
    sg, n_scope = SG.build_signals(d, ev, o, h, l, c, np.zeros(len(o), int))
    if sg is None:
        return None, None, ev
    n = len(o)
    res = core.run_arrays(o, h, l, c, np.zeros(n), np.ones(n, bool), np.full(n, np.nan), np.full(n, np.nan), sg, SG.exit_of(name))
    return sg, res, ev


RUN = [(100.0, 103.2, 99.8, 103.0)]          # run high 103.2, origin 100.0, first-bar low 99.8, D = 3.2, A = 1


def test_fade0_stop_target_and_fill():
    after = [(102.9, 103.0, 102.0, 102.1), (102.1, 102.2, 101.0, 101.5), (101.5, 101.6, 101.3, 101.4)] + flat(70, 101.4)
    sg, res, ev = run_def(flat(20) + RUN + after, "FADE0-T50")
    assert list(sg["side"]) == [-1] and sg["stop_price"][0] == pytest.approx(103.2 + 0.25) and sg["natural_target"][0] == pytest.approx(101.6)
    assert res.status[0] == core.ST_OK and res.fill[0] == pytest.approx(102.9)           # sell at the open of the bar after the event (bid, zero spread)
    assert res.exit_px[0] == pytest.approx(101.6) and res.reason[0] == core.RS_TARGET and res.i_exit[0] == 22
    gross = -1 * (res.exit_px[0] - res.fill[0]) / res.dist[0]
    assert gross == pytest.approx((102.9 - 101.6) / (103.45 - 102.9))


def test_fade0_floor_half_a_when_the_stop_is_closer():
    after = [(103.3, 103.35, 103.0, 103.1)] + flat(70, 103.1)          # fill 103.3: the stop 103.45 is 0.15 A away: moved to 0.5 A = 103.8
    sg, res, ev = run_def(flat(20) + RUN + after, "FADE0-T100")
    assert res.status[0] == core.ST_OK and res.floored[0] and res.dist[0] == pytest.approx(0.5)


def test_fade0_skip_above_four_a():
    big = [(100.0, 111.0, 99.8, 110.0)]          # run of 10 A: stop = high + 0.25; open of the next bar 110: distance 1.25 -> fine; use a gap down open far below the stop
    after = [(104.0, 104.5, 103.0, 103.5)] + flat(70, 103.5)          # open 104.0, stop 111.25: 7.25 A > 4 A: skipped
    sg, res, ev = run_def(flat(20) + big + after, "FADE0-T100")
    assert res.status[0] == core.ST_FAR


def test_fade1_confirmation_within_four_bars_and_entry_at_the_next_open():
    after = [(103.0, 103.1, 102.6, 102.9), (102.9, 103.0, 102.7, 102.8), (102.8, 102.85, 102.0, 102.2), (102.2, 102.3, 101.9, 102.0)] + flat(70, 102.0)
    # bar +1 low 102.6, bar +2 closes 102.8 (> 102.6), bar +3 closes 102.2 < low of bar +2 (102.7): confirmation at bar +3; entry at the open of bar +4 = 102.2
    sg, res, ev = run_def(flat(20) + RUN + after, "FADE1-T50")
    assert list(sg["i_sig"]) == [20 + 3] and res.fill[0] == pytest.approx(102.2)
    none = [(103.0, 103.1, 102.6, 102.9), (102.9, 103.2, 102.7, 103.0), (103.0, 103.2, 102.8, 103.1), (103.1, 103.2, 102.9, 103.0), (103.0, 103.1, 100.0, 100.5)] + flat(70, 100.5)
    sg, res, ev = run_def(flat(20) + RUN + none, "FADE1-T50")
    assert sg is None          # a close below the previous low only at bar +5: outside the four bars


def test_retest50_limit_fill_target_and_stop():
    after = [(103.0, 103.1, 102.5, 102.7), (102.7, 102.8, 101.5, 101.8), (101.8, 103.3, 101.7, 103.25)] + flat(70, 103.25)
    sg, res, ev = run_def(flat(20) + RUN + after, "RET50-TH")
    assert list(sg["side"]) == [1] and sg["entry_price"][0] == pytest.approx(101.6) and sg["stop_price"][0] == pytest.approx(99.8 - 0.25)          # limit at the half-way level
    assert res.status[0] == core.ST_OK and res.i_ent[0] == 22
    # bar +2 touches 101.5 <= 101.6: fill at 101.6 (limit; open 102.7 is above); in the fill bar the target does not count; bar +3 high 103.3 >= 103.2: target
    assert res.fill[0] == pytest.approx(101.6) and res.exit_px[0] == pytest.approx(103.2) and res.reason[0] == core.RS_TARGET and res.i_exit[0] == 23


def test_retest100_limit_is_the_top_of_the_origin_zone_and_2r_target():
    after = [(103.0, 103.1, 102.0, 102.2), (102.2, 102.3, 99.95, 100.5), (100.5, 102.9, 100.4, 102.8), (102.8, 106.0, 102.5, 105.9)] + flat(70, 105.9)
    sg, res, ev = run_def(flat(20) + RUN + after, "RET100-2R")
    assert sg["entry_price"][0] == pytest.approx(100.0) and sg["stop_price"][0] == pytest.approx(99.55)
    assert res.fill[0] == pytest.approx(100.0) and res.dist[0] == pytest.approx(0.5)          # distance 0.45 < 0.5 A: floor
    assert res.tgt_px[0] == pytest.approx(101.0) and res.exit_px[0] == pytest.approx(101.0) and res.reason[0] == core.RS_TARGET


def test_retest_is_cancelled_before_the_first_bar_that_trades_more_than_one_a_above_the_run_high():
    # bar +1 high 104.3 > 103.2 + 1 = 104.2: cancelled; bar +2 would touch the limit but the order is gone
    after = [(103.0, 104.3, 102.9, 104.0), (104.0, 104.1, 101.5, 101.8)] + flat(70, 101.8)
    sg, res, ev = run_def(flat(20) + RUN + after, "RET50-TH")
    assert sg["expire_bars"][0] == 0 and res.status[0] == core.ST_NOFILL
    # high exactly 104.2: not above, the order lives
    after = [(103.0, 104.2, 102.9, 104.0), (104.0, 104.1, 101.5, 101.8)] + flat(70, 101.8)
    sg, res, ev = run_def(flat(20) + RUN + after, "RET50-TH")
    assert sg["expire_bars"][0] == 32 and res.status[0] == core.ST_OK
    # a bar that touches the limit and exceeds R + 1 A in the same bar: not filled (decision y3)
    after = [(103.0, 103.1, 102.9, 103.0), (103.0, 104.5, 101.5, 102.0)] + flat(70, 102.0)
    sg, res, ev = run_def(flat(20) + RUN + after, "RET50-TH")
    assert sg["expire_bars"][0] == 1 and res.status[0] == core.ST_NOFILL


def test_retest_limit_is_valid_for_32_bars_only():
    sg, res, ev = run_def(flat(20) + RUN + flat(31, 103.0) + [(103.0, 103.1, 101.0, 101.5)] + flat(40, 101.5), "RET50-TH")          # touch at event + 32: filled
    assert res.status[0] == core.ST_OK
    sg, res, ev = run_def(flat(20) + RUN + flat(32, 103.0) + [(103.0, 103.1, 101.0, 101.5)] + flat(40, 101.5), "RET50-TH")          # touch at event + 33: expired
    assert res.status[0] == core.ST_NOFILL


def test_trade_is_closed_at_the_close_of_the_32nd_bar():
    after = [(102.9, 103.0, 102.5, 102.6)] + flat(60, 102.6)
    sg, res, ev = run_def(flat(20) + RUN + after, "FADE0-T100")
    assert res.status[0] == core.ST_OK and res.reason[0] == core.RS_TIME and res.i_exit[0] - res.i_ent[0] + 1 == 32


def test_definitions_are_32_and_named():
    ds = SG.definitions()
    assert len(ds) == 32 and len({SG.def_name(d) for d in ds}) == 32
    assert {d[0] for d in ds} == {2, 3} and {d[1] for d in ds} == {"none", "h07_17"}


def test_hour_filter_uses_the_event_bar_open_hour():
    bars = flat(20) + RUN + flat(40, 103.0)
    ev, (o, h, l, c) = ev_arrays(bars)
    for hr, keep in ((6, False), (7, True), (17, True), (18, False)):
        hours = np.full(len(o), hr)
        sg, n_scope = SG.build_signals((2, "h07_17", "FADE0-T50"), ev, o, h, l, c, hours)
        assert (sg is not None) == keep


def test_hour_windows():
    assert list(DS.hour_window([0, 6, 7, 12, 13, 18, 19, 23])) == [0, 0, 1, 1, 2, 2, 3, 3]


def test_retrace_horizons():
    run = [(100.0, 103.2, 99.8, 103.0)]
    after = [(103.0, 103.1, 102.6, 102.9)] * 9 + [(102.9, 103.0, 99.9, 100.0)] + flat(60, 100.0)          # the origin is reached at bar +10
    ev, (o, h, l, c) = ev_arrays(flat(20) + run + after)
    tab = DS.retrace_table(h, l, c, {"i": ev["i"], "A": ev["A"], "R": ev["run_ext"], "O": ev["origin"]}, {(w, q): np.array([]) for w in range(4) for q in range(4)}, np.zeros(1, int))
    assert not bool(tab["all_8_1000"][0]) and bool(tab["all_16_1000"][0]) and tab["bars_16_1000"][0] == 10 and tab["bars_8_1000"][0] == -1
    assert tab["exc_8_1000"][0] == pytest.approx(0.0)


def test_event_properties_on_a_random_series():
    rng = np.random.default_rng(11)
    n = 3000
    c = 100 + np.cumsum(rng.normal(0, 0.9, n))
    o = np.concatenate([[100.0], c[:-1]]) + rng.normal(0, 0.15, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.3, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.3, n))
    atr = EV.atr14(h, l, c)
    for k in (2, 3):
        for side in (1, -1):
            e = EV.find_events(o, h, l, c, atr, k, side)
            vo, vh, vl, vc = EV.view(o, h, l, c, side)
            assert len(e["i"]) > 20
            last = -1
            for i, i0, A in zip(e["i"], e["i0"], e["A"]):
                assert (vc[i0:i + 1] > vo[i0:i + 1]).all() and i - i0 + 1 <= 3 and not vc[i0 - 1] > vo[i0 - 1]
                assert A == pytest.approx(atr[i0 - 1]) and vc[i] - vo[i0] >= k * A - 1e-12
                assert all(vc[j] - vo[i0] < k * A for j in range(i0, i))          # the FIRST bar at which the threshold is met
                if last >= 0:
                    assert (vc[last + 1:i + 1] < vo[last + 1:i + 1]).any()          # re-armed by a bar that closed below its open since the previous event
                last = i
