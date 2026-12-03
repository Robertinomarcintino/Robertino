# -*- coding: utf-8 -*-
"""Search stage 3i: mirror trades (programme v1.12 s3i) on DISCOVERY data. One logged run (run ID P3-NNNN); the zero-cost version (spread 0, commission 0)
of every original and mirror definition is simulated inside the same run and is not counted.

    python research/p3_mirror/run_stage3i.py --tf H1,H4,D1 [--limit N] [--out DIR] [--runs-root DIR] [--nproc N] [--n-sets 500]

Smoke runs (--limit) REQUIRE --out and write everything below it (no registry row); nothing of a smoke run may be read or acted on."""
import argparse
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_indicators import defs as D3F, randbench  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_mirror import figs, pipeline  # noqa: E402

FAMILY = "s3i_mirror"
REG_COLS = R3.REG_COLS
DEFAULT_REGISTRY = MT5 / "reports" / "registry_stage3i.csv.gz"
SUMMARY_REGISTRY = MT5 / "reports" / "registry.csv"
SCRIPT = "research/p3_mirror/run_stage3i.py"
FILTER_TEXT = {"none": "no filter", "trend": "the original's higher-timeframe trend filter (the mirror trades against the trend)",
               "trend_session": "the original's trend and 09:00-18:59 server time filter"}
COMMON_TEXT = ("stage 3i mirror trades (programme v1.12 s3i) | opposite side at the same moment, stop at the original's 2 R target, target at the original's stop, "
               "at most 64 bars; market <-> market, original limit <-> mirror stop entry, original stop <-> mirror limit entry | D-034 unit loading, D-035 spread "
               "test, effective spread + published commission, no financing | original stop floor 0.5 A, skip beyond 4 A | one position per instrument and definition | cm-mt5-0.1")


class Ctx:
    def __init__(self, a, dh):
        self.a, self.dh = a, dh
        self.t0 = time.time()
        self.out = Path(a.out)
        self.tables, self.figures = self.out / "tables", self.out / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figures.mkdir(parents=True, exist_ok=True)
        runs_root = a.runs_root or (str(self.out / "runs") if a.limit else None)
        self.run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
        self.run["study"] = "S3i-mirror"
        self.outputs = []
        self.date_range = "pending"
        self.date = time.strftime("%Y-%m-%d", time.gmtime())

    @property
    def run_id(self):
        return self.run.run_id

    @property
    def footer(self):
        return runlog.figure_footer(self.run_id, self.dh, self.date_range)

    def table(self, df, name):
        p = self.tables / name
        R3.write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p


def registry_rows(ctx, reg_all):
    rows = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        text = "S3i | mirror of %s %s | filter: %s | exit: M1 mirror of E1 | %s" % (r["setup"], pipeline.NAMES[r["setup"]], FILTER_TEXT[r["filter"]], COMMON_TEXT)
        rows.append({"variant_id": r["variant_id"], "run_id": ctx.run_id, "date": ctx.date, "phase": "3", "family": FAMILY,
                     "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                     "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]),
                     "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                     "score": "", "passes_gates": ""})
    return pd.DataFrame(rows, columns=REG_COLS)


def append_summary_row(path: Path, run_id: str, ctx_date: str, dh: str, n_defs: int, reg: pd.DataFrame):
    """ONE summary row MIRROR-S3I:<run id> in a single write (n_trades = definition count)."""
    rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": "MIRROR-S3I:%s" % run_id, "run_id": run_id, "date": ctx_date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash,
            "instrument_group": "all", "timeframe": "H1;H4;D1", "direction": "both", "period": "discovery", "data_hash": dh[:16],
            "cost_model": "cm-mt5-0.1", "n_trades": str(int(n_defs))}
    header = pd.read_csv(path, nrows=0).columns.tolist()
    line = ",".join(cols.get(k, "") for k in header) + "\n"
    with open(path, "ab") as fh:                 # O_APPEND: one write call
        fh.write(line.encode("utf-8"))
    return line


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="H1,H4,D1")
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=1)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--registry", default=None)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    a.out = a.out or str(HERE)
    tfs = [t.strip() for t in a.tf.split(",") if t.strip()]
    for t in tfs:
        if t not in C.TFS:
            ap.error("unknown timeframe %s" % t)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    ctx = Ctx(a, dh)
    ctx.run["source"] = "real"
    raw = ctx.run.dir / "raw"
    raw.mkdir(exist_ok=True)
    cells = []
    for tf in tfs:
        for c in V.cell_rows(tf):
            cells.append({**c, "defs": pipeline.definitions(c["tf"], c["group"])})
    errors = []
    # ---------------------------------------------------------------- phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        errors.extend(c.get("dropped", []))
        for ii, r in enumerate(rows):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "defs": c["defs"], "cell_i": ci})
    w = {"H1": 12, "H4": 3, "D1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(pipeline.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, infos = {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        names.setdefault(tk["cell_i"], []).append(r["name"])
        infos.append(r["info"])
    t_phase1 = time.time() - t1
    info_df = pd.DataFrame(infos)
    kept = []
    for ci, c in enumerate(cells):
        n_ok = len(names.get(ci, []))
        if n_ok < (C.MIN_GROUP if not a.limit else 1):
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)",
                           "error": "cell dropped (D-034): %d instruments left, minimum %d" % (n_ok, C.MIN_GROUP)})
            continue
        kept.append((ci, c))
    ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
        dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True)) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), t_phase1), flush=True)
    # ---------------------------------------------------------------- phase 2
    tasks2 = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"]} for ci, c in kept]
    res2 = C.pool_map(pipeline.cell_stats_worker, tasks2, nproc=a.nproc)
    rows, reg_all, funnel, anat, cinfo, ok_cells = [], [], [], [], [], []
    for (ci, c), tk, r in zip(kept, tasks2, res2):
        if "error" in r:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "stats: " + r["error"]})
            continue
        rows += r["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        anat += r["anat"]
        cinfo.append(r["info"] | {"n_definitions": len(c["defs"])})
        ok_cells.append((ci, c, tk, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    counts = stats.counts_table(wide)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    print("phase 2 done: %d definition x cell rows" % len(wide), flush=True)
    # ---------------------------------------------------------------- comparison (original and mirror, net and zero cost)
    tasks_c = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"],
                "boundary": inf["boundary_epoch"]} for ci, c, tk, inf in ok_cells]
    cmp_rows = [x for r in C.pool_map(pipeline.compare_worker, tasks_c, nproc=a.nproc) for x in r["rows"]]
    compare = pd.DataFrame(cmp_rows)
    # ---------------------------------------------------------------- phase 3: random benchmark
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    tasks3 = []
    for cid, (ci, c, tk, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "exit": r.exit, "variant_id": r.variant_id, "setup": r.setup,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"],
                           "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(pipeline.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
            "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "pass_B", "survivor"]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(passers) else passers[keep].assign()
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers benchmarked, %.0fs" % (len(passers), time.time() - t3), flush=True)
    # ---------------------------------------------------------------- tables
    summary = stats.setup_summary(wide)
    ctx.table(results, "results.csv.gz")
    ctx.table(wide, "definitions.csv.gz")
    ctx.table(counts, "counts.csv")
    ctx.table(surv, "survivors.csv")
    ctx.table(pb, "partA_passers_benchmark.csv")
    ctx.table(summary, "setup_summary.csv")
    ctx.table(compare, "compare_original_mirror.csv.gz")
    ctx.table(cells_df, "cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    ctx.table(pd.DataFrame(funnel), "signal_funnel.csv.gz")
    ctx.table(pd.DataFrame(anat), "anatomy.csv.gz")
    ctx.table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg = registry_rows(ctx, reg_all)
    reg_path = None
    if not a.no_registry:
        reg_path = Path(a.registry) if a.registry else (DEFAULT_REGISTRY if not smoke else Path(a.out) / "registry_stage3i.csv.gz")
        assert reg["variant_id"].is_unique
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        ctx.outputs.append(str(reg_path))
    figs.make_figures(compare, ctx)
    sim_s = float(info_df["sim_seconds"].sum()) if "sim_seconds" in info_df else float("nan")
    notes = {"wall_seconds": round(time.time() - ctx.t0, 1), "phase1_s": round(t_phase1, 1), "n_unit_errors": len(errors), "date_range": ctx.date_range,
             "source": "real", "smoke": smoke, "tf": tfs, "n_definitions_x_cells": int(len(wide)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED,
             "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "kernel_seconds": round(sim_s, 2), "registry": str(reg_path) if reg_path else None,
             "zero_cost": "simulated inside this run, not counted"}
    runlog.finish_run(ctx.run, ctx.outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry and not a.registry:
        append_summary_row(SUMMARY_REGISTRY, ctx.run_id, ctx.date, dh, len(wide), reg)       # the single summary row, last, one write
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d" % (ctx.run_id, len(wide), len(passers), len(surv)))
    return ctx.run_id


if __name__ == "__main__":
    main()
