# -*- coding: utf-8 -*-
"""s3as part 1 (description, NOT counted). One logged run.  python research/p3_settle/run_part1.py
Order (task rule 4): part A tables are written first, then part B."""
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
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_settle import part1lib as P1  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

UNITS = {"cocoa": ("Cocoa",), "soft": CS.SOFTS, **{s: (s,) for s in CS.SOFTS}}


def main():
    t0 = time.time()
    hashes = CS.assert_frozen()
    dh = hashes["m1_data_hash"]
    run = runlog.new_run("P3", script="research/p3_settle/run_part1.py", args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3as-part1"
    run["counted"] = False
    run["m1_rules"] = "m1-rules-1 (sha256 %s)" % hashes["m1_rules_sha256"]
    run.update(hashes)
    tabs = HERE / "tables"
    tabs.mkdir(exist_ok=True)
    outputs = []
    ph = CS.placeholder_years()
    syms = [CS.Sym(s) for s in CS.SOFTS]
    inv = pd.DataFrame([CS.session_inventory(s) for s in syms])
    lf = pd.concat([P1.legs_frame(s) for s in syms], ignore_index=True)
    cf = pd.concat([P1.cost_frame(s, ph) for s in syms], ignore_index=True)
    date_range = "2017-07-14 .. 2021-12-31 (discovery)"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | M1 rules v1 | cost model %s | part 1, not counted" % CS.COST_MODEL

    def table(df, name):
        p = tabs / ("st1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    for part in ("A", "B"):                              # part A first, then B
        table(P1.legs_table(lf, part, UNITS), "part%s_legs.csv" % part)
        table(P1.agreement_table(lf, part, UNITS), "part%s_agreement.csv" % part)
        table(P1.cost_table(cf, part, UNITS), "part%s_cost_of_round_trip.csv" % part)
        print("part", part, "written", flush=True)
    table(inv, "sessions_used_dropped.csv")
    ok = pd.concat([s.ok() for s in syms])
    table(ok.groupby(["symbol", "year"]).size().rename("sessions_used").reset_index(), "sessions_used_by_year.csv")
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "counted": False, "placeholder_rule": "top1_share>=%.2f" % CS.PLACEHOLDER_TOP1, **hashes})
    print("RESULT", run.run_id, "rows legs", len(lf), "wall", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
