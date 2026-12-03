# -*- coding: utf-8 -*-
"""M15 work of programme v1.15 s3k, parts 1 and 2 (counted). One logged run per part (run ID P3-NNNN).

    python research/p3_m15/run_m15.py --part lib|orb [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

Phase 1 per instrument (real costs and a zero-cost pass, same signals, nothing else changed), phase 2 per cell (statistics), phase 3
random benchmark of the part-A passers (500 sets, stage-3 routine). Smoke runs (--limit) REQUIRE --out and write no registry rows;
nothing of a smoke run may be read or acted on. The zero-cost pass is part of the run and is not counted."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_m15_numba")          # private cache (run-log I-019)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_indicators import defs as IDEFS  # noqa: E402
from research.p3_indicators import randbench  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_m15 import common as M, lib, orb, pipeline  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3k.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
PART = {"lib": {"family": "s3k_m15_library", "tag": "M15LIB-S3K", "worker": lib.inst_worker, "prefix": "lib_", "study": "S3k-M15-library"},
        "orb": {"family": "s3k_m15_orb", "tag": "M15ORB-S3K", "worker": orb.inst_worker, "prefix": "orb_", "study": "S3k-M15-orb"}}
SCRIPT = "research/p3_m15/run_m15.py"


def cell_defs(part: str, cell: dict):
    group = cell["group"]
    if part == "lib":
        setups = [s for s in lib.S_SETUPS + lib.I_SETUPS if lib.applicable(s, group)]
        return setups, lib.definitions(setups)
    codes = orb.codes_for(group)
    return codes, orb.definitions(codes)


def rules_text(part: str, setup: str, filt: str, ex: str) -> str:
    if part == "lib":
        nm = lib.NAMES[setup]
        base = "%s %s" % (setup, nm)
        ftext = IDEFS.FILTER_TEXT[filt] + " (H1: EMA20 of completed H1 bars)" if filt != "none" else "no filter"
    else:
        nm = orb.SETUP_NAMES[setup]
        base = "%s %s" % (setup, nm)
        ftext = "no filter" if filt == "none" else "H1 trend (EMA20 of completed H1 bars)"
    return ("S3k %s | %s | filter: %s | exit: %s | M15 bars, A = ATR(20) of M15 bars, D-035 hour test, no financing, floor 0.5 A, skip beyond 4 A | cm-mt5-0.1"
            % (part, base, ftext, ex))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=sorted(PART))
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    a.out = a.out or str(HERE)
    P = PART[a.part]
    out = Path(a.out)
    tabs, figs_ = out / "tables", out / "figures"
    tabs.mkdir(parents=True, exist_ok=True)
    figs_.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = P["study"]
    run["source"] = "real"
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range)      # noqa: E731

    def table(df, name):
        p = tabs / (P["prefix"] + name)
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw = run.dir / "raw"
    raw0 = run.dir / "raw_zero"
    raw.mkdir(exist_ok=True)
    raw0.mkdir(exist_ok=True)
    cells, left = M.universe()
    errors = []
    for l in left:
        errors.append({"tf": "M15", "track": l["track"], "group": l["group"], "symbol": l["symbol"], "error": "left out: " + l["reason"]})
    if a.part == "orb":
        for sym, why in orb.INDEX_LEFT_OUT.items():
            errors.append({"tf": "M15", "track": "long", "group": "index", "symbol": sym, "error": "left out of part 2: " + why})
    for c in cells:
        c["setups"], c["defs"] = cell_defs(a.part, c)
    # ------------------------------------------------------------------ phase 1 (real costs, then zero-cost pass)
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        for ii, r in enumerate(rows):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt), "defs": c["defs"],
                              "cell_i": ci, "zero_cost": zc})
    order = sorted(range(len(tasks)), key=lambda k: -tasks[k]["row"]["n_bars"])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(P["worker"], [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, names0, infos = {}, {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": "M15", "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        (names0 if tk["zero_cost"] else names).setdefault(tk["cell_i"], []).append(r["name"])
        if not tk["zero_cost"]:
            infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    t_phase1 = time.time() - t1
    date_range = ("%s .. %s (discovery, M15 bars after the M15 history rule; long track to 2018-12-31)" %
                  (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), t_phase1), flush=True)
    # ------------------------------------------------------------------ phase 2
    t2 = time.time()
    kept = [(ci, c) for ci, c in enumerate(cells) if len(names.get(ci, [])) >= (M.MIN_GROUP if not smoke else 1)]
    def t2_of(rt, nm):
        return [{"tf": "M15", "track": c["track"], "group": c["group"], "raw": str(rt), "names": nm[ci], "defs": c["defs"], "part": a.part}
                for ci, c in kept]
    res2 = C.pool_map(pipeline.cell_stats_worker, t2_of(raw, names), nproc=a.nproc)
    res2z = C.pool_map(pipeline.cell_stats_worker, t2_of(raw0, names0), nproc=a.nproc)
    rows, reg_all, funnel, anat, cinfo, ok_cells, rows0 = [], [], [], [], [], [], []
    for (ci, c), r, rz in zip(kept, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": "M15", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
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
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(
        columns={c_: c_ + "_zero" for c_ in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide = wide.merge(zc, on="variant_id", how="left")
    assert set(wide0["variant_id"]) == set(wide["variant_id"])
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows, %.0fs" % (len(wide), time.time() - t2), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # ------------------------------------------------------------------ phase 3
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    tasks3, ed_skipped = [], []
    for cid, (ci, c, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[passers["cell"] == cell]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = []
        for r in p.itertuples(index=False):
            if r.exit == "ED":
                ed_skipped.append(r.variant_id)
                continue
            items.append({"def_id": didx[(r.setup, r.filter, r.exit)], "exit": r.exit, "variant_id": r.variant_id, "setup": r.setup,
                          "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}})
        for q in range(0, len(items), 4):
            tasks3.append({"track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"],
                           "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(pipeline.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": "M15", "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    for v in ed_skipped:
        errors.append({"tf": "M15", "track": "", "group": "", "symbol": v,
                       "error": "random benchmark not run for this part-A passer: exit ED is not implemented in the random-set kernel"})
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
            "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero",
            "pass_B", "survivor"]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    print("phase 3 done: %d part-A passers, %d benchmarked, %.0fs" % (len(passers), len(bench), time.time() - t3), flush=True)
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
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
        text = rules_text(a.part, r["setup"], r["filter"], r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": P["family"],
                    "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": "M15",
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3k.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            allreg = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            allreg = reg
        allreg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "phase1_s": round(t_phase1, 1), "date_range": date_range, "smoke": smoke, "part": a.part,
             "n_definitions_x_cells": int(len(wide)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "%s:%s" % (P["tag"], run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": P["family"],
                "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "M15", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        line = ",".join(cols.get(k, "") for k in header) + "\n"
        with open(SUMMARY, "ab") as fh:
            fh.write(line.encode("utf-8"))
    print("RESULT %s part=%s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (
        run.run_id, a.part, len(wide), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
