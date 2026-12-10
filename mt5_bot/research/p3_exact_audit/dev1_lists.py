# -*- coding: utf-8 -*-
"""DEV-1 (D-183, O-249): the six USDJPY 1-hour buy units of library/exact/DEV1.md, written as one engine list.

Every value is the lead's (O-249 gives him free hands). Base = RECENT-1 unit Sfb0305349014|USDJPY|H1: buy at the close of the
1-hour candle where the narrow kernel estimate crosses over the main one (nw_rqk, bandwidth 16); stop 1.5 x ATR(14); the
long closes at the next open after the narrow estimate crosses under; no target. Variants:
  filter  F0 none | F1 buy events only while the DAILY kernel estimate (nw_rqk bandwidth 16 on D1, closed daily bars) rises
  exit    X0 as tested | X1 target 2 R | X2 stop moved to the fill price after a bar reached fill + 1 R
With F1 the crossing-under exit is kept by an own exit (a gated event list would drop it while the daily state is up).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.p3_exact import units as U   # noqa: E402

LIST_ID = "DEV1-USDJPY-H1"
BASE_ID = "Sfb0305349014|USDJPY|H1"


def _signal():
    return {"name": "a", "indicator": "nw_rqk", "role": "signal", "keys": ["bullish_cross", "bearish_cross"], "params": {"bandwidth": 16.0}, "tf": None, "warmup": 26}


def _daily():
    return {"name": "b", "indicator": "nw_rqk", "role": "direction", "keys": ["rate_state"], "params": {"bandwidth": 16.0}, "tf": "D1", "warmup": 26}


MARKS = {"op": "marks", "comp": "a", "long_key": "bullish_cross", "short_key": "bearish_cross"}
STOP_ATR = {"mode": "atr", "atr_len": 14, "mult": 1.5}
EXITS = {"X0": {"stop": STOP_ATR, "target": {"mode": "none"}},
         "X1": {"stop": STOP_ATR, "target": {"mode": "r_multiple", "r": 2.0}},
         "X2": {"stop": {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": 1.0}, "target": {"mode": "none"}}}


def unit_dict(f: str, x: str) -> dict:
    ex = {"sides": "long", "opposite_exits": True, "own_exits": [], "state_exits": [], "max_bars": 0, **EXITS[x]}
    d = {"instrument": "USDJPY", "tf": "H1", "htf": None, "htf_align": "close", "fill_at": "signal_close", "components": [_signal()], "entry": MARKS, "exit": ex}
    if f == "F1":
        d["htf"] = "D1"
        d["components"] = [_signal(), _daily()]
        d["entry"] = {"op": "gate", "events": MARKS, "state": {"comp": "b", "key": "rate_state"}}
        d["exit"] = dict(ex, own_exits=[{"comp": "a", "key": "bearish_cross", "closes": "long"}])
    return d


VARIANTS = [(f, x) for f in ("F0", "F1") for x in ("X0", "X1", "X2")]


def build() -> dict:
    units, names = [], {}
    for k, (f, x) in enumerate(VARIANTS, start=1):
        d = unit_dict(f, x)
        if (f, x) == ("F0", "X0"):
            d["setup_id"] = BASE_ID.split("|")[0]          # the id the RECENT-1 list gave these same rules (its trades are compared one to one)
        u = U.Unit.from_dict(d)
        u.validate(check_indicators=True)
        units.append(u.to_dict(with_hash=True))
        names[u.unit_id] = "V%d %s %s" % (k, f, x)
    if units[0]["unit_id"] != BASE_ID:
        raise SystemExit("V1 is not the RECENT-1 unit: %s" % units[0]["unit_id"])
    return {"schema": "p3_exact_units/1", "list_id": LIST_ID, "addendum": LIST_ID, "level": "dev1", "group": "USDJPY", "bar_size": "H1",
            "settings": "DEV-1 six variants (library/exact/DEV1.md)", "sides": "long", "frames": "base", "history_track": "all bars of the exact period",
            "variant_names": names, "n_units": len(units), "units": units}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    h = build()
    text = json.dumps(h, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
    p = Path(a.out) / ("units_%s.json" % LIST_ID)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print(json.dumps({"list": str(p), "n_units": h["n_units"], "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "variants": h["variant_names"]}, indent=1))


if __name__ == "__main__":
    main()
