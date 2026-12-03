# -*- coding: utf-8 -*-
"""s3x part 2: session-gap rules on M15 bars (programme v1.29, COUNTED). One logged run.

    python research/p3_gaps/run_m15rules.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

48 definitions per cell: FADE / FOLLOW x B1-B4 x N1 / N2 / N5 x stop 0.5 A / 1 A. Cells: every M15 cell of the harness (p3_m15.common.universe) plus the commodity-and-metal
group (instrument list in m15_commodity_metal_group.txt, written before the run). Two passes (real costs, zero cost). Smoke runs need --out and write no registry rows."""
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
from research.p3_gaps import libx as X  # noqa: E402
from research.p3_gaps.run_gapmap import LOADER_RULES  # noqa: E402
from research.p3_gaps.run_gapsw import pooled_stats  # noqa: E402
from research.p3_m15 import common as M15  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3x.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3x_session_gaps_m15"
SCRIPT = "research/p3_gaps/run_m15rules.py"
GROUP_FILE = HERE / "m15_commodity_metal_group.txt"
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


def build_cells(errors):
    cs, left = M15.universe()
    for l in left:
        errors.append({"tf": "M15", "track": l["track"], "group": l["group"], "symbol": l["symbol"], "error": "left out: " + l["reason"]})
    cells = [{"tf": "M15", **c} for c in cs]
    syms = [x.strip() for x in GROUP_FILE.read_text().split() if x.strip()]
    cm = pd.read_csv(M15.COST_MAP).set_index("symbol")
    rows = []
    for s in syms:
        try:
            b = H.load_unit(cm.loc[s, "file_name"], "M15")
        except Exception as e:                                      # noqa: BLE001
            errors.append({"tf": "M15", "track": "mixed", "group": "commodity_metal", "symbol": s, "error": "no M15 history: %s" % e})
            continue
        rows.append({"symbol": s, "file_name": cm.loc[s, "file_name"], "group": "commodity", "track": "mixed", "n_bars": int(len(b))})
    if len(rows) >= 5:
        cells.append({"tf": "M15", "track": "mixed", "group": "commodity_metal", "rows": rows})
    else:
        errors.append({"tf": "M15", "track": "mixed", "group": "commodity_metal", "symbol": "(group)", "error": "fewer than 5 instruments with M15 history: group not run"})
    return cells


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
    group_sha = hashlib.sha256(GROUP_FILE.read_bytes()).hexdigest()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3x-m15-gap-rules"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["commodity_group_file_sha256"] = group_sha
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw, raw0 = run.dir / "raw", run.dir / "raw_zero"
    raw.mkdir(exist_ok=True)
    raw0.mkdir(exist_ok=True)
    errors = []
    cells = build_cells(errors)
    defs = X.definitions()
    didx = {x: k for k, x in enumerate(defs)}
    t1 = time.time()
    tasks = []
    for ci, c in enumerate(cells):
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            for zc, rt in ((False, raw), (True, raw0)):
                tasks.append({"track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(rt), "defs": defs, "cell_i": ci, "zero_cost": zc})
    res1 = C.pool_map(X.inst_worker, tasks, nproc=a.nproc)
    names, names0, infos = {}, {}, []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": "M15", "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        (names0 if tk["zero_cost"] else names).setdefault(tk["cell_i"], []).append(r["name"])
        if not tk["zero_cost"]:
            infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 history rule; D-046)" %
                  (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))) if len(info_df) else "no data"
    print("phase 1 done: %d instruments, %.0fs" % (len(info_df), time.time() - t1), flush=True)
    min_n = 1 if smoke else C.MIN_GROUP
    kept = []
    for ci, c in enumerate(cells):
        n_ok = len(names.get(ci, []))
        if n_ok < min_n or len(names0.get(ci, [])) != n_ok:
            if n_ok:
                errors.append({"tf": "M15", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments left" % n_ok})
            continue
        kept.append((ci, c))
    for d_ in (names, names0):
        for ci in d_:
            d_[ci].sort()

    def t2_of(rt, nm):
        return [{"track": c["track"], "group": c["group"], "raw": str(rt), "names": nm[ci], "defs": defs} for ci, c in kept]
    res2 = C.pool_map(X.cell_stats_worker, t2_of(raw, names), nproc=a.nproc)
    res2z = C.pool_map(X.cell_stats_worker, t2_of(raw0, names0), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ok_cells, tr, trz = [], [], [], [], [], [], [], []
    for (ci, c), r, rz in zip(kept, res2, res2z):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": "M15", "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        assert r["info"]["boundary_epoch"] == rz["info"]["boundary_epoch"]
        rows += r["rows"]
        rows0 += rz["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        for src, dst in ((r["trades"], tr), (rz["trades"], trz)):
            if len(src):
                dst.append(src)
        cinfo.append(r["info"])
        ok_cells.append((ci, c, r["info"]))
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta = results[["variant_id", "kind", "band", "entry", "stop"]].drop_duplicates("variant_id")
    wide = wide.merge(meta, on="variant_id", how="left")
    cnt = wide
    counts = stats.counts_table(cnt)
    print("phase 2 done: %d definition x cell rows" % len(cnt), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    # phase 3: random benchmark of part-A passers
    passers = cnt[cnt["pass_A"]]
    tasks3 = []
    for cid, (ci, c, inf) in enumerate(ok_cells):
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[passers["cell"] == cell]
        items = [{"def_id": didx[(r.kind, r.band, r.entry, r.stop)], "kind": r.kind, "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": inf["boundary_epoch"], "cell_id": cid,
                           "passers": items[q:q + 4], "n_sets": a.n_sets})
    res3 = C.pool_map(X.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": "M15", "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    pb = passers[BENCH_KEEP].merge(bench, on="variant_id", how="left") if len(bench) else passers[BENCH_KEEP].copy()
    surv = cnt[cnt["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    # pooled by kind x stop x band x entry x side (parts A and B, net and zero-cost)
    TR = pd.concat(tr, ignore_index=True) if tr else pd.DataFrame()
    TRZ = pd.concat(trz, ignore_index=True) if trz else pd.DataFrame()
    prow = []
    for k, dd in enumerate(defs):
        for side_name, sm in (("long", 1), ("short", -1), ("both", 0)):
            def pick(T):
                if not len(T):
                    return T
                m = T["d"] == k
                return T[m & (T["side"] == sm)] if sm else T[m]
            sel, selz = pick(TR), pick(TRZ)
            if not len(sel):
                continue
            ps, pz = pooled_stats(sel), pooled_stats(selz) if len(selz) else {}
            prow.append({"kind": dd[0], "band": dd[1], "entry": dd[2], "stop": dd[3], "side": side_name, **{k_ + "_net": v for k_, v in ps.items()}, **{k_ + "_zero": v for k_, v in pz.items()}})
    pooled = pd.DataFrame(prow)
    table(results, "xr_results.csv.gz")
    table(cnt, "xr_definitions.csv.gz")
    table(counts, "xr_counts.csv")
    table(surv, "xr_survivors.csv")
    table(pb, "xr_partA_passers_benchmark.csv")
    table(pooled, "xr_pooled_by_side.csv")
    table(cells_df, "xr_cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "xr_instruments.csv")
    table(pd.DataFrame(funnel), "xr_signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "xr_skipped_units.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in reg_all:
        dd = (r["kind"], r["band"], r["entry"], r["stop"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(X.rules_text(dd).encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": "M15", "direction": "both",
                    "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]),
                    "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                    "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(cnt), "registry rows %d vs definitions %d" % (len(reg), len(cnt))
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3x.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            reg_w = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            reg_w = reg
        reg_w.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "commodity_group_file_sha256": group_sha,
             "n_definitions_x_cells_counted": int(len(cnt)), "n_partA_passers": int(len(passers)), "n_survivors": int(len(surv)), "n_sets": a.n_sets,
             "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "GAPX-S3X:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "all",
                "timeframe": "M15", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(cnt)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(cnt), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
