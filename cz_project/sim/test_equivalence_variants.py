"""Extra equivalence: non-default settings that replica.py also implements (hourly series, 16).
-> runs/P2-0002/equivalence_variants.json"""
from __future__ import annotations

import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import fastsim as fs
from sim import stooq_loader as sl
from sim.replica import Config as RC, SymInfo, run_replica
from sim.test_equivalence import compare, OUT

# (name, replica kwargs, fastsim kwargs)
VARIANTS = [
    ("volume_base", dict(volume_mode="base"), dict(zero_vol_mode=1)),
    ("exit_on_flip_off", dict(exitOnFlip=False), dict(exit_flip=0)),
    ("pyramid_off", dict(enablePyramid=False), dict(pyr_on=0)),
    ("max_units_2", dict(maxUnits=2), dict(max_units=2)),
    ("wick_tol_1.0", dict(wickTolAtr=1.0), dict(wick_tol=1.0)),
    ("climax_off", dict(climaxTighten=False), dict(tr5=0)),
    ("ema_30_150", dict(emaFastLen=30, emaSlowLen=150), dict(ema_fast=30, ema_slow=150)),
    ("pctr_14_80_thr25", dict(shortLength=14, longLength=80, exhThreshold=25), dict(r_fast_len=14, r_slow_len=80, r_thr=25)),
    ("cooldown_5_noC", dict(signalCooldown=5, showGradeC=False), dict(cooldown=5, g_c=0)),
    ("chop_58", dict(chopIdxThresh=58.0), dict(chop_thr=58.0)),
    ("htf_pivot_4_3_zones10", dict(htfPivotLeft=4, htfPivotRight=3, maxZones=10), dict(htf_pivot_left=4, htf_pivot_right=3, max_zones=10)),
    ("atr_10_smooth", dict(atrLen=10, shortSmoothLen=4, longSmoothLen=5), dict(atr_len=10, r_fast_smooth=4, r_slow_smooth=5)),
]


def main():
    rows = []
    for p in sl.pick("hourly"):
        case = sl.build_case(p)
        df, h = case["df"], case["htf"]
        bars = pd.DataFrame({"time": sl.to_ns(df.ts) // 10**9, "open": df.open, "high": df.high, "low": df.low,
                             "close": df.close, "volume": df.volume})
        hd = pd.DataFrame({"time": sl.to_ns(h.ts) // 10**9, "open": h.open, "high": h.high, "low": h.low, "close": h.close})
        sym = SymInfo(ticker=case["ticker"], type=case["type"], mintick=case["tick"])
        S = sl.fast_series(case, fs)
        for name, rk, fk in VARIANTS:
            rep, _ = run_replica(bars, hd, RC(**rk), sym)
            res = compare(rep, S.run(fs.Config(**fk)))
            res.update(series=case["ticker"], variant=name)
            rows.append(res)
    summ = dict(runs=len(rows), equal=sum(r["equal"] for r in rows),
                not_equal=[(r["series"], r["variant"], r["mismatches"], r["first_diff_in_multi_unit_position"]) for r in rows if not r["equal"]],
                rows=rows)
    json.dump(summ, open(os.path.join(OUT, "equivalence_variants.json"), "w"), indent=1)
    print("equal", summ["equal"], "of", summ["runs"]); print(summ["not_equal"])


if __name__ == "__main__":
    main()
