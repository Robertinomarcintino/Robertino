# -*- coding: utf-8 -*-
"""Appends the section "H1b and H2b" (programme v1.11) to findings.md from tables/b_*. Replaces an earlier copy of the section."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.p3_combos import make_findings as MF  # noqa: E402

T = HERE / "tables"
rd = lambda n: pd.read_csv(T / ("b_" + n), comment="#")          # noqa: E731
md = MF.md


def main():
    hdr = open(T / "b_h1_counts.csv").readline().lstrip("# ").strip()
    run_id = hdr.split()[1]
    wide, counts, surv, pb = rd("h1_definitions.csv.gz"), rd("h1_counts.csv"), rd("h1_survivors.csv"), rd("h1_partA_passers_benchmark.csv")
    reading, h2d, h2c, flow = rd("reading_agree_levels.csv.gz"), rd("h2_definitions.csv.gz"), rd("h2_counts.csv"), rd("h2_flow.csv")
    corr, dec, imp, fun, skipped = rd("h2_rank_corr.csv"), rd("h2_deciles.csv"), rd("h2_importance.csv"), rd("h1_funnel_by_setup.csv.gz"), rd("skipped_units.csv")
    L = []
    w = L.append
    w("## H1b and H2b (programme v1.11): agreement and context model without the standing orders\n")
    w("Run `%s` (tables `tables/b_*`, footer: %s). Base = S1-S13, I1-I8, I11, I12, I14-I16; I9, I10 and I13 are removed from the base signals and from the agree count. "
      "Everything else is as in H1 and H2 above. Rules C1b, C2b, C3b (C3 on the reduced base), C4b x filter none / trend x exit E1 / E3 = 16 per cell; K1b-K3b = 3 per cell. "
      "Both parts count toward N (%d + %d).\n" % (run_id, hdr, len(wide), len(h2d)))
    a = counts[counts["scope"] == "all"].iloc[0]
    h = h2c.iloc[0]
    w("### Counts\n")
    w("* **H1b: %d tested, %d passed part A, %d survivors** (chance: %.2f passers in A, %.4f survivors)." % (a["tested"], a["passed_A"], a["survivors"], a["expected_passed_A_by_chance"], a["expected_survivors_by_chance"]))
    w("* **H2b: %d tested, %d passed the last third of part A, %d survivors** (chance: %.2f and %.4f).\n" % (h["tested"], h["passed_last_third_A"], h["survivors"], h["expected_passed_last_third_A_by_chance"], h["expected_survivors_by_chance"]))
    w(md(counts[counts["scope"].isin(["all", "tf=H1", "tf=H4", "tf=D1"]) | counts["scope"].str.startswith("setup=")][["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"]]))
    w("### Pooled mean R of the 16 H1b definitions (trade-weighted over cells; net of costs)\n")
    w(md(MF.pooled_rule_table(wide)))
    w("### H1b survivors\n")
    w(md(surv[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]) if len(surv) else "No survivors.\n")
    if len(pb):
        w("### H1b part-A passers against the random benchmark\n")
        w(md(pb))
    else:
        w("No H1b definition passed part A, so the random benchmark did not run.\n")
    best = wide[wide["n_A"].fillna(0) >= np.where(wide["tf"] == "D1", 60, 200)].sort_values("t_weekly_A", ascending=False).head(10)
    w("### The ten highest part-A t-values among H1b definitions with enough trades (for the record, not selected)\n")
    w(md(best[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "pass_A", "pass_B"]]))
    w("### Reading table on the reduced base: mean R of all base signals by agree and by levels\n")
    w("Every reduced-base signal simulated alone, exit E1, parts A and B together; zero cost = spread 0 and commission 0 (second simulation in the same run). Descriptive, not counted.\n")
    for label, g in MF.reading_tables(reading).items():
        if label.startswith(("H4", "D1")) and False:
            continue
        w("#### %s\n" % label)
        for kind in ("agree", "levels"):
            w(md(MF.reading_wide(g, kind)))
    w("### Status counts by setup (reduced base, C1b, filter none, exit E1; all timeframes and cells)\n")
    f1 = fun[(fun["rule"] == "C1b") & (fun["filter"] == "none") & (fun["exit"] == "E1")]
    g = f1.groupby("setup", as_index=False)[[c for c in f1.columns if c.startswith("n_")]].sum()
    nc = [c for c in g.columns if c.startswith("n_")]
    g["share_taken"] = g["n_taken"] / g[nc].sum(axis=1)
    w(md(g[["setup"] + [c for c in nc if g[c].sum() > 0] + ["share_taken"]]))
    w("### H2b: fit, thresholds, rank correlation\n")
    w(md(flow))
    w(md(corr))
    w("### H2b: mean R by prediction decile in part B (frozen model; decile 10 = highest)\n")
    w(md(dec[dec["sample"] == "B"]))
    w("Last third of part A:\n")
    w(md(dec[dec["sample"] == "last third of A"]))
    w("### H2b: importance by permutation on the last third of part A\n")
    w(md(imp.sort_values(["tf", "importance_mse_increase"], ascending=[True, False])))
    w("### H2b: pooled results of the three rules (trade-weighted over cells; net)\n")
    rows = []
    for (tf, rule), d in h2d.groupby(["tf", "setup"], sort=True):
        nL, nB = d["n_L"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        mL, mB = d["mean_r_L"].fillna(0).to_numpy(), d["mean_r_B"].fillna(0).to_numpy()
        rows.append({"tf": tf, "rule": rule, "cells": len(d), "n_last_third_A": int(nL.sum()), "mean_R_last_third_A": (nL * mL).sum() / nL.sum() if nL.sum() else np.nan,
                     "n_B": int(nB.sum()), "mean_R_B": (nB * mB).sum() / nB.sum() if nB.sum() else np.nan, "passed_last_third_A": int(d["pass_L"].sum()),
                     "passed_B": int(d["pass_B"].sum()), "survivors": int(d["survivor"].sum())})
    w(md(pd.DataFrame(rows)))
    s2, p2 = h2d[h2d["survivor"]], h2d[h2d["pass_L"]]
    w("### H2b survivors\n")
    w(md(s2[["variant_id", "threshold", "n_L", "mean_r_L", "t_weekly_L", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]) if len(s2) else "No survivors.\n")
    w("### H2b definitions that passed the last third of part A\n")
    w(md(p2[["variant_id", "n_L", "mean_r_L", "t_weekly_L", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pass_B"]]) if len(p2) else "None.\n")
    w("### Decisions of H1b and H2b\n")
    w("1. Setup numbers are unchanged by the removal (S1-S13 = 1-13, I1-I16 = 14-29), so the setup feature means the same as in H2. The removal is made before anything else: the signal tables, the agree count, the "
      "one-position rule and the sample contain no I9, I10 or I13 row.\n"
      "2. Rule names carry a `b` (C1b, C2b, C3b, C4b, K1b, K2b, K3b); variant ids are e.g. `C1b-none-E1-H1-long:fx_cross`, so they cannot be confused with P3-0040. C3b = C3 (levels >= 2) on the reduced base.\n"
      "3. H2b is a separate model per timeframe fitted on the reduced sample; the two-thirds cut, the thresholds and the part-B guard use the reduced sample's own signal dates and predictions (table `b_h2_flow.csv`).\n"
      "4. All other decisions (5-15) of the P3-0040 section stand unchanged. The raw files of P3-0040 were not reused (agree, features and the one-position rule had to be recomputed on the reduced base); nothing of P3-0040 was changed or deleted.\n"
      "5. Registry: 448 + 84 rows appended to `reports/registry_stage3h.csv.gz`; one summary row `COMBOS-S3HB:%s` (n_trades = 532) appended to `reports/registry.csv` in one write at the end.\n" % run_id)
    w("%d skipped or dropped units (same list as P3-0040): `tables/b_skipped_units.csv`.\n" % len(skipped))
    text = (HERE / "findings.md").read_text()
    cut = text.find("## H1b and H2b (programme v1.11)")
    if cut >= 0:
        text = text[:cut].rstrip() + "\n"
    (HERE / "findings.md").write_text(text.rstrip() + "\n\n" + "\n".join(L))
    print("appended")


if __name__ == "__main__":
    main()
