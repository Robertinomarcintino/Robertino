# -*- coding: utf-8 -*-
"""Search stage 3h: combinations (programme v1.10 s3h) on DISCOVERY data: H1 agreement / levels rules and H2 context model.
One logged run (run ID P3-NNNN) for both parts.

    python research/p3_combos/run_stage3h.py --tf H1,H4,D1 [--limit N] [--out DIR] [--runs-root DIR] [--nproc N] [--n-sets 500]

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

from threadpoolctl import threadpool_limits  # noqa: E402

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_setups.sim.pipeline import cell_dir  # noqa: E402
from research.p3_indicators import randbench  # noqa: E402
from research.p3_combos import defs, figs, h2, pipeline  # noqa: E402

FAMILY = "s3h_combinations"
FAMILY_B = "s3hb_combinations"
REG_COLS = R3.REG_COLS
DEFAULT_REGISTRY = MT5 / "reports" / "registry_stage3h.csv.gz"
SUMMARY_REGISTRY = MT5 / "reports" / "registry.csv"
SCRIPT = "research/p3_combos/run_stage3h.py"
P_L, P_B = 0.023, 0.023              # one-sided P(t >= 2), the chance rate of both H2 criteria


class Ctx:
    def __init__(self, a, dh):
        self.var = a.variant
        self.pre = "b_" if a.variant == "b" else ""
        self.a, self.dh = a, dh
        self.t0 = time.time()
        self.out = Path(a.out)
        self.tables, self.figures = self.out / "tables", self.out / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figures.mkdir(parents=True, exist_ok=True)
        runs_root = a.runs_root or (str(self.out / "runs") if a.limit else None)
        self.run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
        self.run["study"] = "S3hb-combinations-reduced-base" if a.variant == "b" else "S3h-combinations"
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
        p = self.tables / (self.pre + name)
        R3.write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p


def build_cells(tfs, variant=""):
    out = []
    for tf in tfs:
        for c in V.cell_rows(tf):
            out.append({**c, "defs": defs.h1_defs_of(variant)})
    return out


def reg_text(rule, filt, ex):
    return "S3h | %s %s | %s | filter: %s | exit: %s %s | %s" % (rule, defs.NAMES[rule], defs.RULE_TEXT[rule], defs.FILTER_TEXT[filt], ex,
                                                                 defs.EXIT_TEXT[ex], defs.COMMON_TEXT)


def registry_rows(ctx, reg_all):
    rows = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        text = reg_text(r["setup"], r["filter"], r["exit"])
        rows.append({"variant_id": r["variant_id"], "run_id": ctx.run_id, "date": ctx.date, "phase": "3", "family": FAMILY_B if ctx.var == "b" else FAMILY,
                     "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                     "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]),
                     "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                     "score": "", "passes_gates": ""})
    return pd.DataFrame(rows, columns=REG_COLS)


def append_summary_row(path: Path, run_id: str, ctx_date: str, dh: str, n_defs: int, reg: pd.DataFrame, variant: str = ""):
    """ONE summary row COMBOS-S3H:<run id> in a single write (n_trades = definition count, as INDICATORS-S3F:P3-0037). The file is read
    right before the append (header only) and only this line is appended."""
    rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
    cols = {"variant_id": ("COMBOS-S3HB:%s" if variant == "b" else "COMBOS-S3H:%s") % run_id, "run_id": run_id, "date": ctx_date, "phase": "3", "family": FAMILY_B if variant == "b" else FAMILY,
            "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "H1;H4;D1", "direction": "both", "period": "discovery",
            "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(n_defs))}
    header = pd.read_csv(path, nrows=0).columns.tolist()
    line = ",".join(cols.get(k, "") for k in header) + "\n"
    with open(path, "ab") as fh:                 # O_APPEND: one write call
        fh.write(line.encode("utf-8"))
    return line


# ------------------------------------------------------------------------------------------ reading table
BUCKETS = ((0, "0"), (1, "1"), (2, "2"), (3, "3+"))


def bucket(x):
    return np.minimum(np.asarray(x, np.int64), 3)


def reading_worker(task: dict) -> dict:
    """Mean R of all base signals by agree / levels (and, as a diagnostic, by agree without the stop-order families), part A / B / all,
    net and at zero cost (every signal simulated alone, exit E1)."""
    d = cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    bnd = int(task["boundary"])
    acc = {}

    def add(key, n_sig, n, s, s2):
        a = acc.setdefault(key, [0, 0, 0.0, 0.0])
        a[0] += n_sig
        a[1] += n
        a[2] += s
        a[3] += s2

    for nm in task["names"]:
        with np.load(d / (nm + ".h2.npz")) as z:
            if "agree" not in z.files:
                continue
            for mode, st, te, r in (("net", z["status_n"], z["t_ent_n"], z["r_n"]), ("zero", z["status_z"], z["t_ent_z"], z["r_z"])):
                filled = st == 0
                tsig = z["t_sig"]
                partA = np.where(filled, te < bnd, tsig < bnd)
                for kind in ("agree", "levels", "agree_ex"):
                    v = z[kind].astype(np.int64)
                    if kind == "agree_ex":
                        valid = v >= 0
                    else:
                        valid = np.ones(len(v), bool)
                    b = bucket(np.maximum(v, 0))
                    for part, pm in (("A", partA), ("B", ~partA), ("all", np.ones(len(v), bool))):
                        for bv, bl in BUCKETS:
                            m = valid & pm & (b == bv)
                            f = m & filled
                            rr = r[f].astype(np.float64)
                            add((mode, kind, part, bl), int(m.sum()), int(f.sum()), float(rr.sum()), float((rr * rr).sum()))
    rows = [{"tf": task["tf"], "track": task["track"], "group": task["group"], "mode": k[0], "kind": k[1], "part": k[2], "bucket": k[3],
             "n_signals": a[0], "n_trades": a[1], "sum_r": a[2], "sum_r2": a[3]} for k, a in acc.items()]
    return {"rows": rows}


# ------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="H1,H4,D1")
    ap.add_argument("--out", default=None, help="output folder (default research/p3_combos; REQUIRED for smoke runs)")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell (pipeline check only)")
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--registry", default=None)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--variant", default="", choices=["", "b"], help="b = H1b / H2b of programme v1.11 (reduced base)")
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
    cells = build_cells(tfs, a.variant)
    errors = []
    # ---------------------------------------------------------------- phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        errors.extend(c.get("dropped", []))
        for ii, r in enumerate(rows):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "cell_i": ci, "variant": a.variant})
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
    # ---------------------------------------------------------------- phase 2: H1 cell statistics
    t2 = time.time()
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
        cinfo.append(r["info"] | {"n_definitions_h1": len(c["defs"]), "n_definitions_h2": len(defs.h2_defs_of(a.variant))})
        ok_cells.append((ci, c, tk, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    counts = stats.counts_table(wide)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    print("phase 2 done: %d H1 definition x cell rows, %.0fs" % (len(wide), time.time() - t2), flush=True)
    # ---------------------------------------------------------------- phase 3: H1 random benchmark of part-A passers
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    tasks3 = []
    for cid, (ci, c, tk, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["tf"] == c["tf"]) & (passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(c["defs"])}
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "exit": r.exit, "variant_id": r.variant_id, "setup": r.setup,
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
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers benchmarked, %.0fs" % (len(passers), time.time() - t3), flush=True)
    # ---------------------------------------------------------------- reading table (all base signals, alone, E1)
    tasks_r = [{"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci],
                "boundary": inf["boundary_epoch"]} for ci, c, tk, inf in ok_cells]
    rr = C.pool_map(reading_worker, tasks_r, nproc=a.nproc)
    reading = pd.DataFrame([x for r in rr for x in r["rows"]])
    # ---------------------------------------------------------------- H2
    t4 = time.time()
    guard = h2.PartBGuard()
    h2_rows, flow, deciles, imps, corr_rows, reg_h2 = [], [], [], [], [], []
    for tf in tfs:
        cells_tf = [{"track": c["track"], "group": c["group"], "names": names[ci], "boundary_epoch": inf["boundary_epoch"], "cell_id": cid}
                    for cid, (ci, c, tk, inf) in enumerate(ok_cells) if c["tf"] == tf]
        if not cells_tf:
            errors.append({"tf": tf, "track": "", "group": "", "symbol": "(H2)", "error": "no cell left; H2 skipped"})
            continue
        g = h2.PartBGuard()                      # one guard per timeframe: a model per timeframe
        with threadpool_limits(limits=a.nproc):
            rowsA = h2.load_rows(str(raw), tf, cells_tf, "A", g)
            if len(rowsA["y"]) < 10000:
                errors.append({"tf": tf, "track": "", "group": "", "symbol": "(H2)", "error": "part-A sample too small (%d rows); H2 skipped" % len(rowsA["y"])})
                continue
            bnd_row = np.array([c["boundary_epoch"] for c in cells_tf], np.int64)[rowsA["cell"]]
            fro, last, p_last = h2.fit_and_freeze(rowsA, tf, g, boundary_of_row=bnd_row)
            assert g.frozen and g.b_reads == 0
            n_fit, n_last = int((~last).sum()), int(last.sum())
            cut_date = str(pd.Timestamp(int(fro.cut), unit="s").date())
            imps.append(h2.importance_table(fro, rowsA, last, tf))
            corr_L = h2.rank_corr(p_last, rowsA["y"][last])
            y_last = rowsA["y"][last]
            del rowsA
            # scoring of every base signal, part A and part B, once, with the frozen model and fixed thresholds
            for c in cells_tf:
                d = cell_dir(str(raw), tf, c["track"], c["group"])
                for nm in c["names"]:
                    with np.load(d / (nm + ".h2.npz")) as z:
                        X = z["X"]
                    np.save(d / (nm + ".pred.npy"), fro.predict(X) if len(X) else np.zeros(0, np.float32))
            rowsB = h2.load_rows(str(raw), tf, cells_tf, "B", g, with_pred=True)
        corr_B = h2.rank_corr(rowsB["pred"], rowsB["y"])
        deciles.append(h2.decile_table(rowsB["pred"], rowsB["y"], tf, "B"))
        deciles.append(h2.decile_table(p_last, y_last, tf, "last third of A"))
        corr_rows.append({"tf": tf, "rank_corr_last_third_A": corr_L, "rank_corr_B": corr_B, "n_last_third_A": n_last, "n_B": int(len(rowsB["y"]))})
        flow.append({"tf": tf, "n_cells": len(cells_tf), "n_fit_rows": n_fit, "n_last_third_rows": n_last, "n_B_rows": int(len(rowsB["y"])),
                     "cut_epoch": int(fro.cut), "cut_date": cut_date, "thr_K1": fro.thresholds["K1"], "thr_K2": fro.thresholds["K2"],
                     "thr_K3": fro.thresholds["K3"], "b_reads": g.b_reads, "model_frozen_before_B": True})
        del rowsB
        tk_tasks = []
        for c in cells_tf:
            for ii, nm in enumerate(c["names"]):
                tk_tasks.append({"tf": tf, "track": c["track"], "group": c["group"], "raw": str(raw), "name": nm, "thresholds": fro.thresholds,
                                 "cell_id": c["cell_id"], "inst": ii})
        kres = C.pool_map(pipeline.ktrades_worker, tk_tasks, nproc=a.nproc)
        bycell = {}
        for tkk, r in zip(tk_tasks, kres):
            if "error" in r:
                errors.append({"tf": tf, "track": tkk["track"], "group": tkk["group"], "symbol": tkk["name"], "error": "H2 rules: " + r["error"]})
                continue
            for x in r["rows"]:
                bycell.setdefault((tkk["cell_id"], x["rule"]), []).append((tkk["inst"], x))
        for c in cells_tf:
            cell = "%s:%s" % (c["track"], c["group"])
            for rule0 in defs.H2_RULES:
                rule = rule0 + ("b" if a.variant == "b" else "")
                parts = bycell.get((c["cell_id"], rule0), [])
                cat = {k: (np.concatenate([x[k] for _, x in parts]) if parts else np.zeros(0)) for k in
                       ("r", "t_entry", "t_sig", "stop_a", "floor")}
                cat["inst"] = np.concatenate([np.full(len(x["r"]), ii, np.int32) for ii, x in parts]) if parts else np.zeros(0, np.int32)
                j = h2.judge_rows(tf, {}, rule, cat, fro.cut, c["boundary_epoch"])
                vid = defs.variant_id(rule, "none", "E1", tf, c["track"], c["group"])
                n_sig = int(sum(x["n_signals"] for _, x in parts))
                h2_rows.append({"tf": tf, "track": c["track"], "group": c["group"], "cell": cell, "setup": rule, "filter": "none", "exit": "E1",
                                "variant_id": vid, "threshold": fro.thresholds[rule0], "n_signals_above": n_sig, **j})
                reg_h2.append({"variant_id": vid, "setup": rule, "filter": "none", "exit": "E1", "cell": cell, "tf": tf,
                               "n_trades": int(j["n_all"]), "win_rate": j["win_rate_all"], "profit_factor": j["pf_all"],
                               "reward_risk": j["reward_risk_all"]})
        print("H2 %s done" % tf, flush=True)
    h2df = pd.DataFrame(h2_rows)
    print("H2 done: %d definition x cell rows, %.0fs" % (len(h2df), time.time() - t4), flush=True)
    # ---------------------------------------------------------------- tables
    h1_counts = counts
    ea, es = stats.chance(len(wide))
    n2 = len(h2df)
    h2_counts = pd.DataFrame([{"part": "H2", "tested": n2, "passed_last_third_A": int(h2df["pass_L"].sum()) if n2 else 0,
                               "survivors": int(h2df["survivor"].sum()) if n2 else 0,
                               "expected_passed_last_third_A_by_chance": n2 * P_L, "expected_survivors_by_chance": n2 * P_L * P_B,
                               "defs_with_no_trade": int((h2df["n_all"] == 0).sum()) if n2 else 0}])
    ctx.table(results, "h1_results.csv.gz")
    ctx.table(wide, "h1_definitions.csv.gz")
    ctx.table(counts, "h1_counts.csv")
    ctx.table(surv, "h1_survivors.csv")
    ctx.table(pb, "h1_partA_passers_benchmark.csv")
    ctx.table(pd.DataFrame(funnel), "h1_signal_funnel.csv.gz")
    ctx.table(pd.DataFrame(anat), "h1_anatomy.csv.gz")
    ctx.table(reading, "reading_agree_levels.csv.gz")
    ctx.table(h2df, "h2_definitions.csv.gz")
    ctx.table(h2_counts, "h2_counts.csv")
    ctx.table(pd.DataFrame(flow), "h2_flow.csv")
    ctx.table(pd.DataFrame(corr_rows), "h2_rank_corr.csv")
    ctx.table(pd.concat([d for d in deciles if len(d)], ignore_index=True) if any(len(d) for d in deciles) else pd.DataFrame(), "h2_deciles.csv")
    ctx.table(pd.concat(imps, ignore_index=True) if imps else pd.DataFrame(), "h2_importance.csv")
    ctx.table(cells_df, "cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    ctx.table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # setup-level funnel (which base setups are blocked by the one-position rule), summed over instruments
    fs = []
    for ci, c, tk, inf in ok_cells:
        d = cell_dir(str(raw), c["tf"], c["track"], c["group"])
        acc = 0
        for nm in names[ci]:
            with np.load(d / (nm + ".trades.npz")) as z:
                acc = acc + z["funnel_setup"]
        from research.p3_indicators import kernel as K
        from research.p3_combos import base as B
        for k, (rule, filt, ex) in enumerate(c["defs"]):
            for s in range(1, B.NSET + 1):
                if acc[k, s].sum():
                    fs.append({"tf": c["tf"], "cell": "%s:%s" % (c["track"], c["group"]), "rule": rule, "filter": filt, "exit": ex,
                               "setup": B.SETUPS[s - 1], **{"n_" + nm_: int(acc[k, s, q]) for q, nm_ in enumerate(K.STATUS_NAMES)}})
    ctx.table(pd.DataFrame(fs), "h1_funnel_by_setup.csv.gz")
    reg = pd.concat([registry_rows(ctx, reg_all), registry_rows(ctx, reg_h2)], ignore_index=True)
    new_reg = reg.copy()
    reg_path = None
    if not a.no_registry:
        reg_path = Path(a.registry) if a.registry else (DEFAULT_REGISTRY if not smoke else Path(a.out) / "registry_stage3h.csv.gz")
        if a.variant == "b" and reg_path.exists() and not smoke:
            reg = pd.concat([pd.read_csv(reg_path, dtype=str, keep_default_na=False), reg.astype(str)], ignore_index=True)
        assert reg["variant_id"].is_unique
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        ctx.outputs.append(str(reg_path))
    figs.make_figures(reading, h2df, pd.concat([d for d in deciles if len(d)], ignore_index=True) if any(len(d) for d in deciles) else pd.DataFrame(), ctx, ctx.pre)
    n_defs = len(wide) + len(h2df)
    notes = {"wall_seconds": round(time.time() - ctx.t0, 1), "phase1_s": round(t_phase1, 1), "n_unit_errors": len(errors),
             "date_range": ctx.date_range, "source": "real", "smoke": smoke, "tf": tfs, "n_definitions_x_cells_h1": int(len(wide)),
             "n_definitions_x_cells_h2": int(len(h2df)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "h2_seed": h2.SEED,
             "n_partA_passers_h1": int(len(passers)), "n_survivors_h1": int(len(surv)), "n_survivors_h2": int(h2df["survivor"].sum()) if n2 else 0,
             "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(ctx.run, ctx.outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry and not a.registry:
        append_summary_row(SUMMARY_REGISTRY, ctx.run_id, ctx.date, dh, n_defs, new_reg, a.variant)       # the single summary row, last, one write
    print("RESULT %s h1_x_cells=%d h1_partA_passers=%d h1_survivors=%d h2_x_cells=%d h2_survivors=%d" % (
        ctx.run_id, len(wide), len(passers), len(surv), n2, int(h2df["survivor"].sum()) if n2 else 0))
    return ctx.run_id


if __name__ == "__main__":
    main()
