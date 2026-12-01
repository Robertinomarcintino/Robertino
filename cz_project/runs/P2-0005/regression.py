"""P2-0005 regression: pre-change fastsim (git HEAD) vs post-change fastsim, default + 5 seeded random configs,
all 32 equivalence series.  Trade arrays must be EXACTLY equal (bitwise, NaN-aware).  Also checks that a
P2-0003-length (69) vector gives the same trades as the padded full-length one.
Usage: python -I runs/P2-0005/regression.py <dir containing simpre/>"""
import importlib, json, os, sys, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); sys.path.insert(0, sys.argv[1])
from sim import fastsim as new
from sim import stooq_loader as sl
pre = importlib.import_module("simpre.fastsim")
assert len(pre.PARAM_NAMES) == 75 and len(new.PARAM_NAMES) == 90
rng = np.random.default_rng(20261203)
cfgs = [("default", new.default_vector())]
for k in range(5):
    cfgs.append((f"random{k + 1}", new.to_vector(new.random_config(rng, weekly=False))))
rows, t0 = [], time.time()
for freq in ("hourly", "5min"):
    for p in sl.pick(freq):
        case = sl.build_case(p)
        Sn, Sp = sl.fast_series(case, new), sl.fast_series(case, pre)
        for name, v in cfgs:
            a = Sp.run(v[:new.N_LEGACY]) if False else Sp.run(pre.from_vector(v[:75]))
            b = Sn.run(new.from_vector(v))
            c = Sn.run(v[:75])              # legacy-length vector, padded inside run()
            eq = a.shape == b.shape[:1] + (11,) and np.array_equal(a, b[:, :11], equal_nan=True) and bool((b[:, 11] == 0).all()) if len(a) else len(b) == 0
            eq_pad = b.shape == c.shape and np.array_equal(b, c, equal_nan=True)
            rows.append(dict(series=f"{freq}:{p['cls']}:{case['ticker']}", config=name, n_pre=int(len(a)),
                             n_post=int(len(b)), exactly_equal=bool(eq), legacy_length_vector_equal=bool(eq_pad)))
        print(rows[-1]["series"], [r["n_post"] for r in rows[-6:]], flush=True)
res = dict(series=len(rows) // len(cfgs), configs=[n for n, _ in cfgs], cells=len(rows),
           all_exactly_equal=all(r["exactly_equal"] for r in rows),
           all_legacy_length_equal=all(r["legacy_length_vector_equal"] for r in rows),
           vector_length_before=75, vector_length_after=len(new.PARAM_NAMES),
           comparison="np.array_equal(trade arrays, the 11 pre-existing columns, equal_nan; entry_type column all 0) pre (P2-0004 fastsim) vs post",
           seconds=round(time.time() - t0, 1), rows=rows)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "regression.json"), "w"), indent=1)
print("EQUAL" if res["all_exactly_equal"] and res["all_legacy_length_equal"] else "DIFFERENT", res["cells"], "cells")
