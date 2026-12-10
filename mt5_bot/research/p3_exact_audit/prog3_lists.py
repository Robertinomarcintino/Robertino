# -*- coding: utf-8 -*-
"""PROG-3 lists (D-191, O-250; library/exact/PROG3.md): one engine list per track, each holding its candidates and, for EVERY
candidate, its PLAN 6 P4 parameter neighbours (sim/proof.enumerate_neighbours, step +-15 %; whole numbers by
round(|value x 0.15|), at least 1), so that whichever candidate zone 1 chooses has its neighbours in the same run.

Base rule of every nw_rqk candidate = DEV-2 V2: nw_rqk (bandwidth 16, rel_weight 8, start_bar 25, lag 2) crossing (narrow
estimate over the main one = buy, under = sell), fill at the signal close, first stop 1.5 x ATR(14), after a candle's
high (low for a sell) reaches fill +- 1.0 R the stop goes to fill +- 0.5 R from the next candle, closed at the close of
the opposite crossing candle.

  DEV3-USDJPY-H1  C0 = V2 itself (control, trades must equal P3-0278) and F1..F6 = V2 with its buys kept only while a
                  daily trend state (last CLOSED daily candle) is up:
                  F1 nw_rqk daily slope (rate_state, bandwidth 16; DEV-1's filter), F2..F4 close above the close
                  120 / 60 / 20 daily candles earlier, F5 / F6 close above the simple average of the last 200 / 50 closes
  GOLD1-XAUUSD    G1 V2 unchanged on H1 (buys); G2 G1 + daily momentum-120 filter; G3 H1 both sides + filter (sells only
                  while the daily state is down); G4 H4 buys + filter; G5 H4 both sides + filter; G6 G2 inside the day:
                  signal candles opening 01:00..20:00 (server clock) only, and every position closed at the close of
                  the 22:00 candle (no night held, no swap)
  COCOA1-D1       K1 V2 rule on daily candles, buys; K2 both sides; K3 both sides + momentum-120 state of the same
                  daily candles; K4 supertrend (10, 3.0) flips both sides, first stop 1.5 x ATR(14), then the stop
                  follows the supertrend line, closed at the close of the opposite flip
Values are the lead's (O-249 / O-250 delegation), fixed before any of these units is run.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.p3_exact import units as U                   # noqa: E402
from sim import proof as PR                                # noqa: E402

V2_ID = "S8034a3e66d49|USDJPY|H1"
NW_BASE = {"bandwidth": 16.0, "rel_weight": 8.0, "start_bar": 25, "lag": 2, "atr_len": 14, "stop_mult": 1.5, "trigger_r": 1.0, "lock_r": 0.5}
ST_BASE = {"periods": 10, "multiplier": 3.0, "atr_len": 14, "stop_mult": 1.5}
TRACKS = ("DEV3-USDJPY-H1", "GOLD1-XAUUSD", "COCOA1-D1")
FIXED = {"DEV3B-USDJPY-H1": "DEV3-USDJPY-H1", "GOLD1B-XAUUSD": "GOLD1-XAUUSD", "COCOA1B-D1": "COCOA1-D1"}   # PROG-3B (D-193): same candidates, exit fixed
RAW_EXITS = [{"comp": "a", "key": "bearish_cross", "closes": "long"}, {"comp": "a", "key": "bullish_cross", "closes": "short"}]


# ------------------------------------------------------------------------------------------------------------------ pieces
def nw_comp(p: dict) -> dict:
    """The V2 signal component; only parameters that differ from the indicator's own defaults besides bandwidth are written
    (so that V2 itself keeps its unit id)."""
    params = {"bandwidth": float(p["bandwidth"])}
    for k in ("rel_weight", "start_bar", "lag"):
        if p[k] != NW_BASE[k]:
            params[k] = p[k]
    return {"name": "a", "indicator": "nw_rqk", "role": "signal", "keys": ["bullish_cross", "bearish_cross"], "params": params, "tf": None, "warmup": int(p["start_bar"]) + 1}


def filt_comp(kind: str, length, tf) -> dict:
    """The trend state component 'b' (direction role)."""
    if kind == "nw":
        return {"name": "b", "indicator": "nw_rqk", "role": "direction", "keys": ["rate_state"], "params": {"bandwidth": float(length)}, "tf": tf, "warmup": 26}
    if kind in ("mom", "sma"):
        return {"name": "b", "indicator": "trend_state", "role": "direction", "keys": ["state"], "params": {"mode": "momentum" if kind == "mom" else "sma", "length": int(length)},
                "tf": tf, "warmup": int(length) + (1 if kind == "mom" else 0)}
    raise ValueError(kind)


def lock_stop(p: dict) -> dict:
    st = {"mode": "breakeven", "atr_len": int(p["atr_len"]), "mult": float(p["stop_mult"]), "trigger_r": float(p["trigger_r"])}
    if float(p["lock_r"]):
        st["lock_r"] = float(p["lock_r"])
    return st


MARKS_LONG = {"op": "marks", "comp": "a", "long_key": "bullish_cross", "short_key": "bearish_cross"}


def nw_unit(inst: str, tf: str, p: dict, sides: str = "long", filt: tuple = None, intraday: bool = False, fix: bool = False) -> dict:
    """filt = (kind, length, tf of the state: 'D1' or None = the chart's own candles).
    fix (PROG-3B, D-193): a gated unit closes at the close of EVERY opposite crossing, as PROG3.md says. The engine takes the
    opposite-signal exit from the (gated) entry events, so without this a filter that blocks sells also blocked the exits of
    buys (PROG-3 lists, runs P3-0284 .. P3-0286). The raw crossings are added as own exits (at the close); units with no
    gate are unchanged (same unit ids)."""
    comps = [nw_comp(p)]
    entry = MARKS_LONG
    htf = None
    if filt:
        kind, length, ftf = filt
        comps.append(filt_comp(kind, length, ftf))
        entry = {"op": "gate", "events": MARKS_LONG, "state": {"comp": "b", "key": "rate_state" if kind == "nw" else "state"}}
        htf = ftf
    ex = {"sides": sides, "opposite_exits": True, "own_exits": [], "state_exits": [], "max_bars": 0, "stop": lock_stop(p), "target": {"mode": "none"}}
    if intraday:
        if sides != "long":
            raise ValueError("the intraday window gates longs only")
        comps.append({"name": "w", "indicator": "clock", "role": "direction", "keys": ["window"], "params": {"hour": 0, "days": "all", "start": 1, "end": 21}, "tf": None, "warmup": 0})
        comps.append({"name": "x", "indicator": "clock", "role": "own_exit", "keys": ["at"], "params": {"hour": 22, "days": "all"}, "tf": None, "warmup": 0})
        entry = {"op": "gate", "events": entry, "state": {"comp": "w", "key": "window"}}
        ex["own_exits"] = [{"comp": "x", "key": "at", "closes": "both"}]
    if fix and (filt or intraday):
        ex["own_exits"] = [e for e in RAW_EXITS if sides == "both" or e["closes"] == "long"] + ex["own_exits"]
    return {"instrument": inst, "tf": tf, "htf": htf, "htf_align": "close", "fill_at": "signal_close", "components": comps, "entry": entry, "exit": ex}


def st_unit(inst: str, tf: str, p: dict) -> dict:
    comps = [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell", "up_line", "dn_line"],
              "params": {"periods": int(p["periods"]), "multiplier": float(p["multiplier"])}, "tf": None, "warmup": int(p["periods"]) + 1}]
    entry = {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}
    ex = {"sides": "both", "opposite_exits": True, "own_exits": [], "state_exits": [], "max_bars": 0,
          "stop": {"mode": "trail_band", "comp": "a", "long_key": "up_line", "short_key": "dn_line", "init": {"atr_len": int(p["atr_len"]), "mult": float(p["stop_mult"])}},
          "target": {"mode": "none"}}
    return {"instrument": inst, "tf": tf, "htf": None, "htf_align": "close", "fill_at": "signal_close", "components": comps, "entry": entry, "exit": ex}


# ------------------------------------------------------------------------------------------------------------------ candidates
def candidates(track: str) -> list:
    """[(name, base params, builder(params) -> unit dict)]; the base params are what P4 moves."""
    fix = track in FIXED
    track = FIXED.get(track, track)
    out = []
    if track == "DEV3-USDJPY-H1":
        out.append(("C0", dict(NW_BASE), lambda p: nw_unit("USDJPY", "H1", p, fix=fix)))
        for name, kind, length in (("F1", "nw", 16.0), ("F2", "mom", 120), ("F3", "mom", 60), ("F4", "mom", 20), ("F5", "sma", 200), ("F6", "sma", 50)):
            base = dict(NW_BASE, filter_len=length)
            out.append((name, base, (lambda kind: lambda p: nw_unit("USDJPY", "H1", p, filt=(kind, p["filter_len"], "D1"), fix=fix))(kind)))
    elif track == "GOLD1-XAUUSD":
        F = dict(NW_BASE, filter_len=120)
        out.append(("G1", dict(NW_BASE), lambda p: nw_unit("XAUUSD", "H1", p, fix=fix)))
        out.append(("G2", dict(F), lambda p: nw_unit("XAUUSD", "H1", p, filt=("mom", p["filter_len"], "D1"), fix=fix)))
        out.append(("G3", dict(F), lambda p: nw_unit("XAUUSD", "H1", p, sides="both", filt=("mom", p["filter_len"], "D1"), fix=fix)))
        out.append(("G4", dict(F), lambda p: nw_unit("XAUUSD", "H4", p, filt=("mom", p["filter_len"], "D1"), fix=fix)))
        out.append(("G5", dict(F), lambda p: nw_unit("XAUUSD", "H4", p, sides="both", filt=("mom", p["filter_len"], "D1"), fix=fix)))
        out.append(("G6", dict(F), lambda p: nw_unit("XAUUSD", "H1", p, filt=("mom", p["filter_len"], "D1"), intraday=True, fix=fix)))
    elif track == "COCOA1-D1":
        F = dict(NW_BASE, filter_len=120)
        out.append(("K1", dict(NW_BASE), lambda p: nw_unit("Cocoa", "D1", p, fix=fix)))
        out.append(("K2", dict(NW_BASE), lambda p: nw_unit("Cocoa", "D1", p, sides="both", fix=fix)))
        out.append(("K3", dict(F), lambda p: nw_unit("Cocoa", "D1", p, sides="both", filt=("mom", p["filter_len"], None), fix=fix)))
        out.append(("K4", dict(ST_BASE), lambda p: st_unit("Cocoa", "D1", p)))
    else:
        raise ValueError(track)
    return out


def build(track: str) -> dict:
    units, names, roles = [], {}, {}

    def add(d: dict, name: str, role: dict):
        u = U.Unit.from_dict(d)
        u.validate(check_indicators=True)
        if u.unit_id in names:
            raise SystemExit("%s: %s equals %s" % (track, name, names[u.unit_id]))
        units.append(u.to_dict(with_hash=True))
        names[u.unit_id] = name
        roles[u.unit_id] = role
        return u.unit_id

    for cname, base, make in candidates(track):
        is_control = cname == "C0"
        cid = add(make(base), cname, {"role": "control" if is_control else "candidate", "candidate": cname})
        if FIXED.get(track, track) == "DEV3-USDJPY-H1" and is_control and cid != V2_ID:
            raise SystemExit("C0 is not DEV-2 V2: %s" % cid)
        if is_control:
            continue
        for k, nb in enumerate(PR.enumerate_neighbours(base), start=1):
            add(make(nb["params"]), "%s-N%d %s %s %s" % (cname, k, nb["param"], nb["direction"], nb["value"]),
                {"role": "neighbour", "candidate": cname, "param": nb["param"], "direction": nb["direction"], "value": nb["value"]})
    return {"schema": "p3_exact_units/1", "list_id": track, "addendum": track, "level": "prog3", "group": track.split("-")[1], "bar_size": "mixed",
            "settings": "PROG-3 %s (library/exact/PROG3.md)" % track, "sides": "see units", "frames": "base", "history_track": "all bars of the exact period",
            "variant_names": names, "roles": roles, "n_units": len(units), "units": units}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", required=True, choices=TRACKS + tuple(FIXED))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    h = build(a.track)
    text = json.dumps(h, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    p = Path(a.out) / ("units_%s.json" % a.track)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    cands = {v: k for k, v in h["variant_names"].items() if h["roles"][k]["role"] != "neighbour"}
    print(json.dumps({"list": str(p), "n_units": h["n_units"], "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "candidates": cands}, indent=1))


if __name__ == "__main__":
    main()
