# -*- coding: utf-8 -*-
"""Definition space of stage 3: (setup, filter, exit) per timeframe, names, constants. A definition x cell is one count toward N."""
from __future__ import annotations

from .core import filters_for

SETUP_NAMES = {
    "S1": "EMA break and retest", "S2": "Fair value gap", "S3": "Order block", "S4": "Liquidity sweep (swing)",
    "S5": "Liquidity sweep (previous day)", "S6": "Sweep then fair value gap", "S7": "VWAP reversion (H1)",
    "S8": "VWAP trend pullback (H1)", "S9": "Exhaustion", "S10": "Session gap fill (H1)", "S11": "Support bounce",
    "S12": "Resistance break and retest", "S13": "Trend pullback",
    "T1": "toy market signals", "T2": "toy limit signals", "T3": "toy market signals with a natural target", "T4": "toy planted edge (uses the future; tests only)",
}
NATURAL_SETUPS = ("S7", "S10", "T3")          # setups whose signals carry a natural target (extra exit EN)
FILTER_TEXT = {"none": "no filter", "trend": "higher-timeframe trend", "trend_session": "trend and 09:00-18:59 server time"}
EXIT_TEXT = {"E1": "target 2 R, at most 64 bars", "E2": "target 3 R, break-even stop after a 1 R close, at most 64 bars",
             "E3": "swing trail 0.25 A, at most 256 bars", "EN": "natural target, at most 32 bars"}
COMMON_TEXT = ("stage 3 setups (programme v1.6 s3c) | D-034 unit loading, D-035 spread test, effective spread + published commission, "
               "no financing | structural stop floor 0.5 A, skip beyond 4 A | cm-mt5-0.1")


def exits_of(setup: str) -> tuple:
    return ("E1", "E2", "E3", "EN") if setup in NATURAL_SETUPS else ("E1", "E2", "E3")


def definitions(setups, tf: str) -> list:
    """[(setup, filter, exit)] in a fixed order; the index is the definition id inside one timeframe."""
    return [(s, f, e) for s in setups for f in filters_for(tf) for e in exits_of(s)]


def variant_id(setup, filt, exit_, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s:%s" % (setup, filt, exit_, tf, track, group)
