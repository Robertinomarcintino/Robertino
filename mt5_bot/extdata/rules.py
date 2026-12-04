# -*- coding: utf-8 -*-
"""Series catalogue, SEALED cut, and the `available_from` rules (conservative, written down; README.txt section 3).

available_from = epoch seconds on the server-time axis from which a trading rule may use the observation.
None  = unknown (CFTC only): such rows are stored with the text 'unknown' and are never served by the loader.
"""
import calendar
import datetime as dt

from . import timeaxis as ta

SEALED_DATE = dt.date(2025, 12, 1)                        # rows dated on/after are dropped before anything is written
SEALED_EPOCH = calendar.timegm((2025, 12, 1, 0, 0, 0))    # = research/common/dataloader.SEALED_FROM (tested)

# ---------------------------------------------------------------------------------------------
# FRED
# ---------------------------------------------------------------------------------------------
# lag classes
NEXT_DAY = "next_day"            # daily market close: 00:00 server of the next calendar day
BD2 = "bd2"                      # published with a business-day delay: 00:00 server two business days later
H10_WEEKLY = "h10_weekly"        # H.10 daily series released weekly (Monday): release Monday after the week, +2 business days
MONTHLY_M3 = "monthly_m3"        # monthly OECD series: first day of the 3rd month after the reference month

LAG_TEXT = {
    NEXT_DAY: "00:00 server time of the next calendar day after the observation date",
    BD2: "00:00 server time two business days (US federal calendar, weekends skipped) after the observation date",
    H10_WEEKLY: "H.10 released on the Monday after the observation week; usable 00:00 server time two business days after that release day",
    MONTHLY_M3: "monthly value (dated the 1st): usable 00:00 server time on the 1st of the third month after the reference month (assumed, unverified)",
}

# name -> (lag class, frequency as recorded here, description, note)
FRED_SERIES = {
    "VIXCLS": (NEXT_DAY, "daily", "CBOE VIX close", ""),
    "VXVCLS": (NEXT_DAY, "daily", "CBOE 3-month VIX close", ""),
    "VXNCLS": (NEXT_DAY, "daily", "CBOE Nasdaq-100 volatility close", ""),
    "GVZCLS": (NEXT_DAY, "daily", "CBOE gold volatility close", ""),
    "OVXCLS": (NEXT_DAY, "daily", "CBOE crude oil volatility close", ""),
    "DFII10": (BD2, "daily", "10-year TIPS constant-maturity real yield (H.15)", ""),
    "DGS10": (BD2, "daily", "10-year Treasury constant-maturity yield (H.15)", ""),
    "DGS2": (BD2, "daily", "2-year Treasury constant-maturity yield (H.15)", ""),
    "DGS3MO": (BD2, "daily", "3-month Treasury constant-maturity yield (H.15)", ""),
    "T10YIE": (BD2, "daily", "10-year breakeven inflation (H.15 based)", ""),
    "DFF": (BD2, "daily (7-day)", "effective federal funds rate (daily, includes weekends)", ""),
    "EFFR": (BD2, "daily", "effective federal funds rate (NY Fed, business days)", ""),
    "SOFR": (BD2, "daily", "secured overnight financing rate (NY Fed)", ""),
    "DTWEXBGS": (H10_WEEKLY, "daily (published weekly)", "nominal broad US dollar index (H.10)", ""),
    "BAMLH0A0HYM2": (BD2, "daily", "ICE BofA US high-yield option-adjusted spread",
                     "FRED serves only a short recent history of this ICE series (licence): see coverage"),
    "ECBDFR": (BD2, "daily", "ECB deposit facility rate (policy rate, daily on FRED)", "policy rate, not a market rate"),
    "ECBESTRVOLWGTTRMDMNRT": (BD2, "daily", "euro short-term rate (EUR STR), volume-weighted trimmed mean", "from 2019-10-01"),
    "IUDSOIA": (BD2, "daily", "SONIA (Bank of England)", "US federal calendar used for UK/ECB series (superset of closures)"),
    "IRSTCI01JPM156N": (MONTHLY_M3, "monthly", "Japan call money / interbank rate (OECD)", "yen financing, monthly average"),
    "IRSTCI01AUM156N": (MONTHLY_M3, "monthly", "Australia call money / interbank rate (OECD)", "AUD financing, monthly"),
    "IRSTCI01CHM156N": (MONTHLY_M3, "monthly", "Switzerland call money / interbank rate (OECD)", "CHF financing, monthly"),
    "IRSTCI01GBM156N": (MONTHLY_M3, "monthly", "UK call money / interbank rate (OECD)", "cross-check of SONIA, monthly"),
    "IRSTCI01EZM156N": (MONTHLY_M3, "monthly", "Euro area call money / interbank rate (OECD)", "cross-check of EUR rates, monthly"),
}
# tried and not available on FRED (404 at fetch time) are recorded by the fetcher in fetch_log.tsv


def fred_available_from(series, obs_date):
    cls = FRED_SERIES[series][0]
    if cls == NEXT_DAY:
        d = obs_date + dt.timedelta(days=1)
    elif cls == BD2:
        d = ta.add_business_days(obs_date, 2)
    elif cls == H10_WEEKLY:
        friday = obs_date + dt.timedelta(days=4 - obs_date.weekday())
        release = ta.next_business_day_on_or_after(ta.next_monday_after(friday))
        d = ta.add_business_days(release, 2)
    elif cls == MONTHLY_M3:
        d = ta.add_months_first(obs_date, 3)
    else:
        raise KeyError(cls)
    return ta.server_midnight(d)


# ---------------------------------------------------------------------------------------------
# CFTC
# ---------------------------------------------------------------------------------------------
# contract market code -> label.  Matched by code (column CFTC_Contract_Market_Code), never by name alone.
DISAGG_CODES = {
    "088691": "gold_comex", "084691": "silver_comex", "067651": "wti_nymex", "067411": "wti_ice_europe",
    "06765T": "brent_last_day_nymex", "06765J": "brent_financial_nymex", "023651": "natgas_nymex",
    "073732": "cocoa_ice", "083731": "coffee_c_ice", "080732": "sugar11_ice", "033661": "cotton2_ice",
}
FIN_CODES = {
    "13874A": "emini_sp500", "209742": "emini_nasdaq100", "124603": "dow_x5",
    "099741": "euro_fx", "096742": "british_pound", "097741": "japanese_yen",
}
# stored column name -> source column
DISAGG_FIELDS = {
    "oi": "Open_Interest_All",
    "prod_long": "Prod_Merc_Positions_Long_All", "prod_short": "Prod_Merc_Positions_Short_All",
    "swap_long": "Swap_Positions_Long_All", "swap_short": "Swap__Positions_Short_All", "swap_spread": "Swap__Positions_Spread_All",
    "mm_long": "M_Money_Positions_Long_All", "mm_short": "M_Money_Positions_Short_All", "mm_spread": "M_Money_Positions_Spread_All",
    "other_long": "Other_Rept_Positions_Long_All", "other_short": "Other_Rept_Positions_Short_All",
    "other_spread": "Other_Rept_Positions_Spread_All",
    "totrept_long": "Tot_Rept_Positions_Long_All", "totrept_short": "Tot_Rept_Positions_Short_All",
    "nonrept_long": "NonRept_Positions_Long_All", "nonrept_short": "NonRept_Positions_Short_All",
}
FIN_FIELDS = {
    "oi": "Open_Interest_All",
    "dealer_long": "Dealer_Positions_Long_All", "dealer_short": "Dealer_Positions_Short_All",
    "dealer_spread": "Dealer_Positions_Spread_All",
    "assetmgr_long": "Asset_Mgr_Positions_Long_All", "assetmgr_short": "Asset_Mgr_Positions_Short_All",
    "assetmgr_spread": "Asset_Mgr_Positions_Spread_All",
    "lev_long": "Lev_Money_Positions_Long_All", "lev_short": "Lev_Money_Positions_Short_All",
    "lev_spread": "Lev_Money_Positions_Spread_All",
    "other_long": "Other_Rept_Positions_Long_All", "other_short": "Other_Rept_Positions_Short_All",
    "other_spread": "Other_Rept_Positions_Spread_All",
    "totrept_long": "Tot_Rept_Positions_Long_All", "totrept_short": "Tot_Rept_Positions_Short_All",
    "nonrept_long": "NonRept_Positions_Long_All", "nonrept_short": "NonRept_Positions_Short_All",
}
CFTC_BASE = "https://www.cftc.gov/files/dea/history/"
CFTC_FILES = {   # report kind -> list of zip names (history file 2006-2016, then one file per year; 2026 is all sealed)
    "disagg": ["fut_disagg_txt_hist_2006_2016.zip"] + ["fut_disagg_txt_%d.zip" % y for y in range(2017, 2026)],
    "fin": ["fin_fut_txt_2006_2016.zip"] + ["fut_fin_txt_%d.zip" % y for y in range(2017, 2026)],
}
CFTC_CODES = {"disagg": DISAGG_CODES, "fin": FIN_CODES}
CFTC_FIELDS = {"disagg": DISAGG_FIELDS, "fin": FIN_FIELDS}

D = dt.date
# Documented actual release dates that differ from "Friday of the report week, next business day if a federal holiday".
# Source: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalSpecialAnnouncements/index.htm (fetched in
# this project, announcements dated 2014-2025) - report date -> actual release date.
RELEASE_OVERRIDES = {
    D(2014, 12, 23): D(2014, 12, 30),   # 2014-12-19 notice: next publication Tuesday 30 Dec (holidays 25-26 Dec)
    D(2015, 6, 30): D(2015, 7, 6),      # 2015-06-30 notice (also the holiday rule); premature incomplete release on 3 Jul ignored
    D(2020, 12, 21): D(2020, 12, 28),   # 2020-12-28 notice
    D(2021, 6, 15): D(2021, 6, 21),     # 2021-06-17 notice (Juneteenth Friday 18 Jun)
    D(2025, 1, 7): D(2025, 1, 13),      # 2025-01-07 notice (National Day of Mourning, Thursday 9 Jan)
    # ION cyber incident, 2023 ("report originally scheduled for X was issued on Y")
    D(2023, 1, 31): D(2023, 2, 24), D(2023, 2, 7): D(2023, 3, 3), D(2023, 2, 14): D(2023, 3, 8),
    D(2023, 2, 21): D(2023, 3, 10), D(2023, 2, 28): D(2023, 3, 14), D(2023, 3, 7): D(2023, 3, 16),
    D(2023, 3, 14): D(2023, 3, 21),
    # October-November 2025 lapse in appropriations: "New Publish Date" table of the 2025-12-09 notice
    # (report dates before the sealed cut only)
    D(2025, 9, 30): D(2025, 11, 19), D(2025, 10, 7): D(2025, 11, 21), D(2025, 10, 14): D(2025, 11, 25),
    D(2025, 10, 21): D(2025, 12, 2), D(2025, 10, 28): D(2025, 12, 5), D(2025, 11, 4): D(2025, 12, 9),
    D(2025, 11, 10): D(2025, 12, 10), D(2025, 11, 18): D(2025, 12, 12), D(2025, 11, 25): D(2025, 12, 15),
}
# Report-date ranges (inclusive) whose release date could NOT be established from the CFTC site -> 'unknown'.
UNKNOWN_RELEASE_RANGES = [
    (D(2013, 10, 1), D(2013, 10, 29),
     "US government shutdown 1-16 Oct 2013: the allowed CFTC pages hold no release dates for the catch-up; range widened to 29 Oct (margin)"),
    (D(2018, 12, 24), D(2019, 3, 5),
     "shutdown from 22 Dec 2018: press release 7864-19 gives only EXPECTED dates (first catch-up 1 Feb 2019, then two per week "
     "until current); actual dates not on the site; range runs to the report dated 5 Mar 2019 (first report on the normal schedule by plan, +1 week margin)"),
]


# One-off closures of US federal offices by executive order / national day of mourning (not in timeaxis.us_federal_holidays).
# Used ONLY by the CFTC holiday-week delay rule below (they can only make a release later, i.e. more conservative).
# On the CFTC special-announcements page: 2014-12-26 (notice of 2014-12-19), 2018-12-05 (National Day of Mourning),
# 2020-12-24 (notice of 2020-12-28), 2025-01-09 (National Day of Mourning). The others are from the author's memory of
# executive orders and are NOT verified on the two allowed hosts: 2007-12-24, 2009-12-24, 2012-12-24, 2014-12-24, 2018-12-24,
# 2019-12-24.
CFTC_EXTRA_CLOSURES = {D(2007, 12, 24), D(2009, 12, 24), D(2012, 12, 24), D(2014, 12, 24), D(2014, 12, 26),
                       D(2018, 12, 5), D(2018, 12, 24), D(2019, 12, 24), D(2020, 12, 24), D(2025, 1, 9)}


def _closed(d):
    return (not ta.is_business_day(d)) or d in CFTC_EXTRA_CLOSURES


def cftc_release_date(report_date):
    """(release date or None, basis). None = unknown.
    basis: 'override' (documented actual date), 'nominal' (the Friday of the report week, 15:30 New York), 'holiday'
    (that Friday is closed: next open day), 'holiday_week' (a closed weekday lies between the report date and the Friday:
    the CFTC page says 'Federal holidays delay the release by one day' (note of Dec 2008: Thursday holidays moved the
    releases to Monday); conservative rule: release = next open day after the Friday). Exception documented on the page
    (note of 21 Dec 2018): a Tuesday holiday after a Monday report date keeps the Friday publication ('Friday as usual')."""
    for lo, hi, why in UNKNOWN_RELEASE_RANGES:
        if lo <= report_date <= hi:
            return None, "unknown"
    if report_date in RELEASE_OVERRIDES:
        return RELEASE_OVERRIDES[report_date], "override"
    friday = report_date + dt.timedelta(days=4 - report_date.weekday())
    if _closed(friday):
        rel = friday + dt.timedelta(days=1)
        while _closed(rel):
            rel += dt.timedelta(days=1)
        return rel, "holiday"
    d = report_date + dt.timedelta(days=1)
    while d < friday:
        if _closed(d) and d.weekday() < 5 and not (report_date.weekday() == 0 and d.weekday() == 1):
            rel = friday + dt.timedelta(days=1)
            while _closed(rel):
                rel += dt.timedelta(days=1)
            return rel, "holiday_week"
        d += dt.timedelta(days=1)
    return friday, "nominal"


def cftc_available_from(report_date):
    """Server epoch or None. Release at 15:30 New York. Friday release -> 00:00 server of the following Monday;
    any other release day -> 00:00 server of the next calendar day."""
    rel, _ = cftc_release_date(report_date)
    if rel is None:
        return None
    d = ta.next_monday_after(rel) if rel.weekday() == 4 else rel + dt.timedelta(days=1)
    return ta.server_midnight(d)
