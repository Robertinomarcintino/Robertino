# -*- coding: utf-8 -*-
"""DEV-2N (D-186 follow-up, PLAN 6 P4): the parameter neighbours of DEV-2 V2, as one engine list.

V2 = USDJPY 1-hour buys, nw_rqk (bandwidth 16, rel_weight 8, start_bar 25, lag 2) crossing, entry at the signal close, first
stop 1.5 x ATR(14), after a candle's high reaches fill + 1.0 R the stop goes to fill + 0.5 R from the next candle, closed at
the close of the crossing-under candle. Neighbours by sim/proof.enumerate_neighbours (the PLAN's P4 function, default step
+-15 %; whole numbers move by round(|value x 0.15|), at least 1): one parameter at a time, down and up.
  C0  = DEV-2 V2 itself (same unit id); a control: its trades must equal P3-0278's V2; not judged as a neighbour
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
from research.p3_exact_audit import dev2_lists as D2       # noqa: E402
from sim import proof as PR                                # noqa: E402

LIST_ID = "DEV2N-USDJPY-H1"
V2_ID = "S8034a3e66d49|USDJPY|H1"
BASE = {"bandwidth": 16.0, "rel_weight": 8.0, "start_bar": 25, "lag": 2, "atr_len": 14, "stop_mult": 1.5, "trigger_r": 1.0, "lock_r": 0.5}
IND_KEYS = ("bandwidth", "rel_weight", "start_bar", "lag")


def unit_dict(p: dict) -> dict:
    d = D2.unit_dict(float(p["trigger_r"]), float(p["lock_r"]))
    d = copy.deepcopy(d)
    comp = d["components"][0]
    ind = {k: p[k] for k in IND_KEYS if p[k] != BASE[k]}
    comp["params"] = {"bandwidth": float(p["bandwidth"]), **{k: v for k, v in ind.items() if k != "bandwidth"}}
    comp["warmup"] = int(p["start_bar"]) + 1
    st = d["exit"]["stop"]
    st["atr_len"] = int(p["atr_len"])
    st["mult"] = float(p["stop_mult"])
    return d


def neighbours() -> list:
    return PR.enumerate_neighbours(BASE)


def build() -> dict:
    units, names, nb_params = [], {}, {}
    u0 = U.Unit.from_dict(D2.unit_dict(1.0, 0.5))
    u0.validate(check_indicators=True)
    if u0.unit_id != V2_ID:
        raise SystemExit("C0 is not DEV-2 V2: %s" % u0.unit_id)
    units.append(u0.to_dict(with_hash=True))
    names[u0.unit_id] = "C0 V2 itself"
    for k, nb in enumerate(neighbours(), start=1):
        u = U.Unit.from_dict(unit_dict(nb["params"]))
        u.validate(check_indicators=True)
        if u.unit_id in names:
            raise SystemExit("neighbour %s %s equals another unit" % (nb["param"], nb["direction"]))
        units.append(u.to_dict(with_hash=True))
        names[u.unit_id] = "N%d %s %s %s" % (k, nb["param"], nb["direction"], nb["value"])
        nb_params[u.unit_id] = {"param": nb["param"], "direction": nb["direction"], "value": nb["value"]}
    return {"schema": "p3_exact_units/1", "list_id": LIST_ID, "addendum": LIST_ID, "level": "dev2n", "group": "USDJPY", "bar_size": "H1",
            "settings": "DEV-2N parameter neighbours of DEV-2 V2 (library/exact/DEV2N.md)", "sides": "long", "frames": "base", "history_track": "all bars of the exact period",
            "variant_names": names, "neighbours": nb_params, "n_units": len(units), "units": units}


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
