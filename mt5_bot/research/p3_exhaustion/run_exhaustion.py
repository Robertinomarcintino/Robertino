# -*- coding: utf-8 -*-
"""Confirmed-exhaustion setup S15 of programme v1.21 s3p (counted). One logged run (run ID P3-NNNN).

    python research/p3_exhaustion/run_exhaustion.py [--nproc 2] [--n-sets 500] [--tfs H1,H4,D1,M15] [--out DIR] [--limit N] [--no-registry]

Phase 1 per instrument (real costs, then a zero-cost pass with the same signals, plus the descriptive X-candle events), phase 2 per cell
(statistics, win/loss tallies, descriptive counts), phase 3 random benchmark (500 sets) of the part-A passers. Smoke runs (--limit) REQUIRE
--out and write no registry rows; nothing of a smoke run may be read or acted on. The zero-cost pass is part of the run and is not counted."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_exhaustion_numba")      # private cache
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_exhaustion import analysis, lib  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402
from research.p3_setups.sim import pipeline as SP  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3p.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3p_exhaustion"
SCRIPT = "research/p3_exhaustion/run_exhaustion.py"
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
              "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero",
              "mean_r_B_zero", "pass_B", "survivor"]


def build_cells(tfs, errors):
    cells = []
    for tf in tfs:
        if tf == "M15":
            cs, left = M.universe()
            for l in left:
                errors.append({"tf": "M15", "track": l["track"], "group": l["group"], "symbol": l["symbol"], "error": "left out: " + l["reason"]})
            cells += [{"tf": "M15", **c, "dropped": []} for c in cs]
        else:
            cells += V.cell_rows(tf)
    return cells


def new_run_with_id(run_id, script, args, data_hash, export_name):
    """The run folder under a fixed run ID given by the lead (the shared allocator only hands out max + 1). Same run.json as runlog.new_run."""
    root = runlog.default_runs_root()
    root.mkdir(parents=True, exist_ok=True)
    (root / run_id).mkdir()                                          # FileExistsError if the ID is taken: never overwrite a run
    meta = {"run_id": run_id, "started_utc": runlog.now_utc(), "script": script, "arguments": args, "data_hash": data_hash, "export_name": export_name,
            "cost_model": runlog.COST_MODEL, "git_commit": runlog._git_commit(), "status": "running", "outputs": []}   # noqa: SLF001
    run = runlog.Run(meta)
    run["dir"] = str(root / run_id)
    runlog._write(run)                                               # noqa: SLF001
    return run


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--tfs", default="H1,H4,D1,M15")
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--run-id", default=None, help="fixed run ID for the full run, e.g. P3-0090 (not with --limit / --runs-root)")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    a.out = a.out or str(HERE)
    out = Path(a.out)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    args_log = sys.argv[1:] if argv is None else argv
    if a.run_id:
        assert not smoke and not a.runs_root, "--run-id is for the full run only"
        run = new_run_with_id(a.run_id, SCRIPT, args_log, dh, C.EXPORT)
    else:
        run = runlog.new_run("P3", script=SCRIPT, args=args_log, data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = "S3p-exhaustion"
    run["source"] = "real"
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range)      # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw, raw0 = run.dir / "raw", run.dir / "raw_zero"
    raw.mkdir(exist_ok=True)
    raw0.mkdir(exist_ok=True)
    errors = []
    tfs = [t.strip() for t in a.tfs.split(",") if t.strip()]
    cells = build_cells(tfs, errors)
    defs = lib.definitions()
    didx = {x: k for k, x in enumerate(defs)}
    for c in cells:
        errors.extend(c.get("dropped", []))
    # ------------------------------------------------------------------ phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        for ii, r in enumerate(rows):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt),
                              "defs": defs, "cell_i": ci, "zero_cost": zc})
    w = {"M15": 30, "H1": 12, "H4": 3, "D1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(lib.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, names0, infos = {}, {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        (names0 if tk["zero_cost"] else names).setdefault(tk["cell_i"], []).append(r["name"])
        if not tk["zero_cost"]:
            infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    t_phase1 = time.time() - t1
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 after the M15 history rule; D-046)" %
                  (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), t_phase1), flush=True)
    # ------------------------------------------------------------------ phase 2
    t2 = time.time()
    min_n = 1 if smoke else C.MIN_GROUP
    kept = []
    for ci, c in enumerate(cells):
        n_ok = len(names.get(ci, []))
        if n_ok < min_n or len(names0.get(ci, [])) != n_ok:
            if n_ok:
                errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)",
                               "error": "cell dropped: %d instruments left, minimum %d (real / zero-cost passes: %d / %d)" % (
                                   n_ok, min_n, n_ok, len(names0.get(ci, [])))})
            continue
        kept.append((ci, c))
    for ci in names:
        names[ci].sort()
    for ci in names0:
        names0[ci].sort()

    def t2_of(rt, nm):
        return [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(rt), "names": nm[ci], "defs": defs} for ci, c in kept]
    res2 = C.pool_map(lib.cell_stats_worker, t2_of(raw, names), nproc=a.nproc)
    res2z = C.pool_map(lib.cell_stats_worker, t2_of(raw0, names0), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ok_cells, wl, desc = [], [], [], [], [], [], [], []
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
        wl += r["wl"]
        desc += r["desc"]
        cinfo.append(r["info"] | {"n_definitions_counted": len(defs)})
        ok_cells.append((ci, c, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(
        columns={c_: c_ + "_zero" for c_ in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide = wide.merge(zc, on="variant_id", how="left")
    wlt = pd.DataFrame(wl)
    for p in ("A", "B"):
        x = wlt[wlt["part"] == p].drop(columns="part").rename(columns={k: k + "_" + p for k in ("n_pos", "sum_pos", "n_neg", "sum_neg")})
        wide = wide.merge(x, on="variant_id", how="left")
    parts = wide["filter"].str.split("-", expand=True)
    wide["stretch"], wide["vol"], wide["entry"], wide["trend"] = parts[0], parts[1], parts[2], parts[3]
    cnt = wide
    counts = stats.counts_table(cnt)
    print("phase 2 done: %d definition x cell rows, %.0fs" % (len(wide), time.time() - t2), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # ------------------------------------------------------------------ phase 3
    t3 = time.time()
    passers = cnt[cnt["pass_A"]]
    tasks3 = []
    for cid, (ci, c, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        items = [{"def_id": didx[(r.stretch, r.vol, r.entry, r.trend, r.exit)], "exit": r.exit, "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}}
                 for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci],
                           "boundary": inf["boundary_epoch"], "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(lib.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    pb = passers[BENCH_KEEP].merge(bench, on="variant_id", how="left") if len(bench) else passers[BENCH_KEEP].copy()
    print("phase 3 done: %d part-A passers, %d benchmarked, %.0fs" % (len(passers), len(bench), time.time() - t3), flush=True)
    surv = cnt[cnt["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    # ------------------------------------------------------------------ analysis tables
    yr_df, ins_df = pd.DataFrame(), pd.DataFrame()
    if len(surv):
        cl = [(c, names[ci]) for ci, c, _ in ok_cells]
        yr_df, ins_df = analysis.survivor_breakdown(surv, cl, str(raw), SP.CellRaw, SP.def_arrays)
    fdf = pd.DataFrame(funnel)
    table(results, "x15_results.csv.gz")
    table(wide, "x15_definitions.csv.gz")
    table(counts, "x15_counts.csv")
    table(surv, "x15_survivors.csv")
    table(pb, "x15_partA_passers_benchmark.csv")
    table(yr_df, "x15_survivors_by_year.csv")
    table(ins_df, "x15_survivors_by_instrument.csv")
    for k, df in analysis.all_splits(wide).items():
        table(df, "x15_split_%s.csv" % k)
    table(analysis.entry_by_cell(wide), "x15_entry_by_cell.csv")
    table(analysis.descriptive(pd.DataFrame(desc)), "x15_descriptive.csv")
    table(cells_df, "x15_cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "x15_instruments.csv")
    table(fdf, "x15_signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "x15_skipped_units.csv")
    # ------------------------------------------------------------------ registry (one row per definition x cell, all counted)
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        dd, vv, nn, ff = r["filter"].split("-")
        text = lib.rules_text(dd, vv, nn, ff, r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(cnt), "registry rows %d vs definitions %d" % (len(reg), len(cnt))
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3p.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "phase1_s": round(t_phase1, 1), "date_range": date_range, "smoke": smoke, "tfs": tfs,
             "n_definitions_x_cells_counted": int(len(cnt)), "n_definitions_per_cell": len(defs), "n_sets": a.n_sets,
             "benchmark_seed": randbench.SEED, "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)),
             "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "EXHAUSTION-S3P:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "/".join(tfs), "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(cnt)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        line = ",".join(cols.get(k, "") for k in header) + "\n"
        with open(SUMMARY, "ab") as fh:
            fh.write(line.encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(cnt), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
