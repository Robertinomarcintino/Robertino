# -*- coding: utf-8 -*-
"""Part P (round five): the pullback entry mode. Hand-made bars, every number worked out by hand, fill_at signal_close.

Bars as in test_p3_exact_mechanics.mk (flat 100.0, high = open + 0.1, low = open - 0.1, spread 0.2, ATR 2, stop = 1.0 x ATR = 2.0 from the fill) with the overrides of each test. The signal candle is bar 3 unless a
test says otherwise. Long fill at a close = close + 0.2 (the spread of the close time, the next bar's value in these fixtures); short fill = the bid close.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_mechanics import FLAT, ev, mk  # noqa: E402

N14 = FLAT + [100.0] * 4                         # 16 bars


def run(b, long_idx=(), short_idx=(), mode="close_back", f=0.5, w=5, **kw):
    n = len(b["o"])
    kw.setdefault("stop_mult", 1.0)
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n, *short_idx), ev(n, ), ev(n, ), fill_at="signal_close", pb_mode=mode, pb_level=f, pb_wait=w, **kw)


SIG = {"o": 101.0, "h": 102.0, "l": 100.0, "c": 101.5}              # signal candle: range 2.0, middle 101.0


def test_level_arithmetic_both_sides_and_other_fractions():
    # long: L = high - f x range; f = 0.5 -> 101.0, f = 0.25 -> 101.5, f = 1 -> the low 100.0. Short: L = low + f x range: 101.0, 100.5, 102.0.
    # Probe by a bar that touches at exactly the level: a touch candle with low = L closes back above it only if L is the level used.
    for f, lv in ((0.5, 101.0), (0.25, 101.5), (1.0, 100.0)):
        b = mk(N14, {3: dict(SIG), 4: {"o": lv + 0.5, "h": lv + 0.9, "l": lv, "c": lv + 0.5}})          # low == L: a touch (<=), close above L
        r = run(b, long_idx=[3], f=f)
        assert len(r["r"]) == 0 or r["ie"][0] == 4, (f, r["ie"])
        assert r["skips"]["pullback_waits_started"] == 1
        b2 = mk(N14, {3: dict(SIG), 4: {"o": lv + 0.5, "h": lv + 0.9, "l": lv + 0.01, "c": lv + 0.5}})  # low just above L: no touch -> no entry at 4
        r2 = run(b2, long_idx=[3], f=f)
        assert len(r2["r"]) == 0 and r2["skips"]["pullback_missed"] == 1
    for f, lv in ((0.5, 101.0), (0.25, 100.5), (1.0, 102.0)):
        b = mk(N14, {3: dict(SIG), 4: {"o": lv - 0.5, "h": lv - 0.2, "l": lv - 0.9, "c": lv - 0.5}})    # ask high = high + 0.2 == L: touch (>=), close below L
        r = run(b, short_idx=[3], f=f)
        assert len(r["r"]) == 0 or (r["ie"][0] == 4 and r["side"][0] == -1), (f, r["ie"])
        assert r["skips"]["pullback_waits_started"] == 1
        b2 = mk(N14, {3: dict(SIG), 4: {"o": lv - 0.5, "h": lv - 0.21, "l": lv - 0.9, "c": lv - 0.5}})  # ask high just below L: no touch
        r2 = run(b2, short_idx=[3], f=f)
        assert len(r2["r"]) == 0 and r2["skips"]["pullback_missed"] == 1


def test_close_back_touch_and_close_back_in_the_same_candle():
    # signal 3 (L = 101.0). Bar 4: low 100.9 touches, close 101.5 above L -> entry at the close of bar 4: fill 101.5 + 0.2 = 101.7, stop 99.7, R = 2.0. Bar 6 low 99.0 -> exit at the stop price: -1 R.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.6, "l": 100.9, "c": 101.5}, 6: {"l": 99.0}})
    r = run(b, long_idx=[3])
    assert len(r["r"]) == 1 and r["sig_i"][0] == 3 and r["ie"][0] == 4 and r["ix"][0] == 6 and r["side"][0] == 1
    assert r["fill"][0] == pytest.approx(101.7) and r["dist"][0] == pytest.approx(2.0) and r["exit_px"][0] == pytest.approx(99.7) and r["r"][0] == pytest.approx(-1.0)
    s = r["skips"]
    assert (s["pullback_waits_started"], s["pullback_missed"], s["pullback_cancelled_by_opposite"], s["pullback_restarted"]) == (1, 0, 0, 0)


def test_touch_then_close_back_two_candles_later():
    # bar 4 touches (low 100.9) but closes at 100.8 <= L: no entry. Bar 5 does not touch again (low 101.2) but closes at 101.4 > L: the touch since the signal counts -> entry at the close of bar 5: fill 101.6.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.2, "l": 100.9, "c": 100.8}, 5: {"o": 101.3, "h": 101.5, "l": 101.2, "c": 101.4}, 8: {"l": 99.0}})
    r = run(b, long_idx=[3])
    assert len(r["r"]) == 1 and r["sig_i"][0] == 3 and r["ie"][0] == 5 and r["fill"][0] == pytest.approx(101.6) and r["ix"][0] == 8 and r["exit_px"][0] == pytest.approx(99.6)
    # a close above L without any touch is not an entry: bars 4 and 5 above the level with lows 101.2 / 101.3 -> nothing
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.8, "l": 101.2, "c": 101.6}, 5: {"o": 101.5, "h": 101.8, "l": 101.3, "c": 101.6}})
    assert len(run(b, long_idx=[3])["r"]) == 0


def test_no_touch_in_the_window_is_missed_and_a_late_touch_does_not_count():
    # W = 5: window = bars 4 .. 8, all with lows 102.9 > L. Bar 9 touches and closes back but it is outside the window.
    over = {3: dict(SIG)}
    for k in range(4, 9):
        over[k] = {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}
    over[9] = {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.5}
    r = run(mk(N14, over), long_idx=[3])
    assert len(r["r"]) == 0
    s = r["skips"]
    assert (s["pullback_waits_started"], s["pullback_missed"]) == (1, 1)
    # with W = 6 the same bars give the entry at bar 9
    r = run(mk(N14, over), long_idx=[3], w=6)
    assert len(r["r"]) == 0 and r["skips"]["pullback_missed"] == 0 and r["skips"]["incomplete_open_at_data_end"] == 1      # entered at bar 9, still open at the end of the data


def test_opposite_mark_cancels_the_wait_and_starts_its_own_wait():
    # long mark at 3 (L = 101.0), no touch at bar 4 (low 102.9). Short mark at bar 5 (high 102, low 100: L = 101.0 for a short): cancels the long wait. Bar 6 ask high 101.2 >= 101 touches, close 100.5 < L: short entry
    # at the close of 6: fill = bid close 100.5, stop 102.5. Bar 8 high 102.4 (+0.2 = 102.6 >= 102.5) -> exit at 102.5, R = -1. No long trade.
    b = mk(N14, {3: dict(SIG), 4: {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}, 5: {"o": 101.0, "h": 102.0, "l": 100.0, "c": 100.5}, 6: {"o": 100.9, "h": 101.0, "l": 100.4, "c": 100.5},
                 8: {"h": 102.4}})
    r = run(b, long_idx=[3], short_idx=[5])
    assert len(r["r"]) == 1 and r["side"][0] == -1 and r["sig_i"][0] == 5 and r["ie"][0] == 6 and r["fill"][0] == pytest.approx(100.5)
    assert r["exit_px"][0] == pytest.approx(102.5) and r["r"][0] == pytest.approx(-1.0)
    s = r["skips"]
    assert (s["pullback_waits_started"], s["pullback_cancelled_by_opposite"], s["pullback_restarted"], s["pullback_missed"]) == (2, 1, 0, 0)


def test_new_same_side_mark_restarts_the_wait_with_a_new_level_and_window():
    # long marks at 3 (L = 101.0) and at 5 (candle high 104, low 102 -> L = 103.0). Bars 4 and 5 stay above 101 (no touch of the first wait). Bar 6: low 102.9 touches the NEW level, close 103.5 above it: entry at 6.
    b = mk(N14, {3: dict(SIG), 4: {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}, 5: {"o": 103.0, "h": 104.0, "l": 102.0, "c": 103.0}, 6: {"o": 103.2, "h": 103.6, "l": 102.9, "c": 103.5}})
    r = run(b, long_idx=[3, 5])
    s = r["skips"]
    assert (s["pullback_waits_started"], s["pullback_restarted"], s["pullback_missed"]) == (2, 1, 0)
    # entry on the NEW level at the close of bar 6: fill 103.5 + 0.2 = 103.7, stop 101.7; the next bar (flat, open 100.0) gaps through the stop: exit at the open 100.0 (gap), signal candle of the trade = 5
    assert len(r["r"]) == 1 and r["sig_i"][0] == 5 and r["ie"][0] == 6 and r["fill"][0] == pytest.approx(103.7) and r["ix"][0] == 7 and r["reason"][0] == K.R_GAP
    # a mark on the same candle on which the old wait would have triggered: the mark is handled FIRST (the lead's rule, confirmed), so there is no entry at that candle.
    # Old wait (L = 101.0): touched at bar 4 (low 100.9, close 100.8), bar 5 would close back (101.5 > 101.0) but carries a new long mark: new level 102.0 - 0.5 x 1.0 = 101.5, window 6 .. 10; the flat bars after it
    # (open 100) touch it but never close above it -> missed at bar 10, no trade at all.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.2, "l": 100.9, "c": 100.8}, 5: {"o": 101.0, "h": 102.0, "l": 101.0, "c": 101.5}})
    r = run(b, long_idx=[3, 5])
    s = r["skips"]
    assert len(r["r"]) == 0 and (s["pullback_waits_started"], s["pullback_restarted"], s["pullback_missed"]) == (2, 1, 1)


def test_reversal_from_an_open_trade_becomes_a_wait_for_a_pullback():
    # long entered at the close of bar 4 (case above, fill 101.7, stop 99.7). Short mark at bar 6 (flat bar: high 100.1, low 99.9, range 0.2, L = 99.9 + 0.1 = 100.0): the long closes at the close of 6 (opposite
    # signal at close, bid close 100.0: R = (100.0 - 101.7) / 2 = -0.85) and the short does NOT open at that close. Bar 7: ask high 100.1 + 0.2 >= 100.0 touches, close 99.9 < L -> short entry at the close of 7: fill 99.9.
    # Bar 9 high 102.0 (+0.2 >= stop 101.9) -> exit at 101.9, R = -1.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.6, "l": 100.9, "c": 101.5}, 7: {"o": 100.0, "h": 100.1, "l": 99.8, "c": 99.9}, 9: {"h": 102.0}})
    r = run(b, long_idx=[3], short_idx=[6])
    assert len(r["r"]) == 2
    assert (r["side"][0], r["ie"][0], r["ix"][0], r["reason"][0]) == (1, 4, 6, K.R_XCC) and r["exit_px"][0] == pytest.approx(100.0) and r["r"][0] == pytest.approx(-0.85)
    assert (r["side"][1], r["sig_i"][1], r["ie"][1], r["ix"][1]) == (-1, 6, 7, 9) and r["fill"][1] == pytest.approx(99.9) and r["exit_px"][1] == pytest.approx(101.9) and r["r"][1] == pytest.approx(-1.0)
    assert r["skips"]["reversal_entries_taken_at_exit_open"] == 0 if "reversal_entries_taken_at_exit_open" in r["skips"] else True


def test_entry_hour_test_is_applied_at_the_entry_time_and_a_failure_does_not_end_the_wait():
    # the close-time test fails at bar 4 (the touch + close back candle): counted, no entry; the wait goes on; bar 5 closes back above L with the test true: entry at 5.
    n = len(N14)
    okc = np.ones(n, bool)
    okc[4] = False
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.6, "l": 100.9, "c": 101.5}, 5: {"o": 101.3, "h": 101.6, "l": 101.2, "c": 101.5}, 8: {"l": 99.0}})
    r = run(b, long_idx=[3], ok_close=okc)
    assert r["skips"]["entry_hour_fails_spread_test"] == 1 and len(r["r"]) == 1 and r["ie"][0] == 5
    # the test at the SIGNAL candle (bar 3) is not applied: it is false at 3, true at 4 -> entry at 4
    okc = np.ones(n, bool)
    okc[3] = False
    r = run(b, long_idx=[3], ok_close=okc)
    assert r["skips"]["entry_hour_fails_spread_test"] == 0 and r["ie"][0] == 4


def test_stop_comes_from_the_atr_of_the_entry_candle():
    # ATR 2 at the signal candle 3, ATR 4 at the entry candle 4: first stop = 1.0 x 4 = 4.0 from the fill 101.7 -> 97.7
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.6, "l": 100.9, "c": 101.5}, 6: {"l": 97.5}})
    b["atr"] = np.full(len(N14), 2.0)
    b["atr"][4] = 4.0
    r = run(b, long_idx=[3])
    assert r["dist"][0] == pytest.approx(4.0) and r["exit_px"][0] == pytest.approx(97.7) and r["r"][0] == pytest.approx(-1.0)


def test_touch_trigger_fills_at_the_level_and_the_stop_is_tested_on_the_entry_candle():
    # LEAD'S rule (round five): the stop IS tested on the fill candle k itself (bid low for a long, ask high for a short), exit at the stop price.
    # Signal 3 (L = 101.0). Bar 4 opens at 101.5 above the level and trades down to 99.0: touch, the long limit fills at L + spread = 101.2, stop 99.2 (ATR 2 at bar 3). The low 99.0 <= 99.2: stopped on bar 4 at 99.2, R = -1.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 99.0, "c": 100.0}})
    r = run(b, long_idx=[3], mode="touch")
    assert len(r["r"]) == 1 and r["sig_i"][0] == 3 and r["ie"][0] == 4 and r["ix"][0] == 4 and r["reason"][0] == K.R_STOP
    assert r["fill"][0] == pytest.approx(101.2) and r["exit_px"][0] == pytest.approx(99.2) and r["r"][0] == pytest.approx(-1.0)
    # the low stays above the stop (100.9): the trade lives on; bar 6 low 99.0 -> exit at 99.2 on bar 6
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.0}, 6: {"l": 99.0}})
    r = run(b, long_idx=[3], mode="touch")
    assert len(r["r"]) == 1 and r["ie"][0] == 4 and r["ix"][0] == 6 and r["fill"][0] == pytest.approx(101.2) and r["exit_px"][0] == pytest.approx(99.2) and r["r"][0] == pytest.approx(-1.0)
    # short mirror: L = 101.0; bar 4 opens at 100.5 (ask open 100.7 < L), ask high 101.2 >= L: touch, fill at L (bid) = 101.0, stop 103.0. Ask high 101.2 < 103: alive; bar 6 ask high 103.1 -> exit at 103.0, R = -1
    b = mk(N14, {3: dict(SIG), 4: {"o": 100.5, "h": 101.0, "l": 100.4, "c": 100.6}, 6: {"h": 103.0}})
    r = run(b, short_idx=[3], mode="touch")
    assert len(r["r"]) == 1 and r["side"][0] == -1 and r["ie"][0] == 4 and r["ix"][0] == 6 and r["fill"][0] == pytest.approx(101.0) and r["exit_px"][0] == pytest.approx(103.0) and r["r"][0] == pytest.approx(-1.0)
    # the same short with bar 4 high 103.0 (ask 103.2 >= 103.0): stopped on the entry candle itself
    b = mk(N14, {3: dict(SIG), 4: {"o": 100.5, "h": 103.0, "l": 100.4, "c": 100.6}})
    r = run(b, short_idx=[3], mode="touch")
    assert len(r["r"]) == 1 and r["ie"][0] == 4 and r["ix"][0] == 4 and r["exit_px"][0] == pytest.approx(103.0) and r["r"][0] == pytest.approx(-1.0)


def test_touch_trigger_with_a_gap_open_beyond_the_level_fills_at_the_open():
    # long: bar 4 opens at 100.5 <= L = 101.0 -> fill at the ASK open 100.7 (stop 98.7); bar 6 low 98.0 -> exit at 98.7, R = -1
    b = mk(N14, {3: dict(SIG), 4: {"o": 100.5, "h": 100.6, "l": 100.4, "c": 100.5}, 6: {"l": 98.0}})
    r = run(b, long_idx=[3], mode="touch")
    assert r["ie"][0] == 4 and r["ix"][0] == 6 and r["fill"][0] == pytest.approx(100.7) and r["exit_px"][0] == pytest.approx(98.7) and r["r"][0] == pytest.approx(-1.0)
    # the same gap fill with the low of the entry candle at 98.0: stopped on the entry candle at 98.7 (also after a gap fill at the open)
    b = mk(N14, {3: dict(SIG), 4: {"o": 100.5, "h": 100.6, "l": 98.0, "c": 100.5}})
    r = run(b, long_idx=[3], mode="touch")
    assert r["ie"][0] == 4 and r["ix"][0] == 4 and r["reason"][0] == K.R_STOP and r["fill"][0] == pytest.approx(100.7) and r["exit_px"][0] == pytest.approx(98.7) and r["r"][0] == pytest.approx(-1.0)
    # short: bar 4 opens at 101.5 (ask open 101.7 >= L = 101.0) -> fill at the bid open 101.5 (stop 103.5); bar 6 ask high 103.6 -> exit at 103.5, R = -1; with the high 103.4 on bar 4 (ask 103.6): stopped on bar 4
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 101.4, "c": 101.5}, 6: {"h": 103.4}})
    r = run(b, short_idx=[3], mode="touch")
    assert r["ie"][0] == 4 and r["ix"][0] == 6 and r["fill"][0] == pytest.approx(101.5) and r["exit_px"][0] == pytest.approx(103.5) and r["r"][0] == pytest.approx(-1.0)
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 103.4, "l": 101.4, "c": 101.5}})
    r = run(b, short_idx=[3], mode="touch")
    assert r["ie"][0] == 4 and r["ix"][0] == 4 and r["exit_px"][0] == pytest.approx(103.5) and r["r"][0] == pytest.approx(-1.0)


def test_touch_trigger_reads_the_atr_and_the_own_levels_of_the_candle_before_the_fill():
    # LEAD'S rule: no look-ahead. ATR 2 at bar 3, 4 at the fill bar 4: the stop distance is 1.0 x ATR[3] = 2.0 (close_back reads the entry candle's ATR: 4.0, see the earlier test)
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.0}, 6: {"l": 90.0}})
    b["atr"] = np.full(len(N14), 2.0)
    b["atr"][4] = 4.0
    r = run(b, long_idx=[3], mode="touch")
    assert r["dist"][0] == pytest.approx(2.0) and r["exit_px"][0] == pytest.approx(99.2)
    # no ATR at bar k - 1: no entry on bar 4, counted as today (ATR undefined); the wait goes on and bar 5 (touch again, ATR[4] = 4) fills with the distance 4.0
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.0}, 5: {"o": 101.3, "h": 101.4, "l": 100.95, "c": 101.2}, 8: {"l": 90.0}})
    b["atr"] = np.full(len(N14), 2.0)
    b["atr"][3] = np.nan
    b["atr"][4] = 4.0
    r = run(b, long_idx=[3], mode="touch")
    assert r["skips"]["atr_undefined"] == 1 and len(r["r"]) == 1 and r["ie"][0] == 5 and r["dist"][0] == pytest.approx(4.0)
    # own levels: the stop level of bar 3 (99.0) is used, not the one of the fill bar 4 (97.0); the target level of bar 3 (103.0) likewise (110.0 at bar 4). Fill 101.2 -> distance 2.2.
    n = len(N14)
    sl, tl = np.full(n, np.nan), np.full(n, np.nan)
    sl[3], sl[4], tl[3], tl[4] = 99.0, 97.0, 103.0, 110.0
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.0}, 6: {"h": 103.0}})
    r = run(b, long_idx=[3], mode="touch", stop_mode="own_fixed", stop_long=sl, stop_short=sl, target_mode="own_fixed", target_long=tl, target_short=tl)
    assert r["dist"][0] == pytest.approx(2.2) and r["ix"][0] == 6 and r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(103.0)
    # the level missing at bar 3 (NaN): no entry, counted
    sl2 = sl.copy()
    sl2[3] = np.nan
    r = run(b, long_idx=[3], mode="touch", stop_mode="own_fixed", stop_long=sl2, stop_short=sl2, target_mode="own_fixed", target_long=tl, target_short=tl)
    # (the wait goes on: bar 5 touches again and fills with the levels of bar 4; that trade is still open at the end of the data)
    assert r["skips"]["own_stop_level_missing"] == 1 and len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_touch_trigger_does_not_test_the_target_on_the_entry_candle():
    # fill 101.2, R = 2.0, target 1 R = 103.2. The entry candle's high 104.0 is above it, but the order of the touch and the high inside the candle is unknown: not tested on bar 4.
    # Bar 6 high 104.0 -> target exit at 103.2 on bar 6.
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 104.0, "l": 100.9, "c": 101.0}, 6: {"h": 104.0}})
    r = run(b, long_idx=[3], mode="touch", target_mode="r_multiple", target_r=1.0)
    assert len(r["r"]) == 1 and r["ie"][0] == 4 and r["ix"][0] == 6 and r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(103.2) and r["r"][0] == pytest.approx(1.0)


def test_touch_trigger_opposite_mark_on_the_entry_candle_closes_the_trade_at_that_close():
    # long touched and filled at 101.2 inside bar 4; the short mark known at the close of bar 4 closes the long at that close (bid 100.0: R = (100.0 - 101.2) / 2 = -0.6) and starts a short wait
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 100.0}})
    r = run(b, long_idx=[3], short_idx=[4], mode="touch")
    assert len(r["r"]) == 1 and r["ie"][0] == 4 and r["ix"][0] == 4 and r["reason"][0] == K.R_XCC and r["r"][0] == pytest.approx(-0.6)


def test_default_mode_is_byte_identical_and_the_skip_names_are_unchanged():
    b = mk(N14, {3: dict(SIG), 6: {"l": 99.0}})
    a = K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(16, 3), ev(16), ev(16), ev(16), fill_at="signal_close", stop_mult=1.0)
    c = K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(16, 3), ev(16), ev(16), ev(16), fill_at="signal_close", stop_mult=1.0, pb_mode="none", pb_level=0.3, pb_wait=9)
    assert set(a["skips"]) == {K.SKIP_NAMES[i] for i in range(K.N_SK_BASE)} and a["skips"] == c["skips"]
    for k in ("r", "ie", "ix", "fill", "exit_px", "sig_i", "reason"):
        assert np.array_equal(a[k], c[k])
    assert a["ie"][0] == 3                                                       # the fill is at the close of the signal candle itself
    with pytest.raises(ValueError):
        K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(16, 3), ev(16), ev(16), ev(16), fill_at="next_open", pb_mode="touch")


# ---------------------------------------------------------------------------------------------------------------------------------------------------- unit field, ids, engine
def base_unit(**extra):
    d = {"instrument": "EURUSD", "tf": "D1", "htf": None, "fill_at": "signal_close", "components": [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": None, "warmup": 9}],
         "entry": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}}
    d.update(extra)
    return d


def test_default_entry_mode_leaves_ids_and_hashes_alone_and_a_pullback_unit_has_its_own_ids():
    u0 = U.Unit.from_dict(base_unit())
    u1 = U.Unit.from_dict(base_unit(entry_mode={"mode": "signal_close"}))
    assert u0.rules_hash == u1.rules_hash and u0.setup_id == u1.setup_id and "entry_mode" not in u0.to_dict() and u0.entry_mode == {"mode": "signal_close"}
    up = U.Unit.from_dict(base_unit(entry_mode={"mode": "pullback"}))
    assert up.entry_mode == {"mode": "pullback", "level": 0.5, "wait": 5, "trigger": "close_back"} and up.setup_id != u0.setup_id and up.rules_hash != u0.rules_hash and up.to_dict()["entry_mode"]["wait"] == 5
    ut = U.Unit.from_dict(base_unit(entry_mode={"mode": "pullback", "trigger": "touch"}))
    assert ut.setup_id != up.setup_id
    # a given id / hash is checked against the rebuilt one, round trip through the dict
    assert U.Unit.from_dict(up.to_dict(with_hash=True)).rules_hash == up.rules_hash
    for bad in ({"mode": "pullback", "level": 1.5}, {"mode": "pullback", "wait": 0}, {"mode": "pullback", "trigger": "x"}, {"mode": "pullback", "foo": 1}, {"mode": "other"}, {"mode": "signal_close", "wait": 3}):
        with pytest.raises(ValueError):
            U.Unit.from_dict(base_unit(entry_mode=bad))
    with pytest.raises(ValueError):
        U.Unit.from_dict(base_unit(entry_mode={"mode": "pullback"}, fill_at="next_open"))


def chart_of(b, tf="D1"):
    n = len(b["o"])
    return E.ChartData(symbol="EURUSD", tf=tf, t=1_300_000_000 + np.arange(n, dtype=np.int64) * 86400, o=b["o"], h=b["h"], l=b["l"], c=b["c"], sp=b["sp"], ok=b["ok"], comm=0.0, key="pb%d" % n, track="long")


def test_simulate_counts_fill_times_and_the_pullback_counters_only_for_pullback_units():
    b = mk(N14, {3: dict(SIG), 4: {"o": 101.0, "h": 101.6, "l": 100.9, "c": 101.5}, 6: {"l": 99.0}})
    ch = chart_of(b)
    n = len(ch.t)
    ex = U.normalize_exit({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}})
    args = dict(exit_rule=ex, atr=b["atr"], warmup=-1, fill_at="signal_close")
    tr, cn = E.simulate(ch, ev(n, 3), ev(n), ev(n), ev(n), entry_mode={"mode": "pullback", "level": 0.5, "wait": 5, "trigger": "close_back"}, **args)
    assert cn["pullback_waits_started"] == 1 and cn["pullback_missed"] == 0 and tr["ie"][0] == 4 and tr["sig_i"][0] == 3
    assert tr["t_entry"][0] == ch.t[4] + 86400 and tr["t_exit"][0] == ch.t[6]                  # a close fill: the close time of the entry candle
    assert tr["stop_a"][0] == pytest.approx(1.0)                                              # the stop distance / the ATR of the entry candle
    tr, cn = E.simulate(ch, ev(n, 3), ev(n), ev(n), ev(n), entry_mode={"mode": "pullback", "level": 0.5, "wait": 5, "trigger": "touch"}, **args)
    assert tr["ie"][0] == 4 and tr["t_entry"][0] == ch.t[4]                                    # a limit fill inside the candle: the open time of the candle
    tr, cn = E.simulate(ch, ev(n, 3), ev(n), ev(n), ev(n), **args)
    assert "pullback_waits_started" not in cn and tr["ie"][0] == 3 and tr["t_entry"][0] == ch.t[3] + 86400


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the list maker
def test_list_maker_default_is_byte_identical_and_pullback_lists_have_their_own_ids_and_header(tmp_path):
    import json

    from research.p3_exact import make_level as ML  # noqa: E402
    from test_p3_exact_make_level import CHARTS, TW, no_twin  # noqa: E402
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    old = ML.make_level("alone", "A", "T-P", **kw)
    same = ML.make_level("alone", "A", "T-P", entry_mode={"mode": "signal_close"}, **kw)
    assert old["json_text"] == same["json_text"] and "entry_mode" not in json.loads(old["json_text"]) and "Pullback entry" not in old["md_text"]
    pb = ML.make_level("alone", "A", "T-P", entry_mode={"mode": "pullback", "level": 0.4, "wait": 3, "trigger": "touch"}, **kw)
    h = json.loads(pb["json_text"])
    assert h["entry_mode"] == {"mode": "pullback", "level": 0.4, "wait": 3, "trigger": "touch"} and "pb0.4_3_touch_" in h["list_id"] and h["n_units"] == len(json.loads(old["json_text"])["units"])
    assert all(u["entry_mode"]["wait"] == 3 for u in h["units"])
    ids_old = {u["unit_id"] for u in json.loads(old["json_text"])["units"]}
    assert not ids_old & {u["unit_id"] for u in h["units"]}                           # a pullback unit never has the id of the same setup with the close entry
    assert "Pullback entry" in pb["md_text"] and "O-228" in pb["md_text"] and "touch" in pb["md_text"]
    p = tmp_path / "u.json"
    p.write_text(pb["json_text"], encoding="utf-8")
    units, header, sha = U.load_unit_list(p, U.sha256_file(p))                       # the list reloads and every id and hash is checked against the rebuilt ones
    assert len(units) == h["n_units"] and all(u.entry_mode["trigger"] == "touch" for u in units)
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-P", entry_mode={"mode": "pullback", "wait": 0}, **kw)
    # pairs level and one-sided lists carry the entry mode too
    pr = ML.make_level("pairs", "A", "T-P", entry_mode={"mode": "pullback"}, **kw)
    assert all(u.entry_mode["mode"] == "pullback" for u in pr["units"]) and pr["units"]
    sd = ML.make_level("alone", "A", "T-P", entry_mode={"mode": "pullback"}, sides="long", **kw)
    assert all(u.entry_mode["mode"] == "pullback" and u.exit["sides"] == "long" for u in sd["units"]) and "onlyonly" not in json.loads(sd["json_text"])["list_id"]
