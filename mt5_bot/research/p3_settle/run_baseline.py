# -*- coding: utf-8 -*-
"""s3as baseline (descriptive, NOT counted, not a definition): the same entry bar, stops and exits with NO direction rule: every tradable session long, and every tradable session short, net and zero cost.
It says how much of a zero-cost R of a definition is the stop/exit structure and the drift of the period, not the spike. One logged run.  python research/p3_settle/run_baseline.py"""
import itertools
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import runlog  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_settle import part2lib as P2  # noqa: E402
from research.p3_settle import settle as ST  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402


def main():
    t0 = time.time()
    hashes = CS.assert_frozen()
    dh = hashes["m1_data_hash"]
    run = runlog.new_run("P3", script="research/p3_settle/run_baseline.py", args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3as-baseline"
    run["counted"] = False
    run.update(hashes)
    rows = []
    for s in CS.SOFTS:
        sd = CS.Sym(s)
        grid = P2.simulate_grid(sd, sd.tab)
        ok = (sd.tab["status"] == "ok").to_numpy()
        D = sd.tab["D"].to_numpy()
        for stop, ex, side in itertools.product(ST.STOPS, ST.EXITS, (1, -1)):
            gn, gz = grid[(stop, ex, side, "net")], grid[(stop, ex, side, "zero")]
            m = ok & gn["valid"] & gz["valid"]
            rows.append(pd.DataFrame({"symbol": s, "stop": stop, "exit": ex, "side": side, "part": sd.tab["part"].to_numpy()[m], "year": sd.tab["year"].to_numpy()[m], "t_entry": sd.tab["t_entry"].to_numpy()[m],
                                      "R_net": gn["R"][m], "R_zero": gz["R"][m], "D_net": gn["pnl"][m] / D[m], "D_zero": gz["pnl"][m] / D[m]}))
    d = pd.concat(rows, ignore_index=True)
    out = []
    for unit, syms in CS.UNITS.items():
        u = d[d["symbol"].isin(syms)]
        for (stop, ex, side, part), g in u.groupby(["stop", "exit", "side", "part"]):
            t, w, mean = M.weekly_t_events(M.week_index(g["t_entry"].to_numpy()), g["R_zero"].to_numpy())
            out.append({"unit": unit, "stop": stop, "exit": ex, "side": "long" if side > 0 else "short", "part": part, "n": len(g), "mean_R_net": g["R_net"].mean(), "mean_R_zero": g["R_zero"].mean(),
                        "t_weekly_zero": t, "mean_D_net": g["D_net"].mean(), "mean_D_zero": g["D_zero"].mean(), "median_R_zero": g["R_zero"].median()})
    tab = pd.DataFrame(out)
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | baseline without direction, not counted" % CS.COST_MODEL
    p = HERE / "tables" / ("stb_%s_always_long_always_short_by_part.csv" % run.run_id)
    R3.write_table(tab, p, footer)
    runlog.finish_run(run, [str(p)], "ok", notes={"counted": False, "wall_seconds": round(time.time() - t0, 1), **hashes})
    print("RESULT", run.run_id)


if __name__ == "__main__":
    main()
