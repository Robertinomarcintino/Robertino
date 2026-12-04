# -*- coding: utf-8 -*-
"""s3ao parts 1 and 2 (programme addendum 5; COUNTED). One logged run.   python research/p3_weekday/run_part2.py [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

Part 2: 32 definitions per cell (commodity+metal list, M15 index cell, softs) on real costs and at zero cost; D-074: a part-A passer is accepted only if the version with the exit one bar earlier (-X1, a counted
variant run for the passers only) also passes part A; random benchmark of part-A passers."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_weekday_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_weekday import common_wd as CA  # noqa: E402
from research.p3_weekday import libwd, wd  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_sessions import libses as LS  # noqa: E402
from research.p3_sessions import run_section as RS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

SEC = "wd"
REG_PATH = MT5 / "reports" / "registry_stage3ao.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3ao_weekday"
SCRIPT = "research/p3_weekday/run_part2.py"
LIMIT_MB = 5.0
RS.SUMMARY = SUMMARY
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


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
    run["study"] = "S3ao-part1-2"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["loader_rules_v5"] = CA.LOADER_RULES
    run.update(hashes)
    outputs, errors = [], []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1"   # noqa: E731
    raw, rawx = run.dir / "raw", run.dir / "rawx"
    tag = "wd_%s_" % run.run_id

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
    defs = wd.defs_wd()
    bnd = CA.boundaries(cells, a.nproc, a.limit)
    min_n = 1 if smoke else C.MIN_GROUP
    # ------------------------------------------------------------------ stage A: 32 definitions per cell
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
        xdefs[ci] = [(wd.to_x1(r.setup), r.filter, r.exit) for r in p.itertuples(index=False)]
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
        key = {(r.cell, wd.from_x1(r.setup), r.filter, r.exit): r for r in widex.itertuples(index=False)}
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
                           "n_sets": a.n_sets, "floor": libwd.FLOOR, "skip": libwd.SKIP})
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
    # ------------------------------------------------------------------ counts
    def line(scope, d, pa, sv):
        n = len(d)
        ea, es = stats.chance(n)
        return {"scope": scope, "tested": n, "passed_A": int(pa), "survivors": int(sv), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es}
    wide["part"] = np.where(wide["setup"].str.startswith("SESS"), "part 2 (plain direction)", "part 1 (open/close rules)")
    cl = []
    for scope, g in [("all", wide)] + [(p_, g_) for p_, g_ in wide.groupby("part")] + [("%s | %s" % (p_, c_), g_) for (p_, c_), g_ in wide.groupby(["part", "cell"])]:
        cl.append(line("%s: as run" % scope, g, g["pass_A"].sum(), g["survivor"].sum()))
        cl.append(line("%s: with D-074 (exit one bar earlier also passes A)" % scope, g, g["pass_A_d074"].sum(), g["survivor_d074"].sum()))
    cl.append(line("D-074 variants (exit one bar earlier, run for part-A passers only)", widex, widex["pass_A"].sum() if len(widex) else 0, widex["survivor"].sum() if len(widex) else 0))
    n_total = len(wide) + len(widex)
    cl.append({"scope": "N added by this run (parts 1 and 2 + D-074 variants)", "tested": n_total})
    counts = pd.DataFrame(cl)
    # ------------------------------------------------------------------ union proof on real data and the plain session moves of part 2
    ptasks = [{"row": r} for ci in ok_cells for r in (cells[ci]["rows"][:a.limit] if a.limit else cells[ci]["rows"])]
    pres = C.pool_map(libwd.proof_worker, ptasks, nproc=a.nproc)
    prow, pused = [], []
    for tk, r in zip(ptasks, pres):
        if "error" in r:
            errors.append({"tf": "M15", "track": "", "group": "", "symbol": tk["row"]["symbol"], "error": "proof: " + r["error"]})
            continue
        prow += r["rows"]
        pused.append({"symbol": r["symbol"], **{n: v for n, v in zip(("mon", "tue", "wed", "thu", "fri", "sat", "sun"), r["used_by_weekday"])}})
    proof = pd.DataFrame(prow)
    proof_ok = bool(proof["same_signals"].all() and (proof["outcome_field_mismatches"] == 0).all()) if len(proof) else False
    print("union proof: %d (instrument x base definition) checks, all signals equal=%s, outcome mismatches=%d, weekend-session signals in base=%d" % (
        len(proof), bool(proof["same_signals"].all()), int(proof["outcome_field_mismatches"].clip(lower=0).sum()), int(proof["signals_base_weekend_sessions"].sum())), flush=True)
    mtasks, mmeta = [], []
    for ci in ok_cells:
        c = cells[ci]
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            mtasks.append({"row": r, "boundary": int(bnd[c["group"]][0])})
            mmeta.append((c["group"], r["symbol"]))
    mres = C.pool_map(libwd.move_worker, mtasks, nproc=a.nproc)
    mrows = []
    for (grp, sym), r in zip(mmeta, mres):
        if "error" in r:
            errors.append({"tf": "M15", "track": "", "group": grp, "symbol": sym, "error": "moves: " + r["error"]})
            continue
        mrows += [{"cell": grp, "symbol": sym, **x} for x in r["rows"]]
    moves = pd.DataFrame(mrows)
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
    table(proof, "union_proof_real_data.csv")
    table(pd.DataFrame(pused), "used_sessions_by_weekday_by_instrument.csv")
    table(moves, "part2_session_moves_by_weekday.csv")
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
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # ------------------------------------------------------------------ registry
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in list(reg_all) + list(regx):
        dd = (r["setup"], r["filter"], r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(LS.rules_text(SEC, dd).encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]),
                    "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                    "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == n_total, (len(reg), n_total)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3ao.csv.gz"
        assert not reg_path.exists(), "%s exists already" % reg_path
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "n_definitions_counted": int(n_total), "n_partA_passers": int(wide["pass_A"].sum()), "union_proof_all_equal": proof_ok, "union_proof_checks": int(len(proof)),
             "n_partA_passers_d074": int(wide["pass_A_d074"].sum()), "n_survivors": int(wide["survivor"].sum()), "n_survivors_d074": int(wide["survivor_d074"].sum()), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors),
             "registry": str(reg_path) if reg_path else None, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        cols = {"variant_id": "WDY-S3AO:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(),
                "instrument_group": "commodity_metal/index/soft", "timeframe": "M15", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(n_total))}
        with open(SUMMARY, "ab") as fh:
            fh.write(RS.summary_row(cols))
    print("RESULT %s definitions=%d partA_passers=%d d074_passers=%d survivors_d074=%d wall=%.0fs" % (run.run_id, n_total, wide["pass_A"].sum(), wide["pass_A_d074"].sum(), wide["survivor_d074"].sum(), wall))
    return run.run_id


if __name__ == "__main__":
    main()
