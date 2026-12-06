# -*- coding: utf-8 -*-
"""Second, independent port of the 'TMA Overlay' study (Pine version 4), bar by bar from the Pine text. Does not import the fast port. Time zone: standard-library zoneinfo, but the local time to unix time
conversion is done by searching the offsets (a different route from the fast port)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

from . import pine_ref as pr

NAN = float("nan")


def _local_to_unix(zone, y, mo, d, hh, mm):
    """unix seconds of the wall-clock time y-mo-d hh:mm in `zone`: try the UTC offsets in force around that day; first one that reproduces the wall-clock time wins; in a gap the earlier offset."""
    naive = datetime(y, mo, d, hh, mm, tzinfo=timezone.utc)
    base = int(naive.timestamp())
    offs = []
    for shift_h in (-30, -12, 0, 12, 30):
        probe = datetime.fromtimestamp(base + shift_h * 3600, timezone.utc).astimezone(zone)
        off = int(probe.utcoffset().total_seconds())
        if off not in offs:
            offs.append(off)
    hits = []
    for off in offs:
        u = base - off
        w = datetime.fromtimestamp(u, timezone.utc).astimezone(zone)
        if (w.year, w.month, w.day, w.hour, w.minute) == (y, mo, d, hh, mm):
            hits.append(u)
    if hits:
        return min(hits)          # ambiguous wall-clock time: the first occurrence (same as fold = 0)
    return base - max(offs) if len(offs) > 1 else base - offs[0]   # gap: the offset in force before the change is the larger one in spring


def compute(bars: dict, len1: int = 21, len2: int = 50, len3: int = 100, len4: int = 200, ema_len: int = 2, tz: str = "America/Chicago", show_session: bool = True,
            analysis_start_hour: int = 7, analysis_start_minute: int = 0, session_start_hour: int = 8, session_start_minute: int = 30, session_end_hour: int = 12, session_end_minute: int = 0,
            show_mon: bool = True, show_tue: bool = True, show_wed: bool = True, show_thu: bool = True, show_fri: bool = True, show_sat: bool = False, show_sun: bool = False) -> dict:
    n = len(bars["t"])
    op = [float(x) for x in bars["o"]]
    cl = [float(x) for x in bars["c"]]
    zone = ZoneInfo(tz)
    sma_by_len = {L: pr.sma(cl, L) for L in (len1, len2, len3, len4)}
    smma = {L: [] for L in (len1, len2, len3, len4)}
    ema2 = pr.ema(cl, ema_len)
    # Pine dayofweek: Sunday 1 .. Saturday 7
    day_on = {1: show_sun, 2: show_mon, 3: show_tue, 4: show_wed, 5: show_thu, 6: show_fri, 7: show_sat}
    keys = ["smma_21", "smma_50", "smma_100", "smma_200", "ema_2", "trend_fill", "strike_bull", "strike_bear", "engulf_bull", "engulf_bear", "session_analysis", "session_main"]
    out = {k: [] for k in keys}
    for i in range(n):
        vals = []
        for L in (len1, len2, len3, len4):
            prev = smma[L][i - 1] if i >= 1 else NAN
            if prev != prev:
                v = sma_by_len[L][i]
            else:
                v = (prev * (L - 1) + cl[i]) / L
            smma[L].append(v)
            vals.append(v)
        out["smma_21"].append(vals[0]); out["smma_50"].append(vals[1]); out["smma_100"].append(vals[2]); out["smma_200"].append(vals[3])
        out["ema_2"].append(ema2[i])
        e, s4 = ema2[i], vals[3]
        out["trend_fill"].append(1.0 if e > s4 else (-1.0 if e < s4 else 0.0))
        c0, c1, c2, c3 = cl[i], pr.back(cl, i, 1), pr.back(cl, i, 2), pr.back(cl, i, 3)
        o0, o1, o2, o3 = op[i], pr.back(op, i, 1), pr.back(op, i, 2), pr.back(op, i, 3)
        out["strike_bear"].append(c3 > o3 and c2 > o2 and c1 > o1 and c0 < o1)
        out["strike_bull"].append(c3 < o3 and c2 < o2 and c1 < o1 and c0 > o1)
        out["engulf_bull"].append(o0 <= c1 and o0 < o1 and c0 > o1)
        out["engulf_bear"].append(o0 >= c1 and o0 > o1 and c0 < o1)
        # session shading
        tu = int(bars["t"][i])
        w = datetime.fromtimestamp(tu, timezone.utc).astimezone(zone)
        dow = (w.isoweekday() % 7) + 1          # isoweekday Mon 1..Sun 7 -> Sun 1, Mon 2 ... Sat 7
        a_on = a_on2 = False
        if show_session and day_on[dow]:
            t_end = _local_to_unix(zone, w.year, w.month, w.day, session_end_hour, session_end_minute)
            t_s1 = _local_to_unix(zone, w.year, w.month, w.day, analysis_start_hour, analysis_start_minute)
            t_s2 = _local_to_unix(zone, w.year, w.month, w.day, session_start_hour, session_start_minute)
            a_on = (t_s1 <= tu) and (tu <= t_end)
            a_on2 = (t_s2 <= tu) and (tu <= t_end)
        out["session_analysis"].append(1.0 if a_on else 0.0)
        out["session_main"].append(1.0 if a_on2 else 0.0)
    return {k: np.array(v, dtype=float) for k, v in out.items()}
