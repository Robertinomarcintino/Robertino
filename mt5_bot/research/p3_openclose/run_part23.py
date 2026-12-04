# -*- coding: utf-8 -*-
"""s3am parts 2 and 3 (programme addendum 4; COUNTED). One logged run.   python research/p3_openclose/run_part23.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

Part 2: 27 definitions per cell (commodity+metal list, M15 index cell, softs) on real costs and at zero cost; D-074: a part-A passer is accepted only if the version with the exit one bar earlier (-X1, a counted
variant run for the passers only) also passes part A; random benchmark of part-A passers. Part 3: walk-forward choice of units (W12, W6) on the net trades of part 2, RECENT / REST pooled per cell."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_openclose_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sst  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_openclose import common_am as CA  # noqa: E402
from research.p3_openclose import libam, oc  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_sessions import libses as LS  # noqa: E402
from research.p3_sessions import run_section as RS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

SEC = "am"
REG_PATH = MT5 / "reports" / "registry_stage3am.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3am_open_close_candles"
SCRIPT = "research/p3_openclose/run_part23.py"
LIMIT_MB = 5.0
RS.SUMMARY = SUMMARY
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]
P3_DEFS = [("RECENT-W12", "pooled", "units"), ("REST-W12", "pooled", "units"), ("RECENT-W6", "pooled", "units"), ("REST-W6", "pooled", "units")]


def stats_task(kind, cells, ok_cells, names, sym_of, raw, bnd, pas, defs=None):
    out_ = []
    for ci in ok_cells:
        c = cells[ci]
        t = {"sec": SEC, "tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "symbols": sym_of[ci], "pas": pas, "boundary": int(bnd[c["group"]][0]),
             "boundary_rule": bnd[c["group"]][2]}
        if defs is not None:
            t["defs"] = defs[ci]
        out_.append(t)
    return out_


def collect_stats(res, resz, ok_cells, cells, errors):
    rows, rows0, reg_all, funnel, cinfo, ext, ext0, by_inst, by_inst0, by_year = [], [], [], [], [], [], [], [], [], []
    for ci, r, rz in zip(ok_cells, res, resz):
        for rr, lab in ((r, ""), (rz, "zero-cost ")):
            if "error" in rr:
                errors.append({"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": "(cell)", "error": lab + "stats: " + rr["error"]})
        if "error" in r or "error" in rz:
            continue
        rows += r["rows"]
        rows0 += rz["rows"]
        reg_all += r["reg"]
        funnel += r["funnel"]
        ext += r["ext"]
        ext0 += rz["ext"]
        for src, dst in ((r["by_inst"], by_inst), (rz["by_inst"], by_inst0), (r["by_year"], by_year)):
            if len(src):
                dst.append(src)
        cinfo.append(r["info"])
    return rows, rows0, reg_all, funnel, cinfo, ext, ext0, by_inst, by_inst0, by_year


def wide_with_zero(results, results0):
    wide, wide0 = stats.wide_table(results), stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    return wide.merge(zc, on="variant_id", how="left")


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
    assert H.loader_rules_version() == CA.LOADER_RULES, H.loader_rules_version()
    hashes = CA.assert_frozen()
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3am-part2-3"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["loader_rules_v5"] = CA.LOADER_RULES
    run.update(hashes)
    outputs, errors = [], []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1"   # noqa: E731
    raw, rawx = run.dir / "raw", run.dir / "rawx"
    tag = "am_%s_" % run.run_id

    def table(df, name):
        big = len(df) and df.memory_usage(deep=True).sum() > 3 * LIMIT_MB * 1e6
        p = (raw if big else tabs) / (tag + name)
        p.parent.mkdir(parents=True, exist_ok=True)
        R3.write_table(df, p, footer())
        if p.stat().st_size > LIMIT_MB * 1e6 and p.parent == tabs:
            q = raw / p.name
            q.parent.mkdir(parents=True, exist_ok=True)
            p.rename(q)
            p = q
        outputs.append(str(p))

    cells = CA.build_cells()
    defs = oc.defs_am()
    bnd = CA.boundaries(cells, a.nproc, a.limit)
    min_n = 1 if smoke else C.MIN_GROUP
    # ------------------------------------------------------------------ stage A: 27 definitions per cell
    tasks, tk_ci = [], []
    for ci, c in enumerate(cells):
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"sec": SEC, "tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw)})
            tk_ci.append(ci)
    res1 = C.pool_map(LS.inst_worker, tasks, nproc=a.nproc)
    names, infos, extras, sess_tabs = {}, [], [], []
    for tk, ci, r in zip(tasks, tk_ci, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
        extras.append({"group": tk["group"], **r["extras"]})
        sess_tabs.append(r["fb"].assign(cell=tk["group"]))
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True)))
    print("stage A phase 1 done: %d instruments" % len(info_df), flush=True)
    ok_cells = []
    for ci, c in enumerate(cells):
        if ci not in names:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell not run: no instrument with a daily break and history"})
            continue
        if len(names[ci]) < min_n:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell not run: %d instruments with a daily break and history, minimum %d" % (len(names[ci]), min_n)})
            continue
        names[ci].sort()
        ok_cells.append(ci)
    sym_of = {ci: [n_.split("_", 1)[1] for n_ in names[ci]] for ci in ok_cells}
    res2 = C.pool_map(LS.cell_stats_worker, stats_task("net", cells, ok_cells, names, sym_of, raw, bnd, "net"), nproc=a.nproc)
    res2z = C.pool_map(LS.cell_stats_worker, stats_task("zero", cells, ok_cells, names, sym_of, raw, bnd, "zero"), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ext, ext0, by_inst, by_inst0, by_year = collect_stats(res2, res2z, ok_cells, cells, errors)
    results, results0 = pd.DataFrame(rows), pd.DataFrame(rows0)
    wide = wide_with_zero(results, results0)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    print("stage A phase 2 done: %d definition x cell rows, %d part-A passers" % (len(wide), int(wide["pass_A"].sum())), flush=True)
    # ------------------------------------------------------------------ stage B (D-074): exit one bar earlier, for part-A passers only (counted variants)
    passers = wide[wide["pass_A"]]
    xdefs = {}
    for ci in ok_cells:
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[passers["cell"] == cell]
        xdefs[ci] = [(r.setup + "-X1", r.filter, r.exit) for r in p.itertuples(index=False)]
    xcells = [ci for ci in ok_cells if xdefs[ci]]
    widex = pd.DataFrame()
    regx, EXTX, funx = [], [], []
    if xcells:
        tasksx, tkx = [], []
        for ci in xcells:
            c = cells[ci]
            rows_c = c["rows"][:a.limit] if a.limit else c["rows"]
            by_sym = {r["symbol"]: r for r in rows_c}
            for ii, sym in enumerate(sym_of[ci]):
                tasksx.append({"sec": SEC, "tf": c["tf"], "track": c["track"], "group": c["group"], "row": by_sym[sym], "inst_idx": ii, "raw": str(rawx), "defs": xdefs[ci]})
                tkx.append(ci)
        resx = C.pool_map(LS.inst_worker, tasksx, nproc=a.nproc)
        namesx = {}
        for tk, ci, r in zip(tasksx, tkx, resx):
            if "error" in r or r.get("name") is None:
                errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": "stage B: " + str(r.get("error") or r.get("errors"))})
                continue
            namesx.setdefault(ci, []).append(r["name"])
        for ci in xcells:
            namesx[ci].sort()
            assert namesx[ci] == names[ci], "stage B instruments differ from stage A"
        rx = C.pool_map(LS.cell_stats_worker, stats_task("net", cells, xcells, names, sym_of, rawx, bnd, "net", xdefs), nproc=a.nproc)
        rxz = C.pool_map(LS.cell_stats_worker, stats_task("zero", cells, xcells, names, sym_of, rawx, bnd, "zero", xdefs), nproc=a.nproc)
        rowsx, rowsx0, regx, funx, _, EXTX, _, _, _, _ = collect_stats(rx, rxz, xcells, cells, errors)
        widex = wide_with_zero(pd.DataFrame(rowsx), pd.DataFrame(rowsx0))
    # link
    wide["pass_A_exit_one_bar_earlier"] = False
    wide["mean_r_A_X1"], wide["n_A_X1"], wide["t_weekly_A_X1"], wide["mean_r_B_X1"], wide["pass_B_X1"] = np.nan, np.nan, np.nan, np.nan, False
    if len(widex):
        key = {(r.cell, r.setup[:-3], r.filter, r.exit): r for r in widex.itertuples(index=False)}
        for q, r in enumerate(wide.itertuples(index=False)):
            x = key.get((r.cell, r.setup, r.filter, r.exit))
            if x is not None:
                wide.loc[wide.index[q], ["pass_A_exit_one_bar_earlier", "mean_r_A_X1", "n_A_X1", "t_weekly_A_X1", "mean_r_B_X1", "pass_B_X1"]] = [bool(x.pass_A), x.mean_r_A, x.n_A, x.t_weekly_A, x.mean_r_B, bool(x.pass_B)]
    wide["pass_A_d074"] = wide["pass_A"] & wide["pass_A_exit_one_bar_earlier"].astype(bool)
    wide["survivor_d074"] = wide["pass_A_d074"] & wide["pass_B"]
    # ------------------------------------------------------------------ random benchmark of part-A passers (as run: unmoved definition)
    didx = {d: k for k, d in enumerate(defs)}
    tasks3 = []
    for cid, ci in enumerate(ok_cells):
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        binfo = cells_df[cells_df["cell"] == cell].iloc[0]
        p = passers[passers["cell"] == cell]
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "variant_id": r.variant_id, "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": int(binfo["boundary_epoch"]), "cell_id": cid, "passers": items[q:q + 4],
                           "n_sets": a.n_sets, "floor": core_floor(), "skip": core_skip()})
    res3 = C.pool_map(LS.bench_worker, tasks3, nproc=a.nproc) if tasks3 else []
    brows = []
    for tk, r in zip(tasks3, res3):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    bench = pd.DataFrame(brows)
    keep = [c_ for c_ in BENCH_KEEP if c_ in passers.columns]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    print("stage B/C done: %d D-074 passers, %d survivors (D-074)" % (int(wide["pass_A_d074"].sum()), int(wide["survivor_d074"].sum())), flush=True)
    # ------------------------------------------------------------------ part 3
    p3rows, p3reg, date_rows, p3_trades = [], [], [], {}
    for ci in ok_cells:
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        bn = int(cells_df[cells_df["cell"] == cell]["boundary_epoch"].iloc[0])
        tn = LS.CellRaw(str(raw), c["tf"], c["track"], c["group"], names[ci], "net").trades_all()
        tz = LS.CellRaw(str(raw), c["tf"], c["track"], c["group"], names[ci], "zero").trades_all()
        tfirst = {r["symbol"]: r["t_first"] for r in infos if r["group"] == c["group"]}
        tlast = {r["symbol"]: r["t_last"] for r in infos if r["group"] == c["group"]}
        for win in ("W12", "W6"):
            res_p = walk_forward(tn, tz, names[ci], sym_of[ci], tfirst, tlast, win)
            date_rows += [{"cell": cell, "tf": c["tf"], "window": win, **r} for r in res_p["dates"]]
            for kind in ("RECENT", "REST"):
                dd = ("%s-%s" % (kind, win), "pooled", "units")
                vid = LS.variant_id(SEC, dd, c["tf"], c["track"], c["group"])
                head = {"tf": c["tf"], "track": c["track"], "group": c["group"], "cell": cell, "setup": dd[0], "filter": dd[1], "exit": dd[2], "variant_id": vid, "d": 0, "counted": True}
                arr = res_p[kind]
                for r_ in stats.definition_rows(arr, bn):
                    p3rows.append({**head, **r_})
                rr = arr["r"]
                p3reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": LS.stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
                p3_trades[(cell, dd[0])] = {"zero_mean": res_p[kind + "_zero_mean"], "zero_n": res_p[kind + "_zero_n"]}
    r3 = pd.DataFrame(p3rows)
    wide3 = stats.wide_table(r3) if len(r3) else pd.DataFrame()
    if len(wide3):
        wide3["mean_r_all_zero_cost_following"] = [p3_trades[(r.cell, r.setup)]["zero_mean"] for r in wide3.itertuples(index=False)]
    DT = pd.DataFrame(date_rows)
    print("part 3 done: %d definition x cell rows" % len(wide3), flush=True)
    # ------------------------------------------------------------------ counts
    def line(scope, d, pa, sv):
        n = len(d)
        ea, es = stats.chance(n)
        return {"scope": scope, "tested": n, "passed_A": int(pa), "survivors": int(sv), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es}
    cl = [line("part 2, 27 per cell (as run)", wide, wide["pass_A"].sum(), wide["survivor"].sum()),
          line("part 2 with D-074 (pass A only if the exit one bar earlier also passes A)", wide, wide["pass_A_d074"].sum(), wide["survivor_d074"].sum()),
          line("D-074 variants (exit one bar earlier, run for part-A passers only)", widex, widex["pass_A"].sum() if len(widex) else 0, widex["survivor"].sum() if len(widex) else 0)]
    if len(wide3):
        cl.append(line("part 3, 4 per cell", wide3, wide3["pass_A"].sum(), wide3["survivor"].sum()))
    for cell, g in wide.groupby("cell"):
        cl.append(line("part 2 cell " + cell, g, g["pass_A"].sum(), g["survivor"].sum()))
    n_total = len(wide) + len(widex) + len(wide3)
    cl.append({"scope": "N added by this run (part 2 + D-074 variants + part 3)", "tested": n_total})
    counts = pd.DataFrame(cl)
    # ------------------------------------------------------------------ tables
    EXT, EXT0 = pd.DataFrame(ext), pd.DataFrame(ext0)
    kk = ["setup", "filter", "exit", "part", "side"]
    pooled = RS.pool(EXT[EXT["part"].isin(["A", "B"])], kk)
    pooled0 = RS.pool(EXT0[EXT0["part"].isin(["A", "B"])], kk).rename(columns={"mean_r": "mean_r_zero_cost", "n": "n_zero"})[kk + ["n_zero", "mean_r_zero_cost"]]
    pooled = pooled.merge(pooled0, on=kk, how="left").rename(columns={"mean_r": "mean_r_net"})
    byc = RS.pool(EXT[EXT["part"].isin(["A", "B"]) & (EXT["side"] == "both")], ["group", "setup", "filter", "exit", "part"])
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(wide[wide["survivor_d074"] | wide["survivor"]], "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    if len(widex):
        table(widex, "definitions_exit_one_bar_earlier.csv.gz")
    table(pooled, "pooled_by_definition.csv")
    table(byc, "pooled_by_cell_definition.csv")
    table(EXT, "extras_by_cell.csv.gz")
    table(pd.concat(by_inst, ignore_index=True) if by_inst else pd.DataFrame(), "by_instrument_net.csv.gz")
    table(pd.concat(by_inst0, ignore_index=True) if by_inst0 else pd.DataFrame(), "by_instrument_zero.csv.gz")
    table(pd.concat(by_year, ignore_index=True) if by_year else pd.DataFrame(), "by_year.csv.gz")
    table(cells_df, "cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    table(pd.DataFrame(extras), "sessions_used_by_instrument.csv")
    table(pd.concat(sess_tabs, ignore_index=True), "session_times_by_instrument_year.csv")
    table(pd.DataFrame(funnel), "funnel.csv.gz")
    table(r3, "part3_results.csv")
    table(wide3, "part3_definitions.csv")
    table(DT, "part3_by_date.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # ------------------------------------------------------------------ registry
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in list(reg_all) + list(regx) + list(p3reg):
        dd = (r["setup"], r["filter"], r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256((LS.rules_text(SEC, dd) if not r["setup"].split("-")[0] in ("RECENT", "REST") else part3_rules(dd)).encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                    "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == n_total, (len(reg), n_total)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3am.csv.gz"
        assert not reg_path.exists(), "%s exists already" % reg_path
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "n_definitions_counted": int(n_total), "n_partA_passers": int(wide["pass_A"].sum()),
             "n_partA_passers_d074": int(wide["pass_A_d074"].sum()), "n_survivors_d074": int(wide["survivor_d074"].sum()), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors),
             "registry": str(reg_path) if reg_path else None, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        cols = {"variant_id": "OCS-S3AM:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(),
                "instrument_group": "commodity_metal/index/soft", "timeframe": "M15", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(n_total))}
        with open(SUMMARY, "ab") as fh:
            fh.write(RS.summary_row(cols))
    print("RESULT %s definitions=%d partA_passers=%d d074_passers=%d survivors_d074=%d wall=%.0fs" % (run.run_id, n_total, wide["pass_A"].sum(), wide["pass_A_d074"].sum(), wide["survivor_d074"].sum(), wall))
    return run.run_id


def core_floor():
    return LS.core.FLOOR_A


def core_skip():
    return LS.core.SKIP_A


def part3_rules(d) -> str:
    return ("S3am part 3 | %s | at each half-year start from the first with 12 months of history, units (instrument x one of the 27 definitions) chosen on their trades that EXITED before the date within the last "
            "12 months (W12, n>=30) or 6 months (W6, n>=20) with mean R > 0 and t >= 2; RECENT = trades of chosen units entered in the following six months, REST = the same for the other units, pooled per cell | "
            "cost model cm-mt5-0.1" % d[0])


def walk_forward(tn: dict, tz: dict, names, symbols, tfirst, tlast, win: str) -> dict:
    """Part 3 on the trades of one cell. tn / tz: LS.CellRaw.trades_all of the net / zero-cost pass (keys d, inst, t_entry, t_exit, r, side, stop_a, floor). Returns pooled arrays for chosen (RECENT) and not
    chosen (REST) units in the following six months and one row per date."""
    nd = int(tn["d"].max()) + 1 if len(tn["d"]) else 0
    ninst = len(names)
    units = {}
    for d in range(nd):
        for i in range(ninst):
            m = (tn["d"] == d) & (tn["inst"] == i)
            units[(d, i)] = {"t_entry": tn["t_entry"][m], "t_exit": tn["t_exit"][m], "r": tn["r"][m], "t_first": tfirst[symbols[i]], "m": m}
    mz = {(d, i): (tz["d"] == d) & (tz["inst"] == i) for d in range(nd) for i in range(ninst)}
    t_lo = min(tfirst.values())
    t_hi = max(tlast.values())
    Ts = oc.half_year_starts(t_lo, t_hi)
    sel = {"RECENT": [], "REST": []}
    selz = {"RECENT": [], "REST": []}
    rows = []
    for T in Ts:
        T2 = oc.add_months(T, 6)
        ch = oc.choose({k: u for k, u in units.items()}, T, win)
        if not ch:
            continue
        months, nmin = oc.W_SPEC[win]
        exp_ch, n_el, n_ch = 0.0, 0, 0
        pos = {"RECENT": [], "REST": []}
        agg = {"RECENT": [0, 0.0], "REST": [0, 0.0]}
        for key, (chosen, elig, n, mean, tt) in ch.items():
            u = units[key]
            if elig:
                n_el += 1
                exp_ch += float(sst.t.sf(oc.T_MIN, n - 1))
            n_ch += int(chosen)
            kind = "RECENT" if chosen else "REST"
            fm = (u["t_entry"] >= T) & (u["t_entry"] < T2)
            idx = np.nonzero(u["m"])[0][fm]
            if len(idx):
                sel[kind].append(idx)
                x = tn["r"][idx]
                pos[kind].append(float(x.mean()))
                agg[kind][0] += len(idx)
                agg[kind][1] += float(x.sum())
            fz = (tz["t_entry"][mz[key]] >= T) & (tz["t_entry"][mz[key]] < T2)
            idz = np.nonzero(mz[key])[0][fz]
            if len(idz):
                selz[kind].append(idz)
        rows.append({"date": str(pd.Timestamp(T, unit="s").date()), "units_with_history": len(ch), "units_eligible": n_el, "units_chosen": n_ch, "units_expected_by_chance": exp_ch,
                     "chosen_with_following_trades": len(pos["RECENT"]), "share_chosen_positive_following": float(np.mean(np.asarray(pos["RECENT"]) > 0)) if pos["RECENT"] else np.nan,
                     "notchosen_with_following_trades": len(pos["REST"]), "share_notchosen_positive_following": float(np.mean(np.asarray(pos["REST"]) > 0)) if pos["REST"] else np.nan,
                     "n_trades_chosen": agg["RECENT"][0], "mean_r_chosen": agg["RECENT"][1] / agg["RECENT"][0] if agg["RECENT"][0] else np.nan,
                     "n_trades_notchosen": agg["REST"][0], "mean_r_notchosen": agg["REST"][1] / agg["REST"][0] if agg["REST"][0] else np.nan})
    out = {"dates": rows}
    for kind in ("RECENT", "REST"):
        idx = np.concatenate(sel[kind]) if sel[kind] else np.zeros(0, np.int64)
        out[kind] = {k: (tn[k][idx]) for k in ("t_entry", "t_exit", "r", "side", "inst", "stop_a", "floor")}
        idz = np.concatenate(selz[kind]) if selz[kind] else np.zeros(0, np.int64)
        out[kind + "_zero_mean"] = float(tz["r"][idz].mean()) if len(idz) else np.nan
        out[kind + "_zero_n"] = int(len(idz))
    return out


if __name__ == "__main__":
    main()
