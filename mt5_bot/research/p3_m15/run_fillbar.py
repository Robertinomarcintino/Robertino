# -*- coding: utf-8 -*-
"""Part 3 of programme v1.15 s3k: fill-bar check (descriptive, NOT counted: no registry rows, adds nothing to N). One logged run.

    python research/p3_m15/run_fillbar.py [--nproc 2] [--out DIR] [--limit N]

I9, I10, I13 on H1 over the M15 universe (the three cells of part 1), filter none, the family's exits; the H1 rule against the M15-resolved
rule (see fillbar.py); net and at zero cost; parts A / B by the cell's M15 boundary (rule of s3a on the cell's M15 bars)."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_m15_numba")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_m15 import common as M, fillbar  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs need --out")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_m15/run_fillbar.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT,
                         runs_root=a.runs_root or (str(out / "runs") if smoke else None))
    run["study"] = "S3k-M15-fillbar"
    cells, left = M.universe()
    tasks = []
    cinfo = []
    for c in cells:
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        times = [H.load_unit(r["file_name"], "M15")["time"].to_numpy(np.int64) for r in rows]
        bnd, share, how = H.cell_boundary(c["track"], times)
        cell = "%s:%s" % (c["track"], c["group"])
        cinfo.append({"cell": cell, "n_instruments": len(rows), "boundary_epoch": int(bnd), "boundary_date": str(pd.Timestamp(int(bnd), unit="s").date()),
                      "boundary_rule": how, "instruments": ",".join(r["symbol"] for r in rows)})
        for r in rows:
            tasks.append({"row": r, "cell": cell, "boundary": int(bnd)})
    tasks.sort(key=lambda t: -t["row"]["n_bars"])
    res = C.pool_map(fillbar.inst_worker, tasks, nproc=a.nproc)
    rows, errors, infos = [], [], []
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"symbol": tk["row"]["symbol"], "cell": tk["cell"], "error": r["error"]})
            continue
        rows += r["rows"]
        infos.append(r["info"])
    d = pd.DataFrame(rows)
    date_range = "discovery bars from each instrument's first M15 bar (M15 history rule) to the end of the discovery window"
    foot = runlog.figure_footer(run.run_id, dh, date_range)
    outs = []
    for name, df in (("fill_raw_by_instrument.csv.gz", d), ("fill_cells.csv", pd.DataFrame(cinfo)),
                     ("fill_instruments.csv", pd.DataFrame(infos)), ("fill_skipped.csv", pd.DataFrame(errors, columns=["symbol", "cell", "error"]))):
        p = tabs / name
        R3.write_table(df, p, foot)
        outs.append(str(p))
    g = d.groupby(["cell", "setup", "exit", "rule", "cost", "part"])[["n", "sum_r", "n_win", "n_fill_hour_stop", "sum_r_fill_hour_stop"]].sum().reset_index()
    g["mean_r"] = g["sum_r"] / g["n"].where(g["n"] > 0)
    p = tabs / "fill_by_cell.csv"
    R3.write_table(g, p, foot)
    outs.append(str(p))
    wall = round(time.time() - t0, 1)
    runlog.finish_run(run, outs, "ok" if not errors else "ok_with_skips",
                      notes={"wall_seconds": wall, "smoke": smoke, "descriptive": True, "registry": None, "n_unit_errors": len(errors),
                             "note": "fill-bar check (s3k part 3); not counted, no registry rows"})
    print("RESULT %s wall=%.0fs" % (run.run_id, wall))
    return run.run_id


if __name__ == "__main__":
    main()
