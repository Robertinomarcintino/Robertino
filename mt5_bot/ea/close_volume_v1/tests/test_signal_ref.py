# -*- coding: utf-8 -*-
"""Unit tests of signal_ref.py on small hand-made arrays. The numbers are code-test fixtures, NOT market data."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import signal_ref as sr  # noqa: E402

DAY0 = 86400 * 20000          # a midnight, arbitrary
S1 = DAY0 + 9 * 3600          # first session starts 09:00


class Bars(object):
    def __init__(self):
        self.t, self.o, self.h, self.l, self.c, self.v = [], [], [], [], [], []

    def add(self, t, o, c, v):
        self.t.append(t)
        self.o.append(o)
        self.c.append(c)
        self.h.append(max(o, c) + 1)
        self.l.append(min(o, c) - 1)
        self.v.append(v)

    def args(self):
        return (self.t, self.o, self.h, self.l, self.c, self.v)


def session(b, start, n, vol=10, spikes=None, up=True):
    """n consecutive M1 bars from `start`; spikes = {index: (volume, direction)}; others flat-volume, rising."""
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


def two_sessions(spikes, n1=300, vol=10, gap_min=900, **kw):
    b = Bars()
    last = session(b, S1, n1, vol=vol, spikes=spikes)
    nxt = last + gap_min * 60
    session(b, nxt, 5)
    return b, n1 - 1


def test_session_starts_data_driven_incl_weekend():
    t = [0, 60, 120, 120 + 44 * 60, 120 + 44 * 60 + 45 * 60, 120 + 44 * 60 + 46 * 60]
    # gaps (minutes): 1, 1, 44 (no break), 45 (break, exactly the limit), 1
    assert sr.find_session_starts(t, 45) == [4]
    assert sr.find_session_starts(t, 44) == [3, 4]
    friday_close = S1 + 600
    monday = friday_close + 2 * 86400 + 3600
    assert sr.find_session_starts([friday_close - 60, friday_close, monday, monday + 60], 45) == [2]


def test_spike_net_follow_and_against():
    # spikes at window indexes 288 (up, 40) and 295 (down, 25): net = +40 - 25 > 0
    b, p = two_sessions({288: (40, +1), 295: (35, -1)})
    s = sr.compute_signal(*b.args(), prev_index=p)
    assert s["n_window_bars"] == 15
    assert s["baseline_median"] == 10.0
    assert s["n_spikes"] == 2
    assert s["spike_net_signed_volume"] == 5
    assert s["biggest_spike_sign"] == 1
    assert s["max_rel_volume"] == pytest.approx(4.0)
    assert s["signal"] and s["direction"] == 1
    s2 = sr.compute_signal(*b.args(), prev_index=p, follow=False)
    assert s2["direction"] == -1 and s2["direction_rule_raw"] == 1


def test_biggest_spike_rule_differs_from_net_and_ties_go_to_earliest():
    b, p = two_sessions({286: (35, +1), 290: (30, -1), 294: (30, -1)})
    net = sr.compute_signal(*b.args(), prev_index=p, direction_rule="spike_net")
    big = sr.compute_signal(*b.args(), prev_index=p, direction_rule="biggest_spike")
    assert net["spike_net_signed_volume"] == 35 - 60 and net["direction"] == -1
    assert big["biggest_spike_sign"] == 1 and big["direction"] == 1
    b2, p2 = two_sessions({286: (30, -1), 290: (30, +1)})
    tie = sr.compute_signal(*b2.args(), prev_index=p2, direction_rule="biggest_spike")
    assert tie["biggest_spike_sign"] == -1       # earliest wins the tie


def test_window_move_rule_uses_all_window_bars_not_only_spikes():
    # window is rising (+0.5 per bar), the only spike bar is a down bar
    b, p = two_sessions({290: (50, -1)})
    wm = sr.compute_signal(*b.args(), prev_index=p, direction_rule="window_move")
    sn = sr.compute_signal(*b.args(), prev_index=p, direction_rule="spike_net")
    assert sn["direction"] == -1
    assert wm["direction"] == 1
    first = p - 14
    assert wm["window_move_points"] == pytest.approx(b.c[p] - b.o[first])
    wm2 = sr.compute_signal(*b.args(), prev_index=p, direction_rule="window_move", point=0.5)
    assert wm2["window_move_points"] == pytest.approx((b.c[p] - b.o[first]) / 0.5)


def test_threshold_is_inclusive_and_min_spikes_applies():
    b, p = two_sessions({290: (30, +1)})          # exactly 3.0 x median 10
    assert sr.compute_signal(*b.args(), prev_index=p)["n_spikes"] == 1
    b, p = two_sessions({290: (29, +1)})
    s = sr.compute_signal(*b.args(), prev_index=p)
    assert s["n_spikes"] == 0 and not s["signal"] and s["direction"] == 0
    b, p = two_sessions({290: (40, +1)})
    assert sr.compute_signal(*b.args(), prev_index=p, min_spikes=2)["signal"] is False
    assert sr.compute_signal(*b.args(), prev_index=p, min_spikes=2)["n_spikes"] == 1


def test_zero_direction_means_no_signal():
    b = Bars()
    last = session(b, S1, 300)
    # replace the spike bar by a doji (close == open)
    b.v[299] = 50
    b.c[299] = b.o[299]
    session(b, last + 900 * 60, 3)
    s = sr.compute_signal(*b.args(), prev_index=299)
    assert s["n_spikes"] == 1 and s["biggest_spike_sign"] == 0
    assert s["signal"] is False and s["direction"] == 0
    assert sr.compute_signal(*b.args(), prev_index=299, direction_rule="biggest_spike")["signal"] is False


def test_baseline_median_even_count_and_too_few_bars():
    b = Bars()
    # 10 baseline bars with volumes 1..10 then a 15-bar window; baseline_bars = 10 -> median 5.5
    for k in range(10):
        b.add(S1 + 60 * k, 100.0, 100.5, k + 1)
    for k in range(10, 25):
        b.add(S1 + 60 * k, 100.0, 100.5, 100 if k == 24 else 5)
    b.add(S1 + 60 * 24 + 900 * 60, 100.0, 100.0, 5)
    s = sr.compute_signal(*b.args(), prev_index=24, baseline_bars=10)
    assert s["baseline_median"] == 5.5 and s["n_spikes"] == 1 and s["signal"]
    # only 10 bars exist: baseline_bars=21 needs at least 10.5 -> no signal, nothing else computed
    s = sr.compute_signal(*b.args(), prev_index=24, baseline_bars=21)
    assert s["signal"] is False and s["n_spikes"] == 0
    # baseline_bars=20 needs at least 10: exactly enough
    s = sr.compute_signal(*b.args(), prev_index=24, baseline_bars=20)
    assert s["signal"] is True


def test_baseline_same_session_flag():
    b = Bars()
    session(b, S1 - 4 * 3600, 100, vol=1000)       # an earlier session (2.4 h before): heavy volume
    session(b, S1, 60, vol=10, spikes={59: (50, +1)})
    session(b, S1 + 86400, 3)
    p = 100 + 60 - 1
    same = sr.compute_signal(*b.args(), prev_index=p, baseline_bars=100, baseline_same_session=True)
    # same session: only 45 baseline bars exist (60 - 15) < 50 -> no signal
    assert same["signal"] is False
    mixed = sr.compute_signal(*b.args(), prev_index=p, baseline_bars=100, baseline_same_session=False)
    assert mixed["baseline_median"] > 10.0          # includes the heavy previous-day bars
    same45 = sr.compute_signal(*b.args(), prev_index=p, baseline_bars=90, baseline_same_session=True)
    assert same45["baseline_median"] == 10.0 and same45["signal"] is True


def test_window_stops_at_a_session_break_and_wide_window():
    b = Bars()
    session(b, S1 - 86400, 20, vol=10)
    session(b, S1, 30, vol=10, spikes={29: (40, +1)})
    session(b, S1 + 86400, 3)
    p = 20 + 30 - 1
    s = sr.compute_signal(*b.args(), prev_index=p, window_minutes=60, baseline_bars=20)
    assert s["n_window_bars"] == 30            # does not run into the previous day


def test_sessions_table_and_actions():
    b, p = two_sessions({295: (40, +1)})
    rows = sr.sessions_table(*b.args())
    assert len(rows) == 1
    r = rows[0]
    assert r["new_session_bar_time"] == b.t[p + 1] and r["prev_last_bar_time"] == b.t[p]
    assert r["gap_minutes"] == 900 and r["action"] == "enter_long" and r["direction"] == 1
    assert sr.sessions_table(*b.args(), allow_long=False)[0]["action"] == "skipped_long_not_allowed"
    assert sr.sessions_table(*b.args(), follow=False)[0]["action"] == "enter_short"
    assert sr.sessions_table(*b.args(), follow=False, allow_short=False)[0]["action"] == "skipped_short_not_allowed"
    b2, p2 = two_sessions({})
    assert sr.sessions_table(*b2.args())[0]["action"] == "no_signal"


def test_zero_baseline_gives_no_signal():
    b, p = two_sessions({295: (40, +1)}, vol=0)
    s = sr.compute_signal(*b.args(), prev_index=p)
    assert s["signal"] is False and s["baseline_median"] == 0.0


def test_exit_time_helpers():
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


def test_unknown_rule_rejected():
    b, p = two_sessions({})
    with pytest.raises(ValueError):
        sr.compute_signal(*b.args(), prev_index=p, direction_rule="x")


def test_history_cap_of_eight_times_window_plus_baseline():
    # the EA copies only (window+baseline)*480 s of history; bars further back do not exist for the signal
    b = Bars()
    session(b, S1 - 86400, 100, vol=1000)           # a day earlier: outside the cap
    session(b, S1, 60, vol=10, spikes={59: (50, +1)})
    session(b, S1 + 86400, 3)
    p = 100 + 60 - 1
    s = sr.compute_signal(*b.args(), prev_index=p, baseline_bars=100, baseline_same_session=False)
    assert s["signal"] is False and s["baseline_median"] == 0.0     # only 45 bars reachable < 50
