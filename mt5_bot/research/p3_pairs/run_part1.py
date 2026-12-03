# -*- coding: utf-8 -*-
"""s3r part 1: descriptive, part A only, NOT counted, no registry rows.   python research/p3_pairs/run_part1.py [--out DIR] [--runs-root DIR]"""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_pairs import pairs_def as P  # noqa: E402
from research.p3_pairs import part1 as P1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_pairs/run_part1.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3r-part1-descriptive"
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    units, specs, conv, left, track_of, d051 = P.build_units()
    ok, out_pairs = P.usable_pairs(units)
    frames, lefts = [], []
    for g, a_, b_ in ok:
        i1, i2, days = P.common_days(units[a_], units[b_])
        if len(days) < 200:
            lefts.append({"group": g, "pair": "%s-%s" % (a_, b_), "reason": "%d common days after D-046/D-051 (fewer than 200): no usable history" % len(days)})
            continue
        trk = "recent" if "recent" in (track_of[a_], track_of[b_]) else "long"
        bnd, _, how = H.cell_boundary(trk, [units[a_].t[i1], units[b_].t[i2]])
        for n in P.NS:
            f = P1.events_frame(units, specs, conv, (g, a_, b_), n, bnd)
            if len(f):
                f["boundary"] = bnd
                frames.append(f)
    lefts = out_pairs + lefts
    ev = pd.concat(frames, ignore_index=True)
    date_range = "%s .. %s (discovery periods of the tracks; part A only)" % (dl.epoch_text(int(ev["day"].min()) * 86400, True), dl.epoch_text(int(ev["day"].max()) * 86400, True))
    footer = runlog.figure_footer(run.run_id, dh, date_range)
    outputs = []

    def table(df, name):
        p = tabs / ("part1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    per_pair = P1.summarise(ev, ["group", "pair", "n"])
    per_group = P1.summarise(ev, ["group", "n"])
    pooled = P1.summarise(ev.assign(allg="all"), ["allg", "n"])
    table(ev, "events.csv.gz")
    table(per_pair, "per_pair.csv")
    table(per_group, "per_group.csv")
    table(pooled, "pooled.csv")
    table(pd.DataFrame(lefts, columns=["group", "pair", "reason"]), "pairs_left_out.csv")
    table(pd.DataFrame(d051), "d051_moves.csv")
    runlog.finish_run(run, outputs, "ok", notes={"date_range": date_range, "events": int(len(ev)), "pairs_run": int(ev["pair"].nunique()), "pairs_left_out": len(lefts), "counted": False})
    print("RESULT", run.run_id, len(ev), "events", ev["pair"].nunique(), "pairs")
    return run.run_id


if __name__ == "__main__":
    main()
