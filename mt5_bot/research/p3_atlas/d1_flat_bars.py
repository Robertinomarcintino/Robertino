# -*- coding: utf-8 -*-
"""Data diagnostic (no trading rule): share of D1 bars with high == low, by 5-year block of bar time and
group. Added because the first yardstick table showed D1 FX results dominated by 1971-1990 bars.
Nothing is altered or excluded; this only describes the bars as loaded."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], tf)
    y = pd.to_datetime(u["time"].to_numpy(), unit="s").year.to_numpy()
    d = pd.DataFrame({"block": (y // 5) * 5, "flat": (u["high"] == u["low"]).to_numpy()})
    g = d.groupby("block")["flat"].agg(["size", "sum"]).reset_index()
    g.columns = ["block_start_year", "n_bars", "n_flat"]
    g.insert(0, "symbol", row["symbol"])
    return {"meta": C.unit_meta(row, tf, tr, grp, u), "g": g}


def run(ctx, tasks=None):
    tasks = tasks or [t for t in C.all_tasks(("D1",))]
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    rows = []
    for o in res:
        m = o["meta"]
        g = o["g"].copy()
        g.insert(0, "group", m["group"])
        g.insert(0, "track", m["track"])
        rows.append(g)
    d = pd.concat(rows)
    out = d.groupby(["track", "group", "block_start_year"])[["n_bars", "n_flat"]].sum().reset_index()
    out["share_flat"] = out["n_flat"] / out["n_bars"]
    ctx.table(out, "d1_flat_bars.csv")
    return ctx.finish()


def main():
    ctx = C.Ctx("D1flat", "research/p3_atlas/d1_flat_bars.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
