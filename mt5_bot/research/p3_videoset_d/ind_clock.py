# -*- coding: utf-8 -*-
"""The lead's own clock rule (not a port of any script). Hour and weekday come from the bar OPEN time t (broker server clock, encoded as if UTC).

hour = (t // 3600) % 24; weekday (Monday = 0) = ((t // 86400) + 3) % 7, since 1970-01-01 was a Thursday.
"""
from __future__ import annotations

import numpy as np

USES_VOLUME = False

META = {
    "name": "Clock (bar open hour and weekday)",
    "author": "lead (own rule, not a port)",
    "source_file": None,
    "source_sha256": None,
    "pine_version": None,
    "defaults": {"hour": 0, "days": "mon-fri", "start": 0, "end": 24},
    "outputs": {
        "at": {"kind": "event", "desc": "the bar opens in hour `hour` on a weekday of the days set. Signal role."},
        "window": {"kind": "side", "desc": "+1 where start <= open hour < end and the weekday is in the days set, else -1 (never 0)."},
        "always": {"kind": "side", "desc": "+1 on every bar (neutral state)."},
    },
}

DAYS = {"mon-fri": 5, "mon-thu": 4, "all": 7}     # weekdays 0..k-1 (Monday = 0)


def _int(name, v, lo, hi):
    if isinstance(v, bool) or int(v) != v or not (lo <= int(v) <= hi):
        raise ValueError("%s must be an integer in %d..%d, got %r" % (name, lo, hi, v))
    return int(v)


def compute(bars, hour=0, days="mon-fri", start=0, end=24):
    hour = _int("hour", hour, 0, 23)
    start = _int("start", start, 0, 23)
    end = _int("end", end, 1, 24)
    if days not in DAYS:
        raise ValueError("days must be one of %s, got %r" % (sorted(DAYS), days))
    if start >= end:
        raise ValueError("start (%d) must be below end (%d)" % (start, end))
    t = np.asarray(bars["t"], dtype=np.int64)
    h = (t // 3600) % 24
    wd = ((t // 86400) + 3) % 7
    dok = wd < DAYS[days]
    return {"at": (h == hour) & dok,
            "window": np.where((h >= start) & (h < end) & dok, 1.0, -1.0),
            "always": np.ones(len(t))}
