# -*- coding: utf-8 -*-
"""Definition space of section 3h. H1: rule C1-C4 x filter none / trend x exit E1 / E3 = 16 per cell and timeframe. H2: rule K1-K3 (filter none,
exit E1) = 3 per cell and timeframe. A definition x cell is one count toward N."""
from __future__ import annotations

H1_RULES = ("C1", "C2", "C3", "C4")
H1_FILTERS = ("none", "trend")
H1_EXITS = ("E1", "E3")
H2_RULES = ("K1", "K2", "K3")
ASSET_CLASSES = ["commodity", "crypto", "etf_us", "fx_cross", "fx_exotic", "fx_major_minor", "index", "share_au", "share_de",
                 "share_europe_other", "share_uk", "share_us"]
RULE_TEXT = {
    "C1": "traded when agree >= 2 (other setup families with a same-direction signal at the signal bar or in the 3 bars before)",
    "C2": "traded when agree >= 3",
    "C3": "traded when levels >= 2 (level classes of s3d within 0.25 A of the entry price on the protective side or at it)",
    "C4": "traded when agree >= 2 and levels >= 2",
    "K1": "traded when the context-model prediction is above the 90th percentile of the predictions on the last third of part A",
    "K2": "traded when the context-model prediction is above the 75th percentile of the predictions on the last third of part A",
    "K3": "traded when the context-model prediction is above 0"}
FILTER_TEXT = {"none": "no filter", "trend": "higher-timeframe trend"}
EXIT_TEXT = {"E1": "target 2 R, at most 64 bars", "E3": "swing trail 0.25 A, at most 256 bars"}
NAMES = {"C1": "Agreement >= 2", "C2": "Agreement >= 3", "C3": "Levels >= 2", "C4": "Agreement >= 2 and levels >= 2",
         "K1": "Context model top 10%", "K2": "Context model top 25%", "K3": "Context model above 0"}
COMMON_TEXT = ("stage 3h combinations (programme v1.10 s3h) | base signals S1-S13 and I1-I16 | D-034 unit loading, D-035 spread test, effective spread "
               "+ published commission, no financing | structural stop floor 0.5 A, skip beyond 4 A | one position per instrument across all "
               "setups (first signal wins, same bar lower setup number) | cm-mt5-0.1")


def h1_definitions() -> list:
    return [(r, f, e) for r in H1_RULES for f in H1_FILTERS for e in H1_EXITS]


def h2_definitions() -> list:
    return [(r, "none", "E1") for r in H2_RULES]


def variant_id(rule, filt, exit_, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s:%s" % (rule, filt, exit_, tf, track, group)


# ---- v1.11 variants H1b / H2b: reduced base (I9, I10, I13 removed from the base signals and from the agree count)
REMOVED_B = ("I9", "I10", "I13")
H1B_RULES = ("C1b", "C2b", "C3b", "C4b")
H2B_RULES = ("K1b", "K2b", "K3b")
for _r in ("C1", "C2", "C3", "C4", "K1", "K2", "K3"):
    RULE_TEXT[_r + "b"] = RULE_TEXT[_r] + " (reduced base: I9, I10 and I13 removed from the base signals and from the agree count)"
    NAMES[_r + "b"] = NAMES[_r] + ", reduced base"


def h1_defs_of(variant: str) -> list:
    rules = H1B_RULES if variant == "b" else H1_RULES
    return [(r, f, e) for r in rules for f in H1_FILTERS for e in H1_EXITS]


def h2_defs_of(variant: str) -> list:
    return [(r + ("b" if variant == "b" else ""), "none", "E1") for r in H2_RULES]
