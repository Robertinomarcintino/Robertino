# -*- coding: utf-8 -*-
"""P1-TB01 (data quality): which clock do the H1 bar stamps follow? Pure functions on bar times and TICK VOLUME only.
No prices, no returns, no trading rule. Nothing here reads data.

Bar time = naive server date-time read as UTC epoch (as the loader gives it). Calendar:
  * weekday / hour of a bar come from the stamp itself (the server clock as stamped);
  * a bar belongs to the server week whose Monday is its Monday (a Sunday bar belongs to the week before it);
  * the KIND of a week is decided from real time-zone rules (zoneinfo) at noon on the Wednesday of that week:
      a_winter   US winter + UK winter
      b_summer   US summer + UK summer
      c_spring   spring mismatch (post-2006: US summer, UK winter, March; up to 2006: UK summer, US winter, late March / early April)
      d_autumn   autumn mismatch (US summer, UK winter, late October / early November; exists from 2007 only)
  * the YEAR of a week is the calendar year of its Monday.
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

LONDON = ZoneInfo("Europe/London")
NEWYORK = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
KINDS = ("a_winter", "b_summer", "c_spring", "d_autumn")
BLOCKS = (("1999-2006", 1999, 2006), ("2007-2012", 2007, 2012), ("2013-2018", 2013, 2018))
LONDON_RANGE = range(7, 13)      # server hours whose rise (h over h-1) is searched for the London-open step
US_RANGE = range(13, 19)


def block_of(year: int) -> str:
    for name, a, b in BLOCKS:
        if a <= year <= b:
            return name
    return "other"


def week_kind(monday: dt.date) -> str:
    """Kind of the week starting on ``monday`` (Wednesday noon, real zone rules)."""
    wed = dt.datetime(monday.year, monday.month, monday.day, 12, 0) + dt.timedelta(days=2)
    uk_summer = wed.replace(tzinfo=LONDON).utcoffset() == dt.timedelta(hours=1)
    us_summer = wed.replace(tzinfo=NEWYORK).utcoffset() == dt.timedelta(hours=-4)
    if uk_summer and us_summer:
        return "b_summer"
    if not uk_summer and not us_summer:
        return "a_winter"
    return "c_spring" if wed.month <= 6 else "d_autumn"


def calendar(t: np.ndarray) -> pd.DataFrame:
    """Per bar: weekday (0=Mon), server hour, Monday date of its week, week kind, year of the Monday, block."""
    t = np.asarray(t, np.int64)
    days = t // 86400
    wd = ((days + 3) % 7).astype(np.int8)               # 1970-01-01 was a Thursday
    hour = ((t % 86400) // 3600).astype(np.int8)
    mon = days - wd
    uniq = np.unique(mon)
    kinds, years = {}, {}
    for m in uniq:
        d = dt.date(1970, 1, 1) + dt.timedelta(days=int(m))
        kinds[int(m)] = week_kind(d)
        years[int(m)] = d.year
    kind = np.array([kinds[int(m)] for m in mon])
    year = np.array([years[int(m)] for m in mon], np.int16)
    return pd.DataFrame({"t": t, "wd": wd, "hour": hour, "week": mon, "kind": kind, "year": year,
                         "block": [block_of(int(y)) for y in year]})


def expected_server_hours(monday: dt.date) -> dict:
    """Server hour (floor) of three events in the week of ``monday`` (Wednesday) under the two readings.
    US rule: server = New York + 7 h. EU rule: server = London + 2 h. London 08:00, New York 08:30 and 09:30."""
    wed = monday + dt.timedelta(days=2)
    out = {}
    for ev, tz, hh, mm in (("LON0800", LONDON, 8, 0), ("NY0830", NEWYORK, 8, 30), ("NY0930", NEWYORK, 9, 30)):
        inst = dt.datetime(wed.year, wed.month, wed.day, hh, mm, tzinfo=tz).astimezone(UTC)
        ny = inst.astimezone(NEWYORK)
        lo = inst.astimezone(LONDON)
        out[ev + "_US"] = (ny + dt.timedelta(hours=7)).hour
        out[ev + "_EU"] = (lo + dt.timedelta(hours=2)).hour
    return out


def profile_table(cal: pd.DataFrame, vol: np.ndarray, level: np.ndarray | None = None) -> pd.DataFrame:
    """Sum and count of relative tick volume by (year, block, kind, server hour), Monday-Friday bars only.
    Relative volume = tick volume / mean tick volume of the instrument-year (removes the growth of volume over the years,
    so that pooling years does not let the late years dominate). ``level`` = that mean per bar (computed here if None)."""
    d = cal.copy()
    d["v"] = np.asarray(vol, np.float64)
    d = d[d["wd"] < 5]
    if level is None:
        lv = d.groupby("year")["v"].transform("mean")
    else:
        lv = np.asarray(level)[cal["wd"].to_numpy() < 5]
    d["rel"] = d["v"] / lv
    g = d.groupby(["year", "block", "kind", "hour"]).agg(sum_rel=("rel", "sum"), n_bars=("rel", "size")).reset_index()
    return g


def pool(prof: pd.DataFrame, by: list) -> pd.DataFrame:
    """Pool profile rows over the given keys (e.g. ['block','kind','hour'])."""
    return prof.groupby(by).agg(sum_rel=("sum_rel", "sum"), n_bars=("n_bars", "sum")).reset_index()


def share_vector(hours: np.ndarray, sum_rel: np.ndarray, n_bars: np.ndarray) -> np.ndarray:
    """Mean relative volume by server hour 0..23 as a share of the day's total (NaN where the hour has no bar)."""
    m = np.full(24, np.nan)
    for h, s, n in zip(hours, sum_rel, n_bars):
        if n > 0:
            m[int(h)] = s / n
    tot = np.nansum(m)
    return m / tot if tot > 0 else m


def steps(share: np.ndarray) -> dict:
    """Largest hour-over-hour rise: server hour h in 7..12 (London step) and 13..18 (US step), rise = share[h]-share[h-1];
    also the ratio share[h]/share[h-1]. Hours with no bar are skipped (NaN)."""
    out = {}
    for name, rng in (("lon", LONDON_RANGE), ("us", US_RANGE)):
        hs = np.array(list(rng))
        rise = np.array([share[h] - share[h - 1] for h in hs])
        ratio = np.array([share[h] / share[h - 1] if share[h - 1] > 0 else np.nan for h in hs])
        if np.all(np.isnan(rise)):
            out.update({name + "_hour": np.nan, name + "_rise": np.nan, name + "_second_hour": np.nan, name + "_second_rise": np.nan, name + "_ratio_hour": np.nan, name + "_ratio": np.nan})
            continue
        order = np.argsort(-np.nan_to_num(rise, nan=-np.inf), kind="stable")
        i0, i1 = order[0], order[1]
        j = int(np.nanargmax(ratio)) if not np.all(np.isnan(ratio)) else 0
        out.update({name + "_hour": int(hs[i0]), name + "_rise": float(rise[i0]), name + "_second_hour": int(hs[i1]), name + "_second_rise": float(rise[i1]),
                    name + "_ratio_hour": int(hs[j]), name + "_ratio": float(ratio[j])})
    return out


def week_edges(cal: pd.DataFrame, drop_first_last_week: bool = True) -> pd.DataFrame:
    """One row per week: kind, year, block, first bar (weekday, hour), last bar (weekday, hour) and whether the four
    asked bars exist: Monday 00:00, Monday 01:00, Friday 23:00, Saturday 00:00. Weeks need a Wednesday bar to count.
    The first and last week of the series are dropped (cut by the data start / the discovery cut)."""
    c = cal.sort_values("t")
    g = c.groupby("week")
    first = g.head(1).set_index("week")
    last = g.tail(1).set_index("week")
    w = pd.DataFrame({"kind": first["kind"], "year": first["year"], "block": first["block"],
                      "first_wd": first["wd"], "first_hour": first["hour"], "last_wd": last["wd"], "last_hour": last["hour"]})
    has = lambda wd_, h_: c[(c["wd"] == wd_) & (c["hour"] == h_)].groupby("week").size().reindex(w.index).fillna(0) > 0   # noqa: E731
    w["mon00"], w["mon01"], w["fri23"], w["sat00"] = has(0, 0), has(0, 1), has(4, 23), has(5, 0)
    w["has_wed"] = c[c["wd"] == 2].groupby("week").size().reindex(w.index).fillna(0) > 0
    if drop_first_last_week and len(w) > 2:
        w = w.iloc[1:-1]
    return w[w["has_wed"]].reset_index()


# ----------------------------------------------------------------------------------------------------------------------------------
# Week-by-week shift of the tick-volume profile against a reference profile (relative clock; says nothing about the absolute clock)
SHIFTS = (-2, -1, 0, 1, 2)


def week_profiles(frames: list, days=(1, 2, 3)) -> pd.DataFrame:
    """Per week: share-of-day profile over server hours 0..23 (Tue-Thu bars only, relative volume pooled over the instruments).
    ``frames``: DataFrames with columns week, kind, year, block, wd, hour, rel (rel = volume / instrument-year mean). Weeks with fewer than 22 hours present are dropped."""
    d = pd.concat(frames)
    x = d[d["wd"].isin(days)]
    prof = x.groupby(["week", "hour"])["rel"].mean().unstack()
    n = x.groupby("week").size().rename("bars")
    prof = prof.dropna(thresh=22)
    sh = prof.div(prof.sum(axis=1), axis=0)
    meta = d.groupby("week")[["kind", "year", "block"]].first()
    return sh.join(meta).join(n)


def best_shift(v: np.ndarray, ref: np.ndarray, lo: int = 4, hi: int = 19) -> tuple:
    """Shift s in -2..2 maximising corr(ref[h], v[h+s]) over hours lo..hi (NaN-safe). s = +1: events appear one hour LATER in the stamps than in the reference.
    Returns (s, corr at s, corr at 0)."""
    hs = np.arange(lo, hi + 1)
    sc = {}
    for s in SHIFTS:
        a, b = ref[hs], v[hs + s]
        m = ~(np.isnan(a) | np.isnan(b))
        sc[s] = np.corrcoef(a[m], b[m])[0, 1] if m.sum() > 5 else np.nan
    s = max(sc, key=lambda k: -np.inf if np.isnan(sc[k]) else sc[k])
    return s, sc[s], sc[0]


def segments(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Runs of consecutive weeks (rows in week order) with the same value of ``col``: first Monday, last Monday, weeks, value, kinds (W winter, s summer)."""
    d = df.sort_values("week").reset_index(drop=True)
    g = (d[col] != d[col].shift()).cumsum()
    rows = []
    for _, x in d.groupby(g):
        rows.append({"from_monday": x["monday"].iloc[0], "to_monday": x["monday"].iloc[-1], "weeks": len(x), col: x[col].iloc[0],
                     "kinds": "".join("W" if k == "a_winter" else "s" for k in x["kind"])})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------------------------------------------------------
# P1-TB02: classification of server weeks by bar times only (addendum 16, "Clock of the confirmation period")
def classify_weeks(t: np.ndarray) -> pd.DataFrame:
    """One row per server week (Monday date) of the bar times ``t``: first bar (weekday, hour), last bar, bars, pattern, class.
    pattern: 'NY+7' (first Mon 00:00 and last Fri 23:00), 'NY+8' (first Mon 01:00 and last Sat 00:00), else 'other'.
    class: the pattern if it is one of the two, else the class of the nearest earlier week that had a pattern ('' before the first one).
    A week in which US and UK summer time differ (c_spring / d_autumn of ``week_kind``) is flagged ``mismatch``."""
    c = calendar(np.asarray(t, np.int64)).sort_values("t")
    g = c.groupby("week")
    first, last = g.head(1).set_index("week"), g.tail(1).set_index("week")
    w = pd.DataFrame({"first_wd": first["wd"], "first_hour": first["hour"], "last_wd": last["wd"], "last_hour": last["hour"], "bars": g.size(), "kind": first["kind"]})
    pat = np.where((w["first_wd"] == 0) & (w["first_hour"] == 0) & (w["last_wd"] == 4) & (w["last_hour"] == 23), "NY+7",
                   np.where((w["first_wd"] == 0) & (w["first_hour"] == 1) & (w["last_wd"] == 5) & (w["last_hour"] == 0), "NY+8", "other"))
    w["pattern"] = pat
    cur, cls = "", []
    for p in pat:
        if p != "other":
            cur = p
        cls.append(cur)
    w["clock"] = cls
    w["mismatch"] = w["kind"].isin(["c_spring", "d_autumn"])
    w["monday"] = [str(dt.date(1970, 1, 1) + dt.timedelta(days=int(x))) for x in w.index]
    return w.reset_index()


def name_edge(wd, hour) -> str:
    return "%s %02d:00" % (["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][int(wd)], int(hour))
