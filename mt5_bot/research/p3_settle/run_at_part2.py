# -*- coding: utf-8 -*-
"""s3at part 2 (COUNTED): 7 stops x 4 targets x 3 break-even x 2 sides x 2 session sets x 2 units = 672 definitions. One logged run.
python research/p3_settle/run_at_part2.py [--n-sets 500] [--smoke]
Order: simulation, part A tables written first, then part B, then the tables across parts. Raw per-trade file in the run folder's raw/ is deleted when the tables are written."""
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
from research.p3_settle import at_part1lib as P1  # noqa: E402
from research.p3_settle import at_part2lib as P2  # noqa: E402
from research.p3_settle import common_at as CA  # noqa: E402
from research.p3_settle import common_st as CS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_PATH = MT5 / "reports" / "registry_stage3at.csv.gz"
SCRIPT = "research/p3_settle/run_at_part2.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    hashes = CA.assert_frozen_at()
    dh = hashes["m1_data_hash"]
    out = HERE / ("smoke" if a.smoke else "")
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3at-part2"
    run["counted"] = True
    run["m1_rules"] = "m1-rules-1 (sha256 %s)" % hashes["m1_rules_sha256"]
    run.update(hashes)
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | 3at part 2, 672 counted definitions" % CS.COST_MODEL
    outputs = []

    def table(df, name):
        p = tabs / ("at2_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    ph = CS.placeholder_years()
    frames, inv = [], []
    for s in CS.SOFTS:
        sd = CS.Sym(s)
        pop = P1.population(sd)
        frames.append(P2.simulate_symbol(sd, pop))
        inv.append({"symbol": s, "sessions_with_DC": len(pop), "sessions_large": int(pop["large"].sum()), "part_A": int((pop["part"] == "A").sum()), "part_B": int((pop["part"] == "B").sum()),
                    "large_A": int(((pop["part"] == "A") & pop["large"]).sum()), "large_B": int(((pop["part"] == "B") & pop["large"]).sum())})
        print("simulated", s, round(time.time() - t0, 1), flush=True)
    trades = pd.concat(frames, ignore_index=True)
    del frames
    trades.to_csv(raw / "at2_trades_all.csv.gz", index=False, compression="gzip", float_format="%.10g")
    fr = P2.split_frames(trades)
    del trades
    defs = P2.all_definitions()
    assert len(defs) == 672 and len(set(defs)) == 672
    res_net, res_zero = P2.results_table(fr, "R_net"), P2.results_table(fr, "R_zero")
    wide = P2.wide_with_zero(res_net, res_zero)
    assert len(wide) == 672 and wide["variant_id"].is_unique
    pooled = {p: P2.pooled_table(fr, p) for p in ("A", "B")}
    wide = P2.add_D_means(wide, pooled)
    wide["counted"] = True
    n_def = len(wide)
    print("definitions", n_def, "passA", int(wide["pass_A"].sum()), "survivors", int(wide["survivor"].sum()), flush=True)
    # ------------------------------------------------------------------ random benchmark for part-A passers
    brows = []
    for k, r in enumerate(wide[wide["pass_A"]].itertuples(index=False)):
        seed = (randbench.SEED + 7919 * (k + 1)) % (2 ** 31 - 1)
        rb = P2.benchmark_one(fr, r.kind, r.sessions, r.stop, r.target, r.be, r.unit, a.n_sets, seed)
        brows.append({"variant_id": r.variant_id, "unit": r.unit, "n_A": r.n_A, "mean_r_A": r.mean_r_A, "t_weekly_A": r.t_weekly_A, "n_B": r.n_B, "mean_r_B": r.mean_r_B, "t_weekly_B": r.t_weekly_B, "seed": seed,
                      **P2.percentile_row({"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}, rb)})
    bench = pd.DataFrame(brows)
    # ------------------------------------------------------------------ tables: part A first, then part B
    for part in ("A", "B"):
        table(pooled[part], "part%s_cells_pooled.csv.gz" % part)
        table(P2.by_year_table(fr, part), "part%s_by_year_side.csv.gz" % part)
        table(P2.diag_table(fr, part), "part%s_diagnostics_break_it.csv.gz" % part)
        print("part", part, "tables written", round(time.time() - t0, 1), flush=True)
    table(res_net, "results_net.csv.gz")
    table(res_zero, "results_zero_cost.csv.gz")
    table(wide, "definitions.csv.gz")
    table(P2.block_summary(wide), "block_summary.csv")
    table(P2.best_worst(wide), "best_worst_cells.csv")
    table(P2.best_followed(wide), "best_cell_A_followed_into_B.csv")
    table(P2.effects_table(wide), "effects_break_even_target_stop.csv")
    table(P2.marginals_table(wide), "marginals_by_factor_level.csv")
    table(P2.with_vs_against_cells(wide), "with_vs_against_per_cell.csv.gz")
    table(bench, "partA_passers_benchmark.csv")
    # context only (no passer exists to be judged): the same benchmark for the best part-A cell of each block (RT-11); it is not a survivor test and nothing is chosen with it
    bf_ = P2.best_followed(wide)
    xr = []
    for k, r in enumerate(bf_.itertuples(index=False)):
        c_ = wide[wide["variant_id"] == r.best_cell_A].iloc[0]
        seed = (randbench.SEED + 104729 * (k + 1)) % (2 ** 31 - 1)
        rb = P2.benchmark_one(fr, c_["kind"], c_["sessions"], c_["stop"], c_["target"], c_["be"], c_["unit"], a.n_sets, seed)
        xr.append({"variant_id": c_["variant_id"], "unit": c_["unit"], "n_A": c_["n_A"], "mean_r_A": c_["mean_r_A"], "t_weekly_A": c_["t_weekly_A"], "n_B": c_["n_B"], "mean_r_B": c_["mean_r_B"], "t_weekly_B": c_["t_weekly_B"], "seed": seed,
                   **P2.percentile_row({"mean_A": c_["mean_r_A"], "t_A": c_["t_weekly_A"], "mean_B": c_["mean_r_B"], "t_B": c_["t_weekly_B"]}, rb)})
    table(pd.DataFrame(xr), "context_benchmark_best_cell_A_per_block_not_a_test.csv")
    ea, es = stats.chance(n_def)
    cnt = [{"scope": "all %d counted definitions" % n_def, "tested": n_def, "passed_A": int(wide["pass_A"].sum()), "survivors": int(wide["survivor"].sum()), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es,
            "positive_net_A": int((wide["mean_r_A"] > 0).sum()), "positive_net_B": int((wide["mean_r_B"] > 0).sum()), "positive_net_A_and_B": int(((wide["mean_r_A"] > 0) & (wide["mean_r_B"] > 0)).sum()),
            "positive_zero_cost_A_and_B": int(((wide["mean_r_A_zero"] > 0) & (wide["mean_r_B_zero"] > 0)).sum()), "n_ge_200_A": int((wide["n_A"] >= 200).sum()), "t_ge_3_A": int((wide["t_weekly_A"] >= 3).sum()),
            "beats_random": int(bench["beats_random_partA"].sum()) if len(bench) else 0}]
    for key in ("unit", "kind", "sessions"):
        for v, g in wide.groupby(key):
            cnt.append({"scope": "%s=%s" % (key, v), "tested": len(g), "passed_A": int(g["pass_A"].sum()), "survivors": int(g["survivor"].sum()), "positive_net_A": int((g["mean_r_A"] > 0).sum()), "positive_net_B": int((g["mean_r_B"] > 0).sum()),
                        "positive_net_A_and_B": int(((g["mean_r_A"] > 0) & (g["mean_r_B"] > 0)).sum()), "positive_zero_cost_A_and_B": int(((g["mean_r_A_zero"] > 0) & (g["mean_r_B_zero"] > 0)).sum())})
    table(pd.DataFrame(cnt), "counts.csv")
    table(pd.DataFrame(inv), "sessions_by_symbol.csv")
    # ------------------------------------------------------------------ registry (672 rows)
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in wide.itertuples(index=False):
        g = P2.cell_trades(fr, r.kind, r.sessions, r.stop, r.target, r.be, r.unit)
        x = g["R_net"].to_numpy()
        w, l_ = x[x > 0], x[x < 0]
        pf = float(w.sum() / -l_.sum()) if len(l_) and l_.sum() != 0 else np.nan
        rr = float(w.mean() / -l_.mean()) if len(w) and len(l_) else np.nan
        txt = "S3at | %s | %s | %s | %s | %s | %s | %s | M1 bid bars, entry at the open of the bar at L-2 min in the direction DC (with) or opposite (against), exit XC unless stop / target / break-even | cost model cm-mt5-0.1 | readings_3at.txt" % (
            r.kind, r.sessions, r.stop, r.target, r.be, r.unit, CA.FAMILY)
        reg.append({"variant_id": r.variant_id, "run_id": run.run_id, "date": date, "phase": "3", "family": CA.FAMILY, "rules_hash": hashlib.sha256(txt.encode()).hexdigest(), "instrument_group": r.unit, "timeframe": "M1",
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": CS.COST_MODEL, "n_trades": len(g), "win_rate": f(float((x > 0).mean()) if len(x) else np.nan), "profit_factor": f(pf),
                    "reward_risk": f(rr), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    assert reg["variant_id"].is_unique and len(reg) == 672, len(reg)
    if not a.smoke:
        assert not REG_PATH.exists(), "%s exists already" % REG_PATH
        reg.to_csv(REG_PATH, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(REG_PATH))
    notes = {"wall_seconds": round(time.time() - t0, 1), "n_definitions_counted": int(n_def), "n_partA_passers": int(wide["pass_A"].sum()), "n_survivors": int(wide["survivor"].sum()), "n_sets": a.n_sets,
             "benchmark_seed_base": randbench.SEED, "smoke": a.smoke, **hashes}
    runlog.finish_run(run, outputs, "ok", notes=notes)
    shutil.rmtree(raw, ignore_errors=True)
    print("RESULT %s definitions=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, n_def, wide["pass_A"].sum(), wide["survivor"].sum(), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
