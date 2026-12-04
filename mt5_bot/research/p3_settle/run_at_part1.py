# -*- coding: utf-8 -*-
"""s3at part 1 (description, NOT counted). One logged run.  python research/p3_settle/run_at_part1.py
Part A tables are written first, then part B (task rule 4). Raw per-trade files (raw/) are deleted once the tables are written."""
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import runlog  # noqa: E402
from research.p3_settle import at_part1lib as P1  # noqa: E402
from research.p3_settle import common_at as CA  # noqa: E402
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402


def main():
    t0 = time.time()
    hashes = CA.assert_frozen_at()
    dh = hashes["m1_data_hash"]
    run = runlog.new_run("P3", script="research/p3_settle/run_at_part1.py", args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3at-part1"
    run["counted"] = False
    run["m1_rules"] = "m1-rules-1 (sha256 %s)" % hashes["m1_rules_sha256"]
    run.update(hashes)
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    tabs = HERE / "tables"
    tabs.mkdir(exist_ok=True)
    ph = CS.placeholder_years()
    items = []
    for s in CS.SOFTS:
        sd = CS.Sym(s)
        items.append(P1.symbol_arrays(sd, ph))
        print("prepared", s, round(time.time() - t0, 1), flush=True)
    meta = pd.concat([it[0] for it in items], ignore_index=True)
    paths = {k: {kk: np.concatenate([it[1][k][kk] for it in items]) for kk in items[0][1][k]} for k in items[0][1]}
    stops = {k: {kk: np.concatenate([it[2][k][kk] for it in items]) for kk in ("valid", "reason", "ix", "stop", "xpx", "pnl", "R", "dist")} for k in items[0][2]}
    nos = {"gross": {sd_: np.concatenate([it[3]["gross"][sd_] for it in items]) for sd_ in (1, -1)}}
    for k in items[0][3]:
        if k != "gross":
            nos[k] = np.concatenate([it[3][k] for it in items])
    meta.to_csv(raw / "population.csv.gz", index=False, compression="gzip")
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | 3at part 1, not counted" % CS.COST_MODEL
    outputs = []

    def table(df, name):
        p = tabs / ("at1_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    nS = meta["nS"].to_numpy()
    inv = []
    for part in ("A", "B"):                                   # part A first, then part B
        table(P1.mfe_mae_table(meta, paths, part), "part%s_mfe_mae.csv" % part)
        table(P1.first_passage_table(meta, paths, part), "part%s_first_passage.csv" % part)
        table(P1.with_vs_against_table(meta, paths, part), "part%s_with_vs_against_test.csv" % part)
        table(P1.gap_table(meta, stops, part, nS), "part%s_gap_past_stop.csv" % part)
        table(P1.spreads_table(meta, stops, part), "part%s_swing_stop_in_spreads.csv" % part)
        table(P1.decomposition_table(meta, stops, nos, part), "part%s_decomposition_D.csv" % part)
        print("part", part, "written", round(time.time() - t0, 1), flush=True)
    for part in ("A", "B"):
        for unit, syms in P1.UNITS1.items():
            for sset in P1.SETS:
                m = P1.unit_mask(meta, syms) & P1.set_mask(meta, sset) & (meta["part"].to_numpy() == part)
                inv.append({"unit": unit, "part": part, "sessions": sset, "n_sessions_with_DC": int(m.sum()), "n_with_exit_after_entry": int((m & (meta["xC"].to_numpy() > meta["e"].to_numpy())).sum()),
                            "share_up_DC": float((meta["DC"].to_numpy()[m] > 0).mean()) if m.any() else np.nan})
    table(pd.DataFrame(inv), "population_counts.csv")
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "counted": False, **hashes})
    shutil.rmtree(raw, ignore_errors=True)
    print("RESULT", run.run_id, "sessions", len(meta), "wall", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
