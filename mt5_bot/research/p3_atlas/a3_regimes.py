# -*- coding: utf-8 -*-
"""A3 Regimes: variance ratio VR(q), lag-1 autocorrelation of non-overlapping q-bar return signs, and
persistence of the 40-bar efficiency ratio (top / bottom third at t versus t+40)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import compute_features  # noqa: E402

QS = (4, 16, 64)
H = 40


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], tf)
    c = u["close"].to_numpy(np.float64)
    o = {"meta": C.unit_meta(row, tf, tr, grp, u)}
    for q in QS:
        o["vr%d" % q] = C.variance_ratio(c, q)
        o["ac%d" % q] = C.sign_autocorr(c, q)
    er = compute_features(u, ["er40"], step=C.STEP[tf])["er40"].to_numpy(np.float64)
    o.update(C.tercile_persistence(er, H))
    return o


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or C.all_tasks()
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    inst = pd.DataFrame([{**{k: o["meta"][k] for k in ("symbol", "track", "group", "tf", "n_bars")},
                          **{k: v for k, v in o.items() if k != "meta"}} for o in res])
    rows = []
    for (tf, tr, g), x in inst.groupby(["tf", "track", "group"], sort=True):
        r = {"tf": tf, "track": tr, "group": g, "n_instruments": len(x)}
        for q in QS:
            for nm in ("vr", "ac"):
                v = x["%s%d" % (nm, q)].dropna()
                r["%s%d_median" % (nm, q)] = float(v.median()) if len(v) else np.nan
                r["%s%d_q25" % (nm, q)] = float(v.quantile(.25)) if len(v) else np.nan
                r["%s%d_q75" % (nm, q)] = float(v.quantile(.75)) if len(v) else np.nan
            r["vr%d_share_gt1" % q] = float((x["vr%d" % q].dropna() > 1).mean()) if x["vr%d" % q].notna().any() else np.nan
        for nm in ("top", "bot"):
            n, k = x["n_" + nm].sum(), x["n_%s_stay" % nm].sum()
            r["p_%s_stay_pooled" % nm] = float(k / n) if n else np.nan
            per = (x["n_%s_stay" % nm] / x["n_" + nm].replace(0, np.nan)).dropna()
            r["p_%s_stay_median" % nm] = float(per.median()) if len(per) else np.nan
            r["uncond_" + nm] = float(x["share_" + nm].mean())
            r["n_pairs_" + nm] = int(n)
        rows.append(r)
    ctx.table(pd.DataFrame(rows), "a3_group.csv")
    ctx.table(inst, "a3_instrument.csv")
    C.write_errors(ctx)
    return ctx.finish()


def main():
    ctx = C.Ctx("A3", "research/p3_atlas/a3_regimes.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
