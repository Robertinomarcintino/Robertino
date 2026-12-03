# -*- coding: utf-8 -*-
"""Location map 2 of programme s3v (descriptive, PART A ONLY, not counted, no registry rows). One logged run (run ID P3-NNNN).

    python research/p3_location2/run_location2.py [--nproc 2] [--tfs H1,H4,D1] [--out DIR] [--limit N] [--run-id P3-0100]

Phase 0 bar times per instrument -> cell boundary (calendar rule of stage 2, as s3c). Phase 1 per instrument: cut at the boundary, features, signals, trades
(net and zero cost), S15 descriptive events, control sums. Phase 2 tables and the selection rule. Smoke runs (--limit) REQUIRE --out; nothing of a smoke run
may be read or acted on."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_location2_numba")        # private cache
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_exhaustion.run_exhaustion import new_run_with_id  # noqa: E402
from research.p3_location2 import analysis2 as AN  # noqa: E402
from research.p3_location2 import lib2 as L  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_location2/run_location2.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--tfs", default="H1,H4,D1")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--atr-n", type=int, default=20, help="A of the feature distances and the control: 20 = P3-0119, 14 = loc2a (frozen text)")
    ap.add_argument("--prefix", default="loc2")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    args_log = sys.argv[1:] if argv is None else argv
    if a.run_id:
        assert not smoke, "--run-id is for the full run only"
        run = new_run_with_id(a.run_id, SCRIPT, args_log, dh, C.EXPORT)
    else:
        run = runlog.new_run("P3", script=SCRIPT, args=args_log, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3v-location2" + ("" if a.atr_n == 20 else "-atr%d" % a.atr_n)
    run["source"] = "real"
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range)      # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    errors = []
    tfs = [t.strip() for t in a.tfs.split(",") if t.strip()]
    cells = []
    for tf in tfs:
        cells += V.cell_rows(tf)
    for c in cells:
        errors.extend(c.get("dropped", []))
    # ------------------------------------------------------------------ phase 0: times -> boundaries
    t1 = time.time()
    t_tasks, t_idx = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            t_tasks.append({"tf": c["tf"], "row": r})
            t_idx.append(ci)
    res0 = C.pool_map(L.times_worker, t_tasks, nproc=a.nproc)
    times = {}
    for ci, tk, r in zip(t_idx, t_tasks, res0):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": tk["row"]["symbol"], "error": "phase 0: " + r["error"]})
            continue
        times.setdefault(ci, []).append(r["t"])
    min_n = 1 if smoke else C.MIN_GROUP
    bnd, kept = {}, []
    for ci, c in enumerate(cells):
        if len(times.get(ci, [])) < min_n:
            continue
        b, share, how = H.cell_boundary(c["track"], times[ci])
        bnd[ci] = int(b)
        kept.append(ci)
    del times, res0
    # ------------------------------------------------------------------ phase 1
    tasks, tk_ci = [], []
    for ci in kept:
        c = cells[ci]
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "boundary": bnd[ci], "atr_n": a.atr_n})
            tk_ci.append(ci)
    w = {"H1": 12, "H4": 3, "D1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(L.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, infos = {}, []
    for tk, ci, r in zip(tasks, tk_ci, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (part A only: before the cell boundary, 2013-01-01 for the long track, 2020-01-01 for the recent track; D-046)" % (
        dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), time.time() - t1), flush=True)
    # ------------------------------------------------------------------ phase 2: tables
    t2 = time.time()
    raw_dirs, bounds = {}, {}
    from research.p3_setups.sim.pipeline import cell_dir
    for ci in kept:
        c = cells[ci]
        if ci not in names:
            continue
        key = (c["tf"], c["track"], c["group"])
        raw_dirs[key] = (cell_dir(str(raw), *key), sorted(names[ci]))
        bounds[key] = bnd[ci]
    trades = {p: AN.load_trades(raw_dirs, p, bounds) for p in ("net", "zero")}
    stats = {p: AN.class_stats(trades[p]) for p in trades}
    cellst = {p: AN.cell_stats(trades[p]) for p in trades}
    wide = AN.merge_net_zero(stats["zero"], stats["net"])
    share = AN.positive_cell_share(cellst["zero"]).rename(columns={"cells_ge50": "cells_ge50_zero", "cells_positive": "cells_positive_zero",
                                                                    "share_cells_positive": "share_cells_positive_zero"})
    share_n = AN.positive_cell_share(cellst["net"]).rename(columns={"cells_ge50": "cells_ge50_net", "cells_positive": "cells_positive_net",
                                                                     "share_cells_positive": "share_cells_positive_net"})
    key = ["base", "tf", "set", "class"]
    wide = wide.merge(share, on=key, how="left").merge(share_n, on=key, how="left")
    qual, looked = AN.selection(stats["zero"], cellst["zero"])
    sums = {}
    for (tf, track, group), (d, nms) in raw_dirs.items():
        for nm in nms:
            with np.load(d / (nm + ".control.npz")) as z:
                for side in ("long", "short"):
                    sums.setdefault(tf, {}).setdefault(side, [np.zeros_like(z[side][0]) for _ in range(3)])
                    for q in range(3):
                        sums[tf][side][q] += z[side][q]
    control = AN.control_table(sums)
    cells_df = pd.DataFrame([{"tf": tf, "track": tr, "group": g, "n_instruments": len(v[1]), "boundary_epoch": bounds[(tf, tr, g)],
                              "boundary_date": str(pd.Timestamp(bounds[(tf, tr, g)], unit="s").date())} for (tf, tr, g), v in raw_dirs.items()])
    table(wide, a.prefix + "_class_stats.csv")
    top = wide[(wide["n_zero"] >= AN.SEL_MIN_TRADES)].sort_values("t_weekly_zero", ascending=False).groupby("tf").head(40)
    table(top, a.prefix + "_top_single_timeframe.csv")
    table(qual, a.prefix + "_selection_qualifying.csv")
    table(looked, a.prefix + "_selection_looked_at.csv")
    table(control, a.prefix + "_control_forward_move.csv")
    table(cells_df, a.prefix + "_cells.csv")
    table(info_df, a.prefix + "_instruments.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), a.prefix + "_skipped_units.csv")
    nt = {p: int(len(trades[p])) for p in trades}
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "tfs": tfs, "part": "A only", "n_cells": len(raw_dirs), "n_instruments": int(len(info_df)),
             "n_trades_net": nt["net"], "n_trades_zero": nt["zero"], "n_qualifying": int(len(qual)), "n_unit_errors": len(errors), "registry": None, "atr_n": a.atr_n,
             "programme_file_sha256": __import__("hashlib").sha256((MT5 / "library" / "00_phase3_programme.md").read_bytes()).hexdigest()}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    print("RESULT %s cells=%d instruments=%d trades_net=%d trades_zero=%d qualifying=%d wall=%.0fs (phase 2 %.0fs)" % (
        run.run_id, len(raw_dirs), len(info_df), nt["net"], nt["zero"], len(qual), wall, time.time() - t2))
    return run.run_id


if __name__ == "__main__":
    main()
