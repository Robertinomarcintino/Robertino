# -*- coding: utf-8 -*-
"""Weekday filter on signal bars. Weekday = day of the week of the SERVER date on which the signal bar opens (bar times are server time,
epoch seconds): 0 Monday .. 4 Friday; 5 Saturday and 6 Sunday belong to no weekday definition. The filter is a row mask on the signal table
of research.p3_setups (after the definition's own trend / session filter, before the one-position rule of the simulator); nothing of
research/p3_setups is changed."""
from __future__ import annotations

import numpy as np
import pandas as pd

WD = ("MON", "TUE", "WED", "THU", "FRI")
WD_ALL = WD + ("SAT", "SUN")


def weekday_of_epoch(t) -> np.ndarray:
    """0 = Monday .. 6 = Sunday of the server date of epoch seconds t (1970-01-01 was a Thursday)."""
    return (((np.asarray(t, np.int64)) // 86400) + 3) % 7


def signal_weekday(t, sig: pd.DataFrame) -> np.ndarray:
    """Weekday (0..6) of the bar on which each signal row's signal bar (i_sig) opens."""
    return weekday_of_epoch(np.asarray(t, np.int64)[sig["i_sig"].to_numpy(np.int64)])


def partition(t, sig: pd.DataFrame) -> dict:
    """Row positions of the signal table by weekday: {0..4: positions, 'weekend': positions (Saturday and Sunday)}."""
    wk = signal_weekday(t, sig)
    out = {w: np.nonzero(wk == w)[0] for w in range(5)}
    out["weekend"] = np.nonzero(wk >= 5)[0]
    return out


def filter_weekday(t, sig: pd.DataFrame, w: int) -> pd.DataFrame:
    """The signal rows whose signal bar opens on weekday w (0..4), order kept."""
    if w not in range(5):
        raise ValueError("weekday must be 0..4 (Monday to Friday)")
    return sig.iloc[np.nonzero(signal_weekday(t, sig) == w)[0]]


def weekday_setup(setup: str, w: int) -> str:
    return "%s@%s" % (setup, WD[w])


def split_setup(setup: str):
    """'S1@MON' -> ('S1', 0); 'S1' -> ('S1', None)."""
    if "@" not in setup:
        return setup, None
    b, d = setup.split("@")
    return b, WD.index(d)


def weekday_defs(base_defs: list) -> list:
    """[(setup, filter, exit)] of the base definitions -> five weekday definitions each (grouped by base definition, Monday to Friday)."""
    return [(weekday_setup(s, w), f, e) for (s, f, e) in base_defs for w in range(5)]
