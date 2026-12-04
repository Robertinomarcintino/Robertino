# -*- coding: utf-8 -*-
"""s3ac part 1 (programme addendum 1; DESCRIPTIVE, part A only, NOT counted). One logged run.   python research/p3_segments/run_part1.py [--nproc 2] [--out DIR --runs-root DIR (smoke)] [--limit N]

Per instrument and per class: mean segment return in D and in %, weekly t, share of days positive, by day of week, by year, the round-trip cost in D beside it; the cells looked at and how many pass
t 2 and t 3 against chance; the selection rule (mean > 2 x cost, weekly t >= 3, positive in >= 60% of the part-A years, at least 3 years). Chart bars and daily bars are cut at the cell boundary
before anything is computed (assert_part_a); no part-B bar is read. No registry rows (not counted)."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_segments_numba")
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
from research.p3_segments import analysis as AN  # noqa: E402
from research.p3_segments import common_seg as CS  # noqa: E402
from research.p3_segments import libseg as LS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_segments/run_part1.py"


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
    run["study"] = "S3ac-part1"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run.update(hashes)
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / ("p1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    cells = CS.build_cells()
    # phase 0: bar times -> boundaries (a calendar rule on bar times; no prices)
    tasks, idx = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": "H1", "row": r})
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
    cls, tasks, tidx = {}, [], []
    for ci, c in enumerate(cells):
        if ci not in bnd:
            errors.append({"symbol": "(cell %s)" % c["group"], "error": "fewer than the minimum instruments: not run"})
            continue
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"row": r, "boundary": int(bnd[ci][0])})
            tidx.append(ci)
            cls[r["symbol"]] = c["group"]
    res = C.pool_map(LS.part1_worker, tasks, nproc=a.nproc)
    frames, skips, info = [], [], []
    for tk, ci, r in zip(tasks, tidx, res):
        if "error" in r or "skip" in r:
            errors.append({"symbol": tk["row"]["symbol"], "error": r.get("error") or r["skip"]})
            continue
        frames.append(r["frame"])
        skips += r["skipped"]
        info.append({"cell": cells[ci]["group"], "symbol": tk["row"]["symbol"], "t_first": r["t_first"], "t_last_partA": r["t_last"], "commission_price": r["comm"]})
    fr = pd.concat(frames, ignore_index=True)
    assert int(fr["t_entry"].max()) < max(int(b[0]) for b in bnd.values()), "part-B entry in part 1"
    date_range = "%s .. %s (part A only; boundary index %s, commodity_metal %s)" % (dl.epoch_text(int(fr["t_entry"].min()), True), dl.epoch_text(int(fr["t_entry"].max()), True),
                                                                                 *[pd.Timestamp(int(bnd[ci][0]), unit="s").date() for ci in sorted(bnd)])
    cells_t = AN.cells_table(fr, cls)
    cls_t = AN.class_table(fr, cls)
    table(cells_t, "cells.csv")
    table(cls_t, "class_segment.csv")
    table(AN.dow_table(fr, cls), "by_dow.csv")
    table(AN.year_table(fr, cls), "by_year.csv")
    cnt = AN.chance_counts(cells_t)
    table(cnt, "chance_counts.csv")
    sel_rows = []
    for r in cells_t.to_dict("records"):
        for side in ("long", "short"):
            sel_rows.append({"class": r["class"], "symbol": r["symbol"], "segment": r["segment"], "side": side, "n": r["n"], "mean_gross_d": r["gross_%s_d" % side],
                             "round_trip_cost_d": r["mean_cost_%s_d" % side], "t_weekly": r["t_%s" % side], "years_positive": r["years_positive_%s" % side], "n_years": r["n_years_%s" % side],
                             "cost_ok": r["sel_cost_%s" % side], "t_ok": r["sel_t_%s" % side], "years_ok": r["sel_years_%s" % side], "carried_forward": r["carried_%s" % side]})
    sel = pd.DataFrame(sel_rows)
    table(sel, "selection.csv")
    table(sel[sel["carried_forward"]], "carried_forward.csv")
    table(pd.DataFrame(skips), "instances_skipped.csv")
    table(pd.DataFrame(info), "instruments.csv")
    table(pd.DataFrame([{"cell": cells[ci]["group"], "boundary_epoch": int(b[0]), "boundary_date": str(pd.Timestamp(int(b[0]), unit="s").date()), "rule": b[2], "share_before_fixed": b[1]}
                        for ci, b in sorted(bnd.items())]), "boundaries.csv")
    table(pd.DataFrame(errors, columns=["symbol", "error"]), "skipped_units.csv")
    nc = int(sel["carried_forward"].sum())
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "cells_looked_at": int(cnt.iloc[0]["cells"]),
                                                                                  "abs_t_ge_2": int(cnt.iloc[0]["abs_t_ge_2"]), "abs_t_ge_3": int(cnt.iloc[0]["abs_t_ge_3"]), "carried_forward": nc,
                                                                                  "counted": False, **hashes})
    print("RESULT %s cells=%d |t|>=2: %d (exp %.1f) |t|>=3: %d (exp %.2f) carried_forward=%d wall=%.0fs" % (run.run_id, cnt.iloc[0]["cells"], cnt.iloc[0]["abs_t_ge_2"], cnt.iloc[0]["expected_ge_2"],
                                                                                                         cnt.iloc[0]["abs_t_ge_3"], cnt.iloc[0]["expected_ge_3"], nc, time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
