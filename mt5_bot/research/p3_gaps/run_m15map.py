# -*- coding: utf-8 -*-
"""s3x part 1: the M15 gap map (descriptive, PART A ONLY, nothing counted, no registry rows). One logged run.

    python research/p3_gaps/run_m15map.py [--nproc 2] [--out DIR] [--limit N]

Every instrument with M15 history (cost map list, loader history rule); cells = (track, group) of the cost map, commodities and metals as one cell. Smoke runs need --out."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_gaps_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_gaps import m15map as MM  # noqa: E402
from research.p3_gaps.run_gapmap import LOADER_RULES  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_gaps/run_m15map.py"
COST_MAP = MT5 / "reports" / "cost_map_m15.csv"


def instruments(limit=0):
    """[{symbol, file_name, group, track, cell}] for every instrument of the cost map with M15 history in discovery (loader history rule). Returns (rows, left_out)."""
    cm = pd.read_csv(COST_MAP)
    rows, left = [], []
    for r in cm.itertuples():
        try:
            b = H.load_unit(r.file_name, "M15")
        except H.NoHistory as e:
            left.append({"symbol": r.symbol, "group": r.group, "error": "no M15 history in discovery: %s" % e})
            continue
        except Exception as e:                                      # noqa: BLE001
            left.append({"symbol": r.symbol, "group": r.group, "error": "%s: %s" % (type(e).__name__, e)})
            continue
        if r.track == "none":
            left.append({"symbol": r.symbol, "group": r.group, "error": "track none: no A/B boundary defined"})
            continue
        grp = MM.COMMODITY_GROUP if r.group == "commodity" else r.group
        trk = "mixed" if r.group == "commodity" else r.track
        rows.append({"symbol": r.symbol, "file_name": r.file_name, "group": grp, "track": trk, "orig_group": r.group, "orig_track": r.track, "n_bars_all": int(len(b)),
                     "t_first": int(b["time"].iloc[0]), "cell": "%s:%s" % (trk, grp)})
        if limit and len(rows) >= limit:
            break
    return rows, left


def cell_boundary_for(trk, times):
    return int(H.cell_boundary("recent" if trk == "mixed" else trk, times)[0])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    assert smoke or H.loader_rules_version() == LOADER_RULES, "loader rules are %r, not %r" % (H.loader_rules_version(), LOADER_RULES)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3x-m15-gap-map"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["part"] = "A only"
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    rows, left = instruments(a.limit)
    errors += [{"symbol": x["symbol"], "group": x["group"], "error": x["error"]} for x in left]
    res0 = C.pool_map(MM.times_worker, [{"file_name": r["file_name"]} for r in rows], nproc=a.nproc)
    times = {}
    for r, x in zip(rows, res0):
        if "error" in x:
            errors.append({"symbol": r["symbol"], "group": r["group"], "error": "phase 0: " + x["error"]})
            continue
        times.setdefault(r["cell"], []).append(x["t"].astype(np.int64))
    bnd = {cell: cell_boundary_for(cell.split(":")[0], tl) for cell, tl in times.items()}
    del times, res0
    tasks = [{"symbol": r["symbol"], "file_name": r["file_name"], "group": r["group"], "track": r["track"], "cell": r["cell"], "boundary": bnd[r["cell"]]} for r in rows if r["cell"] in bnd]
    res1 = C.pool_map(MM.inst_worker, tasks, nproc=a.nproc)
    recs, inst = [], []
    for tk, x in zip(tasks, res1):
        if "error" in x:
            errors.append({"symbol": tk["symbol"], "group": tk["group"], "error": x["error"]})
            continue
        if len(x["rec"]):
            recs.append(x["rec"])
        inst.append({"symbol": tk["symbol"], "group": tk["group"], "track": tk["track"], "cell": tk["cell"], "boundary_epoch": tk["boundary"], "n_bars_A": x["n_bars"],
                     "t_first": x["t_first"], "t_last": x["t_last"]})
    rec = pd.concat(recs, ignore_index=True) if recs else pd.DataFrame()
    inst_df = pd.DataFrame(inst)
    (run.dir / "raw").mkdir(exist_ok=True)
    rec.to_pickle(run.dir / "raw" / "m15_break_records_partA.pkl.gz")
    print("phase 1 done: %d instruments, %d breaks, %.0fs" % (len(inst_df), len(rec), time.time() - t0), flush=True)
    date_range = "%s .. %s (part A only; M15 history rule, D-046)" % (pd.Timestamp(int(rec["t"].min()), unit="s").date(), pd.Timestamp(int(rec["t"].max()), unit="s").date())
    lab = MM.label(rec[rec["dir"] != 0])
    allb = rec.copy()
    allb["break_type"] = np.where(allb["weekend"], "weekend", "daily")
    for nm, df in (("class", None),):
        base = ["group", "break_type"]
        table(MM.fill_table(lab.assign(group=lab["group"]), ["group", "break_type", "band", "direction"]), "m15m_class_fill_by_band_direction.csv")
        table(MM.fill_table(lab.assign(group="ALL"), ["group", "break_type", "band", "direction"]), "m15m_all_fill_by_band_direction.csv")
        table(MM.fill_table(lab, ["group", "break_type", "band"]), "m15m_class_fill_by_band.csv")
        table(MM.fill_table(lab, ["symbol", "group", "break_type", "direction"], 30), "m15m_instrument_fill_by_direction.csv")
        table(MM.fill_table(lab, ["symbol", "group", "break_type", "band", "direction"], 30), "m15m_instrument_fill_by_band_direction.csv")
        table(MM.per_year(lab, ["group", "break_type", "band", "direction"]), "m15m_class_gaps_per_year.csv")
        table(MM.per_year(lab, ["symbol", "group", "break_type", "band", "direction"]), "m15m_instrument_gaps_per_year.csv")
        table(MM.opening_table(allb, ["group", "break_type"]), "m15m_class_opening_effect.csv")
        table(MM.opening_table(allb, ["symbol", "group", "break_type"], 30), "m15m_instrument_opening_effect.csv")
    gcount = lab.groupby(["symbol", "group", "break_type"]).size().rename("gaps").reset_index()
    gcount["thin_lt30"] = gcount["gaps"] < 30
    table(gcount, "m15m_instrument_gap_counts.csv")
    table(inst_df, "m15m_instruments.csv")
    table(pd.DataFrame(errors, columns=["symbol", "group", "error"]), "m15m_left_out.csv")
    wall = round(time.time() - t0, 1)
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes={"wall_seconds": wall, "smoke": smoke, "part": "A only", "n_instruments": int(len(inst_df)),
                      "n_breaks": int(len(rec)), "n_gaps": int((rec["dir"] != 0).sum()), "date_range": date_range, "loader_rules": H.loader_rules_version(), "registry": None})
    print("RESULT %s instruments=%d breaks=%d wall=%.0fs" % (run.run_id, len(inst_df), len(rec), wall))
    return run.run_id


if __name__ == "__main__":
    main()
