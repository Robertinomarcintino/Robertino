"""P1-TB01 (research/p1_timebase): week kinds, calendar, step finder, shift finder, week edges. Synthetic bar times only; no market data."""
import datetime as dt

import numpy as np
import pandas as pd

from research.p1_timebase import timebase as TB


def _epoch(y, m, d, h=0):
    return int(dt.datetime(y, m, d, h, tzinfo=dt.timezone.utc).timestamp())


def test_week_kinds_known_dates():
    k = lambda y, m, d: TB.week_kind(dt.date(y, m, d))     # noqa: E731
    assert k(2015, 1, 12) == "a_winter"
    assert k(2015, 7, 13) == "b_summer"
    assert k(2015, 3, 16) == "c_spring"        # US summer since 8 Mar, UK winter until 29 Mar
    assert k(2015, 10, 26) == "d_autumn"       # UK winter since 25 Oct, US summer until 1 Nov
    assert k(2006, 3, 27) == "c_spring"        # UK summer since 26 Mar, US winter until 2 Apr (old US rule)
    assert k(2006, 4, 3) == "b_summer"
    assert k(2005, 10, 31) == "a_winter"       # old rules: both changed on the last Sunday of October, no autumn mismatch


def test_calendar_weekday_hour_and_kind():
    c = TB.calendar(np.array([_epoch(2015, 3, 16, 1), _epoch(2015, 3, 21, 0), _epoch(2015, 3, 22, 5)]))
    assert list(c["wd"]) == [0, 5, 6] and list(c["hour"]) == [1, 0, 5]
    assert len(set(c["week"])) == 1 and set(c["kind"]) == {"c_spring"} and set(c["year"]) == {2015}


def test_expected_hours_us_and_eu_rule():
    w = TB.expected_server_hours(dt.date(2015, 1, 12))
    assert w["LON0800_US"] == w["LON0800_EU"] == 10 and w["NY0930_US"] == w["NY0930_EU"] == 16
    m = TB.expected_server_hours(dt.date(2015, 3, 16))
    assert (m["LON0800_US"], m["LON0800_EU"]) == (11, 10)      # London event: moves under New York + 7, fixed under London + 2
    assert (m["NY0930_US"], m["NY0930_EU"]) == (16, 15)        # US event: fixed under New York + 7, moves under London + 2


def _profile(jump_lon, jump_us):
    v = np.full(24, 1.0)
    v[jump_lon:] += 2.0
    v[jump_us:] += 2.0
    v[jump_us + 4:] = 1.0
    return v / v.sum()


def test_steps_find_largest_rise_in_each_range():
    s = TB.steps(_profile(10, 16))
    assert s["lon_hour"] == 10 and s["us_hour"] == 16 and s["lon_rise"] > 0
    s = TB.steps(_profile(9, 15))
    assert (s["lon_hour"], s["us_hour"]) == (9, 15)


def test_share_vector_sums_to_one_and_nan_for_missing_hour():
    sh = TB.share_vector(np.array([0, 1, 3]), np.array([2.0, 2.0, 4.0]), np.array([2, 2, 2]))
    assert np.isclose(np.nansum(sh), 1.0) and np.isnan(sh[2])


def test_best_shift_sign():
    ref = _profile(10, 16)
    later = np.roll(ref, 1)          # events one hour later in the stamps
    assert TB.best_shift(later, ref)[0] == 1
    assert TB.best_shift(np.roll(ref, -1), ref)[0] == -1
    assert TB.best_shift(ref, ref)[0] == 0


def test_week_edges_counts_and_first_last_week_dropped():
    t = []
    for k, mon in enumerate([dt.date(2015, 1, 5) + dt.timedelta(days=7 * i) for i in range(5)]):
        start_h = 0 if k == 2 else 1                                           # week 2 opens Monday 00:00
        for day in range(5):
            for h in range(24):
                if day == 0 and h < start_h:
                    continue
                t.append(_epoch(mon.year, mon.month, mon.day + day, h) if mon.day + day <= 31 else None)
        if k in (1, 3):
            t.append(_epoch(mon.year, mon.month, mon.day + 5, 0))               # Saturday 00:00 stub
    t = np.array(sorted(x for x in t if x), np.int64)
    w = TB.week_edges(TB.calendar(t))
    assert len(w) == 3                                                           # first and last week dropped
    assert list(w["mon00"]) == [False, True, False] and list(w["mon01"]) == [True, True, True]
    assert list(w["sat00"]) == [True, False, True] and w["fri23"].all()


def test_segments_runs():
    d = pd.DataFrame({"week": [1, 2, 3, 4, 5], "monday": list("abcde"), "kind": ["a_winter"] * 3 + ["b_summer"] * 2, "s": [0, 0, 1, 1, 0]})
    g = TB.segments(d, "s")
    assert list(g["weeks"]) == [2, 2, 1] and list(g["s"]) == [0, 1, 0]
