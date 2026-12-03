# -*- coding: utf-8 -*-
"""Q6 time windows (programme v1.17 s3m, owner instruction O-020): one logged run, counted.

    python research/p3_windows/run_windows.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

S1-S13 and I1-I16 with all their exits, filters none and trend, entries only when the signal bar opens inside W1 13:00-17:59 / W2 07:00-09:59 /
W3 00:00-05:59 UTC, on the H1 cells of s3c and the M15 cells of s3k (loader rules D-046 and the M15 start rule on). Phase 1 per instrument (real costs, then
a zero-cost pass that is not counted), phase 2 per cell, phase 3 random benchmark of the part-A passers (500 sets, entries drawn inside the same window).
Smoke runs (--limit) REQUIRE --out and write no registry row; nothing of a smoke run may be read or acted on."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_windows_numba")          # private cache (run-log I-019)
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_indicators import defs as IDEFS, randbench  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_windows import lib, windows as W  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3m.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3m_windows"
SCRIPT = "research/p3_windows/run_windows.py"


def build_cells(limit: int = 0):
    """H1 cells of s3c (stage-1 active groups, D-034 copies removed) and M15 cells of s3k (cost rule, DT-006 start rule, at least 5 instruments)."""
    cells, left = [], []
    for c in V.cell_rows("H1"):
        setups = [s for s in lib.S_SETUPS + lib.I_SETUPS if lib.applicable(s, c["group"])]
        cells.append({**c, "setups": setups, "defs": lib.definitions(setups)})
    mc, ml = M.universe()
    for l in ml:
        left.append({"tf": "M15", "track": l["track"], "group": l["group"], "symbol": l["symbol"], "error": "left out: " + l["reason"]})
    for c in mc:
        setups = [s for s in lib.S_SETUPS + lib.I_SETUPS if lib.applicable(s, c["group"])]
        cells.append({"tf": "M15", "track": c["track"], "group": c["group"], "rows": c["rows"], "dropped": [], "setups": setups, "defs": lib.definitions(setups)})
    return cells, left


def rules_text(setup: str, filt: str, win: str, ex: str, tf: str) -> str:
    nm = lib.NAMES[setup]
    ftext = IDEFS.FILTER_TEXT[filt] + (" (H1: EMA20 of completed H1 bars)" if tf == "M15" and filt != "none" else "")
    exits = IDEFS.EXIT_TEXT.get(ex, ex)
    return ("S3m time windows (programme v1.17 s3m Q6) | %s %s | filter: %s | entries only when the signal bar opens in %s (%s) | exit: %s %s | %s bars, "
            "A = ATR(20), D-035 hour test, no financing, floor 0.5 A, skip beyond 4 A, D-046 | cm-mt5-0.1" % (setup, nm, ftext, win, W.WINDOW_TEXT[win], ex, exits, tf))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    if a.nproc > 2:
        ap.error("at most 2 processes")
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = "S3m-windows"
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range)      # noqa: E731

    def table(df, name):
        p = tabs / ("w_" + name)
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw, raw0 = run.dir / "raw", run.dir / "raw_zero"
    raw.mkdir(exist_ok=True)
    raw0.mkdir(exist_ok=True)
    cells, errors = build_cells()
    for c in cells:
        errors.extend(c.get("dropped", []))
    # ------------------------------------------------------------------ phase 1 (real costs, then zero-cost pass)
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        for ii, r in enumerate(rows):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt), "defs": c["defs"],
                              "cell_i": ci, "zero_cost": zc})
    wgt = {"M15": 4, "H1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -wgt[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(lib.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, names0, infos = {}, {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        (names0 if tk["zero_cost"] else names).setdefault(tk["cell_i"], []).append(r["name"])
        if not tk["zero_cost"]:
            infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    assert (info_df["broken_bar_rule"] == "D-046").all(), "a unit did not carry the D-046 attribute"
    t_phase1 = time.time() - t1
    date_range = ("%s .. %s (discovery; H1 and M15 long track to 2018-12-31; M15 bars after the M15 history rule)" %
                  (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), t_phase1), flush=True)
    # ------------------------------------------------------------------ phase 2
    t2 = time.time()
    kept = []
    for ci, c in enumerate(cells):
        n_ok = len(names.get(ci, []))
        if n_ok < (C.MIN_GROUP if not smoke else 1):
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)",
                           "error": "cell dropped: %d instruments left, minimum %d" % (n_ok, C.MIN_GROUP)})
            continue
        kept.append((ci, c))

    def t2_of(rt, nm):
        return [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(rt), "names": nm[ci], "defs": c["defs"]} for ci, c in kept]
    res2 = C.pool_map(lib.cell_stats_worker, t2_of(raw, names), nproc=a.nproc)
    res2z = C.pool_map(lib.cell_stats_worker, t2_of(raw0, names0), nproc=a.nproc)
    rows, reg_all, funnel, anat, cinfo, ok_cells, rows0 = [], [], [], [], [], [], []
    for (ci, c), r, rz in zip(kept, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        assert r["info"]["boundary_epoch"] == rz["info"]["boundary_epoch"], "boundary differs between real and zero-cost pass"
        rows += r["rows"]
        rows0 += rz["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        anat += r["anat"]
        cinfo.append(r["info"] | {"n_definitions": len(c["defs"]), "setups": ",".join(c["setups"]),
                                  "instruments": ",".join(x["symbol"] for x in c["rows"][:a.limit or None])})
        ok_cells.append((ci, c, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    wmap = {r["variant_id"]: r["window"] for r in reg_all}
    wide.insert(wide.columns.get_loc("filter") + 1, "window", wide["variant_id"].map(wmap))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(
        columns={c_: c_ + "_zero" for c_ in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide = wide.merge(zc, on="variant_id", how="left")
    assert set(wide0["variant_id"]) == set(wide["variant_id"]) and wide["variant_id"].is_unique
    results.insert(results.columns.get_loc("filter") + 1, "window", results["variant_id"].map(wmap))
    counts = stats.counts_table(wide)
    rowsc = []
    for keys, d in wide.groupby(["tf", "window", "filter"], sort=True):
        n = len(d)
        ea, es = stats.chance(n)
        rowsc.append({"tf": keys[0], "window": keys[1], "filter": keys[2], "tested": n, "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                      "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es, "defs_with_no_trade": int((d["n_all"].fillna(0) == 0).sum())})
    counts_w = pd.DataFrame(rowsc)
    print("phase 2 done: %d definition x cell rows, %.0fs" % (len(wide), time.time() - t2), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # ------------------------------------------------------------------ phase 3
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    tasks3 = []
    for cid, (ci, c, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = [{"def_id": didx[(r.setup, r.filter, r.window, r.exit)], "exit": r.exit, "variant_id": r.variant_id, "setup": r.setup, "window": r.window,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"],
                           "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(lib.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "window", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
            "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero",
            "pass_B", "survivor"]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    print("phase 3 done: %d part-A passers, %d benchmarked, %.0fs" % (len(passers), len(bench), time.time() - t3), flush=True)
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(counts_w, "counts_by_window.csv")
    table(surv, "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(cells_df, "cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    table(pd.DataFrame(funnel), "signal_funnel.csv.gz")
    table(pd.DataFrame(anat), "anatomy.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # ------------------------------------------------------------------ registry
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        text = rules_text(r["setup"], r["filter"], r["window"], r["exit"], r["tf"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3m.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            allreg = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            allreg = reg
        allreg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "phase1_s": round(t_phase1, 1), "date_range": date_range, "smoke": smoke, "tf": ["H1", "M15"],
             "n_definitions_x_cells": int(len(wide)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None,
             "windows_utc": W.WINDOW_TEXT, "window_reference": "signal bar open, UTC from server time (US summer time rule), decision W-1"}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "WINDOWS-S3M:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "H1;M15", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        line = ",".join(cols.get(k, "") for k in header) + "\n"
        with open(SUMMARY, "ab") as fh:
            fh.write(line.encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
