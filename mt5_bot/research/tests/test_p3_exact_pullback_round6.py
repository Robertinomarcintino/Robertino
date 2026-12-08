# -*- coding: utf-8 -*-
"""Round six (R4, R5): the pullback wait is cancelled by every event that would close a trade of the waiting side at a close; no pullback entry on the last candle of the data. Hand-made bars as in
test_p3_exact_pullback.py (flat 100.0, spread 0.2, ATR 2, stop = 1.0 x ATR; signal candle 3: range 100..102, level 101.0 for a long with f = 0.5)."""
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import kernel as K  # noqa: E402
from test_p3_exact_mechanics import FLAT, ev, mk  # noqa: E402

N16 = FLAT + [100.0] * 4
SIG = {"o": 101.0, "h": 102.0, "l": 100.0, "c": 101.5}
AWAY = {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}                 # no touch of 101.0
BACK = {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.5}                  # touches 101.0 (low 100.9) and closes back above it


def run(b, long_idx=(), short_idx=(), xo_l=(), xo_s=(), xq_l=(), xq_s=(), mode="close_back", f=0.5, w=5):
    n = len(b["o"])
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n, *short_idx), ev(n, *xo_l), ev(n, *xo_s), fill_at="signal_close", pb_mode=mode, pb_level=f, pb_wait=w, stop_mult=1.0,
                 xq_long=ev(n, *xq_l), xq_short=ev(n, *xq_s))


def bars():
    return mk(N16, {3: dict(SIG), 4: dict(AWAY), 5: dict(AWAY), 6: dict(BACK), 9: {"l": 90.0}})      # bar 9 stops any open long out


def test_control_without_a_cancel_event_the_entry_is_taken_at_bar_6():
    r = run(bars(), long_idx=[3])
    assert len(r["r"]) == 1 and r["ie"][0] == 6 and r["skips"]["pullback_cancelled"] == 0


@pytest.mark.parametrize("kw", [dict(xo_l=[5]), dict(xq_l=[5])], ids=["own exit mark of the long side", "structure exit of the long side"])
def test_an_event_that_would_close_a_long_cancels_the_long_wait_and_is_counted(kw):
    r = run(bars(), long_idx=[3], **kw)
    s = r["skips"]
    assert len(r["r"]) == 0 and (s["pullback_waits_started"], s["pullback_cancelled"], s["pullback_missed"], s["pullback_restarted"]) == (1, 1, 0, 0)


@pytest.mark.parametrize("kw", [dict(xo_s=[5]), dict(xq_s=[5])], ids=["own exit of the other side", "structure exit of the other side"])
def test_an_event_that_would_close_only_the_other_side_does_not_cancel(kw):
    r = run(bars(), long_idx=[3], **kw)
    assert len(r["r"]) == 1 and r["ie"][0] == 6 and r["skips"]["pullback_cancelled"] == 0


def test_a_short_wait_is_cancelled_by_the_short_sides_own_exit_only():
    # short mark at 3 (level 101.0 for a short); bars 4, 5 stay below 100.9 (no touch), bar 6 touches (ask high 101.1) and closes below
    b = mk(N16, {3: dict(SIG), 4: {"o": 99.5, "h": 99.6, "l": 99.4, "c": 99.5}, 5: {"o": 99.5, "h": 99.6, "l": 99.4, "c": 99.5}, 6: {"o": 100.5, "h": 100.9, "l": 100.4, "c": 100.5}, 9: {"h": 120.0}})
    assert len(run(b, short_idx=[3])["r"]) == 1
    assert len(run(b, short_idx=[3], xo_s=[5])["r"]) == 0 and run(b, short_idx=[3], xo_s=[5])["skips"]["pullback_cancelled"] == 1
    assert len(run(b, short_idx=[3], xo_l=[5])["r"]) == 1


def test_a_candle_with_both_entry_marks_is_a_candle_with_no_mark_and_cancels_nothing():
    r = run(bars(), long_idx=[3, 5], short_idx=[5])
    assert len(r["r"]) == 1 and r["ie"][0] == 6 and r["skips"]["pullback_cancelled"] == 0 and r["skips"]["pullback_waits_started"] == 1


def test_an_exit_event_on_the_signal_candle_itself_does_not_cancel_the_wait():
    r = run(bars(), long_idx=[3], xo_l=[3])
    assert len(r["r"]) == 1 and r["ie"][0] == 6 and r["skips"]["pullback_cancelled"] == 0


def test_touch_trigger_the_cancel_comes_before_the_touch_of_a_later_candle():
    b = mk(N16, {3: dict(SIG), 4: dict(AWAY), 5: dict(AWAY), 6: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.2}, 9: {"l": 90.0}})
    assert len(run(b, long_idx=[3], mode="touch")["r"]) == 1
    r = run(b, long_idx=[3], xo_l=[5], mode="touch")
    assert len(r["r"]) == 0 and r["skips"]["pullback_cancelled"] == 1


def test_touch_fill_comes_first_then_the_close_events_of_the_same_candle_act_on_the_open_position():
    b = mk(N16, {3: dict(SIG), 4: dict(AWAY), 5: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.2}, 9: {"l": 90.0}})
    r = run(b, long_idx=[3], xo_l=[5], mode="touch")
    assert len(r["r"]) == 1 and r["ie"][0] == 5 and r["ix"][0] == 5 and r["reason"][0] == K.R_OWNC and r["skips"]["pullback_cancelled"] == 0
    r = run(b, long_idx=[3], xq_l=[5], mode="touch")
    assert len(r["r"]) == 1 and r["ix"][0] == 5 and r["reason"][0] == K.R_STRUCT


def test_a_wait_cancelled_by_an_exit_event_can_be_followed_by_a_new_mark_of_the_same_candle_or_later():
    r = run(bars(), long_idx=[3, 5], xo_l=[5])
    s = r["skips"]
    assert (s["pullback_waits_started"], s["pullback_cancelled"], s["pullback_restarted"]) == (2, 1, 0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- R5
def last_bar_case(mode):
    over = {13: dict(SIG), 14: dict(AWAY)}
    over[15] = {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.5}          # touch and close back on the LAST candle (index 15)
    return mk(N16, over)


@pytest.mark.parametrize("mode", ["close_back", "touch"])
def test_no_pullback_entry_on_the_last_candle_counted_as_no_entry_bar(mode):
    r = run(last_bar_case(mode), long_idx=[13], mode=mode)
    assert len(r["r"]) == 0 and r["skips"]["no_entry_bar_signal_on_last_bar"] == 1 and r["skips"]["pullback_wait_open_at_data_end"] == 0
    r = run(last_bar_case(mode), long_idx=[13], mode=mode, w=5)
    assert r["skips"]["pullback_waits_started"] == 1


@pytest.mark.parametrize("mode", ["close_back", "touch"])
def test_a_mark_on_the_last_candle_starts_no_wait(mode):
    b = mk(N16, {15: dict(SIG)})
    r = run(b, long_idx=[15], mode=mode)
    assert len(r["r"]) == 0 and r["skips"]["no_entry_bar_signal_on_last_bar"] == 1 and r["skips"]["pullback_waits_started"] == 0


def test_the_same_entry_one_candle_earlier_is_taken():
    over = {12: dict(SIG), 13: dict(AWAY), 14: {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.5}, 15: {"l": 90.0}}
    r = run(mk(N16, over), long_idx=[12])
    assert len(r["r"]) == 1 and r["ie"][0] == 14 and r["skips"]["no_entry_bar_signal_on_last_bar"] == 0
