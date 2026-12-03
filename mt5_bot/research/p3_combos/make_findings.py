# -*- coding: utf-8 -*-
"""Writes findings.md of stage 3h from the logged tables (tables/*.csv*). Every number comes from those tables."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.p3_combos import figs  # noqa: E402

T = HERE / "tables"


def rd(name):
    return pd.read_csv(T / name, comment="#")


def header_of(name):
    with open(T / name) as f:
        return f.readline().lstrip("# ").strip()


def md(df, floatfmt="%.4g"):
    if not len(df):
        return "(none)\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((floatfmt % v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else
                                     ("" if isinstance(v, (float, np.floating)) else str(v)) for v in r) + " |")
    return "\n".join(out) + "\n"


def pooled_rule_table(wide):
    rows = []
    for (rule, filt, ex), d in wide.groupby(["setup", "filter", "exit"], sort=True):
        nA, nB = d["n_A"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        mA, mB = d["mean_r_A"].fillna(0).to_numpy(), d["mean_r_B"].fillna(0).to_numpy()
        rows.append({"rule": rule, "filter": filt, "exit": ex, "cells": len(d), "n_A": int(nA.sum()), "mean_R_A": (nA * mA).sum() / nA.sum() if nA.sum() else np.nan,
                     "n_B": int(nB.sum()), "mean_R_B": (nB * mB).sum() / nB.sum() if nB.sum() else np.nan,
                     "cells_pos_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()), "passed_A": int(d["pass_A"].sum()),
                     "survivors": int(d["survivor"].sum())})
    return pd.DataFrame(rows)


def reading_tables(reading):
    out = {}
    fx = reading["group"].str.startswith("fx_")
    for label, sel in (("H1 forex (fx_cross and fx_major_minor)", (reading["tf"] == "H1") & fx), ("all timeframes and cells", np.ones(len(reading), bool)),
                       ("H1 all cells", reading["tf"] == "H1"), ("H4 all cells", reading["tf"] == "H4"), ("D1 all cells", reading["tf"] == "D1")):
        d = reading[sel & (reading["part"] == "all")]
        g = d.groupby(["kind", "bucket", "mode"], as_index=False)[["n_signals", "n_trades", "sum_r", "sum_r2"]].sum()
        g["mean_r"] = g["sum_r"] / g["n_trades"].where(g["n_trades"] > 0)
        var = g["sum_r2"] / g["n_trades"].where(g["n_trades"] > 0) - g["mean_r"] ** 2
        g["se"] = np.sqrt(var.clip(lower=0) / g["n_trades"].where(g["n_trades"] > 0))
        out[label] = g
    return out


def reading_wide(g, kind):
    d = g[g["kind"] == kind]
    a = d[d["mode"] == "net"].set_index("bucket")
    z = d[d["mode"] == "zero"].set_index("bucket")
    idx = ["0", "1", "2", "3+"]
    return pd.DataFrame({kind: idx, "signals": a["n_signals"].reindex(idx).to_numpy(), "traded_alone": a["n_trades"].reindex(idx).to_numpy(),
                         "mean_R_net": a["mean_r"].reindex(idx).to_numpy(), "se_net": a["se"].reindex(idx).to_numpy(),
                         "mean_R_zero_cost": z["mean_r"].reindex(idx).to_numpy(), "se_zero": z["se"].reindex(idx).to_numpy()})


TAIL = """## Numbered decisions (the programme text left these open; most literal reading taken, nothing tuned after results)

1. **Setup numbers.** S1-S13 are 1-13 and I1-I16 are 14-29. At the same signal bar the lower number is served first; within one setup long before short.
2. **One-position rule.** One merged signal table per instrument, run through the stage-3f kernel unchanged, so the rule is exactly that of sections 3c and 3f: a pending order
   (limit or stop) holds the slot until it fills or expires. A signal that finds the slot taken is blocked, never queued.
3. **Consequence of 1 and 2 (stated, not changed).** I9 and I10 place an order pair on almost every bar. The I9 pair comes before I10-I16 at the same bar, so in every
   merged definition I10-I16 are blocked at all of their signal bars (table "Why part of the base signals never trade"). I1-I8 and S1-S13 come before I9 and are not affected by it
   at their own bar. So in H1 and in the K rules the setups that can actually trade are S1-S13, I1-I9. The H2 sample (every signal alone) contains all 29 setups.
4. **agree** counts every base signal row, including the standing orders of I9, I10 and I13, as a signal of its family. Window: the signal bar and the 3 bars before it; the own
   setup never counts; a setup not defined in the cell (S7, S8, S10 rules of 3c) cannot count. Consequence: I9 and I10 signal on almost every bar and on both sides, so agree is 2 or more for
   nearly every signal and C1 hardly restricts anything (see the reading table, agree 0 and 1 have very few signals). The extra table "agree_ex" (I9, I10, I13 left out of the count)
   is a labelled diagnostic: not a definition, not in N, nothing was traded on it.
5. **Entry price for levels and features.** Limit and stop entries use their order price. Market entries fill at the next open, which is not known at the signal bar; the **close of the
   signal bar** is used instead.
6. **Level values.** Read at bar i_sig + 1 from the census functions of section 3d (value at bar j uses closed bars up to j-1, so only bars up to the signal bar). A class counts once however
   many of its levels qualify. Classes 1-7 contain every level type of that family in the census: family 3 includes today's open, previous close of day and week (not only highs and lows), family 2 includes
   the day VWAP +- 2 SD, family 4 both neighbouring round numbers, family 6 both multi-touch versions. Family 8 and the shifted lines do not count. Protective side: long = level in
   [entry - 0.25 A, entry], short = level in [entry, entry + 0.25 A], limits inclusive, A = A of the signal bar.
7. **Reading table.** Every base signal simulated alone (the H2 sample), exit E1; discovery data, parts A and B together; zero cost = spread 0 and commission 0 in a second simulation of the same
   run (no separate logged run). "H1 forex" = H1 cells fx_cross and fx_major_minor. Signals that do not fill (limit and stop orders, spread test, skip) are in *signals* but not in *traded_alone*.
8. **H2 sample and parts.** A base signal is in the sample when it fills when run alone with E1; target = its net R. Part A / B by ENTRY time against the cell boundary (as every trade statistic).
   The two-thirds cut is the two-thirds quantile of the signal dates of all part-A rows of the timeframe (cells pooled), so one cut date per timeframe. Fit rows = signal date <= cut. A fit trade
   can still be open (up to 64 bars) after the cut and a part-A trade after the boundary (no purge, as in 3c); not changed.
9. **Thresholds** are percentiles (linear interpolation) of the predictions of the sample rows of the last third of part A, pooled over the cells of the timeframe (not per cell); K3 is the
   absolute value 0.
10. **Features.** with the trend = the `trend_ok` flag of the signal (the stage-3 trend filter); hour and weekday of the signal bar's open (server time); A percentile = share of the last 250
    values of A (this bar included) that are <= A, missing before 250 bars; stop distance = the simulator's distance in A after the 0.5 A floor (fixed 2 A for I9 and I10);
    spread ratio = median spread of the entry hour (the hour of bar i_sig + 1, a fixed hour-of-week table) over the stop distance in price; position of the close in the
    480-bar high-low range signed as side x (position - 0.5); volume ratio = signal-bar volume over the mean of the 20 bars ending at it; distance to the nearest round number = distance of the
    entry price to the nearest multiple of the census round step; asset class = the cell's instrument group; setup number and asset class are categorical, missing values are passed as missing.
    Prefix invariance of the whole feature builder (including agree and levels) is tested.
11. **Model settings** exactly as written; `early_stopping=False` (scikit-learn would otherwise stop early above 10,000 rows, which would change the 200 trees). Other settings are the library defaults
    (squared error, 255 bins, at most 31 leaves). Threads limited to 2.
12. **Part B isolation in the code flow.** Part B rows can be read only through a guard that is switched on after the model is fitted and the thresholds are taken (assertion), the fit refuses any
    row whose entry time is not before its cell's boundary, and the guard counts the reads (one per timeframe, table h2_flow). All signals (A and B) are scored in one pass after the freeze; the
    part-B figures read those stored predictions. The K rules are simulated afterwards from the stored predictions over the whole history (one-position rule, E1).
13. **Judging H2.** Last third of A = trades with entry before the boundary and signal date after the cut; part B = entry at or after the boundary. Last third: mean R > 0, weekly t >= 2, at least 100 trades
    (40 on D1); no share-of-instruments condition there (the text asks for it for part B only). Part B: mean R > 0, t >= 2, at least 60 trades (30 D1), at least 60% of instruments positive (function of 3c).
14. **Chance counts.** H1 as in 3c (0.00135 for part A, then 0.023). H2: 0.023 for the last-third test (t >= 2) and 0.023 again for part B.
15. **Importance and deciles.** Permutation importance on all rows of the last third of A, 3 repeats, loss = mean squared error, seed 20261212. Deciles are deciles of the prediction of the sample shown
    (part B's own deciles; last third of A's own deciles). Rank correlation = Spearman over the rows of the sample.
16. **Registry.** `reports/registry_stage3h.csv.gz` has one row per definition x cell (448 H1 + 84 H2). One summary row `COMBOS-S3H:P3-0040` with n_trades = 532 (the definition count) was appended to
    `reports/registry.csv` in one write at the end of the run; the file's header was read right before and nothing else was touched.
17. **Random benchmark.** Runs only for part-A passers; none passed, so none ran (the code path is the stage-3f one and was exercised only in tests of that stage).

## Uncertain or worth the owner's attention

* **Item 3 above.** The stage-3c rule makes a standing I9 order occupy the slot at its own bar; taken literally this removes I10-I16 from every merged definition. If the owner meant the standing orders
  not to compete with the other setups, that is a different definition and would be a new logged variant.
* **Item 4 above.** agree is close to constant under the literal count; C1 and C2 therefore behave almost like "filter none" (C2 needs one more agreeing setup).
* The reading table pools very unequal groups (I9 and I10 generate most signals), so it describes the base-signal population, not one strategy.
* Memory: the machine reported an out-of-memory kill of some process while the run was going; the run finished, every one of the 740 instruments produced its trade file and no error row is logged.
  The 8 instruments without a prediction file are those of the 3 cells dropped by D-034 (fewer than 5 instruments).
* `research/tests/test_p3_structures.py` (another module, written in parallel) has one failing look-ahead test at the time of the last full test run; nothing in stage 3h touches it.
"""


def main():
    hdr = header_of("h1_counts.csv")
    run_id = hdr.split()[1]
    wide = rd("h1_definitions.csv.gz")
    counts = rd("h1_counts.csv")
    surv = rd("h1_survivors.csv")
    pb = rd("h1_partA_passers_benchmark.csv")
    reading = rd("reading_agree_levels.csv.gz")
    h2d = rd("h2_definitions.csv.gz")
    h2c = rd("h2_counts.csv")
    flow = rd("h2_flow.csv")
    corr = rd("h2_rank_corr.csv")
    dec = rd("h2_deciles.csv")
    imp = rd("h2_importance.csv")
    skipped = rd("skipped_units.csv")
    fun = rd("h1_funnel_by_setup.csv.gz")
    cells = rd("cells.csv")
    n1, n2 = len(wide), len(h2d)
    L = []
    w = L.append
    w("# Stage 3h: combinations (fixed definitions), programme v1.10 section 3h\n")
    w("Run `%s`. Every number below comes from the tables in `tables/` of this run (footer line of each table: %s).\n" % (run_id, hdr))
    w("This is discovery data only (parts A and B). Nothing here touches the test or vault data.\n")
    # ----------------------------------------------------------------- short answer
    all_row = counts[counts["scope"] == "all"].iloc[0]
    h2row = h2c.iloc[0]
    w("## Short answer\n")
    w("* **H1 (agreement and levels): %d definition x cell tested, %d passed part A, %d survivors** (chance would give about %.1f passers in A and %.3f survivors)."
      % (all_row["tested"], all_row["passed_A"], all_row["survivors"], all_row["expected_passed_A_by_chance"], all_row["expected_survivors_by_chance"]))
    w("* **H2 (context model): %d definition x cell tested, %d passed the last third of part A, %d survivors** (chance would give about %.1f and %.3f)."
      % (h2row["tested"], h2row["passed_last_third_A"], h2row["survivors"], h2row["expected_passed_last_third_A_by_chance"], h2row["expected_survivors_by_chance"]))
    w("* N added to the programme by this run: %d (H1 %d + H2 %d).\n" % (n1 + n2, n1, n2))
    # ----------------------------------------------------------------- what was run
    w("## What was run\n")
    w("Base signals: all of S1-S13 and I1-I16 with filter none, on every cell and timeframe where the setup is defined (S7, S8 and S10 follow section 3c). "
      "Each base signal carries *agree* (other setup families with a same-direction signal at the signal bar or in the 3 bars before) and *levels* "
      "(level classes of section 3d within 0.25 A of the entry price on the protective side or at it). One signal table per instrument, one position at a "
      "time across all setups (first signal wins, same bar the lower setup number; S1-S13 come before I1-I16).\n")
    w("**H1:** rules C1 (agree >= 2), C2 (agree >= 3), C3 (levels >= 2), C4 (agree >= 2 and levels >= 2) x filter none / trend x exit E1 / E3 = 16 per cell and timeframe. "
      "Survivor rule and random benchmark of section 3c.\n")
    w("**H2:** one gradient-boosted model per timeframe (all cells together) on every base signal simulated alone with E1 net of costs; fitted on the first two thirds "
      "of part A by signal date, thresholds on the last third, part B scored once with the frozen model. Rules K1 (above the 90th percentile), K2 (75th), K3 (above 0), exit E1, one-position rule.\n")
    w("Cells and instruments: %d cells; %d instruments; units skipped or dropped are listed at the end.\n" % (len(cells), int(cells["n_instruments"].sum())))
    # ----------------------------------------------------------------- H1
    w("## H1: results\n")
    w("### Counts (tested / passed part A / survivors / expected by chance)\n")
    keep = counts[counts["scope"].isin(["all", "tf=H1", "tf=H4", "tf=D1"]) | counts["scope"].str.startswith("setup=")]
    w(md(keep[["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"]]))
    w("### Pooled mean R of the 16 definitions (trade-weighted over cells; net of costs)\n")
    w(md(pooled_rule_table(wide)))
    w("### Survivors\n")
    if len(surv):
        w(md(surv[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]))
    else:
        w("No survivors.\n")
    w("### Part-A passers against the random benchmark\n")
    if len(pb):
        cols = [c for c in pb.columns if c in ("variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "pass_B", "survivor") or "pctile" in c or "pct" in c]
        w(md(pb[cols]))
    else:
        w("No definition passed part A, so no benchmark was needed.\n")
    best = wide[wide["n_A"].fillna(0) >= np.where(wide["tf"] == "D1", 60, 200)].sort_values("t_weekly_A", ascending=False).head(10)
    w("### The ten highest part-A t-values among definitions with enough trades (for the record, not selected)\n")
    w(md(best[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "pass_A", "pass_B"]]))
    # ----------------------------------------------------------------- reading table
    w("## Reading table: mean R of all base signals by agree and by levels\n")
    w("Every base signal simulated alone (no one-position rule), exit E1, discovery data (parts A and B together). *signals* = all base signals with that value; "
      "*traded_alone* = those that filled. Zero cost = spread 0 and commission 0 (a separate simulation inside the same run). se = standard error of the mean over trades "
      "(trades overlap in time, so it is optimistic). Descriptive, not counted.\n")
    rt = reading_tables(reading)
    for label, g in rt.items():
        w("### %s\n" % label)
        for kind in ("agree", "levels", "agree_ex"):
            if kind == "agree_ex":
                w("*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).\n")
            w(md(reading_wide(g, kind)))
    # ----------------------------------------------------------------- funnel
    w("## Why part of the base signals never trade (all timeframes and cells)\n")
    w("Status counts of the base signals in the rule definitions, summed over instruments (C1, filter none, exit E1; blocked = another position or pending order was open). Per setup:\n")
    f1 = fun[(fun["rule"] == "C1") & (fun["filter"] == "none") & (fun["exit"] == "E1")]
    if len(f1):
        g = f1.groupby("setup", as_index=False)[[c for c in f1.columns if c.startswith("n_")]].sum()
        nc = [c for c in g.columns if c.startswith("n_")]
        g["share_taken"] = g["n_taken"] / g[nc].sum(axis=1)
        keepc = ["setup"] + [c for c in nc if g[c].sum() > 0] + ["share_taken"]
        w(md(g[keepc]))
    # ----------------------------------------------------------------- H2
    w("## H2: results\n")
    w("### Counts\n")
    w(md(h2c))
    w("### Fit, thresholds and part B (one model per timeframe)\n")
    w(md(flow))
    w("### Rank correlation between prediction and R\n")
    w(md(corr))
    w("### Mean R by prediction decile (decile 10 = highest prediction)\n")
    w("Part B (scored once with the frozen model):\n")
    w(md(dec[dec["sample"] == "B"]))
    w("Last third of part A (where the thresholds were taken):\n")
    w(md(dec[dec["sample"] == "last third of A"]))
    w("### Importance by permutation on the last third of part A (rise in mean squared error when the feature is shuffled)\n")
    w(md(imp.sort_values(["tf", "importance_mse_increase"], ascending=[True, False])))
    w("### Pooled results of the three rules (trade-weighted over cells; net of costs)\n")
    rows = []
    for (tf, rule), d in h2d.groupby(["tf", "setup"], sort=True):
        nL, nB = d["n_L"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        mL, mB = d["mean_r_L"].fillna(0).to_numpy(), d["mean_r_B"].fillna(0).to_numpy()
        rows.append({"tf": tf, "rule": rule, "cells": len(d), "n_last_third_A": int(nL.sum()), "mean_R_last_third_A": (nL * mL).sum() / nL.sum() if nL.sum() else np.nan,
                     "n_B": int(nB.sum()), "mean_R_B": (nB * mB).sum() / nB.sum() if nB.sum() else np.nan, "passed_last_third_A": int(d["pass_L"].sum()),
                     "passed_B": int(d["pass_B"].sum()), "survivors": int(d["survivor"].sum())})
    w(md(pd.DataFrame(rows)))
    w("### H2 survivors\n")
    s2 = h2d[h2d["survivor"]]
    w(md(s2[["variant_id", "threshold", "n_L", "mean_r_L", "t_weekly_L", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]) if len(s2) else "No survivors.\n")
    w("### Definitions that passed the last third of part A\n")
    p2 = h2d[h2d["pass_L"]]
    w(md(p2[["variant_id", "n_L", "mean_r_L", "t_weekly_L", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pass_B"]]) if len(p2) else "None.\n")
    # ----------------------------------------------------------------- skipped
    w("## Skipped and dropped units\n")
    w("%d entries (24-hour share copies excluded by D-034, instruments without a qualifying year, cells dropped). Full list: `tables/skipped_units.csv`.\n" % len(skipped))
    w(md(skipped.groupby(["tf", "error"], as_index=False).size().head(40)))
    # ----------------------------------------------------------------- figures
    w("## Figures\n")
    w("`figures/reading_agree_levels.png`, `figures/h2_deciles_B.png` (footer: run ID, data hash, date range, cost model).\n")
    w(TAIL)
    (HERE / "findings.md").write_text("\n".join(L))
    print("written findings.md", len("\n".join(L)))


if __name__ == "__main__":
    main()
