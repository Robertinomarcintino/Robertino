# -*- coding: utf-8 -*-
"""Addendum 3 sections s3af / s3ah / s3ag (COUNTED), one logged run each.   python research/p3_sessions/run_section.py --sec af|ah|ag [--nproc 2] [--n-sets 500] [--out DIR] [--limit N] [--no-registry]

Two passes (real costs, zero cost); the survivor rule of s3c judged on the real-cost result; random benchmark of part-A passers. Smoke runs (--limit) need --out and write nothing to reports/."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_sessions_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_sessions import common_ses as CS  # noqa: E402
from research.p3_sessions import libses as LS  # noqa: E402
from research.p3_sessions import sessions as SS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_DIR = MT5 / "reports"
SUMMARY = REG_DIR / "registry.csv"
FAMILY = {"af": "s3af_london_sweep", "ah": "s3ah_index_cash_open", "ag": "s3ag_gold_overnight"}
VPFX = {"af": "LSW-S3AF", "ah": "IBO-S3AH", "ag": "GOV-S3AG"}
SCRIPT = "research/p3_sessions/run_section.py"
LIMIT_MB = 5.0
BENCH_KEEP = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
              "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]


def summary_row(cols: dict) -> bytes:
    header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
    vals = [str(cols.get(k, "")) for k in header]
    assert not any("," in v or "\n" in v for v in vals), "a comma in a summary field"
    assert len(vals) == 21, "the registry has %d columns, not 21" % len(vals)
    return (",".join(vals) + "\n").encode("utf-8")


def pool(frame, keys):
    out = []
    for k, g in frame.groupby(keys):
        row = dict(zip(keys, k if isinstance(k, tuple) else (k,)))
        n = g["n"].sum()
        row["n"] = int(n)
        for col in ("mean_r", "mean_cost_R", "mean_days_held", "mean_bars", "share_open_at_rollover", "share_stopped", "share_target", "share_time", "mean_net_bp"):
            m = np.isfinite(g[col]) & (g["n"] > 0)
            row[col] = float((g[col][m] * g["n"][m]).sum() / g["n"][m].sum()) if m.any() else np.nan
        out.append(row)
    return pd.DataFrame(out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sec", required=True, choices=["af", "ah", "ag"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    sec = a.sec
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    assert H.loader_rules_version() == CS.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    hashes = CS.assert_frozen(sec, smoke)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3%s" % sec
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["loader_rules_v5"] = CS.LOADER_RULES
    run.update(hashes)
    outputs, errors = [], []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cost model cm-mt5-0.1"   # noqa: E731
    raw = run.dir / "raw"
    tag = "ses_%s_%s_" % (sec, run.run_id)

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
        return p

    cells = CS.build_cells(sec)
    defs = LS.defs_of(sec)
    min_n = 1 if (smoke or sec != "af") else C.MIN_GROUP
    boundary = {}
    if sec == "ag":
        boundary = {0: (CS.GOLD_BOUNDARY, np.nan, "fixed: boundary of the H1 commodity+metal list (2020-01-01)")}
    elif sec == "ah":
        rows_h = CS.harness_index_rows()
        tms = C.pool_map(LS.times_worker, [{"tf": "M15", "row": r} for r in rows_h], nproc=a.nproc)
        tl = [r["t"] for r in tms if "t" in r]
        b, sh, how = H.cell_boundary("long", tl)
        boundary = {0: (b, sh, "harness M15 index cell (long), %s, share of bars before 2013-01-01 %.3f" % (how, sh))}
    tasks, tk_ci = [], []
    for ci, c in enumerate(cells):
        if len(c["rows"]) < min_n:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments" % len(c["rows"])})
            continue
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"sec": sec, "tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw)})
            tk_ci.append(ci)
    res1 = C.pool_map(LS.inst_worker, tasks, nproc=a.nproc)
    names, infos, extras, fbs = {}, [], [], []
    for tk, ci, r in zip(tasks, tk_ci, res1):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
        extras.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], **r["extras"]})
        if "fb" in r:
            fbs.append(r["fb"])
    info_df = pd.DataFrame(infos)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; D-046)" % (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True)))
    print("phase 1 done: %d instruments" % len(info_df), flush=True)
    ok_cells = []
    for ci, c in enumerate(cells):
        if ci not in names:
            continue
        if len(names[ci]) < min_n:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped: %d instruments with history" % len(names[ci])})
            continue
        names[ci].sort()
        ok_cells.append(ci)
    sym_of = {ci: [n_.split("_", 1)[1] for n_ in names[ci]] for ci in ok_cells}

    def t2_of(pas):
        out_ = []
        for ci in ok_cells:
            t = {"sec": sec, "tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "raw": str(raw), "names": names[ci], "symbols": sym_of[ci], "pas": pas}
            if ci in boundary:
                t["boundary"], t["boundary_rule"] = int(boundary[ci][0]), boundary[ci][2]
            out_.append(t)
        return out_
    res2 = C.pool_map(LS.cell_stats_worker, t2_of("net"), nproc=a.nproc)
    res2z = C.pool_map(LS.cell_stats_worker, t2_of("zero"), nproc=a.nproc)
    rows, rows0, reg_all, funnel, cinfo, ext, ext0, by_inst, by_year = [], [], [], [], [], [], [], [], []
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
    results, results0 = pd.DataFrame(rows), pd.DataFrame(rows0)
    wide, wide0 = stats.wide_table(results), stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows" % len(wide), flush=True)
    cells_df = pd.DataFrame(cinfo)
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    passers = wide[wide["pass_A"]]
    didx = {d: k for k, d in enumerate(defs)}
    floor_a, skip_a = (LS.core.FLOOR_A, LS.core.SKIP_A) if sec != "ag" else (0.0, 1e18)
    tasks3 = []
    for cid, ci in enumerate(ok_cells):
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        binfo = cells_df[(cells_df["cell"] == cell) & (cells_df["tf"] == c["tf"])].iloc[0]
        p = passers[(passers["cell"] == cell) & (passers["tf"] == c["tf"])]
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "variant_id": r.variant_id, "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}}
                 for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks3.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": int(binfo["boundary_epoch"]), "cell_id": cid,
                           "passers": items[q:q + 4], "n_sets": a.n_sets, "floor": floor_a, "skip": skip_a})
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
    surv = wide[wide["survivor"]]
    surv = surv.merge(bench, on="variant_id", how="left") if len(surv) and len(bench) else surv
    print("phase 3 done: %d part-A passers, %d survivors" % (len(passers), len(surv)), flush=True)
    EXT, EXT0 = pd.DataFrame(ext), pd.DataFrame(ext0)
    BI = pd.concat(by_inst, ignore_index=True) if by_inst else pd.DataFrame()
    BY = pd.concat(by_year, ignore_index=True) if by_year else pd.DataFrame()
    kk = ["setup", "filter", "exit", "part", "side"]
    pooled = pool(EXT[EXT["part"].isin(["A", "B"])], kk)
    pooled0 = pool(EXT0[EXT0["part"].isin(["A", "B"])], kk).rename(columns={"mean_r": "mean_r_zero_cost", "n": "n_zero"})[kk + ["n_zero", "mean_r_zero_cost"]]
    pooled = pooled.merge(pooled0, on=kk, how="left").rename(columns={"mean_r": "mean_r_net"})
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(surv, "survivors.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(pooled, "pooled_by_definition.csv")
    table(EXT, "extras_by_cell.csv.gz")
    table(BI, "by_instrument.csv.gz")
    table(BY, "by_year.csv.gz")
    table(cells_df, "cells.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    table(pd.DataFrame(funnel), "funnel.csv.gz")
    # section specific tables
    EX = pd.DataFrame(extras)
    if sec == "af":
        grp = EX.drop(columns=["symbol"]).groupby(["tf", "track", "group"], as_index=False).sum()
        for nm in ("real", "phantom"):
            grp[nm + "_share_days_with_signal"] = grp[nm + "_days_signal"] / grp[nm + "_days_range_ok"]
            grp[nm + "_share_with_trend"] = grp[nm + "_with_trend"] / grp[nm + "_signals"]
            grp[nm + "_share_with_of_stated"] = grp[nm + "_with_trend"] / (grp[nm + "_with_trend"] + grp[nm + "_against_trend"])
            grp[nm + "_share_reach_mid"] = grp[nm + "_reach_mid"] / grp[nm + "_signals"]
            grp[nm + "_share_reach_opp"] = grp[nm + "_reach_opp"] / grp[nm + "_signals"]
        table(grp, "sweep_shares_by_cell.csv")
        table(EX, "sweep_shares_by_instrument.csv")
        w = wide.copy()
        w["cellkey"] = w["tf"] + "|" + w["cell"]
        eff = []
        for (ck,), g in w.groupby(["cellkey"]):
            tw = g[(g["setup"] == "TIME") & (g["filter"] == "WITH")].iloc[0]
            ta = g[(g["setup"] == "TIME") & (g["filter"] == "AGAINST")].iloc[0]
            for r in g[g["setup"] == "SWEEP"].itertuples(index=False):
                ph = g[(g["setup"] == "PHANTOM") & (g["filter"] == r.filter) & (g["exit"] == r.exit)].iloc[0]
                row = {"cell": r.cell, "tf": r.tf, "filter": r.filter, "exit": r.exit}
                for p in ("A", "B"):
                    row.update({"n_real_" + p: getattr(r, "n_" + p), "mean_real_" + p: getattr(r, "mean_r_" + p), "n_phantom_" + p: ph["n_" + p], "mean_phantom_" + p: ph["mean_r_" + p],
                                "mean_time_with_" + p: tw["mean_r_" + p], "mean_time_against_" + p: ta["mean_r_" + p],
                                "real_minus_phantom_" + p: getattr(r, "mean_r_" + p) - ph["mean_r_" + p], "real_minus_time_with_" + p: getattr(r, "mean_r_" + p) - tw["mean_r_" + p]})
                row["effect"] = bool(all(row["mean_real_" + p] > row["mean_phantom_" + p] and row["mean_real_" + p] > row["mean_time_with_" + p] for p in ("A", "B")))
                row["survivor"] = bool(r.survivor)
                eff.append(row)
        table(pd.DataFrame(eff), "real_vs_phantom_vs_time.csv")
    if sec == "ah" and fbs:
        FB = pd.concat(fbs, ignore_index=True)
        bnd_day = int(boundary[0][0]) // 86400
        FB["part"] = np.where(FB["day"] < bnd_day, "A", "B")
        rowsfb = []
        for (sym, tz), g0 in FB.groupby(["symbol", "tz"]):
            for lab, m in (("all", g0["narrow"] >= -1), ("narrow", g0["narrow"] == 1), ("wide", g0["narrow"] == 0)):
                for part in ("A", "B", "A+B"):
                    g = g0[m & ((g0["part"] == part) | (part == "A+B"))]
                    cnt = g["outcome"].value_counts()
                    h, o_, bsb, nn = (int(cnt.get(k, 0)) for k in ("half_side", "other_side", "both_same_bar", "none"))
                    rowsfb.append({"symbol": sym, "tz": tz, "sessions_kind": lab, "part": part, "n_sessions": int(len(g)), "n_half_side_first": h, "n_other_side_first": o_, "n_both_same_bar": bsb, "n_no_break": nn,
                                   "share_half_first_of_all": h / len(g) if len(g) else np.nan, "share_half_first_of_breaks": h / (h + o_) if h + o_ else np.nan,
                                   "share_half_first_of_breaks_incl_same_bar_as_miss": h / (h + o_ + bsb) if h + o_ + bsb else np.nan})
        FBT = pd.DataFrame(rowsfb)
        allr = []
        for lab in ("all", "narrow", "wide"):
            for part in ("A", "B", "A+B"):
                g = FBT[(FBT["sessions_kind"] == lab) & (FBT["part"] == part)]
                h, o_, bsb, nn = (int(g[c_].sum()) for c_ in ("n_half_side_first", "n_other_side_first", "n_both_same_bar", "n_no_break"))
                allr.append({"symbol": "ALL", "tz": "", "sessions_kind": lab, "part": part, "n_sessions": int(g["n_sessions"].sum()), "n_half_side_first": h, "n_other_side_first": o_, "n_both_same_bar": bsb, "n_no_break": nn,
                             "share_half_first_of_all": h / g["n_sessions"].sum() if g["n_sessions"].sum() else np.nan, "share_half_first_of_breaks": h / (h + o_) if h + o_ else np.nan,
                             "share_half_first_of_breaks_incl_same_bar_as_miss": h / (h + o_ + bsb) if h + o_ + bsb else np.nan})
        table(pd.concat([FBT, pd.DataFrame(allr)], ignore_index=True), "first_break_by_instrument.csv")
    if sec == "ag":
        ci = ok_cells[0]
        c = cells[ci]
        bnd = int(cells_df["boundary_epoch"].iloc[0])
        tn = LS.trades_frame(str(raw), c["tf"], c["track"], c["group"], names[ci], sym_of[ci], sec, "net")
        tz_ = LS.trades_frame(str(raw), c["tf"], c["track"], c["group"], names[ci], sym_of[ci], sec, "zero")
        parts = []
        for lab, fr in (("net", tn), ("zero_cost", tz_)):
            ldn, lmin, lwd = SS.local_fields(fr["t_entry"].to_numpy(np.int64), "America/New_York")
            fr = fr.assign(ny_weekday=lwd, year=pd.to_datetime(fr["t_entry"], unit="s").dt.year, part=np.where(fr["t_entry"] < bnd, "A", "B"), pas=lab, def_name=[defs[k][1] for k in fr["d"]])
            parts.append(fr)
        FR = pd.concat(parts, ignore_index=True)
        WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        FR["ny_weekday"] = [WD[int(w)] for w in FR["ny_weekday"]]
        rowsg = []
        for key in (None, "ny_weekday", "year"):
            keys = ["def_name", "part"] + ([key] if key else [])
            for k_, g in FR.groupby(keys + ["pas"]):
                pass
            gg = FR.groupby(keys + ["pas"]).agg(n=("bp_net", "size"), mean_bp=("bp_net", "mean"), mean_r=("r", "mean"), share_win=("bp_net", lambda x: float((x > 0).mean())), mean_cost_R=("cost_r", "mean"),
                                                 share_nights_ge1=("nights", lambda x: float((x > 0).mean()))).reset_index()
            gg["by"] = key or "all"
            gg = gg.rename(columns={key: "level"}) if key else gg.assign(level="all")
            rowsg.append(gg)
        G = pd.concat(rowsg, ignore_index=True)
        wideg = G.pivot_table(index=["by", "level", "def_name", "part"], columns="pas", values=["n", "mean_bp", "mean_r", "mean_cost_R", "share_nights_ge1"], aggfunc="first")
        wideg.columns = ["%s_%s" % (a_, b_) for a_, b_ in wideg.columns]
        table(wideg.reset_index().rename(columns={"mean_bp_zero_cost": "gross_bp_zero_cost_pass", "mean_bp_net": "net_bp"}), "gold_bp_by_weekday_year.csv")
        tm = FR[FR["pas"] == "net"].copy()
        sdh = pd.to_datetime(tm["t_entry"], unit="s")
        xdh = pd.to_datetime(tm["t_exit"], unit="s")
        table(pd.DataFrame({"def_name": tm["def_name"], "entry_server_hour": sdh.dt.hour, "exit_server_hour": xdh.dt.hour, "nights": tm["nights"]}).groupby(["def_name", "entry_server_hour", "exit_server_hour", "nights"]).size().rename("n").reset_index(),
              "gold_window_server_time_and_rollover.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    dmap = {variant_ for variant_ in []}
    for r in reg_all:
        dd = (r["setup"], r["filter"], r["exit"])
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY[sec], "rules_hash": hashlib.sha256(LS.rules_text(sec, dd).encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both" if sec != "ag" else "long", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1",
                    "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                    "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == len(wide)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_DIR / ("registry_stage3%s.csv.gz" % sec) if not smoke else out / ("registry_stage3%s.csv.gz" % sec)
        assert not reg_path.exists(), "%s exists already" % reg_path
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": H.loader_rules_version(), "n_definitions_x_cells_counted": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(len(surv)), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry:
        tfs = "/".join(sorted({c["tf"] for c in cells}))
        grp_name = {"af": "all", "ah": "index_cash_open", "ag": "XAUUSD"}[sec]
        cols = {"variant_id": "%s:%s" % (VPFX[sec], run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY[sec], "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(),
                "instrument_group": grp_name, "timeframe": tfs, "direction": "both" if sec != "ag" else "long", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        with open(SUMMARY, "ab") as fh:
            fh.write(summary_row(cols))
    print("RESULT %s sec=%s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, sec, len(wide), len(passers), len(surv), wall))
    return run.run_id


if __name__ == "__main__":
    main()
