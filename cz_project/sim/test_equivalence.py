"""A. Equivalence of sim/fastsim.py with sim/replica.py at the default config, zero_vol_mode = 0.
Series are picked deterministically (stooq_loader.pick: alphabetical first N per class with >= 3000
bars).  Run:  python -I -m sim.test_equivalence   (from cz_project/)   -> runs/P2-0002/equivalence.json
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import fastsim as fs
from sim import stooq_loader as sl
from sim.replica import Config as RC, SymInfo, run_replica

OUT = os.environ.get("CZ_OUT_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0002")


def replica_trades(case):
    df, h = case["df"], case["htf"]
    bars = pd.DataFrame({"time": sl.to_ns(df.ts) // 10**9, "open": df.open, "high": df.high, "low": df.low,
                         "close": df.close, "volume": df.volume})
    hd = pd.DataFrame({"time": sl.to_ns(h.ts) // 10**9, "open": h.open, "high": h.high, "low": h.low, "close": h.close})
    sym = SymInfo(ticker=case["ticker"], type=case["type"], mintick=case["tick"])
    tr, info = run_replica(bars, hd, RC(), sym)
    return tr, info


def compare(rep: pd.DataFrame, fast: np.ndarray):
    if len(rep) == 0:
        return dict(n_replica=0, n_fast=int(len(fast)), equal=len(fast) == 0, max_rel_price_diff=0.0, mismatches=0)
    rep = rep.copy()
    rep["unit"] = rep["unit_id"].str.extract(r"UNIT_(\d)").astype(int)
    rep = rep.sort_values(["exit_idx", "entry_idx", "unit"]).reset_index(drop=True)
    out = dict(n_replica=int(len(rep)), n_fast=int(len(fast)))
    if len(rep) != len(fast):
        out.update(equal=False, mismatches=-1, max_rel_price_diff=float("nan"))
        return out
    f = pd.DataFrame(fast, columns=fs.TRADE_COLS)
    bad = np.zeros(len(f), dtype=bool)
    bad |= f["entry_idx"].to_numpy() != rep["entry_idx"].to_numpy()
    bad |= f["exit_idx"].to_numpy() != rep["exit_idx"].to_numpy()
    bad |= f["direction"].to_numpy() != np.where(rep["direction"] == "long", 1, -1)
    bad |= f["unit"].to_numpy() != rep["unit"].to_numpy()
    first = rep["unit"].to_numpy() == 1
    gmap = {"C": 1, "B": 2, "A": 3, "A+": 4}
    rg = rep["grade"].map(gmap).to_numpy(dtype=float)
    bad |= first & (f["grade"].to_numpy() != np.where(first, rg, 0))
    bad |= f["sig_idx"].to_numpy() != f["entry_idx"].to_numpy() - 1   # next-bar-open entries
    dp = np.maximum(np.abs(f["entry_px"] / rep["entry_price"] - 1), np.abs(f["exit_px"] / rep["exit_price"] - 1)).to_numpy()
    dr = np.abs(f["risk"] / rep["risk_per_unit"] - 1).to_numpy()
    bad |= dp > 1e-9
    bad |= dr > 1e-9
    first_multi = None
    if bad.any():   # is the first differing trade part of a multi-unit position? (avgEp quantity weights)
        k0 = int(np.flatnonzero(bad)[0])
        ent = rep["entry_idx"].to_numpy()
        ext = rep["exit_idx"].to_numpy()
        same_pos = (ext == ext[k0])
        first_multi = bool(same_pos.sum() > 1)
    out.update(equal=bool(not bad.any()), first_diff_in_multi_unit_position=first_multi, mismatches=int(bad.sum()), max_rel_price_diff=float(np.nanmax(dp)),
               max_rel_risk_diff=float(np.nanmax(dr)), first_bad=[int(x) for x in np.flatnonzero(bad)[:5]],
               n_pyramid_units=int((rep["unit"] > 1).sum()))
    return out


def main():
    rows = []
    for freq in ("hourly", "5min"):
        for p in sl.pick(freq):
            t0 = time.time()
            case = sl.build_case(p)
            rep, info = replica_trades(case)
            S = sl.fast_series(case, fs)
            fast = S.run(fs.Config())
            res = compare(rep, fast)
            res.update(freq=freq, cls=p["cls"], ticker=case["ticker"], member=p["member"], bars=int(len(case["df"])),
                       htf_bars=int(len(case["htf"])), tick=case["tick"], seconds=round(time.time() - t0, 1))
            rows.append(res)
            print(freq, p["cls"], case["ticker"], res["n_replica"], res["n_fast"], "EQUAL" if res["equal"] else "DIFF", flush=True)
    os.makedirs(OUT, exist_ok=True)
    summ = dict(series=len(rows), passed=sum(r["equal"] for r in rows), failed=sum(not r["equal"] for r in rows),
                config="fastsim.Config() defaults == script defaults, zero_vol_mode=0 (REF)",
                tolerance="entry/exit bar idx, direction, grade, unit exact; fills & risk rel 1e-9", rows=rows)
    json.dump(summ, open(os.path.join(OUT, "equivalence.json"), "w"), indent=1)
    print("passed", summ["passed"], "of", summ["series"])
    return 0 if summ["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
