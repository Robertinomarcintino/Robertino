# -*- coding: utf-8 -*-
"""Fixed definitions of programme v1.9 s3g (position structures). Nothing here is tuned after results.

Q1: 3 triggers x 2 d x 2 runner rules = 12 per H1 cell.  Q2: 3 bases x (2 add steps + 2 no-add comparisons) = 12 per cell and
timeframe (H1, H4, D1).  Q3: 4 origins x 2 ladders x 4 exits = 32 per H1 cell.
"""
from __future__ import annotations

from . import strategies as S

PARTS = {"Q1": ("H1",), "Q2": ("H1", "H4", "D1"), "Q3": ("H1",), "Q3c": ("H1",)}

Q1_TEXT = {
    "TA": "trigger TA: the 09:00 server-time bar opens", "TB": "trigger TB: the 16:00 server-time bar opens",
    "TC": "trigger TC: the range of the last 12 bars is at most 1.5 A and the last TC trigger is at least 13 bars back",
}
Q1_RUN = {"R1": "runner R1: trail 2 A behind the highest close (lowest close for the short), at most 64 bars",
          "R2": "runner R2: stop to entry, target 4 d, at most 64 bars"}
Q2_BASE = {"B1": "base B1 = I9 Turtle 20 (stop entry at the 20-bar high/low, trail 10 bars)",
           "B2": "base B2 = I10 Turtle 55 (stop entry at the 55-bar high/low, trail 20 bars)",
           "B3": "base B3 = S13 trend pullback, no filter (trail 10 bars)"}
Q3_ORIG = {"O1": "origin O1 EMA200 of H1", "O2": "origin O2 week VWAP", "O3": "origin O3 5-day volume node",
           "O4": "origin O4 SMA20 of server days"}
Q3_EXIT = {"X0a": "X0a no stop, X1 sizing", "X0b": "X0b = X0a with 5x units",
           "X1": "X1 stop 2 Ad beyond the last rung, 0.5% for the full ladder",
           "X2": "X2 = X1 plus a time close at 240 bars",
           "X1c": "X1c: at the first fill the whole ladder is frozen (remaining rungs stay at the prices of the first-fill bar's origin and Ad), stop 2 Ad beyond the last rung, full ladder stopped loses 0.5%, target follows the origin each bar",
           "X2c": "X2c = X1c plus a time close at 240 bars"}


def _fmt(x):
    return ("%g" % x)


def definitions(part: str) -> list:
    """List of dicts: id (without cell), structure, key (trigger / base / origin), rest (the remaining parameters), text, make(ua)."""
    out = []
    if part == "Q1":
        for trig in S.Q1_TRIGGERS:
            for d in S.Q1_D:
                for run in S.Q1_RUNNERS:
                    out.append({"id": "Q1-%s-d%s-%s" % (trig, _fmt(d), run), "structure": "Q1", "key": trig,
                                "rest": "d=%sA %s" % (_fmt(d), run),
                                "text": "Q1 two-sided entry | %s | d=%s A | %s | each leg risks 0.25%% | 24 bars without a stop: both legs closed at the next open"
                                        % (Q1_TEXT[trig], _fmt(d), Q1_RUN[run]),
                                "make": (lambda ua, t=trig, d=d, r=run: S.Q1(ua, t, d, r))})
    elif part == "Q2":
        for base in S.Q2_BASES:
            for g in (0.5, 1.0):
                out.append({"id": "Q2-%s-g%s" % (base, _fmt(g)), "structure": "Q2", "key": base, "rest": "adds g=%sA, 4 units, 0.125%%/unit" % _fmt(g),
                            "text": "Q2 adding to winners | %s | add every %s A, up to 4 units, all stops to 2 A below the newest fill | each unit risks 0.125%% | exit by the channel trail"
                                    % (Q2_BASE[base], _fmt(g)),
                            "make": (lambda ua, b=base, g=g: S.Q2(ua, b, g, 0.00125))})
            for fr in (0.00125, 0.005):
                out.append({"id": "Q2-%s-noadd%s" % (base, ("0.125" if fr < 0.002 else "0.5")), "structure": "Q2", "key": base,
                            "rest": "no adds, %s%% risk" % ("0.125" if fr < 0.002 else "0.5"),
                            "text": "Q2 comparison without adds | %s | one unit at %s%% risk | exit by the channel trail" % (Q2_BASE[base], "0.125" if fr < 0.002 else "0.5"),
                            "make": (lambda ua, b=base, f=fr: S.Q2(ua, b, None, f))})
    elif part == "Q3":
        for o in ("O1", "O2", "O3", "O4"):
            for lad in ("La", "Lb"):
                for ex in S.Q3_EXITS:
                    out.append({"id": "Q3-%s-%s-%s" % (o, lad, ex), "structure": "Q3", "key": o, "rest": "%s %s" % (lad, ex),
                                "text": "Q3 scaling into stretched prices | %s | ladder %s = %s x Ad as limits below (above for shorts) the origin, recomputed every bar | exit at the origin | %s | max 8 open episodes"
                                        % (Q3_ORIG[o], lad, "/".join(_fmt(k) for k in S.Q3_LADDERS[lad]), Q3_EXIT[ex]),
                                "make": (lambda ua, o=o, l=lad, e=ex: S.Q3(ua, o, l, e))})
    elif part == "Q3c":
        for o in ("O1", "O2", "O3", "O4"):
            for lad in ("La", "Lb"):
                for ex in S.Q3C_EXITS:
                    out.append({"id": "Q3-%s-%s-%s" % (o, lad, ex), "structure": "Q3c", "key": o, "rest": "%s %s" % (lad, ex),
                                "text": "Q3 corrected ladder stop (s3l) | %s | ladder %s = %s x Ad as limits below (above for shorts) the origin, recomputed every bar until the first fill | exit at the origin | %s | max 8 open episodes"
                                        % (Q3_ORIG[o], lad, "/".join(_fmt(k) for k in S.Q3_LADDERS[lad]), Q3_EXIT[ex]),
                                "make": (lambda ua, o=o, l=lad, e=ex: S.Q3(ua, o, l, e))})
    else:
        raise ValueError(part)
    assert len({d["id"] for d in out}) == len(out)
    return out
