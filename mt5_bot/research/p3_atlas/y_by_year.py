# -*- coding: utf-8 -*-
"""Diagnostic for the yardstick run: the SAME trades as y_yardsticks (same definitions, exits, costs;
no benchmark resamples) split by calendar year of entry. Added after the first yardstick table showed
a first-half / second-half gap in D1 FX; it describes where the result sits in time and does not
define a new variant (nothing is registered)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas import y_yardsticks as Y  # noqa: E402
from sim import screen  # noqa: E402


def worker(task):
    tf, tr, g, rows = task
    out = []
    for row in rows:
        u, ocs, mk, _ = Y.unit_items(row, tf)
        for y, (_d, tb) in Y.DEFS.items():
            ml, ms = mk[y]
            t = screen.trades_from_mask(ml, ms, ocs[tb])
            if len(t):
                yr = pd.to_datetime(t["entry_time"].to_numpy(np.int64), unit="s").year
                out.append(pd.DataFrame({"yardstick": y, "year": yr, "r": t["r"].to_numpy(), "symbol": row["symbol"]}))
    if not out:
        return {"meta": {"t_first": 0, "t_last": 0, "n_bars": 0}, "by": pd.DataFrame()}
    d = pd.concat(out, ignore_index=True)
    by = d.groupby(["yardstick", "year"])["r"].agg(["size", "mean"]).reset_index()
    by.columns = ["yardstick", "year", "n_trades", "mean_r"]
    by.insert(0, "group", g)
    by.insert(0, "track", tr)
    by.insert(0, "tf", tf)
    return {"meta": {"t_first": int(d["year"].min()), "t_last": int(d["year"].max()), "n_bars": 1}, "by": by}


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or Y.group_tasks()
    res = [r for r in C.pool_map(worker, tasks) if "error" not in r]
    ctx.set_range(*C.range_of([{"meta": {"t_first": 0, "t_last": 0, "n_bars": 0}}] ) if False else (0, 1))
    df = pd.concat([r["by"] for r in res if len(r["by"])], ignore_index=True)
    ctx.date_range = "entries by calendar year, discovery"
    ctx.table(df, "y_by_year.csv")
    return ctx.finish()


def main():
    ctx = C.Ctx("Yd", "research/p3_atlas/y_by_year.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
