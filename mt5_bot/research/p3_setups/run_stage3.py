# -*- coding: utf-8 -*-
"""Search stage 3: price-action setups (programme v1.6 s3c) on DISCOVERY data. One logged run (run ID P3-NNNN).

    python research/p3_setups/run_stage3.py --tf H1,H4,D1 [--limit N] [--out DIR] [--runs-root DIR] [--nproc N]
                                            [--source real|toy] [--smoke-toy] [--n-sets 500] [--registry PATH | --no-registry]

Definitions (setup x filter x exit x cell) are fixed in the programme (s3c) and in research/p3_setups/sim/*.py; nothing is tuned
after results. Smoke runs (--limit, --smoke-toy) REQUIRE --out and write everything (tables, figures, findings, run folder,
registry) below it; nothing of a smoke run may be read or acted on.
Phase 1 per instrument: bars (stage-1 loader, D-034/D-035), signals of every applicable setup, all definitions, trades cached under
runs/<run_id>/raw/ (git-ignored). Phase 2 per cell: statistics, survivor rule. Phase 3: random benchmark of every part-A passer."""
import argparse
import hashlib
import json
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
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_search2 import bbrerun as BB  # noqa: E402
from research.p3_atlas import registry_rows as summary_registry  # noqa: E402
from research.p3_setups.sim import adapter, core, defs, figs, pipeline, randbench, stats  # noqa: E402

REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe",
            "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate", "profit_factor",
            "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]
FAMILY = "s3_setups"
DEFAULT_REGISTRY = MT5 / "reports" / "registry_stage3.csv.gz"


class Ctx:
    def __init__(self, a, dh):
        self.a, self.dh = a, dh
        self.t0 = time.time()
        self.out = Path(a.out)
        self.tables, self.figures = self.out / "tables", self.out / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figures.mkdir(parents=True, exist_ok=True)
        runs_root = a.runs_root or (str(self.out / "runs") if (a.limit or a.smoke_toy) else None)
        self.run = runlog.new_run("P3", script="research/p3_setups/run_stage3.py", args=sys.argv[1:], data_hash=dh,
                                  export_name=C.EXPORT, runs_root=runs_root)
        self.run["study"] = "S3-setups"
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
        write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p


def write_table(df, path, footer):
    """CSV with the run footer as first comment line (read with pd.read_csv(comment='#')); .gz compressed."""
    import gzip
    path = Path(path)
    text = "# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g")
    if path.suffix == ".gz":
        with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def errors_df(errors):
    return pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"])


def build_cells(a, src, tfs):
    if a.smoke_toy:
        cells = pipeline.toy_cells(tfs)
    else:
        cells = []
        for tf in tfs:
            cells += V.cell_rows(tf)
    cells = V.select_cells(cells, getattr(a, "only", None))
    out = []
    for c in cells:
        setups = [s for s in src.SETUPS if src.applicable(s, c["tf"], c["group"])]
        if not setups:
            continue
        out.append({**c, "setups": setups, "defs": defs.definitions(setups, c["tf"])})
    return out


def registry_rows(ctx, reg_all):
    rows = []
    for r in reg_all:
        text = "S3 | %s %s | filter: %s | exit: %s %s | %s" % (r["setup"], defs.SETUP_NAMES.get(r["setup"], ""), defs.FILTER_TEXT[r["filter"]],
                                                              r["exit"], defs.EXIT_TEXT[r["exit"]], defs.COMMON_TEXT)
        f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
        rows.append({"variant_id": r["variant_id"], "run_id": ctx.run_id, "date": ctx.date, "phase": "3", "family": FAMILY,
                     "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                     "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]),
                     "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                     "score": "", "passes_gates": ""})
    return pd.DataFrame(rows, columns=REG_COLS)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="H1,H4,D1")
    ap.add_argument("--out", default=None, help="output folder (default research/p3_setups; REQUIRED for smoke runs)")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell (pipeline check only)")
    ap.add_argument("--nproc", type=int, default=C.NPROC)
    ap.add_argument("--source", default="real", choices=("real", "toy"))
    ap.add_argument("--smoke-toy", action="store_true", help="synthetic units and toy signals, no market data")
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--registry", default=None)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--cells", default="", help="comma list tf|track|group: run only these cells (pure selection)")
    ap.add_argument("--cell-order", default=None,
                    help="csv with tf,track,group in the order of an earlier full run (s3_cells.csv): the cell's position there is its "
                         "random-benchmark seed key, so a --cells run draws the same random sets as the full run (default: position among the cells run)")
    ap.add_argument("--bb", action="store_true", help="broken-bar rerun (s3l): BB- ids appended to the registry, summary SETUPS-S3-BB")
    a = ap.parse_args(argv)
    a.only = V.parse_cells(a.cells)
    smoke = bool(a.limit or a.smoke_toy)
    if smoke and not a.out:
        ap.error("smoke runs (--limit / --smoke-toy) need --out pointing at a scratch folder")
    if a.smoke_toy:
        a.source = "toy"
    a.out = a.out or str(HERE)
    tfs = [t.strip() for t in a.tf.split(",") if t.strip()]
    for t in tfs:
        if t not in C.TFS:
            ap.error("unknown timeframe %s" % t)
    src = adapter.get(a.source)
    dh = "toy-synthetic-no-market-data" if a.smoke_toy else dl.data_hash(C.REPO, C.EXPORT)
    ctx = Ctx(a, dh)
    ctx.run["source"] = a.source
    raw = ctx.run.dir / "raw"
    raw.mkdir(exist_ok=True)
    cells = build_cells(a, src, tfs)
    errors, drops = [], []
    # ---------------------------------------------------------------- phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        errors.extend(c.get("dropped", []))
        for ii, r in enumerate(rows):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw),
                          "source": a.source, "defs": c["defs"], "cell_i": ci})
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
        if n_ok < (C.MIN_GROUP if not a.limit else 1) and not a.smoke_toy:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)",
                           "error": "cell dropped (D-034): %d instruments left, minimum %d" % (n_ok, C.MIN_GROUP)})
            continue
        if n_ok == 0:
            continue
        kept.append((ci, c))
    ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
        dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True)) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), t_phase1), flush=True)
    # ---------------------------------------------------------------- phase 2
    t2 = time.time()
    tasks2 = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"]}
              for ci, c in kept]
    res2 = C.pool_map(pipeline.cell_stats_worker, tasks2, nproc=a.nproc)
    rows, reg_all, funnel, reasons, cinfo = [], [], [], [], []
    ok_cells = []
    for (ci, c), tk, r in zip(kept, tasks2, res2):
        if "error" in r:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "stats: " + r["error"]})
            continue
        rows += r["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        reasons += r["reasons"]
        cinfo.append(r["info"] | {"n_definitions": len(c["defs"]), "setups": ",".join(c["setups"])})
        ok_cells.append((ci, c, tk, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows, %.0fs" % (len(wide), time.time() - t2), flush=True)
    # ---------------------------------------------------------------- phase 3
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    tasks3 = []
    order_map = None
    if a.cell_order:
        o = pd.read_csv(a.cell_order, comment="#")
        order_map = {(r.tf, r.track, r.group): k for k, r in enumerate(o.itertuples(index=False))}
    for pos, (ci, c, tk, inf) in enumerate(ok_cells):
        cid = pos if order_map is None else order_map[(c["tf"], c["track"], c["group"])]
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "exit": r.exit, "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}}
                 for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci],
                           "boundary": inf["boundary_epoch"], "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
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
    print("phase 3 done: %d part-A passers benchmarked, %.0fs" % (len(passers), time.time() - t3), flush=True)
    # ---------------------------------------------------------------- tables
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    summary = stats.setup_summary(wide)
    cells_df = pd.DataFrame(cinfo)
    if len(cells_df):
        cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    ctx.table(results, "s3_results.csv.gz")
    ctx.table(wide, "s3_definitions.csv.gz")
    ctx.table(counts, "s3_counts.csv")
    ctx.table(surv, "s3_survivors.csv")
    ctx.table(pb, "s3_partA_passers_benchmark.csv")
    ctx.table(summary, "s3_setup_summary.csv")
    ctx.table(cells_df, "s3_cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "s3_instruments.csv")
    ctx.table(pd.DataFrame(funnel), "s3_signal_funnel.csv.gz")
    ctx.table(pd.DataFrame(reasons), "s3_exit_reasons.csv.gz")
    ctx.table(errors_df(errors), "s3_skipped_units.csv")
    reg = registry_rows(ctx, reg_all)
    reg_path = None
    if not a.no_registry:
        reg_path = Path(a.registry) if a.registry else (DEFAULT_REGISTRY if not smoke else Path(a.out) / "registry_stage3.csv.gz")
        assert reg["variant_id"].is_unique
        if a.bb:
            BB.append_stage_registry(reg_path, reg)
            summary_registry.append([BB.summary_row("SETUPS-S3-BB:%s" % ctx.run_id, ctx.run_id, ctx.date, FAMILY,
                                                 "S3 broken-bar rerun | " + defs.COMMON_TEXT, ctx.dh, len(reg), "/".join(tfs))])
        else:
            reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        ctx.outputs.append(str(reg_path))
    figs.make_figures(wide, ctx)
    from research.p3_setups import make_findings
    ctx.outputs.append(str(make_findings.write(Path(a.out))))
    sim_s = float(info_df["sim_seconds"].sum()) if "sim_seconds" in info_df else float("nan")
    bars_x_def = float((info_df["n_bars"] * info_df["definition_runs"]).sum()) if len(info_df) else 0.0
    notes = {"wall_seconds": round(time.time() - ctx.t0, 1), "phase1_s": round(t_phase1, 1), "n_unit_errors": len(errors),
             "date_range": ctx.date_range, "source": a.source, "smoke": smoke, "tf": tfs, "n_definitions_x_cells": int(len(wide)),
             "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "kernel_seconds": round(sim_s, 2),
             "kernel_bar_runs": bars_x_def, "kernel_signals_processed": int(info_df["signals_processed"].sum()) if len(info_df) else 0,
             "kernel_definition_runs": int(info_df["definition_runs"].sum()) if len(info_df) else 0,
             "kernel_bar_runs_per_s": (bars_x_def / sim_s) if sim_s > 0 else None,
             "kernel_signals_per_s": (float(info_df["signals_processed"].sum()) / sim_s) if sim_s > 0 else None,
             "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(ctx.run, ctx.outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d" % (ctx.run_id, len(wide), len(passers), len(surv)))
    return ctx.run_id


if __name__ == "__main__":
    main()
