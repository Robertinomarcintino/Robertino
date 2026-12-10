# -*- coding: utf-8 -*-
"""DEV-2 (O-249, after D-184): the USDJPY 1-hour buy units of library/exact/DEV2.md, written as one engine list.

Every value is the lead's (O-249 gives him free hands). Same signal, entry, first stop and crossing-under exit as DEV-1 V1
(buy at the close of the 1-hour candle where the narrow kernel estimate crosses over the main one, nw_rqk bandwidth 16;
first stop 1.5 x ATR(14); the long closes at the close of the candle where the narrow estimate crosses under; no target). Only the
stop after a good start changes: once a bar's high reaches fill + trigger x R, from the next bar the stop is fill + lock x R.
  C0  trigger 1.0, lock 0     = DEV-1 V3 (same unit id); a control: its trades must equal P3-0276's, it is not choosable
  V1  trigger 1.0, lock 0.25
  V2  trigger 1.0, lock 0.5
  V3  trigger 1.5, lock 0.5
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

from research.p3_exact import units as U                   # noqa: E402
from research.p3_exact_audit import dev1_lists as D1       # noqa: E402

LIST_ID = "DEV2-USDJPY-H1"
CONTROL_ID = "S0a93266e99a2|USDJPY|H1"                     # DEV-1 V3 (P3-0276)
VARIANTS = [("C0", 1.0, 0.0), ("V1", 1.0, 0.25), ("V2", 1.0, 0.5), ("V3", 1.5, 0.5)]


def unit_dict(trigger: float, lock: float) -> dict:
    st = {"mode": "breakeven", "atr_len": 14, "mult": 1.5, "trigger_r": trigger}
    if lock:
        st["lock_r"] = lock
    ex = {"sides": "long", "opposite_exits": True, "own_exits": [], "state_exits": [], "max_bars": 0, "stop": st, "target": {"mode": "none"}}
    return {"instrument": "USDJPY", "tf": "H1", "htf": None, "htf_align": "close", "fill_at": "signal_close", "components": [D1._signal()], "entry": D1.MARKS, "exit": ex}


def build() -> dict:
    units, names = [], {}
    for name, trig, lock in VARIANTS:
        u = U.Unit.from_dict(unit_dict(trig, lock))
        u.validate(check_indicators=True)
        units.append(u.to_dict(with_hash=True))
        names[u.unit_id] = "%s trigger %.2f lock %.2f" % (name, trig, lock)
    if units[0]["unit_id"] != CONTROL_ID:
        raise SystemExit("C0 is not the DEV-1 V3 unit: %s" % units[0]["unit_id"])
    if len(set(names)) != len(VARIANTS):
        raise SystemExit("two variants have the same unit id")
    return {"schema": "p3_exact_units/1", "list_id": LIST_ID, "addendum": LIST_ID, "level": "dev2", "group": "USDJPY", "bar_size": "H1",
            "settings": "DEV-2 locked-profit stop (library/exact/DEV2.md)", "sides": "long", "frames": "base", "history_track": "all bars of the exact period",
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
