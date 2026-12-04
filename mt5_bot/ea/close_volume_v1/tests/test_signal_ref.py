# -*- coding: utf-8 -*-
"""Unit tests of signal_ref.py (version 1.2.0 logic and the 1.3.0 trade options) on small hand-made arrays.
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


# ===================================================================================== 1.2.0 default mode
# Session of 570 bars (indices 0..569), close = index 570. Search window = indices 420 (close - 150 min) to
# 550 (close - 20 min). The entry bar is index 568 (close - 2 min); bars 0..567 are completed at the entry.
IDX_FROM, IDX_TO, IDX_ENTRY = 420, 550, 568
ST = dict(point=0.01, tick=0.01)


def peak(b, **kw):
    kw.setdefault("close_time", CLOSE)
    for k, v in ST.items():
        kw.setdefault(k, v)
    return sr.peak_signal(*b.args(), **kw)


def test_peak_is_the_highest_volume_bar_in_the_window_the_earliest_if_tied():
    b = day({500: (80, -3), 520: (80, -3), 530: (60, +1)})
    r = peak(b)
    assert r["p_index"] == 500 and r["p_time"] == S1 + 500 * 60 and r["p_volume"] == 80
    b = day({500: (80, -3), 520: (81, -3)})
    assert peak(b)["p_index"] == 520


def test_search_window_borders():
    # a huge bar at close - 19 minutes (index 551) is ignored, close - 20 (550) is included
    b = day({500: (80, +3), 551: (5000, -3)})
    assert peak(b)["p_index"] == 500
    b = day({500: (80, +3), 550: (5000, -3)})
    assert peak(b)["p_index"] == 550
    # close - 150 (index 420) is included, close - 151 (419) is not
    b = day({500: (80, +3), 420: (5000, +3)})
    assert peak(b)["p_index"] == 420
    b = day({500: (80, +3), 419: (5000, +3)})
    assert peak(b)["p_index"] == 500
    # the borders are parameters
    b = day({500: (80, +3), 419: (5000, +3)})
    assert peak(b, from_min=151)["p_index"] == 419
    assert peak(b, from_min=151)["p_time"] == CLOSE - 151 * 60


def test_ratio_is_volume_over_median_of_the_60_bars_before():
    b = day({500: (80, +3)})
    r = peak(b)
    assert r["median"] == 10.0 and r["ratio"] == pytest.approx(8.0)
    assert peak(b, min_ratio=8.0)["action"] == "enter_long"          # at least: equal passes
    assert peak(b, min_ratio=8.01)["action"] == "skipped_ratio_below_min"
    assert peak(b, min_ratio=0.0)["action"] == "enter_long"          # 0 = no condition
    # fewer than 60 bars before P: the ratio is unknown, a condition on it skips the trade
    b2 = Bars()
    session(b2, CLOSE - 150 * 60, 150, vol=10, spikes={30: (90, +3)})      # P at index 30, 30 bars before it
    r2 = peak(b2)
    assert r2["p_index"] == 30 and r2["ratio"] is None
    assert peak(b2, min_ratio=1.0)["action"] == "skipped_ratio_unknown"


def test_three_direction_rules():
    # up spike: cluster = 0.5 + 3 + 0.5 > 0, candle up
    b = day({500: (80, +3)})
    r = peak(b)
    assert r["dirs"] == {"cluster": 1, "candle": 1, "held": 1} and r["cluster_move_points"] == pytest.approx(400.0)
    # a down candle inside an up cluster: candle -1, cluster 0.5 - 0.1 + 0.5 > 0
    b = day({500: (80, -0.1)})
    r = peak(b)
    assert r["dirs"]["candle"] == -1 and r["dirs"]["cluster"] == 1
    assert peak(b, direction_rule="candle")["action"] == "enter_short"
    assert peak(b, direction_rule="cluster")["action"] == "enter_long"
    # held: close of the bar at close - 3 minutes (index 567) minus open of P-1
    b = day({500: (80, -3)})
    r = peak(b)
    # the price recovers after the cluster (it rises 0.5 per bar for 67 bars): cluster down, held up
    assert r["dirs"]["cluster"] == -1 and r["dirs"]["held"] == +1 and r["dirs"]["candle"] == -1
    assert peak(b, direction_rule="held")["action"] == "enter_long"
    # the price keeps falling until close - 3 minutes: held down
    b.c[567] = b.o[499] - 50.0
    r = peak(b)
    assert r["dirs"]["cluster"] == -1 and r["dirs"]["held"] == -1
    assert peak(b, direction_rule="held")["action"] == "enter_short"
    b = day({500: (80, -3)})
    # the bar at close - 3 minutes does not exist: no trade with the held rule
    b = day({500: (80, -3)})
    del_at = 567
    for lst in (b.t, b.o, b.h, b.l, b.c, b.v):
        del lst[del_at]
    assert peak(b, direction_rule="held")["action"] == "skipped_held_bar_missing"
    assert peak(b, direction_rule="cluster")["action"] == "enter_short"
    with pytest.raises(ValueError):
        peak(b, direction_rule="spike_net")


def test_follow_flips_and_allow_flags():
    b = day({500: (80, +3)})
    assert peak(b, follow=False)["action"] == "enter_short"
    assert peak(b, allow_long=False)["action"] == "skipped_long_not_allowed"
    assert peak(b, follow=False, allow_short=False)["action"] == "skipped_short_not_allowed"


def test_zero_difference_gives_no_trade():
    # price path: +0.5 per bar; a spike candle of -1 makes close(P+1) - open(P-1) = 0.5 - 1 + 0.5 = 0
    b = day({500: (80, -1)})
    r = peak(b)
    assert r["dirs"]["cluster"] == 0 and r["action"] == "no_signal" and r["direction"] == 0
    # a doji spike candle: the candle rule has no direction, the cluster still has one
    b = day({500: (80, 0)})
    r = peak(b)
    assert r["dirs"]["candle"] == 0 and r["dirs"]["cluster"] == 1
    assert peak(b, direction_rule="candle")["action"] == "no_signal"
    assert peak(b, direction_rule="cluster")["action"] == "enter_long"


def test_cluster_at_the_edges_of_the_session():
    # P is the first bar of the session: bar P-1 does not exist
    b = Bars()
    session(b, CLOSE - 150 * 60, 149, vol=10, spikes={0: (90, +3)})        # bars up to close - 2 minutes - 1
    session(b, CLOSE - 2 * 60, 1, vol=10)                                  # the entry bar
    r = peak(b)
    assert r["p_index"] == 0 and r["dirs"]["cluster"] is None and r["dirs"]["candle"] == 1
    assert r["action"] == "skipped_cluster_outside_session"
    assert peak(b, direction_rule="candle")["action"] == "enter_long"
    assert peak(b, direction_rule="held")["action"] == "skipped_cluster_outside_session"
    # P is the last completed bar: bar P+1 is the entry bar, which is not completed and never used
    b = Bars()
    session(b, CLOSE - 150 * 60, 131, vol=10, spikes={130: (90, +3)})      # last bar at close - 20 minutes
    session(b, CLOSE - 2 * 60, 1, vol=10)
    r = peak(b)
    assert r["p_index"] == 130 and r["entry_index"] == 131 and r["dirs"]["cluster"] is None
    assert r["action"] == "skipped_cluster_outside_session"
    # the same with a wider cluster: P-2 and P+2 needed
    b = day({500: (80, +3)})
    assert peak(b, cluster_minutes=3)["dirs"]["cluster"] == 1


def test_entry_timing_and_no_entry_after_the_close():
    b = day({500: (80, +3)})
    r = peak(b)
    assert r["entry_bar_time"] == CLOSE - 120 and r["entry_index"] == IDX_ENTRY
    assert r["entry_price"] == b.o[IDX_ENTRY]
    # bar at close - 2 minutes missing, the bar at close - 1 minute is exactly one minute late: still taken
    for i in (IDX_ENTRY,):
        for lst in (b.t, b.o, b.h, b.l, b.c, b.v):
            del lst[i]
    r = peak(b)
    assert r["entry_bar_time"] == CLOSE - 60 and r["action"] == "enter_long"
    # both missing: the next bar is at the close itself, so there is no entry (never at or after the close)
    for lst in (b.t, b.o, b.h, b.l, b.c, b.v):
        del lst[IDX_ENTRY]
    b.add(CLOSE, 100.0, 100.5, 10)
    assert peak(b)["action"] == "skipped_no_tick_at_session_end"
    assert peak(b, max_late_seconds=None)["action"] == "skipped_no_tick_at_session_end"
    # more than a minute late: the EA skips, the research definition (next existing bar before the close) enters
    b3 = Bars()
    session(b3, S1, 560, vol=10, spikes={500: (80, +3)})                  # last bar at close - 11 minutes
    b3.add(CLOSE - 3 * 60, 100.0, 100.5, 10)                             # first bar at/after close - 5 min is 2 min late
    b3.add(CLOSE - 2 * 60, 100.0, 100.5, 10)
    assert peak(b3, last_entry_minutes=5)["action"] == "skipped_no_tick_at_session_end"
    r = peak(b3, last_entry_minutes=5, max_late_seconds=None)
    assert r["action"] == "enter_long" and r["entry_bar_time"] == CLOSE - 3 * 60
    # Friday switch
    friday = sr.dow_of(CLOSE - 1) == 5
    assert peak(day({500: (80, +3)}), trade_on_fridays=False)["action"] == ("skipped_friday" if friday else "enter_long")


def test_forming_bar_is_never_used():
    # the entry bar (the forming bar at the decision) has a huge volume, a huge high and a huge low
    b = day({500: (80, +3)})
    b.v[IDX_ENTRY] = 99999
    b.h[IDX_ENTRY] = 9999.0
    b.l[IDX_ENTRY] = -9999.0
    b.c[IDX_ENTRY] = b.o[IDX_ENTRY] - 50.0
    r = peak(b)
    assert r["p_index"] == 500 and r["action"] == "enter_long"
    assert r["session_high"] == max(b.h[:IDX_ENTRY]) and r["session_low"] == min(b.l[:IDX_ENTRY])
    # the bars after the entry bar are not used either
    b.v[IDX_ENTRY + 1] = 99999
    assert peak(b)["p_index"] == 500
    # the last completed bar (index 567) is used
    b = day({500: (80, +3)})
    b.h[IDX_ENTRY - 1] = 777.0
    assert peak(b)["session_high"] == 777.0


def _swing_fixture():
    b = day({500: (80, -3)})                  # a down spike: short
    entry = b.o[IDX_ENTRY]
    return b, entry


def test_swing_found_takes_the_most_recent_one_above_the_entry():
    b, entry = _swing_fixture()
    b.h[400] = entry + 10.0                   # a swing high above the entry
    b.h[450] = entry - 20.0                   # a swing in time, but its high is below the entry
    b.h[480] = entry + 5.0                    # the most recent swing above the entry ... if it is a swing
    for i in range(475, 486):
        if i != 480:
            b.h[i] = min(b.h[i], entry)       # make 480 stand out against its 5 neighbours on each side
    r = peak(b)
    assert r["direction"] == -1 and r["action"] == "enter_short"
    assert r["swing"]["index"] == 480 and r["swing"]["price"] == entry + 5.0 and r["swing"]["time"] == S1 + 480 * 60
    buf = 0.05 * 4.0
    r = peak(b, atr=4.0)
    assert r["stops"]["last_swing"] == pytest.approx(entry + 5.0 + buf)
    assert r["stop"] == r["stops"]["last_swing"]
    assert r["stops"]["session"] == pytest.approx(max(b.h[:IDX_ENTRY]) + buf)
    assert r["stops"]["atr"] == pytest.approx(entry + 0.5 * 4.0 + buf)       # the EA adds the buffer to STOP_ATR too
    # the long side is the mirror: swing LOWS below the entry
    b = day({500: (80, +3)})
    entry = b.o[IDX_ENTRY]
    for i in range(295, IDX_ENTRY):
        b.l[i] = entry + 1.0
    b.l[300] = entry - 10.0
    r = peak(b, atr=4.0)
    assert r["action"] == "enter_long" and r["swing"]["index"] == 300
    assert r["stops"]["last_swing"] == pytest.approx(entry - 10.0 - buf)
    assert r["stops"]["session"] == pytest.approx(min(b.l[:IDX_ENTRY]) - buf)


def test_swing_needs_the_bars_after_it_to_be_completed_and_strictly_higher():
    b, entry = _swing_fixture()
    # a high at index 565 has only 2 completed bars after it (566, 567): not a swing; 562 has 5: it is one
    b.h[565] = entry + 50.0
    assert peak(b)["swing"] is None or peak(b)["swing"]["index"] != 565
    b.h[562] = entry + 40.0
    for i in range(557, 568):
        if i != 562:
            b.h[i] = min(b.h[i], entry + 1.0)
    assert peak(b)["swing"]["index"] == 562
    # an equal high next to it breaks the strict condition
    b.h[563] = b.h[562]
    r = peak(b)
    assert r["swing"] is None or r["swing"]["index"] != 562
    # a bar equal in high to one of its neighbours at distance 5 is not a swing either
    c, entry = _swing_fixture()
    c.h[300] = entry + 10.0
    for i in range(295, 306):
        if i != 300:
            c.h[i] = entry
    assert peak(c)["swing"]["index"] == 300
    c.h[305] = entry + 10.0
    assert peak(c)["swing"] is None or peak(c)["swing"]["index"] != 300


def test_swing_not_found_or_below_the_entry_uses_the_session_extreme():
    b, entry = _swing_fixture()
    r = peak(b, atr=4.0)
    # the price rises in this fixture, so the session high (the last bars) is a bar next to the entry
    assert r["swing"] is None
    assert r["stops"]["last_swing"] == pytest.approx(max(b.h[:IDX_ENTRY]) + 0.05 * 4.0)
    # a swing high that is below the entry price is not used
    b.h[300] = entry - 10.0
    for i in range(295, 306):
        if i != 300:
            b.h[i] = min(b.h[i], entry - 30.0)
    r = peak(b, atr=4.0)
    assert r["swing"] is None
    assert r["stops"]["last_swing"] == pytest.approx(max(b.h[:IDX_ENTRY]) + 0.05 * 4.0)
    # direct test of the helper
    assert sr.last_swing(b.h, b.l, IDX_ENTRY - 1, entry, False, 5) is None
    b.h[300] = entry + 10.0
    assert sr.last_swing(b.h, b.l, IDX_ENTRY - 1, entry, False, 5) == (300, entry + 10.0)


def test_last_swing_helper_and_stop_price_branch():
    highs = [1, 2, 3, 9, 3, 2, 1, 2, 3, 4, 5]
    lows = [0.5, 1, 2, 8, 2, 1, 0.5, 1, 2, 3, 4]
    assert sr.last_swing(highs, lows, 10, 5.0, False, swing_bars=3) == (3, 9.0)      # 3 bars each side
    assert sr.last_swing(highs, lows, 10, 9.5, False, swing_bars=3) is None           # not above the entry
    assert sr.last_swing(highs, lows, 6, 5.0, False, swing_bars=3) == (3, 9.0)
    assert sr.last_swing(highs, lows, 5, 5.0, False, swing_bars=3) is None            # bar 6 not completed
    assert sr.last_swing(highs, lows, 10, 2.0, True, swing_bars=3) == (6, 0.5)        # swing low below the entry
    assert sr.stop_price("last_swing", -1, 5.0, swing_level=9.0, atr=2.0, buffer_atr_frac=0.05, tick=0.01,
                         point=0.01) == pytest.approx(9.1)
    assert sr.stop_price("last_swing", +1, 5.0, swing_level=2.0, atr=2.0, buffer_atr_frac=0.05, tick=0.01,
                         point=0.01) == pytest.approx(1.9)
    assert sr.stop_price("last_swing", -1, 5.0, tick=0.01, point=0.01) is None          # no level given
    assert sr.stop_price("last_swing", -1, 10.0, swing_level=9.0, tick=0.01, point=0.01) is None   # wrong side


# ------------------------------------------------------------------------------------------ 1.3.0 options
def B(o, h, l, c):
    return (o, h, l, c)


def test_stop_without_buffer_is_exactly_the_atr_distance():
    kw = dict(atr=4.0, buffer_points=0, buffer_atr_frac=0.05, stop_atr_mult=0.5, point=0.01, tick=0.01)
    assert sr.stop_price("atr", +1, 100.0, **kw) == pytest.approx(100.0 - 2.0 - 0.2)           # 1.2.0 behaviour
    assert sr.stop_price("atr", +1, 100.0, atr_uses_buffer=False, **kw) == pytest.approx(98.0)
    assert sr.stop_price("atr", -1, 100.0, atr_uses_buffer=False, **kw) == pytest.approx(102.0)
    # the other rules keep their buffer
    assert sr.stop_price("points", +1, 100.0, atr_uses_buffer=False, stop_points=100, **kw) == pytest.approx(98.8)


def test_min_stop_distance_skip_and_widen():
    assert sr.min_stop_distance(0.05, 0.04, 0.0) == (0.05, "none")                  # off
    assert sr.min_stop_distance(0.05, 0.04, 2.0, "skip") == (None, "skipped")        # 1.25 spreads < 2
    d, a = sr.min_stop_distance(0.05, 0.04, 2.0, "widen")
    assert a == "widened" and d == pytest.approx(0.08)
    assert sr.min_stop_distance(0.08, 0.04, 2.0, "skip") == (0.08, "none")           # exactly 2 spreads is enough
    assert sr.min_stop_distance(0.05, 0.0, 2.0, "skip") == (0.05, "none")            # no spread known


def test_target_distance_nearer_of_two_and_guard():
    assert sr.target_distance(2.0, 8.0) == 0.0
    assert sr.target_distance(2.0, 8.0, take_profit_r=3.0) == pytest.approx(6.0)
    assert sr.target_distance(2.0, 8.0, take_profit_atr_frac=0.5) == pytest.approx(4.0)
    assert sr.target_distance(2.0, 8.0, take_profit_r=3.0, take_profit_atr_frac=0.5) == pytest.approx(4.0)
    assert sr.target_distance(2.0, 8.0, take_profit_r=1.0, take_profit_atr_frac=0.5) == pytest.approx(2.0)
    assert not sr.risk_guard_skips(0.0, 1.0, 1000.0, 10.0)              # off
    assert sr.risk_guard_skips(2.0, 1.0, 21.0, 10.0)                    # 21 > 2 x 10
    assert not sr.risk_guard_skips(2.0, 1.0, 20.0, 10.0)                # exactly 2 x is allowed


def test_trade_path_stop_target_time_and_gap():
    # long from 100, stop 98, target 104
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 101, 99, 100.5), B(100.5, 101, 97.5, 98.5)], tp=104.0)
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("stop", 98.0, 1)
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 101, 99, 100.5), B(100.5, 104.5, 100, 104)], tp=104.0)
    assert (p["kind"], p["exit_price"]) == ("target", 104.0)
    # stop BEFORE target inside one bar
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 105, 97, 101)], tp=104.0)
    assert (p["kind"], p["exit_price"]) == ("stop", 98.0)
    # gap through the stop: filled at the open, below the stop
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 101, 99, 100), B(96.5, 97, 96, 96.8)])
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("stop", 96.5, 1)
    # time exit at the open of bar 2; a bar that opens at the exit time is not counted for the excursions
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 101, 99.5, 100.5), B(100.5, 102, 100, 101), B(101.5, 110, 90, 100)],
                      time_exit_index=2)
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("time", 101.5, 2)
    assert p["mfe"] == pytest.approx(2.0) and p["mae"] == pytest.approx(0.5)
    # short: mirrored
    p = sr.trade_path(False, 100.0, 102.0, [B(100, 101, 99, 99.5), B(99.5, 102.5, 99, 101)], tp=96.0)
    assert (p["kind"], p["exit_price"]) == ("stop", 102.0)
    p = sr.trade_path(False, 100.0, 102.0, [B(100, 101, 95.5, 96), B(96, 97, 95, 96)], tp=96.0)
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("target", 96.0, 0)
    p = sr.trade_path(False, 100.0, 102.0, [B(103, 104, 102.5, 103)])
    assert (p["kind"], p["exit_price"]) == ("stop", 103.0)                       # gap against a short
    assert sr.trade_path(True, 100.0, 98.0, [B(100, 101, 99, 100)])["kind"] == "open"


def test_trade_path_break_even_activates_on_a_completed_bars_close_not_on_the_high():
    # trigger = 1.0 x R = 2.0 (R = 2). Bar 0 reaches +3 but CLOSES at +1: not armed, the old stop stays.
    bars = [B(100, 103, 99.5, 101), B(101, 101.5, 99, 100), B(100, 100.5, 97.9, 99)]
    p = sr.trade_path(True, 100.0, 98.0, bars, be_r=1.0)
    assert p["be_index"] is None and (p["kind"], p["exit_price"]) == ("stop", 98.0)
    # bar 0 CLOSES at +2: armed at the close, the stop moves at the OPEN of bar 1 (not before), not inside bar 0
    bars = [B(100, 102.5, 98.5, 102), B(102, 102.5, 99.5, 100.2), B(100.2, 100.5, 99.9, 100.1)]
    p = sr.trade_path(True, 100.0, 98.0, bars, be_r=1.0)
    assert p["be_index"] == 1 and p["stop"] == pytest.approx(100.0)
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("break-even stop", 100.0, 1)
    # lock in profit
    p = sr.trade_path(True, 100.0, 98.0, bars, be_r=1.0, lock=0.3)
    assert p["stop"] == pytest.approx(100.3) and p["kind"] == "break-even stop" and p["exit_price"] == pytest.approx(100.3)
    # the bar that arms the stop cannot also stop the trade at the new level (it only applies from the next bar)
    p = sr.trade_path(True, 100.0, 98.0, [B(100, 102.5, 99.0, 102), B(102, 102.2, 101.0, 101.5)], be_r=1.0)
    assert p["kind"] == "open" and p["be_index"] == 1
    # short mirror
    p = sr.trade_path(False, 100.0, 102.0, [B(100, 100.5, 97.5, 98), B(98, 100.5, 97.5, 99)], be_r=1.0)
    assert p["be_index"] == 1 and (p["kind"], p["exit_price"]) == ("break-even stop", 100.0)


def test_trade_path_break_even_first_of_the_two_triggers_and_never_loosens():
    # atr frac 0.25 x atr 8 = 2.0 vs 1.5 R = 3.0 -> the ATR trigger is reached first
    bars = [B(100, 102.5, 99.8, 102.2), B(102.2, 102.5, 99.9, 100.0)]
    p = sr.trade_path(True, 100.0, 98.0, bars, atr=8.0, be_atr_frac=0.25, be_r=1.5)
    assert p["be_index"] == 1 and p["kind"] == "break-even stop" and p["exit_price"] == pytest.approx(100.0)
    # R trigger alone at 3.0 is not reached by a +2.2 close
    p = sr.trade_path(True, 100.0, 98.0, bars, be_r=1.5)
    assert p["be_index"] is None and p["kind"] == "open"
    # the R trigger is the nearer one when atr is large: 0.5 x 20 = 10 vs 1.0 R = 2
    p = sr.trade_path(True, 100.0, 98.0, bars, atr=20.0, be_atr_frac=0.5, be_r=1.0)
    assert p["be_index"] == 1
    # never loosening: a stop that is already tighter than entry + lock is left alone
    p = sr.trade_path(True, 100.0, 100.4, [B(100.5, 103, 100.45, 102.5), B(102.5, 103, 102, 102.5)], be_r=1.0, lock=0.2)
    assert p["be_index"] is None and p["stop"] == pytest.approx(100.4)
    # a stop with no break-even settings is never touched
    p = sr.trade_path(True, 100.0, 98.0, bars)
    assert p["be_index"] is None and p["stop"] == 98.0


def test_trade_path_gap_through_the_break_even_stop_and_retry_rules():
    arm = B(100, 102.5, 99.9, 102)
    # gap below the break-even stop: filled at the open (a loss against the break-even level)
    p = sr.trade_path(True, 100.0, 98.0, [arm, B(102, 102.4, 101.5, 102), B(99.2, 99.5, 98.9, 99.0)], be_r=1.0)
    assert p["be_index"] == 1
    assert (p["kind"], p["exit_price"], p["exit_index"]) == ("break-even stop", 99.2, 2)
    assert p["exit_price"] < 100.0
    # the new stop would be at or above the open (price already back below it): not set, tried at the next bar
    p = sr.trade_path(True, 100.0, 98.0, [arm, B(99.9, 100.5, 99.0, 100.2), B(100.2, 101, 100.1, 100.8)], be_r=1.0)
    assert p["be_index"] == 2 and p["stop"] == pytest.approx(100.0)
    # stops level: the new stop must be at least that far below the price at the bar's first tick
    p = sr.trade_path(True, 100.0, 98.0, [arm, B(100.3, 100.9, 100.1, 100.8), B(101.0, 101.5, 100.8, 101.2)], be_r=1.0,
                      stops_level=0.5)
    assert p["be_index"] == 2
    # a gap beyond the ORIGINAL stop wins over a pending break-even move
    p = sr.trade_path(True, 100.0, 98.0, [arm, B(97.0, 98.0, 96.0, 97.5)], be_r=1.0)
    assert (p["kind"], p["exit_price"]) == ("stop", 97.0) and p["be_index"] is None
    # excursions use the completed bars while open
    assert sr.trade_path(True, 100.0, 98.0, [arm], be_r=1.0)["mfe"] == pytest.approx(2.5)
