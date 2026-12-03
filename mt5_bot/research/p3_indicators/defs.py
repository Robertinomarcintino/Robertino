# -*- coding: utf-8 -*-
"""Definition space of stage 3f: (family, filter, exit) per timeframe. A definition x cell is one count toward N."""
from __future__ import annotations

from research.p3_setups.sim.core import filters_for  # noqa: F401

from . import signals as S

SETUP_NAMES = S.NAMES
FILTER_TEXT = {"none": "no filter", "trend": "higher-timeframe trend", "trend_session": "trend and 09:00-18:59 server time"}
EXIT_TEXT = {"E1": "target 2 R, at most 64 bars", "E2": "target 3 R, break-even stop after a 1 R close, at most 64 bars",
             "E3": "swing trail 0.25 A, at most 256 bars", "EN": "natural target, at most 32 bars",
             "EM": "measured-move target, at most 64 bars", "EC": "channel trail (lowest low / highest high of the previous k bars), at most 256 bars"}
COMMON_TEXT = ("stage 3f indicators and patterns (programme v1.9 s3f) | D-034 unit loading, D-035 spread test, effective spread + published commission, "
               "no financing | structural stop floor 0.5 A, skip beyond 4 A | cm-mt5-0.1")
FAMILY_TEXT = {
    "I1": "RSI(14) closes above 30 after a close below 30 in the previous 10 bars; next open; stop lowest low of 10 bars - 0.25 A",
    "I2": "RSI divergence of consecutive swing lows 5-40 bars apart, second lower by 0.1 A, RSI +3, first RSI < 35; next open; stop swing low - 0.25 A",
    "I3": "close above SMA200 and RSI(2) < 10; next open; stop bar low - 1 A; EN target SMA5",
    "I4": "MACD crosses above signal while both below zero; next open; stop lowest low of 10 bars - 0.25 A",
    "I5": "MACD above zero after 10 closes below; next open; stop lowest low of 10 bars - 0.25 A",
    "I6": "MACD histogram divergence of consecutive swing lows 5-40 bars apart; next open; stop swing low - 0.25 A",
    "I7": "close below lower Bollinger band then first close back above within 5 bars; next open; stop lowest low since - 0.25 A; EN target SMA20",
    "I8": "Bollinger squeeze (120-bar lowest width/SMA20 within previous 5 bars) and close above upper band; next open; stop SMA20 - 0.25 A",
    "I9": "Turtle 20: buy stop each bar at 20-bar high while flat; stop 2 A; EC trail 10 bars",
    "I10": "Turtle 55: buy stop each bar at 55-bar high while flat; stop 2 A; EC trail 20 bars",
    "I11": "engulfing, body >= 0.75 A, lowest low of 10 bars; next open; stop low - 0.25 A",
    "I12": "pin bar, range >= 1 A, lower wick >= 2/3, lowest low of 10 bars; next open; stop low - 0.25 A",
    "I13": "inside bar, mother range >= 1 A; OCO stops at mother high / low for 3 bars; stop opposite end",
    "I14": "double bottom, 10-60 bars apart within 0.25 A, neckline >= 2 A; first close above neckline within 20 bars; next open; EM target",
    "I15": "inverse head and shoulders; first close above neckline within 20 bars; next open; EM target",
    "I16": "flag: 8-bar pole >= 4 A, 4-15 bar flag <= 40% of pole above its midpoint; first close above flag high; next open"}


def exits_of(setup: str) -> tuple:
    if setup in S.EC_K:
        return ("EC", "E3")
    if setup in S.NATURAL_EN:
        return ("E1", "E2", "E3", "EN")
    if setup in S.NATURAL_EM:
        return ("E1", "E2", "E3", "EM")
    return ("E1", "E2", "E3")


def definitions(setups, tf: str) -> list:
    return [(s, f, e) for s in setups for f in filters_for(tf) for e in exits_of(s)]


def variant_id(setup, filt, exit_, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s:%s" % (setup, filt, exit_, tf, track, group)
