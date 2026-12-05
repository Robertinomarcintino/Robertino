# -*- coding: utf-8 -*-
"""Section 3az, controls rerun (lead's decision D-117): the random-entry controls (section C of addendum 17) of the V2 and V3 rows of block A (run P3-0193) and block B (run P3-0194), run again as the
single logged run P3-0196 (not counted, no registry rows), with ONE correction: a drawn holding time of 0 bars is taken as 1 bar.

    python research/p3_videoset/run_controls_rerun.py [--smoke-out DIR] [--n-sets N] [--nproc N] [--trades-dir DIR] [--smoke-note TEXT]

Nothing of P3-0193 / P3-0194 is recomputed or written. The definitions' trades are READ from runs/P3-0193/tables/trades.csv.gz and from the trade files of block B (scratch folder named in
runs/P3-0194/run.json); bars are prepared again through the loader only for the random entries. Seeds, filter, stop (1.5 A), numbers of trades per instrument and part, boundaries and row keys are those
of the first run. The hold pool is the definitions' held-bars column with 0 replaced by 1 (equivalent to clamping every drawn hold, the random stream is unchanged)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_videoset_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_videoset import analysis as AN  # noqa: E402
from research.p3_videoset import data as DT  # noqa: E402
from research.p3_videoset import defs as D  # noqa: E402
from research.p3_videoset import pipeline as PL  # noqa: E402

SCRIPT = "research/p3_videoset/run_controls_rerun.py"
RUN_ID = "P3-0196"
CTRL_DEFS = ("V2", "V3")
CORRECTION = "a drawn holding time of 0 bars is taken as 1 bar (decision D-117)"
REASON = ("In P3-0193 / P3-0194 the hold pool (the definitions' held-bars column) contained 0 (a short whose stop is hit at the ask open of its own entry bar). A drawn hold of 0 gave a random "
          "position without an exit, which blocked every later random entry of that instrument and set, so the control sets held far fewer trades than the definition (18 of 18 block A rows, 6 of 102 "
          "block B rows) and part B of the H1 rows was empty.")
DEFAULT_TRADES = Path("/tmp/claude-0/-home-user/d20c07a9-a7b0-516a-8c59-730b82d3dd32/scratchpad/videoset/trades_B")


def hold_pool(held) -> np.ndarray:
    """The correction: holding times of the definitions' trades with 0 taken as 1 bar."""
    return np.maximum(np.asarray(held, np.int64), 1)


def assemble_from_trades(tf_: pd.DataFrame, symbols: list, bounds: list) -> dict:
    """The row arrays control_rows needs, from the trade file of the definition (file order is the order of the first run: instrument by instrument)."""
    idx = {s: i for i, s in enumerate(symbols)}
    inst = np.array([idx[s] for s in tf_["symbol"]], np.int32)
    a = {"side": tf_["side"].to_numpy(np.int64), "t_entry": tf_["t_entry"].to_numpy(np.int64), "r": tf_["r"].to_numpy(float), "held": hold_pool(tf_["held_bars"].to_numpy()),
         "inst": inst, "bnd": np.array(bounds, np.int64)[inst]}
    return a


def head_of(v, tf, track, group, cell, vid):
    return {"tf": tf, "track": track, "group": group, "cell": cell, "setup": v, "filter": D.SHORT_FILTER[v], "exit": D.SHORT_EXIT[v], "variant_id": vid}


def cell_worker(task: dict) -> dict:
    tf, track, group = task["cell"]
    cells = DT.parse_cell_list()
    c = [x for x in cells if (x["tf"], x["track"], x["group"]) == (tf, track, group)][0]
    st = DT.cell_state(tf, track, group, c["symbols"])
    if st["dropped"]:
        return {"rows": [], "dropped": True}
    assert int(st["boundary"]) == task["boundary"], "boundary of %s differs from the one of P3-0194" % (task["cell"],)
    symbols = list(st["units"].keys())
    assert symbols == task["symbols"], "instrument order of %s differs from P3-0194" % (task["cell"],)
    units = [st["units"][s] for s in symbols]
    bounds = [int(st["boundary"])] * len(symbols)
    rows = []
    for v in CTRL_DEFS:
        k = D.DEF_ORDER.index(v)
        vid = "VID-%s-B-%s-%s:%s" % (v, tf, track, group)
        f = Path(task["trades_dir"]) / ("trades_%s.csv.gz" % vid.replace(":", "_"))
        if not f.exists():
            continue                                                       # a definition without any trade has no control to rerun
        tfr = pd.read_csv(f)
        a = assemble_from_trades(tfr, symbols, bounds)
        key1 = 100 + task["cell_index"] * 4 + k
        head = head_of(v, tf, track, group, "%s:%s" % (track, group), vid)
        rows += AN.control_rows(v, a, units, bounds, symbols, head, key1, task["n_sets"])
    return {"rows": rows, "dropped": False}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None, help="scratch folder: smoke run, nothing is written to the repository")
    ap.add_argument("--n-sets", type=int, default=D.CTRL_SETS)
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--trades-dir", default=str(DEFAULT_TRADES / D.RUN_B))
    ap.add_argument("--runs-root", default=None, help="folder of P3-0193 / P3-0194 (default: the repository's runs)")
    ap.add_argument("--smoke-note", default="")
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    assert smoke or a.n_sets == D.CTRL_SETS, "the number of control sets is the addendum's 100; --n-sets is for smoke runs"
    t0 = time.time()
    hashes = DT.assert_frozen()
    dh = hashes["data_hash_full"]
    assert DT.sha256_file(D.CELL_LIST) == D.CELL_LIST_SHA
    runs_in = Path(a.runs_root) if a.runs_root else Path(runlog.default_runs_root())
    da, db = runs_in / D.RUN_A, runs_in / D.RUN_B
    ma, mb = json.load(open(da / "run.json")), json.load(open(db / "run.json"))
    assert ma["data_hash_full"] == dh == mb["data_hash_full"], "data hash differs from the runs whose trades are read"
    assert ma["addendum17_sha256"] == D.ADDENDUM_SHA == mb["addendum17_sha256"]
    trades_dir = Path(a.trades_dir)
    assert trades_dir.exists(), "trade files of block B not found: %s" % trades_dir
    out_root = Path(a.smoke_out) if smoke else None
    run = PL.new_fixed_run(RUN_ID, SCRIPT, sys.argv[1:] if argv is None else argv, dh, runs_root=(out_root / "runs") if smoke else None, smoke=smoke)
    run["study"] = "S3az-videos-part1-controls-rerun"
    run["source"] = "real"
    run["counted"] = False
    run["decision"] = "D-117"
    run["loader_rules"] = D.LOADER_RULES
    run["cost_model"] = D.COST_MODEL
    run["correction"] = CORRECTION
    run["correction_reason"] = REASON
    run["reads_runs"] = [D.RUN_A, D.RUN_B]
    run.update(hashes)
    runlog._write(run)
    tabs = run.dir / "tables"
    tabs.mkdir(exist_ok=True)
    log = PL.Log(run.dir / "progress.log")
    log("run %s started (smoke=%s); controls of V2 / V3 rows, correction: %s" % (run.run_id, smoke, CORRECTION))

    # ---------------------------------------------------------------- block A (rows read from P3-0193)
    trades_a = pd.read_csv(da / "tables" / "trades.csv.gz", comment="#")
    used = pd.read_csv(da / "tables" / "rows_instruments.csv", comment="#")
    bnd_a = pd.read_csv(da / "tables" / "boundaries_by_instrument.csv", comment="#")
    ctl_a, ranges = [], {}
    for key1, (rid, (v, tf, listed)) in enumerate(D.ROWS_A.items(), start=1):
        if v not in CTRL_DEFS:
            continue
        ur = used[used["row"] == rid]
        if not len(ur):
            continue
        symbols = [s for s in str(ur["instruments_used"].iloc[0]).split(",") if s]
        bmap = bnd_a[bnd_a["row"] == rid].set_index("symbol")["boundary_epoch"]
        bounds = [int(bmap[s]) for s in symbols]
        units = [DT.prep(s, tf) for s in symbols]
        vid = ur["variant_id"].iloc[0]
        tfr = trades_a[trades_a["variant_id"] == vid]
        assert len(tfr), "no trades of %s in P3-0193" % vid
        arr = assemble_from_trades(tfr, symbols, bounds)
        head = head_of(v, tf, "video", rid, "video:" + rid, vid)
        ctl_a += AN.control_rows(v, arr, units, bounds, symbols, head, key1, a.n_sets)
        for u in units:
            r0 = ranges.setdefault(tf, [int(u.t[0]), int(u.t[-1])])
            ranges[tf] = [min(r0[0], int(u.t[0])), max(r0[1], int(u.t[-1]))]
        log("block A %s %s %s: %d instruments, %d trades read" % (rid, v, tf, len(symbols), len(tfr)))

    # ---------------------------------------------------------------- block B (cells of P3-0194)
    cells_b = pd.read_csv(db / "tables" / "cells.csv", comment="#")
    inst_b = pd.read_csv(db / "tables" / "instruments.csv", comment="#")
    tasks = []
    for c in D.CELLS_B:
        tf, track, group = c
        row = cells_b[(cells_b["tf"] == tf) & (cells_b["track"] == track) & (cells_b["group"] == group)]
        assert len(row) == 1
        if bool(row["dropped"].iloc[0]):
            continue
        syms = list(inst_b[(inst_b["tf"] == tf) & (inst_b["cell"] == "%s:%s" % (track, group))]["symbol"])
        tasks.append({"cell": c, "cell_index": D.CELLS_B.index(c), "boundary": int(row["boundary_epoch"].iloc[0]), "symbols": syms, "trades_dir": str(trades_dir), "n_sets": a.n_sets})
    res = C.pool_map(cell_worker, tasks, nproc=a.nproc)
    ctl_b = []
    for tk, r in zip(tasks, res):
        assert "error" not in r, "cell %s failed: %s" % (tk["cell"], str(r.get("error"))[:300])
        ctl_b += r["rows"]
        log("block B cell %s: %d control rows" % (":".join(tk["cell"]), len(r["rows"])))
    date_range = "controls rerun; bars as in P3-0193 / P3-0194 (discovery; long track to 2018-12-31, recent track to 2021-12-31)"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + D.LOADER_RULES + " | addendum 17 sha256 " + D.ADDENDUM_SHA + " | " + CORRECTION
    outputs = []
    for df, name in ((pd.DataFrame(ctl_a), "controls_v2_v3_blockA.csv"), (pd.DataFrame(ctl_b), "controls_v2_v3_blockB.csv")):
        outputs.append(PL.write_table(df, tabs / name, footer))
        thin = df[df["n_per_set_mean"] < 0.9 * df["n_definition"]]
        log("%s: %d rows, %d with trades per set below 90%% of the definition's" % (name, len(df), len(thin)))
    notes = {"wall_seconds": round(time.time() - t0, 1), "smoke": smoke, "correction": CORRECTION, "correction_reason": REASON, "decision": "D-117", "reads_runs": [D.RUN_A, D.RUN_B],
             "block_B_trades_dir": str(trades_dir), "n_sets_controls": a.n_sets, "control_seed_base": D.CTRL_SEED, "rows_block_A": len(ctl_a), "rows_block_B": len(ctl_b), "counted": False,
             "registry_rows": 0, "smoke_before_logged_run": a.smoke_note or "none", **hashes}
    runlog.finish_run(run, outputs, "ok", notes=notes)
    log("done, wall %.0fs" % (time.time() - t0))
    print("RESULT %s block_A_rows=%d block_B_rows=%d wall=%.0fs" % (run.run_id, len(ctl_a), len(ctl_b), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
