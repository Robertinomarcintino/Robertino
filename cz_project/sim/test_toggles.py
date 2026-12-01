"""D. Sanity for every parameter of fastsim.Config: move it away from its default (bool flip; lo and hi
bound; every category), run on the same 32 series as test_equivalence, and record whether the trade
list changed.  Dependent parameters are exercised in a context where they can matter (CONTEXT).
Only trade COUNTS and equality of trade lists are recorded.   -> runs/P2-0002/toggles.json"""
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

CONTEXT = {
    "pdw_tol": {"pdw_mode": 1}, "pdw_day": {"pdw_mode": 1}, "pdw_week": {"pdw_mode": 1},
    "lvl_type": {"lvl_mode": 1}, "lvl_tol": {"lvl_mode": 1},
    "m1_L": {"m1_role": 1}, "m1_lo": {"m1_role": 1}, "m1_hi": {"m1_role": 1},
    "m2_N": {"m2_role": 1}, "m2_tf": {"m2_role": 1}, "m4_k": {"m4_role": 1},
    "sl_atr_mult": {"stop_mode": 1},
}


def alt_values(name, default):
    lo, hi, kind = fs.BOUNDS[name]
    if kind == "b":
        return [1.0 - float(default)]
    if kind == "c":
        return [float(x) for x in range(int(lo), int(hi) + 1) if x != default]
    vals = [float(lo), float(hi)]
    return [v for v in vals if not (default == default and abs(v - default) < 1e-12)]


def same(a, b):
    return a.shape == b.shape and (a.size == 0 or np.array_equal(a[:, :10], b[:, :10], equal_nan=True))


def check_invariants(tr):
    if len(tr) == 0:
        return True
    ok = np.all(tr[:, 1] > tr[:, 0]) and np.all(tr[:, 2] >= tr[:, 1]) and np.all(np.isin(tr[:, 3], (-1, 1)))
    ok = ok and np.all((tr[:, 4] >= 1) & (tr[:, 4] <= 4)) and np.all(tr[:, 8] > 0) and np.all(np.isin(tr[:, 9], (1, 2, 3, 4, 5, 6, 7)))
    ok = ok and np.all(np.isfinite(tr[:, 6:9]))
    return bool(ok)


def main():
    series = []
    for freq in ("hourly", "5min"):
        for p in sl.pick(freq):
            case = sl.build_case(p)
            series.append((f"{freq}:{p['cls']}:{case['ticker']}", sl.fast_series(case, fs)))
    dflt = fs.Config()
    rows = {}
    t0 = time.time()
    for name in fs.LEGACY_PARAM_NAMES:   # appended P2-0003 variants are tested in test_variants.py
        d = getattr(dflt, name)
        ctx = CONTEXT.get(name, {})
        base_cfg = fs.Config(**ctx)
        base = [S.run(base_cfg) for _, S in series]
        for alt in alt_values(name, d):
            cfg = fs.Config(**{**ctx, name: alt})
            changed, counts_base, counts_alt, bad_inv = 0, 0, 0, 0
            for k, (lab, S) in enumerate(series):
                tr = S.run(cfg)
                bad_inv += (not check_invariants(tr))
                changed += (not same(tr, base[k]))
                counts_base += len(base[k])
                counts_alt += len(tr)
            rows[f"{name}={alt:g}"] = dict(param=name, value=alt, context=ctx, series_changed=changed,
                                           series_total=len(series), trades_base=counts_base, trades_alt=counts_alt,
                                           invariant_violations=bad_inv)
    no_effect = sorted({r["param"] for r in rows.values()} - {r["param"] for r in rows.values() if r["series_changed"] > 0})
    res = dict(n_series=len(series), series=[s for s, _ in series], n_params=len(fs.PARAM_NAMES),
               params_with_no_effect_on_any_series=no_effect,
               invariant_violations=sum(r["invariant_violations"] for r in rows.values()),
               seconds=round(time.time() - t0, 1), rows=rows)
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "toggles.json"), "w"), indent=1)
    print("params", len(fs.PARAM_NAMES), "no effect:", no_effect, "invariant violations:", res["invariant_violations"], res["seconds"], "s")
    weak = [(k, r["series_changed"]) for k, r in rows.items() if r["series_changed"] < 5]
    print("changed in <5 of", len(series), "series:", weak)
    return 0


if __name__ == "__main__":
    sys.exit(main())
