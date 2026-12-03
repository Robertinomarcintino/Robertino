# -*- coding: utf-8 -*-
"""s3w: buying large gaps down, real or the opening spread? (programme v1.28, COUNTED). One logged run.

    python research/p3_gaps/run_gapsw.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

15 definitions per D1 cell of s3t (B3 / B4 / B34 x E0, E0x3, E0x5, E1, E2), plus 3 not-counted controls (same entries on days without a gap). Two passes (real costs,
zero cost). E1 only on cells with at least 5 instruments that have H4 bars; other cells are listed. Smoke runs (--limit) need --out and write no registry rows."""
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
from research.p3_gaps import libw as W  # noqa: E402
from research.p3_gaps.run_gapmap import ELIG, EXCLUDED_GROUPS, LOADER_RULES  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search import mining as M  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3w.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3w_gapdown_long"
SCRIPT = "research/p3_gaps/run_gapsw.py"
MIN_H4_INST = C.MIN_GROUP
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B",
              "t_weekly_B", "share_inst_pos_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


def pooled_stats(df: pd.DataFrame) -> dict:
    out = {}
    for part, m in (("A", df["part_A"].to_numpy()), ("B", ~df["part_A"].to_numpy())):
        r = df["r"].to_numpy(float)[m]
        te = df["t_entry"].to_numpy(np.int64)[m]
        if len(r):
            t, w, mean = M.weekly_t_events(M.week_index(te), r)
            out.update({"n_" + part: int(len(r)), "mean_" + part: float(mean), "t_" + part: float(t), "weeks_" + part: int(w)})
        else:
            out.update({"n_" + part: 0, "mean_" + part: np.nan, "t_" + part: np.nan, "weeks_" + part: 0})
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
    run["study"] = "S3w-gapdown-long"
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
    cells = [c for c in V.cell_rows("D1") if c["group"] not in EXCLUDED_GROUPS]
    h4 = {(c["track"], c["group"], r["symbol"]): r for c in V.cell_rows("H4") for r in c["rows"]}
    defs = W.definitions()
    didx = {x: k for k, x in enumerate(defs)}
    for c in cells:
        errors.extend(c.get("dropped", []))
    # ------------------------------------------------------------------ phase 1
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt), "defs": defs, "cell_i": ci, "zero_cost": zc,
                              "elig_path": str(ELIG), "h4_row": h4.get((c["track"], c["group"], r["symbol"]))})
    res1 = C.pool_map(W.inst_worker, tasks, nproc=a.nproc)
    names, names0, infos, yrs = {}, {}, [], []
    h4n = {}
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": "D1", "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        (names0 if tk["zero_cost"] else names).setdefault(tk["cell_i"], []).append(r["name"])
        if not tk["zero_cost"]:
            infos.append(r["info"])
            yrs += r["years"]
            h4n[tk["cell_i"]] = h4n.get(tk["cell_i"], 0) + int(r["has_h4"])
    info_df = pd.DataFrame(infos)
    ydf = pd.DataFrame(yrs)
    if len(ydf):
        ydf["used"] = ydf["used"].fillna(False).astype(bool)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" %
                  (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), time.time() - t1), flush=True)
    # ------------------------------------------------------------------ phase 2
    min_n = 1 if smoke else C.MIN_GROUP
    kept = []
    for ci, c in enumerate(cells):
        n_ok = len(names.get(ci, []))
        if n_ok < min_n or len(names0.get(ci, [])) != n_ok:
            if n_ok:
                errors.append({"tf": "D1", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments left" % n_ok})
            continue
        kept.append((ci, c))
    for d_ in (names, names0):
        for ci in d_:
            d_[ci].sort()

    def t2_of(rt, nm):
        return [{"track": c["track"], "group": c["group"], "raw": str(rt), "names": nm[ci], "defs": defs} for ci, c in kept]
    res2 = C.pool_map(W.cell_stats_worker, t2_of(raw, names), nproc=a.nproc)
    res2z = C.pool_map(W.cell_stats_worker, t2_of(raw0, names0), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ok_cells, tr, trz, opens = [], [], [], [], [], [], [], [], []
    e1_cells, e1_not_run = set(), []
    for (ci, c), r, rz in zip(kept, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": "D1", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        cell = "%s:%s" % (c["track"], c["group"])
        run_e1 = h4n.get(ci, 0) >= MIN_H4_INST
        if run_e1:
            e1_cells.add(cell)
        else:
            e1_not_run.append({"cell": cell, "instruments_with_h4": h4n.get(ci, 0), "instruments": len(names[ci]), "reason": "fewer than %d instruments with H4 bars" % MIN_H4_INST})
        drop = (lambda dd: defs[dd][1] == "E1") if not run_e1 else (lambda dd: False)
        rows += [x for x in r["rows"] if not drop(x["d"])]
        rows0 += [x for x in rz["rows"] if not drop(x["d"])]
        reg_all += [x for x in r["reg"] if x["d"] < W.N_COUNTED and not drop(x["d"])]
        funnel += [x for x in r["funnel"] if not drop(x["d"])]
        for src, dst in ((r["trades"], tr), (rz["trades"], trz)):
            if len(src):
                dst.append(src[[not drop(k) for k in src["d"]]])
        opens.append(r["open"])
        cinfo.append(r["info"] | {"instruments_with_h4": h4n.get(ci, 0), "E1_run": run_e1})
        ok_cells.append((ci, c, r["info"]))
    results = pd.DataFrame(rows)
    wide_all = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(
        columns={c_: c_ + "_zero" for c_ in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide_all = wide_all.merge(zc, on="variant_id", how="left")
    wide_all["band"] = wide_all["filter"]
    wide_all["entry"] = wide_all["exit"]
    dmap = {W.variant_id(dd, "D1", "x", "y").split(":")[0].rsplit("-D1", 1)[0]: k for k, dd in enumerate(defs)}
    wide_all["d"] = [dmap["GAPW-%s-%s" % (b, e)] for b, e in zip(wide_all["band"], wide_all["entry"])]
    cnt = wide_all[wide_all["d"] < W.N_COUNTED].copy()
    ctl_w = wide_all[wide_all["d"] >= W.N_COUNTED].copy()
    counts = stats.counts_table(cnt)
    print("phase 2 done: %d counted definition x cell rows" % len(cnt), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # ------------------------------------------------------------------ phase 3: random benchmark of part-A passers with a D1-open entry (E0, E0x3, E0x5)
    passers = cnt[cnt["pass_A"]]
    tasks3 = []
    for cid, (ci, c, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["cell"] == cell) & passers["entry"].isin(["E0", "E0x3", "E0x5"])]
        items = [{"def_id": int(r.d), "def": W.bench_def((r.band, r.entry)), "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": "D1", "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci],
                           "boundary": inf["boundary_epoch"], "cell_id": cid, "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(lib.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": "D1", "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    pb = passers[BENCH_KEEP].merge(bench, on="variant_id", how="left") if len(bench) else passers[BENCH_KEEP].copy()
    surv = cnt[cnt["survivor"]]
    print("phase 3 done: %d part-A passers (%d benchmarked: E0 types only), %d survivors" % (len(passers), len(bench), len(surv)), flush=True)
    # ------------------------------------------------------------------ pooled readings, controls, by year, opening effect
    TR = pd.concat(tr, ignore_index=True) if tr else pd.DataFrame()
    TRZ = pd.concat(trz, ignore_index=True) if trz else pd.DataFrame()
    pools = {"share cells": lambda g: g.str.startswith("share_"), "all cells": lambda g: g.notna()}
    prow = []
    for pname, f in pools.items():
        for k, dd in enumerate(defs):
            sel = TR[(TR["d"] == k) & f(TR["group"])] if len(TR) else TR
            selz = TRZ[(TRZ["d"] == k) & f(TRZ["group"])] if len(TRZ) else TRZ
            if not len(sel):
                continue
            ps, pz = pooled_stats(sel), pooled_stats(selz) if len(selz) else {}
            row = {"pool": pname, "band": dd[0], "entry": dd[1], "counted": k < W.N_COUNTED, "n_cells": int(sel["cell"].nunique()), "n_instrument_cells": int(sel["cell"].nunique()),
                   **{k_ + "_net": v for k_, v in ps.items()}, **{k_ + "_zero": v for k_, v in pz.items()}}
            row["pooled_pass"] = bool(k < W.N_COUNTED and ps["mean_A"] > 0 and ps["t_A"] >= 3 and ps["mean_B"] > 0 and ps["t_B"] >= 2)
            prow.append(row)
    pooled = pd.DataFrame(prow)
    yrows = []
    if len(TR):
        TR["year"] = pd.to_datetime(TR["t_entry"], unit="s").dt.year
        TRZ["year"] = pd.to_datetime(TRZ["t_entry"], unit="s").dt.year
        for (k, y), g in TR.groupby(["d", "year"]):
            gz = TRZ[(TRZ["d"] == k) & (TRZ["year"] == y)]
            yrows.append({"band": defs[k][0], "entry": defs[k][1], "year": int(y), "n": len(g), "mean_r_net": float(g["r"].mean()), "n_zero": len(gz),
                          "mean_r_zero": float(gz["r"].mean()) if len(gz) else np.nan})
    byyear = pd.DataFrame(yrows)
    od = pd.concat(opens, ignore_index=True) if opens else pd.DataFrame()
    orow = []
    if len(od):
        od["group"] = od["cell"].str.split(":").str[1]
        for pname, f in pools.items():
            for part_name, pm in (("A", od["part_A"]), ("B", ~od["part_A"])):
                for kind, lab in ((3, "gap down B3"), (4, "gap down B4"), (0, "ordinary day")):
                    m = f(od["group"]) & pm & (od["kind"] == kind)
                    x = od.loc[m, "move"].to_numpy(float)
                    orow.append({"pool": pname, "part": part_name, "kind": lab, "n": int(len(x)), "mean_first_h4_close_minus_d1_open_in_A": float(x.mean()) if len(x) else np.nan,
                                 "sd": float(x.std(ddof=1)) if len(x) > 1 else np.nan})
    opening = pd.DataFrame(orow)
    mapping = (od.groupby("cell").agg(days=("t", "size"), share_first_h4_open_equals_d1_open=("same_open", "mean"), share_last_h4_close_equals_d1_close=("same_close", "mean")).reset_index()
               if len(od) else pd.DataFrame())
    # ------------------------------------------------------------------ tables
    table(results, "gw_results.csv.gz")
    table(cnt, "gw_definitions.csv.gz")
    table(ctl_w, "gw_controls_by_cell.csv.gz")
    table(counts, "gw_counts.csv")
    table(surv, "gw_survivors.csv")
    table(pb, "gw_partA_passers_benchmark.csv")
    table(pooled, "gw_pooled.csv")
    table(byyear, "gw_by_year.csv")
    table(opening, "gw_opening_effect.csv")
    table(mapping, "gw_h4_d1_mapping.csv")
    table(pd.DataFrame(e1_not_run, columns=["cell", "instruments_with_h4", "instruments", "reason"]), "gw_e1_not_run.csv")
    table(cells_df, "gw_cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "gw_instruments.csv")
    table(ydf[~ydf["used"]] if len(ydf) else ydf, "gw_instrument_years_excluded.csv")
    table(pd.DataFrame(funnel), "gw_signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "gw_skipped_units.csv")
    # ------------------------------------------------------------------ registry
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        text = W.rules_text(defs[r["d"]])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": "D1" if r["exit"] != "E1" else "D1/H4",
                    "direction": "long", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(cnt), "registry rows %d vs definitions %d" % (len(reg), len(cnt))
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3w.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "eligibility_sha256": elig_sha,
             "n_definitions_x_cells_counted": int(len(cnt)), "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "n_sets": a.n_sets,
             "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None,
             "e1_cells": sorted(e1_cells)}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "GAPW-S3W:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash,
                "instrument_group": "all", "timeframe": "D1/H4", "direction": "long", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                "n_trades": str(int(len(cnt)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(cnt), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
