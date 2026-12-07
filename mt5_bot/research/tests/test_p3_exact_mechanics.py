# -*- coding: utf-8 -*-
"""Exact-indicator track, engine mechanics M1 to M10 on hand-made bars, with every number worked out by hand (no market data).

Bars are built from a list of opens: high = open + 0.1, low = open - 0.1, close = open, unless a bar is overridden. Spread 0.2 per bar, ATR 2, stop = 1.0 x ATR = 2.0 from the fill unless a test says otherwise.
Long fill = open + 0.2 (ask), short fill = open (bid); a long's stop 2.0 below its fill, a short's stop 2.0 above (ask side: triggered when high + spread reaches it).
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
from research.common import dataloader as dl  # noqa: E402

SP = 0.2


def mk(opens, over=None, sp=SP):
    o = np.asarray(opens, float)
    h, l, c = o + 0.1, o - 0.1, o.copy()
    for i, d in (over or {}).items():
        h[i] = d.get("h", h[i])
        l[i] = d.get("l", l[i])
        c[i] = d.get("c", c[i])
        o[i] = d.get("o", o[i])
    n = len(o)
    return dict(o=o, h=h, l=l, c=c, sp=np.full(n, sp), ok=np.ones(n, bool), atr=np.full(n, 2.0))


def ev(n, *idx):
    a = np.zeros(n, bool)
    a[list(idx)] = True
    return a


def run(b, long_idx=(), short_idx=(), xl=(), xs=(), **kw):
    n = len(b["o"])
    kw.setdefault("stop_mult", 1.0)
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n, *short_idx), ev(n, *xl), ev(n, *xs), **kw)


FLAT = [100.0] * 12


# ------------------------------------------------------------------------------------------------------------------------------------------ M1 entry at the next open, ask / bid, stop
def test_m1_long_entry_at_next_open_pays_ask_and_stop_inside_bar():
    b = mk(FLAT, {5: {"l": 98.0}})                     # low 98.0 <= stop 98.2
    r = run(b, long_idx=[2])
    assert len(r["r"]) == 1
    assert r["ie"][0] == 3 and r["ix"][0] == 5 and r["side"][0] == 1
    assert r["fill"][0] == pytest.approx(100.2) and r["dist"][0] == pytest.approx(2.0)
    assert r["exit_px"][0] == pytest.approx(98.2) and r["reason"][0] == K.R_STOP
    assert r["r"][0] == pytest.approx(-1.0)             # (98.2 - 100.2) / 2


def test_m1_short_entry_at_bid_and_stop_on_ask_side():
    b = mk(FLAT, {5: {"h": 101.9}})                    # high + spread = 102.1 >= stop 102.0
    r = run(b, short_idx=[2])
    assert r["ie"][0] == 3 and r["ix"][0] == 5 and r["side"][0] == -1
    assert r["fill"][0] == pytest.approx(100.0)
    assert r["exit_px"][0] == pytest.approx(102.0) and r["reason"][0] == K.R_STOP
    assert r["r"][0] == pytest.approx(-1.0)


def test_stop_hit_on_the_entry_bar():
    r = run(mk(FLAT, {3: {"l": 98.0}}), long_idx=[2])
    assert r["ie"][0] == 3 and r["ix"][0] == 3 and r["reason"][0] == K.R_STOP and r["r"][0] == pytest.approx(-1.0)
    r = run(mk(FLAT, {3: {"h": 101.9}}), short_idx=[2])
    assert r["ie"][0] == 3 and r["ix"][0] == 3 and r["reason"][0] == K.R_STOP and r["r"][0] == pytest.approx(-1.0)


def test_gap_through_the_stop_fills_at_the_open():
    r = run(mk(FLAT, {6: {"o": 97.0, "h": 97.1, "l": 96.9, "c": 97.0}}), long_idx=[2])
    assert r["ix"][0] == 6 and r["reason"][0] == K.R_GAP
    assert r["exit_px"][0] == pytest.approx(97.0) and r["r"][0] == pytest.approx((97.0 - 100.2) / 2.0)          # -1.6
    r = run(mk(FLAT, {6: {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}}), short_idx=[2])
    assert r["ix"][0] == 6 and r["reason"][0] == K.R_GAP
    assert r["exit_px"][0] == pytest.approx(103.2) and r["r"][0] == pytest.approx(-(103.2 - 100.0) / 2.0)       # -1.6


def test_commission_is_charged_in_r():
    r = run(mk(FLAT, {5: {"l": 98.0}}), long_idx=[2], comm=0.4)
    assert r["r"][0] == pytest.approx(-1.0 - 0.4 / 2.0)


def test_stress_slippage_worsens_every_fill():
    n = len(FLAT)
    slip = np.full(n, 0.1)
    r = run(mk(FLAT, {5: {"l": 98.0}}), long_idx=[2], slip=slip)
    assert r["fill"][0] == pytest.approx(100.3)                       # 100 + 0.2 + 0.1
    assert r["exit_px"][0] == pytest.approx(100.3 - 2.0 - 0.1)         # stop 98.3 (from the fill), fill 0.1 worse
    assert r["r"][0] == pytest.approx((98.2 - 100.3) / 2.0)
    r = run(mk(FLAT, {5: {"h": 101.9}}), short_idx=[2], slip=slip)
    assert r["fill"][0] == pytest.approx(99.9)
    assert r["exit_px"][0] == pytest.approx(99.9 + 2.0 + 0.1)


# ------------------------------------------------------------------------------------------------------------------------------------------ M2 one position, opposite signal, reversal
def test_m2_same_direction_signal_is_ignored_and_counted():
    r = run(mk(FLAT), long_idx=[2, 4])
    assert len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1
    assert r["skips"]["ignored_same_direction_in_position"] == 1


def test_m2_opposite_signal_closes_at_next_open_and_reverses_there():
    opens = [100, 100, 100, 100, 100, 100, 100, 101.0, 101, 101, 101, 101]
    b = mk(opens)
    r = run(b, long_idx=[2], short_idx=[6])
    assert len(r["r"]) == 1                                            # the short is open at the end: not counted
    assert r["side"][0] == 1 and r["ie"][0] == 3 and r["ix"][0] == 7 and r["reason"][0] == K.R_XC
    assert r["exit_px"][0] == pytest.approx(101.0)                      # a long exits at the bid open of bar 7
    assert r["r"][0] == pytest.approx((101.0 - 100.2) / 2.0)           # 0.4
    assert r["skips"]["incomplete_open_at_data_end"] == 1 and r["skips"]["reversal_entries_taken_at_exit_open"] == 1
    # let the reversed short run to its stop: bar 9 high 103 -> short stop = 101 + 2 = 103 (ask)
    b = mk(opens, {9: {"h": 102.9}})
    r = run(b, long_idx=[2], short_idx=[6])
    assert len(r["r"]) == 2 and r["side"][1] == -1 and r["ie"][1] == 7 and r["fill"][1] == pytest.approx(101.0)       # the short opens at the SAME open
    assert r["ix"][1] == 9 and r["exit_px"][1] == pytest.approx(103.0) and r["r"][1] == pytest.approx(-1.0)


def test_m2_one_sided_unit_closes_on_opposite_signal_but_does_not_reverse():
    r = run(mk(FLAT), long_idx=[2], short_idx=[6], allow_short=False)
    assert len(r["r"]) == 1 and r["ix"][0] == 7 and r["reason"][0] == K.R_XC
    assert r["skips"]["side_not_traded"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 0


def test_opposite_exits_off_ignores_the_opposite_signal():
    r = run(mk(FLAT), long_idx=[2], short_idx=[6], opposite_exits=False)
    assert len(r["r"]) == 0 and r["skips"]["opposite_event_ignored_in_position"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_long_and_short_event_on_one_bar_are_both_ignored():
    r = run(mk(FLAT), long_idx=[2], short_idx=[2])
    assert len(r["r"]) == 0 and r["skips"]["long_and_short_event_on_one_bar"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 0


def test_signal_on_the_bar_where_the_position_was_stopped_enters_at_the_next_open():
    # long entered bar 3, stopped inside bar 5; a new long event on bar 5 (known at its close, flat then) enters at the open of bar 6
    b = mk(FLAT, {5: {"l": 98.0}, 8: {"l": 98.0}})
    r = run(b, long_idx=[2, 5])
    assert list(r["ie"]) == [3, 6] and list(r["ix"]) == [5, 8]


def test_signal_one_bar_before_a_stop_exit_is_blocked():
    # long entered bar 3 (signal 2); signal on bar 4 is same direction while in position: ignored even if the stop is hit on bar 5
    r = run(mk(FLAT, {5: {"l": 98.0}}), long_idx=[2, 4])
    assert len(r["r"]) == 1 and r["skips"]["ignored_same_direction_in_position"] == 1


# ------------------------------------------------------------------------------------------------------------------------------------------ M5, M6, M7
def test_m5_own_exit_event_exits_at_the_next_open():
    opens = [100, 100, 100, 100, 100, 100, 101.0, 101, 101, 101, 101, 101]
    r = run(mk(opens), long_idx=[2], xl=[5])
    assert len(r["r"]) == 1 and r["ix"][0] == 6 and r["reason"][0] == K.R_OWN
    assert r["exit_px"][0] == pytest.approx(101.0) and r["r"][0] == pytest.approx(0.4)


def test_own_exit_event_of_the_other_side_does_not_close():
    r = run(mk(FLAT), long_idx=[2], xs=[5])
    assert len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_m6_after_an_exit_the_unit_waits_for_a_new_event():
    r = run(mk(FLAT, {5: {"l": 98.0}}), long_idx=[2])                 # stopped on bar 5; no further event: flat for the rest, no re-entry
    assert len(r["r"]) == 1 and r["skips"]["incomplete_open_at_data_end"] == 0


def test_m7_trade_open_at_the_data_end_is_not_counted():
    r = run(mk(FLAT), long_idx=[8])
    assert len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_signal_on_the_last_bar_has_no_entry_bar():
    r = run(mk(FLAT), long_idx=[11])
    assert len(r["r"]) == 0 and r["skips"]["no_entry_bar_signal_on_last_bar"] == 1


# ------------------------------------------------------------------------------------------------------------------------------------------ skips
def test_entry_hour_spread_test_and_undefined_atr_are_skipped_and_counted():
    b = mk(FLAT)
    b["ok"][3] = False
    r = run(b, long_idx=[2])
    assert len(r["r"]) == 0 and r["skips"]["entry_hour_fails_spread_test"] == 1 and r["skips"]["incomplete_open_at_data_end"] == 0
    b = mk(FLAT)
    b["atr"][2] = np.nan
    r = run(b, long_idx=[2])
    assert len(r["r"]) == 0 and r["skips"]["atr_undefined"] == 1


def test_m3_atr_multiple_sets_the_stop_distance():
    b = mk(FLAT, {5: {"l": 97.0}})
    r = run(b, long_idx=[2], stop_mult=1.5)                             # dist 3.0, stop 97.2
    assert r["dist"][0] == pytest.approx(3.0) and r["exit_px"][0] == pytest.approx(97.2) and r["r"][0] == pytest.approx(-1.0)


# ------------------------------------------------------------------------------------------------------------------------------------------ M4 own stop and target
def levels(n, **by_bar):
    a = np.full(n, np.nan)
    for i, v in by_bar.items():
        a[int(i[1:])] = v
    return a


def test_m4_own_fixed_stop_is_read_at_the_signal_bar_and_stays():
    n = len(FLAT)
    sl = levels(n, b2=99.0, b3=50.0, b4=50.0)                           # the later values must not matter
    r = run(mk(FLAT, {5: {"l": 98.9}}), long_idx=[2], stop_mode="own_fixed", stop_long=sl, stop_short=sl)
    assert r["dist"][0] == pytest.approx(100.2 - 99.0) and r["exit_px"][0] == pytest.approx(99.0) and r["r"][0] == pytest.approx(-1.0)


def test_m4_own_stop_missing_or_on_the_wrong_side_is_not_entered():
    n = len(FLAT)
    r = run(mk(FLAT), long_idx=[2], stop_mode="own_fixed", stop_long=levels(n), stop_short=levels(n))
    assert len(r["r"]) == 0 and r["skips"]["own_stop_level_missing"] == 1
    r = run(mk(FLAT), long_idx=[2], stop_mode="own_fixed", stop_long=levels(n, b2=100.5), stop_short=levels(n, b2=100.5))      # above the long fill 100.2
    assert len(r["r"]) == 0 and r["skips"]["own_stop_level_wrong_side"] == 1
    r = run(mk(FLAT), short_idx=[2], stop_mode="own_fixed", stop_long=levels(n, b2=99.5), stop_short=levels(n, b2=99.5))       # below the short fill 100.0
    assert len(r["r"]) == 0 and r["skips"]["own_stop_level_wrong_side"] == 1


def test_m4_own_trailing_stop_only_moves_in_favour():
    n = len(FLAT)
    # long, signal 2, fill 100.2 at bar 3. Level at bar 2 = 98.0 (initial). Re-read at the close of bars 3.. : 98.5 (up), 98.0 (down: ignored), 99.0 (up).
    sl = levels(n, b2=98.0, b3=98.5, b4=98.0, b5=99.0)
    # bar 4 low 98.6 would hit 98.5 -> not hit if stop were 98.5? 98.6 > 98.5 fine. bar 6 low 98.95 hits 99.0 (the best level), not 98.0
    r = run(mk(FLAT, {4: {"l": 98.6}, 6: {"l": 98.95}}), long_idx=[2], stop_mode="own_trailing", stop_long=sl, stop_short=sl)
    assert r["ix"][0] == 6 and r["exit_px"][0] == pytest.approx(99.0) and r["reason"][0] == K.R_TRAIL
    assert r["dist"][0] == pytest.approx(2.2) and r["r"][0] == pytest.approx((99.0 - 100.2) / 2.2)           # R = the stop distance at entry


def test_m4_own_trailing_followed_as_it_is_may_loosen():
    n = len(FLAT)
    sl = levels(n, b2=98.0, b3=98.5, b4=97.0, b5=97.0)                  # loosens to 97.0 on bar 4
    # bar 6 low 97.5: not hit by the loosened 97.0, would be hit by 98.5
    r = run(mk(FLAT, {6: {"l": 97.5}}), long_idx=[2], stop_mode="own_trailing", stop_long=sl, stop_short=sl, trail_as_is=True)
    assert len(r["r"]) == 0
    r = run(mk(FLAT, {6: {"l": 97.5}}), long_idx=[2], stop_mode="own_trailing", stop_long=sl, stop_short=sl, trail_as_is=False)
    assert len(r["r"]) == 1 and r["exit_px"][0] == pytest.approx(98.5)


def test_m4_own_trailing_short_moves_down_only():
    n = len(FLAT)
    sl = levels(n, b2=102.0, b3=101.5, b4=102.5)                         # down then up (ignored)
    r = run(mk(FLAT, {6: {"h": 101.4}}), short_idx=[2], stop_mode="own_trailing", stop_long=sl, stop_short=sl)           # h + sp = 101.6 >= 101.5
    assert r["ix"][0] == 6 and r["exit_px"][0] == pytest.approx(101.5)


def test_m4_own_fixed_target_fills_at_the_target_and_the_stop_comes_first_in_one_bar():
    n = len(FLAT)
    tg = levels(n, b2=104.0)
    r = run(mk(FLAT, {6: {"h": 104.5}}), long_idx=[2], target_mode="own_fixed", target_long=tg, target_short=tg)
    assert r["ix"][0] == 6 and r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(104.0) and r["r"][0] == pytest.approx((104.0 - 100.2) / 2.0)
    r = run(mk(FLAT, {6: {"h": 104.5, "l": 98.0}}), long_idx=[2], target_mode="own_fixed", target_long=tg, target_short=tg)
    assert r["reason"][0] == K.R_STOP                                    # both inside one bar: the stop first
    tgs = levels(n, b2=96.0)
    r = run(mk(FLAT, {6: {"l": 95.5}}), short_idx=[2], target_mode="own_fixed", target_short=tgs, target_long=tgs)        # low + spread = 95.7 <= 96 -> fills at 96
    assert r["reason"][0] == K.R_TARGET and r["exit_px"][0] == pytest.approx(96.0) and r["r"][0] == pytest.approx(2.0)


def test_m4_own_target_missing_or_on_the_wrong_side_is_not_entered():
    n = len(FLAT)
    r = run(mk(FLAT), long_idx=[2], target_mode="own_fixed", target_long=levels(n), target_short=levels(n))
    assert len(r["r"]) == 0 and r["skips"]["own_target_level_missing"] == 1
    r = run(mk(FLAT), long_idx=[2], target_mode="own_fixed", target_long=levels(n, b2=100.0), target_short=levels(n, b2=100.0))
    assert len(r["r"]) == 0 and r["skips"]["own_target_level_wrong_side"] == 1


def test_bar_limit_exits_at_the_close_of_the_last_bar():
    opens = [100, 100, 100, 100, 100.5, 100.6, 100.7, 100.8, 100.9, 101.0, 101.1, 101.2]
    r = run(mk(opens), long_idx=[2], max_bars=3)                        # entry bar 3, bars 3, 4, 5 -> exit at close of bar 5 = 100.6 (bid)
    assert r["ix"][0] == 5 and r["reason"][0] == K.R_TIME and r["exit_px"][0] == pytest.approx(100.6) and r["held"][0] == 3


def test_excursions_in_r():
    b = mk(FLAT, {4: {"h": 101.2, "l": 99.7}, 5: {"h": 100.9, "l": 98.0}})      # bar 5 hits the stop 98.2
    r = run(b, long_idx=[2])
    assert r["mae_r"][0] == pytest.approx((100.2 - 98.0) / 2.0)          # 1.1 (the exit bar counts for the adverse excursion)
    assert r["mfe_r"][0] == pytest.approx((101.2 - 100.2) / 2.0)         # 0.5 (the stop bar's favourable side is ignored)


# ------------------------------------------------------------------------------------------------------------------------------------------ M8 zone, M9 warm-up (engine level)
def chart_from(b, t0, step=3600, track="long", comm=0.0):
    n = len(b["o"])
    return E.ChartData(symbol="TST", tf="H1", t=np.arange(n, dtype=np.int64) * step + t0, o=b["o"], h=b["h"], l=b["l"], c=b["c"], sp=b["sp"], ok=b["ok"], comm=comm, track=track)


RULE = U.normalize_exit({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}})


def test_m8_trade_belongs_to_the_zone_of_its_entry_bar_across_a_boundary():
    b = mk(FLAT, {8: {"l": 98.0}})                                       # stopped on bar 8
    t0 = dl.DISCOVERY_END - 5 * 3600                                      # bar 5 is the first bar of zone 2 (t0 + 5 h = boundary)
    ch = chart_from(b, t0)
    tr, cnt = E.simulate(ch, ev(12, 3), ev(12), ev(12), ev(12), exit_rule=RULE, atr=b["atr"])                   # signal 3 -> entry bar 4 (zone 1), exit bar 8 (zone 2)
    assert tr["ie"][0] == 4 and tr["ix"][0] == 8 and tr["zone"][0] == 1
    tr, cnt = E.simulate(ch, ev(12, 4), ev(12), ev(12), ev(12), exit_rule=RULE, atr=b["atr"])                   # entry bar 5 is the first bar at the boundary: zone 2
    assert tr["ie"][0] == 5 and tr["zone"][0] == 2
    ch3 = chart_from(b, dl.VALIDATION_FROM - 3 * 3600)
    tr, cnt = E.simulate(ch3, ev(12, 3), ev(12), ev(12), ev(12), exit_rule=RULE, atr=b["atr"])                  # entry bar 4 is after VALIDATION_FROM: zone 3
    assert tr["zone"][0] == 3
    chr_ = chart_from(b, dl.RECENT_DISCOVERY_END - 5 * 3600, track="recent")
    tr, cnt = E.simulate(chr_, ev(12, 4), ev(12), ev(12), ev(12), exit_rule=RULE, atr=b["atr"])
    assert tr["zone"][0] == 2                                            # the recent track's zone 1 ends at its own bound


def test_m9_signals_at_or_before_the_warmup_end_are_discarded_before_the_simulation():
    b = mk(FLAT, {8: {"l": 98.0}})
    ch = chart_from(b, 1_000_000_000)
    lo = ev(12, 2, 4, 5)
    tr, cnt = E.simulate(ch, lo, ev(12, 3), ev(12), ev(12), exit_rule=RULE, atr=b["atr"], warmup=4)           # events on bars 0..4 are discarded; bar 5 survives
    assert cnt["discarded_by_warmup_long"] == 2 and cnt["discarded_by_warmup_short"] == 1
    assert len(tr["r"]) == 1 and tr["sig_i"][0] == 5 and tr["ie"][0] == 6
    assert cnt["entry_events_long"] == 3 and cnt["entry_events_short"] == 1                                    # the counts before the discard are shown too
    # a discarded signal cannot leave a position behind: with every event discarded nothing trades and nothing is open
    tr, cnt = E.simulate(ch, ev(12, 2), ev(12), ev(12), ev(12), exit_rule=RULE, atr=b["atr"], warmup=5)
    assert len(tr["r"]) == 0 and cnt["incomplete_open_at_data_end"] == 0 and cnt["discarded_by_warmup_long"] == 1


def test_warmup_end_of_a_unit_is_the_largest_component_warmup():
    comps = [{"name": "a", "indicator": "fixture_every", "role": "signal", "keys": ["long", "short"], "params": {}, "tf": None, "warmup": 7},
             {"name": "b", "indicator": "fixture_every", "role": "direction", "keys": ["state"], "params": {"every": 3}, "tf": None, "warmup": 12}]
    u = U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "long", "short_key": "short"}})
    ch = chart_from(mk(FLAT), 1_000_000_000)
    assert E.warmup_end(u, ch) == 12
