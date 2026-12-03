# -*- coding: utf-8 -*-
"""Definitions of s3o (programme v1.19 / v1.20). Every definition x universe is one counted variant."""
from __future__ import annotations

STOPS = ("H5", "H0")
KS = (21, 63, 252)
L1_UNIV = ("fx_major_minor", "fx_cross", "index", "commodity", "all_long")
L4_UNIV = ("share_us_long", "share_us_recent")
L4_WINDOWS = ((5, 5), (1, 1))
L4_COND = ("always", "vol")
L5_UNIV = ("fx_major_minor", "fx_cross", "index", "commodity", "share_us_long", "share_us_recent")
L3_PRED = ("P1", "P2")


def definitions(effect: str) -> list:
    out = []
    if effect == "L1":
        for u in L1_UNIV:
            for k in KS:
                for s in STOPS:
                    out.append({"id": "L1-%s-k%d-%s" % (u, k, s), "effect": "L1", "universe": u, "universe_effect": "L1", "k": k, "stop": s})
    elif effect == "L2":
        for k in KS:
            for s in STOPS:
                out.append({"id": "L2-fx_usd_pairs-k%d-%s" % (k, s), "effect": "L2", "universe": "fx_usd_pairs", "universe_effect": "L2", "k": k, "stop": s})
    elif effect == "L4":
        for u in L4_UNIV:
            for f, h in L4_WINDOWS:
                for c in L4_COND:
                    for s in STOPS:
                        out.append({"id": "L4-%s-f%dh%d-%s-%s" % (u, f, h, c, s), "effect": "L4", "universe": u, "universe_effect": "L4", "formation": f, "hold": h,
                                    "cond": c, "stop": s})
    elif effect == "L5":
        for u in L5_UNIV:
            for s in ("S4", "S0"):
                out.append({"id": "L5-%s-%s" % (u, s), "effect": "L5", "universe": u, "universe_effect": "L5", "stop": s})
    elif effect == "L3":
        for p in L3_PRED:
            for s in ("H2", "H0"):
                out.append({"id": "L3-index_m15-%s-%s" % (p, s), "effect": "L3", "universe": "index_m15", "universe_effect": "L3", "pred": p, "stop": s})
    else:
        raise KeyError(effect)
    return out


def rules_text(d: dict) -> str:
    e = d["effect"]
    base = "S3o portfolio effect (programme v1.19/v1.20) | %s | universe %s | " % (e, d["universe"])
    if e == "L1":
        t = "time-series momentum: first bar of each month, direction = sign of the return over %d bars, held for the month" % d["k"]
    elif e == "L2":
        t = "currency cross-section: monthly, top and bottom floor(N/3) of foreign currencies against USD by the return over %d bars" % d["k"]
    elif e == "L4":
        t = ("short-term reversal in shares: formation %d bars, hold %d bar(s), bottom decile bought, top decile sold, N < 20 no trade, condition %s" %
             (d["formation"], d["hold"], d["cond"]))
    elif e == "L5":
        t = "pairs: formation 250 bars, trading 125 bars, 20 pairs (5 below 30 instruments), open at 2 formation sd, close at zero or period end"
    else:
        t = "intraday momentum in indices (M15), predictor %s" % d["pred"]
    return base + t + " | stop " + d["stop"] + " | sizing 5 Ad loses min(0.5%, 4%/N) | event simulator 10,000 USD 1:30 | D-046 D-051 | cm-mt5-0.1"
