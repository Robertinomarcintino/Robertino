# -*- coding: utf-8 -*-
"""The list maker of the exact-indicator track (round three, part D): writes the unit list of a LEVEL and a readable companion text.

    python -m research.p3_exact.make_level --level alone --group A|B --addendum-id ID --out DIR

writes DIR/units_<ID>.json (schema of units.py, ``addendum`` = ID, ``n_units`` set), prints its SHA-256 and writes DIR/units_<ID>.md. Deterministic: two calls give the same bytes. It reads the universe, the
affordability flags, the list of bars files and research/p3_videoset_d/roles.py AT RUN TIME (no number of roles.py is copied here); the only market data it touches are the discovery bars of
``harness.REAL_PAIRS`` through ``harness.real_bars``, for the equality of event marks of D7 (marks only: no trade, no result). It freezes nothing and opens no marker: the lead reads the text and freezes.

LEVEL "alone" (owner's design, run log D-130 step 4; LEAD'S values D-134 (d), D-139; the owner's entry definition C10): each indicator alone in every role.
  signal     one unit per ``signal`` entry of roles.py: buy mark = long, sell mark = short. EMPTY_AT_DEFAULTS entries are not listed. A long-only entry is a long-only unit; an own exit mark of the
             indicator (roles ``own_exit``) is its exit.
  direction  one unit per ``direction`` entry: ``flip`` entry on the state key and a ``state_exits`` entry on the same key (C8).
  zone       only through events the indicator itself marks at the zone: sr_logreg three units (support retest = long, support break = short, resistance retest = short, resistance break = long; unit 1 the four
             events, unit 2 the two retests, unit 3 the two breaks) and alphatrend one unit (candle-above-line alert = long, candle-below-line alert = short; the lead's reading).
  exit       default frame (opposite event closes and reverses, stop 1.5 x ATR(14), no target, no bar limit); signal units of an indicator that lists own levels use them (own trailing stop for a trailing line,
             own fixed stop and target for setup levels), the first listed key for each side. Direction and zone units always use the default frame.
  fill       every unit fills at the close of the signal bar (``fill_at`` signal_close, the owner's definition).
  bar sizes  the entry of roles.py ``bar_sizes``: ml_nn_engine daily only; ict_turtle its published range on M15 and two range variants per larger bar size.
  warm-up    ``roles.test_warmup(short, params, tf_minutes)`` for every component (the figure is printed in the text); the function must exist.
  settings   ``--settings grid`` (level alone only, EDGE-2, library/exact/EDGE2-SETTINGS.md): every grid indicator with its L x M variants; L = 1, M = 1 is today's unit (same id); writes settings_<ID>.csv
             (unit_id, default_unit_id, indicator, L, M, params_changed, rounded_note; dropped duplicates at the end). ``default`` (the default) leaves every list byte for byte as before.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import sys
from fractions import Fraction
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from . import units as U  # noqa: E402

LEVELS = ("alone", "pairs")
SETTINGS = ("default", "grid")
from . import frames as FR  # noqa: E402
SIDES = ("both", "long", "short")
GROUP_A = ("fx_major_minor", "fx_cross", "index", "commodity", "crypto")
EXCLUDED_GROUPS = ("duplicate_contract",)
BAR_SIZES = ("M15", "H1", "H4", "D1")
HTF_OF = {"M15": "H1", "H1": "H4", "H4": "D1"}            # Part M (the lead's values): the direction filter A of a pair is computed on the next larger bar size; D1 has none
TF_MINUTES = {"M15": 15, "H1": 60, "H4": 240, "D1": 1440}
# D4: ict_turtle range (its ``higher_tf_minutes``) per chart bar size; None = the published range (the rebuild's default)
TURTLE_RANGES = {"M15": (None,), "H1": (240, 1440), "H4": (1440, 10080), "D1": (10080, 43200)}
WINDOW_FROM_INDICATORS = ("ict_turtle", "ict_unicorn")
WINDOW_FROM_VALUE = "first_ready"
DAILY_ONLY = ("ml_nn_engine",)
LONG_WORDS, SHORT_WORDS = ("long", "bull"), ("short", "bear")
# D2 zone units (the lead's reading): {indicator: [(unit label, {event name: side})]}; the event names are looked up in roles.py at run time, the mark keys come from there
ZONE_UNITS = {
    "sr_logreg": [("all four events", {"support_retest": "long", "support_break": "short", "resistance_retest": "short", "resistance_break": "long"}),
                  ("the two retests", {"support_retest": "long", "resistance_retest": "short"}),
                  ("the two breaks", {"resistance_break": "long", "support_break": "short"})],
    "alphatrend": [("candle-above / candle-below line alerts", {"candle_above_line": "long", "candle_below_line": "short"})],
}


class MakeLevelError(RuntimeError):
    """The list cannot be made as the brief says (roles.py lacks something, a rebuild lacks a setting ...): nothing is written."""


# ---------------------------------------------------------------------------------------------------------------------------------------------------- specs (chart independent)
@dataclass
class Spec:
    """One setup of the level, independent of the instrument; ``units_on`` turns it into units."""
    key: str                       # stable name: "<indicator>|<role>|<label>"
    indicator: str
    role: str                      # signal | direction | zone
    label: str
    entry: dict                    # rule node on component "a"
    keys: tuple                    # every output key of the component the unit uses
    exit: dict                     # exit rule (units.normalize_exit input)
    notes: list = field(default_factory=list)
    flags: tuple = ()
    own_levels: dict = field(default_factory=dict)

    def sides(self) -> str:
        return self.exit.get("sides", "both")


def side_of_key(name: str):
    """'long' / 'short' where the key's name says so (long, bull / short, bear), else None (one key for both sides)."""
    low = name.lower()
    if any(w in low for w in LONG_WORDS):
        return "long"
    if any(w in low for w in SHORT_WORDS):
        return "short"
    return None


def first_key_per_side(keys: list) -> tuple:
    """(long key, short key, [keys not used]) by the first listed key that fits each side (a key with no side word serves both sides)."""
    lk = next((k for k in keys if side_of_key(k) in ("long", None)), None)
    sk = next((k for k in keys if side_of_key(k) in ("short", None)), None)
    unused = [k for k in keys if k not in (lk, sk)]
    return lk, sk, unused


def _zone_types(entry: dict) -> dict:
    return {k: z["type"] for z in entry["zone"] for k in z["keys"]}


def _own_level_frame(short: str, entry: dict, questions: list, notes: list) -> tuple:
    """(exit rule fields, keys used, level description) of a signal unit of an indicator that lists own levels (D3)."""
    lev = entry["own_levels"]
    stop_keys, target_keys = list(lev.get("stop", [])), list(lev.get("target", []))
    ex, used = {}, []
    ztype = _zone_types(entry)
    if stop_keys:
        lk, sk, unused = first_key_per_side(stop_keys)
        if lk is None or sk is None:
            raise MakeLevelError("%s: own stop keys %s give no key for one side" % (short, stop_keys))
        trailing = all(ztype.get(k) == "trailing_band" for k in (lk, sk))
        ex["stop"] = {"mode": "own_trailing" if trailing else "own_fixed", "comp": "a", "long_key": lk, "short_key": sk}
        used += [lk, sk]
        notes.append("own %s stop: long %s, short %s" % ("trailing" if trailing else "fixed", lk, sk))
        if unused:
            notes.append("stop keys not used: %s" % ", ".join(unused))
    if target_keys:
        lk, sk, unused = first_key_per_side(target_keys)
        if lk is None or sk is None:
            raise MakeLevelError("%s: own target keys %s give no key for one side" % (short, target_keys))
        ex["target"] = {"mode": "own_fixed", "comp": "a", "long_key": lk, "short_key": sk}
        used += [lk, sk]
        notes.append("own fixed target: long %s, short %s" % (lk, sk))
        if unused:
            notes.append("target keys not used: %s" % ", ".join(unused))
    if lev.get("entry"):
        notes.append("own entry level(s) %s not used (the entry is at the close of the signal bar)" % ", ".join(lev["entry"]))
    return ex, used


def build_specs(roles_mod, questions: list, not_listed: list) -> list:
    """Every chart-independent setup of the level 'alone', in a fixed order (indicators sorted, then signal, direction, zone units). ``not_listed``: dicts {indicator, item, reason}."""
    specs = []
    own_frame_asked = {}
    for short in sorted(roles_mod.ROLES):
        entry = roles_mod.ROLES[short]
        sig_specs = []
        # ------------------------------------------------------------ signal units
        sig_marks = {}
        flagged = {}
        for s in entry["signal"]:
            lk, sk = s.get("long_key"), s.get("short_key")
            flag = s.get("flag")
            name = s["name"]
            if flag == "LASTING":                                             # run log D-150 (d): a mark that stays on is a state, not a new signal
                not_listed.append({"indicator": short, "item": "signal '%s' (%s / %s)" % (name, lk, sk),
                                   "reason": "mark drawn on every bar while the state holds (flag LASTING): a state, not a new signal; its first bar and its lasting state are listed as "
                                             "signal and direction units where roles.py has them (the lead's reading, run log D-150 d)"})
                continue
            if flag == "EMPTY_AT_DEFAULTS":
                not_listed.append({"indicator": short, "item": "signal '%s' (%s / %s)" % (name, lk, sk), "reason": "empty at the published settings (flag EMPTY_AT_DEFAULTS)"})
                continue
            if lk is None and sk is None:
                not_listed.append({"indicator": short, "item": "signal '%s'" % name, "reason": "no mark key in roles.py"})
                continue
            notes, ex_fields, keys = [], {}, [k for k in (lk, sk) if k]
            if flag:
                notes.append("flag %s in roles.py" % flag)
                flagged.setdefault((short, flag), []).append(name)
            if lk is None or sk is None:
                ex_fields["sides"] = "long" if sk is None else "short"
                notes.append("%s-only unit" % ex_fields["sides"])
                oe = [e for e in entry["own_exit"] if e.get("keys")]
                if oe:
                    ex_fields["own_exits"] = [{"comp": "a", "key": k, "closes": ex_fields["sides"]} for e in oe for k in e["keys"]]
                    keys += [k for e in oe for k in e["keys"]]
                    notes.append("own exit mark(s) %s closes the %s" % (", ".join(k for e in oe for k in e["keys"]), ex_fields["sides"]))
            node = {"op": "marks", "comp": "a", "long_key": lk, "short_key": sk}
            # run log D-150 (a): every signal entry is listed with the standard exit; an indicator that lists own levels gets ONE MORE unit with them (frame OWN)
            sp = Spec("%s|signal|%s" % (short, name), short, "signal", name, node, tuple(dict.fromkeys(keys)), dict(ex_fields), list(notes) + ["standard exit"], (flag,) if flag else (), {})
            sig_specs.append(sp)
            if entry["own_levels"].get("stop") or entry["own_levels"].get("target"):
                own_q = [] if own_frame_asked.get(short) else questions
                own_notes, own_ex, own_keys = list(notes), dict(ex_fields), list(keys)
                fr, used = _own_level_frame(short, entry, own_q, own_notes)
                own_frame_asked[short] = True
                own_ex.update(fr)
                own_keys += used
                sig_specs.append(Spec("%s|signal|%s|OWN" % (short, name), short, "signal", name + " [own levels]", node, tuple(dict.fromkeys(own_keys)), own_ex, own_notes + ["frame OWN"],
                                      ((flag,) if flag else ()) + ("OWN",), entry["own_levels"]))
            for k in (lk, sk):
                if k:
                    sig_marks.setdefault(k, []).append(name)
        specs += sig_specs
        # ------------------------------------------------------------ direction units
        for d in entry["direction"]:
            key = d["key"]
            ex = {"state_exits": [{"comp": "a", "key": key}]}
            notes = ["state key %s: long %s, short %s, flat %s" % (key, d.get("long"), d.get("short"), d.get("flat")), "closes when the state is not +1 (long) / not -1 (short), NaN included"]
            if d.get("long") != 1 or d.get("short") not in (-1, None):
                raise MakeLevelError("%s: direction %s has values long %r / short %r; the flip entry reads +1 / -1" % (short, key, d.get("long"), d.get("short")))
            if d.get("short") is None:
                ex["sides"] = "long"
                notes.append("long-only state")
            specs.append(Spec("%s|direction|%s" % (short, key), short, "direction", key, {"op": "flip", "comp": "a", "key": key}, (key,), ex, notes))
        # ------------------------------------------------------------ zone units
        zone_events = {}
        for z in entry["zone"]:
            for ev, mark in z["events"].items():
                zone_events[(z["name"], ev)] = (mark, z)
        listed_events = set()
        if short in ZONE_UNITS:
            by_name = {ev: (mark, zn) for (zn, ev), (mark, z) in zone_events.items()}
            for label, mapping in ZONE_UNITS[short]:
                for ev in mapping:
                    if ev not in by_name:
                        raise MakeLevelError("%s: zone event %r (D2) is not in roles.py any more" % (short, ev))
                nodes_long = {ev: by_name[ev][0] for ev, sd in mapping.items() if sd == "long"}
                nodes_short = {ev: by_name[ev][0] for ev, sd in mapping.items() if sd == "short"}
                keys = list(nodes_long.values()) + list(nodes_short.values())
                if short == "sr_logreg" and len(mapping) == 4:                        # unit 1: the union of the retest unit and the break unit
                    nd = {"op": "any", "nodes": [
                        {"op": "marks", "comp": "a", "long_key": by_name["support_retest"][0], "short_key": by_name["resistance_retest"][0]},
                        {"op": "marks", "comp": "a", "long_key": by_name["resistance_break"][0], "short_key": by_name["support_break"][0]}]}
                else:
                    ls, ss = list(nodes_long.values()), list(nodes_short.values())
                    nd = {"op": "marks", "comp": "a", "long_key": ls[0] if ls else None, "short_key": ss[0] if ss else None}
                notes = ["events: " + "; ".join("%s = %s (%s)" % (ev, sd, by_name[ev][0]) for ev, sd in mapping.items()), "the lead's reading of the zone events (run log D-134 (d))"]
                specs.append(Spec("%s|zone|%s" % (short, label), short, "zone", label, nd, tuple(dict.fromkeys(keys)), {}, notes, ("LEAD_READING",)))
                listed_events |= set(mapping)
        for (zname, ev), (mark, z) in sorted(zone_events.items()):
            if ev in listed_events:
                continue
            item = "zone '%s' event %s (%s)" % (zname, ev, mark)
            if mark in sig_marks:
                reason = "the same mark as the listed signal entry '%s' (same unit)" % "', '".join(sig_marks[mark])
            elif any(mark in e["keys"] for e in entry["own_exit"]):
                reason = "an exit mark of the indicator (%s), used as the own exit of its long-only signal unit, not an entry" % mark
            elif "born" in ev or "became" in ev:
                reason = "a level or box appearing ('born' event): neither a retest nor a bounce, and the indicator gives it no buy / sell meaning"
            elif short == "ict_turtle":
                reason = "range break: the indicator's direction plan_side covers it"
            elif ev == "price_crosses_line":
                reason = "either-direction event (no side)"
            else:
                reason = "no buy / sell meaning given by the indicator for this event"
            not_listed.append({"indicator": short, "item": item, "reason": reason})
        for z in entry["zone"]:
            if not z["events"]:
                not_listed.append({"indicator": short, "item": "zone '%s' (keys %s)" % (z["name"], ", ".join(z["keys"])), "reason": "the indicator marks no event at this zone"})
        if entry["own_exit"] and not any("own_exits" in sp.exit for sp in sig_specs):
            for e in entry["own_exit"]:
                not_listed.append({"indicator": short, "item": "own exit '%s' (%s)" % (e["name"], ", ".join(e["keys"])), "reason": "outcome of the indicator's own trade; stop / target levels carry it"})
    return specs


# ---------------------------------------------------------------------------------------------------------------------------------------------------- bar sizes and parameters
def check_rules_still_match(roles_mod, meta_defaults) -> None:
    """The bar-size rules of D4 are coded here by indicator; they are checked against roles.py's own entries so that a change there stops the tool instead of passing silently."""
    for short, e in roles_mod.ROLES.items():
        allowed = e["bar_sizes"]["allowed"]
        if short in DAILY_ONLY:
            if "daily" not in allowed:
                raise MakeLevelError("%s: roles.py bar_sizes now says %r; the rule 'daily only' (D4) must be read again" % (short, allowed))
        elif short == "ict_turtle":
            if "below" not in allowed:
                raise MakeLevelError("ict_turtle: roles.py bar_sizes now says %r; the range variants (D4) must be read again" % allowed)
        elif allowed != "any":
            raise MakeLevelError("%s: roles.py bar_sizes says %r; this tool knows only 'any', ml_nn_engine daily and ict_turtle (D4)" % (short, allowed))
    for short in WINDOW_FROM_INDICATORS:
        if "window_from" not in meta_defaults(short):
            raise MakeLevelError("the %s rebuild does not accept the setting window_from yet (the lead's test setting for the first-ready window); the list is not made" % short)
    if "higher_tf_minutes" not in meta_defaults("ict_turtle"):
        raise MakeLevelError("the ict_turtle rebuild has no parameter higher_tf_minutes (D4: range variants)")


def variants(spec: Spec, tf: str, grid: dict = None) -> list:
    """[(params of the component, variant label)] of a spec on a bar size; [] = not listed on that bar size (D4). ``grid`` (settings grid): {indicator: kept variants of grid_table}; an indicator not in it keeps today's variants."""
    sh = spec.indicator
    if grid and sh in grid:
        return [(dict(e["params"]), e["label"]) for e in grid[sh]]
    if sh in DAILY_ONLY:
        return [({}, "")] if tf == "D1" else []
    if sh == "ict_turtle":
        out = []
        for rng in TURTLE_RANGES[tf]:
            p = {"tf_minutes": TF_MINUTES[tf], "window_from": WINDOW_FROM_VALUE}
            if rng is not None:
                p["higher_tf_minutes"] = rng
            out.append((p, "range %s min" % (rng if rng is not None else "published (60)")))
        return out
    if sh == "ict_unicorn":
        return [({"window_from": WINDOW_FROM_VALUE}, "")]
    return [({}, "")]


# ---------------------------------------------------------------------------------------------------------------------------------------------------- settings grid (EDGE-2, library/exact/EDGE2-SETTINGS.md; the lead's values)
GRID_L = ((Fraction(1, 2), "0.5"), (Fraction(1), "1"), (Fraction(2), "2"))
GRID_M = ((Fraction(2, 3), "2/3"), (Fraction(1), "1"), (Fraction(3, 2), "1.5"))
# {indicator: (parameters multiplied by L, parameters multiplied by M)}; an indicator that is not here keeps today's variants (defaults only). Whole-number parameters are those whose published default is an int.
GRID_PARAMS = {
    "ai_neural_trend": (("ai_speed",), ("atr_mult",)), "ai_st_knn": (("atr_len",), ("factor",)), "alphatrend": (("period",), ("coeff",)), "chandelier": (("length",), ("mult",)),
    "cm_slingshot": (("slow_len", "fast_len"), ()), "cm_ultima": (("length", "length2"), ()), "hull_suite": (("length",), ()), "ml_adaptive_st": (("atr_len",), ("factor",)),
    "nw_rqk": (("bandwidth",), ()), "ott": (("length",), ("percent",)), "pattern_scan": (("pivot_left", "pivot_right"), ()), "pivot_st": (("pivot_period",), ("factor",)),
    "sr_logreg": (("pivot_len",), ()), "supertrend": (("periods",), ("multiplier",)), "tma_overlay": (("len1", "len2", "len3", "len4"), ()), "ut_bot": (("atr_period",), ("key_value",)),
    "zlma_levels": (("length",), ()),
}
GRID_MIN = {}                                                         # {(indicator, parameter): smallest whole value}; default 1 (no rebuild needs 2 at these values: read ott, pivot_st, the Hull users)


def _grid_value(ind: str, name: str, default, factor: Fraction, is_m: bool):
    """(value, note or None) of one parameter times a factor. Whole-number default: nearest whole number by floor(x + 1/2) (half up, not Python's round), at least GRID_MIN (default 1). Float default: plain product."""
    if factor == 1:
        return default, None
    if isinstance(default, int) and not isinstance(default, bool):
        x = Fraction(default) * factor
        v = math.floor(x + Fraction(1, 2))
        mn = GRID_MIN.get((ind, name), 1)
        notes = []
        if x.denominator != 1:
            notes.append("%s %s x %s = %.6g, nearest whole number %d%s" % (name, default, factor, float(x), v, " (whole-number input on the platform)" if is_m else ""))
        if v < mn:
            notes.append("%s raised to the minimum %d" % (name, mn))
            v = mn
        return int(v), "; ".join(notes) or None
    return float(default) * factor.numerator / factor.denominator, None


def grid_variants_of(ind: str, defaults: dict) -> tuple:
    """(kept, dropped) of one grid indicator. kept: [{"L", "M", "label", "params" (changed values only), "note", "default"}] in the order (1, 1) first, then smaller L, then smaller M; dropped: [{"L", "M", "same_as_L", "same_as_M", "reason"}]
    for a variant whose parameters equal an earlier one after rounding (the earlier one is kept)."""
    lnames, mnames = GRID_PARAMS[ind]
    ms = GRID_M if mnames else ((Fraction(1), None),)
    order = [(l, m) for l in GRID_L for m in ms]
    order.sort(key=lambda lm: (not (lm[0][0] == 1 and lm[1][0] == 1), lm[0][0], lm[1][0]))
    kept, dropped, seen = [], [], {}
    for (lf, ll), (mf, ml) in order:
        params, notes = {}, []
        for names, fac, is_m in ((lnames, lf, False), (mnames, mf, True)):
            for nm in names:
                v, note = _grid_value(ind, nm, defaults[nm], fac, is_m)
                if v != defaults[nm]:
                    params[nm] = v
                if note:
                    notes.append(note)
        key = U.canonical(params)
        lab = "L=%s" % ll + (" M=%s" % ml if ml else "")
        if key in seen:
            o = seen[key]
            dropped.append({"L": ll, "M": ml or "", "same_as_L": o["L"], "same_as_M": o["M"], "reason": "the same parameters as %s after rounding (%s); the earlier one in the order (L = 1 and M = 1 first, then smaller L, then smaller M) is kept" % (o["label"], json.dumps(params, sort_keys=True))})
            continue
        e = {"L": ll, "M": ml or "", "label": lab, "params": params, "note": "; ".join(notes), "default": lf == 1 and mf == 1}
        seen[key] = e
        kept.append(e)
    return kept, dropped


def grid_table(meta_defaults) -> tuple:
    """({indicator: kept}, [dropped rows with the indicator]) for every grid indicator; the defaults come from the rebuild's META at run time."""
    kept, dropped = {}, []
    for ind in sorted(GRID_PARAMS):
        d = meta_defaults(ind)
        lnames, mnames = GRID_PARAMS[ind]
        for nm in lnames + mnames:
            if nm not in d or isinstance(d[nm], bool) or not isinstance(d[nm], (int, float)):
                raise MakeLevelError("settings grid: %s has no numeric parameter %r in its rebuild (META defaults); no substitute is invented" % (ind, nm))
        kept[ind], dr = grid_variants_of(ind, d)
        dropped += [dict(x, indicator=ind) for x in dr]
    return kept, dropped


def unit_dict(spec: Spec, instrument: str, tf: str, params: dict, warmup: int) -> dict:
    ex = json.loads(json.dumps(spec.exit))
    comp = {"name": "a", "indicator": spec.indicator, "role": spec.role, "keys": list(spec.keys), "params": params, "tf": None, "warmup": int(warmup)}
    return {"instrument": instrument, "tf": tf, "htf": None, "fill_at": "signal_close", "components": [comp], "entry": spec.entry, "exit": ex}


def pair_unit_dict(sig: Spec, dr: Spec, instrument: str, tf: str, params_b: dict, warm_b: int, params_a: dict, warm_a: int, htf: str = None) -> dict:
    """Level 'pairs' (run log D-130 step 5): the signal entry of indicator B, filtered by the direction entry of indicator A. A buy mark opens only while A's state is +1 at that close, a sell mark only
    while it is -1 (a NaN or flat state lets nothing through). The opposite mark of B closes the trade at its close whether or not A agrees (own exit mark); it opens the opposite trade only if A
    agrees (the gate). A's state changing during a trade does NOT close it (the lead's reading). Components: ``a`` = B (its keys, own levels where the signal spec is the OWN frame), ``f`` = A (its state)."""
    ex = json.loads(json.dumps(sig.exit))
    lk, sk = sig.entry.get("long_key"), sig.entry.get("short_key")
    if sig.entry.get("op") != "marks":
        raise MakeLevelError("pair: the signal spec %s is not a marks entry" % sig.key)
    owns = list(ex.get("own_exits", []))
    keys_b = list(sig.keys)
    if lk and sk:
        for k, closes, other in ((sk, "long", lk), (lk, "short", sk)):
            owns.append({"comp": "a", "key": k, "closes": closes, "unless_also": other})
    if owns:
        ex["own_exits"] = owns
    sides_a = dr.sides()
    sides_b = ex.get("sides", "both")
    if sides_a == "long" or sides_b == "long":
        if sides_a == "short" or sides_b == "short":
            raise MakeLevelError("pair %s x %s: the two sides cannot be traded together" % (dr.key, sig.key))
        ex["sides"] = "long"
    ca = {"name": "a", "indicator": sig.indicator, "role": "signal", "keys": keys_b, "params": params_b, "tf": None, "warmup": int(warm_b)}
    cf = {"name": "f", "indicator": dr.indicator, "role": "direction", "keys": [dr.entry["key"]], "params": params_a, "tf": htf, "warmup": int(warm_a)}      # Part M: with htf the filter A lives on the higher bars (warm-up in ITS bars)
    node = {"op": "gate", "events": sig.entry, "state": {"comp": "f", "key": dr.entry["key"]}}
    if lk and sk:
        node["both_marks"] = "none"
    return {"instrument": instrument, "tf": tf, "htf": htf, "fill_at": "signal_close", "components": [ca, cf], "entry": node, "exit": ex}


# ---------------------------------------------------------------------------------------------------------------------------------------------------- charts (D1)
def charts_for_group(group: str, universe=None, afford=None, bars_file_exists=None) -> list:
    """[(symbol, tf)] of the group, sorted. Universe rows whose track is long or recent and whose group is not duplicate_contract; bar sizes M15, H1, H4, D1; a chart is listed when the programme's
    affordability flag is True (M15: the H1 flag of the instrument, C7, AND an M15 bars file exists)."""
    if group not in ("A", "B"):
        raise MakeLevelError("group must be A or B")
    if universe is None:
        from research.p3_atlas import common as C
        universe = C.universe_table()
    if afford is None:
        from .run_level import affordable_flag as afford
    if bars_file_exists is None:
        def bars_file_exists(row):
            from research.common import dataloader as dl
            from research.p3_atlas import common as C
            from research.p3_search import harness as H
            return dl.find_bars_file(C.REPO, C.EXPORT, "M15", H.resolve_file_name(row["file_name"])) is not None
    out = []
    for _, row in universe.iterrows():
        if row["track"] not in ("long", "recent") or row["group"] in EXCLUDED_GROUPS:
            continue
        if (row["group"] in GROUP_A) != (group == "A"):
            continue
        for tf in BAR_SIZES:
            if afford(row["symbol"], tf) is not True:
                continue
            if tf == "M15" and not bars_file_exists(row):
                continue
            out.append((str(row["symbol"]), tf))
    return sorted(out)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- D7 (ii): direction = signal marks?
def _frames_equal(sig: Spec, dr: Spec) -> bool:
    a = U.normalize_exit(sig.exit)
    b = U.normalize_exit(dr.exit)
    b["state_exits"] = []
    return a == b


def pair_on_chart(sig: Spec, dr: Spec, chart, cache: dict, params_for, test_warmup) -> tuple:
    """(identical, evidence text) for one chart (counts and equality of marks only, no trade): the ``flip`` events of the direction unit equal the signal unit's marks bar by bar after the warm-up, and
    every bar on which the state leaves +1 (or -1) carries the opposite event (so the state exit acts exactly as the opposite event). ``cache`` is the chart's indicator cache (shared with the caller)."""
    from . import engine as E
    sym, tf = chart.symbol, chart.tf
    evs = []
    for sp in (sig, dr):
        params = params_for(sp, tf)
        w = test_warmup(sp.indicator, {k: v for k, v in params.items() if k != "tf_minutes"}, TF_MINUTES[tf])
        u = U.Unit.from_dict(unit_dict(sp, sym, tf, params, w))
        evs.append(E.unit_events(u, chart, cache=cache))
    a, b = evs
    w = max(a["warmup"], b["warmup"])
    sl = slice(w + 1, None)
    if not (np.array_equal(a["lo"][sl], b["lo"][sl]) and np.array_equal(a["sh"][sl], b["sh"][sl])):
        return False, "the marks differ on %s %s (%d / %d long, %d / %d short marks after the warm-up)" % (sym, tf, int(a["lo"][sl].sum()), int(b["lo"][sl].sum()), int(a["sh"][sl].sum()), int(b["sh"][sl].sum()))
    xl, xs = b["xl"], b["xs"]
    out_l = xl[1:] & ~xl[:-1]
    out_s = xs[1:] & ~xs[:-1]
    nl, ns = int((out_l & ~b["sh"][1:])[w:].sum()), int((out_s & ~b["lo"][1:])[w:].sum())
    if nl or ns:
        return False, "the state leaves +1 / -1 without the opposite event on %s %s (%d and %d bars; a flat or undefined state closes the trade)" % (sym, tf, nl, ns)
    return True, "%s %s: %d long / %d short marks equal" % (sym, tf, int(a["lo"][sl].sum()), int(a["sh"][sl].sum()))


def same_on_real_pairs(sig: Spec, dr: Spec, params_for, test_warmup) -> tuple:
    """(identical, evidence text) on the three standard pairs of harness.REAL_PAIRS (discovery bars): see ``pair_on_chart``."""
    from research.p3_videoset_d import harness as H

    from . import engine as E
    notes = []
    for sym, tf in H.REAL_PAIRS:
        bars = H.real_bars(sym, tf)
        n = len(bars["t"])
        chart = E.ChartData(symbol=sym, tf=tf, t=np.asarray(bars["t"], np.int64), o=bars["o"], h=bars["h"], l=bars["l"], c=bars["c"], sp=np.zeros(n), ok=np.ones(n, bool), comm=0.0, v=bars.get("v"),
                            key="d7|%s|%s" % (sym, tf))
        ok, txt = pair_on_chart(sig, dr, chart, {}, params_for, test_warmup)
        if not ok:
            return False, txt
        notes.append(txt)
    return True, "; ".join(notes)


def specs_by_key(roles_mod=None) -> dict:
    """{spec key: Spec} of the level, rebuilt from roles.py (used by the rehearsal to rebuild the pairs of a list's header)."""
    if roles_mod is None:
        from research.p3_videoset_d import roles as roles_mod
    return {sp.key: sp for sp in build_specs(roles_mod, [], [])}


def check_same_as_pairs_on_chart(pairs, chart, cache: dict, roles_mod=None, test_warmup=None) -> list:
    """H3: for every pair [dropped direction key, signal key] of a list's header, the check on this chart; returns one row per pair that DIFFERS on it (empty list = all pairs hold)."""
    if roles_mod is None:
        from research.p3_videoset_d import roles as roles_mod
    test_warmup = test_warmup or roles_mod.test_warmup
    sp = specs_by_key(roles_mod)
    rows = []
    for dkey, skey in pairs:
        if not variants(sp[skey], chart.tf):
            continue

        def params_for(spec, tf):
            return variants(spec, tf)[0][0]
        ok, txt = pair_on_chart(sp[skey], sp[dkey], chart, cache, params_for, test_warmup)
        if not ok:
            rows.append({"instrument": chart.symbol, "tf": chart.tf, "direction_dropped": dkey, "same_as_signal": skey, "difference": txt})
    return rows


def pattern_overlap_on_chart(chart, cache: dict, unit, roles_mod=None) -> dict:
    """H4 (counts only): bars after the warm-up on which more than one bullish (or bearish) per-pattern mark of pattern_scan (the PAIRED_BY_NAME entries of roles.py) is true. ``unit`` = any pattern_scan unit
    of the chart (its component parameters)."""
    from . import engine as E
    if roles_mod is None:
        from research.p3_videoset_d import roles as roles_mod
    ent = [s for s in roles_mod.ROLES["pattern_scan"]["signal"] if s.get("flag") == "PAIRED_BY_NAME"]
    ctx = E.IndicatorContext(unit, chart, None, cache)
    comp = [c for c in unit.components if c.indicator == "pattern_scan"][0]
    w = int(comp.warmup)
    out = {}
    for side, kk in (("bull", "long_key"), ("bear", "short_key")):
        cnt = sum(np.asarray(E.S._bool(ctx.get(comp.name, e[kk])), np.int64) for e in ent)
        cnt = cnt[w + 1:]
        out["bars_more_than_one_%s_pattern" % side] = int((cnt > 1).sum())
        out["bars_with_a_%s_pattern" % side] = int((cnt > 0).sum())
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the list
def _canon_signature(d: dict) -> str:
    """D7 (i): entry node, exit block and component (indicator, keys, params) with the component names normalised."""
    r = {"tf": d["tf"], "instrument": d["instrument"], "htf": d["htf"], "fill_at": d["fill_at"], "entry": d["entry"], "exit": U.normalize_exit(d["exit"]),
         "comps": [{"indicator": c["indicator"], "params": c["params"]} for c in d["components"]]}
    if d.get("entry_mode"):
        r["entry_mode"] = U.normalize_entry_mode(d["entry_mode"])
    return U.canonical(r)


def one_sided_spec(sp: "Spec", sides: str):
    """Part K: the spec as a one-sided setup. Only ``sides`` opens trades; the opposite mark or flip still closes an open trade at its close (opposite_exits stays true) and opens nothing.
    None where the spec can only trade the other side (it has no event on this side)."""
    have = sp.sides()
    if have not in ("both", sides):
        return None
    ex = json.loads(json.dumps(sp.exit))
    ex["sides"] = sides
    ns = list(sp.notes) + ["%s side only (list of one-sided units)" % sides]
    return Spec(sp.key, sp.indicator, sp.role, sp.label, sp.entry, sp.keys, ex, ns, sp.flags, sp.own_levels)


def own_setup_id(d: dict, sides: str) -> str:
    """Own unit ids for a one-sided list: the setup id is derived from the rules AND the list's side, so that the unit never has the id of the same rules in a list of both sides."""
    base = U.Unit.from_dict(d).setup_id
    return "S" + U.sha256_text("%s|sides-list|%s" % (base, sides))[:12]


SETTINGS_COLUMNS = ("unit_id", "default_unit_id", "indicator", "L", "M", "params_changed", "rounded_note")


def settings_side_table(units, grid_rows, grid_def_id, grid_dropped, grid) -> tuple:
    """(rows, csv text) of the side table of a grid list: one row per unit (in the list's order), then one row per dropped variant (empty unit_id). params_changed = the component's explicit values (JSON)."""
    rows = []
    for x in units:
        u = x[3]
        key, sym, tf, fid, vlabel, ge = grid_rows[u.unit_id]
        ind = x[2].indicator
        dflt = grid_def_id.get((key, sym, tf, fid, vlabel if ge is None else ""), "")
        if ge is None:                                                    # defaults only: the unit is its own default (ict_turtle keeps its range variants)
            rows.append([u.unit_id, dflt, ind, "1", "1" if ind not in GRID_PARAMS else "", "{}", "defaults only"])
        else:
            rows.append([u.unit_id, dflt, ind, ge["L"], ge["M"], json.dumps(ge["params"], sort_keys=True), ge["note"]])
    for d in grid_dropped:
        rows.append(["", "", d["indicator"], d["L"], d["M"], "{}", "DROPPED, no unit: " + d["reason"]])
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(SETTINGS_COLUMNS)
    w.writerows(rows)
    return rows, out.getvalue()


def make_level(level: str, group: str, addendum_id: str, *, roles_mod=None, test_warmup=None, meta_defaults=None, universe=None, afford=None, bars_file_exists=None, same_as=None, charts=None,
               only_tf: str = None, only_track: str = None, track_of=None, has_history=None, sides: str = "both", frames: str = "base", entry_mode: dict = None, htf_filter: bool = False, settings: str = "default") -> dict:
    """Pure function (the CLI writes the files): returns {"json_text", "md_text", "units", "counts", ...}. Every argument after addendum_id is an injection point for tests; the defaults read the project."""
    if level not in LEVELS:
        raise MakeLevelError("level %r unknown (known: %s)" % (level, ", ".join(LEVELS)))
    if not addendum_id or not str(addendum_id).strip():
        raise MakeLevelError("the addendum id is required")
    if roles_mod is None:
        from research.p3_videoset_d import roles as roles_mod
    if test_warmup is None:
        test_warmup = getattr(roles_mod, "test_warmup", None)
        if test_warmup is None:
            raise MakeLevelError("research/p3_videoset_d/roles.py has no test_warmup yet; the warm-up bars are read from it and there is no fallback (not bars_default)")
    if meta_defaults is None:
        import importlib

        def meta_defaults(short):
            return dict(importlib.import_module("research.p3_videoset_d.ind_%s" % short).META["defaults"])
    check_rules_still_match(roles_mod, meta_defaults)
    questions, not_listed = [], []
    specs = build_specs(roles_mod, questions, not_listed)
    if frames not in FR.SETS:
        raise MakeLevelError("frames %r unknown (known: %s)" % (frames, ", ".join(FR.SETS)))
    frame_lines = FR.line_keys(roles_mod) if frames != "base" else {}
    try:
        em = U.normalize_entry_mode(entry_mode)                          # Part P: None = the default (the list is then byte for byte the list without this option)
    except ValueError as e:
        raise MakeLevelError("entry mode: %s" % e)
    if htf_filter and level != "pairs":
        raise MakeLevelError("--htf-filter belongs to level pairs")
    if settings not in SETTINGS:
        raise MakeLevelError("settings %r unknown (known: %s)" % (settings, ", ".join(SETTINGS)))
    grid_on = settings == "grid"
    if grid_on and level != "alone":
        raise MakeLevelError("--settings grid belongs to level alone (EDGE-2): level %s is refused" % level)
    grid, grid_dropped = grid_table(meta_defaults) if grid_on else ({}, [])
    if sides not in SIDES:
        raise MakeLevelError("sides %r unknown (known: %s)" % (sides, ", ".join(SIDES)))
    if sides != "both":
        one = []
        for sp in specs:
            o = one_sided_spec(sp, sides)
            if o is None:
                not_listed.append({"indicator": sp.indicator, "item": "%s '%s'" % (sp.role, sp.label), "reason": "has no %s event (a %s-only setup): nothing to trade in a %s-only list" % (sides, sp.sides(), sides)})
            else:
                one.append(o)
        specs = one
    chart_list = charts if charts is not None else charts_for_group(group, universe, afford, bars_file_exists)
    if only_tf is not None:                                               # one list per group and bar size (run log D-146 (2))
        if only_tf not in BAR_SIZES:
            raise MakeLevelError("bar size %r unknown (known: %s)" % (only_tf, ", ".join(BAR_SIZES)))
        chart_list = [x for x in chart_list if x[1] == only_tf]
    if only_track is not None:                                            # one list per history track where the lead splits a list (run log D-151): the zones of the two tracks differ
        if only_track not in ("long", "recent"):
            raise MakeLevelError("track %r unknown (long or recent)" % (only_track,))
        if track_of is None:
            def track_of(symbol):                                         # the same expression as data.chart_from_prepared, so the list and the engine read one track
                from research.common import dataloader as dl
                from research.p3_videoset import data as DT
                return dl.track_of(DT.universe_row(symbol)["file_name"])
        chart_list = [x for x in chart_list if track_of(x[0]) == only_track]
    no_htf, no_htf_afford = [], []
    if htf_filter:                                                        # Part M: the chart needs a larger bar size (D1 has none) and that size must be affordable (and have history) as well
        if afford is None:
            from .run_level import affordable_flag as afford
        keep = []
        for x in chart_list:
            if x[1] not in HTF_OF:
                no_htf.append(x)
            elif afford(x[0], HTF_OF[x[1]]) is not True:
                no_htf_afford.append(x)
            else:
                keep.append(x)
        chart_list = keep
    no_history = []
    if has_history is not None:                                           # D-034: a chart whose zone-1 history of the bar size has no qualifying year is left out of that bar size (it could only be an error row)
        keep = []
        for x in chart_list:
            (keep if has_history(x[0], x[1]) and (not htf_filter or has_history(x[0], HTF_OF[x[1]])) else no_history).append(x)
        chart_list = keep
    bar_sizes = sorted({tf for _, tf in chart_list}, key=BAR_SIZES.index)

    def params_for(spec, tf):
        v = variants(spec, tf)
        return v[0][0] if v else {}

    # ---- D7 (ii): drop direction specs identical to a signal spec (decided once per setup, on the three standard pairs)
    dropped_dir, same_notes = {}, []
    kept = []
    for sp in specs:
        if sp.role == "direction" and level == "alone":
            twin = None
            for sg in specs:
                if sg.role == "signal" and sg.indicator == sp.indicator and sg.sides() == sp.sides() and sg.entry.get("long_key") is not None and sp.entry["op"] == "flip":
                    if not _frames_equal(sg, sp):
                        continue
                    ident, ev = (same_as or (lambda a, b: same_on_real_pairs(a, b, params_for, test_warmup)))(sg, sp)
                    if ident:
                        twin = (sg, ev)
                        break
            if twin:
                dropped_dir[sp.key] = twin
                same_notes.append({"indicator": sp.indicator, "item": "direction '%s' (flip on %s)" % (sp.label, sp.entry["key"]),
                                   "reason": "same as signal unit '%s': its flip events equal that unit's marks bar by bar after the warm-up on the three standard pairs (%s) and its exit block acts identically" % (
                                       twin[0].label, twin[1])})
                continue
        kept.append(sp)
    not_listed += same_notes
    # ---- units per chart
    units, table, warm, spec_counts, wcache = [], {}, {}, {}, {}
    grid_def_id, grid_rows = {}, {}                                          # settings grid: id of the L = 1, M = 1 unit per (spec, chart, frame); side-table row per unit id
    frame_of, frame_counts = {}, {}
    seen_sig, dup_notes = {}, []
    order = {sp.key: i for i, sp in enumerate(kept)}
    chart_counts = {}
    pair_specs = []
    if level == "pairs":
        sig_specs = [x for x in specs if x.role == "signal"]
        dir_specs = [x for x in specs if x.role == "direction"]                  # ALL direction entries, also the ones that are 'same as' a signal entry: still valid filters
        pair_specs = [(b, a) for b in sig_specs for a in dir_specs if a.indicator != b.indicator]
        order = {"pair|%s|%s" % (a.key, b.key): i for i, (b, a) in enumerate(pair_specs)}
    def _band_w(ind, tfm_):
        wk_ = (ind, U.canonical({}), tfm_)
        if wk_ not in wcache:
            wcache[wk_] = int(test_warmup(ind, {}, tfm_))
        return wcache[wk_]
    for sym, tf in chart_list:
        tfm = TF_MINUTES[tf]
        if level == "pairs":
            htf_ = HTF_OF[tf] if htf_filter else None                        # the bar size of the filter A
            tfa = htf_ or tf

            def _w(ind, params, tm=tfm):
                wk = (ind, U.canonical(params), tm)
                if wk not in wcache:
                    wcache[wk] = int(test_warmup(ind, {k: v for k, v in params.items() if k != "tf_minutes"}, tm))
                return wcache[wk]
            for b, a in pair_specs:
                vb, va = variants(b, tf), variants(a, tfa)
                for pb, lb in vb:
                    for pa, la in va:
                        wb, wa = _w(b.indicator, pb), _w(a.indicator, pa, TF_MINUTES[tfa])
                        d0 = pair_unit_dict(b, a, sym, tf, pb, wb, pa, wa, htf_)
                        for fid in FR.frame_ids_for(frames, "OWN" in b.flags):
                            d = FR.apply_frame(d0, fid, band_warmup=lambda ind: _band_w(ind, tfm), lines=frame_lines)
                            if em:
                                d["entry_mode"] = dict(em)
                            if sides != "both":
                                d["setup_id"] = own_setup_id(d, sides)
                            sig = _canon_signature(d)
                            pkey = "pair|%s|%s" % (a.key, b.key)
                            if (sym, tf, sig) in seen_sig:
                                dup_notes.append({"indicator": b.indicator, "item": "pair %s x %s on %s %s%s" % (a.key, b.key, sym, tf, "" if fid in (FR.BASE_ID, FR.OWN_ID) else " (frame %s)" % fid), "reason": "same unit as '%s' (identical entry, exit block and component)" % seen_sig[(sym, tf, sig)]})
                                continue
                            seen_sig[(sym, tf, sig)] = "pair %s x %s%s" % (a.key, b.key, "" if fid in (FR.BASE_ID, FR.OWN_ID) else " (frame %s)" % fid)
                            u = U.Unit.from_dict(d)
                            frame_of[u.unit_id] = fid
                            frame_counts[fid] = frame_counts.get(fid, 0) + 1
                            units.append((order[pkey], lb + "|" + la + ("" if fid in (FR.BASE_ID, FR.OWN_ID) else "|" + fid), b, u, wb))
                            table.setdefault((b.indicator, "pair", tf), 0)
                            table[(b.indicator, "pair", tf)] += 1
                            table.setdefault((a.indicator, "filter", tf), 0)
                            table[(a.indicator, "filter", tf)] += 1
                            spec_counts.setdefault(pkey, {}).setdefault(tf, 0)
                            spec_counts[pkey][tf] += 1
                            chart_counts[(sym, tf)] = chart_counts.get((sym, tf), 0) + 1
                            warm.setdefault((b.indicator, tf, lb), wb)
                            warm.setdefault((a.indicator, tfa, la), wa)
            continue
        for sp in kept:
            vs = variants(sp, tf, grid)
            if not vs:
                continue
            for params, vlabel in vs:
                wk = (sp.indicator, U.canonical(params), tfm)
                if wk not in wcache:
                    wcache[wk] = int(test_warmup(sp.indicator, {k: v for k, v in params.items() if k != "tf_minutes"}, tfm))
                w = wcache[wk]
                d0 = unit_dict(sp, sym, tf, params, w)
                for fid in FR.frame_ids_for(frames, "OWN" in sp.flags):
                    d = FR.apply_frame(d0, fid, band_warmup=lambda ind: _band_w(ind, tfm), lines=frame_lines)
                    if em:
                        d["entry_mode"] = dict(em)
                    if sides != "both":
                        d["setup_id"] = own_setup_id(d, sides)
                    sig = _canon_signature(d)
                    fsuf = "" if fid in (FR.BASE_ID, FR.OWN_ID) else " (frame %s)" % fid
                    u = None
                    if grid_on:
                        u = U.Unit.from_dict(d)
                        ge = next((e for e in grid.get(sp.indicator, ()) if e["label"] == vlabel), None)       # None: defaults only (ict_turtle, ict_unicorn, ml_nn_engine, pro_scalper)
                        if ge is None or ge["default"]:
                            grid_def_id[(sp.key, sym, tf, fid, vlabel if ge is None else "")] = u.unit_id
                    if (sym, tf, sig) in seen_sig:
                        prev = seen_sig[(sym, tf, sig)]
                        dup_notes.append({"indicator": sp.indicator, "item": "%s '%s' on %s %s%s" % (sp.role, sp.label, sym, tf, fsuf), "reason": "same unit as '%s' (identical entry, exit block and component)" % prev})
                        continue
                    seen_sig[(sym, tf, sig)] = "%s '%s'%s" % (sp.role, sp.label, fsuf)
                    u = u or U.Unit.from_dict(d)
                    if grid_on:
                        grid_rows[u.unit_id] = (sp.key, sym, tf, fid, vlabel, ge)
                    frame_of[u.unit_id] = fid
                    frame_counts[fid] = frame_counts.get(fid, 0) + 1
                    units.append((order[sp.key], vlabel + ("" if not fsuf else "|" + fid), sp, u, w))
                    table.setdefault((sp.indicator, sp.role, tf), 0)
                    table[(sp.indicator, sp.role, tf)] += 1
                    spec_counts.setdefault(sp.key, {}).setdefault(tf, 0)
                    spec_counts[sp.key][tf] += 1
                    chart_counts[(sym, tf)] = chart_counts.get((sym, tf), 0) + 1
                    warm.setdefault((sp.indicator, tf, vlabel), w)
    units.sort(key=lambda x: (x[3].instrument, BAR_SIZES.index(x[3].tf), x[0], x[1]))
    uds = [x[3].to_dict(with_hash=True) for x in units]
    if frames != "base":                                                   # the frame id of every unit (documentation; the rules carry the frame, nothing reads this field)
        for ud in uds:
            ud["frame"] = frame_of[ud["unit_id"]]
    header = {"schema": U.SCHEMA, "list_id": "p3_exact_%s_group%s_%s%s%s%s" % (level, group, "%s_" % only_tf if only_tf else "", "%s_" % only_track if only_track else "", ("%sonly_" % sides if sides != "both" else "") + ("frames%s_" % frames if frames != "base" else "") + ("pb%g_%d_%s_" % (em["level"], em["wait"], em["trigger"]) if em else "") + ("htffilter_" if htf_filter else "") + ("settingsgrid_" if grid_on else ""), addendum_id), "level": level,
              "addendum": str(addendum_id), "group": group,
              "n_units": len(uds), "units": uds}
    if sides != "both":
        header["sides"] = sides
    if frames != "base":
        header["frames"] = frames
    if em:
        header["entry_mode"] = em
    if grid_on:
        header["settings"] = "grid"
    if htf_filter:
        header["htf_filter"] = dict(HTF_OF)
        if no_htf or no_htf_afford:
            header["not_listed_htf_filter"] = sorted(["%s %s (no larger bar size)" % x for x in no_htf] + ["%s %s (%s not affordable)" % (x[0], x[1], HTF_OF[x[1]]) for x in no_htf_afford])
    if only_tf is not None:
        header["bar_size"] = only_tf
    if only_track is not None:
        header["history_track"] = only_track
    if no_history:
        header["not_listed_no_history"] = sorted("%s %s" % x for x in no_history)
    # the direction specs not listed because a signal spec gave the same marks on the three standard pairs (D7 ii): kept in the header so that the lead's all-charts check reads them from the frozen file
    header["same_as_pairs"] = sorted([sp_key, twin[0].key] for sp_key, twin in dropped_dir.items())
    json_text = json.dumps(header, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    ids = [u[3].unit_id for u in units]
    assert len(set(ids)) == len(ids), "duplicate unit ids"
    res = {"json_text": json_text, "units": [x[3] for x in units], "specs": kept, "all_specs": specs, "same_as_pairs": header["same_as_pairs"], "not_listed": not_listed + dup_notes[:50], "n_dup": len(dup_notes), "questions": questions, "charts": chart_list, "warmups": warm,
           "table": table, "bar_sizes": bar_sizes, "spec_counts": spec_counts, "chart_counts": chart_counts, "level": level, "sides": sides, "frames": frames, "entry_mode": em, "htf_filter": bool(htf_filter), "no_htf": no_htf, "no_htf_afford": no_htf_afford, "frame_counts": frame_counts, "n_pair_setups": len(pair_specs), "roles_sha256": None, "no_history": no_history}
    try:
        res["roles_sha256"] = hashlib.sha256(Path(roles_mod.__file__).read_bytes()).hexdigest()
    except Exception:                                                     # noqa: BLE001 - a stand-in roles module has no file
        res["roles_sha256"] = "stand-in (no file)"
    res["specs"] = kept if level != "pairs" else []
    res["settings"] = settings
    res["grid"], res["grid_dropped"] = grid, grid_dropped
    res["settings_csv"] = None
    if grid_on:
        res["settings_rows"], res["settings_csv"] = settings_side_table(units, grid_rows, grid_def_id, grid_dropped, grid)
    res["md_text"] = companion_text(level, group, addendum_id, res, roles_mod)
    return res


# ---------------------------------------------------------------------------------------------------------------------------------------------------- companion text
def _table(rows, header):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return out


def companion_text(level: str, group: str, addendum_id: str, res: dict, roles_mod) -> str:
    from . import engine as E
    units, charts, table = res["units"], res["charts"], res["table"]
    bs = res["bar_sizes"]
    L = []
    L += ["# Unit list '%s', group %s, addendum %s" % (level, group, addendum_id), "",
          "Written by research/p3_exact/make_level.py. Nothing here is frozen: the lead reads this text and freezes the list. Units: %d, charts: %d (instruments: %d). roles.py read at run time (SHA-256 %s)." % (
              len(units), len(charts), len({s for s, _ in charts}), res["roles_sha256"]), ""]
    pairs = level == "pairs"
    if pairs:
        L += ["## The rules in plain words", "",
              "- A unit is one setup on one instrument and one chart bar size. Level 'pairs' (owner's design, run log D-130 step 5, his words as logged: every ordered pair, A direction + B signal AND B direction + A signal; no pair is skipped because of a result in step 4).",
              "- One unit = one SIGNAL entry of indicator B (every signal entry as listed in level 'alone', standard exit frame, and the OWN frame once more where B has own levels) filtered by one DIRECTION entry of another indicator A (A and B are different indicators). A buy mark of B opens a trade only if A's state is +1 at that close, a sell mark only if A's state is -1; a NaN or flat state lets nothing through.",
              "- The opposite mark of B closes an open trade at its close whether or not A agrees; it opens the opposite trade only if A agrees (reading of the lead).",
              "- A candle that carries BOTH a buy and a sell mark of B is a candle with no mark of B (reading of the lead): no entry and no exit by mark on that candle; the stop still acts. The rehearsal counts these candles per unit (column both_marks_candles_after_warmup).",
              "- A's state changing during a trade does NOT close the trade (reading of the lead). Only B's opposite mark, the stop (and the target / own exit mark of the frame) end it.",
              "- Direction entries that are 'same as' a listed signal entry of the same indicator (level 'alone') are still valid filters here; every direction entry of the roles inventory is used.",
              "- Warm-up of a unit = the later of the two components' warm-ups (roles.test_warmup of each, with its own parameters); events up to and including that bar are discarded.",
              "- Entry (the owner's definition): fill at the close of the signal bar (fill_at signal_close); stop 1.5 x ATR(14) of the signal bar from the fill, no target, no bar limit, in the standard frame.",
              "- Bar sizes: ml_nn_engine daily only; ict_turtle its published range on M15 and two ranges on each larger bar size, each range its own unit (as filter or as signal indicator); ict_turtle and ict_unicorn carry window_from = first_ready.",
              "- Charts: as in level 'alone' (group %s)." % group, ""]
    else:
      L += ["## The rules in plain words", "",
          "- A unit is one setup on one instrument and one chart bar size. Level 'alone': each indicator alone in every role it has (owner's design, run log D-130 step 4).",
          "- Entry (the owner's definition): an entry event known at the close of a bar is filled AT THAT CLOSE (fill_at signal_close); a long pays the ask, a short sells at the bid. Stop distance 1.5 x ATR(14) of the signal bar from the fill.",
          "- Signal role: one unit per signal entry of roles.py; buy mark = long, sell mark = short. An entry flagged EMPTY_AT_DEFAULTS is not listed. An entry with one side only is a one-sided unit; the indicator's own exit mark, where roles.py has one, is its exit.",
          "- Direction role: one unit per direction entry; a flip of the state opens (+1 long, -1 short) and the trade also closes when the state is not +1 (long) / not -1 (short) at a close, a NaN state included.",
          "- Zone role: only through events the indicator itself marks at the zone. Listed: sr_logreg (three units) and alphatrend (one unit); the reading of these events is the lead's (run log D-134 (d)).",
          "- Exit frame (the lead's values, run log D-139): the opposite event closes and reverses, stop 1.5 x ATR(14), no target, no bar limit. Every signal entry is listed with this standard frame; a signal entry of an indicator that lists own levels is listed ONCE MORE with them (frame OWN, run log D-150 a): an own trailing stop for a trailing line, own fixed stop and target for setup levels, the first listed key for each side. Lasting (latched) signal entries are not listed (D-150 d). Direction and zone units always use the standard frame.",
          "- Bar sizes (roles.py bar_sizes): ml_nn_engine daily only; ict_turtle its published range (60 minutes) on M15 and two ranges on each larger bar size (H1: 240 and 1440 minutes; H4: 1440 and 10080; D1: 10080 and 43200), each its own unit with higher_tf_minutes in the component. ict_turtle and ict_unicorn carry window_from = first_ready in their component settings (the test setting of roles.py).",
          "- Warm-up bars per component come from roles.test_warmup(indicator, parameters, bar size in minutes) at the time the list was made; events on bars up to and including that index are discarded.",
          "- Charts: universe rows of the long and recent tracks that are not duplicate_contract; group A = %s; a chart is listed when the programme's affordability flag of the bar size is True (M15: the H1 flag and an M15 bars file)." % ", ".join(GROUP_A), ""]
    if res.get("settings", "default") == "grid":
        L += ["## Settings grid (EDGE-2, library/exact/EDGE2-SETTINGS.md; the lead's values)", "",
              "- Settings mode: grid. Every indicator with a row in the table of that text is listed with each combination of L in {0.5, 1, 2} (main length parameter(s) x L) and M in {2/3, 1, 1.5} (main multiplier x M); an indicator without an M column gets L only. L = 1 and M = 1 is the published default and has exactly the unit (and unit id) of the list without this option; the other variants carry their changed parameters explicitly.",
              "- Whole numbers: floor(x + 1/2), at least 1 (no rebuild needs 2 at these values); a whole-number input (published default an int: pivot_st factor, ut_bot key_value) takes the nearest whole number of the product of M. Of two variants with the same parameters after rounding the first in the order (L = 1, M = 1, then smaller L, then smaller M) is kept. Side table: settings_%s.csv (one row per unit; dropped variants at the end with an empty unit_id)." % addendum_id,
              "- ict_turtle (its range variants per bar size, as today), ict_unicorn, ml_nn_engine and pro_scalper: defaults only.", ""]
        gl = []
        for ind in sorted(res["grid"]):
            gl.append([ind, len(res["grid"][ind]), ", ".join(e["label"] for e in res["grid"][ind])])
        L += _table(gl, ["indicator", "variants", "kept (L, M)"]) + [""]
        if res["grid_dropped"]:
            L += ["Dropped (same parameters after rounding):", ""] + ["- %s L=%s M=%s: %s" % (d["indicator"], d["L"], d["M"] or "-", d["reason"]) for d in res["grid_dropped"]] + [""]
        nts = sorted({(ind, e["label"], e["note"]) for ind, es in res["grid"].items() for e in es if e["note"]})
        if nts:
            L += ["Rounding notes:", ""] + ["- %s %s: %s" % x for x in nts] + [""]
    if res.get("sides", "both") != "both":
        sd = res["sides"]
        op = "sell" if sd == "long" else "buy"
        L += ["## One-sided list (%s only)" % sd, "",
              "- Only %s entries open trades. A %s mark (or a flip to the other state) closes an open %s trade at its close, as in the list of both sides, and opens nothing." % (sd, op, sd),
              "- A setup that has no %s event is not listed (see the not-listed table). The unit ids are their own: the setup id is derived from the rules and the side of the list, so no unit has the id of the same rules in a list of both sides. Header field: sides = %s." % (sd, sd),
              "- These are counted as their own units, separate from any list of both sides.", ""]
    if res.get("htf_filter"):
        L += ["## Direction filter on the next larger bar size (Part M; the lead's values)", "",
              "- Same pairs as level 'pairs' (B = signal entry on the chart's candles, A = direction entry of a different indicator), but A is computed on the next larger bar size: M15 chart -> A on H1, H1 -> H4, H4 -> D1. D1 charts are not listed (no larger size).",
              "- A's state at the close of B's candle = A's value of the last larger candle that has CLOSED at or before that time (a larger candle that closes at the same instant counts, one that closes later does not). The engine's higher-timeframe layer does exactly this (htf_align close: the chart candle's close time >= the larger candle's close time); no new alignment code.",
              "- Warm-up in chart candles = the later of B's warm-up and the chart candle that first carries the value of A's warm-up bar (A's warm-up in ITS OWN bars from roles.test_warmup at the larger size). The unit's higher bar size is in its rules (field htf), so setup ids and the list id carry it.",
              "- Charts are listed only when BOTH bar sizes are affordable and have zone-1 history. Not listed: %d D1 charts (no larger size), %d charts whose larger size is not affordable." % (len(res["no_htf"]), len(res["no_htf_afford"])), ""]
    if res.get("entry_mode"):
        em = res["entry_mode"]
        wd_ = "high - %g x (high - low)" % em["level"]
        L += ["## Pullback entry (owner's idea O-228; ALL values below are the lead's until the owner confirms them)", "",
              "- Entry mode: pullback, level f = %g, wait W = %d candles, trigger %s. Header field: entry_mode. The unit ids are their own (the setup id is derived from the rules including the entry mode)." % (em["level"], em["wait"], em["trigger"]),
              "- A mark (as in the list without this option, pair filter included: A's state is read at the signal candle s) does not fill at once. It starts a wait. Level of a long: L = %s of the signal candle s; short: L = low + %g x (high - low). The wait covers candles s + 1 .. s + %d." % (wd_, em["level"], em["wait"]),
              "- Touched at candle k: long when the bid low[k] <= L; short when the ask high (high + spread) >= L.",
              "- Trigger close_back: the entry is at the CLOSE of the first candle j in the window that has a touch at some k, s + 1 <= k <= j, and a bid close on the right side of L (long: close[j] > L; short: close[j] < L); j may equal k. Fill as today's fill at a close (a long pays the spread of the close time).",
              "- Trigger touch: a limit order at L, filled in the first candle k with a touch; if the bid open is already beyond L (long: open <= L; short: ask open >= L) the fill is at the open. Long fills pay the candle's spread; the fill time used for the zone is the open time of candle k (the time of the touch inside the candle is not known). The stop IS tested on candle k itself (a long when the bid low of k reaches it, a short when the ask high does; exit at the stop price, a gap fill included); targets, break-even and trailing lines are not tested on k.",
              "- No entry by the end of the window: no trade, counted (pullback_missed). The wait is cancelled (counted, pullback_cancelled) by every event that would close a trade of the waiting side at that close if it were open: a mark of the other side (which also starts its own wait), the indicator's own exit mark (in a pair the opposite mark of B, a state leaving the side) and the structure exit; a new mark of the same side starts a new wait from that candle (new level, new window; counted pullback_restarted). The entry-hour spread test is applied at the entry time; a failure is counted as today and the wait goes on.",
              "- In a position marks act as today (same side ignored, the opposite mark closes at its close); the opposite side's entry does NOT happen at that close: it becomes a wait for a pullback from that signal candle.",
              "- Stop: 1.5 x ATR(14) from the fill, of the ENTRY candle for close_back (j), of the candle k - 1 (the last candle closed before the fill) for touch, with any own stop / target level read at k - 1 as well; if k - 1 has no ATR or level there is no entry (counted as today). The zone of a trade is the zone of its fill time. The random comparison is unchanged: random candles, entry at their close.",
              "- The lead's rule (confirmed): a mark on the same candle as a close_back trigger is handled first (a same-side mark restarts, an opposite mark cancels); no entry from the old wait on that candle. Readings of the builder: the short level touch and close tests use the bar's own spread for the ask high and the bid close; a failed spread / ATR / level test does not end the wait.", ""]
    if res.get("frames", "base") != "base":
        fc = res["frame_counts"]
        L += ["## Exit frames (run log D-145; frames.py)", "",
              "- This list holds frame set '%s'. Frame F15_OPP is today's standard frame; OWN is the own-level frame of signal units of indicators with own stop / target levels (base set only). A frame changes only the exit block; the entry is the same." % res["frames"],
              "- Stops: F15 fixed 1.5 x ATR(14); F30 fixed 3.0 x ATR(14); BE break-even (first stop 1.5 x ATR(14), R = that distance; from the bar after a bar has reached 1.0 R in profit the stop is the entry price). Ways out: OPP opposite signal; T2 / T3 opposite signal or a target of 2 R / 3 R; ONLY (trailing frames) the trade ends by the trailing stop alone, opposite signals ignored.",
              "- Trailing frames TR_<indicator>_<way>: first stop 1.5 x ATR(14), then the line of the indicator trails the stop (at each close the line value becomes the stop for later bars when it is defined, on the protective side of that close and better than the current stop; never moved back). Lines used (long key, short key):"]
        for ind, (lk, sk) in sorted(FR.line_keys(roles_mod).items()):
            L.append("  - %s: %s / %s" % (ind, lk, sk))
        if any(f.startswith("XS") for f in fc):
            L += ["- Structure frames XS5 / XS50 (Part S; owner's idea of a break of structure, values the lead's): fixed stop 1.5 x ATR(14) plus a structure exit. Swing low at candle i: its low is strictly below the lows of the L candles before and the L candles after (swing high mirrored); it is confirmed when candle i + L has completed and used from candle i + L + 1. A long ends at the close of a candle whose bid close is below the last confirmed swing low, a short when the bid close is above the last confirmed swing high (bought back at the ask close). No confirmed swing yet: no exit. A break in the trade's own direction is no exit. L = 5 and L = 50. OPP = the opposite signal also closes the trade, ONLY = it does not (own exit marks and state exits dropped as in the ONLY frames). Inside a candle the stop acts first, the structure exit is at the close."]
        L += ["- Roles under the frames: a direction unit keeps its state exit under OPP / T2 / T3 and has none under ONLY; a signal unit with an own exit mark keeps it under OPP / T2 / T3 and drops it under ONLY; in a pair unit the opposite mark of B is dropped under ONLY.", "",
              "| frame | units |", "|---|---|"]
        for fid in sorted(fc):
            L.append("| %s | %d |" % (fid, fc[fid]))
        L.append("")
    # ---- counts
    L += ["## Counts", ""]
    roles = ["pair"] if pairs else ["signal", "direction", "zone"]
    if pairs:
        per_role = {"pair": len(units)}
        L += ["Pair setups (one signal entry of B x one direction entry of A, A and B different indicators): %d. Units: %d on %d charts." % (res["n_pair_setups"], len(units), len(charts)), ""]
    else:
        per_role = {r: sum(sum(c.values()) for k, c in res["spec_counts"].items() if k.split("|")[1] == r) for r in roles}
    L += _table([(r, per_role[r]) for r in roles] + [("total", len(units))], ["role", "units"]) + [""]
    inds = sorted({k[0] for k in table})
    rows = []
    for ind in inds:
        cells = [sum(v for (i, r, tf), v in table.items() if i == ind and tf == b and r != "filter") for b in bs]
        rows.append([ind] + cells + [sum(cells)])
    L += _table(rows + [["total"] + [sum(1 for u in units if u.tf == b) for b in bs] + [len(units)]], ["indicator" + (" (B, the signal)" if pairs else "")] + list(bs) + ["total"]) + [""]
    if pairs:
        rows = [[ind] + [sum(v for (i, r, tf), v in table.items() if i == ind and tf == b and r == "filter") for b in bs] for ind in inds]
        L += _table(rows, ["indicator (A, the filter)"] + list(bs)) + [""]
    else:
        rows = []
        for ind in inds:
            rows.append([ind] + [sum(v for (i, r, tf), v in table.items() if i == ind and r == role) for role in roles])
        L += _table(rows, ["indicator"] + roles) + [""]
    cc = res["chart_counts"]
    L += ["Exact units per chart by bar size: " + ", ".join("%s %s" % (b, "/".join(sorted({str(v) for (s_, t_), v in cc.items() if t_ == b}, key=int)) or "0") for b in bs) + " (a range of values = charts differ, e.g. an indicator that cannot run on a bar size or a chart that lacks a variant); total %d units." % len(units), ""]
    nch = {b: sum(1 for _, t in charts if t == b) for b in bs}
    L += ["Charts per bar size: " + ", ".join("%s %d" % (b, nch[b]) for b in bs) + " (total %d); units per chart (mean) %.1f" % (len(charts), len(units) / max(len(charts), 1)), ""]
    # ---- per indicator
    L += ["## Per indicator: listed and not listed", ""]
    nl = {}
    for x in res["not_listed"]:
        nl.setdefault(x["indicator"], []).append(x)
    uses_vol = []
    for ind in sorted({s.indicator for s in res["specs"]} | set(nl)):
        L += ["### %s" % ind, ""]
        for sp in [s for s in res["specs"] if s.indicator == ind]:
            sc = res["spec_counts"].get(sp.key, {})
            n = sum(sc.values())
            bsz = sorted(sc, key=BAR_SIZES.index)
            L += ["- LISTED %s '%s': %d units on %s. %s" % (sp.role, sp.label, n, ", ".join(bsz) if bsz else "no bar size of this group", "; ".join(sp.notes))]
        for x in nl.get(ind, []):
            L += ["- NOT LISTED %s: %s" % (x["item"], x["reason"])]
        if ind in DAILY_ONLY:
            L += ["- NOT LISTED on M15, H1, H4: roles.py bar_sizes: %s" % roles_mod.ROLES[ind]["bar_sizes"]["allowed"]]
        L += [""]
    for ind in sorted(roles_mod.ROLES):
        try:
            if E.indicator_uses_volume(ind, {}):
                uses_vol.append(ind)
        except Exception:                                                  # noqa: BLE001
            pass
    L += ["## Volume (D6)", "", "Units of indicators that use volume are listed as they are; the engine feeds the export's tick volume bar for bar. Indicators using volume at their published settings: %s." % (", ".join(uses_vol) or "none"), ""]
    # ---- warm-up
    L += ["## Warm-up bars per indicator and bar size (roles.test_warmup, index of the last bar that does not count)", ""]
    rows = []
    for (ind, tf, vl), w in sorted(res["warmups"].items(), key=lambda kv: (kv[0][0], BAR_SIZES.index(kv[0][1]), kv[0][2])):
        rows.append([ind, tf, vl or "-", w])
    L += _table(rows, ["indicator", "bar size", "variant", "warm-up"]) + [""]
    # ---- duplicates
    if res["n_dup"]:
        L += ["## Same unit twice (D7 i)", "", "%d unit(s) were left out because an identical unit (same entry, exit block and component) is already listed on the chart; first ones:" % res["n_dup"], ""]
        L += ["- %s: %s" % (x["item"], x["reason"]) for x in res["not_listed"] if x["reason"].startswith("same unit")][:20] + [""]
    # ---- readings of the lead (H2) and open points
    L += ["## Readings of the lead (mine, not the owner's words)", ""]
    inds_here = {sp.indicator for sp in res["all_specs"]}
    R_ = []
    if "alphatrend" in inds_here:
        R_.append("alphatrend zone unit: a candle above the line = long, a candle below the line = short.")
    if "sr_logreg" in inds_here:
        R_.append("sr_logreg, three zone units: support retest = long, support break = short, resistance retest = short, resistance break = long; unit 1 uses all four events, unit 2 the retests only, unit 3 the breaks only (run log D-134 (d), D-141).")
    if "pattern_scan" in inds_here:
        R_.append("pattern_scan frame OWN: the stop is the stop line as drawn (bull_stop_adj for a long, bear_stop_adj for a short), the target is the first target (bull_target / bear_target). The pattern extreme without buffer (bull_stop / bear_stop) and the second target (bull_target2 / bear_target2) are not used.")
        R_.append("pattern_scan: the four per-pattern pairs (flag PAIRED_BY_NAME) are kept as separate signal units.")
        R_.append("Open point of the per-pattern units under frame OWN: when two patterns of one direction complete on the same bar the numeric levels belong to the first in the alert order (roles.py); the rehearsal counts these bars per chart (file rehearsal_pattern_overlap.csv).")
    if "pro_scalper" in inds_here:
        R_.append("pro_scalper: the DERIVED entries (first bar of the latched state) are kept. The LASTING entries (a mark drawn on every bar while the latched state holds) are NOT listed as signal units: a mark that stays on is a state, not a new signal; its first bar is the listed signal unit (the *_start keys) and its lasting state is the listed direction unit; read bar by bar it would re-enter on the bar after a stop while no new signal has appeared. The same rule holds for any signal entry flagged LASTING.")
    R_.append("Direction setups found 'same as' a signal unit are listed once (the signal unit); the pairs are written into the list's header (same_as_pairs) and the rehearsal checks every pair on every chart of the list (file rehearsal_same_as.csv, one row per pair and chart where they differ).")
    R_.append("The zone of a trade is the zone of its fill time, the close time of the signal bar.")
    L += ["- " + x for x in R_] + [""]
    qs = list(dict.fromkeys(res["questions"]))
    L += ["## Open questions for the lead", ""]
    L += ["%d. QUESTION: %s" % (i + 1, q) for i, q in enumerate(qs)] or ["none"]
    L += ["", "## Charts", ""]
    by = {}
    for s, t in charts:
        by.setdefault(s, []).append(t)
    L += ["%s: %s" % (s, " ".join("%s (%d)" % (t, res["chart_counts"].get((s, t), 0)) for t in by[s])) for s in sorted(by)]
    if res.get("no_history"):
        L += ["", "Not listed, no qualifying year in the zone-1 history of the bar size (run log D-034; such a chart could only give error rows): " + ", ".join("%s %s" % x for x in sorted(res["no_history"]))]
    return "\n".join(L) + "\n"


def discovery_history_exists(symbol: str, tf: str) -> bool:
    """D-034: False when no calendar year of the chart qualifies in the zone-1 (discovery) preparation of the bar size. Reads zone-1 bars only; no indicator, no trade."""
    from research.p3_search import harness as H
    from . import data as DATA
    try:
        DATA.prepare(symbol, tf)
    except H.NoHistory:
        return False
    return True


# ---------------------------------------------------------------------------------------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Write the unit list of a level and its companion text (nothing is frozen, no marker is opened).")
    ap.add_argument("--level", required=True, choices=LEVELS)
    ap.add_argument("--group", required=True, choices=("A", "B"))
    ap.add_argument("--addendum-id", required=True)
    ap.add_argument("--out", required=True, help="folder for units_<ID>.json and units_<ID>.md")
    ap.add_argument("--tf", default=None, choices=BAR_SIZES, help="only the charts of this bar size (one list per group and bar size)")
    ap.add_argument("--sides", default="both", choices=SIDES, help="both (default, today's lists byte for byte) | long | short: only that side opens trades; the opposite mark closes an open trade at its close and opens nothing")
    ap.add_argument("--frames", default="base", choices=FR.SETS, help="base (default: frame F15_OPP, plus OWN where it applies: today's lists byte for byte) | rest (the other 44 frames of D-145) | all (both) | struct (the four structure frames XS5 / XS50)")
    ap.add_argument("--entry", default="signal_close", choices=("signal_close", "pullback"), help="signal_close (default: fill at the close of the signal bar, today's lists byte for byte) | pullback (Part P)")
    ap.add_argument("--pb-level", type=float, default=0.5, help="pullback: level as a share of the signal candle's range from its extreme (default 0.5 = the middle)")
    ap.add_argument("--pb-wait", type=int, default=5, help="pullback: waiting window in candles after the signal candle (default 5)")
    ap.add_argument("--pb-trigger", default="close_back", choices=("close_back", "touch"), help="pullback: close_back (default) | touch (limit order at the level)")
    ap.add_argument("--htf-filter", action="store_true", help="level pairs only: the direction filter A is computed on the next larger bar size (M15 -> H1, H1 -> H4, H4 -> D1); D1 charts are left out")
    ap.add_argument("--settings", default="default", choices=SETTINGS, help="default (the published settings; the list is byte for byte as without this option) | grid (level alone only: the settings grid of EDGE2-SETTINGS.md; writes settings_<ID>.csv)")
    ap.add_argument("--track", default=None, choices=("long", "recent"), help="only the instruments of this history track (their zones differ)")
    a = ap.parse_args(argv)
    try:
        em_arg = {"mode": "pullback", "level": a.pb_level, "wait": a.pb_wait, "trigger": a.pb_trigger} if a.entry == "pullback" else None
        res = make_level(a.level, a.group, a.addendum_id, only_tf=a.tf, only_track=a.track, sides=a.sides, frames=a.frames, has_history=discovery_history_exists, entry_mode=em_arg, htf_filter=a.htf_filter, settings=a.settings)
    except MakeLevelError as e:
        print("make_level: %s" % e, file=sys.stderr)
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pj, pm = out / ("units_%s.json" % a.addendum_id), out / ("units_%s.md" % a.addendum_id)
    pj.write_bytes(res["json_text"].encode("utf-8"))
    pm.write_bytes(res["md_text"].encode("utf-8"))
    if res.get("settings_csv") is not None:
        (out / ("settings_%s.csv" % a.addendum_id)).write_bytes(res["settings_csv"].encode("utf-8"))
    sha = hashlib.sha256(pj.read_bytes()).hexdigest()
    print("units %d  charts %d  %s" % (len(res["units"]), len(res["charts"]), pj))
    print("sha256 %s" % sha)
    print(pm)
    return 0


if __name__ == "__main__":
    sys.exit(main())
