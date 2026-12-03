# -*- coding: utf-8 -*-
"""A6 Cost geometry: cost of one round trip in R at the standard stop of 2 A.
cost_R(bar) = (spread at that bar's hour + commission) / (2 A) with the measured median spread by
weekday and hour (applied to the whole history, PLAN s7 limit 4/5) and the commission in points
(NaN = not established, treated as 0: those symbols are 'spread only')."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import atr_wilder  # noqa: E402


def worker(task):
    tf, tr, grp, row = task
    sym = row["symbol"]
    u = C.load_unit(row["file_name"], tf)
    st, _ = C.cost_tables()
    comm, known = C.commission_price_table(sym)
    t = u["time"].to_numpy(np.int64)
    A = atr_wilder(u)
    sp = st.spread_price(sym, t)
    cost = (sp + comm[sym]) / (2.0 * A)
    ok = np.isfinite(cost) & (A > 0)
    pt = st.points[sym]
    o = {"meta": C.unit_meta(row, tf, tr, grp, u), "commission_known": known,
         "cost_R": cost[ok].astype(np.float32),
         "median_spread_pts": float(np.median(sp[ok] / pt)) if ok.any() else np.nan,
         "commission_pts": float(comm[sym] / pt),
         "median_2A_pts": float(np.median(2 * A[ok] / pt)) if ok.any() else np.nan}
    if tf == "H1":
        o["hour"] = ((t // 3600) % 24)[ok].astype(np.int8)
    return o


def _q(x):
    return {"median": float(np.median(x)) if len(x) else np.nan,
            "p90": float(np.quantile(x, 0.9)) if len(x) else np.nan}


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or C.all_tasks()
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    inst, grp, hour = [], [], []
    keyed = {}
    for o in res:
        m = o["meta"]
        q = _q(o["cost_R"])
        inst.append({**{k: m[k] for k in ("symbol", "track", "group", "tf")}, "n_bars": len(o["cost_R"]),
                     "commission_known": o["commission_known"], "median_spread_pts": o["median_spread_pts"],
                     "commission_pts": o["commission_pts"], "median_2A_pts": o["median_2A_pts"],
                     "cost_R_median": q["median"], "cost_R_p90": q["p90"]})
        keyed.setdefault((m["tf"], m["track"], m["group"]), []).append(o)
    instdf = pd.DataFrame(inst)
    for (tf, tr, g), os_ in sorted(keyed.items()):
        pool = np.concatenate([o["cost_R"] for o in os_])
        sub = instdf[(instdf.tf == tf) & (instdf.track == tr) & (instdf.group == g)]
        q = _q(pool)
        grp.append({"tf": tf, "track": tr, "group": g, "n_instruments": len(os_),
                    "n_spread_only": int((~sub["commission_known"]).sum()),
                    "pooled_cost_R_median": q["median"], "pooled_cost_R_p90": q["p90"],
                    "instr_median_of_medians": float(sub["cost_R_median"].median()),
                    "instr_median_of_p90": float(sub["cost_R_p90"].median()),
                    "instr_max_median": float(sub["cost_R_median"].max())})
        if tf == "H1":
            hrs = np.concatenate([o["hour"] for o in os_])
            for h in range(24):
                x = pool[hrs == h]
                qh = _q(x)
                hour.append({"track": tr, "group": g, "hour": h, "n_obs": len(x),
                             "cost_R_median": qh["median"], "cost_R_p90": qh["p90"]})
    ctx.table(pd.DataFrame(grp), "a6_group.csv")
    ctx.table(instdf, "a6_instrument.csv")
    ctx.table(pd.DataFrame(hour), "a6_h1_by_hour.csv")
    C.write_errors(ctx)
    return ctx.finish()


def main():
    ctx = C.Ctx("A6", "research/p3_atlas/a6_cost.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
