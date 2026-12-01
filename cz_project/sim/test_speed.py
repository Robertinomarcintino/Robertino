"""C. Speed of fastsim after JIT warm-up on one 5-minute series.  -> runs/P2-0002/speed.json
cold = all indicator arrays recomputed for the run (worst case: every parameter that feeds an indicator
changed); warm = Series cache hit (only the njit state machine runs, typical inside a sweep where the
indicator parameters repeat)."""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import fastsim as fs
from sim import stooq_loader as sl

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0002")


def main():
    p = sl.pick("5min")[0]
    case = sl.build_case(p)
    S = sl.fast_series(case, fs)
    cfg = fs.Config()
    t0 = time.time()
    S.run(cfg)
    S.run(fs.Config(use_sr=0, pdw_mode=1, lvl_mode=1, m1_role=1, m2_role=1, m4_role=1))   # compile every path
    jit_seconds = time.time() - t0
    n = S.n
    reps = 20
    cold, warm = [], []
    for _ in range(reps):
        S._cache.clear()
        t = time.perf_counter()
        S.run(cfg)
        cold.append(time.perf_counter() - t)
    for _ in range(reps):
        t = time.perf_counter()
        S.run(cfg)
        warm.append(time.perf_counter() - t)
    rng = np.random.default_rng(5)
    rnd = [fs.random_config(rng, weekly=True) for _ in range(20)]
    for c in rnd:       # random configs (cold cache between runs)
        S._cache.clear()
    tr = []
    for c in rnd:
        S._cache.clear()
        t = time.perf_counter()
        S.run(c)
        tr.append(time.perf_counter() - t)
    res = dict(series=f"5min:{p['cls']}:{case['ticker']}", bars=int(n), numba=__import__("numba").__version__,
               jit_compile_and_first_runs_seconds=round(jit_seconds, 1),
               default_cold_seconds_median=float(np.median(cold)), default_cold_bars_per_second=float(n / np.median(cold)),
               default_warm_seconds_median=float(np.median(warm)), default_warm_bars_per_second=float(n / np.median(warm)),
               random_configs_cold_seconds_median=float(np.median(tr)), random_configs_cold_bars_per_second=float(n / np.median(tr)),
               backtests_per_hour_per_core_cold_default=float(3600 / np.median(cold)),
               note="single thread; 4 processes scale ~linearly (joblib)")
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "speed.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
