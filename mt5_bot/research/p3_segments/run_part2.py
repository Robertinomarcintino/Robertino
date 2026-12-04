# -*- coding: utf-8 -*-
"""s3ac part 2 (programme addendum 1; COUNTED). One logged run.   python research/p3_segments/run_part2.py [--nproc 2] [--n-sets 500] [--out DIR --runs-root DIR] [--limit N] [--no-registry]

16 definitions per cell (segment ASIA/EUROPE/US/LATE x side long/short x filter none/TA) on the H1 index cell and the H1 commodity+metal cell = 32 counted. Stop 1 D from the entry fill, exit at the open of the
next segment's first bar. Two passes (real costs, zero cost); the survivor rule of s3c is judged on the real-cost screening result without financing; the random benchmark of part-A passers uses random
entries at any hour of the same instruments with the same holding length (in bars, drawn from the instrument's segment instances), the same stop and the same long share. Financing is reported three ways."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_segments_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_location import lib as L1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_segments import common_seg as CS  # noqa: E402
from research.p3_segments import libseg as LS  # noqa: E402
from research.p3_segments import segments as SG  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_PATH = MT5 / "reports" / "registry_stage3ac.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3ac_time_of_day_drift"
SCRIPT = "research/p3_segments/run_part2.py"
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


def summary_row(cols: dict) -> bytes:
    header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
    vals = [str(cols.get(k, "")) for k in header]
    assert not any("," in v or "\n" in v for v in vals), "a comma in a summary field"
    assert len(vals) == 21, "the registry has %d columns, not 21" % len(vals)
    return (",".join(vals) + "\n").encode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not (a.out and a.runs_root):
        ap.error("smoke runs (--limit) need --out and --runs-root pointing at a scratch folder")
    assert smoke or H.loader_rules_version() == CS.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    hashes = CS.assert_programme(smoke)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3ac-part2"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run.update(hashes)
    outputs, errors = [], []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / ("p2_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw = run.dir / "raw"
    cells = CS.build_cells()
    defs = SG.definitions()
    for c in cells:
        c["defs"] = defs
    tasks, idx = [], []
    for ci, c in enumerate(cells):
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": "H1", "row": r})
            idx.append(ci)
    res0 = C.pool_map(L1.times_worker, tasks, nproc=a.nproc)
    times = {}
    for ci, tk, r in zip(idx, tasks, res0):
        if "error" in r:
            errors.append({"tf": "H1", "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": tk["row"]["symbol"], "error": "phase 0: " + r["error"]})
            continue
        times.setdefault(ci, []).append(r["t"])
    min_n = 1 if smoke else C.MIN_GROUP
    kept = [ci for ci in range(len(cells)) if len(times.get(ci, [])) >= min_n]
    del times, res0
    tasks, tk_ci = [], []
    for ci in kept:
        c = cells[ci]
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": "H1", "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "defs": c["defs"]})
            tk_ci.append(ci)
    res1 = C.pool_map(LS.inst_worker, tasks, nproc=a.nproc)
    names, infos = {}, []
    for tk, ci, r in zip(tasks, tk_ci, res1):
        if "error" in r:
            errors.append({"tf": "H1", "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True)))
    print("phase 1 done: %d instruments" % len(info_df), flush=True)
    ok_cells = []
    for ci in kept:
        c = cells[ci]
        if len(names.get(ci, [])) < min_n:
            errors.append({"tf": "H1", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments left" % len(names.get(ci, []))})
            continue
        names[ci].sort()
        ok_cells.append(ci)
    sym_of = {ci: [n_.split("_", 1)[1] for n_ in names[ci]] for ci in ok_cells}

    def t2_of(pas):
        return [{"tf": "H1", "track": cells[ci]["track"], "group": cells[ci]["group"], "raw": str(raw), "names": names[ci], "defs": defs, "symbols": sym_of[ci], "pas": pas} for ci in ok_cells]
    res2 = C.pool_map(LS.cell_stats_worker, t2_of("net"), nproc=a.nproc)
    res2z = C.pool_map(LS.cell_stats_worker, t2_of("zero"), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ext, by_inst, by_year = [], [], [], [], [], [], [], []
    for ci, r, rz in zip(ok_cells, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": "H1", "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        assert r["info"]["boundary_epoch"] == rz["info"]["boundary_epoch"]
        rows += r["rows"]
        rows0 += rz["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        ext += r["ext"]
        for src, dst in ((r["by_inst"], by_inst), (r["by_year"], by_year)):
            if len(src):
                dst.append(src)
        cinfo.append(r["info"])
    results, results0 = pd.DataFrame(rows), pd.DataFrame(rows0)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta = results[["variant_id", "segment", "side_def", "trend_filter"]].drop_duplicates("variant_id")
    wide = wide.merge(meta, on="variant_id", how="left")
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows" % len(wide), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # phase 3: random benchmark of part-A passers
    passers = wide[wide["pass_A"]]
    didx = {(s, sd, f): k for k, (s, sd, f) in enumerate(defs)}
    tasks3 = []
    for cid, ci in enumerate(ok_cells):
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        binfo = cells_df[cells_df["cell"] == cell].iloc[0]
        p = passers[passers["cell"] == cell]
        items = []
        for r in p.itertuples(index=False):
            key = (r.segment, 1 if r.side_def == "long" else -1, r.trend_filter)
            items.append({"def_id": didx[key], "segment": r.segment, "variant_id": r.variant_id,
                          "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}})
        for q in range(0, len(items), 4):
            tasks3.append({"tf": "H1", "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": int(binfo["boundary_epoch"]), "cell_id": cid,
                           "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(LS.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": "H1", "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    pb = passers[[c_ for c_ in BENCH_KEEP if c_ in passers.columns]].merge(bench, on="variant_id", how="left") if len(bench) else passers[[c_ for c_ in BENCH_KEEP if c_ in passers.columns]].copy()
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    EXT = pd.DataFrame(ext)
    BI = pd.concat(by_inst, ignore_index=True) if by_inst else pd.DataFrame()
    BY = pd.concat(by_year, ignore_index=True) if by_year else pd.DataFrame()
    # financing three ways, pooled over the two cells by segment x side x filter (weights = trades)
    keys = ["segment", "side_def", "trend_filter", "part", "side"]

    def wm(x, col, wcol):
        m = np.isfinite(x[col]) & (x[wcol] > 0)
        return float((x[col][m] * x[wcol][m]).sum() / x[wcol][m].sum()) if m.any() else np.nan
    pool = []
    for k, g in EXT.groupby(keys):
        row = dict(zip(keys, k))
        row["n"] = int(g["n"].sum())
        for col, wc in (("mean_r_nofin", "n"), ("mean_r_fin_table", "n_fin_table_ok"), ("mean_r_fin_pct", "n_fin_pct_ok"), ("mean_fin_table_R", "n_fin_table_ok"), ("mean_fin_pct_R", "n_fin_pct_ok"),
                        ("mean_nights", "n"), ("mean_days_held", "n"), ("mean_bars", "n"), ("mean_cost_R", "n"), ("share_stopped", "n"), ("share_time", "n")):
            row[col] = wm(g, col, wc)
        pool.append(row)
    pooled = pd.DataFrame(pool)
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(surv, "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(EXT, "financing_by_cell.csv.gz")
    table(pooled, "financing_pooled.csv")
    table(BI, "by_instrument.csv.gz")
    table(BY, "by_year.csv.gz")
    table(cells_df, "cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    table(pd.DataFrame(funnel), "funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        dd = (r["segment"], 1 if r["side_def"] == "long" else -1, r["trend_filter"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256(SG.rules_text(dd).encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": "H1", "direction": r["side_def"], "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                    "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3ac.csv.gz"
        assert not reg_path.exists(), "%s exists already" % reg_path
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "n_definitions_x_cells_counted": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        cols = {"variant_id": "SEG-S3AC:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(),
                "instrument_group": "all", "timeframe": "H1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        with open(SUMMARY, "ab") as fh:
            fh.write(summary_row(cols))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
