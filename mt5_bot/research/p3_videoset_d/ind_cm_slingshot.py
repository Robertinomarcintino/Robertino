# -*- coding: utf-8 -*-
"""Fast port of the 'CM Sling Shot System' overlay (Pine version 1 on the platform, no version line).

Two EMAs of the close (slow / fast), a trend state from their order, a pullback mark and an entry mark. Engineering rebuild only: no strategy, no result.
All outputs are the raw conditions of the script; the script's display switches (which only hide or show a mark) are not applied (see open_points/cm_slingshot.md).
"""
from __future__ import annotations

import numpy as np

from . import pine_ta as ta

META = {
    "name": "CM Sling Shot System",
    "author": "ChrisMoody (publication handle)",
    "source_file": "/home/user/owner_private/indicators/videos/cm_sling_shot__ChrisMoody__vNA.pine",
    "source_sha256": "9d2ebdd8d880536d2eec5976d5ebc262b981682e7581e54412daccdb3cf8e8ad",
    "pine_version": 1,
    # the two lengths are literal constants in the source (not inputs); the six inputs are display switches only
    "defaults": {"slow_len": 62, "fast_len": 38},
    "outputs": {
        "ema_slow": {"kind": "line", "desc": "slow EMA of close (the thick plotted line)"},
        "ema_fast": {"kind": "line", "desc": "fast EMA of close (the thin plotted line)"},
        "trend": {"kind": "side", "desc": "+1 while fast >= slow (trend triangle at the bottom), -1 while fast < slow (triangle at the top), 0 if either is na; direction role"},
        "ma_state": {"kind": "side", "desc": "colour state of the two lines: +1 fast > slow (green), -1 fast < slow (red), 0 equal (yellow); equals trend except on exact equality"},
        "pullback_up": {"kind": "event", "desc": "aggressive mark: fast > slow and close < fast (bar highlight); signal role (alert to a possible long)"},
        "pullback_dn": {"kind": "event", "desc": "aggressive mark: fast < slow and close > fast (bar highlight); signal role (alert to a possible short)"},
        "entry_up": {"kind": "event", "desc": "conservative long entry: fast > slow, close[1] < fast, close > fast (arrow up / letter B / bar highlight); signal role"},
        "entry_dn": {"kind": "event", "desc": "conservative short entry: fast < slow, close[1] > fast, close < fast (arrow down / letter S / bar highlight); signal role"},
        "letter_b_level": {"kind": "line", "desc": "price at which the optional letter B is drawn (low - true range) on an entry_up bar, else NaN"},
        "letter_s_level": {"kind": "line", "desc": "price at which the optional letter S is drawn (high + true range) on an entry_dn bar, else NaN"},
    },
}


def compute(bars: dict, slow_len: int = 62, fast_len: int = 38) -> dict:
    c = np.asarray(bars["c"], dtype=np.float64)
    h = np.asarray(bars["h"], dtype=np.float64)
    l = np.asarray(bars["l"], dtype=np.float64)
    slow = ta.ema(c, slow_len)
    fast = ta.ema(c, fast_len)
    c1 = ta.shift(c, 1)
    with np.errstate(invalid="ignore"):
        up = fast > slow
        dn = fast < slow
        pb_up = up & (c < fast)
        pb_dn = dn & (c > fast)
        en_up = up & (c1 < fast) & (c > fast)
        en_dn = dn & (c1 > fast) & (c < fast)
        trend = np.where(fast >= slow, 1.0, np.where(fast < slow, -1.0, 0.0))
    ma_state = np.where(up, 1.0, np.where(dn, -1.0, 0.0))
    trv = ta.tr(h, l, c, False)
    return {
        "ema_slow": slow, "ema_fast": fast,
        "trend": trend, "ma_state": ma_state,
        "pullback_up": pb_up, "pullback_dn": pb_dn,
        "entry_up": en_up, "entry_dn": en_dn,
        "letter_b_level": np.where(en_up, l - trv, np.nan),
        "letter_s_level": np.where(en_dn, h + trv, np.nan),
    }
