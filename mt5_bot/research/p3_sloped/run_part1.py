# -*- coding: utf-8 -*-
"""s3ae part 1 (programme addendum 2; descriptive, part A only, NOT counted). One logged run.   python research/p3_sloped/run_part1.py [--nproc 2] [--out DIR --runs-root DIR] [--limit N]

Per class, timeframe and instrument class (cell): structures per instrument-year, how they end, the measured move after a break against the control, line touches while live."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_sloped_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_location import lib as L1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_sloped import analysis as AN  # noqa: E402
from research.p3_sloped import common_sl as CS  # noqa: E402
from research.p3_sloped import libsl as LS  # noqa: E402

SCRIPT = "research/p3_sloped/run_part1.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not (a.out and a.runs_root):
        ap.error("smoke runs (--limit) need --out and --runs-root pointing at a scratch folder")
    assert smoke or H.loader_rules_version() == CS.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    hashes = CS.assert_programme(smoke)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3ae-part1"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run.update(hashes)
    outputs, errors = [], CS.dropped_rows()
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / ("p1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    cells = CS.build_cells()
    tasks, idx = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": c["tf"], "row": r})
            idx.append(ci)
    res0 = C.pool_map(L1.times_worker, tasks, nproc=a.nproc)
    times = {}
    for ci, tk, r in zip(idx, tasks, res0):
        if "error" in r:
            errors.append({"symbol": tk["row"]["symbol"], "error": "phase 0: " + r["error"]})
            continue
        times.setdefault(ci, []).append(r["t"])
    bnd = {}
    for ci, c in enumerate(cells):
        if len(times.get(ci, [])) >= (1 if smoke else C.MIN_GROUP):
            bnd[ci] = H.cell_boundary(CS.boundary_track(c), times[ci])
    del times, res0
    tasks, tidx = [], []
    for ci, c in enumerate(cells):
        if ci not in bnd:
            errors.append({"symbol": "(cell %s %s)" % (c["tf"], c["group"]), "error": "fewer than the minimum instruments: not run"})
            continue
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"row": r, "tf": c["tf"], "group": c["group"], "boundary": int(bnd[ci][0])})
            tidx.append(ci)
    res = C.pool_map(LS.part1_worker, tasks, nproc=a.nproc)
    ss, tt, inst = [], [], []
    for tk, ci, r in zip(tasks, tidx, res):
        if "error" in r or "skip" in r:
            errors.append({"symbol": tk["row"]["symbol"] + " " + tk["tf"], "error": r.get("error") or r["skip"]})
            continue
        ss.append(r["structs"])
        tt.append(r["touch"])
        inst.append({"tf": tk["tf"], "group": tk["group"], "symbol": tk["row"]["symbol"], "years": r["years"], "t_first": r["t_first"], "t_last_partA": r["t_last"], "n_bars": r["n_bars"]})
    structs = pd.concat([s for s in ss if len(s)], ignore_index=True)
    touch = pd.concat([s for s in tt if len(s)], ignore_index=True)
    inst = pd.DataFrame(inst)
    assert int(structs["t_conf"].max()) < max(int(b[0]) for b in bnd.values()), "part-B structure in part 1"
    date_range = "%s .. %s (part A only; boundaries per cell in boundaries.csv)" % (dl.epoch_text(int(structs["t_conf"].min()), True), dl.epoch_text(int(structs["t_conf"].max()), True))
    raw = run.dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    structs.to_csv(raw / "structures_partA.csv.gz", index=False)           # may exceed 5 MB: not in the tables folder
    table(AN.counts_endings(structs, inst), "counts_endings.csv")
    table(AN.measured_move(structs), "measured_move.csv")
    br = structs[structs["end_reason"].isin(["break_up", "break_down"])].copy()
    br["class"] = br["class"] + "|" + br["end_reason"]
    mm_dir = AN.measured_move(br)
    mm_dir[["class", "dir"]] = mm_dir["class"].str.split("|", expand=True)
    table(mm_dir, "measured_move_by_direction.csv")
    table(AN.break_direction(structs), "break_direction.csv")
    table(AN.touches(touch), "touches.csv")
    table(AN.year_counts(structs), "structures_by_year.csv")
    table(inst, "instruments.csv")
    table(pd.DataFrame([{"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "boundary_epoch": int(b[0]), "boundary_date": str(pd.Timestamp(int(b[0]), unit="s").date()), "rule": b[2]}
                        for ci, b in sorted(bnd.items())]), "boundaries.csv")
    table(pd.DataFrame(errors, columns=["symbol", "error"]), "skipped_units.csv")
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "n_structures": int(len(structs)),
                                                                                  "n_touches": int(len(touch)), "counted": False, **hashes})
    print("RESULT %s structures=%d touches=%d errors=%d wall=%.0fs" % (run.run_id, len(structs), len(touch), len(errors), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
