# -*- coding: utf-8 -*-
"""Zones of the exact-indicator track (PLAN 11.2). The bounds are the loader's constants (research/common/dataloader.py), never typed again:

  zone 1  start of history .. TRACK_BOUNDS[track]["discovery"][1]            (long track 2018-12-31, recent track 2021-12-31)
  zone 2  that bound       .. VALIDATION_FROM (2022-12-01)                    (= the track's confirmation bounds)
  zone 3  VALIDATION_FROM  .. SEALED_FROM (2025-12-01)
  (zone 4, the sealed period, is never loaded by this package.)

A trade belongs to the zone of its ENTRY bar (M8): lo <= entry bar open time < hi.
"""
from __future__ import annotations

import numpy as np

from research.common import dataloader as dl

ZONES = (1, 2, 3)


def zone_bounds(track: str) -> dict:
    """{zone: (lo, hi)} epoch bounds, lo <= t < hi, lo None = start of history."""
    if track not in ("long", "recent"):
        raise ValueError("track must be 'long' or 'recent', got %r" % (track,))
    d_end = dl.TRACK_BOUNDS[track]["discovery"][1]
    c_end = dl.TRACK_BOUNDS[track]["confirmation"][1]
    return {1: (None, d_end), 2: (d_end, c_end), 3: (dl.VALIDATION_FROM, dl.SEALED_FROM)}


def zone_of_times(t, track: str) -> np.ndarray:
    """Zone number (1, 2, 3) per epoch time; 0 for a time before the first zone cannot happen, 4 for a time at or after the sealed cut (never present in loaded data)."""
    t = np.asarray(t, np.int64)
    b = zone_bounds(track)
    z = np.full(len(t), 4, np.int8)
    z[t < b[3][1]] = 3
    z[t < b[3][0]] = 2
    z[t < b[2][0]] = 1
    return z


def min_trades(tf: str) -> int:
    """PLAN 11.4 point 2: 30 trades on daily bars, 60 otherwise."""
    return 30 if tf == "D1" else 60
