# -*- coding: utf-8 -*-
"""s3as part 2 (COUNTED): 3 directions x 3 stops x 2 exits = 18 definitions in each of two units (cocoa; five softs) = 36; mirrors (zero cost) reported, not counted.
One logged run.  python research/p3_settle/run_part2.py [--n-sets 500] [--smoke]"""
import argparse
import hashlib
import os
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
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_settle import part2lib as P2  # noqa: E402
from research.p3_settle import settle as ST  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_PATH = MT5 / "reports" / "registry_stage3as.csv.gz"
SCRIPT = "research/p3_settle/run_part2.py"
REF_PATH = HERE / "ref_trades_cocoa.csv.gz"
UNITS = CS.UNITS


def hhmm(t):
    return pd.to_datetime(t, unit="s").strftime("%Y-%m-%d %H:%M") if t >= 0 else ""


def ref_trades(sd, grid) -> pd.DataFrame:
    """DC x SW x XC on cocoa, one row per session with a spike (all sessions of the data with >= 300 bars), real cost and zero cost."""
    tab = sd.tab
    rows = []
    gp, gn = grid[("SW", "XC", 1, "net")], grid[("SW", "XC", -1, "net")]
    zp, zn = grid[("SW", "XC", 1, "zero")], grid[("SW", "XC", -1, "zero")]
    for i, r in enumerate(tab.itertuples(index=False)):
        if r.status == "short":
            continue
        d = int(r.DC)
        row = {"session_date": str(pd.to_datetime(r.Lt - 60, unit="s").date()), "L_time": hhmm(r.Lt), "L_epoch": r.Lt, "n_bars": r.n, "D": r.D, "spike_time": hhmm(sd.t[r.p]) if r.p >= 0 else "",
               "spike_volume": float(sd.v[r.p]) if r.p >= 0 else np.nan, "RV": r.rv, "cluster_move": r.cluster, "direction_DC": d, "status": r.status}
        trade = False
        why = r.status
        if r.status == "ok" and d != 0:
            g, z = (gp, zp) if d > 0 else (gn, zn)
            if g["valid"][i] and z["valid"][i]:
                trade = True
                e, ix = int(r.e), int(g["ix"][i])
                kswing = int(r.sw_lo_k) if d > 0 else int(r.sw_hi_k)
                lvl = r.sw_lo if d > 0 else r.sw_hi
                row.update({"entry_time": hhmm(sd.t[e]), "entry_epoch": int(sd.t[e]), "entry_bid_open": float(sd.o[e]), "entry_fill": g["fill"][i],
                            "swing_bar_time": hhmm(sd.t[kswing]) if kswing >= 0 else "", "swing_price": lvl if np.isfinite(lvl) else np.nan,
                            "stop_basis": "swing" if np.isfinite(lvl) else "session_extreme", "session_extreme": r.ses_lo if d > 0 else r.ses_hi, "stop_price": g["stop"][i], "stop_distance_R": g["dist"][i],
                            "exit_time": hhmm(sd.t[ix]), "exit_epoch": int(sd.t[ix]), "exit_price": g["xpx"][i], "exit_reason": ["time_XC", "stop", "gap_stop"][int(g["reason"][i])],
                            "next_session_bars": int(r.nE - r.nS + 1), "xC_fallback": bool(r.fbC), "R_net": g["R"][i], "R_zero_cost": z["R"][i], "pnl_D_net": g["pnl"][i] / r.D, "pnl_D_zero_cost": z["pnl"][i] / r.D,
                            "spread_entry_bar": sd.sp[e], "spread_exit_bar": sd.sp[ix], "stop_distance_zero_cost_R": z["dist"][i], "stop_zero_cost": z["stop"][i]})
            else:
                why = "stop_not_beyond_entry"
        elif r.status == "ok":
            why = "no_direction"
        row["traded"] = trade
        row["no_trade_reason"] = "" if trade else why
        rows.append(row)
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    hashes = CS.assert_frozen()
    dh = hashes["m1_data_hash"]
    out = HERE / ("smoke" if a.smoke else "")
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3as-part2"
    run["m1_rules"] = "m1-rules-1 (sha256 %s)" % hashes["m1_rules_sha256"]
    run.update(hashes)
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s" % CS.COST_MODEL
    outputs = []

    def table(df, name, rawdir=False):
        p = (raw if rawdir else tabs) / ("st2_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    syms, pools, trades_l, alt_l, ref = {}, {}, [], {"m1": [], "p1": []}, None
    for s in CS.SOFTS:
        sd = CS.Sym(s)
        syms[s] = sd
        grid = P2.simulate_grid(sd, sd.tab)
        trades_l.append(P2.trade_frame(sd, sd.tab, grid))
        pools[s] = P2.build_pools(sd, sd.tab, grid)
        if s == "Cocoa":
            ref = ref_trades(sd, grid)
        for nm in ("m1", "p1"):
            t2 = P2.shifted_tab(sd, sd.tab, nm)
            alt_l[nm].append(P2.trade_frame(sd, t2, P2.simulate_grid(sd, t2), fin=False))
        print("simulated", s, round(time.time() - t0, 1), flush=True)
    trades = pd.concat(trades_l, ignore_index=True)
    alt = {nm: pd.concat(v, ignore_index=True) for nm, v in alt_l.items()}
    for nm, df_ in (("trades_all.csv.gz", trades), ("session_table.csv.gz", pd.concat([sd.tab for sd in syms.values()], ignore_index=True))):
        p_ = raw / ("st2_%s_%s" % (run.run_id, nm))
        df_.to_csv(p_, index=False, compression="gzip", float_format="%.12g")      # full precision, raw per-trade file (git-ignored folder)
        outputs.append(str(p_))
    pd.DataFrame(ref).to_csv(REF_PATH, index=False, compression="gzip", float_format="%.10g") if not a.smoke else None
    print("ref trades", len(ref), "traded", int(ref["traded"].sum()), flush=True)
    # ------------------------------------------------------------------ statistics, per unit
    res_net = pd.concat([P2.results_table(trades, u, sy, "R_net") for u, sy in UNITS.items()], ignore_index=True)
    res_zero = pd.concat([P2.results_table(trades, u, sy, "R_zero") for u, sy in UNITS.items()], ignore_index=True)
    res_tab = pd.concat([P2.results_table(trades, u, sy, "R_fin_tab") for u, sy in UNITS.items()], ignore_index=True)
    res_pct = pd.concat([P2.results_table(trades, u, sy, "R_fin_pct") for u, sy in UNITS.items()], ignore_index=True)
    wide = P2.wide_with_zero(res_net, res_zero)
    for nm, rs in (("fin_tab", res_tab), ("fin_pct", res_pct)):
        w = stats.wide_table(rs)[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B"]]
        wide = wide.merge(w.rename(columns=lambda c_: c_ if c_ == "variant_id" else "%s_%s" % (c_, nm)), on="variant_id", how="left")
    wide["counted"] = True
    print("definitions", len(wide), "passA", int(wide["pass_A"].sum()), "survivors", int(wide["survivor"].sum()), flush=True)
    # ------------------------------------------------------------------ random benchmark for part-A passers
    brows = []
    for k, r in enumerate(wide[wide["pass_A"]].itertuples(index=False)):
        unit = r.group
        seed = (randbench.SEED + 7919 * (k + 1)) % (2 ** 31 - 1)
        rb = P2.benchmark_one(pools, trades, r.setup, r.filter, r.exit, UNITS[unit], a.n_sets, seed)
        brows.append({"variant_id": r.variant_id, "unit": unit, "n_A": r.n_A, "mean_r_A": r.mean_r_A, "t_weekly_A": r.t_weekly_A, "n_B": r.n_B, "mean_r_B": r.mean_r_B, "t_weekly_B": r.t_weekly_B,
                      "seed": seed, **P2.percentile_row({"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}, rb)})
    bench = pd.DataFrame(brows)
    # ------------------------------------------------------------------ tables
    table(res_net, "results_net.csv.gz")
    table(res_zero, "results_zero_cost.csv.gz")
    table(wide, "definitions.csv")
    table(P2.mirror_table(trades, UNITS), "mirrors_zero_cost_not_counted.csv")
    table(P2.pooled_table(trades, UNITS), "pooled_by_definition_part_side.csv")
    table(P2.by_year_table(trades, UNITS), "by_year_side.csv")
    table(P2.friday_table(trades, UNITS), "friday_vs_other_entries.csv")
    table(P2.by_symbol_table(trades), "by_symbol.csv")
    table(P2.diag_table(trades, UNITS, alt), "diagnostics_by_definition.csv")
    table(bench, "partA_passers_benchmark.csv")
    n_def = len(wide)
    ea, es = stats.chance(n_def)
    counts = pd.DataFrame([{"scope": "all 36 counted definitions", "tested": n_def, "passed_A": int(wide["pass_A"].sum()), "survivors": int(wide["survivor"].sum()), "expected_passed_A_by_chance": ea,
                            "expected_survivors_by_chance": es, "positive_net_A": int((wide["mean_r_A"] > 0).sum()), "positive_net_B": int((wide["mean_r_B"] > 0).sum()),
                            "positive_net_A_and_B": int(((wide["mean_r_A"] > 0) & (wide["mean_r_B"] > 0)).sum()), "positive_zero_cost_A_and_B": int(((wide["mean_r_A_zero"] > 0) & (wide["mean_r_B_zero"] > 0)).sum())}]
                          + [{"scope": "unit " + u, "tested": len(g), "passed_A": int(g["pass_A"].sum()), "survivors": int(g["survivor"].sum()), "positive_net_A": int((g["mean_r_A"] > 0).sum()),
                              "positive_net_B": int((g["mean_r_B"] > 0).sum()), "positive_net_A_and_B": int(((g["mean_r_A"] > 0) & (g["mean_r_B"] > 0)).sum()),
                              "positive_zero_cost_A_and_B": int(((g["mean_r_A_zero"] > 0) & (g["mean_r_B_zero"] > 0)).sum())} for u, g in wide.groupby("group")])
    table(counts, "counts.csv")
    table(pd.DataFrame([CS.session_inventory(sd) for sd in syms.values()]), "sessions_used_dropped.csv")
    # trades skipped for an invalid stop (RD-8) and financing coverage
    cov = []
    for s, sd in syms.items():
        tr = trades[trades["symbol"] == s]
        for rule, stop, ex in P2.DEFS:
            g = tr[(tr["rule"] == rule) & (tr["stop"] == stop) & (tr["exit"] == ex)]
            has = int(((sd.tab["status"] == "ok") & (sd.tab[rule] != 0)).sum())
            cov.append({"symbol": s, "rule": rule, "stop": stop, "exit": ex, "signals": has, "trades": len(g), "skipped_stop_not_beyond_entry": has - len(g), "financing_available": bool(g["R_fin_tab"].notna().all()) if len(g) else False,
                        "swap_mode": sd.fs["swap_mode"] if sd.fs else -1})
    table(pd.DataFrame(cov), "signals_trades_skipped_financing_coverage.csv")
    # ------------------------------------------------------------------ registry (counted definitions only: 36; the mirrors are not registered)
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in wide.itertuples(index=False):
        g = trades[(trades["symbol"].isin(UNITS[r.group])) & (trades["rule"] == r.setup) & (trades["stop"] == r.filter) & (trades["exit"] == r.exit)]
        x = g["R_net"].to_numpy()
        w, l_ = x[x > 0], x[x < 0]
        pf = float(w.sum() / -l_.sum()) if len(l_) and l_.sum() != 0 else np.nan
        rr = float(w.mean() / -l_.mean()) if len(w) and len(l_) else np.nan
        txt = "S3as | %s | %s | %s | %s | M1 bid bars, spike bar = highest tick volume with open in [L-150, L-20] min, entry at the open of the bar at L-2 min, exit next session | cost model cm-mt5-0.1 | readings.txt" % (r.setup, r.filter, r.exit, r.group)
        reg.append({"variant_id": r.variant_id, "run_id": run.run_id, "date": date, "phase": "3", "family": CS.FAMILY, "rules_hash": hashlib.sha256(txt.encode()).hexdigest(), "instrument_group": r.group, "timeframe": "M1",
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": CS.COST_MODEL, "n_trades": len(g), "win_rate": f(float((x > 0).mean()) if len(x) else np.nan), "profit_factor": f(pf),
                    "reward_risk": f(rr), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == 36, len(reg)
    if not a.smoke:
        assert not REG_PATH.exists(), "%s exists already" % REG_PATH
        reg.to_csv(REG_PATH, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(REG_PATH))
        outputs.append(str(REF_PATH))
    notes = {"wall_seconds": round(time.time() - t0, 1), "n_definitions_counted": int(n_def), "n_partA_passers": int(wide["pass_A"].sum()), "n_survivors": int(wide["survivor"].sum()), "n_sets": a.n_sets,
             "benchmark_seed_base": randbench.SEED, "mirrors_counted": False, "smoke": a.smoke, **hashes}
    runlog.finish_run(run, outputs, "ok", notes=notes)
    print("RESULT %s definitions=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, n_def, wide["pass_A"].sum(), wide["survivor"].sum(), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
