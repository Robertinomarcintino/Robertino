# -*- coding: utf-8 -*-
"""Search stage 3j: stop audit (programme v1.13 s3j) on DISCOVERY data. One logged run (run ID P3-NNNN).

    python research/p3_stopaudit/run_stage3j.py --tf H1,H4,D1 [--limit N] [--out DIR] [--runs-root DIR] [--nproc N]

Part 1 (descriptive, not counted): after the stop-out and the largest favourable / adverse moves, base trades against random entries (20 sets).
Part 2 (counted): variants P1.5, P2, P3, R2, R3, N0 on exactly the base entries; net and zero cost. The section 3c random benchmark (500 sets) is run for the
part-A passers (not N0: no stop). Loader state: D-046 broken-bar rule on, asserted for every unit.
Smoke runs (--limit) REQUIRE --out and write everything below it (no registry row); nothing of a smoke run may be read or acted on."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_stopaudit")       # private cache (run-log I-019)
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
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
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_stopaudit import figs, pipeline  # noqa: E402

FAMILY = "s3j_stopaudit"
REG_COLS = R3.REG_COLS
DEFAULT_REGISTRY = MT5 / "reports" / "registry_stage3j.csv.gz"
SUMMARY_REGISTRY = MT5 / "reports" / "registry.csv"
SCRIPT = "research/p3_stopaudit/run_stage3j.py"
FILTER_TEXT = {"none": "no filter", "trend": "the setup's higher-timeframe trend filter", "trend_session": "the trend and 09:00-18:59 server time filter"}
VARIANT_TEXT = {"P1.5": "stop 1.5 x the original distance, target at the original target price, 64 bars",
                "P2": "stop 2 x the original distance, target at the original target price, 64 bars",
                "P3": "stop 3 x the original distance, target at the original target price, 64 bars",
                "R2": "stop 2 x the original distance, target 2 R of the wider stop, 64 bars",
                "R3": "stop 3 x the original distance, target 2 R of the wider stop, 64 bars",
                "N0": "no stop, target at the original target price else close of bar 64, R on the original stop distance (analysis only, cannot become a candidate)"}
COMMON_TEXT = ("stage 3j stop audit (programme v1.13 s3j) | same entries as the base E1 definition (stop 1 R, target 2 R, 64 bars), R on the variant's own risk | "
               "D-034 unit loading, D-035 spread test, effective spread + published commission, no financing | original stop floor 0.5 A, skip beyond 4 A | cm-mt5-0.1")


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
        self.run["study"] = "S3j-stopaudit"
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
        if r["exit"] == "E1":
            continue                                             # the base E1 row is a reference, not a variant of this run
        text = "S3j | %s %s | filter: %s | variant %s: %s | %s" % (r["setup"], pipeline.NAMES[r["setup"]], FILTER_TEXT[r["filter"]], r["exit"],
                                                                   VARIANT_TEXT[r["exit"]], COMMON_TEXT)
        rows.append({"variant_id": r["variant_id"], "run_id": ctx.run_id, "date": ctx.date, "phase": "3", "family": FAMILY,
                     "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                     "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]),
                     "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                     "score": "", "passes_gates": ""})
    return pd.DataFrame(rows, columns=REG_COLS)


def append_summary_row(path: Path, run_id: str, ctx_date: str, dh: str, n_defs: int, reg: pd.DataFrame):
    """ONE summary row STOPAUDIT-S3J:<run id> in a single write (n_trades = number of registered definitions = variant x definition x cell)."""
    rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": "STOPAUDIT-S3J:%s" % run_id, "run_id": run_id, "date": ctx_date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash,
            "instrument_group": "all", "timeframe": "H1;H4;D1", "direction": "both", "period": "discovery", "data_hash": dh[:16],
            "cost_model": "cm-mt5-0.1", "n_trades": str(int(n_defs))}
    header = pd.read_csv(path, nrows=0).columns.tolist()
    line = ",".join(cols.get(k, "") for k in header) + "\n"
    with open(path, "ab") as fh:                 # O_APPEND: one write call
        fh.write(line.encode("utf-8"))
    return line


METRICS = ["share_stopped", "share_right", "depth_le_1.25", "depth_le_1.5", "depth_le_2", "depth_le_3",
           "mfe_q25", "mfe_q50", "mfe_q75", "mae_q25", "mae_q50", "mae_q75"]


def _metrics(g: pd.DataFrame) -> pd.DataFrame:
    g = g.copy()
    with np.errstate(all="ignore"):
        g["share_stopped"] = g["n_stopped"] / g["n_complete"].where(g["n_complete"] > 0)
        g["share_right"] = g["n_right"] / g["n_stopped"].where(g["n_stopped"] > 0)
        for d_ in pipeline.DEPTHS:
            g["depth_le_%g" % d_] = g["n_depth_%g" % d_] / g["n_right"].where(g["n_right"] > 0)
    for m_ in ("mfe", "mae"):
        for q in (25, 50, 75):
            g["%s_q%d" % (m_, q)] = g["%s_q%d" % (m_, q)]
    return g


def part1_table(rows: list, n_random_sets: int) -> pd.DataFrame:
    """Real (set 0) next to random (sets 1..): per level key and part the real counts and metrics, the mean over the random sets and the 2.5th / 97.5th
    percentiles of the random sets (the 95% band of one set of the real size)."""
    df = _metrics(pd.DataFrame(rows))
    keys = [c for c in ("level", "tf", "cell", "setup", "filter", "part") if c in df.columns]
    real = df[df["set"] == 0].drop(columns=["set"])
    rnd = df[df["set"] > 0]
    keep = real[keys + ["n_trades", "n_incomplete", "n_complete", "n_stopped", "n_right"] + METRICS].copy()
    keep = keep.rename(columns={m: m + "_real" for m in METRICS})
    gb = rnd.groupby(keys, dropna=False)
    mean = gb[METRICS + ["n_complete", "n_stopped", "n_right"]].mean().add_suffix("_rand_mean")
    lo = gb[METRICS].quantile(0.025).add_suffix("_rand_lo")
    hi = gb[METRICS].quantile(0.975).add_suffix("_rand_hi")
    nset = gb["set"].nunique().rename("n_sets")
    out = keep.merge(pd.concat([mean, lo, hi, nset], axis=1).reset_index(), on=keys, how="left")
    out["share_right_diff"] = out["share_right_real"] - out["share_right_rand_mean"]
    out["share_right_outside_band"] = (out["share_right_real"] < out["share_right_rand_lo"]) | (out["share_right_real"] > out["share_right_rand_hi"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="H1,H4,D1")
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=pipeline.N_SETS_P1)
    ap.add_argument("--n-bench-sets", type=int, default=500)
    ap.add_argument("--registry", default=None)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    if a.nproc > 2:
        ap.error("at most 2 processes (shared machine)")
    a.out = a.out or str(HERE)
    tfs = [t.strip() for t in a.tf.split(",") if t.strip()]
    for t in tfs:
        if t not in C.TFS:
            ap.error("unknown timeframe %s" % t)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    ctx = Ctx(a, dh)
    ctx.run["source"] = "real"
    ctx.run["broken_bar_rule"] = "D-046"
    raw = ctx.run.dir / "raw"
    raw.mkdir(exist_ok=True)
    cells = []
    for tf in tfs:
        for c in V.cell_rows(tf):
            cells.append({**c, "bdefs": pipeline.base_definitions(c["tf"], c["group"]), "defs": pipeline.definitions(c["tf"], c["group"])})
    errors = []
    # ---------------------------------------------------------------- phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        errors.extend(c.get("dropped", []))
        for ii, r in enumerate(rows):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "bdefs": c["bdefs"], "cell_i": ci})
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
    if len(info_df):
        assert set(info_df["broken_bar_rule"]) == {"D-046"}, "broken-bar rule not on for every unit: %s" % sorted(set(info_df["broken_bar_rule"]))
    print("phase 1 done: %d instruments, %.0fs, E1 mismatches (variant kernel vs base) = %d" % (len(info_df), t_phase1, int(info_df["e1_mismatch"].sum())), flush=True)
    # ---------------------------------------------------------------- phase 2: statistics per definition (setup x filter x variant)
    tasks2 = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"]} for ci, c in kept]
    res2 = C.pool_map(pipeline.cell_stats_worker, tasks2, nproc=a.nproc)
    rows, reg_all, funnel, overlap, cinfo, ok_cells = [], [], [], [], [], []
    for (ci, c), tk, r in zip(kept, tasks2, res2):
        if "error" in r:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "stats: " + r["error"]})
            continue
        rows += r["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        overlap += r["overlap"]
        cinfo.append(r["info"] | {"n_definitions": len(c["defs"])})
        ok_cells.append((ci, c, tk, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    var_wide = wide[wide["exit"] != "E1"]
    counts = []
    for scope, d in [("all variants", var_wide)] + [("variant=" + v, var_wide[var_wide["exit"] == v]) for v in pipeline.VARS[1:]] + \
                    [("tf=" + tf, var_wide[var_wide["tf"] == tf]) for tf in tfs] + [("E1 reference (not counted)", wide[wide["exit"] == "E1"])]:
        n = len(d)
        ea, es = stats.chance(n)
        counts.append({"scope": scope, "tested": n, "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                       "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es, "defs_with_no_trade": int((d["n_all"].fillna(0) == 0).sum())})
    for v in pipeline.VARS[1:]:
        for tf in tfs:
            d = var_wide[(var_wide["exit"] == v) & (var_wide["tf"] == tf)]
            ea, es = stats.chance(len(d))
            counts.append({"scope": "variant=%s tf=%s" % (v, tf), "tested": len(d), "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                           "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es, "defs_with_no_trade": int((d["n_all"].fillna(0) == 0).sum())})
    counts = pd.DataFrame(counts)
    print("phase 2 done: %d definition x variant x cell rows" % len(wide), flush=True)
    # ---------------------------------------------------------------- comparison (net and zero cost)
    tasks_c = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "defs": c["defs"],
                "boundary": inf["boundary_epoch"]} for ci, c, tk, inf in ok_cells]
    compare = pd.DataFrame([x for r in C.pool_map(pipeline.compare_worker, tasks_c, nproc=a.nproc) for x in r["rows"]])
    # ---------------------------------------------------------------- part 1
    t3 = time.time()
    cell_specs = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "names": names[ci], "boundary": inf["boundary_epoch"]} for ci, c, tk, inf in ok_cells]
    cell_defs = [c["bdefs"] for ci, c, tk, inf in ok_cells]
    tasks_p = [{"set": s, "raw": str(raw), "cells": cell_specs, "cell_defs": cell_defs} for s in range(a.n_sets + 1)]
    res_p = C.pool_map(pipeline.part1_worker, tasks_p, nproc=a.nproc)
    p1rows, p1info = [], []
    for tk, r in zip(tasks_p, res_p):
        if "error" in r:
            errors.append({"tf": "", "track": "", "group": "", "symbol": "(part 1 set %d)" % tk["set"], "error": r["error"]})
            continue
        p1rows += r["rows"]
        p1info.append({"set": r["set"], "n_trades": r["n_trades"], "n_random_slots_without_eligible_bar": r["n_invalid"]})
    part1 = part1_table(p1rows, a.n_sets) if p1rows else pd.DataFrame()
    print("part 1 done: %d sets, %.0fs" % (len(p1info), time.time() - t3), flush=True)
    # ---------------------------------------------------------------- part-A passers: details and section 3c random benchmark
    passers = var_wide[var_wide["pass_A"]]
    surv = var_wide[var_wide["survivor"]]
    t4 = time.time()
    tasks_d, tasks_b = [], []
    for cid, (ci, c, tk, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = [{"def_id": didx[(q.setup, q.filter, q.exit)], "exit": q.exit, "variant_id": q.variant_id, "survivor": bool(q.survivor),
                  "obs": {"mean_A": q.mean_r_A, "t_A": q.t_weekly_A, "mean_B": q.mean_r_B, "t_B": q.t_weekly_B}} for q in p.itertuples(index=False)]
        if items:
            tasks_d.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"], "items": items})
        bi = [x for x in items if x["exit"] != "N0"]          # N0 has no stop: not representable in the benchmark kernel, cannot become a candidate
        for q in range(0, len(bi), 4):
            tasks_b.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"], "cell_id": cid,
                            "passers": [{"def_id": x["def_id"], "variant_id": x["variant_id"], "obs": x["obs"]} for x in bi[q:q + 4]], "n_sets": a.n_bench_sets})
    det = [x for x in C.pool_map(pipeline.detail_worker, tasks_d, nproc=a.nproc) if "error" not in x]
    pstats = pd.DataFrame([y for x in det for y in x["stats"]])
    pinst = pd.DataFrame([y for x in det for y in x["inst"]])
    pyear = pd.DataFrame([y for x in det for y in x["year"]])
    res_b = C.pool_map(pipeline.bench_worker, tasks_b, nproc=a.nproc) if tasks_b else []
    brows = []
    for tk, r_ in zip(tasks_b, res_b):
        if "error" in r_:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r_["error"]})
            continue
        brows += r_["rows"]
    bench = pd.DataFrame(brows)
    print("part-A passer details and benchmark done: %d passers, %d benchmarked, %.0fs" % (len(passers), len(bench), time.time() - t4), flush=True)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B",
            "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "pass_B", "survivor"]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep]
    # cells touched by the D-046 rule: at least one instrument lost bars
    touched = info_df[info_df["broken_bars_lost"] > 0][["tf", "track", "group", "symbol", "broken_bars", "broken_bars_lost"]]
    # ---------------------------------------------------------------- tables
    ctx.table(results, "results.csv.gz")
    ctx.table(wide, "definitions.csv.gz")
    ctx.table(counts, "counts.csv")
    ctx.table(surv[keep], "survivors.csv")
    ctx.table(pb, "partA_passers_benchmark.csv")
    ctx.table(pstats, "partA_passers_details.csv")
    ctx.table(pinst, "survivor_by_instrument.csv")
    ctx.table(pyear, "survivor_by_year.csv")
    ctx.table(touched, "d046_touched_units.csv")
    ctx.table(compare, "compare_variants.csv.gz")
    ctx.table(pd.DataFrame(overlap), "overlap_with_next_entry.csv")
    ctx.table(part1, "part1_levels.csv.gz")
    ctx.table(pd.DataFrame(p1info), "part1_sets.csv")
    ctx.table(cells_df, "cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    ctx.table(pd.DataFrame(funnel), "signal_funnel.csv.gz")
    ctx.table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg = registry_rows(ctx, reg_all)
    reg_path = None
    if not a.no_registry:
        reg_path = Path(a.registry) if a.registry else (DEFAULT_REGISTRY if not smoke else Path(a.out) / "registry_stage3j.csv.gz")
        assert reg["variant_id"].is_unique
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        ctx.outputs.append(str(reg_path))
    figs.make_figures(compare, part1, ctx)
    sim_s = float(info_df["sim_seconds"].sum()) if "sim_seconds" in info_df else float("nan")
    notes = {"wall_seconds": round(time.time() - ctx.t0, 1), "phase1_s": round(t_phase1, 1), "n_unit_errors": len(errors), "date_range": ctx.date_range,
             "source": "real", "smoke": smoke, "tf": tfs, "n_variant_definitions_x_cells": int(len(var_wide)), "n_part1_random_sets": a.n_sets,
             "part1_seed": pipeline.SEED_P1, "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "kernel_seconds": round(sim_s, 2),
             "registry": str(reg_path) if reg_path else None, "numba_cache_dir": os.environ.get("NUMBA_CACHE_DIR"),
             "random_benchmark_of_partA_passers": "run, 500 sets, not for N0", "broken_bar_rule": "D-046", "zero_cost": "simulated inside this run, not counted"}
    runlog.finish_run(ctx.run, ctx.outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry and not a.registry:
        append_summary_row(SUMMARY_REGISTRY, ctx.run_id, ctx.date, dh, len(reg), reg)       # the single summary row, last, one write
    print("RESULT %s variant_definitions_x_cells=%d partA_passers=%d survivors=%d" % (ctx.run_id, len(var_wide), len(passers), len(surv)))
    return ctx.run_id


if __name__ == "__main__":
    main()
