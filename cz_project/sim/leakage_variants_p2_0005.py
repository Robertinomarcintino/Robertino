"""P2-0005: leakage tests (a) future perturbation and (b) HTF close of sim/leakage_tests.py, run on the
fastsim configs with each appended variant parameter switched on (and all together), plus the leaky-HTF
negative control.  -> runs/P2-0005/leakage.json     (python -I sim/leakage_variants.py)"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leakage_tests as lt

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0005")


def main():
    fs, sl = lt._fs()
    allp = {f: sl.pick(f) for f in ("hourly", "5min")}
    picks = [[p for p in allp[f] if p["cls"] == cls][0] for f, cls in
             (("hourly", "currencies"), ("hourly", "crypto"), ("hourly", "indices"), ("hourly", "us_stocks"),
              ("5min", "currencies"), ("5min", "us_stocks"))]
    nw = dict(script_entry_on=0, cooldown=5, sig_mom_thr=2.0)
    cfgs = [("E3 (G1)", fs.Config(e3_on=1, **nw)),
            ("E4 (G1)", fs.Config(e4_on=1, **nw)),
            ("E8 (G1)", fs.Config(e8_on=1, **nw)),
            ("stop_mode=2 + exit_mode=1", fs.Config(stop_mode=2, exit_mode=1)),
            ("exit_mode=2", fs.Config(exit_mode=2)),
            ("all_on", fs.Config(e3_on=1, e4_on=1, e8_on=1, sig_mom_thr=2.0, ema200_slope_thr=0.5, stop_mode=2, exit_mode=1,
                                 pyr_gate=1, lock_after_r=2.0))]
    results = []
    for p in picks:
        case = sl.build_case(p, cap=30000)
        S = sl.fast_series(case, fs)
        for cname, cfg in cfgs:
            r = {"series": f"{p['freq']}:{p['cls']}:{case['ticker']}", "config": cname, "bars": int(S.n)}
            r["a_future_perturbation"] = lt.test_a_fast(S, cfg)
            r["b_htf_close"] = lt.test_b_fast(S, cfg)
            r["passed"] = bool(r["a_future_perturbation"]["passed"] and r["b_htf_close"]["passed"])
            results.append(r)
            print(r["series"], cname, "PASS" if r["passed"] else "FAIL", r["a_future_perturbation"]["trades_in_series"], flush=True)
    case = sl.build_case(picks[0], cap=30000)
    Sl = sl.fast_series(case, fs, htf_leak=True)
    ca, cb = lt.test_a_fast(Sl, cfgs[5][1], n_samples=40), lt.test_b_fast(Sl, cfgs[5][1])
    ctrl = {"a_detects_leak": not ca["passed"], "b_detects_leak": not cb["passed"]}
    out = {"cells": results, "negative_control_leaky_htf": ctrl,
           "passed": bool(all(r["passed"] for r in results) and ctrl["a_detects_leak"] and ctrl["b_detects_leak"])}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "leakage.json"), "w"), indent=1)
    print("negative control", ctrl, "ALL PASSED" if out["passed"] else "FAILED")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
