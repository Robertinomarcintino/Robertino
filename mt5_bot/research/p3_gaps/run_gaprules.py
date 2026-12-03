# -*- coding: utf-8 -*-
"""Gap rules, part 2 of programme v1.27 s3t (COUNTED). One logged run.

    python research/p3_gaps/run_gaprules.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

144 definitions per cell: FADE / FOLLOW x B1-B4 x location any/INSIDE/OUTSIDE x trend any/WITH/AGAINST x G1/G5 on the D1 cells of index, commodity, etf_us and the share
groups plus H1 long:index. Phase 1 per instrument (real costs, then a zero-cost pass), phase 2 per cell, phase 3 random benchmark of the part-A passers, phase 4
true order from H1 on the D1 bars where target and stop were both reachable (descriptive, part A). Smoke runs (--limit) need --out and write no registry rows."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_gaps_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_gaps import lib  # noqa: E402
from research.p3_gaps import trueorder as TO  # noqa: E402
from research.p3_gaps.run_gapmap import ELIG, LOADER_RULES, gap_cells  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import pipeline as SP  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3t.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3t_gaps"
SCRIPT = "research/p3_gaps/run_gaprules.py"
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
              "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero",
              "mean_r_B_zero", "pass_B", "survivor"]
RUNIN_N = ["continuation", "reversal", "plain"]
DOW_N = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def true_order_worker(task: dict) -> dict:
    try:
        elig = pd.read_csv(task["elig_path"])
        d1 = H.load_unit(task["row"]["file_name"], "D1")
        u = H.load_unit(task["row"]["file_name"], "H1")
        o = TO.true_order(d1, u["time"].to_numpy(np.int64), u["open"].to_numpy(float), u["high"].to_numpy(float), u["low"].to_numpy(float),
                          task["row"]["symbol"], elig, int(task["boundary"]))
        return {"df": o}
    except Exception as e:                                          # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}


def tag_tables(tags: pd.DataFrame, wide: pd.DataFrame) -> list:
    """Run-in type and day-of-week tallies (reported, not counted) and the ambiguous-bar share, by timeframe / kind / exit."""
    out = []
    if not len(tags):
        return out
    meta = wide[["tf", "cell", "setup", "exit"]].copy()
    meta["d"] = meta.groupby(["tf", "cell"]).cumcount()
    t = tags.merge(meta.drop_duplicates(["tf", "cell", "d"]), on=["tf", "cell", "d"], how="left")
    for by, names in (("runin", RUNIN_N), ("dow", DOW_N)):
        x = t[t["by"] == by].copy()
        x["level"] = x["level"].map(lambda v: names[int(v)])
        g = x.groupby(["tf", "setup", "exit", "part", "level"]).agg(n=("n", "sum"), sum_r=("sum_r", "sum")).reset_index()
        g["mean_r"] = g["sum_r"] / g["n"]
        out.append((by, g))
    a = t[t["by"] == "amb"].groupby(["tf", "setup", "exit"]).agg(n=("n", "sum"), n_amb=("n_amb", "sum")).reset_index()
    a["share_ambiguous"] = a["n_amb"] / a["n"]
    out.append(("amb", a))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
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
    elig_sha = hashlib.sha256(ELIG.read_bytes()).hexdigest()
    args_log = sys.argv[1:] if argv is None else argv
    run = runlog.new_run("P3", script=SCRIPT, args=args_log, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3t-gap-rules"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["d1_open_equals_prev_close_sha256"] = elig_sha
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | eligibility sha256 " + elig_sha[:16]   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw, raw0 = run.dir / "raw", run.dir / "raw_zero"
    raw.mkdir(exist_ok=True)
    raw0.mkdir(exist_ok=True)
    errors = []
    cells = gap_cells()
    defs = lib.definitions()
    didx = {x: k for k, x in enumerate(defs)}
    for c in cells:
        errors.extend(c.get("dropped", []))
    # ------------------------------------------------------------------ phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        rows_ = c["rows"][:a.limit] if a.limit else c["rows"]
        for ii, r in enumerate(rows_):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt), "defs": defs, "cell_i": ci,
                              "zero_cost": zc, "elig_path": str(ELIG)})
    w = {"H1": 12, "D1": 1}
    order = sorted(range(len(tasks)), key=lambda k: -w[tasks[k]["tf"]])
    res1 = [None] * len(tasks)
    for k, r in zip(order, C.pool_map(lib.inst_worker, [tasks[k] for k in order], nproc=a.nproc)):
        res1[k] = r
    names, names0, infos, yrs = {}, {}, [], []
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
            yrs += r["years"]
    info_df = pd.DataFrame(infos)
    ydf = pd.DataFrame(yrs)
    if len(ydf):
        ydf["used"] = ydf["used"].fillna(False).astype(bool)
    t_phase1 = time.time() - t1
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" %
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
                               "error": "cell dropped: %d instruments left, minimum %d (real / zero-cost passes: %d / %d)" % (n_ok, min_n, n_ok, len(names0.get(ci, [])))})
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
    rows, rows0, reg_all, funnel, cinfo, ok_cells, tags = [], [], [], [], [], [], []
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
        tags += r["tags"]
        cinfo.append(r["info"] | {"n_definitions_counted": len(defs)})
        ok_cells.append((ci, c, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(
        columns={c_: c_ + "_zero" for c_ in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide = wide.merge(zc, on="variant_id", how="left")
    parts = wide["filter"].str.split("-", expand=True)
    wide["band"], wide["location"], wide["trend"] = parts[0], parts[1], parts[2]
    wide["kind"] = wide["setup"].str.replace("GAP-", "", regex=False)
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
        items = [{"def_id": didx[(r.kind, r.band, r.location, r.trend, r.exit)], "def": (r.kind, r.band, r.location, r.trend, r.exit), "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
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
    # ------------------------------------------------------------------ phase 4: true order from H1 (descriptive, part A, not counted)
    to_tasks = []
    for ci, c, inf in ok_cells:
        if c["tf"] == "D1" and c["group"] == "index":
            for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
                to_tasks.append({"row": r, "boundary": inf["boundary_epoch"], "elig_path": str(ELIG), "track": c["track"]})
    to_res = C.pool_map(true_order_worker, to_tasks, nproc=a.nproc) if to_tasks else []
    to_frames = []
    for tk, r in zip(to_tasks, to_res):
        if "error" in r:
            errors.append({"tf": "D1", "track": tk["track"], "group": "index", "symbol": tk["row"]["symbol"], "error": "true order: " + r["error"]})
        elif len(r["df"]):
            to_frames.append(r["df"].assign(track=tk["track"]))
    to_df = pd.concat(to_frames, ignore_index=True) if to_frames else pd.DataFrame(columns=["symbol", "t", "band", "first", "track"])
    to_tab = to_df.groupby(["track", "band", "first"]).size().rename("n").reset_index() if len(to_df) else to_df
    # ------------------------------------------------------------------ tables
    fdf = pd.DataFrame(funnel)
    table(results, "gr_results.csv.gz")
    table(wide, "gr_definitions.csv.gz")
    table(counts, "gr_counts.csv")
    table(surv, "gr_survivors.csv")
    table(pb, "gr_partA_passers_benchmark.csv")
    for by, g in tag_tables(pd.DataFrame(tags), wide):
        table(g, "gr_by_%s.csv" % by)
    table(to_tab, "gr_true_order_h1.csv")
    table(cells_df, "gr_cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "gr_instruments.csv")
    table(ydf, "gr_instrument_years.csv")
    table(ydf[~ydf["used"]] if len(ydf) else ydf, "gr_instrument_years_excluded.csv")
    table(fdf, "gr_signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "gr_skipped_units.csv")
    # ------------------------------------------------------------------ registry
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        dd = (r["setup"].replace("GAP-", ""),) + tuple(r["filter"].split("-")) + (r["exit"],)
        text = lib.rules_text(dd, r["tf"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"],
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(cnt), "registry rows %d vs definitions %d" % (len(reg), len(cnt))
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3t.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "phase1_s": round(t_phase1, 1), "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(),
             "eligibility_sha256": elig_sha, "n_definitions_x_cells_counted": int(len(cnt)), "n_definitions_per_cell": len(defs), "n_sets": a.n_sets,
             "benchmark_seed": randbench.SEED, "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "n_unit_errors": len(errors),
             "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "GAPS-S3T:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "D1/H1", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(cnt)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(cnt), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
