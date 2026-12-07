# -*- coding: utf-8 -*-
"""s3ba runner (addendum 20: entry at the settlement spike by the colour of its candle).
    python research/p3_settle/run_ba.py --part 1             part 1, the description (one logged run, not counted)
    python research/p3_settle/run_ba.py --part 2             part 2, 48 counted definitions + 48 mirrors (one logged run)
    python research/p3_settle/run_ba.py --rehearse DIR       counts and the comparison of the two builds only; writes ONLY under DIR; no run ID, no registry, no price result
Data: m1loader.load_m1_bars("Cocoa", period="discovery") through common_st.Sym. Readings: readings_3ba.txt."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.p3_settle import ba_lib as BL  # noqa: E402
from research.p3_settle import ba_part1 as BP1  # noqa: E402
from research.p3_settle import verify_independent_ba as VI  # noqa: E402

SCRIPT = "research/p3_settle/run_ba.py"
TABLES = HERE / "tables"
REG_PATH = MT5 / "reports" / "registry_stage3ba.csv.gz"
DATA_HASH_PREFIX = "ef36f95c383a8610"          # the discovery data hash of s3at / s3au (asserted in a real run)


# ------------------------------------------------------------------------------------------ frozen things, data
def assert_frozen_ba(real: bool) -> dict:
    """addendum 20 hash, M1 rules string, part boundary file; in a real run also the data hash (which the rehearsal does not need)."""
    from research.common import m1loader
    from research.p3_settle import common_st as CS
    a = BL.sha256_file(BL.ADDENDUM20)
    assert a == BL.ADDENDUM20_SHA, "addendum 20 hash %s" % a
    r = hashlib.sha256(m1loader.M1_RULES.encode()).hexdigest()
    assert r == CS.M1_RULES_SHA, "M1 rules changed: %s" % r
    b = pd.read_csv(CS.BOUNDARY_FILE, comment="#").set_index("cell")["boundary_epoch"]
    assert int(b["cocoa"]) == BL.BOUNDARY == CS.BOUNDARY, "boundary differs from s3ap / s3as"
    out = {"addendum20_sha256": a, "m1_rules_sha256": r, "boundary_epoch": BL.BOUNDARY, "readings_3ba_sha256": BL.sha256_file(BL.READINGS)}
    if real:
        dh = m1loader.m1_data_hash()
        assert dh.startswith(DATA_HASH_PREFIX), "data hash %s" % dh
        out["m1_data_hash"] = dh
    return out


def load_cocoa() -> BL.BaData:
    from research.p3_settle import common_st as CS
    sd = CS.Sym("Cocoa")
    return BL.from_sym(sd)


def prepare(d: BL.BaData):
    st = BL.build_session_table(d)
    sx = BL.build_structure(d)
    return st, sx


# ------------------------------------------------------------------------------------------ part 2 computation (no writing)
def _variants():
    out = []
    for df in BL.counted_definitions():
        out.append((BL.vid(df, False), df, False))
    for df in BL.counted_definitions():
        out.append((BL.vid(df, True), df, True))
    return out


def simulate_all(d, st, sx) -> dict:
    """{variant_id: (Defn, mirror flag, frame)}: colour trades (counted) and mirror trades (not counted), net pass with the zero-cost pass beside it; the colour frames carry the
    alternative-side columns for the random benchmark."""
    out = {}
    for df in BL.counted_definitions():
        col = BL.simulate_pair(d, st, sx, df, 1)
        mir = BL.simulate_pair(d, st, sx, df, -1)
        out[BL.vid(df, False)] = (df, False, BL.alt_columns(col, mir))
        out[BL.vid(df, True)] = (df, True, mir)
    return out


def results_long(allv: dict, col: str) -> pd.DataFrame:
    """stats.definition_rows (A / B / all x long / short / both) for every variant on the result column `col` (R or R_zero): n, mean R, weekly t, win rate, survivor-rule inputs."""
    from research.p3_setups.sim import stats
    rows = []
    for v, (df, mir, f) in allv.items():
        a = {"t_entry": f["entry_time"].to_numpy(np.int64), "t_exit": f["exit_bar_time"].to_numpy(np.int64), "r": f[col].to_numpy(float), "side": f["side"].to_numpy(),
             "inst": np.zeros(len(f), np.int64), "stop_a": np.full(len(f), BL.STOP_FRAC), "floor": np.zeros(len(f))}
        for rr in stats.definition_rows(a, BL.BOUNDARY):
            rows.append({"tf": "M1", "track": "m1", "group": "cocoa", "cell": "m1:cocoa", "setup": "G%d" % df.g, "filter": df.stop, "exit": "%s-%s-%s" % (df.x, df.z, df.h), "variant_id": v, **rr})
    return pd.DataFrame(rows)


PART_KEYS = ("win_rate_net", "mean_R_net", "median_R_net", "mean_R_zero", "mean_pct_net", "mean_pct_zero", "n_with_D", "mean_D_net", "mean_D_zero", "mean_nights", "nights_0", "nights_1", "nights_2",
             "nights_3", "nights_4plus", "largest_loss_R", "largest_loss_pct", "largest_loss_D", "mean_R_without_top5_wins", "mean_pct_without_top5_wins", "mean_D_without_top5_wins",
             "mean_spread_cost_R", "mean_commission_R", "mean_financing_R", "gap_mean_abs_open_P1_minus_close_P_R", "gap_median_abs_open_P1_minus_close_P_R",
             "gap_share_next_bar_later_than_1min") + tuple("exit_" + n for n in BL.REASON_NAMES)


def part_stats(f: pd.DataFrame) -> dict:
    """one part of one variant: trades, win rate, means after costs and at zero cost in R / percent / D, nights, largest loss, result without the 5 largest wins, exit reasons, entry-gap columns."""
    n = len(f)
    if n == 0:
        return {"n": 0, **{k: np.nan for k in PART_KEYS}}
    R, pc = f["R"].to_numpy(float), f["pct"].to_numpy(float)
    Dr = f["Dres"].to_numpy(float)

    def wo5(x):
        x = np.sort(x[np.isfinite(x)])
        return float(x[:-5].mean()) if len(x) > 5 else np.nan
    nights = f["nights"].to_numpy()
    out = {"n": n, "win_rate_net": float((R > 0).mean()), "mean_R_net": float(R.mean()), "median_R_net": float(np.median(R)), "mean_R_zero": float(f["R_zero"].mean()),
           "mean_pct_net": float(pc.mean()), "mean_pct_zero": float(f["pct_zero"].mean()), "n_with_D": int(np.isfinite(Dr).sum()),
           "mean_D_net": float(np.nanmean(Dr)) if np.isfinite(Dr).any() else np.nan, "mean_D_zero": float(np.nanmean(f["Dres_zero"].to_numpy(float))) if np.isfinite(Dr).any() else np.nan,
           "mean_nights": float(nights.mean()), "nights_0": int((nights == 0).sum()), "nights_1": int((nights == 1).sum()), "nights_2": int((nights == 2).sum()), "nights_3": int((nights == 3).sum()),
           "nights_4plus": int((nights >= 4).sum()), "largest_loss_R": float(R.min()), "largest_loss_pct": float(pc.min()), "largest_loss_D": float(np.nanmin(Dr)) if np.isfinite(Dr).any() else np.nan,
           "mean_R_without_top5_wins": wo5(R), "mean_pct_without_top5_wins": wo5(pc), "mean_D_without_top5_wins": wo5(Dr),
           "mean_spread_cost_R": float((f["spread_cost"] / f["one_R"]).mean()), "mean_commission_R": float((f["comm_cost"] / f["one_R"]).mean()), "mean_financing_R": float((f["fin_cost"] / f["one_R"]).mean()),
           "gap_mean_abs_open_P1_minus_close_P_R": float(f["gap_R"].mean()), "gap_median_abs_open_P1_minus_close_P_R": float(f["gap_R"].median()), "gap_share_next_bar_later_than_1min": float(f["gap_gt_1min"].mean())}
    for nm in BL.REASON_NAMES:
        out["exit_" + nm] = int((f["exit_reason"] == nm).sum())
    return out


def definitions_table(allv: dict, wide_net: pd.DataFrame, wide_zero: pd.DataFrame) -> pd.DataFrame:
    wn, wz = wide_net.set_index("variant_id"), wide_zero.set_index("variant_id")
    rows = []
    for v, (df, mir, f) in allv.items():
        r = {"variant_id": v, "counted": not mir, "mirror_not_counted": mir, "G": "G%d" % df.g, "stop": df.stop, "structure": df.x, "zone": df.z, "horizon": df.h}
        for part in ("A", "B"):
            for k, x in part_stats(f[f["part"] == part]).items():
                r["%s_%s" % (k, part)] = x
            r["t_weekly_net_%s" % part] = wn.loc[v, "t_weekly_%s" % part]
            r["t_weekly_zero_%s" % part] = wz.loc[v, "t_weekly_%s" % part]
        for c_ in ("pass_A", "pass_B", "survivor"):
            r[c_] = bool(wn.loc[v, c_]) if not mir else False
        rows.append(r)
    return pd.DataFrame(rows)


def by_year_table(allv: dict) -> pd.DataFrame:
    rows = []
    for v, (df, mir, f) in allv.items():
        for (part, year), g in f.groupby(["part", "year"]):
            Dr = g["Dres"].to_numpy(float)
            rows.append({"variant_id": v, "counted": not mir, "part": part, "year": int(year), "n": len(g), "mean_R_net": float(g["R"].mean()), "mean_R_zero": float(g["R_zero"].mean()),
                         "mean_pct_net": float(g["pct"].mean()), "mean_pct_zero": float(g["pct_zero"].mean()), "mean_D_net": float(np.nanmean(Dr)) if np.isfinite(Dr).any() else np.nan,
                         "win_rate_net": float((g["R"] > 0).mean())})
    return pd.DataFrame(rows).sort_values(["part", "variant_id", "year"], kind="stable").reset_index(drop=True)


def counts_table(dt: pd.DataFrame) -> pd.DataFrame:
    from research.p3_setups.sim import stats
    w = dt[dt["counted"]]
    ea, es = stats.chance(len(w))

    def line(scope, g):
        return {"scope": scope, "tested": len(g), "passed_A": int(g["pass_A"].sum()), "survivors": int(g["survivor"].sum()), "positive_after_costs_A": int((g["mean_R_net_A"] > 0).sum()),
                "positive_after_costs_B": int((g["mean_R_net_B"] > 0).sum()), "positive_after_costs_A_and_B": int(((g["mean_R_net_A"] > 0) & (g["mean_R_net_B"] > 0)).sum()),
                "positive_zero_cost_A": int((g["mean_R_zero_A"] > 0).sum()), "positive_zero_cost_B": int((g["mean_R_zero_B"] > 0).sum()),
                "positive_zero_cost_A_and_B": int(((g["mean_R_zero_A"] > 0) & (g["mean_R_zero_B"] > 0)).sum()), "n_ge_200_A": int((g["n_A"] >= 200).sum()),
                "t_ge_3_A": int((g["t_weekly_net_A"] >= 3).sum())}
    rows = [{**line("all %d counted definitions" % len(w), w), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es}]
    for key in ("G", "stop", "structure", "zone", "horizon"):
        for v, g in w.groupby(key):
            rows.append(line("%s=%s" % (key, v), g))
    return pd.DataFrame(rows)


def benchmark_table(allv: dict, dt: pd.DataFrame, n_sets: int) -> pd.DataFrame:
    """random benchmark for the counted definitions that pass part A (the s3au procedure; au_lib.percentile_row)."""
    from research.p3_settle import au_lib as AUL
    from research.p3_setups.sim import randbench
    w = dt[dt["counted"] & dt["pass_A"]]
    rows = []
    for k, r in enumerate(w.itertuples(index=False)):
        f = allv[r.variant_id][2]
        seed = (randbench.SEED + 7919 * (k + 1)) % (2 ** 31 - 1)
        rb = BL.benchmark_one(f, n_sets, seed, "R")
        obs = {"mean_A": r.mean_R_net_A, "t_A": r.t_weekly_net_A, "mean_B": r.mean_R_net_B, "t_B": r.t_weekly_net_B}
        rows.append({"variant_id": r.variant_id, "n_A": r.n_A, "mean_r_A": obs["mean_A"], "t_weekly_A": obs["t_A"], "mean_r_B": obs["mean_B"], "t_weekly_B": obs["t_B"], "seed": seed, **AUL.percentile_row(obs, rb)})
    if not rows:
        return pd.DataFrame({"note": ["no counted definition passed part A: no random benchmark needed"]})
    return pd.DataFrame(rows)


def compute_part2(d, st, sx, n_sets: int) -> dict:
    """everything of part 2 as DataFrames (nothing written, no run ID)."""
    from research.p3_setups.sim import stats
    allv = simulate_all(d, st, sx)
    res_net, res_zero = results_long(allv, "R"), results_long(allv, "R_zero")
    wn, wz = stats.wide_table(res_net), stats.wide_table(res_zero)
    dt = definitions_table(allv, wn, wz)
    return {"allv": allv, "res_net": res_net, "res_zero": res_zero, "wide_net": wn, "wide_zero": wz, "definitions": dt, "by_year": by_year_table(allv), "counts": counts_table(dt),
            "benchmark": benchmark_table(allv, dt, n_sets)}


def trades_all(allv: dict) -> pd.DataFrame:
    fr = []
    for v, (df, mir, f) in allv.items():
        g = f.drop(columns=[c for c in ("i",) if c in f.columns]).copy()
        g.insert(0, "counted", not mir)
        g.insert(0, "variant_id", v)
        fr.append(g)
    return pd.concat(fr, ignore_index=True)


def write_gz_csv(df: pd.DataFrame, path: Path, footer: str):
    with gzip.open(path, "wt", encoding="utf-8", newline="\n") as fh:
        fh.write("# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.10g"))


def summary_text(run_id, hashes, st, tabs: dict, footer: str) -> str:
    dt = tabs["definitions"]
    w = dt[dt["counted"]]
    cnt = tabs["counts"].iloc[0]
    L = ["s3ba part 2 summary   run %s   (facts only; every number is in the tables of this run)" % run_id,
         "data hash %s | addendum 20 sha256 %s" % (hashes["m1_data_hash"][:16], hashes["addendum20_sha256"][:16]),
         "sessions %d, >= 300 bars %d; spike sessions RV>=2: %d, RV>=4: %d" % (len(st), int((st["status"] != "short").sum()), int(st["g2"].sum()), int(st["g4"].sum())),
         "counted definitions %d (mirror rows %d, not counted)" % (len(w), int((~dt["counted"]).sum())),
         "pass part A %d | survivors %d | expected by chance: A %.2f, survivors %.3f" % (cnt["passed_A"], cnt["survivors"], cnt["expected_passed_A_by_chance"], cnt["expected_survivors_by_chance"]),
         "mean R after costs > 0: part A %d, part B %d, both %d | at zero cost: A %d, B %d, both %d" % (cnt["positive_after_costs_A"], cnt["positive_after_costs_B"], cnt["positive_after_costs_A_and_B"],
                                                                                             cnt["positive_zero_cost_A"], cnt["positive_zero_cost_B"], cnt["positive_zero_cost_A_and_B"]),
         "", "best and worst counted definitions by mean R after costs in part A (n_A >= 60), part B beside:"]
    s = w[w["n_A"] >= 60].sort_values("mean_R_net_A", ascending=False)
    for lab, sub in (("best", s.head(5)), ("worst", s.tail(5))):
        for r in sub.itertuples(index=False):
            L.append("  %-5s %-34s A: n %4d meanR %+.4f t %+.2f | B: n %4d meanR %+.4f t %+.2f | zero-cost meanR A %+.4f B %+.4f" % (
                lab, r.variant_id.replace("-M1-cocoa", ""), r.n_A, r.mean_R_net_A, r.t_weekly_net_A, r.n_B, r.mean_R_net_B, r.t_weekly_net_B, r.mean_R_zero_A, r.mean_R_zero_B))
    L += ["", footer]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------ real runs
def run_part1(a):
    from research.common import runlog
    from research.p3_setups import run_stage3 as R3
    t0 = time.time()
    hashes = assert_frozen_ba(True)
    dh = hashes["m1_data_hash"]
    d = load_cocoa()
    st, sx = prepare(d)
    TABLES.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3ba-part1"
    run["counted"] = False
    run.update(hashes)
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | 3ba part 1, not counted" % BL.cost_model_name()
    outputs = []
    try:
        tabs = BP1.part1_tables(d, st, sx)
        for part in ("A", "B"):                                    # part A first, then part B
            for name, df in tabs[part].items():
                p = TABLES / ("ba_%s_part%s_%s.csv" % (run.run_id, part, name))
                R3.write_table(df, p, footer)
                outputs.append(str(p))
            print("part", part, "written", round(time.time() - t0, 1), flush=True)
        runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "counted": False, **hashes})
    except BaseException:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise
    print("RESULT", run.run_id, "part 1 tables", len(outputs), "wall", round(time.time() - t0, 1))
    return run.run_id


def run_part2(a):
    from research.common import runlog
    from research.p3_setups import run_stage3 as R3
    t0 = time.time()
    hashes = assert_frozen_ba(True)
    dh = hashes["m1_data_hash"]
    d = load_cocoa()
    st, sx = prepare(d)
    TABLES.mkdir(parents=True, exist_ok=True)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export_m1")
    run["study"] = "S3ba"
    run["counted"] = True
    run.update(hashes)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    footer = runlog.figure_footer(run.run_id, dh, "2017-07-14 .. 2021-12-31 (discovery)") + " | M1 rules v1 | cost model %s | 3ba, 48 counted definitions" % BL.cost_model_name()
    outputs = []

    def table(df, name):
        p = TABLES / ("ba_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    try:
        tabs = compute_part2(d, st, sx, a.n_sets)
        print("simulated and tabulated", round(time.time() - t0, 1), flush=True)
        dt, allv = tabs["definitions"], tabs["allv"]
        p = TABLES / ("ba_%s_trades_all_definitions.csv.gz" % run.run_id)
        write_gz_csv(trades_all(allv), p, footer)
        outputs.append(str(p))
        table(dt, "definitions_parts_A_B.csv.gz")
        table(tabs["res_net"], "results_after_costs_weekly_t.csv.gz")
        table(tabs["res_zero"], "results_zero_cost_weekly_t.csv.gz")
        table(tabs["by_year"], "by_year.csv.gz")
        table(tabs["counts"], "counts.csv")
        table(tabs["benchmark"], "partA_passers_benchmark.csv")
        table(pd.DataFrame([BL.no_trade_counts(st, g, h) | {"G": "G%d" % g, "horizon": h} for g in BL.GS for h in BL.HS]), "sessions_and_no_trade_counts.csv")
        # registry: one row per counted definition, as run_au.py
        reg = []
        f6 = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
        for v, (df, mir, f) in allv.items():
            if mir:
                continue
            x = f["R"].to_numpy(float)
            w_, l_ = x[x > 0], x[x < 0]
            pf = float(w_.sum() / -l_.sum()) if len(l_) and l_.sum() != 0 else np.nan
            rr = float(w_.mean() / -l_.mean()) if len(w_) and len(l_) else np.nan
            txt = ("S3ba | %s | G%d | %s | %s | %s | %s | cocoa | M1 bid bars, entry at the close of the spike candle P in the direction of its colour, stop %s, structure exit %s, zone exit %s, horizon %s | "
                   "cost model cm-mt5-0.1 incl. financing (swap table) | readings_3ba.txt") % (BL.FAMILY, df.g, df.stop, df.x, df.z, df.h, df.stop, df.x, df.z, df.h)
            reg.append({"variant_id": v, "run_id": run.run_id, "date": date, "phase": "3", "family": BL.FAMILY, "rules_hash": hashlib.sha256(txt.encode()).hexdigest(), "instrument_group": "cocoa",
                        "timeframe": "M1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": BL.cost_model_name(), "n_trades": len(f),
                        "win_rate": f6(float((x > 0).mean()) if len(x) else np.nan), "profit_factor": f6(pf), "reward_risk": f6(rr), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                        "score": "", "passes_gates": ""})
        reg = pd.DataFrame(reg, columns=R3.REG_COLS)
        assert reg["variant_id"].is_unique and len(reg) == 48, len(reg)
        assert not REG_PATH.exists(), "%s exists already" % REG_PATH
        reg.to_csv(REG_PATH, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(REG_PATH))
        sm = summary_text(run.run_id, hashes, st, tabs, footer)
        p = TABLES / ("ba_%s_summary.txt" % run.run_id)
        p.write_text(sm, encoding="utf-8")
        outputs.append(str(p))
        w = dt[dt["counted"]]
        runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "n_definitions_counted": 48, "n_partA_passers": int(w["pass_A"].sum()), "n_survivors": int(w["survivor"].sum()),
                                                    "n_sets": a.n_sets, **hashes})
    except BaseException:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise
    print(sm)
    print("RESULT", run.run_id, "wall", round(time.time() - t0, 1))
    return run.run_id


# ------------------------------------------------------------------------------------------ rehearsal: counts and the comparison of the two builds only
def rehearse(out_dir, d: BL.BaData = None, check: bool = True) -> dict:
    """Writes ONLY under out_dir (rehearsal.txt). Allocates no run ID, registers nothing, prints no price, no R, no win rate: counts only. `d` = data container (default: real discovery cocoa)."""
    t0 = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if d is None:
        assert_frozen_ba(False)
        d = load_cocoa()
    st, sx = prepare(d)
    lines = []

    def say(s=""):
        lines.append(s)
        print(s, flush=True)
    valid = st[st["status"] != "short"]
    say("s3ba rehearsal (counts only; no run ID; nothing registered)")
    say("sessions %d | with >= 300 bars %d | shorter %d" % (len(st), len(valid), int((st["status"] == "short").sum())))
    say("sessions per window kind (valid sessions): early (window 18:44-18:54) %d, late (19:44-19:54) %d | all sessions: early %d, late %d" % (
        int((valid["kind"] == "early").sum()), int((valid["kind"] == "late").sum()), int((st["kind"] == "early").sum()), int((st["kind"] == "late").sum())))
    say("status of valid sessions: " + ", ".join("%s %d" % (k, v) for k, v in valid["status"].value_counts().sort_index().items()))
    pm = ((d.t[valid.loc[valid["p"] >= 0, "p"].to_numpy()] % 86400) // 60).astype(int)
    kinds = valid.loc[valid["p"] >= 0, "kind"].to_numpy()
    for k in ("early", "late"):
        vc = pd.Series(pm[kinds == k]).value_counts().sort_index()
        say("minute of P, %s window: " % k + ", ".join("%02d:%02d %d" % (m // 60, m % 60, c) for m, c in vc.items()))
    say("sessions with RV >= 2: %d | RV >= 4: %d" % (int(st["g2"].sum()), int(st["g4"].sum())))
    for g in BL.GS:
        m = st["g2"] if g == 2 else st["g4"]
        say("G%d: buy %d, sell %d" % (g, int((m & (st["colour"] > 0)).sum()), int((m & (st["colour"] < 0)).sum())))
    say("no-trade: no window bar %d, colour equal %d, RV undefined %d, RV below 2 %d" % (int((st["status"] == "no_window_bar").sum()), int((st["status"] == "no_colour").sum()),
                                                                                   int((st["status"] == "rv_undefined").sum()), int(((st["status"] == "ok") & ~st["g2"]).sum())))
    for g in BL.GS:
        for h in BL.HS:
            c = BL.no_trade_counts(st, g, h)
            say("G%d %s: signal sessions %d, no next session %d, no bar after P %d, trades %d" % (g, h, c["signal_sessions"], c["no_next_session"], c["no_bar_after_P"], c["trades"]))
    say("")
    say("trades and exit reasons per definition (net pass; colour rows, then mirror rows)")
    say("%-36s %6s %s" % ("variant", "trades", " ".join("%9s" % n for n in BL.REASON_NAMES)))
    plain = VI.Plain(d) if check else None
    cmp_rows = []
    total_cmp = total_diff = total_only = 0
    for v, df, mir in _variants():
        for cost in ("net", "zero"):
            f = BL.simulate(d, st, sx, df, -1 if mir else 1, None, cost)
            if cost == "net":
                say("%-36s %6d %s" % (v.replace("-M1-cocoa", ""), len(f), " ".join("%9d" % int((f["exit_reason"] == n).sum()) for n in BL.REASON_NAMES)))
            if check:
                plain_t = VI.trades(d, (df.g, df.stop, df.x, df.z, df.h), -1 if mir else 1, None, cost, plain)
                r = VI.compare_trades(f, plain_t)
                cmp_rows.append((v, cost, r))
                total_cmp += r["compared"]
                total_diff += r["differ"]
                total_only += r["only_in_ba_lib"] + r["only_in_independent"]
    if check:
        say("")
        say("comparison of ba_lib with verify_independent_ba (all fields, tolerance 1e-9): variants x passes %d, trades compared %d, rows that differ %d, sessions only in one build %d" % (
            len(cmp_rows), total_cmp, total_diff, total_only))
        for v, cost, r in cmp_rows:
            if r["differ"] or r["only_in_ba_lib"] or r["only_in_independent"]:
                say("  DIFFERENCE %s %s: %s" % (v, cost, r))
    say("wall seconds %.0f" % (time.time() - t0))
    (out_dir / "rehearsal.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"differ": total_diff, "compared": total_cmp, "only_in_one": total_only, "sessions": len(st), "lines": lines}


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--part", type=int, choices=(1, 2))
    g.add_argument("--rehearse", metavar="DIR")
    ap.add_argument("--n-sets", type=int, default=500)
    a = ap.parse_args(argv)
    if a.rehearse:
        return rehearse(a.rehearse)
    return run_part1(a) if a.part == 1 else run_part2(a)


if __name__ == "__main__":
    main()
