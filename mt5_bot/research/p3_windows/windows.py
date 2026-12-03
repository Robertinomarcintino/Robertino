# -*- coding: utf-8 -*-
"""Time windows of programme v1.17 s3m Q6. Windows are in UTC; bar times in the data are server time = UTC+3 while the United States is on
summer time and UTC+2 otherwise. A signal is allowed only when the SIGNAL bar opens inside the window (decision W-1, see findings).

US summer time (switch at 02:00 New York time): from 2007 on, second Sunday of March to first Sunday of November; before 2007 (the data start
in 1987), first Sunday of April to last Sunday of October. The server clock changes at the same instant: spring 02:00 EST = 07:00 UTC = 09:00
server clock (still UTC+2 before), autumn 02:00 EDT = 06:00 UTC = 09:00 server clock (still UTC+3 before). So the server offset is +3 h for a
server timestamp in [spring date 09:00, autumn date 09:00) and +2 h otherwise. Approximation at the switch (stated): the repeated server hour
08:00-08:59 after the autumn switch cannot be told apart from the hour before it and counts as summer time (+3 h); no market in the data trades
at that moment (all switches fall in the weekend closure of the instruments of the three H1 cells and the three M15 cells)."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

# (start minute of the UTC day, end minute exclusive)
WINDOWS = {"W1": (13 * 60, 18 * 60), "W2": (7 * 60, 10 * 60), "W3": (0, 6 * 60)}
WINDOW_TEXT = {"W1": "13:00-17:59 UTC", "W2": "07:00-09:59 UTC", "W3": "00:00-05:59 UTC"}
TEST_ONLY_FULL_DAY = (0, 24 * 60)          # a 24-hour window (tests only: equals the unfiltered base run)


def nth_sunday(year: int, month: int, n: int) -> dt.date:
    """n-th Sunday of the month (n = 1, 2, ...), or the last one for n = -1."""
    if n > 0:
        d = dt.date(year, month, 1)
        d += dt.timedelta(days=(6 - d.weekday()) % 7)           # first Sunday
        return d + dt.timedelta(days=7 * (n - 1))
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    d = nxt - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() + 1) % 7)


def us_dst_dates(year: int) -> tuple:
    """(first day of US summer time, first day of winter time) as dates (the Sunday on which the clock changes)."""
    if year >= 2007:
        return nth_sunday(year, 3, 2), nth_sunday(year, 11, 1)
    return nth_sunday(year, 4, 1), nth_sunday(year, 10, -1)


def _epoch(d: dt.date, hour: int) -> int:
    return int(pd.Timestamp(d).value // 10 ** 9) + hour * 3600


_Y0, _Y1 = 1980, 2040
_SUMMER = np.array([(_epoch(us_dst_dates(y)[0], 9), _epoch(us_dst_dates(y)[1], 9)) for y in range(_Y0, _Y1)], np.int64)


def server_offset_hours(t_server) -> np.ndarray:
    """3 for server timestamps (epoch of the server clock) inside US summer time, 2 otherwise."""
    t = np.asarray(t_server, np.int64)
    out = np.full(t.shape, 2, np.int64)
    for s, e in _SUMMER:
        out[(t >= s) & (t < e)] = 3
    return out


def utc_epoch(t_server) -> np.ndarray:
    t = np.asarray(t_server, np.int64)
    return t - 3600 * server_offset_hours(t)


def utc_minute_of_day(t_server) -> np.ndarray:
    return (utc_epoch(t_server) % 86400) // 60


def in_window_minutes(minute_of_day, window) -> np.ndarray:
    """window: a name of WINDOWS or a (start, end) pair of minutes; start <= minute < end."""
    s, e = WINDOWS[window] if isinstance(window, str) else window
    m = np.asarray(minute_of_day)
    return (m >= s) & (m < e)


def bar_mask(t_server, window) -> np.ndarray:
    """True for each bar whose open (server time stamp) lies inside the window in UTC."""
    return in_window_minutes(utc_minute_of_day(t_server), window)


def window_signals(sig: pd.DataFrame, mask_bars: np.ndarray) -> pd.DataFrame:
    """The signal filter: keeps the signals whose signal bar (``i_sig``) opens inside the window. Applied where the session filter acts
    (to the signal list, before the one-position rule); nothing else changes."""
    if not len(sig):
        return sig
    return sig[mask_bars[sig["i_sig"].to_numpy(np.int64)]]
