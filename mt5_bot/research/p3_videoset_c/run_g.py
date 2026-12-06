# -*- coding: utf-8 -*-
"""Block G of addendum 19 (run P3-0199): random-entry controls of every V7 row (E1..E3 and the 17 cells of block F), 100 sets per row, with the correction of D-117 (a drawn holding time of 0 bars is
taken as 1 bar), stop 1.5 x the indicator's range, EMA200 filter, hold times drawn from the definition's trades. Not counted, no registry rows. Reads the trade files of P3-0197 / P3-0198 (scratch).

    python research/p3_videoset_c/run_g.py [--smoke-out DIR] [--n-sets N] [--runs-root DIR] [--trades-dir DIR]
"""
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
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_videoset import defs as D0  # noqa: E402
from research.p3_videoset import pipeline as PL0  # noqa: E402
from research.p3_videoset_c import defs as D  # noqa: E402
from research.p3_videoset_c import pipeline as P  # noqa: E402
from research.p3_videoset_c import runcommon as RC  # noqa: E402

SCRIPT = "research/p3_videoset_c/run_g.py"
CORRECTION = "a drawn holding time of 0 bars is taken as 1 bar (decision D-117)"


def arrays_from_trades(tfr: pd.DataFrame, symbols: list, bounds: list) -> dict:
    idx = {s: i for i, s in enumerate(symbols)}
    inst = np.array([idx[s] for s in tfr["symbol"]], np.int32)
    return {"side": tfr["side"].to_numpy(np.int64), "t_entry": tfr["t_entry"].to_numpy(np.int64), "r": tfr["r"].to_numpy(float), "held": np.maximum(tfr["held_bars"].to_numpy(np.int64), 1),
            "inst": inst, "bnd": np.array(bounds, np.int64)[inst]}


def head_of(tf, track, group, cell, vid):
    return {"tf": tf, "track": track, "group": group, "cell": cell, "setup": "V7", "filter": "ema200", "exit": "XS_AT", "variant_id": vid}


def cell_worker(task: dict) -> dict:
    tf, track, group = task["cell"]
    syms, bnd = task["symbols"], task["boundary"]
    units = [P.prep_checked(s, tf) for s in syms]
    f = Path(task["file"])
    if not f.exists():
        return {"rows": []}
    arr = arrays_from_trades(pd.read_csv(f), syms, [bnd] * len(syms))
    head = head_of(tf, track, group, "%s:%s" % (track, group), task["vid"])
    return {"rows": P.control_rows(arr, units, [bnd] * len(syms), syms, head, task["key"], task["n_sets"])}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke-out", default=None)
    ap.add_argument("--n-sets", type=int, default=D0.CTRL_SETS)
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--trades-dir", default=str(D.SCRATCH))
    a = ap.parse_args(argv)
    smoke = a.smoke_out is not None
    assert smoke or a.n_sets == D0.CTRL_SETS, "100 sets per row is the addendum's"
    t0 = time.time()
    hashes = P.assert_frozen()
    dh = hashes["data_hash_full"]
    runs_in = Path(a.runs_root) if a.runs_root else Path(runlog.default_runs_root())
    re_, rf = runs_in / D.RUN_E, runs_in / D.RUN_F
    me, mf = json.load(open(re_ / "run.json")), json.load(open(rf / "run.json"))
    assert me["data_hash_full"] == dh == mf["data_hash_full"] and me["addendum19_sha256"] == D.ADDENDUM_SHA == mf["addendum19_sha256"], "runs read were made on other data or another specification"
    run, tabs = RC.start_run(D.RUN_G, SCRIPT, sys.argv[1:] if argv is None else argv, hashes, "S3az-videos-part2a-controls", Path(a.smoke_out) if smoke else None, ["research/p3_videoset_c/run_g.py"])
    run["correction"] = CORRECTION
    run["decision"] = "D-117"
    run["reads_runs"] = [D.RUN_E, D.RUN_F]
    log = PL0.Log(run.dir / "progress.log")
    log("run %s started (smoke=%s); %s" % (run.run_id, smoke, CORRECTION))
    tdir = Path(a.trades_dir)
    rows = []
    # block E
    used = pd.read_csv(re_ / "tables" / "rows_instruments.csv", comment="#")
    bnd = pd.read_csv(re_ / "tables" / "boundaries_by_instrument.csv", comment="#")
    for r in used.itertuples():
        syms = [s for s in str(r.instruments_used).split(",") if s]
        bm = bnd[bnd["row"] == r.row].set_index("symbol")["boundary_epoch"]
        bounds = [int(bm[s]) for s in syms]
        units = [P.prep_checked(s, r.tf) for s in syms]
        f = tdir / ("trades_%s_%s.csv.gz" % (D.RUN_E, r.variant_id))
        if not f.exists():
            continue
        arr = arrays_from_trades(pd.read_csv(f), syms, bounds)
        rows += P.control_rows(arr, units, bounds, syms, head_of(r.tf, "video", r.row, "video:" + r.row, r.variant_id), D.key_e(r.row), a.n_sets)
        log("block E %s: %d instruments" % (r.row, len(syms)))
    # block F
    cells = pd.read_csv(rf / "tables" / "cells.csv", comment="#")
    inst = pd.read_csv(rf / "tables" / "instruments.csv", comment="#")
    tasks = []
    for i, c in enumerate(D.CELLS_F):
        tf, track, group = c
        row = cells[(cells["tf"] == tf) & (cells["track"] == track) & (cells["group"] == group)]
        assert len(row) == 1 and not bool(row["dropped"].iloc[0])
        syms = list(inst[(inst["tf"] == tf) & (inst["cell"] == "%s:%s" % (track, group))]["symbol"])
        vid = "VID-V7-F-%s-%s:%s" % (tf, track, group)
        tasks.append({"cell": c, "symbols": syms, "boundary": int(row["boundary_epoch"].iloc[0]), "vid": vid, "key": D.key_f(i), "n_sets": a.n_sets,
                      "file": str(tdir / D.RUN_F / ("trades_%s.csv.gz" % vid.replace(":", "_")))})
    res = C.pool_map(cell_worker, tasks, nproc=a.nproc)
    for tk, r in zip(tasks, res):
        assert "error" not in r, "cell %s failed: %s" % (tk["cell"], str(r.get("error"))[:400])
        rows += r["rows"]
        log("block F cell %s: %d control rows" % (":".join(tk["cell"]), len(r["rows"])))
    df = pd.DataFrame(rows)
    footer = runlog.figure_footer(run.run_id, dh, "controls of P3-0197 / P3-0198 rows; bars as in those runs (discovery)") + " | " + D.LOADER_RULES + " | addendum 19 sha256 " + D.ADDENDUM_SHA + " | " + CORRECTION
    outputs = [PL0.write_table(df, tabs / "controls_v7.csv", footer)]
    thin = df[df["n_per_set_mean"] < 0.9 * df["n_definition"]]
    d = df[df["part"].isin(["A", "B"])]
    above = {p: int(d[(d["part"] == p) & (d["above_p95_mean_r"])]["variant_id"].nunique()) for p in ("A", "B")}
    notes = {"wall_seconds": round(time.time() - t0, 1), "smoke": smoke, "correction": CORRECTION, "reads_runs": [D.RUN_E, D.RUN_F], "n_sets_controls": a.n_sets, "control_seed_base": D.CTRL_SEED_BASE,
             "rows_controlled": int(df["variant_id"].nunique()), "rows_above_p95_A": above["A"], "rows_above_p95_B": above["B"], "table_rows_thin_below_90pct": int(len(thin)), "counted": False,
             "registry_rows": 0, **hashes}
    runlog.finish_run(run, outputs, "ok", notes=notes)
    print("RESULT %s rows=%d above_p95 A=%d B=%d thin=%d wall=%.0fs" % (run.run_id, df["variant_id"].nunique(), above["A"], above["B"], len(thin), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
