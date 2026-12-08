# -*- coding: utf-8 -*-
"""The exit frames of the lead's run log D-145 (round four, part E6): in ONE place, each with a stable id, a plain-words text and the exit block it produces.

45 frames = 9 + 36
  stops S      F15 (fixed, 1.5 x ATR(14)), F30 (fixed, 3.0 x ATR(14)), BE (break-even: first stop 1.5 x ATR(14); once a bar has reached fill +/- 1.0 R the stop is the fill price from the next bar on)
  ways out     OPP (opposite signal), T2 (opposite signal or target 2 R), T3 (opposite signal or target 3 R)        -> 9 frames  <S>_<WAY>
  trailing     TR_<indicator> for the nine indicators whose roles.py zone type is ``trailing_band``, x {OPP, T2, T3, ONLY}   -> 36 frames  TR_<indicator>_<WAY>
               (first stop 1.5 x ATR(14); then the indicator's line trails it, E3; ONLY = the trade ends by that stop alone)
plus four structure frames (Part S, round five; NOT among the 45, their own set ``struct``): XS5_OPP, XS5_ONLY, XS50_OPP, XS50_ONLY = fixed stop 1.5 x ATR(14) plus the structure exit of
structure.py with L = 5 / 50 candles, with (OPP) or without (ONLY) the opposite signal; ONLY drops opposite signals, own exit marks and state exits as the ONLY frames above.
plus frame OWN (not one of the 45): signal units of an indicator with its own stop / target levels (the list maker writes it as before, round three D3).
F15_OPP is the standard frame of every list so far: applying it changes nothing in a unit.

R of a trade = the first stop distance (1.5 x ATR(14) or 3.0 x ATR(14) of the signal bar); a target of r R is fill +/- r x R.

Roles under the frames (the lead's values, E8): direction unit with OPP / T2 / T3 keeps its state exit; with ONLY it has NO state exit and ignores opposite flips. A signal unit with an own exit mark keeps it
under OPP / T2 / T3 and drops it under ONLY. In a pair unit (level pairs) the opposite mark of B is B's "opposite signal": kept under OPP / T2 / T3, dropped under ONLY.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

BASE_ID = "F15_OPP"
OWN_ID = "OWN"
WAYS = ("OPP", "T2", "T3", "ONLY")
STOPS = {"F15": {"mode": "atr", "atr_len": 14, "mult": 1.5}, "F30": {"mode": "atr", "atr_len": 14, "mult": 3.0}, "BE": {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": 1.0}}
STOP_TEXT = {"F15": "fixed stop 1.5 x ATR(14)", "F30": "fixed stop 3.0 x ATR(14)", "BE": "break-even stop (first stop 1.5 x ATR(14); from the bar after a bar has reached 1.0 R in profit the stop is the entry price)"}
WAY_TEXT = {"OPP": "the opposite signal closes (and reverses) the trade", "T2": "the opposite signal or a target of 2 R closes it", "T3": "the opposite signal or a target of 3 R closes it",
            "ONLY": "the trade ends by the trailing stop alone (opposite signals are ignored)"}
TARGET = {"OPP": {"mode": "none"}, "T2": {"mode": "r_multiple", "r": 2.0}, "T3": {"mode": "r_multiple", "r": 3.0}, "ONLY": {"mode": "none"}}
TRAILING = ("supertrend", "chandelier", "ut_bot", "pivot_st", "ott", "ai_neural_trend", "alphatrend", "ml_adaptive_st", "ai_st_knn")
# line keys that differ from "the two zone keys of roles.py (one key twice)": alphatrend uses its main line; ai_st_knn a line that exists on every bar (st_line) (E6, the lead's instruction)
LINE_OVERRIDES = {"alphatrend": ("alphatrend", "alphatrend"), "ai_st_knn": ("st_line", "st_line")}
INIT = {"atr_len": 14, "mult": 1.5}


@dataclass(frozen=True)
class Frame:
    id: str
    text: str
    stop: str                  # F15 | F30 | BE | TR
    way: str                   # OPP | T2 | T3 | ONLY
    band: str = ""             # the indicator whose line trails the stop (TR_ frames)
    swing: int = 0             # XS frames: the structure exit's swing length L (candles each side)

    @property
    def target(self) -> dict:
        return dict(TARGET[self.way])

    @property
    def only(self) -> bool:
        return self.way == "ONLY"


def line_keys(roles_mod=None) -> dict:
    """{indicator: (long key, short key)} of the nine trailing lines: the zone entry of type trailing_band of roles.py (two keys: long = first, short = second; one key: the same twice), with LINE_OVERRIDES."""
    if roles_mod is None:
        from research.p3_videoset_d import roles as roles_mod
    out = {}
    for short in TRAILING:
        zs = [z for z in roles_mod.ROLES[short]["zone"] if z["type"] == "trailing_band"]
        if len(zs) != 1:
            raise ValueError("%s: roles.py has %d zone entries of type trailing_band (the frames expect one)" % (short, len(zs)))
        ks = list(zs[0]["keys"])
        out[short] = LINE_OVERRIDES.get(short) or ((ks[0], ks[1]) if len(ks) >= 2 else (ks[0], ks[0]))
    # a zone entry of type trailing_band in an indicator that is not in TRAILING means roles.py changed: stop instead of passing silently
    extra = sorted(s for s, e in roles_mod.ROLES.items() if s not in TRAILING and any(z["type"] == "trailing_band" for z in e["zone"]))
    if extra:
        raise ValueError("roles.py lists trailing_band zones for %s; the 45 frames of D-145 name nine indicators" % extra)
    return out


def _build() -> dict:
    fr = {}
    for s in ("F15", "F30", "BE"):
        for w in ("OPP", "T2", "T3"):
            fr["%s_%s" % (s, w)] = Frame("%s_%s" % (s, w), "%s; %s" % (STOP_TEXT[s], WAY_TEXT[w]), s, w)
    for ind in TRAILING:
        for w in WAYS:
            fid = "TR_%s_%s" % (ind, w)
            fr[fid] = Frame(fid, "first stop 1.5 x ATR(14), then trailed by the line of %s; %s" % (ind, WAY_TEXT[w]), "TR", w, ind)
    return fr


FRAMES = _build()
assert len(FRAMES) == 45
STRUCT_IDS = ("XS5_OPP", "XS5_ONLY", "XS50_OPP", "XS50_ONLY")
STRUCT_WAY_TEXT = {"OPP": "the opposite signal also closes (and reverses) the trade", "ONLY": "opposite signals are ignored: the trade ends by the stop or the structure exit"}
STRUCT_FRAMES = {"XS%d_%s" % (L, w): Frame("XS%d_%s" % (L, w), "fixed stop 1.5 x ATR(14); structure exit (the close breaks the last confirmed swing of %d candles each side); %s" % (L, STRUCT_WAY_TEXT[w]), "F15", w, "", L)
                 for L in (5, 50) for w in ("OPP", "ONLY")}
assert tuple(STRUCT_FRAMES) == STRUCT_IDS
ALL_FRAMES = {**FRAMES, **STRUCT_FRAMES}
FRAME_IDS = tuple(FRAMES)
REST_IDS = tuple(f for f in FRAME_IDS if f != BASE_ID)
SETS = ("base", "rest", "all", "struct")      # struct = the four structure frames (Part S) only; base / rest / all are the 45 of D-145 as before


def frame_ids_for(frames: str, is_own_frame_spec: bool) -> list:
    """Frame ids of one spec for ``--frames``: base = F15_OPP (OWN for an OWN-frame spec), rest = the other 44 (nothing for an OWN-frame spec), all = both."""
    if frames not in SETS:
        raise ValueError("frames %r unknown (known: %s)" % (frames, ", ".join(SETS)))
    if frames == "struct":
        return [] if is_own_frame_spec else list(STRUCT_IDS)
    if is_own_frame_spec:
        return [OWN_ID] if frames in ("base", "all") else []
    return {"base": [BASE_ID], "rest": list(REST_IDS), "all": [BASE_ID] + list(REST_IDS)}[frames]


def apply_frame(d: dict, frame_id: str, *, band_warmup=None, lines: dict = None) -> dict:
    """The unit dict (as written by make_level.unit_dict / pair_unit_dict) in frame ``frame_id``. F15_OPP and OWN return it unchanged. band_warmup(indicator) -> warm-up bars of the trailing line's
    component (TR frames); lines = line_keys()."""
    if frame_id in (BASE_ID, OWN_ID):
        return d
    f = ALL_FRAMES[frame_id]
    d = json.loads(json.dumps(d))
    ex = d.setdefault("exit", {})
    if f.stop == "TR":
        lk, sk = (lines or line_keys())[f.band]
        w = band_warmup(f.band)
        names = {c["name"] for c in d["components"]}
        nm = "t"
        if nm in names:
            raise ValueError("component name %r taken" % nm)
        d["components"] = list(d["components"]) + [{"name": nm, "indicator": f.band, "role": "own_stop", "keys": list(dict.fromkeys([lk, sk])), "params": {}, "tf": None, "warmup": int(w)}]
        ex["stop"] = {"mode": "trail_band", "comp": nm, "long_key": lk, "short_key": sk, "init": dict(INIT)}
    else:
        ex["stop"] = dict(STOPS[f.stop])
    ex["target"] = f.target
    if f.swing:
        ex["structure"] = {"L": int(f.swing)}
    if f.only:
        ex["opposite_exits"] = False
        ex["own_exits"] = []
        ex["state_exits"] = []
    return d
