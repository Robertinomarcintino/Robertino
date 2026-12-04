import calendar
import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np

from extdata import rules, timeaxis as ta


def test_server_time_is_new_york_plus_seven_all_year():
    """Server wall clock = New York wall clock + 7 h, checked against the project's own server-offset function
    (research/p3_windows/windows.py) and the tz database, for 15:30 New York on every day 2006-2025."""
    from research.p3_windows import windows as w
    ny = ZoneInfo("America/New_York")
    bad = 0
    d = dt.date(2006, 1, 2)
    while d < dt.date(2026, 1, 1):
        wall = dt.datetime(d.year, d.month, d.day, 15, 30)
        true_utc = wall.replace(tzinfo=ny).astimezone(dt.timezone.utc)
        server_epoch = ta.ny_wall_to_server_epoch(d, 15, 30)
        # project function: server epoch -> UTC epoch
        utc_epoch = int(w.utc_epoch(np.array([server_epoch]))[0])
        if utc_epoch != int(true_utc.timestamp()):
            bad += 1
        d += dt.timedelta(days=1)
    assert bad == 0


def test_server_midnight_is_plain_timegm():
    assert ta.server_midnight(dt.date(2019, 1, 1)) == 1546300800          # = DISCOVERY_END of the bar loader


def test_us_federal_holidays_spot_checks():
    h = ta.us_federal_holidays
    assert dt.date(2015, 7, 3) in h(2015)            # 4 Jul 2015 Saturday -> observed Friday
    assert dt.date(2021, 6, 18) in h(2021)           # Juneteenth observed
    assert dt.date(2020, 12, 25) in h(2020)
    assert dt.date(2022, 12, 26) in h(2022)          # 25 Dec Sunday -> Monday
    assert dt.date(2021, 12, 31) in h(2021)          # 1 Jan 2022 Saturday -> observed Friday 31 Dec 2021
    assert dt.date(2020, 6, 19) not in h(2020)
    assert dt.date(2024, 11, 28) in h(2024)          # Thanksgiving


def test_add_business_days():
    assert ta.add_business_days(dt.date(2024, 5, 3), 2) == dt.date(2024, 5, 7)      # Fri -> Tue
    assert ta.add_business_days(dt.date(2024, 5, 4), 2) == dt.date(2024, 5, 7)      # Sat counts as day 0
    assert ta.add_business_days(dt.date(2024, 7, 3), 2) == dt.date(2024, 7, 8)      # 4 Jul holiday skipped


def _utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)


def test_fred_lag_rules():
    f = rules.fred_available_from
    assert _utc(f("VIXCLS", dt.date(2024, 5, 3))) == dt.datetime(2024, 5, 4)            # Friday close -> Saturday 00:00
    assert _utc(f("DGS10", dt.date(2024, 5, 3))) == dt.datetime(2024, 5, 7)             # Friday -> Tuesday 00:00
    assert _utc(f("SOFR", dt.date(2024, 7, 3))) == dt.datetime(2024, 7, 8)              # holiday 4 Jul skipped
    # H.10 weekly: Wed 8 May -> week's Friday 10 May -> release Mon 13 May -> +2 business days = Wed 15 May
    assert _utc(f("DTWEXBGS", dt.date(2024, 5, 8))) == dt.datetime(2024, 5, 15)
    assert _utc(f("DTWEXBGS", dt.date(2024, 5, 13))) == dt.datetime(2024, 5, 22)        # Monday obs: next week's Monday
    assert _utc(f("IRSTCI01JPM156N", dt.date(2020, 1, 1))) == dt.datetime(2020, 4, 1)   # monthly


def test_cftc_release_rules():
    a = rules.cftc_available_from
    assert _utc(a(dt.date(2024, 1, 2))) == dt.datetime(2024, 1, 8)       # Tue -> Fri 5 Jan 15:30 NY -> Monday 8 Jan 00:00
    # Friday holiday: report of 2021-06-15 (Juneteenth Friday 18 Jun) released Monday 21 Jun -> Tuesday 00:00
    assert _utc(a(dt.date(2021, 6, 15))) == dt.datetime(2021, 6, 22)
    assert rules.cftc_release_date(dt.date(2025, 9, 30))[0] == dt.date(2025, 11, 19)         # shutdown catch-up (Wednesday)
    assert _utc(a(dt.date(2025, 9, 30))) == dt.datetime(2025, 11, 20)
    assert rules.cftc_release_date(dt.date(2023, 1, 31))[0] == dt.date(2023, 2, 24)          # ION incident
    assert rules.cftc_release_date(dt.date(2015, 6, 30)) == (dt.date(2015, 7, 6), "override")
    assert rules.cftc_release_date(dt.date(2008, 7, 1))[1] == "holiday"                      # 4 Jul 2008 Friday -> Monday


def test_cftc_unknown_release_ranges():
    assert rules.cftc_available_from(dt.date(2018, 12, 24)) is None
    assert rules.cftc_available_from(dt.date(2019, 1, 15)) is None
    assert rules.cftc_available_from(dt.date(2019, 3, 5)) is None
    assert rules.cftc_available_from(dt.date(2019, 3, 12)) is not None
    assert rules.cftc_available_from(dt.date(2018, 12, 18)) is not None
    assert rules.cftc_available_from(dt.date(2013, 10, 8)) is None
    assert rules.cftc_available_from(dt.date(2013, 11, 5)) is not None


def test_every_catalogue_series_has_a_rule():
    for name in rules.FRED_SERIES:
        assert isinstance(rules.fred_available_from(name, dt.date(2020, 3, 4)), int)
