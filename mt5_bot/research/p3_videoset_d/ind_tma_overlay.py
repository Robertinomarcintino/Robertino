# -*- coding: utf-8 -*-
"""Fast port of the 'TMA Overlay' study (Pine version 4): four smoothed moving averages, an EMA(2) trend fill against the slowest one, a three-bar strike mark, an engulfing mark and two session shadings.
Engineering rebuild only: no strategy, no result. The script has no Buy / Sell of its own.

The session flags need the exchange time zone: `bars["t"]` must be true unix time in UTC (see open_points/tma_overlay.md); they use the standard-library `zoneinfo` (IANA database of this machine).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from . import pine_ta as ta

META = {
    "name": "TMA Overlay",
    "author": "ArtyFXC (per video)",
    "source_file": "/home/user/owner_private/indicators/videos/tma_overlay__ArtyFXC_per_video__vNA_owner_paste.pine",
    "source_sha256": "00ab00f1b5be39b6d6b2df2988f4622e46ae67ff8e3995f630d5a48af9cf363b",
    "pine_version": 4,
    # lengths are literal constants in the source (their input() calls are commented out); the rest are the published input defaults
    "defaults": {
        "len1": 21, "len2": 50, "len3": 100, "len4": 200, "ema_len": 2,
        "tz": "America/Chicago", "show_session": True,
        "analysis_start_hour": 7, "analysis_start_minute": 0,
        "session_start_hour": 8, "session_start_minute": 30, "session_end_hour": 12, "session_end_minute": 0,
        "show_mon": True, "show_tue": True, "show_wed": True, "show_thu": True, "show_fri": True, "show_sat": False, "show_sun": False,
    },
    "outputs": {
        "smma_21": {"kind": "line", "desc": "smoothed MA, length 21 (white line): sma seed, then (prev*(n-1)+close)/n"},
        "smma_50": {"kind": "line", "desc": "smoothed MA, length 50 (green line)"},
        "smma_100": {"kind": "line", "desc": "smoothed MA, length 100 (yellow line; the script hides it with its switch 'Show 100 Line', default on; not gated here)"},
        "smma_200": {"kind": "line", "desc": "smoothed MA, length 200 (red line)"},
        "ema_2": {"kind": "line", "desc": "EMA(2) of close (invisible line used for the trend fill)"},
        "trend_fill": {"kind": "side", "desc": "trend fill state: +1 (green) EMA(2) > smma_200, -1 (red) EMA(2) < smma_200, 0 equal or na; direction role"},
        "strike_bull": {"kind": "event", "desc": "bullish three-bar strike mark (triangle up under the bar): three closes below their opens (bars 3,2,1 back) and close above the open one bar back"},
        "strike_bear": {"kind": "event", "desc": "bearish three-bar strike mark (triangle down over the bar): three closes above their opens and close below the open one bar back"},
        "engulf_bull": {"kind": "event", "desc": "bullish engulfing mark (also an alert): open <= previous close, open < previous open, close > previous open"},
        "engulf_bear": {"kind": "event", "desc": "bearish engulfing mark (also an alert): open >= previous close, open > previous open, close < previous open"},
        "session_analysis": {"kind": "value", "desc": "1 if the first shading is on (bar open time between the analysis start and the session end, local time of tz, weekday switched on), else 0; zone role (time filter)"},
        "session_main": {"kind": "value", "desc": "1 if the second shading is on (bar open time between the session start and the session end), else 0; zone role (time filter)"},
    },
}


def _smma(src: np.ndarray, n: int) -> np.ndarray:
    base = ta.sma(src, n)
    out = np.full(len(src), np.nan)
    prev = np.nan
    for i in range(len(src)):
        if prev != prev:
            cur = base[i]
        else:
            cur = (prev * (n - 1) + src[i]) / n
        out[i] = cur
        prev = cur
    return out


def _pine_dow(wd0: int) -> int:
    """python weekday (Mon = 0) -> Pine v4 dayofweek (Sunday = 1 ... Saturday = 7)."""
    return (wd0 + 1) % 7 + 1


def session_flags(t, tz, show_session, sh, sm, sh2, sm2, eh, em, days):
    """(analysis, main) bool arrays. t = unix seconds; days = {pine dayofweek number: bool}."""
    zone = ZoneInfo(tz)
    n = len(t)
    a1 = np.zeros(n, dtype=bool)
    a2 = np.zeros(n, dtype=bool)
    if not show_session:
        return a1, a2
    cache: dict = {}

    def local_ts(y, mo, d, hh, mm):
        key = (y, mo, d, hh, mm)
        if key not in cache:
            cache[key] = int(datetime(y, mo, d, hh, mm, tzinfo=zone).timestamp())      # fold = 0
        return cache[key]

    for i in range(n):
        ti = int(t[i])
        loc = datetime.fromtimestamp(ti, zone)
        if not days.get(_pine_dow(loc.weekday()), False):
            continue
        end = local_ts(loc.year, loc.month, loc.day, eh, em)
        a1[i] = local_ts(loc.year, loc.month, loc.day, sh, sm) <= ti <= end
        a2[i] = local_ts(loc.year, loc.month, loc.day, sh2, sm2) <= ti <= end
    return a1, a2


def compute(bars: dict, len1: int = 21, len2: int = 50, len3: int = 100, len4: int = 200, ema_len: int = 2, tz: str = "America/Chicago", show_session: bool = True,
            analysis_start_hour: int = 7, analysis_start_minute: int = 0, session_start_hour: int = 8, session_start_minute: int = 30, session_end_hour: int = 12, session_end_minute: int = 0,
            show_mon: bool = True, show_tue: bool = True, show_wed: bool = True, show_thu: bool = True, show_fri: bool = True, show_sat: bool = False, show_sun: bool = False) -> dict:
    o = np.asarray(bars["o"], dtype=np.float64)
    c = np.asarray(bars["c"], dtype=np.float64)
    s1, s2, s3, s4 = _smma(c, len1), _smma(c, len2), _smma(c, len3), _smma(c, len4)
    e2 = ta.ema(c, ema_len)
    with np.errstate(invalid="ignore"):
        fill = np.where(e2 > s4, 1.0, np.where(e2 < s4, -1.0, 0.0))
        c1, c2, c3 = ta.shift(c, 1), ta.shift(c, 2), ta.shift(c, 3)
        o1, o2, o3 = ta.shift(o, 1), ta.shift(o, 2), ta.shift(o, 3)
        bear_sig = (c3 > o3) & (c2 > o2) & (c1 > o1) & (c < o1)
        bull_sig = (c3 < o3) & (c2 < o2) & (c1 < o1) & (c > o1)
        bull_eng = (o <= c1) & (o < o1) & (c > o1)
        bear_eng = (o >= c1) & (o > o1) & (c < o1)
    days = {2: show_mon, 3: show_tue, 4: show_wed, 5: show_thu, 6: show_fri, 7: show_sat, 1: show_sun}
    a1, a2 = session_flags(bars["t"], tz, show_session, analysis_start_hour, analysis_start_minute, session_start_hour, session_start_minute, session_end_hour, session_end_minute, days)
    return {
        "smma_21": s1, "smma_50": s2, "smma_100": s3, "smma_200": s4, "ema_2": e2, "trend_fill": fill,
        "strike_bull": bull_sig, "strike_bear": bear_sig, "engulf_bull": bull_eng, "engulf_bear": bear_eng,
        "session_analysis": a1.astype(float), "session_main": a2.astype(float),
    }
