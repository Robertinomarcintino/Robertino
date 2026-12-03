# -*- coding: utf-8 -*-
"""Stage 1 of the discovery search (condition scan) on DISCOVERY data. One run ID (P3-NNNN).

    python research/p3_search/run_stage1.py [--limit N] [--out DIR] [--runs-root DIR] [--no-registry] [--no-ml]

1a single-condition event study on parts A / B, 1b trade evaluation of part-A passers, 1c gradient boosting.
Definitions are fixed in mining.py / stages.py; nothing here is tuned after results.
"""
import argparse
import gzip
import hashlib
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas import registry_rows  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search import stages as S  # noqa: E402
from research.p3_search2 import bbrerun as BB  # noqa: E402

SEED = 20261204
FAMILY = "mining_s1"
REG_GZ = MT5 / "reports" / "registry_mining_stage1.csv.gz"
REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe",
            "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate", "profit_factor",
            "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]
EXIT_TEXT = {"T32": "stop 2A, time exit 32 bars", "CH3": "stop 2A, chandelier 3A, max 256 bars",
             "T8": "stop 2A, time exit 8 bars"}
RULE_TEXT = ("S1 | state: %s | entry next bar open | %s | one event per bar in state (event study) | "
             "D-031 cost conventions, cm-mt5-0.1, commission NaN=0 | A/B split per track")


def write_gz(df, path, footer):
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
        f.write("# %s\n" % footer)
        df.to_csv(f, index=False, lineterminator="\n", float_format="%.6g")


def cell_tasks(limit, tfs, rawdir, only=None):
    g = C.universe_table()
    tasks = []
    for tf in tfs:
        for tr, grp, d in C.active_groups(g, tf):
            if limit:
                d = d.head(limit)
            if only and "%s|%s|%s" % (tf, tr, grp) not in only:
                continue
            tasks.append({"tf": tf, "track": tr, "group": grp, "rows": d.to_dict("records"), "rawdir": str(rawdir)})
    w = {"H1": 12, "H4": 3, "D1": 1}
    return sorted(tasks, key=lambda c: -len(c["rows"]) * w[c["tf"]])


def worker(task):
    t0 = time.time()
    cell = {k: task[k] for k in ("tf", "track", "group", "rows")}
    rawdir = Path(task["rawdir"])
    # D-034: "-24" copies of a share already in the cell are left out
    syms = {r["symbol"] for r in cell["rows"]}
    errors = []
    keep = []
    for r in cell["rows"]:
        if r["symbol"].endswith("-24") and r["symbol"][:-3] in syms:
            errors.append({"tf": cell["tf"], "track": cell["track"], "group": cell["group"], "symbol": r["symbol"],
                           "error": "excluded (D-034): 24-hour copy of %s in the same cell" % r["symbol"][:-3]})
        else:
            keep.append(r)
    cell["rows"] = keep
    metas, e2 = S.build_cache(cell, rawdir)
    errors += e2
    if len(metas) < C.MIN_GROUP:
        errors.append({"tf": cell["tf"], "track": cell["track"], "group": cell["group"], "symbol": "(cell)",
                       "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(metas), C.MIN_GROUP)})
        return {"errors": errors, "skipped": True, "cell": (cell["tf"], cell["track"], cell["group"])}
    times = []
    for m in metas:
        times.append(S.H.read_cache(m["path"])["t"])
    bnd, share_fixed, how = S.H.cell_boundary(cell["track"], times)
    t1 = time.time()
    defs, base, info = S.stage_1a(cell, metas, bnd)
    info.update({"boundary_epoch": bnd, "boundary_date": str(pd.Timestamp(bnd, unit="s").date()),
                 "boundary_rule": how, "share_bars_before_fixed_date": share_fixed,
                 "share_bars_before_boundary": float(np.mean(np.concatenate(times) < bnd))})
    t2 = time.time()
    b = pd.DataFrame()
    if task.get("do_1b", True):
        b = S.stage_1b(cell, metas, defs, bnd, SEED)
    t3 = time.time()
    ml, imp, mlinfo = pd.DataFrame(), pd.DataFrame(), {"skipped": "not run"}
    ev_a = S.events_in_a(metas, bnd)
    if task.get("do_ml", True) and ev_a >= S.ML_MIN_EVENTS_A:
        ml, imp, mlinfo = S.stage_1c(cell, metas, bnd, SEED)
    elif ev_a < S.ML_MIN_EVENTS_A:
        mlinfo = {"skipped": "events in part A %d < %d" % (ev_a, S.ML_MIN_EVENTS_A)}
    t4 = time.time()
    info.update({"events_A_for_ml": ev_a, "ml_note": str(mlinfo.get("skipped", "fitted")),
                 "sec_cache": round(t1 - t0, 1), "sec_1a": round(t2 - t1, 1), "sec_1b": round(t3 - t2, 1),
                 "sec_1c": round(t4 - t3, 1), "n_passA": int(defs["pass_A"].sum()), "n_1b": len(b)})
    return {"defs": defs, "base": base, "info": info, "b": b, "ml": ml, "imp": imp, "errors": errors}


def reg_rows(defs, run_id, dh, date):
    rows = []
    for r in defs.itertuples(index=False):
        state = "%s=%s" % (r.feature, r.bin_label)
        vid = "S1-%s-%s:%s|%s|%s|%s" % (r.tf, r.track, r.group, state, r.direction, r.exit)
        rows.append({"variant_id": vid, "run_id": run_id, "date": date, "phase": "3", "family": FAMILY,
                     "rules_hash": hashlib.sha256((RULE_TEXT % (state, EXIT_TEXT[r.exit])).encode()).hexdigest(),
                     "instrument_group": "%s:%s" % (r.track, r.group), "timeframe": r.tf, "direction": r.direction,
                     "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(r.n_all), "win_rate": "%.6g" % r.win_rate if np.isfinite(r.win_rate) else "",
                     "profit_factor": "%.6g" % r.profit_factor if np.isfinite(r.profit_factor) else "",
                     "reward_risk": "%.6g" % r.reward_risk if np.isfinite(r.reward_risk) else ""})
    return rows


def reg_rows_ml(ml, run_id, dh, date):
    rows = []
    for (tf, tr, grp, side), d in ml.groupby(["tf", "track", "group", "side"]):
        txt = "S1C | HistGradientBoostingRegressor depth3 lr0.05 iter300 leaf200 | target T32 R of %s entry | " \
              "top 10%% and top 2%% of part-A prediction thresholds | purge 64 bars" % side
        rows.append({"variant_id": "S1C-ML-%s-T32-%s-%s:%s" % (side, tf, tr, grp), "run_id": run_id, "date": date,
                     "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(txt.encode()).hexdigest(),
                     "instrument_group": "%s:%s" % (tr, grp), "timeframe": tf, "direction": side,
                     "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                     "n_trades": int(d["events_A_train"].iloc[0])})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell")
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--registry", default=str(REG_GZ), help="registry file to write (default: the stage-1 registry)")
    ap.add_argument("--bb", action="store_true", help="broken-bar rerun (s3l): BB- ids appended to the registry, summary MINING-S1-BB")
    ap.add_argument("--no-ml", action="store_true")
    ap.add_argument("--no-1b", action="store_true")
    ap.add_argument("--tfs", default="H1,H4,D1")
    ap.add_argument("--cells", default="", help="comma list tf|track|group (smoke)")
    ap.add_argument("--nproc", type=int, default=C.NPROC)
    a = ap.parse_args(argv)
    t_all = time.time()
    out = Path(a.out)
    tables, figures = out / "tables", out / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script="research/p3_search/run_stage1.py", args=sys.argv[1:] if argv is None else argv,
                         data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S1 condition scan"
    rawdir = run.dir / "raw"
    rawdir.mkdir(exist_ok=True)
    tasks = cell_tasks(a.limit, tuple(a.tfs.split(",")), rawdir, set(a.cells.split(",")) if a.cells else None)
    for tk in tasks:
        tk["do_ml"] = not a.no_ml
        tk["do_1b"] = not a.no_1b
    print("run %s: %d cells, %d instruments" % (run.run_id, len(tasks), sum(len(t["rows"]) for t in tasks)), flush=True)
    raw = C.pool_map(worker, tasks, nproc=a.nproc)
    errors, results = [], []
    for tk, r in zip(tasks, raw):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(cell)", "error": r["error"]})
        elif r.get("skipped"):
            errors.extend(r["errors"])
        else:
            errors.extend(r["errors"])
            results.append(r)
    defs = pd.concat([r["defs"] for r in results], ignore_index=True)
    base = pd.concat([r["base"] for r in results], ignore_index=True)
    info = pd.DataFrame([r["info"] for r in results])
    b1 = pd.concat([r["b"] for r in results if len(r["b"])], ignore_index=True) if any(len(r["b"]) for r in results) else pd.DataFrame()
    ml = pd.concat([r["ml"] for r in results if len(r["ml"])], ignore_index=True) if any(len(r["ml"]) for r in results) else pd.DataFrame()
    imp = pd.concat([r["imp"] for r in results if len(r["imp"])], ignore_index=True) if any(len(r["imp"]) for r in results) else pd.DataFrame()
    n_ml_defs = int(len(ml[["tf", "track", "group", "side"]].drop_duplicates())) if len(ml) else 0
    n_defs_1a = int(len(defs))
    n_total = n_defs_1a + n_ml_defs
    t0s = [m for m in (pd.Timestamp(0),)]
    date_range = "discovery bars of the cells (long track to 2018-12-31, recent track to 2021-12-31); A/B boundary per cell (fixed 2013-01-01 long / 2020-01-01 recent, or 60%-of-bars month end, see s1_cells.csv)"
    footer = runlog.figure_footer(run.run_id, dh, date_range)

    # ---- counts
    cnt = []
    keys = ["tf", "track", "group"]
    for (tf, tr, grp), d in defs.groupby(keys):
        ea, es = M.chance_expectations(len(d))
        cnt.append({"tf": tf, "track": tr, "group": grp, "tested": len(d), "passed_A": int(d["pass_A"].sum()),
                    "survivors": int(d["survivor"].sum()), "expected_pass_A_by_chance": ea,
                    "expected_survivors_by_chance": es})
    cnt = pd.DataFrame(cnt)
    tot = {"tf": "ALL", "track": "ALL", "group": "ALL", "tested": int(cnt["tested"].sum()),
           "passed_A": int(cnt["passed_A"].sum()), "survivors": int(cnt["survivors"].sum())}
    tot["expected_pass_A_by_chance"], tot["expected_survivors_by_chance"] = M.chance_expectations(tot["tested"])
    cnt = pd.concat([cnt, pd.DataFrame([tot])], ignore_index=True)
    tfc = []
    for tf, d in defs.groupby("tf"):
        ea, es = M.chance_expectations(len(d))
        tfc.append({"tf": tf, "track": "ALL", "group": "ALL", "tested": len(d), "passed_A": int(d["pass_A"].sum()),
                    "survivors": int(d["survivor"].sum()), "expected_pass_A_by_chance": ea,
                    "expected_survivors_by_chance": es})
    cnt = pd.concat([cnt, pd.DataFrame(tfc)], ignore_index=True)

    # ---- tables
    write_gz(defs, tables / "s1a_results.csv.gz", footer)
    C.write_table(base, tables / "s1a_baseline_unconditional.csv", footer)
    C.write_table(cnt, tables / "s1a_counts.csv", footer)
    C.write_table(M.binning_table(), tables / "s1a_binning.csv", footer)
    C.write_table(info, tables / "s1_cells.csv", footer)
    ex = pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"])
    C.write_table(ex[ex["error"].str.contains("D-034")], tables / "s1_excluded_instruments_and_cells.csv", footer)
    surv = defs[defs["survivor"]].sort_values("t_B", ascending=False)
    C.write_table(surv, tables / "s1a_survivors.csv", footer)
    C.write_table(b1, tables / "s1b_partA_passers_trades.csv", footer)
    C.write_table(ml, tables / "s1c_results.csv", footer)
    C.write_table(imp, tables / "s1c_importance.csv", footer)
    C.write_table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), tables / "s1_skipped_units.csv", footer)
    outputs = [str(p) for p in tables.glob("s1*")]

    # ---- figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(9, 5))
        pa = defs[defs["pass_A"]]["t_B"].dropna()
        rest = defs[~defs["pass_A"] & (defs["n_B"] >= 300)]["t_B"].dropna()
        bins = np.linspace(-8, 8, 65)
        ax.hist(np.clip(rest, -8, 8), bins=bins, density=True, alpha=0.35, color="#888888",
                label="not passed A, n_B>=300 (%d)" % len(rest))
        if len(pa):
            ax.hist(np.clip(pa, -8, 8), bins=bins, density=True, alpha=0.6, color="#1f5fa8",
                    label="passed A (%d)" % len(pa))
        bt = base["t_B"].dropna()
        ax.plot(bt, np.full(len(bt), -0.01), "|", color="#c0392b", markersize=14, label="unconditional (all bars), per cell/dir/exit")
        ax.axvline(2.0, color="k", ls="--", lw=0.8)
        ax.set_xlabel("part-B weekly clustered t of mean R (clipped to +-8)")
        ax.set_ylabel("density")
        ax.set_title("Stage 1a: part-B t of part-A passers vs the rest and the unconditional base")
        ax.legend(fontsize=8)
        fig.text(0.005, 0.004, footer, fontsize=6, color="#444444", ha="left", va="bottom")
        fp = figures / "s1_partB_t_partA_passers.png"
        fig.savefig(fp, dpi=110)
        outputs.append(str(fp))
    except Exception as e:      # noqa: BLE001
        print("figure failed: %s" % e)

    # ---- registry
    date = time.strftime("%Y-%m-%d", time.gmtime())
    rows = reg_rows(defs, run.run_id, dh, date) + (reg_rows_ml(ml, run.run_id, dh, date) if len(ml) else [])
    reg = pd.DataFrame(rows, columns=REG_COLS)
    assert len(reg) == n_total and reg["variant_id"].is_unique, "registry rows / variant ids"
    if not a.no_registry:
        summ = {"variant_id": "MINING-S1%s:%s" % ("-BB" if a.bb else "", run.run_id), "run_id": run.run_id, "date": date, "phase": "3",
                "family": FAMILY, "rules_hash": hashlib.sha256((RULE_TEXT % ("<all>", "<all>")).encode()).hexdigest(),
                "instrument_group": "all", "timeframe": "H1;H4;D1", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": n_total}
        if a.bb:
            BB.append_stage_registry(a.registry, reg)
        else:
            with gzip.open(a.registry, "wt", encoding="utf-8", newline="\n") as f:
                reg.to_csv(f, index=False, lineterminator="\n")
        registry_rows.append([summ])
    outputs.append(str(a.registry))
    wall = time.time() - t_all
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips",
                      notes={"wall_seconds": round(wall, 1), "n_definitions_1a": n_defs_1a, "n_definitions_1c": n_ml_defs,
                             "n_definitions_total": n_total, "seed": SEED, "n_resamples_1b": S.N_RESAMPLES_1B,
                             "n_unit_errors": len(errors), "registry_written": not a.no_registry})
    print("done %s: definitions 1a=%d 1c=%d total=%d wall=%.1fs errors=%d" % (run.run_id, n_defs_1a, n_ml_defs, n_total, wall, len(errors)))
    return run.run_id


if __name__ == "__main__":
    main()
