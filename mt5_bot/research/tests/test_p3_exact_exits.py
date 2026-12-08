# -*- coding: utf-8 -*-
"""Part E (round four): break-even stop, trailing stop on an indicator's line, R-multiple target, opposite events ignored while in a position. Hand-made bars, every number worked out by hand,
fill_at signal_close. Bars as in test_p3_exact_mechanics.mk: high = open + 0.1, low = open - 0.1, close = open (100.0), spread 0.2, ATR 2, first stop 1.0 x ATR = 2.0 from the fill.
Long fill = 100.2 (ask), first stop 98.2; short fill = 100.0 (bid), first stop 102.0 (triggered when high + spread reaches it)."""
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

N12 = FLAT + [100.0] * 4                       # 16 bars


def run(b, long_idx=(), short_idx=(), xl=(), xs=(), **kw):
    n = len(b["o"])
    kw.setdefault("stop_mult", 1.0)
    kw.setdefault("fill_at", "signal_close")
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n, *short_idx), ev(n, *xl), ev(n, *xs), **kw)


def line(n, vals):
    a = np.full(n, np.nan)
    for i, v in vals.items():
        a[i] = v
    return a


# ---------------------------------------------------------------------------------------------------------------------------------------------------- E2 break-even
def test_breakeven_long_trigger_bar_keeps_the_first_stop_and_the_stop_is_the_fill_from_the_next_bar():
    # long filled at close 2 (100.2), R = 2.0, trigger 1.0 R = 102.2. Bar 4 high 102.3 reaches it; its low 100.1 is below the new stop 100.2 but the trigger bar keeps the first stop 98.2 -> no exit on bar 4.
    # Bar 5 low 100.1 <= 100.2 -> exit AT the stop price 100.2 = the fill: R = 0 (the spread is in the fill, the commission is not charged here).
    # (bar 5 opens at 100.5 above the stop; a bar that opens AT 100.0, below the ask-based fill, is a gap exit at the open: see the next test)
    b = mk(FLAT, {4: {"h": 102.3, "l": 100.1}, 5: {"o": 100.5, "h": 100.6, "l": 100.1, "c": 100.5}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert len(r["r"]) == 1 and r["ie"][0] == 2 and r["ix"][0] == 5 and r["reason"][0] == K.R_TRAIL
    assert r["fill"][0] == pytest.approx(100.2) and r["dist"][0] == pytest.approx(2.0) and r["exit_px"][0] == pytest.approx(100.2) and r["r"][0] == pytest.approx(0.0)
    # with a commission of 0.1 (price units) the same trade shows -0.05 R: comm / dist
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, comm=0.1)
    assert r["r"][0] == pytest.approx(-0.05)


def test_breakeven_stop_at_the_ask_fill_of_a_long_is_above_a_flat_bid_open_so_the_result_is_a_small_loss():
    # what the kernel's price conventions give: the long fill 100.2 is the ASK, bars are BID prices; a bar that opens at the bid 100.0 is below the stop 100.2 -> gap exit at the open 100.0, R = (100.0 - 100.2) / 2 = -0.1
    # (= minus the spread in R). A bar that trades through 100.2 from above exits at 100.2: R = 0 (previous test). The short mirror: stop 100.0 (the bid fill), a flat open 100.0 + spread 0.2 = 100.2 >= stop: gap exit at 100.2, R = -0.1.
    r = run(mk(FLAT, {4: {"h": 102.3}}), long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_GAP and r["exit_px"][0] == pytest.approx(100.0) and r["r"][0] == pytest.approx(-0.1)
    r = run(mk(FLAT, {4: {"l": 97.9}}), short_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_GAP and r["exit_px"][0] == pytest.approx(100.2) and r["r"][0] == pytest.approx(-0.1)


def test_breakeven_the_first_stop_still_acts_before_the_trigger_and_in_the_trigger_bar():
    # trigger never reached: the first stop 98.2 acts (bar 5 low 98.0): -1 R
    r = run(mk(FLAT, {5: {"l": 98.0}}), long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert r["ix"][0] == 5 and r["exit_px"][0] == pytest.approx(98.2) and r["r"][0] == pytest.approx(-1.0) and r["reason"][0] == K.R_STOP
    # the trigger bar itself touches the first stop (high 102.3 and low 98.0 in one bar): the stop wins (stop before anything else in a bar)
    r = run(mk(FLAT, {4: {"h": 102.3, "l": 98.0}}), long_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert r["ix"][0] == 4 and r["exit_px"][0] == pytest.approx(98.2) and r["reason"][0] == K.R_STOP


def test_breakeven_trigger_two_r_and_a_gap_below_the_moved_stop():
    # trigger 2 R = 104.2: bar 4 high 104.3 reaches it; bar 5 opens at 99.0 (below the stop 100.2): gap exit at the open 99.0, R = (99.0 - 100.2) / 2 = -0.6
    r = run(mk(FLAT, {4: {"h": 104.3}, 5: {"o": 99.0, "h": 99.1, "l": 98.9, "c": 99.0}}), long_idx=[2], stop_mode="breakeven", trigger_r=2.0)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_GAP and r["exit_px"][0] == pytest.approx(99.0) and r["r"][0] == pytest.approx(-0.6)


def test_breakeven_short():
    # short filled at close 2 (100.0), first stop 102.0, R = 2.0, trigger when the low reaches 98.0. Bar 4: low 97.9, high 99.9 (high + spread 100.1 > new stop 100.0, but the trigger bar keeps 102.0).
    # Bar 5: high 99.9 -> high + spread 100.1 >= 100.0 -> exit at 100.0 = the fill, R = 0.
    b = mk(FLAT, {4: {"h": 99.9, "l": 97.9}, 5: {"o": 99.5, "h": 99.9, "l": 99.4, "c": 99.5}})
    r = run(b, short_idx=[2], stop_mode="breakeven", trigger_r=1.0)
    assert len(r["r"]) == 1 and r["side"][0] == -1 and r["ix"][0] == 5 and r["reason"][0] == K.R_TRAIL
    assert r["fill"][0] == pytest.approx(100.0) and r["exit_px"][0] == pytest.approx(100.0) and r["r"][0] == pytest.approx(0.0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- E4 target in R
def test_r_multiple_target_long_and_short_stop_first_inside_a_bar():
    # long: target = 100.2 + 2 x 2.0 = 104.2; bar 6 high 104.3 -> fills at 104.2, R = +2.0
    r = run(mk(FLAT, {6: {"h": 104.3}}), long_idx=[2], target_mode="r_multiple", target_r=2.0)
    assert r["ix"][0] == 6 and r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(104.2) and r["r"][0] == pytest.approx(2.0)
    # the same bar also dips through the stop 98.2: the stop first
    r = run(mk(FLAT, {6: {"h": 104.3, "l": 98.0}}), long_idx=[2], target_mode="r_multiple", target_r=2.0)
    assert r["reason"][0] == K.R_STOP and r["r"][0] == pytest.approx(-1.0)
    # short: target = 100.0 - 3 x 2.0 = 94.0 (r = 3); reached when low + spread <= 94.0, bar 7 low 93.7 (+0.2 = 93.9)
    r = run(mk(FLAT, {7: {"l": 93.7}}), short_idx=[2], target_mode="r_multiple", target_r=3.0)
    assert r["ix"][0] == 7 and r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(94.0) and r["r"][0] == pytest.approx(3.0)
    # a bar that only reaches 2 R does not hit a 3 R target
    r = run(mk(FLAT, {7: {"l": 95.9}}), short_idx=[2], target_mode="r_multiple", target_r=3.0)
    assert len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_r_multiple_target_with_the_breakeven_stop_and_a_stop_that_is_not_the_atr_one():
    # break-even + 2 R target: R is the FIRST distance, the stop moves, the target does not
    b = mk(FLAT, {4: {"h": 102.3}, 5: {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}, 6: {"o": 103.0, "h": 104.3, "l": 102.9, "c": 103.0}})
    r = run(b, long_idx=[2], stop_mode="breakeven", trigger_r=1.0, target_mode="r_multiple", target_r=2.0)
    assert r["ix"][0] == 6 and r["reason"][0] == K.R_TARGET and r["r"][0] == pytest.approx(2.0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- E3 trailing stop on a line
def test_trail_band_long():
    n = len(N12)
    # long filled at close 2 (100.2), first stop 98.2. Line values (long key) at the close of bar j become the stop for the bars after j when defined, below the close (100.0) and higher than the stop.
    # bar 2 (the fill bar): 99.0 -> stop 99.0. bar 3: 99.5 -> 99.5. bar 4: 99.2 (lower) ignored. bar 5: 100.5 (above the close) ignored. bar 6: NaN ignored. bar 7: low 99.4 <= 99.5 -> exit at 99.5.
    ln = line(n, {2: 99.0, 3: 99.5, 4: 99.2, 5: 100.5})
    b = mk(N12, {7: {"l": 99.4}})
    r = run(b, long_idx=[2], stop_mode="trail_band", stop_long=ln, stop_short=ln)
    assert len(r["r"]) == 1 and r["ix"][0] == 7 and r["reason"][0] == K.R_TRAIL and r["exit_px"][0] == pytest.approx(99.5)
    assert r["dist"][0] == pytest.approx(2.0) and r["r"][0] == pytest.approx((99.5 - 100.2) / 2.0)
    # the line value of the fill bar itself is read at the fill: a bar 3 low of 98.9 does not stop (stop is 99.0 from bar 3 on only if the low is below it: 98.9 <= 99.0 -> exits at 99.0)
    r = run(mk(N12, {3: {"l": 98.9}}), long_idx=[2], stop_mode="trail_band", stop_long=ln, stop_short=ln)
    assert r["ix"][0] == 3 and r["exit_px"][0] == pytest.approx(99.0) and r["reason"][0] == K.R_TRAIL
    # an undefined line at the fill bar and everything after: the first stop acts
    r = run(mk(N12, {5: {"l": 98.0}}), long_idx=[2], stop_mode="trail_band", stop_long=line(n, {}), stop_short=line(n, {}))
    assert r["ix"][0] == 5 and r["exit_px"][0] == pytest.approx(98.2) and r["reason"][0] == K.R_STOP


def test_trail_band_short_and_line_never_moves_back():
    n = len(N12)
    # short filled at close 2 (100.0), first stop 102.0. Short line: bar 2: 101.0 -> 101.0. bar 3: 100.8 -> 100.8. bar 4 NaN. bar 5: 99.5 (below the close, not protective) ignored. bar 6: 101.5 (worse) ignored.
    # bar 7: high 100.7 + spread 0.2 = 100.9 >= 100.8 -> exit at 100.8, R = (100.0 - 100.8) / 2 = -0.4
    ln = line(n, {2: 101.0, 3: 100.8, 5: 99.5, 6: 101.5})
    r = run(mk(N12, {7: {"h": 100.7}}), short_idx=[2], stop_mode="trail_band", stop_long=ln, stop_short=ln)
    assert len(r["r"]) == 1 and r["ix"][0] == 7 and r["reason"][0] == K.R_TRAIL and r["exit_px"][0] == pytest.approx(100.8) and r["r"][0] == pytest.approx(-0.4)
    # separate keys: a long trade reads the long line only (the short line has a nonsense value that would stop it at once)
    ll, ss = line(n, {2: 99.0}), line(n, {2: 105.0, 3: 105.0})
    r = run(mk(N12, {6: {"l": 98.9}}), long_idx=[2], stop_mode="trail_band", stop_long=ll, stop_short=ss)
    assert r["ix"][0] == 6 and r["exit_px"][0] == pytest.approx(99.0)


def test_trail_band_works_after_a_reversal_at_the_same_close():
    n = len(N12)
    ln = line(n, {2: 99.0, 6: 101.0})
    # long at 2, short event at 6: the long closes at the bid close 100.0 and the short opens at 100.0 (stop 102.0, then the line value 101.0 of bar 6 = the fill bar of the short is above the close: stop 101.0)
    r = run(mk(N12, {9: {"h": 101.0}}), long_idx=[2], short_idx=[6], stop_mode="trail_band", stop_long=ln, stop_short=ln)
    assert list(r["side"]) == [1, -1] and r["ix"][1] == 9 and r["exit_px"][1] == pytest.approx(101.0)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- E5 opposite events ignored
def test_opposite_exits_false_ignores_the_opposite_event_and_does_not_remember_it():
    b = mk(N12, {9: {"l": 98.0}})
    # long at 2; short event at 5 ignored (counted); the long ends by its stop at bar 9; the short event of bar 5 is NOT remembered: nothing opens at bar 9 or after; a short event at 12 (flat) opens a short
    r = run(b, long_idx=[2], short_idx=[5, 12], opposite_exits=False)
    assert list(r["side"]) == [1] and list(r["ix"]) == [9] and r["reason"][0] == K.R_STOP
    assert r["skips"]["opposite_event_ignored_in_position"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 1      # the short of bar 12 is open at the data end
    # with opposite_exits true the same events reverse at 5
    r = run(b, long_idx=[2], short_idx=[5, 12])
    assert list(r["side"]) == [1] and r["reason"][0] == K.R_XCC and r["ix"][0] == 5 and r["skips"]["reversal_entries_taken_at_exit_open"] == 1
    # an own exit event still closes with opposite_exits false
    r = run(b, long_idx=[2], short_idx=[5], xl=[7], opposite_exits=False)
    assert r["ix"][0] == 7 and r["reason"][0] == K.R_OWNC


# ---------------------------------------------------------------------------------------------------------------------------------------------------- units and engine
def test_normalize_exit_accepts_the_new_blocks_and_old_hashes_do_not_change():
    ex = U.normalize_exit({"stop": {"mode": "breakeven"}, "target": {"mode": "r_multiple", "r": 2.0}})
    assert ex["stop"] == {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": 1.0} and ex["target"] == {"mode": "r_multiple", "r": 2.0}
    tb = U.normalize_exit({"stop": {"mode": "trail_band", "comp": "b", "long_key": "x", "short_key": "y"}})
    assert tb["stop"]["init"] == {"atr_len": 14, "mult": 1.5}
    for bad in ({"stop": {"mode": "breakeven", "trigger_r": 0}}, {"stop": {"mode": "trail_band", "comp": "b", "long_key": "x"}}, {"target": {"mode": "r_multiple", "r": 0}}):
        with pytest.raises(ValueError):
            U.normalize_exit(bad)
    assert U.normalize_exit(None) == U.DEFAULT_EXIT


def test_unit_with_a_band_component_end_to_end():
    from test_p3_exact_round3 import _flat_chart
    n = 60
    comps = [{"name": "a", "indicator": "b", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": None, "warmup": 20},
             {"name": "b", "indicator": "ln", "role": "own_stop", "keys": ["lo", "hi"], "params": {}, "tf": None, "warmup": 30}]
    d = {"instrument": "TST", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"},
         "exit": {"stop": {"mode": "trail_band", "comp": "b", "long_key": "lo", "short_key": "hi", "init": {"atr_len": 14, "mult": 1.5}}, "target": {"mode": "r_multiple", "r": 3.0}, "opposite_exits": False}}
    u = U.Unit.from_dict(d)
    assert "b" in {c.name for c in u.components}

    def compute(name, bars, params):
        if name == "b":
            return {"buy": ev(n, 25, 40), "sell": ev(n, 35)}
        lo = np.full(n, np.nan)
        lo[32:] = 99.0                                                  # a line below the close 100 from bar 32
        return {"lo": lo, "hi": np.full(n, np.nan)}
    compute.kinds = {"buy": "event", "sell": "event", "lo": "value", "hi": "value"}
    ch = _flat_chart(n)
    r = E.run_unit(u, ch, compute=compute)
    assert r.warmup_end == 30                                         # the largest warm-up of all components
    # buy at 25 and the sell at 35 are in the discard stretch only for 25 (<= 30): the buy at 40 opens a long (fill 100.0, ATR 1.0 -> first stop 98.5), line 99.0 from bar 40 -> stop 99.0;
    # the flat bars never reach 99.0 or the target 103.0: open at the end. The sell mark at 35 opens nothing in a position? -> flat at 35, opens a short at 35 (after the warm-up), which the buy at 40 ignores (opposite_exits false)
    assert r.counts["discarded_by_warmup_long"] == 1 and r.counts["opposite_event_ignored_in_position"] == 1 and r.counts["incomplete_open_at_data_end"] == 1
