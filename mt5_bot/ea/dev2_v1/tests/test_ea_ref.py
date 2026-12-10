# -*- coding: utf-8 -*-
"""Tests of ea_ref.py with hand-made numbers (no market data). Every expected value is worked out in the comments."""
import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ea_ref as E  # noqa: E402

MON = 1704067200            # 2024-01-01 00:00 Monday (19723 days since the epoch; (19723 + 3) % 7 = 0 = Monday)
DAY = 86400
HOUR = 3600


# ---------------------------------------------------------------------------------------------- nw_rqk
def test_weights_small_case_by_hand():
    # bandwidth 1, rel_weight 1: w_i = 1 / (1 + i*i/2): w0 = 1, w1 = 1/1.5 = 2/3, w2 = 1/3 ; sum = 2
    w, den = E._weights(1.0, 1.0, 2)
    assert w == pytest.approx([1.0, 2.0 / 3.0, 1.0 / 3.0], abs=1e-15)
    assert den == pytest.approx(2.0, abs=1e-15)


def test_yhat_small_case_by_hand():
    # start_bar = 1 -> top = 2 -> 3 terms. c = [1, 2, 4]: yhat(2) = (4*1 + 2*(2/3) + 1*(1/3)) / 2 = (17/3)/2 = 17/6
    y1, y2 = E.nw_rqk([1.0, 2.0, 4.0], bandwidth=1.0, rel_weight=1.0, start_bar=1, lag=0)
    assert math.isnan(y1[0]) and math.isnan(y1[1])
    assert y1[2] == pytest.approx(17.0 / 6.0, abs=1e-14)
    assert y2[2] == pytest.approx(17.0 / 6.0, abs=1e-14)       # lag 0 -> same bandwidth


def test_yhat_linear_series_lags_by_two_thirds():
    # c[t] = t: yhat(t) = t - (0*1 + 1*(2/3) + 2*(1/3))/2 = t - 2/3. c = [0,1,2,3]: yhat(2) = 4/3, yhat(3) = 7/3
    y1, _ = E.nw_rqk([0.0, 1.0, 2.0, 3.0], bandwidth=1.0, rel_weight=1.0, start_bar=1, lag=0)
    assert y1[2] == pytest.approx(4.0 / 3.0, abs=1e-14)
    assert y1[3] == pytest.approx(7.0 / 3.0, abs=1e-14)


def test_yhat_defaults_constant_series_and_warmup():
    # defaults: 27 terms, so the first defined index is 26; weighted mean of a constant is the constant
    c = np.full(40, 150.25)
    y1, y2 = E.nw_rqk(c)
    assert np.isnan(y1[:26]).all() and np.isnan(y2[:26]).all()
    assert np.isfinite(y1[26:]).all()
    assert y1[26:] == pytest.approx(150.25, abs=1e-10)
    assert y2[26:] == pytest.approx(150.25, abs=1e-10)


def test_yhat2_uses_bandwidth_minus_lag():
    # with a non-constant series the narrower kernel (h = 14) weights the recent bars more than h = 16
    c = np.arange(40, dtype=float)                   # rising: narrower kernel is closer to the latest value
    y1, y2 = E.nw_rqk(c)
    assert y2[39] > y1[39]
    w16, _ = E._weights(16.0, 8.0, 26)
    w14, _ = E._weights(14.0, 8.0, 26)
    assert w14[26] < w16[26] and w14[0] == w16[0] == 1.0
    assert len(w16) == 27


def test_yhat_nan_close_makes_window_undefined():
    c = np.full(40, 100.0)
    c[30] = np.nan
    y1, _ = E.nw_rqk(c)
    # windows containing index 30: t = 30 .. 56 -> here 30..39 are NaN
    assert np.isnan(y1[30:]).all()
    assert np.isfinite(y1[26:30]).all()


# ---------------------------------------------------------------------------------------------- crosses
def test_crosses_definitions_and_nan():
    nan = float("nan")
    y1 = [1, 1, 1, 1, nan, 1, 1, 1]
    y2 = [0, 0, 2, 2, 2, 0, 0, 0]
    bull, bear = E.crosses(y1, y2)
    # t=2: 2>1 and prev 0<=1 -> bull. t=3: prev 2<=1 false. t=4: NaN y1 -> False.
    # t=5: y1[4] is NaN -> False for both. t=6: y2 0<1 but prev y2 0>=1 false -> no bear. t=7 same.
    assert list(bull) == [False, False, True, False, False, False, False, False]
    assert list(bear) == [False] * 8


def test_crosses_equality_rules():
    # bull needs prev <= (equal counts) and now strictly >; bear needs prev >= and now strictly <
    bull, bear = E.crosses([1.0, 1.0, 1.0], [1.0, 2.0, 0.5])
    assert list(bull) == [False, True, False]            # t=1: 2>1, 1<=1
    assert list(bear) == [False, False, True]            # t=2: 0.5<1, prev 2>=1 ; (t=1 prev 1>=1 but 2<1 false)
    bull, bear = E.crosses([1.0, 1.0], [1.0, 1.0])       # equal now: neither
    assert not bull.any() and not bear.any()
    bull, bear = E.crosses([1.0, 1.0], [2.0, 0.0])       # y2 was above (2>1): bear needs prev >= 1 -> yes
    assert list(bear) == [False, True] and not bull.any()


# ---------------------------------------------------------------------------------------------- ATR
def test_wilder_atr_seed_and_recursion():
    # bar: h, l, c                       TR
    # 0 : 10, 8, 9                       h-l = 2 (no previous close)
    # 1 : 11, 9, 10                      max(2, |11-9|=2, |9-9|=0) = 2
    # 2 : 13, 10, 12                     max(3, |13-10|=3, |10-10|=0) = 3
    # 3 : 14, 13, 13.5                   max(1, |14-12|=2, |13-12|=1) = 2   (gap up)
    # 4 : 15, 11, 14                     max(4, |15-13.5|=1.5, |11-13.5|=2.5) = 4
    h = [10, 11, 13, 14, 15]
    l = [8, 9, 10, 13, 11]
    c = [9, 10, 12, 13.5, 14]
    a = E.wilder_atr(h, l, c, n=3)
    assert np.isnan(a[:2]).all()
    assert a[2] == pytest.approx(7.0 / 3.0)                       # (2+2+3)/3 simple mean seed
    assert a[3] == pytest.approx((2 + 2 * 7.0 / 3.0) / 3.0)       # = 20/9
    assert a[3] == pytest.approx(20.0 / 9.0)
    assert a[4] == pytest.approx((4 + 2 * 20.0 / 9.0) / 3.0)      # = 76/27
    assert a[4] == pytest.approx(76.0 / 27.0)


def test_wilder_atr_default_length_constant_range():
    n = 30
    h = np.full(n, 101.0)
    l = np.full(n, 100.0)
    c = np.full(n, 100.5)
    a = E.wilder_atr(h, l, c)                    # every TR = 1 -> ATR = 1 from index 13
    assert np.isnan(a[:13]).all()
    assert a[13:] == pytest.approx(1.0)


# ---------------------------------------------------------------------------------------------- entry_blocked
def test_entry_blocked_table():
    for d in range(5):                                       # Mon..Fri 00:00 close time -> blocked
        assert E.entry_blocked(MON + d * DAY) is True
    assert E.entry_blocked(MON + 4 * DAY + 23 * HOUR) is True   # Friday 23:00 -> blocked
    assert E.entry_blocked(MON + 2 * DAY + 12 * HOUR) is False  # Wednesday 12:00
    assert E.entry_blocked(MON + 5 * DAY) is False              # Saturday 00:00 (not blocked)
    assert E.entry_blocked(MON + 6 * DAY) is False              # Sunday 00:00 (not blocked)
    assert E.entry_blocked(MON + 23 * HOUR) is False            # Monday 23:00 (only Friday 23:00 is blocked)
    assert E.entry_blocked(MON + 3 * DAY + 23 * HOUR) is False  # Thursday 23:00
    assert E.entry_blocked(MON + 1 * HOUR) is False             # Monday 01:00


# ---------------------------------------------------------------------------------------------- simulate
TUE_01 = MON + DAY + HOUR          # Tuesday 01:00: close times of the bars 02:00, 03:00 ... are not blocked


def bars(rows, t0=TUE_01, spread=0.0):
    """rows = list of (o, h, l, c). Returns t, o, h, l, c, sp_close, sp_bar arrays."""
    n = len(rows)
    t = np.array([t0 + HOUR * i for i in range(n)], dtype=np.int64)
    o, h, l, c = [np.array([r[k] for r in rows], dtype=float) for k in range(4)]
    return t, o, h, l, c, np.full(n, spread), np.full(n, spread)


def flags(n, bull=(), bear=()):
    b = np.zeros(n, dtype=bool)
    s = np.zeros(n, dtype=bool)
    for i in bull:
        b[i] = True
    for i in bear:
        s[i] = True
    return b, s


# Common numbers: signal bar close 100, ATR 1.0 -> dist = 1.5, stop = 98.5, trigger level = 101.5, locked stop = 100.75.
def run(rows, bull, bear=(), comm=0.0, atr=1.0, spread=0.0, t0=TUE_01):
    t, o, h, l, c, spc, spb = bars(rows, t0, spread)
    n = len(rows)
    bu, be = flags(n, bull, bear)
    a = np.full(n, atr) if np.isscalar(atr) else np.asarray(atr, dtype=float)
    return E.simulate(t, o, h, l, c, spc, spb, comm, bull=bu, bear=be, atr=a)


def test_stop_exit():
    rows = [(100, 100, 100, 100),
            (100, 101.0, 99.0, 100.5),        # no hit: low 99 > 98.5, high 101 < 101.5
            (99.5, 100.0, 98.0, 98.2),        # low 98 <= 98.5 -> exit at the stop 98.5
            (98.2, 98.5, 98.0, 98.3)]
    tr = run(rows, bull=[0])
    assert len(tr) == 1
    x = tr[0]
    assert (x["i_signal"], x["i_exit"], x["reason"], x["moved"]) == (0, 2, "stop", False)
    assert x["fill"] == 100.0 and x["dist"] == pytest.approx(1.5)
    assert x["exit_price"] == pytest.approx(98.5)
    assert x["r"] == pytest.approx(-1.0)                       # (98.5-100)/1.5


def test_gap_exit_at_open():
    rows = [(100, 100, 100, 100),
            (98.0, 98.4, 97.0, 97.5)]                          # open 98.0 <= 98.5 -> gap exit at 98.0
    x = run(rows, bull=[0])[0]
    assert x["reason"] == "gap" and x["exit_price"] == 98.0 and x["i_exit"] == 1
    assert x["r"] == pytest.approx(-2.0 / 1.5)


def test_trigger_moves_stop_from_next_bar_only():
    rows = [(100, 100, 100, 100),
            (100, 101.6, 99.9, 101.0),    # high 101.6 >= 101.5 -> moved, stop 100.75 from the next bar; this bar's
                                          # low 99.9 is below 100.75 but the old stop 98.5 still applies: no exit
            (101.0, 101.2, 100.5, 100.9), # low 100.5 <= 100.75 -> exit at 100.75 "moved_stop"
            (100.9, 101, 100, 100)]
    tr = run(rows, bull=[0])
    assert len(tr) == 1
    x = tr[0]
    assert (x["i_exit"], x["reason"], x["moved"]) == (2, "moved_stop", True)
    assert x["exit_price"] == pytest.approx(100.75)
    assert x["r"] == pytest.approx(0.5)                        # (100.75-100)/1.5


def test_locked_stop_with_commission():
    rows = [(100, 100, 100, 100), (100, 101.6, 99.9, 101.0), (101.0, 101.2, 100.5, 100.9)]
    x = run(rows, bull=[0], comm=0.15)[0]
    assert x["r"] == pytest.approx(0.5 - 0.15 / 1.5)           # 0.4


def test_gap_below_moved_stop_exits_at_open():
    rows = [(100, 100, 100, 100),
            (100, 101.6, 99.9, 101.0),                         # trigger -> stop 100.75 from next bar
            (100.5, 100.6, 100.0, 100.2)]                      # open 100.5 <= 100.75 -> gap, exit at 100.5
    x = run(rows, bull=[0])[0]
    assert x["reason"] == "gap" and x["moved"] is True and x["exit_price"] == 100.5
    assert x["r"] == pytest.approx(0.5 / 1.5)


def test_cross_under_exit_at_close():
    rows = [(100, 100, 100, 100),
            (100, 100.5, 99.5, 100.2),
            (100.2, 100.8, 99.8, 99.9),    # no stop (low 99.8 > 98.5), trigger not reached (101.5); bear -> close 99.9
            (99.9, 100, 99, 99.5)]
    x = run(rows, bull=[0], bear=[2])[0]
    assert x["reason"] == "cross_under" and x["i_exit"] == 2 and x["moved"] is False
    assert x["exit_price"] == pytest.approx(99.9)
    assert x["r"] == pytest.approx(-0.1 / 1.5)


def test_cross_under_on_trigger_bar_keeps_moved_flag():
    rows = [(100, 100, 100, 100),
            (100, 101.7, 99.9, 100.9)]                          # trigger reached (101.7 >= 101.5), bear at close 100.9
    x = run(rows, bull=[0], bear=[1])[0]
    assert x["reason"] == "cross_under" and x["moved"] is True
    assert x["r"] == pytest.approx(0.9 / 1.5)


def test_reentry_in_same_bar_after_stop():
    rows = [(100, 100, 100, 100),
            (99.5, 100.0, 98.0, 98.2),    # stopped at 98.5; bull[1] -> new entry at close 98.2 (dist 1.5, stop 96.7)
            (98.0, 98.1, 96.5, 96.6),     # low 96.5 <= 96.7 -> exit 96.7 (open 98.0 > 96.7: not a gap)
            (96.6, 97, 96, 96.5)]
    tr = run(rows, bull=[0, 1])
    assert len(tr) == 2
    assert (tr[0]["i_signal"], tr[0]["i_exit"], tr[0]["reason"]) == (0, 1, "stop")
    assert (tr[1]["i_signal"], tr[1]["i_exit"], tr[1]["reason"]) == (1, 2, "stop")
    assert tr[1]["fill"] == pytest.approx(98.2) and tr[1]["exit_price"] == pytest.approx(96.7)
    assert tr[1]["r"] == pytest.approx(-1.0)


def test_blocked_entry_hour():
    fri_22 = MON + 4 * DAY + 22 * HOUR      # bar open Fri 22:00 -> close Fri 23:00 -> blocked
    rows = [(100, 100, 100, 100),           # bar 0 (Fri 22:00): bull but blocked
            (100, 100, 100, 100),           # bar 1 (Fri 23:00): close Saturday 00:00 -> allowed, bull -> entry 100
            (100, 100.2, 98.0, 98.1)]       # stop 98.5 hit -> exit
    tr = run(rows, bull=[0, 1], t0=fri_22)
    assert len(tr) == 1 and tr[0]["i_signal"] == 1 and tr[0]["reason"] == "stop"
    mon_23 = MON + 23 * HOUR - DAY + DAY    # Monday 23:00 open -> close Tuesday 00:00 -> blocked
    assert run(rows, bull=[0], t0=mon_23) == []
    # a normal hour is not blocked
    assert len(run(rows, bull=[0], t0=TUE_01)) == 1


def test_bull_cross_while_in_position_is_ignored():
    rows = [(100, 100, 100, 100),
            (100, 100.5, 99.5, 100.5),     # bull[1] ignored (position open since bar 0), no hit
            (100.5, 100.6, 98.0, 98.1),    # stop 98.5 -> exit; bull[2] False -> no re-entry
            (98.1, 98.2, 97.0, 97.5)]
    tr = run(rows, bull=[0, 1])
    assert len(tr) == 1 and tr[0]["i_signal"] == 0 and tr[0]["fill"] == 100.0


def test_open_position_at_end_not_recorded_and_invalid_atr_no_entry():
    rows = [(100, 100, 100, 100), (100, 100.5, 99.5, 100.2)]
    assert run(rows, bull=[0]) == []
    assert run(rows + [(100, 100, 98, 98)], bull=[0], atr=[float("nan")] * 3) == []
    assert run(rows + [(100, 100, 98, 98)], bull=[0], atr=[0.0] * 3) == []


def test_fill_uses_ask_spread_and_dist_from_atr_multiple():
    # fill = close 100 + spread 0.01 = 100.01 ; dist = 1.5 * 2.0 = 3.0 ; stop = 97.01
    rows = [(100, 100, 100, 100), (100, 100.5, 99.5, 100.2), (100.2, 100.3, 97.0, 97.2)]
    x = run(rows, bull=[0], atr=2.0, spread=0.01)[0]
    assert x["fill"] == pytest.approx(100.01) and x["dist"] == pytest.approx(3.0)
    assert x["reason"] == "stop" and x["exit_price"] == pytest.approx(97.01)   # low 97.0 <= 97.01
    assert x["r"] == pytest.approx(-1.0)


def test_default_pipeline_runs_on_synthetic_series():
    # synthetic wave (not market data): only checks that the default path (nw_rqk + crosses + atr) runs
    n = 400
    x = np.arange(n)
    c = 100 + 3 * np.sin(x / 9.0) + 0.5 * np.sin(x / 3.1)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.2
    l = np.minimum(o, c) - 0.2
    t = TUE_01 + HOUR * x
    tr = E.simulate(t, o, h, l, c, np.full(n, 0.01), np.full(n, 0.01), 0.0)
    assert len(tr) > 0
    for q in tr:
        assert q["i_exit"] > q["i_signal"] and q["dist"] > 0
        assert not E.entry_blocked(t[q["i_signal"]] + HOUR)
