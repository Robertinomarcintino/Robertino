# -*- coding: utf-8 -*-
"""Section 3az (addendum 17), V1..V4: hand-made bar arrays (test fixtures, never market data) for every entry, stop, exit path, bar limit, the stop-in-entry-bar rule, the gap-through-stop rule, the
long fill = price + spread rule, the V2 / V3 reversal at the same open only when the filter allows it, V4's two exit days; the plain-Python reference against the fast implementation on random
walks and on real discovery bars (two instruments, two bar sizes); V1 against the stage-3f turtle kernel (long side); per-instrument A / B parts; controls and benchmark mechanics; the frozen
specification hash and the survivor constants."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_videoset import analysis as AN  # noqa: E402
from research.p3_videoset import control as CT  # noqa: E402
from research.p3_videoset import defs as D  # noqa: E402
from research.p3_videoset import kernel as K  # noqa: E402
from research.p3_videoset import reference as R  # noqa: E402
from research.p3_videoset import signals as S  # noqa: E402
from research.p3_videoset import sim as SM  # noqa: E402

SP = 0.1
A0 = 2.0


# ------------------------------------------------------------------------------------------ helpers
def arrays(prefix, rows, base=100.0):
    """prefix flat bars at ``base`` (o = h = l = c) followed by rows (o, h, l, c)."""
    o = [base] * prefix + [r[0] for r in rows]
    h = [base] * prefix + [r[1] for r in rows]
    l = [base] * prefix + [r[2] for r in rows]
    c = [base] * prefix + [r[3] for r in rows]
    return tuple(np.array(x, float) for x in (o, h, l, c))


def run(v, o, h, l, c, A=A0, sp=SP, ok=None, max_bars=None, comm=0.0):
    n = len(c)
    Aa = np.full(n, A) if np.isscalar(A) else np.asarray(A, float)
    spa = np.full(n, sp) if np.isscalar(sp) else np.asarray(sp, float)
    oka = np.ones(n, bool) if ok is None else np.asarray(ok, bool)
    sig, res = SM.simulate(v, o, h, l, c, spa, oka, Aa, max_bars)
    return SM.trades(sig, res, comm), res, sig


def one(tr, k=0):
    return {key: tr[key][k] for key in ("ie", "ix", "side", "fill", "dist", "exit_px", "reason", "r", "held")}


# ------------------------------------------------------------------------------------------ V1
def runv1(o, h, l, c, sp=SP, **kw):
    """as run() with zero spread on the 25 prefix bars (their asks must not reach the channel high: the prefix is only there to fill the channel window)."""
    n = len(c)
    spa = np.r_[np.zeros(25), np.full(n - 25, sp)]
    return run("V1", o, h, l, c, sp=spa, **kw)


def arrays_v1(rows, prefix=25):
    """prefix bars with strictly falling highs (o = h = l = c) so that no buy stop of the 20-bar channel is touched before the rows; h[5] = 100 is the channel high seen from bar 25."""
    p = 100.0 - 0.001 * (np.arange(prefix) - 5)
    o = np.r_[p, [r[0] for r in rows]]
    h = np.r_[p, [r[1] for r in rows]]
    l = np.r_[p, [r[2] for r in rows]]
    c = np.r_[p, [r[3] for r in rows]]
    return o, h, l, c


def test_v1_buy_stop_fills_at_price_then_channel_trail_exit():
    # 25 flat bars (high 100). Order for bar 25 = highest high of bars 5..24 = 100; the bar opens at 99 (ask 99.1 < 100), reaches 101: fill at the price, 100.
    o, h, l, c = arrays_v1([(99.0, 101.0, 99.5, 100.5), (100.5, 101.5, 99.0, 99.2), (99, 99, 99, 99)])
    tr, res, sig = runv1(o, h, l, c)
    assert len(tr["ie"]) == 1
    t = one(tr)
    assert (t["ie"], t["side"], t["fill"], t["dist"]) == (25, 1, 100.0, 4.0)          # stop 2 A = 4 below the fill, A of bar 24
    # close of bar 25: lowest low of bars 16..25 = 99.5 > initial stop 96, so the stop is 99.5 from bar 26; bar 26 trades down to 99: exit at the trail price
    assert (t["ix"], t["exit_px"], t["reason"]) == (26, 99.5, D.R_TRAIL)
    assert t["r"] == pytest.approx((99.5 - 100.0) / 4.0)
    assert t["held"] == 2


def test_v1_open_beyond_price_fills_at_open_plus_spread_and_gap_through_stop():
    # bar 25 opens at 102 (above the order price 100): fill at the open + spread = 102.1; stop 98.1; trail after the close: min(l[16..25]) = 100 -> stop 100
    # bar 26 opens at 99 (below the stop): exit at the open
    o, h, l, c = arrays_v1([(102.0, 103.0, 101.5, 102.5), (99.0, 99.5, 98.0, 98.5)])
    tr, res, sig = runv1(o, h, l, c)
    t = one(tr)
    assert (t["ie"], t["fill"]) == (25, pytest.approx(102.1))
    assert (t["ix"], t["exit_px"], t["reason"]) == (26, 99.0, D.R_GAP)
    assert t["r"] == pytest.approx((99.0 - 102.1) / 4.0)


def test_v1_stop_is_checked_in_the_filling_bar_but_the_open_of_that_bar_is_not_tested():
    # the bar opens at 95, below the future stop 96, but the order was not live at the open: fill at 100, then the low 95 <= 96 stops it at the stop price (not at the open)
    o, h, l, c = arrays_v1([(95.0, 101.0, 95.0, 100.5)])
    o = np.r_[o, 100.0]
    h = np.r_[h, 100.0]
    l = np.r_[l, 100.0]
    c = np.r_[c, 100.0]
    tr, res, sig = runv1(o, h, l, c)
    t = one(tr)
    assert (t["ie"], t["ix"], t["fill"], t["exit_px"], t["reason"]) == (25, 25, 100.0, 96.0, D.R_STOP)
    assert t["r"] == pytest.approx(-1.0)


def test_v1_bar_limit_exit_at_the_bid_close():
    o, h, l, c = arrays_v1([(99.0, 101.0, 99.5, 100.5), (100.5, 101.0, 100.0, 100.8), (100.8, 101.0, 100.2, 100.9), (100.9, 101, 100.5, 100.7)])
    tr, res, sig = runv1(o, h, l, c, max_bars=3)
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"], t["held"]) == (25, 27, D.R_TIME, 3)
    assert t["exit_px"] == pytest.approx(100.9)
    assert t["r"] == pytest.approx((100.9 - 100.0) / 4.0)


def test_v1_is_long_only_and_needs_the_hour_to_pass_the_spread_test():
    o, h, l, c = arrays_v1([(99.0, 99.5, 95.0, 96.0), (96, 96, 90, 91)])                # only falling bars: no short trade exists
    tr, res, sig = runv1(o, h, l, c)
    assert len(tr["ie"]) == 0 and (sig["side"] > 0).all()
    o, h, l, c = arrays_v1([(99.0, 101.0, 99.5, 100.5), (100.5, 101.0, 100.0, 100.8)])
    ok = np.ones(len(c), bool)
    ok[25] = False
    tr, res, sig = runv1(o, h, l, c, ok=ok)
    assert len(tr["ie"]) == 0 and res["status"][list(sig["sig_i"]).index(24)] == D.ST_SPREAD


def test_v1_one_position_at_a_time_and_new_order_after_the_exit():
    o, h, l, c = arrays_v1([(99.0, 101.0, 99.5, 100.5), (100.5, 101.5, 99.0, 99.2), (101.0, 103.0, 100.8, 102.0)])
    tr, res, sig = runv1(o, h, l, c)
    pos = {int(i): k for k, i in enumerate(sig["sig_i"])}
    assert res["status"][pos[24]] == D.ST_TAKEN                                             # order of bar 25
    assert res["status"][pos[25]] == D.ST_BLOCKED                                           # placed at the close of bar 25 while in the position
    # placed at the close of bar 26 (the exit bar): highest high of bars 7..26 = 101.5; bar 27 opens 101.0 (ask 101.1 < 101.5), reaches 103: fills at 101.5; the data ends before the exit
    assert res["status"][pos[26]] == D.ST_INCOMPLETE
    assert len(tr["ie"]) == 1                                                               # the unfinished position is not a trade


# ------------------------------------------------------------------------------------------ V2
def v2_long_arrays(extra):
    # 205 flat bars at 100, then the signal bar 205 (closes 103 above the highest high 100 of the previous 20 bars and above EMA200 = 100; its own high is 105: the signal bar is not in the channel)
    return arrays(205, [(100.0, 105.0, 100.0, 103.0)] + extra)


def test_v2_long_entry_at_next_open_plus_spread_stop_one_and_a_half_a_and_stop_exit():
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 102.5, 103.0), (103.0, 103.0, 100.0, 100.5)])
    tr, res, sig = run("V2", o, h, l, c)
    assert list(sig["sig_i"]) == [205] and list(sig["side"]) == [1]
    t = one(tr)
    assert (t["ie"], t["fill"], t["dist"]) == (206, pytest.approx(103.6), pytest.approx(3.0))          # open 103.5 + spread 0.1; 1.5 A = 3
    assert (t["ix"], t["exit_px"], t["reason"]) == (207, pytest.approx(100.6), D.R_STOP)
    assert t["r"] == pytest.approx(-1.0)


def test_v2_stop_checked_in_the_entry_bar_and_gap_through_stop():
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 100.0, 102.0)])                         # low 100 <= stop 100.6 in the entry bar
    t = one(run("V2", o, h, l, c)[0])
    assert (t["ie"], t["ix"], t["exit_px"], t["reason"]) == (206, 206, pytest.approx(100.6), D.R_STOP)
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 102.5, 103.0), (99.0, 99.5, 98.0, 98.5)])   # next bar opens at 99 below the stop 100.6
    t = one(run("V2", o, h, l, c)[0])
    assert (t["ix"], t["exit_px"], t["reason"]) == (207, 99.0, D.R_GAP)
    assert t["r"] == pytest.approx((99.0 - 103.6) / 3.0)


def test_v2_exit_at_open_after_close_below_the_channel_and_reversal_at_that_open_when_the_filter_allows():
    # long from bar 206. Bar 207 closes at 99, below the lowest low (100) of bars 187..206 and below EMA200: exit of the long at the open of 208 (bid 98.5) and a short at the same open
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 102.5, 103.0), (103.0, 103.5, 102.5, 99.0), (98.5, 99.0, 97.0, 98.0), (98.0, 102.0, 97.5, 101.0)])
    tr, res, sig = run("V2", o, h, l, c)
    assert len(tr["ie"]) == 2
    a, b = one(tr, 0), one(tr, 1)
    assert (a["side"], a["ie"], a["ix"], a["reason"]) == (1, 206, 208, D.R_XC)
    assert a["exit_px"] == pytest.approx(98.5)                                         # the bid open
    assert a["r"] == pytest.approx((98.5 - 103.6) / 3.0)
    assert (b["side"], b["ie"]) == (-1, 208) and b["fill"] == pytest.approx(98.5)     # short sells at the bid open of the same bar
    assert (b["ix"], b["exit_px"], b["reason"]) == (209, pytest.approx(101.5), D.R_STOP)      # stop 98.5 + 3; high 102 + spread 0.1 reaches it
    assert b["r"] == pytest.approx(-1.0)


def test_v2_no_reversal_when_the_filter_blocks_the_short_but_the_long_still_exits():
    n = 205
    c = 100.0 + 0.1 * np.arange(n)                                                       # steady rise: EMA200 lags far below the price
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.05
    l = np.minimum(o, c) - 0.05
    extra = [(c[-1], c[-1], c[-1] - 3.0, c[-1] - 3.5), (c[-1] - 3.5, c[-1] - 3.0, c[-1] - 4.0, c[-1] - 3.6)]
    o = np.r_[o, [x[0] for x in extra]]
    h = np.r_[h, [x[1] for x in extra]]
    l = np.r_[l, [x[2] for x in extra]]
    c2 = np.r_[c, [x[3] for x in extra]]
    e = S.ema(c2, 200)
    ll = S.prev_min(l, 20)
    assert c2[205] < ll[205] and c2[205] > e[205]                                       # closes below the 20-bar low but above EMA200: the short would fail the filter
    tr, res, sig = run("V2", o, h, l, c2, A=10.0)
    assert (np.asarray(tr["ie"]) == 206).sum() == 0                                      # no new position at the open of 206
    first = [k for k in range(len(tr["ie"])) if tr["ix"][k] == 206]
    assert len(first) == 1 and tr["reason"][first[0]] == D.R_XC and tr["side"][first[0]] == 1
    assert tr["exit_px"][first[0]] == pytest.approx(o[206])


def test_v2_short_is_the_mirror_stop_on_the_ask_and_gap_exit():
    o, h, l, c = arrays(205, [(100.0, 100.0, 95.0, 97.0), (96.5, 97.0, 96.0, 96.6), (97.0, 100.0, 96.5, 99.9)])
    tr, res, sig = run("V2", o, h, l, c)
    t = one(tr)
    assert (t["side"], t["ie"], t["fill"], t["dist"]) == (-1, 206, 96.5, pytest.approx(3.0))       # short fills at the bid open, stop 96.5 + 3 = 99.5
    assert (t["ix"], t["exit_px"], t["reason"]) == (207, pytest.approx(99.5), D.R_STOP)           # high 100 + spread 0.1 >= 99.5
    assert t["r"] == pytest.approx(-1.0)
    o, h, l, c = arrays(205, [(100.0, 100.0, 95.0, 97.0), (96.5, 97.0, 96.0, 96.6), (100.0, 101.0, 99.8, 100.5)])      # opens at 100.0 + 0.1 ask above the stop
    t = one(run("V2", o, h, l, c)[0])
    assert (t["ix"], t["reason"]) == (207, D.R_GAP) and t["exit_px"] == pytest.approx(100.1)
    assert t["r"] == pytest.approx(-(100.1 - 96.5) / 3.0)


def test_v2_filter_blocks_a_long_below_ema200_and_a_short_above_it():
    for base, bar, side in ((130.0, (100.0, 105.0, 100.0, 103.0), "long"), (70.0, (100.0, 100.0, 95.0, 97.0), "short")):
        # 105 bars at the base level, then 100 bars at 100: EMA200 lies between (111 / 89), the channel (100) is broken by the signal bar
        o = np.r_[np.full(105, base), np.full(100, 100.0), bar[0]]
        h = np.r_[np.full(105, base), np.full(100, 100.0), bar[1]]
        l = np.r_[np.full(105, base), np.full(100, 100.0), bar[2]]
        c = np.r_[np.full(105, base), np.full(100, 100.0), bar[3]]
        e = S.ema(c, 200)
        assert (c[-1] < e[-1]) if side == "long" else (c[-1] > e[-1])
        o, h, l, c = (np.r_[x, x[-1]] for x in (o, h, l, c))
        tr, res, sig = run("V2", o, h, l, c)
        assert len(sig["sig_i"]) == 0 and len(tr["ie"]) == 0


def test_v2_bar_limit():
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 102.5, 103.0), (103.0, 103.5, 102.5, 103.2), (103.2, 103.9, 102.6, 103.4), (103.4, 104, 103, 103.8)])
    tr, res, sig = run("V2", o, h, l, c, max_bars=3)
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"], t["held"]) == (206, 208, D.R_TIME, 3)
    assert t["exit_px"] == pytest.approx(103.4)


# ------------------------------------------------------------------------------------------ V3 (spans 2 / 3 / 5 so that the EMAs can be written out by hand)
@pytest.fixture
def small_v3(monkeypatch):
    monkeypatch.setitem(D.DEFS["V3"], "fast", 2)
    monkeypatch.setitem(D.DEFS["V3"], "slow", 3)
    monkeypatch.setitem(D.DEFS["V3"], "ema", 5)


def naive_ema(c, span):
    a = 2.0 / (span + 1)
    out = [np.nan] * len(c)
    e = c[0]
    for i, x in enumerate(c):
        if i:
            e = a * x + (1 - a) * e
        if i >= span - 1:
            out[i] = e
    return np.array(out)


def test_v3_cross_entry_exit_at_open_after_opposite_cross_and_reversal(small_v3):
    # closes: falling 13,12,11,10,9 (EMA2 below EMA3 and EMA5 above price), then a V: 8, 9, 11, 14 (EMA2 crosses above EMA3 where the close is above EMA5), then 12, 8, 6, 5
    c = np.array([13, 12, 11, 10, 9, 8, 9, 11, 14, 12, 8, 6, 5, 5, 5], float)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.2
    l = np.minimum(o, c) - 0.2
    f, s, e = naive_ema(c, 2), naive_ema(c, 3), naive_ema(c, 5)
    up = [i for i in range(1, len(c)) if f[i] > s[i] and f[i - 1] <= s[i - 1]]
    dn = [i for i in range(1, len(c)) if f[i] < s[i] and f[i - 1] >= s[i - 1]]
    assert up == [7] and dn == [10]                      # hand-checked: EMA2 = 8.667 vs EMA3 = 8.5? see below
    assert c[7] > e[7]                                   # filter: close above EMA5 at the long cross
    assert c[10] < e[10]                                 # and below it at the short cross
    o, h, l, c = np.r_[o, 5.0], np.r_[h, 25.0], np.r_[l, 4.8], np.r_[c, 9.0]                  # a last bar that takes the short out at its stop (fill 8 + 1.5 A = 23)
    tr, res, sig = run("V3", o, h, l, c, A=10.0, sp=0.05)
    assert list(sig["sig_i"][:2]) == [7, 10] and list(sig["side"][:2]) == [1, -1]
    assert one(tr, 1)["exit_px"] == pytest.approx(23.0) and one(tr, 1)["reason"] == D.R_STOP
    a, b = one(tr, 0), one(tr, 1)
    assert (a["side"], a["ie"], a["fill"], a["dist"]) == (1, 8, pytest.approx(o[8] + 0.05), pytest.approx(15.0))     # 1.5 A
    assert (a["ix"], a["reason"]) == (11, D.R_XC) and a["exit_px"] == pytest.approx(o[11])                  # open after the opposite cross at bar 10 ...
    assert (b["side"], b["ie"], b["fill"]) == (-1, 11, pytest.approx(o[11]))                                # ... and the short opens at the same open (its own signal passes the filter)


def test_v3_no_reversal_when_the_filter_blocks(small_v3):
    # as above but the opposite cross happens with the close ABOVE EMA5: the long exits at the open, no short opens
    c = np.array([13, 12, 11, 10, 9, 8, 9, 11, 14, 17, 20, 22, 21, 19, 18, 18, 18, 18], float)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.2
    l = np.minimum(o, c) - 0.2
    f, s, e = naive_ema(c, 2), naive_ema(c, 3), naive_ema(c, 5)
    dn = [i for i in range(1, len(c)) if f[i] < s[i] and f[i - 1] >= s[i - 1]]
    assert dn and all(c[i] > e[i] for i in dn)
    tr, res, sig = run("V3", o, h, l, c, A=1.0, sp=0.05)
    assert (np.asarray(sig["side"]) < 0).sum() == 0
    t = one(tr, 0)
    assert t["side"] == 1 and t["reason"] == D.R_XC and t["ix"] == dn[0] + 1
    assert len(tr["ie"]) == 1


def test_v3_cross_needs_not_above_at_the_previous_close_and_values_defined(small_v3):
    c = np.array([10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5], float)                      # always rising: EMA2 stays above EMA3, no cross after both are defined
    o = np.r_[c[0], c[:-1]]
    tr, res, sig = run("V3", o, c + 0.1, o - 0.1, c)
    f, s = naive_ema(c, 2), naive_ema(c, 3)
    assert len(sig["sig_i"]) == 0 and not [i for i in range(1, len(c)) if f[i] > s[i] and f[i - 1] <= s[i - 1] and np.isfinite(f[i - 1]) and np.isfinite(s[i - 1])]


def test_v3_stop_and_bar_limit_and_gap(small_v3):
    c = np.array([13, 12, 11, 10, 9, 8, 9, 11, 14, 14.2, 14.3, 14.4], float)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.2
    l = np.minimum(o, c) - 0.2
    tr, res, sig = run("V3", o, h, l, c, A=1.0, sp=0.05, max_bars=2)
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"], t["held"]) == (8, 9, D.R_TIME, 2) and t["exit_px"] == pytest.approx(c[9])
    l2 = l.copy()
    l2[8] = o[8] - 2.0                                                                  # entry bar trades 2 below its open: the stop (1.5 A below the fill) is hit in the entry bar
    tr, res, sig = run("V3", o, h, l2, c, A=1.0, sp=0.05)
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"]) == (8, 8, D.R_STOP) and t["exit_px"] == pytest.approx(o[8] + 0.05 - 1.5)


# ------------------------------------------------------------------------------------------ V4
def v4(rows, prefix=5, **kw):
    return run("V4", *arrays(prefix, rows), **kw)


SIG5 = (108.0, 110.0, 100.0, 101.0)            # range 10, close 1 above the low: 0.1 <= 0.2 -> signal; stop = 100 - 1 A = 98


def test_v4_signal_threshold_entry_and_close_in_upper_half_exits_on_the_entry_bar():
    tr, res, sig = v4([SIG5, (101.0, 106.0, 100.5, 105.0)])
    assert list(sig["sig_i"]) == [5] and sig["stop_px"][0] == 98.0
    t = one(tr)
    assert (t["ie"], t["fill"]) == (6, pytest.approx(101.1))                            # next open + spread
    assert t["dist"] == pytest.approx(101.1 - 98.0)                                    # stop = the signal bar's low - 1 A
    assert (t["ix"], t["exit_px"], t["reason"]) == (6, 105.0, D.R_UPPER)               # (105 - 100.5) / 5.5 >= 0.5: exit at the close of the entry bar
    assert t["r"] == pytest.approx((105.0 - 101.1) / 3.1)


def test_v4_otherwise_exit_at_the_close_of_the_following_bar():
    tr, res, sig = v4([SIG5, (101.0, 104.0, 99.0, 100.5), (100.5, 103.0, 99.5, 102.0)])
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"], t["held"]) == (6, 7, D.R_TIME, 2)
    assert t["exit_px"] == 102.0 and t["r"] == pytest.approx((102.0 - 101.1) / 3.1)


def test_v4_stop_in_the_entry_bar_in_the_second_bar_and_gap_through_the_stop():
    tr, res, sig = v4([SIG5, (101.0, 102.0, 97.5, 99.0)])
    t = one(tr)
    assert (t["ix"], t["exit_px"], t["reason"]) == (6, 98.0, D.R_STOP) and t["r"] == pytest.approx(-1.0)
    tr, res, sig = v4([SIG5, (101.0, 103.0, 99.0, 100.5), (100.0, 100.5, 97.0, 98.5)])
    t = one(tr)
    assert (t["ix"], t["exit_px"], t["reason"]) == (7, 98.0, D.R_STOP)
    tr, res, sig = v4([SIG5, (101.0, 103.0, 99.0, 100.5), (96.0, 97.0, 95.0, 96.5)])
    t = one(tr)
    assert (t["ix"], t["exit_px"], t["reason"]) == (7, 96.0, D.R_GAP) and t["r"] == pytest.approx((96.0 - 101.1) / 3.1)


def test_v4_entry_at_or_below_the_stop_has_no_risk_distance_and_is_not_taken():
    tr, res, sig = v4([SIG5, (96.0, 100.0, 95.5, 99.0), (99, 99, 99, 99)])
    assert len(tr["ie"]) == 0 and res["status"][0] == D.ST_STOPBEYOND


def test_v4_exact_thresholds_and_zero_range():
    # (102 - 100) / (110 - 100) = 0.2 exactly: a signal; (102 - 100) / (104 - 100) = 0.5 exactly: upper half; a bar with high = low is neither
    tr, res, sig = v4([(108.0, 110.0, 100.0, 102.0), (101.0, 104.0, 100.0, 102.0)])
    assert list(sig["sig_i"]) == [5] and one(tr)["reason"] == D.R_UPPER
    tr, res, sig = v4([(108.0, 110.0, 100.0, 102.1)])
    assert len(sig["sig_i"]) == 0
    tr, res, sig = v4([SIG5, (101.0, 101.0, 101.0, 101.0), (101.0, 103.0, 100.0, 102.0)])    # entry bar has range 0: not in the upper half, so the second bar's close ends it
    t = one(tr)
    assert (t["ie"], t["ix"], t["reason"]) == (6, 7, D.R_TIME)
    assert 6 not in list(sig["sig_i"])                                                  # range 0 is not a signal either


def test_v4_signals_during_a_position_are_blocked_and_a_new_one_follows_the_exit_close():
    rows = [SIG5, (101.0, 106.0, 100.0, 100.5), (100.5, 104.0, 100.0, 100.4), (100.4, 102.0, 100.0, 101.8)]
    tr, res, sig = v4(rows)
    pos = {int(i): k for k, i in enumerate(sig["sig_i"])}
    assert list(pos) == [5, 6, 7]                                                       # bars 5, 6 and 7 all close in the bottom fifth
    assert res["status"][pos[5]] == D.ST_TAKEN and res["status"][pos[6]] == D.ST_BLOCKED and res["status"][pos[7]] == D.ST_TAKEN
    a, b = one(tr, 0), one(tr, 1)
    assert (a["ie"], a["ix"]) == (6, 7) and (b["ie"], b["ix"], b["reason"]) == (8, 8, D.R_UPPER)       # the second entry opens at 8, the bar after the first exit close


def test_v4_other_bar_sizes_read_bar_for_day():
    # the kernel has no notion of the bar size: the same arrays with a 1-hour spacing give the same trade (the bar-size dependent parts, spread and nights, are tested below)
    tr, res, sig = v4([SIG5, (101.0, 104.0, 99.0, 100.5), (100.5, 103.0, 99.5, 102.0)])
    assert len(tr["ie"]) == 1


# ------------------------------------------------------------------------------------------ costs, nights, parts
def test_commission_is_charged_in_r():
    o, h, l, c = v2_long_arrays([(103.5, 104.0, 102.5, 103.0), (103.0, 103.0, 100.0, 100.5)])
    tr, res, sig = run("V2", o, h, l, c, comm=0.3)
    assert one(tr)["r"] == pytest.approx(-1.0 - 0.3 / 3.0)


def test_fin_index_and_nights_of_a_daily_trade():
    t = np.arange(10, dtype=np.int64) * 86400
    ix = np.array([4, 4, 9])
    rs = np.array([D.R_TIME, D.R_STOP, D.R_UPPER])
    assert list(SM.fin_index(ix, rs, t, 86400)) == [5, 4, 9]                              # a close exit counts at the next open; a stop within the bar at its own open; no next bar: itself
    tr = {"ie": np.array([2]), "ix": np.array([4]), "reason": np.array([D.R_TIME]), "side": np.array([1], np.int8), "fill": np.array([100.0]), "dist": np.array([4.0])}
    spec = {"swap_mode": 1, "swap_long": -5.0, "swap_short": 1.0, "point": 0.01, "ratios": [1.0] * 7, "f_long": np.nan, "f_short": np.nan}
    fin = SM.financing(tr, t, np.full(10, 100.0), 86400, spec)
    assert fin["nights"][0] == 3                                                           # entry day 2, counted exit at the open of day 5: three midnights
    assert fin["fin_r"][0] == pytest.approx(5 * 0.01 * 3 / 4.0)                            # nights x today's table (points x point), in R
    assert np.isnan(SM.financing(tr, t, np.full(10, 100.0), 86400, None)["fin_r"][0])


def test_parts_are_decided_per_instrument_boundary():
    def trd(t_entry, r):
        n = len(r)
        return {"side": np.ones(n, np.int8), "ie": np.arange(n), "ix": np.arange(n), "t_entry": np.asarray(t_entry, np.int64), "t_exit": np.asarray(t_entry, np.int64) + 1, "r": np.asarray(r, float),
                "reason": np.full(n, D.R_STOP), "held": np.ones(n, np.int64), "stop_a": np.ones(n), "nights": np.zeros(n, np.int64), "fin_r": np.zeros(n), "fill": np.ones(n), "dist": np.ones(n)}
    insts = [("X", 100, trd([50, 99, 100, 150], [1, 1, -1, -1])), ("Y", 200, trd([50, 99, 100, 150], [2, 2, 2, 2]))]
    a = AN.assemble(insts)
    pm = AN.part_masks(a)
    assert list(pm["A"]) == [True, True, False, False, True, True, True, True]          # X is cut at 100, Y at 200
    head = {"tf": "D1", "track": "video", "group": "A9", "cell": "video:A9", "setup": "V2", "filter": "ema200", "exit": "XO20", "variant_id": "T"}
    rows = {(r["part"], r["side"]): r for r in AN.results_rows(a, head)}
    assert rows[("A", "both")]["n"] == 6 and rows[("B", "both")]["n"] == 2
    assert rows[("A", "both")]["mean_r"] == pytest.approx((1 + 1 + 2 * 4) / 6) and rows[("B", "both")]["mean_r"] == pytest.approx(-1.0)
    assert rows[("A", "both")]["n_inst"] == 2


# ------------------------------------------------------------------------------------------ plain-Python reference against the fast implementation
def walk(n, seed, vol=0.01, step=3600):
    rng = np.random.default_rng(seed)
    c = 100.0 * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, vol / 4, n))
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    return o, h, l, c


def atr20(h, l, c):
    from sim.features import atr_wilder
    n = len(c)
    df = pd.DataFrame({"time": 1_500_000_000 + 3600 * np.arange(n), "open": c, "high": h, "low": l, "close": c, "tick_volume": 1})
    return atr_wilder(df)


def compare(v, o, h, l, c, sp, ok, A, max_bars=None):
    tr, res, sig = run(v, o, h, l, c, A=A, sp=sp, ok=ok, max_bars=max_bars)
    ref = R.ref_trades(v, o, h, l, c, sp, ok, A, max_bars)
    assert len(ref) == len(tr["ie"]), (v, len(ref), len(tr["ie"]))
    for k, r in enumerate(ref):
        assert (r["ie"], r["ix"], r["side"], r["reason"], r["sig_i"]) == (tr["ie"][k], tr["ix"][k], tr["side"][k], tr["reason"][k], tr["sig_i"][k]), (v, k)
        for key in ("fill", "dist", "exit_px"):
            assert r[key] == pytest.approx(tr[key][k], rel=1e-12, abs=1e-12), (v, k, key)
    return len(ref)


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
@pytest.mark.parametrize("v", D.DEF_ORDER)
def test_fast_equals_reference_on_random_walks(v, seed):
    n = 2500
    o, h, l, c = walk(n, seed, vol=0.012)
    A = atr20(h, l, c)
    sp = np.full(n, 0.03)
    ok = np.ones(n, bool)
    ok[np.random.default_rng(seed + 10).integers(0, n, 150)] = False
    assert compare(v, o, h, l, c, sp, ok, A) > 5
    compare(v, o, h, l, c, sp, ok, A, max_bars=7)                                       # the bar limit paths


def test_reference_ema_is_pandas_ema():
    c = walk(400, 5)[3]
    for span in (9, 21, 200):
        assert np.allclose(R.ref_ema(list(c), span), S.ema(c, span), equal_nan=True, rtol=1e-13, atol=0)


def real_unit(symbol, tf):
    from research.p3_videoset import data as DT
    try:
        return DT.prep(symbol, tf)
    except Exception as e:                                       # noqa: BLE001
        pytest.skip("real bars not available here: %s: %s" % (type(e).__name__, e))


@pytest.mark.parametrize("symbol, tf, lo, hi", [("EURUSD", "D1", 3000, 6500), ("XAUUSD", "H4", 800, 4400), ("USDJPY", "H1", 20000, 26000)])
def test_fast_equals_reference_on_real_discovery_bars(symbol, tf, lo, hi):
    u = real_unit(symbol, tf)
    sl = slice(lo, min(hi, len(u.t)))
    o, h, l, c, sp, ok, A = (x[sl] for x in (u.o, u.h, u.l, u.c, u.sp, u.ok, u.A))
    total = 0
    for v in D.DEF_ORDER:
        total += compare(v, o, h, l, c, sp, ok, A)
    assert total > 20


def test_v1_equals_the_stage_3f_turtle_kernel_long_side():
    """V1 is I9 with exit EC, long side only, no opposite order. On real bars the long trades of the stage-3f kernel (long rows only, so that no opposite order interferes) are the same trades."""
    from research.p3_indicators import kernel as K3
    from research.p3_indicators import signals as S3
    u = real_unit("EURUSD", "D1")
    tr, res, sig = run("V1", u.o, u.h, u.l, u.c, A=u.A, sp=u.sp, ok=u.ok, comm=u.comm)
    s3 = S3.build(u.frame, "D1", "I9")
    s3 = s3[s3["side"] > 0].reset_index(drop=True)
    t3 = K3.simulate(u.frame, s3, "EC", u.sp, u.comm, ok=u.ok, channel_k=10)
    assert len(t3) == len(tr["ie"]) > 100
    assert np.array_equal(t3["i_entry"].to_numpy(), tr["ie"]) and np.array_equal(t3["i_exit"].to_numpy(), tr["ix"])
    assert np.allclose(t3["entry_px"].to_numpy(), tr["fill"], rtol=1e-12) and np.allclose(t3["exit_px"].to_numpy(), tr["exit_px"], rtol=1e-12)
    assert np.allclose(t3["r_net"].to_numpy(), tr["r"], rtol=1e-9, atol=1e-12)


# ------------------------------------------------------------------------------------------ controls and benchmark
def test_eligible_pools_respect_the_filter_ok_flag_and_the_part():
    t = np.arange(20, dtype=np.int64) * 100
    ok = np.ones(20, bool)
    ok[7] = False
    A = np.full(20, 1.0)
    A[3] = np.nan
    side = np.zeros(20, bool)
    side[[2, 3, 5, 6, 9, 14]] = True                  # the filter holds at these SIGNAL bars: entry bars 3, 4, 6, 7, 10, 15; bar 4 has A[3] = NaN, bar 7 fails the spread test
    pa, pb = CT.eligible(t, ok, A, 1000, side)       # boundary at time 1000 = bar 10
    assert list(pa) == [3, 6] and list(pb) == [10, 15]
    pa, pb = CT.eligible(t, ok, A, 10 ** 9, side)
    assert list(pa) == [3, 6, 10, 15] and len(pb) == 0
    pa, pb = CT.eligible(t, ok, A, 1000, None)
    assert 4 not in list(pa) and 7 not in list(pa) and 1 in list(pa) and 19 in list(pb)


def test_controls_are_reproducible_and_keep_counts_and_filter():
    n = 4000
    o, h, l, c = walk(n, 11, vol=0.01)
    A = atr20(h, l, c)
    sp = np.full(n, 0.02)
    ok = np.ones(n, bool)
    t = 1_500_000_000 + 86400 * np.arange(n, dtype=np.int64)
    comm = 0.0
    tr, res, sig = run("V2", o, h, l, c, A=A, sp=sp, ok=ok)
    side = tr["side"]
    t_entry = t[tr["ie"]]
    bnd = int(t[2500])
    real = [CT.counts_of(side, t_entry, bnd)]
    e = S.ema(c, 200)
    filt = [(c > e, c < e)]
    u = {"t": t, "o": o, "h": h, "l": l, "c": c, "A": A, "sp": sp, "ok": ok, "comm": comm}
    a1 = CT.run_controls([u], filt, [bnd], real, tr["held"].astype(np.int64), 1.5, 20, key1=3)
    a2 = CT.run_controls([u], filt, [bnd], real, tr["held"].astype(np.int64), 1.5, 20, key1=3)
    a3 = CT.run_controls([u], filt, [bnd], real, tr["held"].astype(np.int64), 1.5, 20, key1=4)
    assert np.array_equal(a1, a2) and not np.array_equal(a1, a3)                          # fixed seed: same sets; another row key: other sets
    nA, nB = real[0]["nlA"] + real[0]["nsA"], real[0]["nlB"] + real[0]["nsB"]
    assert nA > 20 and nB > 5
    assert (a1[:, 0, 0] <= nA).all() and (a1[:, 1, 0] <= nB).all() and a1[:, 0, 0].mean() > 0.9 * nA


def test_benchmark_runs_for_every_definition_and_is_reproducible():
    n = 3000
    o, h, l, c = walk(n, 21, vol=0.01)
    A = atr20(h, l, c)
    sp = np.full(n, 0.02)
    ok = np.ones(n, bool)
    t = 1_500_000_000 + 86400 * np.arange(n, dtype=np.int64)
    bnd = int(t[1800])
    u = {"t": t, "o": o, "h": h, "l": l, "c": c, "A": A, "sp": sp, "ok": ok, "comm": 0.0}
    for v in D.DEF_ORDER:
        tr, res, sig = run(v, o, h, l, c, A=A, sp=sp, ok=ok)
        real = [CT.counts_of(tr["side"], t[tr["ie"]], bnd)]
        b1 = CT.run_benchmark([u], real, [bnd], tr["stop_a"], tr["held"].astype(np.int64), v, 12, 1, 7)
        b2 = CT.run_benchmark([u], real, [bnd], tr["stop_a"], tr["held"].astype(np.int64), v, 12, 1, 7)
        assert np.array_equal(b1["mean_A"], b2["mean_A"], equal_nan=True)
        assert (b1["n_A"] > 0).all() and b1["n_A"].max() <= real[0]["nlA"] + real[0]["nsA"]
        if v in D.LONG_ONLY:
            assert real[0]["nsA"] == 0 and real[0]["nsB"] == 0


# ------------------------------------------------------------------------------------------ frozen specification and constants
def test_frozen_specification_hash():
    import hashlib
    assert hashlib.sha256(D.ADDENDUM.read_bytes()).hexdigest() == D.ADDENDUM_SHA == "e87bf30308d5624fad60e13bc6b2973d64143735bce107398e2b790dbd587e37"


def test_rows_and_cells_of_the_addendum():
    assert list(D.ROWS_A) == ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"]
    assert D.ROWS_A["A1"][2] == ("US500", "NAS100", "XAUUSD", "XAGUSD", "BTCUSD") and D.ROWS_A["A8"][2] == ("US500", "JPN225")
    assert [D.ROWS_A[k][1] for k in ("A2", "A3", "A4")] == ["D1", "H4", "H1"] and all(D.ROWS_A[k][0] == "V2" for k in ("A2", "A3", "A4"))
    assert all(D.ROWS_A[k][0] == "V3" for k in ("A5", "A6", "A7")) and D.ROWS_A["A8"][0] == "V4"
    assert len(D.CELLS_B) == 20 and len(set(D.CELLS_B)) == 20
    assert sum(1 for c in D.CELLS_B if c[0] == "D1") == 6 and sum(1 for c in D.CELLS_B if c[0] == "H4") == 7
    assert sum(1 for c in D.CELLS_B if c[0] == "H1") == 4 and sum(1 for c in D.CELLS_B if c[0] == "M15") == 3
    assert D.DEFS["V1"]["stop_a"] == 2.0 and D.DEFS["V2"]["stop_a"] == D.DEFS["V3"]["stop_a"] == 1.5 and D.DEFS["V4"]["stop_a"] == 1.0
    assert (D.DEFS["V1"]["max_bars"], D.DEFS["V2"]["max_bars"], D.DEFS["V3"]["max_bars"]) == (256, 1024, 1024)
    assert (D.CTRL_SETS, D.BENCH_SETS) == (100, 500)


def test_survivor_constants_are_those_of_s3c():
    from research.p3_setups.sim import stats
    assert (D.A_T_MIN, D.B_T_MIN, D.SHARE_MIN) == (stats.A_T_MIN, stats.B_T_MIN, stats.SHARE_MIN) == (3.0, 2.0, 0.60)
    assert (D.A_N_MIN, D.A_N_MIN_D1, D.B_N_MIN, D.B_N_MIN_D1) == (stats.A_N_MIN, stats.A_N_MIN_D1, stats.B_N_MIN, stats.B_N_MIN_D1) == (200, 60, 60, 30)


def test_cell_list_is_the_one_of_s3ar():
    from research.p3_videoset import data as DT
    assert DT.sha256_file(D.CELL_LIST) != ""
    cells = {(c["tf"], c["track"], c["group"]): c for c in DT.parse_cell_list()}
    for key in D.CELLS_B:
        assert key in cells, key


def test_rules_text_is_defined_for_every_definition():
    assert set(D.RULES_TEXT) == set(D.DEFS) == {"V1", "V2", "V3", "V4"}


# ------------------------------------------------------------------------------------------ controls rerun (D-117): a drawn hold of 0 bars is taken as 1
def test_rerun_hold_pool_takes_zero_as_one_and_a_zero_hold_no_longer_blocks_later_entries():
    from research.p3_videoset import run_controls_rerun as RR
    assert list(RR.hold_pool([0, 1, 5, 0])) == [1, 1, 5, 1]
    n = 4000
    o, h, l, c = walk(n, 31, vol=0.01)
    A = atr20(h, l, c)
    sp = np.full(n, 0.02)
    ok = np.ones(n, bool)
    t = 1_500_000_000 + 86400 * np.arange(n, dtype=np.int64)
    tr, res, sig = run("V2", o, h, l, c, A=A, sp=sp, ok=ok)
    bnd = int(t[2500])
    real = [CT.counts_of(tr["side"], t[tr["ie"]], bnd)]
    e = S.ema(c, 200)
    filt = [(c > e, c < e)]
    u = {"t": t, "o": o, "h": h, "l": l, "c": c, "A": A, "sp": sp, "ok": ok, "comm": 0.0}
    held = tr["held"].astype(np.int64).copy()
    held[: max(5, len(held) // 10)] = 0                                                  # a pool with many zeros, as in the first controls
    bad = CT.run_controls([u], filt, [bnd], real, held, 1.5, 10, key1=3)
    good = CT.run_controls([u], filt, [bnd], real, RR.hold_pool(held), 1.5, 10, key1=3)
    nA, nB = real[0]["nlA"] + real[0]["nsA"], real[0]["nlB"] + real[0]["nsB"]
    assert bad[:, 0, 0].mean() < 0.8 * nA                                              # the defect: zeros blocked the set
    assert good[:, 0, 0].mean() == nA and good[:, 1, 0].mean() == nB                    # corrected: as many trades per set as the definition has
