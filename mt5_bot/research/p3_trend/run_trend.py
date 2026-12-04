# -*- coding: utf-8 -*-
"""s3z part 1 (programme v1.31, COUNTED). One logged run.

    python research/p3_trend/run_trend.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

36 definitions per cell (trend state TA / TB x entry E0 / E1 / E2 x stop 1 D / 2 D x exit X5 / XT / X2) on H1 and H4: the index cells of the harness and the
commodity-and-metal cell (instrument lists cm_group_H1.txt / cm_group_H4.txt, written before the run; SHA-256 in the run record). For the index cells the same
36 definitions without the trend state (always long, always short) are run and reported, NOT counted. Two passes (real costs, zero cost); the survivor rule of s3c
and the random benchmark are judged on the real-cost screening result (no financing); financing is reported three ways next to it."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_trend_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_gaps.run_gapmap import LOADER_RULES  # noqa: E402
from research.p3_location import lib as L1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402
from research.p3_trend import libz as Z  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3z.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3z_trend_intraday"
SCRIPT = "research/p3_trend/run_trend.py"
TFS = ("H1", "H4")
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


def list_sha(tf: str) -> str:
    return hashlib.sha256((HERE / ("cm_group_%s.txt" % tf)).read_bytes()).hexdigest()


def build_cells(errors, tfs=TFS):
    g = C.universe_table().set_index("symbol")
    cells = []
    for tf in tfs:
        for c in V.cell_rows(tf):
            if c["group"] == "index":
                errors.extend(c.get("dropped", []))
                cells.append(c)
        rows = []
        for line in (HERE / ("cm_group_%s.txt" % tf)).read_text().splitlines():
            sym, fn, track, sub = line.split("\t")
            rows.append({"symbol": sym, "file_name": fn, "group": "commodity", "track": "mixed", "sub_class": sub, "asset_class": g.loc[sym, "asset_class"]})
        if len(rows) >= C.MIN_GROUP:
            cells.append({"tf": tf, "track": "mixed", "group": "commodity_metal", "rows": rows, "dropped": []})
        else:
            errors.append({"tf": tf, "track": "mixed", "group": "commodity_metal", "symbol": "(group)", "error": "fewer than 5 instruments: group not run"})
    return cells


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--tfs", default=",".join(TFS))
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
    prog_sha = hashlib.sha256((MT5 / "library" / "00_phase3_programme.md").read_bytes()).hexdigest()
    assert smoke or prog_sha in ("b211e54b092c86c2aaea895e179db796ed310a24cf220c08c68b3214e644dbb5", "c5c2277eb151cfb948d2dc438d2625747b2ec98a9fd53df47ad263622df9861b"), "programme file hash %s" % prog_sha
    tfs = [x for x in a.tfs.split(",") if x]
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3z-trend-part1"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["programme_sha256"] = prog_sha
    run["instrument_lists_sha256"] = {tf: list_sha(tf) for tf in tfs}
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw, raw0 = run.dir / "raw", run.dir / "raw_zero"
    errors = []
    cells = build_cells(errors, tfs)
    cells = [c for c in cells]
    counted_defs, nt_defs = T.definitions(), T.notrend_definitions()
    for c in cells:
        c["defs"] = counted_defs + (nt_defs if c["group"] == "index" else [])
    # ---- phase 0: bar times -> boundaries
    t_tasks, t_idx = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            t_tasks.append({"tf": c["tf"], "row": r})
            t_idx.append(ci)
    res0 = C.pool_map(L1.times_worker, t_tasks, nproc=a.nproc)
    times = {}
    for ci, tk, r in zip(t_idx, t_tasks, res0):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": tk["row"]["symbol"], "error": "phase 0: " + r["error"]})
            continue
        times.setdefault(ci, []).append(r["t"])
    min_n = 1 if smoke else C.MIN_GROUP
    kept = [ci for ci in range(len(cells)) if len(times.get(ci, [])) >= min_n]
    del times, res0
    # ---- phase 1
    t1 = time.time()
    tasks, tk_ci = [], []
    for ci in kept:
        c = cells[ci]
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "defs": c["defs"]})
            tk_ci.append(ci)
    w = {"H1": 4, "H4": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(Z.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, infos = {}, []
    for tk, ci, r in zip(tasks, tk_ci, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(int(info_df["t_first"].min()), True),
                                                                                                         dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), time.time() - t1), flush=True)
    ok_cells = []
    for ci in kept:
        n_ok = len(names.get(ci, []))
        c = cells[ci]
        if n_ok < min_n:
            if n_ok:
                errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments left" % n_ok})
            continue
        names[ci].sort()
        ok_cells.append(ci)
    sym_of = {}
    for ci in ok_cells:
        nm = names[ci]
        sym_of[ci] = [n_.split("_", 1)[1] for n_ in nm]

    def t2_of(pas):
        return [{"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "raw": str(raw), "names": names[ci], "defs": cells[ci]["defs"],
                 "n_counted": len(counted_defs), "symbols": sym_of[ci], "pas": pas} for ci in ok_cells]
    res2 = C.pool_map(Z.cell_stats_worker, t2_of("net"), nproc=a.nproc)
    res2z = C.pool_map(Z.cell_stats_worker, t2_of("zero"), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ext, by_inst, by_year, ext0 = [], [], [], [], [], [], [], [], []
    for ci, r, rz in zip(ok_cells, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        assert r["info"]["boundary_epoch"] == rz["info"]["boundary_epoch"]
        rows += r["rows"]
        rows0 += rz["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        ext += r["ext"]
        ext0 += rz["ext"]
        for src, dst in ((r["by_inst"], by_inst), (r["by_year"], by_year)):
            if len(src):
                dst.append(src)
        cinfo.append(r["info"])
    results = pd.DataFrame(rows)
    results0 = pd.DataFrame(rows0)
    cm = results["counted"].astype(bool)
    wide = stats.wide_table(results[cm])
    wide0 = stats.wide_table(results0[results0["counted"].astype(bool)])
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta = results[["variant_id", "state", "entry", "stop"]].drop_duplicates("variant_id")
    wide = wide.merge(meta, on="variant_id", how="left")
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows counted" % len(wide), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # ---- phase 3: random benchmark of part-A passers
    passers = wide[wide["pass_A"]]
    didx = {x: k for k, x in enumerate(counted_defs)}
    tasks3 = []
    for cid, ci in enumerate(ok_cells):
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        binfo = cells_df[(cells_df["tf"] == c["tf"]) & (cells_df["cell"] == cell)].iloc[0]
        p = passers[(passers["cell"] == cell) & (passers["tf"] == c["tf"])]
        items = [{"def_id": didx[(r.state, r.entry, r.stop, r.exit)], "exit": r.exit, "sd": r.stop, "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": int(binfo["boundary_epoch"]), "cell_id": cid,
                           "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(Z.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    pb = passers[BENCH_KEEP].merge(bench, on="variant_id", how="left") if len(bench) else passers[BENCH_KEEP].copy()
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    # ---- financing, pooled
    EXT = pd.DataFrame(ext)
    EXT0 = pd.DataFrame(ext0)
    keys = ["tf", "group", "setup", "filter", "exit", "state", "entry", "stop", "counted", "part", "side"]

    def pool(d):
        g = d.assign(w=d["n"]).groupby(keys)
        def wm(col, wcol):
            return g.apply(lambda x: np.nansum(x[col] * x[wcol]) / x[wcol][np.isfinite(x[col])].sum() if x[wcol][np.isfinite(x[col])].sum() > 0 else np.nan, include_groups=False)
        o = pd.DataFrame({"n": g["n"].sum()})
        for col in ("mean_r_nofin", "mean_nights", "mean_weighted_nights", "mean_days_held", "mean_bars", "mean_cost_R", "share_stopped", "share_trail", "share_target", "share_time"):
            o[col] = wm(col, "n")
        for col, wc in (("mean_r_fin_table", "n_fin_table_ok"), ("mean_r_fin_pct", "n_fin_pct_ok"), ("mean_fin_table_R", "n_fin_table_ok"), ("mean_fin_pct_R", "n_fin_pct_ok")):
            o[col] = wm(col, wc)
        o["n_fin_table_ok"] = g["n_fin_table_ok"].sum()
        o["n_fin_pct_ok"] = g["n_fin_pct_ok"].sum()
        return o.reset_index()
    pooled = pool(EXT) if len(EXT) else pd.DataFrame()
    BI = pd.concat(by_inst, ignore_index=True) if by_inst else pd.DataFrame()
    BY = pd.concat(by_year, ignore_index=True) if by_year else pd.DataFrame()
    nt = results[~cm]
    table(results[cm], "z_results.csv.gz")
    table(wide, "z_definitions.csv.gz")
    table(counts, "z_counts.csv")
    table(surv, "z_survivors.csv")
    table(pb, "z_partA_passers_benchmark.csv")
    table(EXT, "z_financing_by_cell.csv.gz")
    table(pooled, "z_financing_pooled.csv.gz")
    table(BI, "z_by_instrument.csv.gz")
    table(BY, "z_by_year.csv.gz")
    table(nt, "z_notrend_results.csv.gz")
    table(cells_df, "z_cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "z_instruments.csv")
    table(pd.DataFrame(funnel), "z_signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "z_skipped_units.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        dd = (r["state"], r["entry"], r["stop"], r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(T.rules_text(dd).encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                    "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide), "registry rows %d vs definitions %d" % (len(reg), len(wide))
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3z.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "programme_sha256": prog_sha,
             "instrument_lists_sha256": {tf: list_sha(tf) for tf in tfs}, "n_definitions_x_cells_counted": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "TRZ-S3Z:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "all",
                "timeframe": "H1,H4", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
