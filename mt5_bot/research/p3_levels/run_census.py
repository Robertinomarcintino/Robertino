# -*- coding: utf-8 -*-
"""Level census (programme v1.7 section 3d; part 2 = v1.8 zones and volume). DESCRIPTIVE, DISCOVERY DATA ONLY:
no trading rule, nothing counts toward N. One logged run per part.

    python research/p3_levels/run_census.py --part 1 [--limit N] [--cells tf|track|group,...] [--runs-root DIR]
    python research/p3_levels/run_census.py --part 2 ...
"""
import argparse
import gzip
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_levels import analyze as AN  # noqa: E402
from research.p3_levels import census as Cn  # noqa: E402
from research.p3_levels import levels as Lv  # noqa: E402

TABLES = HERE / "tables"
SEED = 20261210
CELLS_CSV = MT5 / "research" / "p3_search" / "tables" / "s1_cells.csv"


def write_table(df, path, header, gz=False):
    opener = (lambda p: gzip.open(p, "wt", encoding="utf-8", newline="\n")) if gz else \
        (lambda p: open(p, "w", encoding="utf-8", newline="\n"))
    with opener(path) as f:
        f.write("# %s\n" % header)
        df.to_csv(f, index=False, lineterminator="\n", float_format="%.6g")


def date_text(t0, t1):
    return "%s .. %s" % (pd.Timestamp(t0, unit="s").date(), pd.Timestamp(t1, unit="s").date())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, default=1, choices=(1, 2))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--cells", default="")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--tables", default=str(TABLES))
    a = ap.parse_args(argv)
    t_start = time.time()
    tables = Path(a.tables)
    tables.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_levels/run_census.py", args=sys.argv[1:] if argv is None else argv,
                         data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    workdir = run.dir / "work"
    cells = pd.read_csv(CELLS_CSV, skiprows=1)[["tf", "track", "group", "n_instruments", "n_bars"]]
    if a.cells:
        keep = set(a.cells.split(","))
        cells = cells[[("%s|%s|%s" % (r.tf, r.track, r.group)) in keep for r in cells.itertuples()]]
    w = {"H1": 12, "H4": 3, "D1": 1}
    cells = cells.assign(cost=[r.n_bars * w[r.tf] for r in cells.itertuples()]).sort_values("cost", ascending=False)
    tasks = [{"tf": r.tf, "track": r.track, "group": r.group, "part": a.part, "limit": a.limit,
              "workdir": str(workdir)} for r in cells.itertuples()]
    print("run", run.run_id, "part", a.part, "cells", len(tasks), flush=True)
    infos = []
    with mp.get_context("fork").Pool(a.workers) as pool:
        for info in pool.imap_unordered(Cn.run_cell, tasks):
            infos.append(info)
            print("  done %s|%s|%s: %d instruments, %d bars, %.0fs" % (info["tf"], info["track"], info["group"],
                  info["n_instruments"], info["n_bars"], info["seconds"]), flush=True)
    t_compute = time.time() - t_start
    infos = [i for i in infos if i["n_instruments"] > 0]
    t0 = min(i["t_min"] for i in infos)
    t1 = max(i["t_max"] for i in infos)
    drange = date_text(t0, t1)
    foot = runlog.figure_footer(run.run_id, dh, drange)
    header = ("%s | descriptive level census part %d, no costs, not counted toward N | bootstrap: %d week-block "
              "resamples (labelled), base seed %d" % (foot, a.part, 500, SEED))
    names = Lv.all_type_names()
    scopes = AN.build_scopes(infos)
    outputs = []
    cell_tab = pd.DataFrame([{k: v for k, v in i.items() if k not in ("instruments", "skipped")} |
                             {"instruments_list": " ".join(i["instruments"]), "n_skipped": len(i["skipped"])}
                             for i in infos]).sort_values(["tf", "track", "group"])
    write_table(cell_tab, tables / ("c_cells_p%d.csv" % a.part), header)
    skipped = [dict(tf=i["tf"], track=i["track"], group=i["group"], **s) for i in infos for s in i["skipped"]]
    write_table(pd.DataFrame(skipped, columns=["tf", "track", "group", "symbol", "error"]),
                tables / ("c_skipped_p%d.csv" % a.part), header)
    t_an = time.time()
    if a.part == 1:
        rows = []
        for k, (scope, sid, tf, stems) in enumerate(scopes):
            rows += AN.part1_rows(workdir, scope, sid, tf, stems, SEED + 1000 * k, names)
        df = AN.classify(pd.DataFrame(rows))
        write_table(df, tables / "c_results.csv.gz", header, gz=True)
        outputs.append("c_results.csv.gz")
    else:
        zr, orows, vrows = [], [], []
        for k, (scope, sid, tf, stems) in enumerate(scopes):
            zr += AN.zone_rows(workdir, scope, sid, tf, stems, SEED + 1000 * k, names)
            orows += AN.overshoot_rows(workdir, scope, sid, tf, stems, names)
            vrows += AN.vr_rows(workdir, scope, sid, tf, stems, SEED + 1000 * k + 500, names)
        write_table(pd.DataFrame(zr), tables / "z_zone_width.csv.gz", header, gz=True)
        write_table(pd.DataFrame(orows), tables / "z_overshoot.csv.gz", header, gz=True)
        write_table(pd.DataFrame(vrows), tables / "z_volume_rejection.csv.gz", header, gz=True)
        outputs += ["z_zone_width.csv.gz", "z_overshoot.csv.gz", "z_volume_rejection.csv.gz"]
    meta = {"run_id": run.run_id, "data_hash": dh, "date_range": drange, "footer": foot, "header": header,
            "part": a.part, "seed": SEED, "seconds_compute": round(t_compute, 1),
            "seconds_analysis": round(time.time() - t_an, 1), "seconds_total": round(time.time() - t_start, 1),
            "n_cells": len(infos), "n_instruments": sum(i["n_instruments"] for i in infos),
            "n_bars": sum(i["n_bars"] for i in infos), "n_scopes": len(scopes)}
    (tables / ("_meta_p%d.json" % a.part)).write_text(json.dumps(meta, indent=1), encoding="utf-8")
    runlog.finish_run(run, outputs=outputs + ["c_cells_p%d.csv" % a.part], notes=meta)
    print(json.dumps(meta, indent=1))
    return run


if __name__ == "__main__":
    main()
