# -*- coding: utf-8 -*-
"""Gap map, part 1 of programme v1.27 s3t (descriptive, PART A ONLY, not counted, no registry rows). One logged run.

    python research/p3_gaps/run_gapmap.py [--nproc 2] [--out DIR] [--limit N]

D1 cells of the classes index, commodity, etf_us and the share groups (the harness's D1 cells minus forex and crypto) and H1 long:index. Phase 0: bar times ->
cell boundary (calendar rule). Phase 1: per instrument, cut at the boundary right after loading, gap records. Phase 2: tables. A smoke run (--limit) needs --out."""
import argparse
import hashlib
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
from research.p3_gaps import gapmap as GM  # noqa: E402
from research.p3_gaps import gaps as G  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402

SCRIPT = "research/p3_gaps/run_gapmap.py"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
ELIG = MT5 / "reports" / "d1_open_equals_prev_close.csv"
EXCLUDED_GROUPS = ("fx_cross", "fx_exotic", "fx_major_minor", "crypto")


def gap_cells(only_tf=None):
    cells = [c for c in V.cell_rows("D1") if c["group"] not in EXCLUDED_GROUPS]
    cells += [c for c in V.cell_rows("H1") if c["group"] == "index" and c["track"] == "long"]
    return cells


def inst_worker(task: dict) -> dict:
    elig = pd.read_csv(task["elig_path"])
    row, tf, bnd = task["row"], task["tf"], int(task["boundary"])
    try:
        if tf == "D1":
            b = H.load_unit(row["file_name"], "D1")
            rec, ytab = GM.d1_gap_records(b, row["symbol"], elig, bnd)
        else:
            u = H.load_unit(row["file_name"], "H1")
            d1 = H.load_unit(row["file_name"], "D1")
            e = elig[elig["symbol"] == row["symbol"]]
            tick = float(e["tick_used"].iloc[0]) if len(e) else float(u.attrs.get("point", 0.0))
            rec, ytab = GM.h1_gap_records(u["time"].to_numpy(np.int64), *(u[k].to_numpy(float) for k in ("open", "high", "low", "close")), d1, row["symbol"], tick, bnd)
    except Exception as e:                                          # noqa: BLE001
        return {"errors": [{"tf": tf, "track": task["track"], "group": task["group"], "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}]}
    if len(rec):
        GM.assert_part_a(rec["t"], bnd, "gap records of %s" % row["symbol"])
    ytab = ytab.assign(symbol=row["symbol"], tf=tf, track=task["track"], group=task["group"])
    return {"errors": [], "rec": rec.assign(symbol=row["symbol"], tf=tf, track=task["track"], group=task["group"]), "years": ytab}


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
    elig_sha = hashlib.sha256(ELIG.read_bytes()).hexdigest()
    args_log = sys.argv[1:] if argv is None else argv
    run = runlog.new_run("P3", script=SCRIPT, args=args_log, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3t-gap-map"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["d1_open_equals_prev_close_sha256"] = elig_sha
    run["part"] = "A only"
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | eligibility file sha256 " + elig_sha[:16]   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    cells = gap_cells()
    for c in cells:
        errors.extend(c.get("dropped", []))
    # phase 0
    t_tasks, t_ci = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            t_tasks.append({"tf": c["tf"], "row": r})
            t_ci.append(ci)
    res0 = C.pool_map(GM.times_worker, t_tasks, nproc=a.nproc)
    times = {}
    for ci, tk, r in zip(t_ci, t_tasks, res0):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": tk["row"]["symbol"], "error": "phase 0: " + r["error"]})
            continue
        times.setdefault(ci, []).append(r["t"])
    min_n = 1 if smoke else C.MIN_GROUP
    bnd = {}
    for ci, c in enumerate(cells):
        if len(times.get(ci, [])) >= min_n:
            bnd[ci] = int(H.cell_boundary(c["track"], times[ci])[0])
    del times, res0
    # phase 1
    tasks, tci = [], []
    for ci, c in enumerate(cells):
        if ci not in bnd:
            continue
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "boundary": bnd[ci], "elig_path": str(ELIG)})
            tci.append(ci)
    res1 = C.pool_map(inst_worker, tasks, nproc=a.nproc)
    recs, years = [], []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if "rec" in r and len(r["rec"]):
            recs.append(r["rec"])
        if "years" in r:
            years.append(r["years"])
    rec = pd.concat(recs, ignore_index=True) if recs else pd.DataFrame()
    yt = pd.concat(years, ignore_index=True) if years else pd.DataFrame()
    if len(yt):
        yt["used"] = yt["used"].fillna(False).astype(bool)
    rec.to_pickle(raw / "gap_records_partA.pkl.gz")
    date_range = "%s .. %s (part A only)" % (pd.Timestamp(int(rec["t"].min()), unit="s").date(), pd.Timestamp(int(rec["t"].max()), unit="s").date()) if len(rec) else "no data"
    print("phase 1 done: %d gaps, %.0fs" % (len(rec), time.time() - t0), flush=True)
    # phase 2
    cells_df = pd.DataFrame([{"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "instruments": len(cells[ci]["rows"][:a.limit] if a.limit else cells[ci]["rows"]),
                              "boundary_epoch": b, "boundary_date": str(pd.Timestamp(b, unit="s").date())} for ci, b in bnd.items()])
    iy = yt[yt["used"]].merge(cells_df[["tf", "track", "group", "boundary_epoch"]], on=["tf", "track", "group"]) if len(yt) else yt
    if len(iy):                                                    # part A instrument-years actually used: years before the boundary
        iy = iy[pd.to_datetime(iy["year"].astype(str) + "-01-01").astype("int64") // 10**9 < iy["boundary_epoch"]]
    n_iy = iy.groupby(["tf", "group"]).size().rename("instrument_years_used").reset_index() if len(iy) else pd.DataFrame(columns=["tf", "group", "instrument_years_used"])
    rec["cell"] = rec["track"] + ":" + rec["group"]
    lab = GM.label_codes(rec)
    lab["class"] = lab["group"]

    def with_iy(g, keys):
        g = g.merge(n_iy, left_on=["tf", "class"], right_on=["tf", "group"], how="left").drop(columns=["group"], errors="ignore")
        g["gaps_per_instrument_year"] = g["gaps"] / g["instrument_years_used"]
        return g
    d1, h1 = lab[lab["tf"] == "D1"], lab[lab["tf"] == "H1"]
    for name, df in (("d1", d1), ("h1_index", h1)):
        if not len(df):
            continue
        base = ["tf", "class"]
        table(with_iy(GM.summarise(df, base + ["direction", "band", "location", "trend_rel", "run_in"]), base), "gm_%s_full_cross.csv" % name)
        for nm, ks in (("band_direction", ["band", "direction"]), ("band", ["band"]), ("band_location", ["band", "location"]), ("band_trend_rel", ["band", "trend_rel"]),
                       ("band_run_in", ["band", "run_in"]), ("band_direction_location", ["band", "direction", "location"]),
                       ("band_direction_trend_rel", ["band", "direction", "trend_rel"]), ("band_direction_run_in", ["band", "direction", "run_in"])):
            table(with_iy(GM.summarise(df, base + ks), base), "gm_%s_marginal_%s.csv" % (name, nm))
        allc = df.assign(**{"class": "ALL"})
        table(GM.summarise(allc, ["tf", "class", "band", "direction"]), "gm_%s_marginal_ALL_band_direction.csv" % name)
        table(GM.summarise(df, ["tf", "cell", "band", "direction"]), "gm_%s_marginal_cell_band_direction.csv" % name)
    table(yt.sort_values(["tf", "group", "symbol", "year"]) if len(yt) else yt, "gm_instrument_years.csv")
    table(yt[~yt["used"]].sort_values(["tf", "group", "symbol", "year"]) if len(yt) else yt, "gm_instrument_years_excluded.csv")
    table(n_iy, "gm_instrument_years_used_count.csv")
    table(cells_df, "gm_cells.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "gm_skipped_units.csv")
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "smoke": smoke, "part": "A only", "n_cells": len(cells_df), "n_gaps": int(len(rec)), "n_unit_errors": len(errors), "registry": None,
             "loader_rules": H.loader_rules_version(), "eligibility_sha256": elig_sha, "date_range": date_range}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    print("RESULT %s cells=%d gaps=%d wall=%.0fs" % (run.run_id, len(cells_df), len(rec), wall))
    return run.run_id


if __name__ == "__main__":
    main()
