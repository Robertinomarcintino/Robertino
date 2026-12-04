# -*- coding: utf-8 -*-
"""Server-time axis helpers and the calendar rules used for `available_from`.

Server time (verified, see README.txt section 2): the broker's server wall clock is New York wall clock + 7 hours
at every instant of the year (it is UTC+2 while the US is on standard time and UTC+3 while the US is on summer time,
and the clock changes at the same instant as New York's). A server timestamp is the epoch of the *naive* server
wall-clock datetime read as if it were UTC (research/common/dataloader.py module doc). Therefore:

    server_epoch(naive_datetime) = calendar.timegm(naive_datetime)           (no time-zone arithmetic at all)
    New York wall clock hh:mm    = server wall clock hh:mm - 7 h

Documented in research/p3_windows/windows.py (module doc), research/p3_sessions/findings.md ("Rollover: 18:00 New York =
01:00 server time ... all year"), measured server_minus_gmt_seconds = 7200 in winter (export server_time.tsv).
so "00:00 server time of date D" is simply timegm(D 00:00) and "15:30 New York on D" is timegm(D 22:30).
"""
import calendar
import datetime as dt

NY_TO_SERVER_HOURS = 7
DAY = 86400


def server_midnight(d):
    """Epoch (server-time axis) of 00:00 server time on calendar date d (datetime.date)."""
    return calendar.timegm((d.year, d.month, d.day, 0, 0, 0))


def ny_wall_to_server_epoch(d, hour, minute=0):
    """Server epoch of the New York wall-clock time hour:minute on date d."""
    return server_midnight(d) + (hour + NY_TO_SERVER_HOURS) * 3600 + minute * 60


def date_of_epoch(t):
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).date()


def _nth_weekday(year, month, weekday, n):
    d = dt.date(year, month, 1)
    d += dt.timedelta(days=(weekday - d.weekday()) % 7)
    return d + dt.timedelta(days=7 * (n - 1))


def _last_weekday(year, month, weekday):
    nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
    d = nxt - dt.timedelta(days=1)
    return d - dt.timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d):
    if d.weekday() == 5:
        return d - dt.timedelta(days=1)
    if d.weekday() == 6:
        return d + dt.timedelta(days=1)
    return d


_HOL_CACHE = {}


def us_federal_holidays(year):
    """Set of dates on which US federal offices are closed in `year` (observed dates: Saturday -> Friday before,
    Sunday -> Monday after). Calendar rules of 5 U.S.C. 6103 as I know them; Juneteenth from 2021, MLK day from 1986.
    One-off closures by executive order (e.g. 24/26 December) are NOT included."""
    if year in _HOL_CACHE:
        return _HOL_CACHE[year]
    h = {_observed(dt.date(year, 1, 1)), _nth_weekday(year, 2, 0, 3), _last_weekday(year, 5, 0),
         _observed(dt.date(year, 7, 4)), _nth_weekday(year, 9, 0, 1), _nth_weekday(year, 10, 0, 2),
         _observed(dt.date(year, 11, 11)), _nth_weekday(year, 11, 3, 4), _observed(dt.date(year, 12, 25))}
    if year >= 1986:
        h.add(_nth_weekday(year, 1, 0, 3))
    if year >= 2021:
        h.add(_observed(dt.date(year, 6, 19)))
    # the observed date of 1 January of year+1 can fall into December of this year (Saturday 1 Jan -> Friday 31 Dec)
    nj = dt.date(year + 1, 1, 1)
    if _observed(nj).year == year:
        h.add(_observed(nj))
    _HOL_CACHE[year] = h
    return h


def is_business_day(d):
    return d.weekday() < 5 and d not in us_federal_holidays(d.year)


def next_business_day_on_or_after(d):
    while not is_business_day(d):
        d += dt.timedelta(days=1)
    return d


def add_business_days(d, n):
    """The date n business days after d (n >= 1). A start date that is itself not a business day counts as day 0:
    the first business day after it is day 1."""
    cur = d
    k = 0
    while k < n:
        cur += dt.timedelta(days=1)
        if is_business_day(cur):
            k += 1
    return cur


def next_monday_after(d):
    """First Monday strictly after d."""
    return d + dt.timedelta(days=(7 - d.weekday()) % 7 or 7)


def add_months_first(d, n):
    """First day of the month n months after the month of d."""
    m = d.year * 12 + (d.month - 1) + n
    return dt.date(m // 12, m % 12 + 1, 1)
