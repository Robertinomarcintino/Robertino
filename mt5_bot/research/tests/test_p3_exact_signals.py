# -*- coding: utf-8 -*-
"""Entry / exit event helpers (brief section 3), the higher-timeframe layer (M11) and the no-look-ahead rule, on hand-made arrays and, for the truncation test, real discovery bars of one instrument."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import signals as S  # noqa: E402
from research.p3_exact import units as U  # noqa: E402

nan = np.nan


def idx(a):
    return list(np.nonzero(a)[0])


# ---------------------------------------------------------------------------------------------------------------------------------------------------- flip_events
def test_flip_events_become_plus_one_and_minus_one():
    lo, sh = S.flip_events([nan, 1, 1, 0, -1, -1, 1, 1, 0, 1])
    assert idx(lo) == [6, 9] and idx(sh) == [4]                          # 0 -> +1 on bar 9 counts; the first defined value (bar 1) does not


def test_flip_events_first_defined_value_and_gaps_are_no_event():
    lo, sh = S.flip_events([1, 1, 1])
    assert not lo.any() and not sh.any()
    lo, sh = S.flip_events([1, nan, 1, -1])
    assert not lo.any() and idx(sh) == [3]                               # a bar after an undefined one is not an event
    lo, sh = S.flip_events([nan, nan, -1, -1])
    assert not lo.any() and not sh.any()
    lo, sh = S.flip_events([0, 0, 1, 1, 1])
    assert idx(lo) == [2]                                                # a lasting state fires once, not on every bar
    assert S.flip_events([1])[0].shape == (1,) and S.flip_events([])[0].shape == (0,)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- marks
def test_mark_events_as_they_are():
    lo, sh = S.mark_events([0, 1, nan, 1.0], [True, False, False, False])
    assert idx(lo) == [1, 3] and idx(sh) == [0]
    lo, sh = S.mark_events(None, [0, 1])
    assert not lo.any() and idx(sh) == [1]
    with pytest.raises(ValueError):
        S.mark_events(None, None)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- agree_within
def pair(n, long=(), short=()):
    a, b = np.zeros(n, bool), np.zeros(n, bool)
    a[list(long)] = True
    b[list(short)] = True
    return a, b


def test_agree_within_the_event_is_on_the_later_bar_and_works_both_ways():
    n = 12
    a, b = pair(n, long=[3]), pair(n, long=[5])
    lo, sh = S.agree_within(a, b, 2)
    assert idx(lo) == [5] and not sh.any()
    lo, _ = S.agree_within(a, b, 1)
    assert idx(lo) == []                                                 # 2 bars apart, k = 1
    lo, _ = S.agree_within(b, a, 2)
    assert idx(lo) == [5]                                                # the other way round: same result
    lo, _ = S.agree_within(pair(n, long=[5]), pair(n, long=[3]), 2)      # b first, then a: the later bar again
    assert idx(lo) == [5]
    lo, _ = S.agree_within(pair(n, long=[4]), pair(n, long=[4]), 0)
    assert idx(lo) == [4]                                                # same bar


def test_agree_within_needs_the_same_direction_and_does_not_use_events_up():
    n = 12
    lo, sh = S.agree_within(pair(n, long=[3]), pair(n, short=[4]), 3)
    assert not lo.any() and not sh.any()
    lo, _ = S.agree_within(pair(n, long=[3]), pair(n, long=[4, 5]), 2)
    assert idx(lo) == [4, 5]                                             # one event of a pairs with both events of b (literal reading)
    lo, sh = S.agree_within(pair(n, long=[2], short=[7]), pair(n, long=[3], short=[9]), 2)
    assert idx(lo) == [3] and idx(sh) == [9]


def test_agree_within_rejects_bad_input():
    with pytest.raises(ValueError):
        S.agree_within(pair(5), pair(6), 1)
    with pytest.raises(ValueError):
        S.agree_within(pair(5), pair(5), -1)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- gate
def test_gate_by_state():
    n = 8
    ev = pair(n, long=[1, 2, 3, 4, 5], short=[1, 2, 3, 4, 5])
    state = np.array([0, 1, -1, 0, nan, 1, 1, 1], float)
    lo, sh = S.gate_by_state(ev, state)
    assert idx(lo) == [1, 5] and idx(sh) == [2]                          # long only while +1, short only while -1; 0 and NaN keep nothing


# ---------------------------------------------------------------------------------------------------------------------------------------------------- zone events from roles.py
def test_zone_events_follow_roles_py_and_a_zone_without_events_cannot_enter():
    assert S.zone_usable_as_entry("supertrend", 0)
    assert S.zone_event_keys("supertrend", 0, "flip_up", "flip_down") == ("buy", "sell")
    assert S.zone_event_keys("supertrend", "trailing band", "flip_up", None) == ("buy", None)
    with pytest.raises(KeyError):
        S.zone_event_keys("supertrend", 0, "flip_up", "no_such_label")
    assert not S.zone_usable_as_entry("ott", 1) and not S.zone_usable_as_entry("pivot_st", 2)
    with pytest.raises(ValueError):
        S.zone_event_keys("ott", 1, "x", "y")
    assert S.zone_event_keys("zlma_levels", 2, "retest_up", "retest_dn") == ("retest_up", "retest_dn")


def test_rule_tree_evaluates_and_nests():
    n = 10
    arrays = {("a", "st"): np.array([nan, 1, 1, -1, -1, 1, 1, 1, 1, 1], float), ("b", "buy"): np.zeros(n), ("b", "sell"): np.zeros(n), ("g", "state"): np.array([1, 1, 1, 1, 1, 1, -1, -1, 1, 1], float)}
    arrays[("b", "buy")][[5, 6]] = 1
    ctx = S.ArrayContext(arrays)
    node = {"op": "gate", "events": {"op": "agree", "a": {"op": "flip", "comp": "a", "key": "st"}, "b": {"op": "marks", "comp": "b", "long_key": "buy", "short_key": "sell"}, "k": 1}, "state": {"comp": "g", "key": "state"}}
    lo, sh = S.eval_node(node, ctx)
    assert idx(lo) == [5] and not sh.any()                               # flip long on 5; marks on 5 and 6 (agree gives 5 and 6); gate removes 6 (state -1)
    assert S.node_components(node) == {"a", "b", "g"}
    with pytest.raises(ValueError):
        S.eval_node({"op": "nope"}, ctx)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- M11 higher timeframe
H = 3600
T_CHART = np.arange(0, 16) * H                       # H1 bars, 16 hours
T_HTF = np.arange(0, 4) * 4 * H                       # H4 bars opening at 0, 4, 8, 12 h
STEP4 = 4 * H


def test_htf_value_is_usable_from_the_first_chart_bar_that_opens_at_or_after_the_close():
    v = np.array([10.0, 20.0, 30.0, 40.0])
    out = S.align_htf_values(T_CHART, T_HTF, STEP4, v)
    assert np.isnan(out[:4]).all()                       # the first H4 bar closes at 4 h = open of chart bar 4
    assert (out[4:8] == 10.0).all() and (out[8:12] == 20.0).all() and (out[12:16] == 30.0).all()
    ev = S.align_htf_events(T_CHART, T_HTF, STEP4, [True, False, False, True])
    assert idx(ev) == [4]                                  # the last H4 bar closes at 16 h: after the chart data, nowhere
    ev = S.align_htf_events(T_CHART, T_HTF, STEP4, [False, True, False, False])
    assert idx(ev) == [8]                                  # on one bar only, not repeated


def test_htf_alignment_across_a_gap_uses_the_last_closed_bar():
    t_chart = np.array([0, 1, 2, 3, 4, 10, 11], np.int64) * H           # the market is shut from hour 5 to 10
    out = S.align_htf_values(t_chart, T_HTF, STEP4, np.array([1.0, 2.0, 3.0, 4.0]))
    assert out[4] == 1.0                                                  # hour 4: the first H4 bar has just closed
    assert out[5] == 2.0 and out[6] == 2.0                                # hour 10 and 11: bars closing at 4 h and 8 h are closed, the one closing at 12 h is not
    ev = S.align_htf_events(t_chart, T_HTF, STEP4, [False, True, False, False])
    assert idx(ev) == [5]                                                 # the bar closing at 8 h is first usable on the chart bar of hour 10


def test_htf_warmup_end_in_chart_bars():
    assert S.chart_index_of_htf_warmup(T_CHART, T_HTF, 0) == 0
    assert S.chart_index_of_htf_warmup(T_CHART, T_HTF, 2) == 8            # the H4 bar number 2 opens at 8 h = chart bar 8
    assert S.chart_index_of_htf_warmup(T_CHART, T_HTF, 4) == len(T_CHART)  # more warm-up than higher bars: everything is warm-up
    assert S.chart_index_of_htf_warmup(np.array([0, 1, 2, 5, 6, 9]) * H, T_HTF, 2) == 5      # first chart bar at or after hour 8 is the bar of hour 9


# --- a changed FUTURE higher bar cannot change any earlier chart-bar value (M11) -------------------------------------------------------------------------------------------------------------
def _ema_compute(name, bars, params):
    from research.p3_videoset_d import pine_ta
    ema = pine_ta.ema(bars["c"], 3)
    return {"line": ema, "state": np.sign(np.diff(np.concatenate([[bars["c"][0]], bars["c"]]))), "ev": np.diff(np.concatenate([[bars["c"][0]], bars["c"]])) > 0}


_ema_compute.kinds = {"line": "line", "state": "side", "ev": "event"}


def _chart(t, c, tf, sym="TST"):
    n = len(t)
    c = np.asarray(c, float)
    return E.ChartData(symbol=sym, tf=tf, t=np.asarray(t, np.int64), o=c, h=c + 0.1, l=c - 0.1, c=c, sp=np.full(n, 0.2), ok=np.ones(n, bool), comm=0.0, key="%s|%s|%s" % (sym, tf, c.tobytes().hex()[:40]))


def _unit_with_htf():
    comps = [{"name": "h", "indicator": "x", "role": "direction", "keys": ["line", "state", "ev"], "params": {}, "tf": "H4", "warmup": 3}]
    return U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": "H4", "components": comps, "entry": {"op": "flip", "comp": "h", "key": "state"}})


def test_m11_a_changed_future_higher_bar_changes_no_earlier_chart_value():
    n_h = 40
    t_h = np.arange(n_h) * STEP4
    t_c = np.arange(n_h * 4) * H
    rng = np.random.default_rng(5)                                       # hand-made numbers, the test's own input (not market data)
    c_h = 100.0 + np.cumsum(rng.normal(0, 1, n_h))
    c_c = np.repeat(c_h, 4)
    m = 25                                                               # change higher bar 25 and everything after it
    c_h2 = c_h.copy()
    c_h2[m:] += rng.normal(5, 3, n_h - m)
    u = _unit_with_htf()
    chart = _chart(t_c, c_c, "H1")
    ctx1 = E.IndicatorContext(u, chart, _chart(t_h, c_h, "H4"), compute=_ema_compute)
    ctx2 = E.IndicatorContext(u, chart, _chart(t_h, c_h2, "H4"), compute=_ema_compute)
    first_usable = int(np.searchsorted(t_c, t_h[m] + STEP4, side="left"))          # first chart bar that may see higher bar m
    for key in ("line", "state", "ev"):
        a, b = ctx1.get("h", key).astype(float), ctx2.get("h", key).astype(float)
        assert np.array_equal(a[:first_usable], b[:first_usable], equal_nan=True), key
    assert not np.array_equal(ctx1.get("h", "line")[first_usable:], ctx2.get("h", "line")[first_usable:], equal_nan=True)       # the test can see a change at all
    # the raw higher-timeframe indicator itself uses bars 0..m only for bar m (here: EMA)
    assert np.array_equal(ctx1._raw(u.component("h"), ctx1.htf)["line"][:m], ctx2._raw(u.component("h"), ctx2.htf)["line"][:m], equal_nan=True)


def test_unit_warmup_end_with_a_higher_timeframe_component():
    comps = [{"name": "h", "indicator": "x", "role": "direction", "keys": ["state"], "params": {}, "tf": "H4", "warmup": 3},
             {"name": "c", "indicator": "x", "role": "signal", "keys": ["ev"], "params": {}, "tf": None, "warmup": 5}]
    u = U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": "H4", "components": comps, "entry": {"op": "gate", "events": {"op": "marks", "comp": "c", "long_key": "ev", "short_key": None}, "state": {"comp": "h", "key": "state"}}})
    chart, htf = _chart(np.arange(160) * H, np.arange(160.0), "H1"), _chart(np.arange(40) * STEP4, np.arange(40.0), "H4")
    assert E.warmup_end(u, chart, htf) == 12                              # H4 bar 3 opens at hour 12 = chart bar 12; the chart component needs 5


# --- no look-ahead on one real indicator: truncating the data after bar i leaves every signal up to bar i unchanged ---------------------------------------------------------------------------
@pytest.mark.parametrize("short,flip_key,buy,sell", [("supertrend", "trend", "buy", "sell"), ("ut_bot", "pos", "buy", "sell")])
def test_truncation_leaves_signals_up_to_bar_i_unchanged(short, flip_key, buy, sell):
    from research.p3_videoset_d import harness as Hh
    mod = E._indicator_module(short)
    full = Hh.real_bars("EURUSD", "D1", 1800)
    i = 1500
    cut = {k: v[: i + 1] for k, v in full.items()}
    a, b = mod.compute(full), mod.compute(cut)
    fl_a, fl_b = S.flip_events(a[flip_key]), S.flip_events(b[flip_key])
    mk_a, mk_b = S.mark_events(a[buy], a[sell]), S.mark_events(b[buy], b[sell])
    for x, y in ((fl_a, fl_b), (mk_a, mk_b)):
        for u_, v_ in zip(x, y):
            assert np.array_equal(u_[: i + 1], v_), short
    assert fl_a[0][: i + 1].any() or fl_a[1][: i + 1].any() or mk_a[0][: i + 1].any()           # the comparison is not empty
    for k in mod.META["outputs"]:                                        # every output, not only the signals
        assert np.array_equal(np.asarray(a[k], float)[: i + 1], np.asarray(b[k], float), equal_nan=True), (short, k)
