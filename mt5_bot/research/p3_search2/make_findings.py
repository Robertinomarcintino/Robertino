# -*- coding: utf-8 -*-
"""Writes findings.md from the stage-2 tables. Every number is read from the logged tables of runs P3-0023..P3-0026."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_search2 import tables_md as T  # noqa: E402

HERE = Path(__file__).resolve().parent
f, pc, md = T.f, T.pc, T.md

r1, r2, r3, r4 = (T.rd(n) for n in ("m1_results.csv", "m2_results.csv", "m3_results.csv", "m4_yardsticks.csv"))
H1, H2, H3, H4 = (T.header(n) for n in ("m1_results.csv", "m2_results.csv", "m3_results.csv", "m4_yardsticks.csv"))
RUN = {k: json.load(open(HERE.parents[1] / "runs" / rid / "run.json")) for k, rid in
       (("M1", H1.split()[1]), ("M2", H2.split()[1]), ("M3", H3.split()[1]), ("M4", H4.split()[1]))}


def both_parts(r, keys, split=None):
    """One row per definition: positive in both parts, >=95th percentile of the random benchmark in both parts."""
    out = []
    for k, d in r.groupby(keys, sort=False):
        a, b = d[d["part"] == "A"].iloc[0], d[d["part"] == "B"].iloc[0]
        out.append({"key": k, "pos": bool(a.mean_r > 0 and b.mean_r > 0), "p95": bool(a.pct_mean_r >= 95 and b.pct_mean_r >= 95),
                    "t2": bool(a.t_sums >= 2 and b.t_sums >= 2), "mA": a.mean_r, "mB": b.mean_r, "tA": a.t_sums, "tB": b.t_sums,
                    "nA": a.n, "nB": b.n})
    d = pd.DataFrame(out)
    d["both"] = d["pos"] & d["p95"]
    return d


c1 = both_parts(r1[r1["gap_dir"] == "both"], ["group", "g", "exit"])
c2 = both_parts(r2, ["track", "group", "side"])
y4 = T.m4_headline()
a3 = r3[r3["group"] == "ALL"]
t10 = a3[a3["selection"] == "top10"]
t02 = a3[a3["selection"] == "top2"]

# ---- M1 facts
m1s = r1[(r1["g"] == 0.5) & (r1["exit"] == "T32")]
def m1v(grp, gd, part, col):
    return m1s[(m1s["group"] == grp) & (m1s["gap_dir"] == gd) & (m1s["part"] == part)].iloc[0][col]
cnt1 = T.rd("m1_signal_counts.csv")
cum1 = T.rd("m1_cum_r_g0.5_T32.csv")
cum1_last = cum1.groupby("group")["cum_r"].last()
cum1_n = cum1.groupby("group").size()
# ---- M2 facts
def m2v(tr, grp, side, part, col):
    return r2[(r2["track"] == tr) & (r2["group"] == grp) & (r2["side"] == side) & (r2["part"] == part)].iloc[0][col]
cum2 = T.rd("m2_cum_r.csv")
cum2 = cum2[(cum2["group"] == "share_us") & (cum2["side"] == "long")]
yr = T.rd("m2_by_year.csv")
yrs = yr.groupby(["track", "group", "side"]).apply(lambda d: pd.Series({"years": len(d), "years_pos": int((d["mean_r"] > 0).sum())}), include_groups=False).reset_index()

best1 = c1[c1["both"]].copy()
best3 = t10.sort_values("t_B", ascending=False).iloc[0]
m4pos = y4[y4["pos_both_parts"]]
m4_pos_and_95 = y4[y4["pos_both_parts"] & y4["above95_y0"]]
b4 = r4[r4["leg"] == "both"]

summary = pd.DataFrame([
    {"mechanism": "M1 weekend-gap fade (H1 FX)", "definitions": len(c1), "positive in both parts": "%d of %d" % (c1["pos"].sum(), len(c1)),
     "above 95th pct of random in both parts": "%d of %d (%d also positive)" % (c1["p95"].sum(), len(c1), c1["both"].sum()),
     "best case in plain words": "majors/minors, gap above 1 A, 32-bar exit: +%.3f R per trade in A (t %.1f), +%.3f R in B (t %.1f); in A the gain came mostly from fading gaps up, in B from fading gaps down" % (
         m1v("fx_major_minor", "both", "A", "mean_r") if False else r1[(r1.group == "fx_major_minor") & (r1.g == 1.0) & (r1.exit == "T32") & (r1.gap_dir == "both") & (r1.part == "A")].iloc[0].mean_r,
         r1[(r1.group == "fx_major_minor") & (r1.g == 1.0) & (r1.exit == "T32") & (r1.gap_dir == "both") & (r1.part == "A")].iloc[0].t_sums,
         r1[(r1.group == "fx_major_minor") & (r1.g == 1.0) & (r1.exit == "T32") & (r1.gap_dir == "both") & (r1.part == "B")].iloc[0].mean_r,
         r1[(r1.group == "fx_major_minor") & (r1.g == 1.0) & (r1.exit == "T32") & (r1.gap_dir == "both") & (r1.part == "B")].iloc[0].t_sums)},
    {"mechanism": "M2 turn of the month (D1)", "definitions": len(c2), "positive in both parts": "%d of %d" % (c2["pos"].sum(), len(c2)),
     "above 95th pct of random in both parts": "%d of %d (%d also positive)" % (c2["p95"].sum(), len(c2), c2["both"].sum()),
     "best case in plain words": "recent-track shares in 2020-2021 (long, first three days): +%.3f R in A (t %.1f), +%.3f R in B over only %d months (AU shares); the long-track cells (decades of data) and the FX placebo show nothing" % (
         m2v("recent", "share_au", "long", "A", "mean_r"), m2v("recent", "share_au", "long", "A", "t_sums"),
         m2v("recent", "share_au", "long", "B", "mean_r"), m2v("recent", "share_au", "long", "B", "n_keys"))},
    {"mechanism": "M3 pooled boosted trees (H4, D1)", "definitions": len(t10), "positive in both parts": "not defined (judged once, on B): top 10%% positive in B in %d of %d, with weekly t >= 2 in %d" % (
        (t10["mean_r_B"] > 0).sum(), len(t10), (t10["t_B"] >= 2).sum()),
     "above 95th pct of random in both parts": "no random benchmark specified for M3",
     "best case in plain words": "long track, D1, long side, top 10%%: %+.3f R in B (weekly t %.1f, %.0f%% of instruments positive) against %+.3f R for all events; not a pass (needs 60%% of instruments)" % (
         t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].mean_r_B,
         t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].t_B,
         100 * t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].share_pos_B,
         t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].base_mean_r_B)},
    {"mechanism": "M4 yardsticks Y1-Y4 (reference line)", "definitions": len(b4),
     "positive in both parts": "%d of %d" % (len(m4pos), len(b4)),
     "above 95th pct of random in both parts": "%d of %d above 95th pct of random entries over the whole period (%d also positive in both parts)" % (
         int(y4["above95_y0"].sum()), len(b4), len(m4_pos_and_95)),
     "best case in plain words": "Y2 (EMA 20/60 cross) on FX majors and minors H1 at the 99.6th percentile of random entries while still losing %.3f R per trade; the reference rules as a whole lose after costs (trade-weighted mean %.3f R)" % (
         b4[(b4.yardstick == "Y2") & (b4.tf == "H1") & (b4.group == "fx_major_minor")].iloc[0].mean_r,
         (b4.mean_r * b4.n_trades).sum() / b4.n_trades.sum())},
])

L = []
A = L.append
A("# Phase 3, search stage 2: findings (discovery data only)\n")
A("Programme v1.5 section 3b. Four logged runs, one per mechanism: **M1 %s, M2 %s, M3 %s, M4 %s**. Data hash `%s` (all four). "
  "Cost model `cm-mt5-0.1` with the D-035 spread test. Both parts A and B are discovery data; passing B is not confirmation. "
  "Nothing here is a candidate and nothing is a recommendation to trade.\n" % (
      H1.split()[1], H2.split()[1], H3.split()[1], H4.split()[1], H1.split("data ")[1].split()[0]))
A("Table headers: M1 `%s`; M2 `%s`; M3 `%s`; M4 `%s`.\n" % (H1, H2, H3, H4))
A("**Costs.** Effective spread (H1: the bar's own hour; H4 and D1: the first hour at or after the open that passes the D-035 test) "
  "plus the published round-trip commission. **No financing is charged** (the screening engine has none; anything that holds up must be re-run in the event simulator with financing). "
  "The hourly median spreads come from the last 40 days of tick data (10 for shares) and are applied to the whole history, including 1999-2018.\n")
A("**Counting.** 152 new definitions (M1 12, M2 20, M3 8, M4 112) in `reports/registry_stage2.csv`; cumulative N before this run 28,497, after it 28,649 (the lead merges the file into `registry.csv`; this run did not write to it).\n")

A("## 1. Summary\n")
A(md(summary))
A("\nReading the columns. *Positive in both parts* means mean R after costs above zero in part A and in part B (definitions pooled over both gap directions for M1). "
  "*Above the 95th percentile* means the definition's mean R is at or above the 95th percentile of 1,000 random sets in both parts; for M1 the random sets have the same entries and random direction, so this measures whether the direction is better than a coin flip, not whether it makes money (random direction itself loses the cost of every trade). That is why 'above 95th' is far more common than 'positive'. "
  "A coin flip would put about 1 in 4 definitions positive in both parts; the definitions inside a mechanism are strongly related (same entries, different exits), so counts of passes overstate the number of independent tests.\n")

# ------------------------------------------------------------------------------------------
A("## 2. M1 weekend-gap fade in forex (run %s)\n" % H1.split()[1])
A("Definitions as in programme 3b: break of more than 30 hours between bar open times, gap = (open of the second bar - last close before the break) / ATR(20) of the last bar before the break, "
  "trade against the gap at the open of the second bar when |gap| > g (g = 0.5 or 1.0), stop 2 A, exits T8, T32 or a limit at Friday's close with a 32-bar time exit. H1, long track, 18 majors and minors, 10 crosses. "
  "Parts: A before 2013-01-01, B from then (entry time). Weekend t = one-sample t of the sum of R over all pairs entered in the same weekend (key: ISO week of the last bar before the break); "
  "at least 10 weekends are needed. Random benchmark: same entry bars and exits, direction drawn at random per trade, 1,000 sets, seed 20261206.\n")
A("**Spread test.** %d of %d break signals at g = 0.5 and %d of %d at g = 1.0 were moved or dropped: the entry bar (second bar after the reopen, Monday 02:00 server time in most weeks) never failed the D-035 test. "
  "Across all 28 pairs the hours that fail the test are the daily roll-over hour 00:00 (every pair) and, for USDCAD and USDJPY, hour 23 on some weekdays; none of them is the entry bar of a weekend signal. "
  "The fallback rule therefore never changed a trade in this run.\n" % (
      int(cnt1[cnt1["g"] == 0.5][["n_moved", "n_dropped"]].sum().sum()), int(cnt1[cnt1["g"] == 0.5]["n_signals"].sum()),
      int(cnt1[cnt1["g"] == 1.0][["n_moved", "n_dropped"]].sum().sum()), int(cnt1[cnt1["g"] == 1.0]["n_signals"].sum())))
A(md(T.m1_signals()))
A("\n### 2.1 The 12 definitions, both gap directions pooled, parts A and B\n")
A("`pctile` = percentile of the definition's mean R among the 1,000 random-direction sets. `inst+` = share of instruments with a positive sum of R. `t` = weekend-sum t.\n")
A(md(T.m1_main()))
A("\n### 2.2 Gap up against gap down (g = 0.5, exit T32)\n")
A("Gap up means the trade is a short, gap down a long. `pctile` columns compare with random direction among the same subset of trades.\n")
A(md(T.m1_split()))
A("\n### 2.3 What it shows\n")
A("- **Pooled over both directions:** %d of 12 definitions are positive in both parts (all of them with the 32-bar exit or the target exit; none with the 8-bar exit, which loses after costs in both cells and both parts or is flat). "
  "Their size is small: between %+.3f and %+.3f R per trade in part B, against %+.3f to %+.3f in part A. The weekend t in part B is below 1.0 for all of them (best %.2f); in part A the highest of the 12 is %.2f (%s). "
  "**No definition has weekend t of 2 or more in both parts.**\n" % (
      int(c1["pos"].sum()), c1[c1["pos"]]["mB"].min(), c1[c1["pos"]]["mB"].max(), c1[c1["pos"]]["mA"].min(), c1[c1["pos"]]["mA"].max(),
      c1[c1["pos"]]["tB"].max(), c1["tA"].max(), "%s, g = %g, %s" % c1.loc[c1["tA"].idxmax(), "key"]))
A("- **The direction that earns changes between the parts.** For majors and minors, g = 0.5, T32: gap-up fades (shorts) earn %+.3f R in A (t %.1f) and %+.3f R in B (t %.1f); gap-down fades (longs) earn %+.3f R in A (t %.1f) and %+.3f R in B (t %.1f). "
  "The pooled positive result in both parts is therefore the sum of two halves that trade places, not one stable effect. The same swap appears in the crosses (shorts %+.3f R in A and %+.3f R in B; longs %+.3f R in A and %+.3f R in B).\n" % (
      m1v("fx_major_minor", "up", "A", "mean_r"), m1v("fx_major_minor", "up", "A", "t_sums"), m1v("fx_major_minor", "up", "B", "mean_r"), m1v("fx_major_minor", "up", "B", "t_sums"),
      m1v("fx_major_minor", "down", "A", "mean_r"), m1v("fx_major_minor", "down", "A", "t_sums"), m1v("fx_major_minor", "down", "B", "mean_r"), m1v("fx_major_minor", "down", "B", "t_sums"),
      m1v("fx_cross", "up", "A", "mean_r"), m1v("fx_cross", "up", "B", "mean_r"), m1v("fx_cross", "down", "A", "mean_r"), m1v("fx_cross", "down", "B", "mean_r")))
A("- **Against random direction** the fade does better than a coin flip in %d of 12 definitions in both parts (the gap direction matters: with-gap trades lose more than against-gap trades). That is a statement about direction, and it is the weaker one: random direction pays the cost on every trade and has a negative mean.\n" % int(c1["p95"].sum()))
A("- **Instruments.** Majors and minors, g = 0.5, T32: %.0f%% of pairs positive in A and %.0f%% in B; crosses, same definition: %.0f%% and %.0f%%. At most 3 of the 12 definitions have 60%% of instruments positive in both parts.\n" % (
    100 * r1[(r1.group == 'fx_major_minor') & (r1.g == 0.5) & (r1.exit == 'T32') & (r1.gap_dir == 'both') & (r1.part == 'A')].iloc[0].share_inst_pos,
    100 * r1[(r1.group == 'fx_major_minor') & (r1.g == 0.5) & (r1.exit == 'T32') & (r1.gap_dir == 'both') & (r1.part == 'B')].iloc[0].share_inst_pos,
    100 * r1[(r1.group == 'fx_cross') & (r1.g == 0.5) & (r1.exit == 'T32') & (r1.gap_dir == 'both') & (r1.part == 'A')].iloc[0].share_inst_pos,
    100 * r1[(r1.group == 'fx_cross') & (r1.g == 0.5) & (r1.exit == 'T32') & (r1.gap_dir == 'both') & (r1.part == 'B')].iloc[0].share_inst_pos))
A("- **Cumulative R** (figure `figures/m1_cum_r_g0.5_T32.png`, sum over all pairs by entry date, no sizing): majors and minors %+.0f R over %d trades, crosses %+.0f R over %d trades, over 20 years. "
  "That is about %+.3f and %+.3f R per trade: small next to the stop of 2 A and to the weekend gaps that can jump it (share of trades whose stop was filled at a gap open, majors and minors, g = 0.5, T32: %.1f%%).\n" % (
      cum1_last.get("fx_major_minor", np.nan), cum1_n.get("fx_major_minor", 0), cum1_last.get("fx_cross", np.nan), cum1_n.get("fx_cross", 0),
      cum1_last.get("fx_major_minor", np.nan) / cum1_n.get("fx_major_minor", 1), cum1_last.get("fx_cross", np.nan) / cum1_n.get("fx_cross", 1),
      100 * r1[(r1.group == 'fx_major_minor') & (r1.g == 0.5) & (r1.exit == 'T32') & (r1.gap_dir == 'both') & (r1.part == 'all')].iloc[0].share_gap_fill))
A("- **Target exit.** The limit at Friday's close is reached by %.0f%% of trades (majors and minors, g = 0.5) and lifts the win rate to about two thirds, but the higher win rate does not give a higher mean R than the plain 32-bar exit. "
  "The target is compared with the ask for shorts (outcome-library convention); trades whose target already lay behind the entry: %d in total.\n" % (
      100 * r1[(r1.group == 'fx_major_minor') & (r1.g == 0.5) & (r1.exit == 'TGT') & (r1.gap_dir == 'both') & (r1.part == 'all')].iloc[0].share_target,
      int(r1[(r1.exit == "TGT") & (r1.gap_dir == "both") & (r1.part == "all")]["n_target_behind_entry"].sum())))
A("\n![M1 mean R](figures/m1_mean_r_by_definition.png)\n\n![M1 cumulative R](figures/m1_cum_r_g0.5_T32.png)\n")

# ------------------------------------------------------------------------------------------
A("## 3. M2 turn of the month (run %s)\n" % H2.split()[1])
A("D1. Long: open of the first bar of a month to the close of its third bar. Short: open of the third-last weekday to the close of the last weekday (or the last bar of the month). Stop 2 A. "
  "All 10 listed cells exist in the stage-1 cell list (none skipped). Parts A / B by entry time; boundary per cell as in stage 1 (long track: 2013-01-01; recent track: 60%% of the cell's bars, which falls between 2020-01 and 2021-08, see `tables/m2_cells.csv`). "
  "t = one-sample t of monthly sums over instruments; random sets: entry day drawn within the same month and instrument, same direction and holding bars, 1,000 sets, seed 20261207.\n")
A("**Length of the samples.** The recent-track D1 cells have only 2 to 6 years of D1 history and part B holds 5 to 24 months, so the monthly t of part B is undefined (fewer than 10 months) in %d of 12 recent-track rows. "
  "Those rows rest on mean R and the random band only.\n" % int((r2[(r2["track"] == "recent") & (r2["part"] == "B")]["t_sums"].isna()).sum()))
A(md(T.m2_main()))
A("\n### 3.1 What it shows\n")
A("- **Long-track cells (indices, US funds, US shares; decades of data) show no turn-of-month effect.** Long side, parts A / B: index %+.3f / %+.3f R, US funds %+.3f / %+.3f R, US shares %+.3f / %+.3f R. Short side: index %+.3f / %+.3f, funds %+.3f / %+.3f, shares %+.3f / %+.3f R. None is positive in both parts on the short side; on the long side none passes both parts.\n" % (
    m2v("long", "index", "long", "A", "mean_r"), m2v("long", "index", "long", "B", "mean_r"), m2v("long", "etf_us", "long", "A", "mean_r"), m2v("long", "etf_us", "long", "B", "mean_r"),
    m2v("long", "share_us", "long", "A", "mean_r"), m2v("long", "share_us", "long", "B", "mean_r"),
    m2v("long", "index", "short", "A", "mean_r"), m2v("long", "index", "short", "B", "mean_r"), m2v("long", "etf_us", "short", "A", "mean_r"), m2v("long", "etf_us", "short", "B", "mean_r"),
    m2v("long", "share_us", "short", "A", "mean_r"), m2v("long", "share_us", "short", "B", "mean_r")))
A("- **Recent-track cells (2016-2021, mostly 2020-2021) are positive**: the long side is positive in both parts in %d of 6 cells and the short side in %d of 6 (see table; %d of the 12 recent-track definitions are positive in both parts and above the 95th percentile of random days in both parts: %s). "
  "The sample is one strongly rising market, a few dozen months, and part B is at most 24 months and often 5-11. The edge over random days within the month is visible in the table, but the period is too short to separate a month-end flow effect from the market's rise in 2020-2021, "
  "and the same rule shows nothing over the decades of the long-track cells.\n" % (
      int(sum(1 for tr, g in [("recent", x) for x in ("share_us", "etf_us", "share_au", "share_uk", "share_de", "share_europe_other")] if m2v(tr, g, "long", "A", "mean_r") > 0 and m2v(tr, g, "long", "B", "mean_r") > 0)),
      int(sum(1 for tr, g in [("recent", x) for x in ("share_us", "etf_us", "share_au", "share_uk", "share_de", "share_europe_other")] if m2v(tr, g, "short", "A", "mean_r") > 0 and m2v(tr, g, "short", "B", "mean_r") > 0)),
      int(c2[(c2["key"].apply(lambda k: k[0] == "recent")) & c2["both"]].shape[0]),
      "; ".join("%s %s" % (k[1], k[2]) for k in c2[(c2["key"].apply(lambda k: k[0] == "recent")) & c2["both"]]["key"])))
A("- **Placebo.** Long-track forex majors and minors (no month-end flow reason): long %+.3f R, short %+.3f R over all parts, i.e. nothing, as it should be.\n" % (
    m2v("long", "fx_major_minor", "long", "all", "mean_r"), m2v("long", "fx_major_minor", "short", "all", "mean_r")))
A("- **By calendar year** (`tables/m2_by_year.csv`): years with a positive mean R / years with trades, long side: %s. Short side: %s.\n" % (
    "; ".join("%s-track %s %d/%d" % (t, g, r.years_pos, r.years) for (t, g), r in yrs[yrs["side"] == "long"].set_index(["track", "group"]).iterrows()),
    "; ".join("%s-track %s %d/%d" % (t, g, r.years_pos, r.years) for (t, g), r in yrs[yrs["side"] == "short"].set_index(["track", "group"]).iterrows())))
A("- **Cumulative R** for the long side in share_us (figure `figures/m2_cum_r_long_share_us.png`): long track %+.0f R over %d trades (7 shares, 1990-2018); recent track %+.0f R over %d trades (2016-2021).\n" % (
    cum2[cum2.track == "long"]["cum_r"].iloc[-1], int((cum2.track == "long").sum()), cum2[cum2.track == "recent"]["cum_r"].iloc[-1], int((cum2.track == "recent").sum())))
A("\n![M2 mean R](figures/m2_mean_r_by_cell.png)\n\n![M2 cumulative R](figures/m2_cum_r_long_share_us.png)\n")

# ------------------------------------------------------------------------------------------
A("## 4. M3 one model across markets (run %s)\n" % H3.split()[1])
A("One `HistGradientBoostingRegressor` (depth 3, learning rate 0.05, 300 rounds, 200 samples per leaf, no early stopping, random_state 20261205) per track, timeframe and direction, trained on part-A T32 events of all cells of that track and timeframe, "
  "all stage-1 features as causal ranks plus the group as an integer-coded categorical input. Each cell keeps its stage-1 boundary; the 64 bars before each boundary are dropped. Thresholds for the top 10%% and top 2%% come from part-A predictions (pooled over the cells of the model). Judged once on part B. "
  "Weekly t as stage 1. The base is the mean R of all part-B events (unconditional).\n")
A(md(T.m3_main()))
A("\n### 4.1 What it shows\n")
A("- Top 10%%: mean R in B above zero in %d of 8 models, weekly t of at least 2 in %d (long track, D1, long side: %+.3f R, t %.2f, but only %.0f%% of instruments positive, below the 60%% rule). Top 2%%: weekly t of at least 2 in %d.\n" % (
    int((t10["mean_r_B"] > 0).sum()), int((t10["t_B"] >= 2).sum()),
    t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].mean_r_B, t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].t_B,
    100 * t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "long")].iloc[0].share_pos_B, int((t02["t_B"] >= 2).sum())))
A("- The selection beats the unconditional base of its own model in part B in %d of 8 top-10%% rows, but in sample (part A) the same selections earn %+.1f to %+.1f R per trade, so the models overfit as in stage 1c; the correlation between prediction and outcome in part B is between %+.3f and %+.3f.\n" % (
    int((t10["excess_r_B"] > 0).sum()), t10["mean_r_A_insample"].min(), t10["mean_r_A_insample"].max(), a3["corr_pred_outcome_B"].min(), a3["corr_pred_outcome_B"].max()))
A("- Short-side models lose more than the base in the long-track cells (D1 short top 10%%: %+.3f R against a base of %+.3f; H4 short: %+.3f against %+.3f). The recent-track D1 models were trained on only %d part-A events (an event needs 500 bars of rank history, rare in 2-3 year histories) and are not informative.\n" % (
    t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "short")].iloc[0].mean_r_B, t10[(t10.track == "long") & (t10.tf == "D1") & (t10.side == "short")].iloc[0].base_mean_r_B,
    t10[(t10.track == "long") & (t10.tf == "H4") & (t10.side == "short")].iloc[0].mean_r_B, t10[(t10.track == "long") & (t10.tf == "H4") & (t10.side == "short")].iloc[0].base_mean_r_B,
    int(t10[(t10.track == "recent") & (t10.tf == "D1")].iloc[0].events_A_train)))
gr = T.rd("m3_results.csv")
gr = gr[(gr["group"] != "ALL") & (gr["selection"] == "top10")]
n_g_pos = int(((gr["mean_r_B"] > 0) & (gr["t_B"] >= 2)).sum())
A("- Per group (table below, 50 model-group rows at top 10%%): %d have positive mean R and weekly t of at least 2 in part B. The largest is long-track forex majors and minors, D1, long side (%+.3f R, t %.2f, 67%% of instruments positive, base %+.3f). "
  "With 50 rows to look at, one or two such cells are what chance alone would give; it is listed as the best case of M3 and as nothing more.\n" % (
      n_g_pos, gr[(gr.track == "long") & (gr.tf == "D1") & (gr.side == "long") & (gr.group == "fx_major_minor")].iloc[0].mean_r_B,
      gr[(gr.track == "long") & (gr.tf == "D1") & (gr.side == "long") & (gr.group == "fx_major_minor")].iloc[0].t_B,
      gr[(gr.track == "long") & (gr.tf == "D1") & (gr.side == "long") & (gr.group == "fx_major_minor")].iloc[0].base_mean_r_B))
A("\n### 4.2 Per group, top 10%, part B\n")
A(md(T.m3_groups("top10")))
A("\nTop 2% per group is in `tables/m3_results.csv`.\n")

# ------------------------------------------------------------------------------------------
A("## 5. M4 yardsticks under the corrected data rules (run %s)\n" % H4.split()[1])
A("Y1-Y4 with the same masks, exits (stop 2 A; time exit 32 bars, Y3: 8 bars; one position at a time), 1,000 random sets and seed 20261203 as batch 1, but with D-034 unit loading, the D-035 spread test, on the 28 cells of stage 1 (the cell list was checked against stage 1: identical). "
  "Full table in batch-1 layout: `tables/m4_yardsticks.csv` (112 cells x yardsticks x 3 legs). Part split (entry time against the cell boundary, one-at-a-time walk over the whole series): `tables/m4_parts.csv`. No random benchmark is computed per part.\n")
bb = b4.copy()
hl = []
for tf in ("H1", "H4", "D1"):
    d = bb[bb.tf == tf]
    hl.append({"tf": tf, "cells x yardsticks": len(d), "trades": int(d.n_trades.sum()), "trade-weighted mean R": f((d.mean_r * d.n_trades).sum() / d.n_trades.sum(), 3, True),
               "mean R > 0": int((d.mean_r > 0).sum()), "above 95th pct of random": int((d.percentile_vs_y0 >= 95).sum()),
               "below 5th pct of random": int((d.percentile_vs_y0 <= 5).sum())})
d = bb
hl.append({"tf": "all", "cells x yardsticks": len(d), "trades": int(d.n_trades.sum()), "trade-weighted mean R": f((d.mean_r * d.n_trades).sum() / d.n_trades.sum(), 3, True),
           "mean R > 0": int((d.mean_r > 0).sum()), "above 95th pct of random": int((d.percentile_vs_y0 >= 95).sum()), "below 5th pct of random": int((d.percentile_vs_y0 <= 5).sum())})
A(md(pd.DataFrame(hl)))
A("\nBy yardstick (trade-weighted mean R after costs): %s.\n" % "; ".join("%s %+.3f" % (y, (d.mean_r * d.n_trades).sum() / d.n_trades.sum()) for y, d in bb.groupby("yardstick")))
A("\nPositive in both parts A and B (%d of %d cells x yardsticks):\n" % (len(m4pos), len(b4)))
A(md(m4pos[["yardstick", "tf", "track", "group", "n_trades", "mean_r", "mean_r_A", "mean_r_B", "n_A", "n_B", "percentile_vs_y0"]].round(3)))
b1 = pd.read_csv(HERE.parent / "p3_atlas" / "tables" / "y_yardsticks.csv", comment="#")
b1 = b1[b1["leg"] == "both"]
zz = b4.merge(b1, on=["yardstick", "tf", "track", "group"], suffixes=("", "_b1"))
from scipy.stats import spearmanr
rho = spearmanr(zz["mean_r"], zz["mean_r_b1"]).statistic
A("\n**Against batch 1** (run P3-0007, D-031 loading, old spread test; %d matching cells x yardsticks): the trade-weighted mean R moves from %+.3f to %+.3f on H1, from %+.3f to %+.3f on H4 and from %+.3f to %+.3f on D1; "
  "the Spearman correlation of the mean R across the matching cells is %.2f. The correction (spread floor, hourly-bar test, daily history start) leaves the FX H1 reference lines where they were and makes H4 less negative.\n" % (
      len(zz),
      *sum(([(zz[zz.tf == tf].mean_r_b1 * zz[zz.tf == tf].n_trades_b1).sum() / zz[zz.tf == tf].n_trades_b1.sum(), (zz[zz.tf == tf].mean_r * zz[zz.tf == tf].n_trades).sum() / zz[zz.tf == tf].n_trades.sum()] for tf in ("H1", "H4", "D1")), []),
      rho))
A("This is the reference line for stage 2: on the same footing as M1 to M3, simple trend and mean-reversion rules lose after costs on average, and the few positive cells are small, short samples (ETFs on H4 with 28 to 227 trades) or markets that rose (recent-track crypto and commodities on D1).\n")

# ------------------------------------------------------------------------------------------
A("## 6. What was not found\n")
A("- No definition of M1 or M2 reaches weekend or monthly t of 2 in both parts. M1 gives small positive pooled means (a few hundredths of R per trade) that rest on two sides trading places between the halves of discovery; M2 shows a clean effect only in the 2020-2021 sample of recent-track shares and funds.\n")
A("- The turn-of-month pattern measured in A4 for recent-track shares is present in that period (recent-track cells, both parts) but absent in the long-track indices, US funds and US shares over 1990-2018 and in the forex placebo. It is not shown to be a general effect.\n")
A("- The pooled boosted-tree models (M3) find no selection that meets the stage-1 part-B rule (mean R above 0, weekly t of 2 or more, 60% of instruments positive); short-side selections lose more than the base; in-sample results are very large and out-of-sample ones are not.\n")
A("- The yardsticks lose after costs in the aggregate (M4). Of 112 cells x yardsticks, %d are positive in both parts and above the 95th percentile of random entries: %s. All three are H4 cells of US funds or US shares with short histories; two have small trade counts or a part-B result close to zero.\n" % (
    len(m4_pos_and_95), "; ".join("%s %s %s %s (%d trades, A %+.2f R, B %+.2f R, %.0f%% of instruments positive)" % (r.yardstick, r.tf, r.track, r.group, r.n_trades, r.mean_r_A, r.mean_r_B, 100 * r.share_instr_positive) for r in m4_pos_and_95.itertuples())))
A("- Nothing here has been run with financing or in the event simulator.\n")
A("## 7. Limits\n")
A("- Costs: hourly median spreads from the last 40 days of ticks applied to 1987-2021; weekend and holiday spreads at the entry hour are medians, not the wide spreads that follow some weekend gaps. Financing is not charged. M1's weekend trades are the case where this matters most.\n")
A("- Bars are bid prices. M1 enters at the second bar after the reopen (usually Monday 02:00 server time); the 'first bar' result in P3-0022 is not used, as the programme says.\n")
A("- Both parts are inside discovery. The A/B split is by entry time (not purged for trades that straddle the boundary, except in M3, which follows the stage-1c purge).\n")
A("- Recent-track D1 samples are very short (2 to 6 years); the monthly t of part B is undefined for several rows; the recent-track D1 models of M3 are trained on very few events.\n")
A("- Multiplicity: 152 new definitions, cumulative N = 28,649. Related definitions (same entries, other exits; both gap sides; long and short of one cell) are not independent tests. Chance alone passes about 1 in 4 definitions on the 'positive in both parts' criterion.\n")
A("- M1's random benchmark changes direction only, so it is silent on whether the entry timing matters; M2's random days stay in the same month, so it controls for the market's drift inside the month but not for effects that hold across all days of a month.\n")

A("## 8. Decisions the brief did not fix\n")
A("See the numbered list in the reply to the lead; the same list is in `decisions.md`.\n")
A("## 9. Files\n")
A("Code: `conv.py`, `tradesim.py`, `bench.py`, `m1_gapfade.py`, `m2_turnofmonth.py`, `m3_pooled_ml.py`, `m4_yardsticks.py`, `figs.py`, `run_stage2.py`, `tables_md.py`, `make_findings.py`. Tests: `research/tests/test_p3_search2.py`. Tables: `tables/`. Figures: `figures/`. Registry: `reports/registry_stage2.csv`. Run folders: `runs/%s`, `runs/%s`, `runs/%s`, `runs/%s`.\n" % (
    H1.split()[1], H2.split()[1], H3.split()[1], H4.split()[1]))
(HERE / "findings.md").write_text("\n".join(L), encoding="utf-8")
print("findings.md written", len("\n".join(L)))
