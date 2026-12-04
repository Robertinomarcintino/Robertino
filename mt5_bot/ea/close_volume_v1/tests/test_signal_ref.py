# -*- coding: utf-8 -*-
"""Unit tests of signal_ref.py (version 1.1.0 logic) on small hand-made arrays.
The numbers are code-test fixtures, NOT market data."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import signal_ref as sr  # noqa: E402

DAY0 = 86400 * 20003          # a Monday 00:00 (20003 + 4 = 20007 = 7 * 2858 + 1)
S1 = DAY0 + 9 * 3600          # first session starts 09:00
N_SESSION = 570               # 09:00 .. 18:29, so the close is 18:30
CLOSE = S1 + N_SESSION * 60


class Bars(object):
    def __init__(self):
        self.t, self.o, self.h, self.l, self.c, self.v = [], [], [], [], [], []

    def add(self, t, o, c, v, h=None, l=None):
        self.t.append(t)
        self.o.append(o)
        self.c.append(c)
        self.h.append(max(o, c) + 1 if h is None else h)
        self.l.append(min(o, c) - 1 if l is None else l)
        self.v.append(v)

    def args(self):
        return (self.t, self.o, self.h, self.l, self.c, self.v)

    def index_of(self, t):
        return self.t.index(t)


def session(b, start, n, vol=10, spikes=None, up=True):
    """n consecutive M1 bars from `start`; spikes = {index: (volume, direction)} with direction +1 / -1 / 0 (doji);
    the other bars have `vol` and rise (or fall) by 0.5."""
    spikes = spikes or {}
    price = 100.0
    for i in range(n):
        o = price
        c = price + (1.0 if up else -1.0) * 0.5
        v = vol
        if i in spikes:
            v, d = spikes[i]
            c = o + d * 1.0
        b.add(start + 60 * i, o, c, v)
        price = c
    return start + 60 * (n - 1)


def day(spikes=None, vol=10, n=N_SESSION):
    b = Bars()
    session(b, S1, n, vol=vol, spikes=spikes)
    return b


def decide(b, **kw):
    kw.setdefault("close_time", CLOSE)
    return sr.decide_for_close(*b.args(), **kw)


# ----------------------------------------------------------------------------------------- session closes
def sess(*pairs):
    return list(pairs)


def test_close_from_simple_session_and_weekend():
    h = 3600
    cash = sess((9 * h, 18 * h + 1800))
    sessions = {d: cash for d in (1, 2, 3, 4, 5)}                 # Monday .. Friday
    cl = sr.closes_for_day(sessions, DAY0, 45)                    # a Monday
    # the list holds the day and the day after it (a window can start before midnight)
    assert cl == [(DAY0 + 18 * h + 1800, DAY0 + 9 * h), (DAY0 + 86400 + 18 * h + 1800, DAY0 + 86400 + 9 * h)]
    fri = DAY0 + 4 * 86400
    assert sr.dow_of(fri) == 5
    cl = sr.closes_for_day(sessions, fri, 45)
    assert cl == [(fri + 18 * h + 1800, fri + 9 * h)]             # Saturday has none
    assert sr.is_friday_close(cl[0][0]) and not sr.is_friday_close(DAY0 + 18 * h + 1800)


def test_sessions_with_a_short_gap_are_merged_and_a_long_break_makes_two_closes():
    h = 3600
    short = {1: sess((9 * h, 12 * h), (12 * h + 600, 18 * h))}                # 10 minute gap < 45
    cl = sr.closes_for_day(short, DAY0, 45)
    assert cl[0] == (DAY0 + 18 * h, DAY0 + 9 * h)
    long_break = {1: sess((1 * h, 6 * h), (9 * h, 18 * h))}                   # 3 hour break
    cl = sr.closes_for_day(long_break, DAY0, 45)
    assert cl[:2] == [(DAY0 + 6 * h, DAY0 + 1 * h), (DAY0 + 18 * h, DAY0 + 9 * h)]
    # the break limit itself: a gap of exactly InpBreakMinutes is a break (>= break), 44 is not
    exact = {1: sess((9 * h, 12 * h), (12 * h + 45 * 60, 18 * h))}
    assert len(sr.closes_for_day(exact, DAY0, 45)) == 2       # both on the Monday; no other weekday has sessions
    assert len(sr.closes_for_day(exact, DAY0, 46)) == 1


def test_session_ending_at_24h_and_continuing_at_00h_has_no_close_at_midnight():
    h = 3600
    # Sunday 23:00 -> 24:00, Monday 00:00 -> 22:00, Tuesday 00:00 -> 22:00 ; Monday is DAY0
    sessions = {0: sess((23 * h, 86400)), 1: sess((0, 22 * h)), 2: sess((0, 22 * h))}
    cl = sr.closes_for_day(sessions, DAY0, 45)
    sun = DAY0 - 86400
    assert sr.dow_of(sun) == 0
    # on the Sunday itself the session is not over at midnight; the close of Monday is at 22:00
    assert [c for c, s in sr.closes_for_day(sessions, sun, 45)][:1] == [DAY0 + 22 * h]
    # the start of Monday's session is Sunday 23:00 (and Tuesday's close follows, from the day after)
    assert cl[0] == (DAY0 + 22 * h, sun + 23 * h)
    # a close at exactly 24:00 followed by a long break is a close at midnight
    sessions2 = {1: sess((10 * h, 86400))}
    assert sr.closes_for_day(sessions2, DAY0, 45)[0][0] == DAY0 + 86400


def test_no_session_data_gives_no_close():
    assert sr.closes_for_day({}, DAY0, 45) == []
    assert sr.closes_for_day({1: sess((5, 5))}, DAY0, 45) == []     # from == to is ignored


# ----------------------------------------------------------------------------------------- spike rules
def test_spike_mult_threshold_is_inclusive_and_uses_bars_before_the_window():
    b = day({560: (30, +1)})
    ws = CLOSE - 900
    i = b.index_of(S1 + 561 * 60)
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="mult")
    assert s["baseline_median"] == 10.0 and s["n_spikes"] == 1 and s["max_rel_volume"] == pytest.approx(3.0)
    b = day({560: (29, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="mult")
    assert s["n_spikes"] == 0
    # a spike inside the window does not change the baseline (bars before the window only)
    b = day({560: (500, +1), 561: (500, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="mult")
    assert s["baseline_median"] == 10.0 and s["n_spikes"] == 2


def test_spike_mult_baseline_too_short_and_even_median():
    b = Bars()
    for k in range(10):
        b.add(S1 + 60 * k, 100.0, 100.5, k + 1)
    for k in range(10, 25):
        b.add(S1 + 60 * k, 100.0, 100.5, 100 if k == 24 else 5)
    ws = S1 + 60 * 10
    s = sr.scan_window(*b.args(), ws, 24, S1, spike_rule="mult", baseline_bars=10)
    assert s["baseline_median"] == 5.5 and s["n_spikes"] == 1
    s = sr.scan_window(*b.args(), ws, 24, S1, spike_rule="mult", baseline_bars=21)
    assert s["ok"] is False and s["why"] == "skipped_baseline_too_short"
    s = sr.scan_window(*b.args(), ws, 24, S1, spike_rule="mult", baseline_bars=20)
    assert s["ok"] is True                       # exactly half is enough


def test_spike_mult_same_session_flag():
    b = Bars()
    session(b, S1 - 4 * 3600, 100, vol=1000)     # an earlier session with heavy volume
    session(b, S1, 60, vol=10)
    b.v[-1] = 50
    ws = S1 + 45 * 60
    last = len(b.t) - 1
    same = sr.scan_window(*b.args(), ws, last, S1, spike_rule="mult", baseline_bars=100,
                          baseline_same_session=True)
    assert same["ok"] is False                   # only 45 baseline bars in the session < 50
    mixed = sr.scan_window(*b.args(), ws, last, S1, spike_rule="mult", baseline_bars=100,
                           baseline_same_session=False)
    assert mixed["baseline_median"] > 10.0
    same45 = sr.scan_window(*b.args(), ws, last, S1, spike_rule="mult", baseline_bars=90,
                            baseline_same_session=True)
    assert same45["baseline_median"] == 10.0 and same45["n_spikes"] == 1


def test_spike_lookback_is_strictly_higher_than_every_previous_bar():
    ws = CLOSE - 900
    b = day({560: (50, +1)})
    i = b.index_of(S1 + 560 * 60)
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback", lookback_bars=60)
    assert s["n_spikes"] == 1 and s["cands"][0]["ref"] == 10.0
    # equal to the highest of the previous 60 bars is NOT a spike
    b = day({560: (50, +1), 520: (50, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback", lookback_bars=60)
    assert s["n_spikes"] == 0
    # ... but the high bar 61 bars earlier is outside the lookback
    b = day({560: (50, +1), 499: (500, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback", lookback_bars=60)
    assert s["n_spikes"] == 1
    # the second of two rising bars is a spike, and the first one is evaluated against its own lookback
    b = day({557: (30, +1), 559: (40, +1)})
    s = sr.scan_window(*b.args(), ws, b.index_of(S1 + 559 * 60), S1, spike_rule="lookback", lookback_bars=60)
    assert s["n_spikes"] == 2 and s["cands"][1]["volume"] == 40


def test_spike_lookback_needs_the_full_lookback_history():
    b = Bars()
    session(b, S1, 40, vol=10, spikes={39: (50, +1)})
    ws = S1 + 30 * 60
    s = sr.scan_window(*b.args(), ws, 39, S1, spike_rule="lookback", lookback_bars=60)
    assert s["n_spikes"] == 0                                # only 39 previous bars exist
    s = sr.scan_window(*b.args(), ws, 39, S1, spike_rule="lookback", lookback_bars=30)
    assert s["n_spikes"] == 1


def test_spike_session_is_higher_than_every_earlier_bar_of_the_session():
    ws = CLOSE - 900
    b = day({100: (40, +1), 560: (50, +1)})
    i = b.index_of(S1 + 560 * 60)
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="session")
    assert s["n_spikes"] == 1 and s["cands"][0]["ref"] == 40.0
    b = day({100: (60, +1), 560: (50, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="session")
    assert s["n_spikes"] == 0
    # an earlier session does not count: with ss = session start the heavy bar before it is ignored
    b = Bars()
    session(b, S1 - 86400, 30, vol=1000)
    session(b, S1, 100, vol=10, spikes={99: (50, +1)})
    last = len(b.t) - 1
    s = sr.scan_window(*b.args(), S1 + 85 * 60, last, S1, spike_rule="session")
    assert s["n_spikes"] == 1
    # the first bar of a session cannot be a spike (nothing earlier)
    s = sr.scan_window(*b.args(), S1, 30 + 0, S1, spike_rule="session")
    assert s["n_window_bars"] == 1 and s["n_spikes"] == 0


def test_doji_gives_no_direction_and_min_body_fraction():
    ws = CLOSE - 900
    b = day({560: (50, 0)})
    i = b.index_of(S1 + 560 * 60)
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback")
    assert s["n_spikes"] == 1 and s["cands"][0] is None and s["biggest_spike_sign"] == 0
    assert sr.direction_from_scan(s, "biggest_spike") == (0, -1)
    assert sr.direction_from_scan(s, "spike_net") == (0, -1)
    # body fraction: the fixture candle has range |c-o| + 2 (high/low +-1), so body 1.0 of range 3.0
    b = day({560: (50, +1)})
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback", min_body_fraction=0.3)
    assert s["n_spikes"] == 1
    s = sr.scan_window(*b.args(), ws, i, S1, spike_rule="lookback", min_body_fraction=0.4)
    assert s["n_spikes"] == 0


# ----------------------------------------------------------------------------------------- direction rules
def test_direction_rules_and_deciding_candle():
    ws = CLOSE - 900
    b = day({556: (35, +1), 560: (30, -1), 565: (60, -1)})
    last = b.index_of(S1 + 568 * 60)
    kw = dict(spike_rule="mult")
    s = sr.scan_window(*b.args(), ws, last, S1, **kw)
    assert s["n_spikes"] == 3 and s["spike_net_signed_volume"] == 35 - 30 - 60
    assert sr.direction_from_scan(s, "spike_net")[0] == -1
    d, slot = sr.direction_from_scan(s, "biggest_spike")
    assert d == -1 and s["cands"][slot]["volume"] == 60
    d, slot = sr.direction_from_scan(s, "window_move")          # the window rises
    assert d == 1 and s["cands"][slot]["volume"] == 35
    assert sr.direction_from_scan(s, "spike_net", min_spikes=4) == (0, -1)
    with pytest.raises(ValueError):
        sr.direction_from_scan(s, "x")


# ----------------------------------------------------------------------------------------- entry timing
def test_after_first_spike_enters_at_the_bar_after_the_completed_spike_candle():
    b = day({560: (50, +1), 563: (80, -1)})
    r = decide(b)
    assert r["action"] == "enter_long" and r["direction"] == 1
    assert r["entry_bar_time"] == S1 + 561 * 60                  # the next bar, not the spike bar
    assert r["cand"]["time"] == S1 + 560 * 60 and r["slot"] == 0
    assert r["scan"]["n_window_bars"] == 6                       # bars 555..560 only: the forming bar is unseen
    r2 = decide(b, follow=False)
    assert r2["action"] == "enter_short" and r2["direction"] == -1 and r2["direction_raw"] == 1
    assert decide(b, allow_long=False)["action"] == "skipped_long_not_allowed"


def test_the_forming_bar_is_never_used():
    # the spike is in bar 561; changing bar 561 or any later bar cannot change a decision made at bar 561's open
    base = day({560: (50, +1)})
    r0 = decide(base)
    later = day({560: (50, +1), 561: (900, -1), 562: (900, -1)})
    r1 = decide(later)
    assert r0["entry_bar_time"] == r1["entry_bar_time"] == S1 + 561 * 60
    assert r0["scan"]["n_window_bars"] == r1["scan"]["n_window_bars"] == 6
    # a spike only in the forming bar of the decision point is seen one bar later, not earlier
    only = day({561: (50, +1)})
    r = decide(only)
    assert r["entry_bar_time"] == S1 + 562 * 60


def test_no_entry_after_close_minus_last_entry_minutes():
    # spike in the last full minute before the end of the entry window: bar 568 completes at close - 60
    b = day({568: (50, +1)})
    r = decide(b)
    assert r["action"] == "enter_long" and r["entry_bar_time"] == S1 + 569 * 60 == CLOSE - 60
    # spike in the very last minute (bar 569) completes only at the close: no entry
    b = day({569: (50, +1)})
    assert decide(b)["action"] == sr.NO_SIGNAL and decide(b)["entry_bar_time"] is None
    # last_entry_minutes = 3: a spike at CLOSE-240 completes at CLOSE-180, the entry bar is CLOSE-180: allowed
    b = day({566: (50, +1)})
    r = decide(b, last_entry_minutes=3)
    assert r["entry_bar_time"] == CLOSE - 180
    # a spike completing after CLOSE-180 is not evaluated at all
    b = day({568: (50, +1)})
    assert decide(b, last_entry_minutes=3)["action"] == sr.NO_SIGNAL
    # sparse ticks: the bar after the spike opens after the end of the window -> window over, no entry
    b = Bars()
    session(b, S1, N_SESSION - 4, vol=10, spikes={N_SESSION - 5: (50, +1)})    # last bar at CLOSE - 5 min... spike
    b.add(CLOSE - 60, 100.0, 100.5, 10)
    r = decide(b, last_entry_minutes=3)
    assert r["action"] == "skipped_entry_window_over"


def test_at_window_end_enters_at_the_first_bar_at_or_after_the_end_of_the_window():
    b = day({560: (50, +1), 565: (40, -1)})
    r = decide(b, entry_timing="at_window_end", spike_rule="mult")
    assert r["action"] == "enter_long" and r["entry_bar_time"] == CLOSE - 60
    assert r["scan"]["n_spikes"] == 2 and r["scan"]["n_window_bars"] == 14     # bars 555..568
    r = decide(b, entry_timing="at_window_end", direction_rule="biggest_spike", spike_rule="mult")
    assert r["direction"] == 1
    r = decide(day({560: (40, +1), 565: (50, -1)}), entry_timing="at_window_end", direction_rule="biggest_spike",
               spike_rule="mult")
    assert r["direction"] == -1 and r["cand"]["volume"] == 50
    # the last minute's bar (completed only at the close) is not counted
    r = decide(day({569: (90, +1)}), entry_timing="at_window_end", spike_rule="mult")
    assert r["action"] == sr.NO_SIGNAL and r["scan"]["n_spikes"] == 0
    # a window move needs spikes: none -> no signal
    r = decide(day(), entry_timing="at_window_end", direction_rule="window_move", spike_rule="mult")
    assert r["action"] == sr.NO_SIGNAL
    r = decide(day({560: (50, -1)}), entry_timing="at_window_end", direction_rule="window_move", spike_rule="mult")
    assert r["direction"] == 1                                   # the window rises although the spike is down
    # min_spikes
    assert decide(b, entry_timing="at_window_end", min_spikes=3, spike_rule="mult")["action"] == sr.NO_SIGNAL
    # the first existing bar at or after the window end may be later than the end itself
    bb = Bars()
    session(bb, S1, N_SESSION - 3, vol=10, spikes={N_SESSION - 6: (50, +1)})
    bb.add(CLOSE - 60, 100.0, 100.5, 10)
    r = decide(bb, entry_timing="at_window_end", last_entry_minutes=3)
    assert r["action"] == "enter_long" and r["entry_bar_time"] == CLOSE - 60


def test_no_tick_at_window_end_means_no_trade():
    b = Bars()
    session(b, S1, N_SESSION - 3, vol=10, spikes={N_SESSION - 4: (50, +1)})     # the market stops early,
    r = decide(b, entry_timing="at_window_end")                                 # the spike is the last bar
    assert r["action"] == "skipped_no_tick_at_window_end"
    r = decide(b)                                                    # after_first_spike: no next bar either
    assert r["entry_bar_time"] is None and r["action"] == sr.NO_SIGNAL


def test_doji_spike_does_not_decide_the_first_directional_spike_does():
    b = day({558: (50, 0), 561: (60, -1)})
    r = decide(b)
    assert r["action"] == "enter_short" and r["cand"]["time"] == S1 + 561 * 60
    assert r["scan"]["n_spikes"] >= 1
    assert decide(day({558: (50, 0)}))["action"] == sr.NO_SIGNAL
    assert decide(day({558: (50, 0)}), entry_timing="at_window_end")["action"] == sr.NO_SIGNAL


def test_friday_switch():
    # a session that closes on a Friday: shift the day by four days
    f = 4 * 86400
    b = Bars()
    session(b, S1 + f, N_SESSION, vol=10, spikes={560: (50, +1)})
    close = CLOSE + f
    assert sr.is_friday_close(close)
    assert sr.decide_for_close(*b.args(), close_time=close)["action"] == "enter_long"
    assert sr.decide_for_close(*b.args(), close_time=close, trade_on_fridays=False)["action"] == "skipped_friday"
    # other days are not affected
    assert decide(day({560: (50, +1)}), trade_on_fridays=False)["action"] == "enter_long"


def test_each_spike_rule_through_decide_for_close():
    b = day({560: (50, +1)})
    for rule in ("mult", "lookback", "session"):
        assert decide(b, spike_rule=rule)["action"] == "enter_long"
    assert decide(b, spike_rule="mult", spike_mult=6.0)["action"] == sr.NO_SIGNAL
    with pytest.raises(ValueError):
        decide(b, entry_timing="next_open")
    with pytest.raises(ValueError):
        decide(b, spike_rule="x")


# ----------------------------------------------------------------------------------------- stops
def _stop_fixture():
    b = day({560: (50, +1)})
    r = decide(b, ss=S1)
    return b, r


def test_stop_rules():
    b, r = _stop_fixture()
    scan, cand = r["scan"], r["cand"]
    entry = r["entry_price"]
    # behind the spike candle (long: its low), buffer in points and in ATR fraction add
    sl = sr.stop_price("spike_candle", +1, entry, scan, cand, tick=0.01, point=0.01)
    assert sl == pytest.approx(cand["low"])
    sl = sr.stop_price("spike_candle", +1, entry, scan, cand, atr=2.0, buffer_points=50, buffer_atr_frac=0.25,
                       tick=0.01, point=0.01)
    assert sl == pytest.approx(cand["low"] - 0.5 - 0.5)
    sl = sr.stop_price("spike_candle", -1, entry, scan, cand, tick=0.01, point=0.01, bid=entry, ask=entry)
    assert sl == pytest.approx(cand["high"])              # the short side uses the candle high
    # behind the window (low of all window bars so far) and the session
    assert sr.stop_price("window", +1, entry, scan, cand, tick=0.01, point=0.01) == pytest.approx(scan["win_low"])
    assert scan["win_low"] == min(b.l[555:561])
    assert sr.stop_price("session", +1, entry, scan, cand, tick=0.01, point=0.01) == pytest.approx(scan["ses_low"])
    assert scan["ses_low"] == min(b.l[:561])
    # atr and points from the entry price
    entry = 130.0
    assert sr.stop_price("atr", +1, entry, atr=4.0, stop_atr_mult=0.5, tick=0.01, point=0.01) == pytest.approx(128.0)
    assert sr.stop_price("atr", -1, entry, atr=4.0, stop_atr_mult=0.5, tick=0.01, point=0.01) == pytest.approx(132.0)
    assert sr.stop_price("points", +1, entry, stop_points=300, tick=0.01, point=0.01) == pytest.approx(127.0)
    assert sr.stop_price("points", +1, entry, stop_points=0, tick=0.01, point=0.01) is None
    # the stops level widens a close stop
    sl = sr.stop_price("points", +1, entry, stop_points=5, tick=0.01, point=0.01, stops_level_points=100)
    assert sl == pytest.approx(130.0 - 1.0 - 0.01)
    with pytest.raises(ValueError):
        sr.stop_price("x", 1, 1.0)


def test_stop_wrong_side_and_missing_reference_skip_the_trade():
    b, r = _stop_fixture()
    scan, cand = r["scan"], r["cand"]
    # price already below the low of the window: a long stop there would be on the wrong side
    assert sr.stop_price("window", +1, scan["win_low"] - 1.0, scan, cand, tick=0.01, point=0.01) is None
    # a short is hit by the ask: the reference must be above the ask
    assert sr.stop_price("window", -1, scan["win_high"], scan, cand, tick=0.01, point=0.01,
                         bid=scan["win_high"], ask=scan["win_high"] + 0.2) is None
    assert sr.stop_price("spike_candle", +1, 130.0, scan, None) is None


def test_sizing_distance_has_a_floor_in_atr_fraction():
    assert sr.sizing_distance(0.2, 10.0, 0.10) == pytest.approx(1.0)
    assert sr.sizing_distance(3.0, 10.0, 0.10) == pytest.approx(3.0)
    assert sr.sizing_distance(0.2, 10.0, 0.0) == pytest.approx(0.2)


# ----------------------------------------------------------------------------------------- exits
def test_exit_times():
    start = DAY0 + 86400 + 9 * 3600                  # next day 09:00
    close = DAY0 + 86400 + 18 * 3600 + 1800
    assert sr.exit_time("after_next_open", start, minutes_after_open=0) == start
    assert sr.exit_time("after_next_open", start, minutes_after_open=10) == start + 600
    assert sr.exit_time("before_next_close", start, close_after=close, minutes_before_close=5) == close - 300
    assert sr.exit_time("before_next_close", start, close_after=None) is None
    assert sr.exit_time("before_next_close", start, close_after=start + 60, minutes_before_close=5) == start
    assert sr.exit_time("fixed_time", start, fixed_tod=16 * 3600) == DAY0 + 86400 + 16 * 3600
    assert sr.exit_time("fixed_time", start, fixed_tod=8 * 3600) == start      # before the open: at the open
    with pytest.raises(ValueError):
        sr.exit_time("x", start)


def test_exit_time_helpers_of_the_old_rule():
    prev = DAY0 + 18 * 3600 + 30 * 60
    assert sr.exit_time_of_day(prev, 5) == 18 * 3600 + 25 * 60
    assert sr.exit_time_of_day(prev, 5, "17:45") == 17 * 3600 + 45 * 60
    assert sr.exit_time_of_day(DAY0 + 120, 5) == 86400 - 180      # wraps below midnight
    tod = 18 * 3600 + 25 * 60
    entry = DAY0 + 9 * 3600
    assert sr.exit_time_for(entry, tod) == DAY0 + tod
    late = DAY0 + 19 * 3600
    assert sr.exit_time_for(late, tod) == DAY0 + 86400 + tod       # next occurrence
    assert sr.exit_time_for(DAY0 + tod, tod) == DAY0 + 86400 + tod


# ----------------------------------------------------------------------------------------- ENTRY_NEXT_OPEN
def two_sessions(spikes, n1=300, vol=10, gap_min=900):
    b = Bars()
    last = session(b, S1, n1, vol=vol, spikes=spikes)
    session(b, last + gap_min * 60, 5)
    return b, n1 - 1


def test_session_starts_data_driven_incl_weekend():
    t = [0, 60, 120, 120 + 44 * 60, 120 + 44 * 60 + 45 * 60, 120 + 44 * 60 + 46 * 60]
    assert sr.find_session_starts(t, 45) == [4]
    assert sr.find_session_starts(t, 44) == [3, 4]
    friday_close = S1 + 600
    monday = friday_close + 2 * 86400 + 3600
    assert sr.find_session_starts([friday_close - 60, friday_close, monday, monday + 60], 45) == [2]


def test_next_open_signal_old_behaviour_with_mult_rule():
    b, p = two_sessions({288: (40, +1), 295: (35, -1)})
    s = sr.next_open_signal(*b.args(), prev_index=p, spike_rule="mult")
    assert s["scan"]["n_window_bars"] == 15 and s["scan"]["baseline_median"] == 10.0
    assert s["scan"]["n_spikes"] == 2 and s["scan"]["spike_net_signed_volume"] == 5
    assert s["signal"] and s["direction"] == 1
    s2 = sr.next_open_signal(*b.args(), prev_index=p, spike_rule="mult", follow=False)
    assert s2["direction"] == -1 and s2["direction_rule_raw"] == 1
    b2, p2 = two_sessions({290: (29, +1)})
    assert sr.next_open_signal(*b2.args(), prev_index=p2, spike_rule="mult")["signal"] is False


def test_next_open_window_stops_at_the_session_start():
    b = Bars()
    session(b, S1 - 86400, 20, vol=10)
    session(b, S1, 30, vol=10, spikes={29: (40, +1)})
    session(b, S1 + 86400, 3)
    p = 20 + 30 - 1
    s = sr.next_open_signal(*b.args(), prev_index=p, window_minutes=60, spike_rule="mult", baseline_bars=20)
    assert s["scan"]["n_window_bars"] == 30


def test_sessions_table_and_actions():
    b, p = two_sessions({295: (40, +1)})
    rows = sr.sessions_table(*b.args(), spike_rule="mult")
    assert len(rows) == 1
    r = rows[0]
    assert r["new_session_bar_time"] == b.t[p + 1] and r["prev_last_bar_time"] == b.t[p]
    assert r["gap_minutes"] == 900 and r["action"] == "enter_long" and r["direction"] == 1
    assert sr.sessions_table(*b.args(), spike_rule="mult", allow_long=False)[0]["action"] == "skipped_long_not_allowed"
    assert sr.sessions_table(*b.args(), spike_rule="mult", follow=False)[0]["action"] == "enter_short"
    b2, p2 = two_sessions({})
    assert sr.sessions_table(*b2.args(), spike_rule="mult")[0]["action"] == "no_signal"


def test_zero_baseline_gives_no_signal():
    b, p = two_sessions({295: (40, +1)}, vol=0)
    s = sr.next_open_signal(*b.args(), prev_index=p, spike_rule="mult")
    assert s["signal"] is False and s["scan"]["baseline_median"] == 0.0


def test_unknown_rules_rejected():
    b, p = two_sessions({})
    with pytest.raises(ValueError):
        sr.next_open_signal(*b.args(), prev_index=p, spike_rule="x")
    with pytest.raises(ValueError):
        sr.next_open_signal(*b.args(), prev_index=p, spike_rule="mult", direction_rule="x") \
            if sr.next_open_signal(*b.args(), prev_index=p, spike_rule="mult")["scan"]["n_spikes"] else \
            sr.direction_from_scan({"n_spikes": 5}, "x")
