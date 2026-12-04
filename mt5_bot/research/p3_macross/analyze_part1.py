# -*- coding: utf-8 -*-
"""Derived tables of s3ar part 1 from the tables of ONE logged run (no new simulation): fast x slow tables, long against short, by variation and exit, by year, holding time and nights,
financing, the best length set of part A followed into part B, always-long comparison, the count expected by chance.   python research/p3_macross/analyze_part1.py RUN_ID [--tables DIR]"""
import argparse
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import runlog  # noqa: E402
from research.p3_macross import ma  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

KIND = {s[0]: s[1] for s in ma.LENGTH_SETS}
LENS = {s[0]: s[2] for s in ma.LENGTH_SETS}


def rd(tabs: Path, run_id: str, name: str) -> pd.DataFrame:
    f = glob.glob(str(tabs / ("ma_%s_%s" % (run_id, name))))
    return pd.read_csv(f[0], comment="#") if f else pd.DataFrame()


def wmean(df, col, w="n"):
    x = df[[col, w]].dropna()
    return float((x[col] * x[w]).sum() / x[w].sum()) if len(x) and x[w].sum() > 0 else np.nan


def pooled(res: pd.DataFrame, keys: list) -> pd.DataFrame:
    """Trade-weighted mean R and trade count of A and B (both sides) over the definitions in each group."""
    out = []
    for part in ("A", "B"):
        r = res[(res["part"] == part) & (res["side"] == "both")]
        g = r.assign(sr=r["mean_r"].fillna(0) * r["n"]).groupby(keys, sort=False).agg(n=("n", "sum"), sr=("sr", "sum")).reset_index()
        g["mean_r"] = np.where(g["n"] > 0, g["sr"] / g["n"].where(g["n"] > 0, 1), np.nan)
        out.append(g[keys + ["n", "mean_r"]].rename(columns={"n": "n_" + part, "mean_r": "mean_r_" + part}))
    return out[0].merge(out[1], on=keys, how="outer")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("--tables", default=str(HERE / "tables"))
    a = ap.parse_args(argv)
    tabs = Path(a.tables)
    rid = a.run_id
    res, res0 = rd(tabs, rid, "results.csv.gz"), rd(tabs, rid, "results_zero_cost.csv.gz")
    wide = rd(tabs, rid, "definitions.csv.gz")
    with open(glob.glob(str(tabs / ("ma_%s_definitions.csv.gz" % rid)))[0], "rb") as f:
        import gzip
        footer = gzip.open(glob.glob(str(tabs / ("ma_%s_definitions.csv.gz" % rid)))[0], "rt").readline()[2:].strip()
    outputs = []

    def table(df, name):
        p = tabs / ("an_%s_%s" % (rid, name))
        R3.write_table(df, p, footer + " | derived from the tables of this run")
        outputs.append(str(p))
    ck = ["tf", "track", "group", "cell"]
    # ---- fast x slow: per cell and length set (12 definitions pooled), A and B, net and zero cost
    P = pooled(res, ck + ["setup"]).merge(pooled(res0, ck + ["setup"]), on=ck + ["setup"], suffixes=("", "_zero"))
    P["kind"] = P["setup"].map(KIND)
    P["fast"] = [LENS[s][0] if KIND[s] != "price" else "close" for s in P["setup"]]
    P["slow"] = [LENS[s][1] if KIND[s] == "pair" else LENS[s][0] if KIND[s] == "price" else LENS[s][1] for s in P["setup"]]
    P["third"] = [LENS[s][2] if KIND[s] == "triple" else np.nan for s in P["setup"]]
    table(P, "fast_slow_by_cell.csv")
    # per cell: best and worst sets by A (net), with B
    rows = []
    for cell, g in P.groupby(["tf", "cell"], sort=False):
        nmin = 60 if cell[0] == "D1" else 200
        e = g[g["n_A"] >= nmin]
        for tag, pick in (("best", e["mean_r_A"].idxmax() if len(e) else None), ("worst", e["mean_r_A"].idxmin() if len(e) else None)):
            if pick is None:
                continue
            x = g.loc[pick]
            rows.append({"tf": cell[0], "cell": cell[1], "which": tag, "setup": x["setup"], "n_A": x["n_A"], "mean_r_A": x["mean_r_A"], "mean_r_A_zero": x["mean_r_A_zero"], "n_B": x["n_B"], "mean_r_B": x["mean_r_B"],
                         "mean_r_B_zero": x["mean_r_B_zero"], "mean_all_sets_A": g["mean_r_A"].mean(), "mean_all_sets_B": g["mean_r_B"].mean(), "mean_all_sets_A_zero": g["mean_r_A_zero"].mean(),
                         "mean_all_sets_B_zero": g["mean_r_B_zero"].mean()})
    table(pd.DataFrame(rows), "fast_slow_best_worst_by_cell.csv")
    # ---- best length set of part A followed into part B (net and zero cost)
    fol = []
    for (tf, cell), g in P.groupby(["tf", "cell"], sort=False):
        nmin = 60 if tf == "D1" else 200
        for tag, a_col, b_col, na in (("net", "mean_r_A", "mean_r_B", "n_A"), ("zero", "mean_r_A_zero", "mean_r_B_zero", "n_A_zero")):
            gg = g.copy()
            if tag == "zero":
                gg["n_A_zero"] = gg["n_A_zero"]
            e = gg[gg[na] >= nmin]
            if not len(e):
                continue
            best = e.loc[e[a_col].idxmax()]
            rankB = int((gg[b_col] > best[b_col]).sum() + 1)
            fol.append({"tf": tf, "cell": cell, "cost": tag, "best_set_A": best["setup"], "best_A": best[a_col], "best_B": best[b_col], "rank_of_best_in_B": rankB, "n_sets": len(gg),
                        "all_sets_mean_A": gg[a_col].mean(), "all_sets_mean_B": gg[b_col].mean(), "best_minus_all_A": best[a_col] - gg[a_col].mean(), "best_minus_all_B": best[b_col] - gg[b_col].mean(),
                        "rank_corr_A_B": gg[[a_col, b_col]].corr(method="spearman").iloc[0, 1]})
    F = pd.DataFrame(fol)
    table(F, "best_length_set_followed_into_B.csv")
    # best definition of part A (216) followed into B
    d_rows = []
    for (tf, cell), g in wide.groupby(["tf", "cell"], sort=False):
        nmin = 60 if tf == "D1" else 200
        e = g[g["n_A"] >= nmin]
        if not len(e):
            continue
        b = e.loc[e["mean_r_A"].idxmax()]
        rankB = int((g["mean_r_B"] > b["mean_r_B"]).sum() + 1)
        d_rows.append({"tf": tf, "cell": cell, "best_definition_A": b["variant_id"], "n_A": b["n_A"], "mean_r_A": b["mean_r_A"], "t_weekly_A": b["t_weekly_A"], "mean_r_A_zero": b["mean_r_A_zero"], "n_B": b["n_B"],
                       "mean_r_B": b["mean_r_B"], "mean_r_B_zero": b["mean_r_B_zero"], "rank_of_it_in_B_of_216": rankB, "all_defs_mean_A": g["mean_r_A"].mean(), "all_defs_mean_B": g["mean_r_B"].mean(),
                       "rank_corr_A_B_over_defs": g[["mean_r_A", "mean_r_B"]].corr(method="spearman").iloc[0, 1]})
    table(pd.DataFrame(d_rows), "best_definition_followed_into_B.csv")
    # best set per (cell, variation, exit)
    fe = []
    for (tf, cell, v, e_), g in wide.groupby(["tf", "cell", "filter", "exit"], sort=False):
        nmin = 60 if tf == "D1" else 200
        e = g[g["n_A"] >= nmin]
        if not len(e):
            continue
        b = e.loc[e["mean_r_A"].idxmax()]
        fe.append({"tf": tf, "cell": cell, "variation": v, "exit": e_, "best_set_A": b["setup"], "mean_r_A": b["mean_r_A"], "mean_r_B": b["mean_r_B"], "all_sets_mean_A": g["mean_r_A"].mean(), "all_sets_mean_B": g["mean_r_B"].mean(),
                   "mean_r_A_zero": b["mean_r_A_zero"], "mean_r_B_zero": b["mean_r_B_zero"]})
    table(pd.DataFrame(fe), "best_set_per_variation_exit_followed_into_B.csv")
    # ---- by variation and by exit (per cell and pooled per tf)
    for nm, key in (("variation", "filter"), ("exit", "exit")):
        X = pooled(res, ck + [key]).merge(pooled(res0, ck + [key]), on=ck + [key], suffixes=("", "_zero"))
        table(X, "by_%s_by_cell.csv" % nm)
        Y = X.assign(sa=X["mean_r_A"].fillna(0) * X["n_A"], sb=X["mean_r_B"].fillna(0) * X["n_B"], sa0=X["mean_r_A_zero"].fillna(0) * X["n_A_zero"], sb0=X["mean_r_B_zero"].fillna(0) * X["n_B_zero"]).groupby(["tf", key]).agg(
            n_A=("n_A", "sum"), n_B=("n_B", "sum"), n_A_zero=("n_A_zero", "sum"), n_B_zero=("n_B_zero", "sum"), sa=("sa", "sum"), sb=("sb", "sum"), sa0=("sa0", "sum"), sb0=("sb0", "sum")).reset_index()
        for c_, s_, n_ in (("mean_r_A", "sa", "n_A"), ("mean_r_B", "sb", "n_B"), ("mean_r_A_zero", "sa0", "n_A_zero"), ("mean_r_B_zero", "sb0", "n_B_zero")):
            Y[c_] = Y[s_] / Y[n_]
        table(Y.drop(columns=["sa", "sb", "sa0", "sb0"]), "by_%s_by_tf.csv" % nm)
    # ---- long against short, per cell and exit
    ls = []
    for src, tag in ((res, "net"), (res0, "zero")):
        for part in ("A", "B"):
            r = src[(src["part"] == part) & (src["side"].isin(["long", "short"]))]
            g = r.assign(sr=r["mean_r"].fillna(0) * r["n"]).groupby(ck + ["exit", "side"], sort=False).agg(n=("n", "sum"), sr=("sr", "sum")).reset_index()
            g["mean_r"] = g["sr"] / g["n"].where(g["n"] > 0, np.nan)
            g["part"], g["cost"] = part, tag
            ls.append(g.drop(columns=["sr"]))
    table(pd.concat(ls, ignore_index=True), "long_short_by_cell_exit.csv")
    # ---- counts by chance and by group
    wide["pass_A_any"] = wide["pass_A"]
    cnt = []
    for key in (["tf"], ["tf", "group"], ["tf", "cell"], ["filter"], ["exit"], ["setup"], ["length_kind"]):
        for k, g in wide.groupby(key, sort=False):
            n = len(g)
            ea, es = stats.chance(n)
            cnt.append({"scope": "+".join(key), "value": str(k), "tested": n, "passed_A": int(g["pass_A"].sum()), "survivors": int(g["survivor"].sum()), "passed_A_d074": int(g["pass_A_d074"].sum()),
                        "survivors_d074": int(g["survivor_d074"].sum()), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es,
                        "positive_after_costs_A": int((g["mean_r_A"] > 0).sum()), "positive_after_costs_A_and_B": int(((g["mean_r_A"] > 0) & (g["mean_r_B"] > 0)).sum()),
                        "positive_zero_cost_A": int((g["mean_r_A_zero"] > 0).sum()), "positive_zero_cost_A_and_B": int(((g["mean_r_A_zero"] > 0) & (g["mean_r_B_zero"] > 0)).sum())})
    ea, es = stats.chance(len(wide))
    cnt.insert(0, {"scope": "all", "value": "all", "tested": len(wide), "passed_A": int(wide["pass_A"].sum()), "survivors": int(wide["survivor"].sum()), "passed_A_d074": int(wide["pass_A_d074"].sum()),
                   "survivors_d074": int(wide["survivor_d074"].sum()), "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es, "positive_after_costs_A": int((wide["mean_r_A"] > 0).sum()),
                   "positive_after_costs_A_and_B": int(((wide["mean_r_A"] > 0) & (wide["mean_r_B"] > 0)).sum()), "positive_zero_cost_A": int((wide["mean_r_A_zero"] > 0).sum()),
                   "positive_zero_cost_A_and_B": int(((wide["mean_r_A_zero"] > 0) & (wide["mean_r_B_zero"] > 0)).sum())})
    table(pd.DataFrame(cnt), "counts_by_scope.csv")
    # ---- top and bottom definitions (net, part A) with B and zero cost
    tp = []
    for (tf, cell), g in wide.groupby(["tf", "cell"], sort=False):
        nmin = 60 if tf == "D1" else 200
        e = g[g["n_A"] >= nmin].sort_values("mean_r_A", ascending=False)
        for tag, h in (("top5", e.head(5)), ("bottom3", e.tail(3))):
            for r in h.itertuples(index=False):
                tp.append({"tf": tf, "cell": cell, "which": tag, "variant_id": r.variant_id, "n_A": r.n_A, "mean_r_A": r.mean_r_A, "t_weekly_A": r.t_weekly_A, "share_inst_pos_A": r.share_inst_pos_A, "mean_r_A_zero": r.mean_r_A_zero,
                           "n_B": r.n_B, "mean_r_B": r.mean_r_B, "t_weekly_B": r.t_weekly_B, "mean_r_B_zero": r.mean_r_B_zero, "mean_r_long_A": r.mean_r_long_A, "mean_r_short_A": r.mean_r_short_A})
    table(pd.DataFrame(tp), "top_bottom_definitions_by_cell.csv")
    # ---- by year (pooled over all definitions of a cell, per exit)
    yr = rd(tabs, rid, "by_year.csv.gz")
    if len(yr):
        g = yr.groupby(["tf", "track", "group", "cell", "pass", "year", "side"], sort=False)[["n", "sum_r", "sum_r_fin_table", "sum_r_fin_pct"]].sum().reset_index()
        g["mean_r"] = g["sum_r"] / g["n"]
        g["mean_r_fin_table"] = g["sum_r_fin_table"] / g["n"]
        g["mean_r_fin_pct"] = g["sum_r_fin_pct"] / g["n"]
        table(g, "by_year_by_cell_side.csv")
        g2 = yr.groupby(["tf", "exit", "pass", "year"], sort=False)[["n", "sum_r"]].sum().reset_index()
        g2["mean_r"] = g2["sum_r"] / g2["n"]
        table(g2, "by_year_by_tf_exit.csv")
    # ---- holding time, nights, financing (ext rows: pooled over definitions per cell and exit)
    ext = rd(tabs, rid, "ext_financing_holding.csv.gz")
    if len(ext):
        rows = []
        for (tf, track, group, cell, exit_, part, side, sub), g in ext.groupby(["tf", "track", "group", "cell", "exit", "part", "side", "subset"], sort=False):
            if part == "all" or side != "both":
                continue
            n = g["n"].sum()
            if n == 0:
                continue
            rows.append({"tf": tf, "track": track, "group": group, "cell": cell, "exit": exit_, "part": part, "subset": sub, "n": int(n), "mean_r_nofin": wmean(g, "mean_r_nofin"),
                         "mean_r_fin_table": wmean(g.assign(w=g["n_fin_table_ok"]), "mean_r_fin_table", "w"), "mean_r_fin_pct": wmean(g.assign(w=g["n_fin_pct_ok"]), "mean_r_fin_pct", "w"),
                         "n_fin_table_ok": int(g["n_fin_table_ok"].sum()), "n_fin_pct_ok": int(g["n_fin_pct_ok"].sum()), "mean_fin_table_R": wmean(g.assign(w=g["n_fin_table_ok"]), "mean_fin_table_R", "w"),
                         "mean_fin_pct_R": wmean(g.assign(w=g["n_fin_pct_ok"]), "mean_fin_pct_R", "w"), "mean_nights": wmean(g, "mean_nights"), "mean_days_held": wmean(g, "mean_days_held"),
                         "mean_bars_held": wmean(g, "mean_bars_held"), "mean_cost_R": wmean(g, "mean_cost_R"), "share_held_overnight": wmean(g, "share_held_overnight"),
                         "share_stop": wmean(g, "share_stop"), "share_opposite_cross": wmean(g, "share_opposite_cross"), "share_time": wmean(g, "share_time"), "share_target": wmean(g, "share_target"),
                         "share_trail": wmean(g, "share_trail"), "share_entry_first_bar_after_break": wmean(g, "share_entry_first_bar_after_break") if "share_entry_first_bar_after_break" in g else np.nan})
        table(pd.DataFrame(rows), "holding_nights_financing_by_cell_exit.csv")
    # ---- always long (index cells)
    al = rd(tabs, rid, "always_long_index_cells.csv.gz")
    if len(al):
        m = wide[["variant_id", "tf", "cell", "setup", "filter", "exit", "n_long_A", "mean_r_long_A", "n_long_B", "mean_r_long_B", "mean_r_A", "mean_r_B", "pass_A"]].merge(al.drop(columns=["n_long_A", "n_long_B"]), on="variant_id", how="inner")
        m["long_beats_always_long_95_in_A"] = m["pct_mean_A"] >= 95
        m["long_beats_always_long_95_in_A_and_B"] = (m["pct_mean_A"] >= 95) & (m["pct_mean_B"] >= 95)
        table(m, "always_long_comparison_index_cells.csv")
        s = m.groupby(["tf", "cell"]).agg(n_defs=("variant_id", "size"), long_positive_A=("obs_long_mean_A", lambda x: int((x > 0).sum())), long_positive_A_and_B=("obs_long_mean_A", lambda x: 0),
                                         above_always_long_95_A=("long_beats_always_long_95_in_A", "sum"), above_always_long_95_A_and_B=("long_beats_always_long_95_in_A_and_B", "sum"),
                                         mean_pct_A=("pct_mean_A", "mean"), mean_pct_B=("pct_mean_B", "mean"), rand_mean_A=("rand_mean_mean_A", "mean"), obs_mean_A=("obs_long_mean_A", "mean"),
                                         rand_mean_B=("rand_mean_mean_B", "mean"), obs_mean_B=("obs_long_mean_B", "mean")).reset_index()
        s["long_positive_A_and_B"] = [int(((m["tf"] == r.tf) & (m["cell"] == r.cell) & (m["obs_long_mean_A"] > 0) & (m["obs_long_mean_B"] > 0)).sum()) for r in s.itertuples()]
        table(s, "always_long_comparison_summary.csv")
    # ---- passers: artefact checks (instrument concentration, years, break entries)
    det = rd(tabs, rid, "partA_passers_by_instrument.csv.gz")
    pb = rd(tabs, rid, "partA_passers_benchmark.csv")
    if len(det) and len(pb):
        rows = []
        for vid, g in det[(det["pass"] == "net")].groupby("variant_id"):
            gA = g[g["part"] == "A"].groupby("symbol")[["n", "sum_r"]].sum()
            gB = g[g["part"] == "B"].groupby("symbol")[["n", "sum_r"]].sum()
            tot = gA["sum_r"].sum()
            top = gA["sum_r"].idxmax() if len(gA) else ""
            rows.append({"variant_id": vid, "n_instruments_A": len(gA), "n_positive_instruments_A": int((gA["sum_r"] > 0).sum()), "top_instrument_A": top,
                         "top_instrument_share_of_sum_r_A": float(gA["sum_r"].max() / tot) if tot > 0 else np.nan, "sum_r_A_without_top_instrument": float(tot - gA["sum_r"].max()) if len(gA) else np.nan,
                         "n_A_without_top_instrument": int(gA["n"].sum() - gA.loc[top, "n"]) if len(gA) else 0, "n_instruments_B": len(gB), "n_positive_instruments_B": int((gB["sum_r"] > 0).sum())})
        table(pb.merge(pd.DataFrame(rows), on="variant_id", how="left"), "partA_passers_artefact_checks.csv")
    runlog_path = MT5 / "runs" / rid / "run.json"
    if runlog_path.exists():
        import json
        d = json.loads(runlog_path.read_text())
        if d.get("study") == "S3ar-part1" and Path(a.tables).resolve() == (HERE / "tables").resolve():       # only the real run of this study, never another run with a clashing smoke ID
            d["derived_tables"] = outputs
            runlog_path.write_text(json.dumps(d, indent=2, default=str))
    print("derived tables:", len(outputs))


if __name__ == "__main__":
    main()
