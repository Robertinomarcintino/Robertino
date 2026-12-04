# -*- coding: utf-8 -*-
"""s3au (COUNTED): seven exits (X1 .. X7) x 2 stops x 2 horizons x 2 kinds x 2 units = 112 definitions (96 without X7). One logged run: simulation, tables, reuse check against the s3at cells, independent check.
python research/p3_settle/run_au.py [--n-sets 500] [--n-check 600] [--smoke] [--no-x7]
The raw per-trade file in the run folder's raw/ is deleted when the tables are written."""
import argparse
import hashlib
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import runlog  # noqa: E402
from research.p3_settle import au_lib as L  # noqa: E402
from research.p3_settle import common_au as CU  # noqa: E402
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_settle import verify_independent_au as VI  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_PATH = MT5 / "reports" / "registry_stage3au.csv.gz"
AT_TABLES = HERE / "tables"
SCRIPT = "research/p3_settle/run_au.py"


def best_worst(wide: pd.DataFrame, nmin=60) -> pd.DataFrame:
    """best and worst counted definitions of part A by mean R (financed) and by mean D, among definitions with n >= nmin in A, with part B beside; per unit x kind block and overall."""
    w = wide[wide["counted"]]
    rows = []
    for scope, groups in (("all", [("all", w)]), ("block", [("%s/%s" % k, g) for k, g in w.groupby(["unit", "kind"])])):
        for name, b in groups:
            sub = b[(b["n_A"] >= nmin) & (b["n_B"] >= nmin)]
            for crit, col in (("mean_R_fin_A", "mean_r_A"), ("mean_D_fin_A", "mean_D_fin_A")):
                s = sub.sort_values(col, ascending=False)
                for which, r in (("best", s.iloc[0]), ("worst", s.iloc[-1])):
                    rows.append({"scope": scope, "block": name, "criterion": crit, "which": which, "variant_id": r["variant_id"], "n_A": int(r["n_A"]), "mean_R_fin_A": r["mean_r_A"], "mean_D_fin_A": r["mean_D_fin_A"], "t_weekly_A": r["t_weekly_A"],
                                 "mean_R_net_A": r["mean_r_A_net"], "mean_R_zero_A": r["mean_r_A_zero"], "mean_D_zero_A": r["mean_D_zero_A"], "n_B": int(r["n_B"]), "mean_R_fin_B": r["mean_r_B"], "mean_D_fin_B": r["mean_D_fin_B"],
                                 "t_weekly_B": r["t_weekly_B"], "mean_R_zero_B": r["mean_r_B_zero"], "mean_D_zero_B": r["mean_D_zero_B"], "definitions_in_block": len(b), "eligible": len(sub)})
    return pd.DataFrame(rows)


def target_table(trades: pd.DataFrame) -> pd.DataFrame:
    t = trades[trades["exit"].isin(["X1", "X2"])].copy()
    fb = np.where(t["exit"] == "X1", 0.5, 1.0)
    t["fallback"] = np.abs(t["tgt_dist_D"] - fb) < 1e-9
    g = t.groupby(["symbol", "exit", "kind", "stop", "horizon"]).agg(n=("fallback", "size"), share_fallback_target=("fallback", "mean"), mean_target_dist_D=("tgt_dist_D", "mean"), median_target_dist_D=("tgt_dist_D", "median"))
    return g.reset_index()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--n-check", type=int, default=600)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--no-x7", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    hashes = CU.assert_frozen_au()
    dh = hashes["m1_data_hash"]
    out = HERE / ("smoke" if a.smoke else "")
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3au"
    run["counted"] = True
    run["m1_rules"] = "m1-rules-1 (sha256 %s)" % hashes["m1_rules_sha256"]
    run.update(hashes)
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    with_x7 = not a.no_x7
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | 3au, %d counted definitions" % (CS.COST_MODEL, len(L.counted_definitions(with_x7)))
    outputs = []

    def table(df, name):
        p = tabs / ("au_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
        return p

    frames, inv, prepared = [], [], {}
    for s in CS.SOFTS:
        sd, m15, pop, cand = L.prepare_symbol(s)
        prepared[s] = (sd, m15, pop, cand)
        exits = L.EXITS_ALL if with_x7 else tuple(x for x in L.EXITS_ALL if x != "X7")
        frames.append(L.simulate_symbol(sd, m15, pop, cand, exits=exits))
        h3_missing = int((pop["x3"] < 0).sum())
        inv.append({"symbol": s, "sessions_with_DC": len(pop), "part_A": int((pop["part"] == "A").sum()), "part_B": int((pop["part"] == "B").sum()), "no_H3_exit_bar_last_sessions": h3_missing,
                    "m15_bars": len(m15.t), "m1_bars": len(sd.t), "profile_X7": m15.profile if with_x7 else "", "mintick_X7": m15.mintick if with_x7 else np.nan,
                    "swing_highs_m15": int(m15.swh.sum()), "swing_lows_m15": int(m15.swl.sum())})
        print("simulated", s, round(time.time() - t0, 1), flush=True)
    trades = pd.concat(frames, ignore_index=True)
    del frames
    trades.to_csv(raw / "au_trades_all.csv.gz", index=False, compression="gzip", float_format="%.10g")
    fr = L.split_frames(trades)
    defs = L.all_definitions(with_x7)
    cdefs = L.counted_definitions(with_x7)
    n_def = len(cdefs)
    assert n_def == (112 if with_x7 else 96) and len(set(cdefs)) == n_def
    res = {k: L.results_table(fr, rc, defs) for k, rc in L.RCOLS.items()}
    wide = L.wide_all(res)
    assert len(wide) == len(defs) and wide["variant_id"].is_unique and int(wide["counted"].sum()) == n_def
    pooled = {p: L.pooled_table(fr, p, defs) for p in ("A", "B")}
    wide = L.add_D_means(wide, pooled)
    wc = wide[wide["counted"]]
    print("definitions", n_def, "passA", int(wc["pass_A"].sum()), "survivors", int(wc["survivor"].sum()), "| net basis passA", int(wc["pass_A_net"].sum()), "survivors", int(wc["survivor_net"].sum()), flush=True)
    # ------------------------------------------------------------------ random benchmark for part-A passers (counted definitions only)
    brows = []
    for basis, pa, mcol, tcol, mb, tb in (("fin", "pass_A", "mean_r_A", "t_weekly_A", "mean_r_B", "t_weekly_B"), ("net", "pass_A_net", "mean_r_A_net", "t_weekly_A_net", "mean_r_B_net", "t_weekly_B_net")):
        for k, r in enumerate(wc[wc[pa]].itertuples(index=False)):
            seed = (randbench.SEED + 7919 * (k + 1) + (0 if basis == "fin" else 104729)) % (2 ** 31 - 1)
            rb = L.benchmark_one(fr, r.kind, r.stop, r.exit, r.horizon, r.unit, a.n_sets, seed, basis)
            obs = {"mean_A": getattr(r, mcol), "t_A": getattr(r, tcol), "mean_B": getattr(r, mb), "t_B": getattr(r, tb)}
            brows.append({"basis": basis, "variant_id": r.variant_id, "unit": r.unit, "n_A": r.n_A, "mean_r_A": obs["mean_A"], "t_weekly_A": obs["t_A"], "mean_r_B": obs["mean_B"], "t_weekly_B": obs["t_B"], "seed": seed,
                          **L.percentile_row(obs, rb)})
    bench = pd.DataFrame(brows, columns=None) if brows else pd.DataFrame({"note": ["no counted definition passed part A: no random benchmark needed"]})
    # ------------------------------------------------------------------ checks: reuse (exit none, H1) and independent plain-python
    chk = L.reuse_check(res["net"], res["zero"], pooled, AT_TABLES)
    reuse_bad = int((chk["abs_diff"] > 1e-9).sum())
    ind, ind_bad = VI.run_checks(a.n_check, seed=11, prepared=prepared, verbose=False)
    print("reuse comparisons", len(chk), "mismatches", reuse_bad, "| independent trades", len(ind), "mismatches", ind_bad, flush=True)
    # ------------------------------------------------------------------ tables: part A first, then part B
    for part in ("A", "B"):
        table(pooled[part], "part%s_pooled_by_definition_side.csv.gz" % part)
        table(L.by_year_table(fr, part, defs), "part%s_by_year_side.csv.gz" % part)
        table(L.diag_table(fr, part, defs), "part%s_diagnostics_break_it.csv.gz" % part)
        print("part", part, "tables written", round(time.time() - t0, 1), flush=True)
    table(L.definitions_table(wide, pooled), "definitions_parts_A_B.csv.gz")
    for k in ("fin", "net", "zero"):
        table(res[k], "results_%s.csv.gz" % {"fin": "after_costs_with_financing", "net": "after_costs_no_financing", "zero": "zero_cost"}[k])
    detail = L.family_detail(wide)
    table(detail, "family_detail_vs_baseline.csv.gz")
    table(L.family_summary(detail), "family_summary_vs_baseline.csv")
    ptc = L.per_trade_change(fr, defs)
    table(ptc, "per_trade_change_vs_baseline.csv.gz")
    table(L.per_trade_change_family(ptc), "per_trade_change_by_family_and_exit_kind.csv")
    table(best_worst(wide), "best_worst_definitions.csv")
    table(L.counts_table(wide), "counts.csv")
    table(bench, "partA_passers_benchmark.csv")
    table(chk, "reuse_check_vs_3at_P3-0185.csv")
    table(pd.DataFrame([{"check": "reuse exit none H1 vs s3at P3-0185 cells (SS, F100; with / against; cocoa, soft; net and zero cost)", "comparisons": len(chk), "mismatches_gt_1e-9": reuse_bad, "max_abs_diff": float(chk["abs_diff"].max())},
                        {"check": "independent plain-python re-implementation, random trades", "comparisons": len(ind), "mismatches_gt_1e-9": ind_bad, "max_abs_diff": 0.0}]), "checks_summary.csv")
    table(ind, "independent_check_trades.csv")
    table(target_table(trades), "x1_x2_target_distance_fallback.csv")
    table(pd.DataFrame(inv), "sessions_by_symbol.csv")
    # ------------------------------------------------------------------ registry (one row per counted definition)
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in wc.itertuples(index=False):
        g = L.cell_trades(fr, r.kind, r.stop, r.exit, r.horizon, r.unit)
        x = g["R_fin"].to_numpy()
        w, l_ = x[x > 0], x[x < 0]
        pf = float(w.sum() / -l_.sum()) if len(l_) and l_.sum() != 0 else np.nan
        rr = float(w.mean() / -l_.mean()) if len(w) and len(l_) else np.nan
        txt = "S3au | %s | %s | %s | %s | %s | %s | M1 bid bars, entry at the open of the bar at L-2 min in the direction DC (with) or opposite (against), initial stop %s, exit %s, horizon %s | cost model cm-mt5-0.1 incl. financing (swap table) | readings_3au.txt" % (
            r.kind, r.stop, r.exit, r.horizon, r.unit, CU.FAMILY, r.stop, r.exit, r.horizon)
        reg.append({"variant_id": r.variant_id, "run_id": run.run_id, "date": date, "phase": "3", "family": CU.FAMILY, "rules_hash": hashlib.sha256(txt.encode()).hexdigest(), "instrument_group": r.unit, "timeframe": "M1",
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": CS.COST_MODEL, "n_trades": len(g), "win_rate": f(float((x > 0).mean()) if len(x) else np.nan), "profit_factor": f(pf),
                    "reward_risk": f(rr), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == n_def, len(reg)
    if not a.smoke:
        assert not REG_PATH.exists(), "%s exists already" % REG_PATH
        reg.to_csv(REG_PATH, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(REG_PATH))
    notes = {"wall_seconds": round(time.time() - t0, 1), "n_definitions_counted": int(n_def), "x7_run": with_x7, "n_partA_passers": int(wc["pass_A"].sum()), "n_survivors": int(wc["survivor"].sum()),
             "n_partA_passers_net_basis": int(wc["pass_A_net"].sum()), "n_survivors_net_basis": int(wc["survivor_net"].sum()), "reuse_comparisons": len(chk), "reuse_mismatches": reuse_bad,
             "independent_trades": len(ind), "independent_mismatches": ind_bad, "n_sets": a.n_sets, "benchmark_seed_base": randbench.SEED, "smoke": a.smoke, **hashes}
    runlog.finish_run(run, outputs, "ok", notes=notes)
    shutil.rmtree(raw, ignore_errors=True)
    print("RESULT %s definitions=%d partA_passers=%d survivors=%d (net basis %d / %d) reuse_mismatch=%d indep_mismatch=%d wall=%.0fs" % (
        run.run_id, n_def, wc["pass_A"].sum(), wc["survivor"].sum(), wc["pass_A_net"].sum(), wc["survivor_net"].sum(), reuse_bad, ind_bad, time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
