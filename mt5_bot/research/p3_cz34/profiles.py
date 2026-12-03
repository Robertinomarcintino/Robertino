# -*- coding: utf-8 -*-
"""Market profile of the CZ-3.4 port (programme v1.27 s3u): zone half-width, EMA band half-width and stop buffer multipliers per instrument.

Rule written before the first run (decision c1): the script's own name test first, in the script's order, on the upper-case symbol name
(substring tests); an instrument that no name test selects takes the profile of its asset class (forex group -> forex; index group -> indices;
crypto group -> crypto; commodity group: crude, Brent, natural gas -> energy; cocoa, coffee -> softs; XAU / XAG -> gold and silver; every other
commodity, every share and fund -> the default row 0.25 / 0.28 / 0.58). The script's description tests (COCOA, COFFEE in the description) cannot be
applied: the export carries no description; cocoa and coffee come through the asset-class step by name."""
from __future__ import annotations

PROFILES = {
    "gold_silver": (0.25, 0.28, 0.60),
    "softs": (0.28, 0.32, 0.72),
    "energy": (0.26, 0.30, 0.65),
    "indices": (0.28, 0.30, 0.62),
    "crypto": (0.30, 0.35, 0.78),
    "forex": (0.22, 0.25, 0.48),
    "default": (0.25, 0.28, 0.58),
}
NAME_TESTS = [          # the script's order: first match wins
    ("gold_silver", ("XAU", "GOLD", "XAG", "GC1")),
    ("softs", ("CC1", "COCOA", "KC1")),
    ("energy", ("OIL", "CL1", "WTI", "UKOIL", "NG1")),
    ("indices", ("NAS", "US100", "NQ", "SPX", "US500", "US30", "DAX", "JAPAN", "NI225", "JP225")),
    ("crypto", ("BTC", "ETH", "SOL")),
]
FOREX_GROUPS = {"fx_major_minor", "fx_cross", "fx_exotic"}
CLASS_NAMES = {          # asset-class step, by name inside the commodity group
    "SPOTCRUDE": "energy", "SPOTBRENT": "energy", "NATGAS": "energy", "COCOA": "softs", "COFFEE": "softs",
}


def profile_of(symbol: str, group: str) -> tuple:
    """(profile name, how) with how in {'name test', 'asset class', 'default'}."""
    s = symbol.upper()
    for name, keys in NAME_TESTS:
        if any(k in s for k in keys):
            return name, "name test"
    if group in FOREX_GROUPS:
        return "forex", "asset class"
    if group == "index":
        return "indices", "asset class"
    if group == "crypto":
        return "crypto", "asset class"
    if group == "commodity" and s in CLASS_NAMES:
        return CLASS_NAMES[s], "asset class"
    return "default", "default"


def multipliers(name: str) -> tuple:
    return PROFILES[name]
