# -*- coding: utf-8 -*-
"""Compose findings.md from tables/*.csv (tables are inserted by code; narrative numbers were checked
against them). Run after run_batch1.py and the two diagnostics."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas.md_tables import md  # noqa: E402

T = lambda n: C.read_table(C.TABLES / n)  # noqa: E731
idx = T("run_index.csv")
RID = dict(zip(idx["study"], idx["run_id"]))
diag = {"Yd": "P3-0008", "D1flat": "P3-0009"}
DH = C.dl.data_hash(C.REPO, C.EXPORT)
tf_order = {"H1": 0, "H4": 1, "D1": 2}


def srt(d):
    return d.assign(_o=d["tf"].map(tf_order)).sort_values(["_o", "track", "group"]).drop(columns="_o")


def f(x):
    return x


out = []
w = out.append
w("# Phase 3 market atlas, batch 1, and the yardsticks: findings")
w("")
w("DISCOVERY data only (long track to 2018-12-31, recent track to 2021-12-31, enforced per instrument by "
  "`dataloader.load_bars(..., period=\"discovery\")`). Cost model `cm-mt5-0.1`. Data hash (first 16 hex of the manifest "
  "SHA-256) `%s`. Nothing here is a recommendation to trade. Every number in the tables is read from `tables/*.csv`; "
  "each table file carries its run ID and data hash in its first line." % DH[:16])
w("")
w("| study | run ID | what |")
w("|---|---|---|")
for k, what in (("A1", "anatomy of runners"), ("A2", "what comes before a runner (description)"), ("A3", "regimes"),
                ("A4", "time structure"), ("A6", "cost geometry"), ("A7", "anatomy of losses"),
                ("Y", "yardsticks Y1-Y4 against random entries Y0 (1,000 resamples, seed 20261203)")):
    w("| %s | %s | %s |" % (k, RID[k], what))
w("| Yd | %s | diagnostic: the Y trades by calendar year of entry (same trades as Y, no new variant, not registered) |" % diag["Yd"])
w("| D1flat | %s | diagnostic: share of D1 bars with high = low by 5-year block (data description) |" % diag["D1flat"])
w("")
w("Universe: %d instrument-timeframe units (H1 38, H4 249, D1 479) in %d group-timeframe cells; groups are the track plus "
  "market class of `universe_groups.csv`, active on a timeframe with at least 5 affordable instruments. H1 is long "
  "track only; recent track is H4 and D1 only. No unit failed to load. Total wall time of `run_batch1.py`: %.0f s."
  % (766, 31, float(idx[idx.study == "TOTAL"]["wall_seconds"].iloc[0])))
w("")
w("## Read these limits first")
w("")
w("1. **Runner and \"what comes before\" labels look ahead.** A1, A2 and A7 describe the past with knowledge of what followed. "
  "They are descriptions, not signal tests.")
w("2. **Spread at the bar's own hour.** The engine charges the median spread of the weekday and hour of the entry bar. For D1 "
  "bars (server hour 00) and every H4 bar that opens at hour 00 that is the rollover hour, where FX spreads are wide "
  "(A6: H1 FX hour 00 costs 0.19-0.28 R per trade against 0.03-0.04 R in other hours). D1 and H4 results therefore carry the "
  "rollover spread; a trade placed at a normal hour would pay less. This is the cost model as specified, not a bug, and I did not work around it.")
w("3. **Early D1 FX history is mostly placeholder bars.** In `fx_major_minor` D1 bars with high = low are %s of bars in 1970-74, %s in 1975-79, %s in 1980-84 and %s in 1985-89 (run %s). "
  "These bars give an ATR close to nothing and the yardstick results on them are extreme (Y1 mean R %s before 1990, %s from 1999). "
  "I did not exclude them (an exclusion rule would be a new logged variant); D1 long-track FX figures that include them are marked in the text."
  % tuple([""] * 0 + ["%.0f%%" % (100 * T("d1_flat_bars.csv").query("group=='fx_major_minor' and block_start_year==%d" % b)["share_flat"].iloc[0]) for b in (1970, 1975, 1980, 1985)]
          + [diag["D1flat"]]
          + ["%+.2f" % (lambda d: (d.n_trades * d.mean_r).sum() / d.n_trades.sum())(T("y_by_year.csv").query("tf=='D1' and group=='fx_major_minor' and yardstick=='Y1' and year<1990")),
             "%+.2f" % (lambda d: (d.n_trades * d.mean_r).sum() / d.n_trades.sum())(T("y_by_year.csv").query("tf=='D1' and group=='fx_major_minor' and yardstick=='Y1' and year>=1999"))]))
so = T("y_spread_only_symbols.csv")["symbol"].tolist()
w("4. **Spread only, no commission established (treated as 0), %d symbols that are in the universe:** %s." % (len(so), ", ".join(so)))
w("5. **Pooled t statistics and Y0 percentiles treat trades and instruments as independent. They are not** (FX pairs share currencies, shares share the market). "
  "Read them as relative size, not as p-values. Spread is today's measured spread applied to the whole past (PLAN section 7, limits 4 and 5).")
w("6. **Crypto H4 on the long track is not affordable under this cost table** (median spread 400-5000 points, capped at 5000 by the export; A6 median cost 0.06-1.0 R per instrument). "
  "Its yardstick results (about -1.5 R) are cost, not market behaviour.")
w("")

# ------------------------------------------------------------------ summary
y = T("y_yardsticks.csv")
b = y[y.leg == "both"].copy()
w("## Summary: the yardsticks against random entries (run %s)" % RID["Y"])
w("")
w("Each cell: mean R per trade after costs (percentile of that mean among 1,000 random-entry resamples with the same number of "
  "long and short trades, same stop, exit and costs) and the number of trades. R = result / (2 A). A percentile near 50 means the rule did no better "
  "than random entries; Y0 mean R of the group is in the last column (random entries are not zero: costs pull them down, drift in the sample pushes some up).")
w("")
b["cell"] = b.apply(lambda r: "%+.3f (%d) n=%d" % (r.mean_r, round(r.percentile_vs_y0), r.n_trades), axis=1)
p = b.pivot_table(index=["tf", "track", "group"], columns="yardstick", values="cell", aggfunc="first").reset_index()
y0 = b.groupby(["tf", "track", "group"])["y0_mean_r"].first().reset_index()
p = srt(p.merge(y0, on=["tf", "track", "group"]))
p["y0_mean_r"] = p["y0_mean_r"].map(lambda v: "%+.3f" % v)
w(md(p.rename(columns={"y0_mean_r": "Y0 mean R"})))
w("")
n_cells = len(b)
w("Counts over the %d cells (31 group-timeframes x 4 yardsticks): mean R positive in %d; at or above the 95th percentile of Y0 in %d; at or below the 5th in %d; "
  "positive in both halves of discovery and at or above the 95th percentile in %d (D1 recent share_uk Y3, and Y1, Y2, Y4 on H4 recent crypto). "
  "By yardstick (positive / >= 95th / <= 5th): Y1 %d / %d / %d, Y2 %d / %d / %d, Y3 %d / %d / %d, Y4 %d / %d / %d."
  % (n_cells, (b.mean_r > 0).sum(), (b.percentile_vs_y0 >= 95).sum(), (b.percentile_vs_y0 <= 5).sum(),
     ((b.percentile_vs_y0 >= 95) & (b.mean_r_first_half > 0) & (b.mean_r_second_half > 0)).sum(),
     *[v for yy in ("Y1", "Y2", "Y3", "Y4") for v in ((b[b.yardstick == yy].mean_r > 0).sum(), (b[b.yardstick == yy].percentile_vs_y0 >= 95).sum(), (b[b.yardstick == yy].percentile_vs_y0 <= 5).sum())]))
w("")
w("What the numbers show:")
w("")
w("- On the deepest and cheapest ground (H1 and H4 on the %d long-track FX pairs and crosses) every yardstick loses money after costs, between about -0.02 and -0.09 R per trade, "
  "with 0 to 44 percent of instruments positive (most cells below 40). The EMA 20/60 cross (Y2) beats random entries on H1 FX (percentile 96 and 100) but is still negative; the margin over random is about +0.02 to +0.03 R per trade." % 28)
w("- Y3 (traded back from 2.5 standard deviations) is the weakest rule in this set: one positive cell of 31, 12 cells at or below the 5th percentile of random entries. "
  "Closes far from the 20-bar mean are on average followed by results worse than random entries over 8 bars with a 2 A stop.")
w("- Positive cells exist, but each sits on a small or special sample: the three trend rules on recent-track crypto H4 (5 instruments, 2016-2021, spread only; Y0 itself is positive there), "
  "D1 long-track FX Y1 (+0.24 R, 100th percentile) whose positive result comes from the placeholder-bar years (see limit 3; Yd table below), and H4 long-track share_us Y1 (+0.12 R, 5 instruments, 359 trades). "
  "With 124 cells, about 6 cells at or above the 95th percentile would be expected by chance if cells were independent; %d were found, and the cells are strongly related, so the count says little either way." % (b.percentile_vs_y0 >= 95).sum())
w("- Among the long-track groups (run on three timeframes) only one (group, yardstick) pair is positive on all three: Y1 on indices (+0.008 R on H1, +0.013 on H4, +0.021 on D1; percentiles 90, 64 and 76; none reaches the 95th). On the recent track (H4 and D1) crypto (Y1, Y2, Y4) and ETFs (Y2) are positive on both, in samples where random entries are themselves positive (crypto Y0 +0.16 on H4 and +0.46 on D1).")
w("")
w("What is NOT shown: that any yardstick is or is not tradable (they are fixed-parameter reference lines with one exit rule; results are per trade in R, with no portfolio sizing, risk cap or swap); "
  "results by market regime; swap; slippage stress; confirmation or later-period behaviour.")
w("")
w("Full table (win rate, profit factor, reward-to-risk, t statistic, first and second half, share of instruments positive, Y0 mean and 5th/95th percentile) in `tables/y_yardsticks.csv`; "
  "long and short legs are the rows with `leg` = long / short in the same file; per-instrument means in `tables/y_per_instrument.csv`. "
  "The H1 groups in full:")
w("")
h = b[b.tf == "H1"][["group", "yardstick", "n_trades", "win_rate", "profit_factor", "reward_risk", "mean_r", "t_stat", "mean_r_first_half", "mean_r_second_half", "share_instr_positive", "y0_mean_r", "percentile_vs_y0"]]
w(md(h, "%.3g"))
w("")
w("Long leg against short leg, H1 long-track FX majors and minors (full set in the csv): Y1 long %+.4f / short %+.4f; Y2 long %+.4f / short %+.4f; Y3 long %+.4f / short %+.4f; Y4 long %+.4f / short %+.4f R per trade."
  % tuple(v for yy in ("Y1", "Y2", "Y3", "Y4") for v in [y[(y.tf == "H1") & (y.group == "fx_major_minor") & (y.yardstick == yy) & (y.leg == l)].mean_r.iloc[0] for l in ("long", "short")]))
w("")
yb = T("y_by_year.csv")
yb["wr"] = yb.n_trades * yb.mean_r
yb["per"] = np.where(yb.year < 1990, "before 1990", np.where(yb.year < 1999, "1990-98", "1999 and later"))
x = yb[(yb.tf == "D1") & (yb.track == "long") & yb.group.isin(["fx_major_minor", "fx_cross"])].groupby(["group", "yardstick", "per"]).agg(n=("n_trades", "sum"), wr=("wr", "sum")).reset_index()
x["mean_r"] = x.wr / x.n
x["cell"] = x.apply(lambda r: "%+.3f (n=%d)" % (r.mean_r, r.n), axis=1)
pp = x.pivot_table(index=["group", "yardstick"], columns="per", values="cell", aggfunc="first").reset_index().fillna("")
w("D1 long-track FX by calendar period of entry (run %s; same trades as the table above):" % diag["Yd"])
w("")
w(md(pp[["group", "yardstick", "before 1990", "1990-98", "1999 and later"]]))
w("")

# ------------------------------------------------------------------ A1
g = srt(T("a1_group.csv"))
w("## A1 Anatomy of runners (run %s)" % RID["A1"])
w("")
w("**Measured.** Zigzag legs of at least 6 A (A = ATR(20) Wilder at the swing bar) with no setback of 2 A or more, per instrument and timeframe, pooled by group; censored legs excluded; "
  "`share_bars_inside` = share of bars between a runner's start and its extreme. Length is the engine's `length_bars` (start to the bar where the 2 A setback is detected).")
w("")
cols = ["tf", "track", "group", "n_instruments", "n_runners", "runners_per_1000_bars", "share_bars_inside", "share_up", "len_q25", "len_q50", "len_q75", "len_p90", "size_q50", "size_p90", "pb_q50", "pb_p90"]
w(md(g[cols], "%.3g"))
w("")
t = T("a1_thresholds.csv")
tp = srt(t.pivot_table(index=["tf", "track", "group"], columns="threshold_A", values="per_1000_bars").reset_index())
tp.columns = [str(c) if isinstance(c, str) else "per 1000 bars >= %gA" % c for c in tp.columns]
w("Tail shape (runners per 1,000 bars by minimum size; the 4 A count is every zigzag leg of 4 A or more):")
w("")
w(md(tp, "%.3g"))
w("")
hh = T("a1_h1_hour_of_day.csv").pivot_table(index="hour", columns="group", values="ratio").reset_index()
w("H1 start hour (server time): share of runner starts in the hour divided by share of all bars in that hour (1 = proportional):")
w("")
w(md(hh, "%.2f"))
w("")
w("By weekday and by year: `tables/a1_h1_weekday.csv`, `tables/a1_by_year.csv`; per instrument: `tables/a1_instrument.csv`. Figure: `figures/a1_runner_size_tail.png`.")
w("")
w("**What it shows.** Runners of 6 A are a regular feature of every group: roughly 11 to 22 per 1,000 bars, a median runner 15 to 24 bars long and 7.2 to 8.2 A in size, and between 23 and 44 percent of all bars sit inside one. "
  "Counts fall by a factor of about 2.6 to 2.7 for each further 2 A of size (H1 FX majors: 35.2, 13.1, 5.0, 1.8 per 1,000 bars at 4, 6, 8, 10 A), a smooth, roughly exponential tail with no visible break. "
  "The share of up runners is 0.48 to 0.57 in FX and 0.50 to 0.56 in indices; in the other classes it ranges from 0.47 to 0.69, mostly above 0.5 (the recent track is a rising period). "
  "The deepest pullback inside a runner has a median of 1.5 to 1.65 A and, by definition, never reaches 2 A. "
  "On H1, runner starts are over-represented in the busy server hours 09 to 18 (ratios 1.0 to 1.8 for FX) and under-represented at 05 to 08 (0.4 to 0.7), and slightly under-represented on Monday (0.83 to 0.93).")
w("")
w("D1 long-track FX rows (fx_major_minor, 17.3 per 1,000 bars against 13.1 on H1 and 13.8 on H4) include the 1970-1989 placeholder-bar years (limit 3) and are not comparable with the other FX rows.")
w("")
w("**Meaning for strategy design.** A trailing stop that survives the inside of a runner must be wider than the pullbacks: the median deepest pullback is about 1.6 A and the largest allowed by definition is just under 2 A, so a tighter trail than about 2 A cuts runners that the definition counts as intact. "
  "The frequency of the largest moves (10 A) is about 2 per 1,000 bars in FX: a rule that waits for them waits long.")
w("")
w("**NOT shown.** Whether runners are more frequent or longer than a driftless random walk with the same volatility would give (a null made from synthetic prices is not allowed here, and no real-data null was defined in the brief); "
  "so nothing here says the market trends more than chance. Runner starts are known only afterwards. Hour and weekday effects are server time and partly reflect the hours in which volatility (and so the 2 A setback) is reached.")
w("")

# ------------------------------------------------------------------ A2
a = T("a2_group.csv")
w("## A2 What comes before (first cut, run %s)" % RID["A2"])
w("")
w("**Measured.** For each runner start s (6 A runner, not censored), the value of 19 causal engine features at bar s-1, against the same feature over all bars of the instrument. "
  "`std_diff` = (mean at starts - mean over all bars) / standard deviation over all bars (within instrument, then averaged weighted by number of starts); `auc` = median over instruments of the rank AUC of the feature for the label "
  "\"a runner starts within the next 3 bars\" (bars s-3 to s-1 are positive), `auc_dir` = max(AUC, 1-AUC), `sign` + if high values go with runner starts. "
  "**The runner label looks ahead; this is description, not a signal test.** The hour-of-week feature `how` is circular and its mean and AUC have no ordinal meaning.")
w("")
for tf in ("H1",):
    x = a[(a.tf == tf) & (a.direction == "all")]
    wide = x.pivot_table(index="feature", columns="group", values=["std_diff", "auc_median"]).round(3)
    wide.columns = ["%s %s" % (m, grp) for m, grp in wide.columns]
    w("H1, long track (median AUC over instruments; AUC 0.5 = no separation):")
    w("")
    w(md(wide.reset_index(), "%.3f"))
    w("")
d = a[(a.direction != "all") & (a.n_starts >= 300)]
q1 = d.pivot_table(index=["feature", "direction"], columns="tf", values="auc_median", aggfunc="median")
q2 = d.pivot_table(index=["feature", "direction"], columns="tf", values="std_diff", aggfunc="median")
q1.columns = ["AUC %s" % c for c in q1.columns]
q2.columns = ["std_diff %s" % c for c in q2.columns]
w("Directional features, up and down runners separately (median over groups with at least 300 starts; AUC of the raw feature, so 0.5 is no separation and a value below 0.5 means low values go with the runner):")
w("")
w(md(q1.join(q2).reset_index(), "%.3f"))
w("")
x = a[(a.direction == "all") & (a.n_starts >= 500)]
w("Strongest group-level separations in the all-direction table, by timeframe (groups with at least 500 starts): "
  + "; ".join("%s: %s %s %s (auc_dir %.2f, %d starts)" % (tf, r.track, r.group, r.feature, r.auc_dir, r.n_starts)
              for tf in ("H1", "H4", "D1") for r in [x[x.tf == tf].sort_values("auc_dir", ascending=False).iloc[0]]) + ".")
w("")
w("All groups and features, with up and down split for range position and EMA agreement: `tables/a2_group.csv`; per instrument: `tables/a2_instrument.csv`.")
w("")
w("**What it shows.** In the big liquid groups the separation is small. On H1 FX and indices no single feature gets beyond an AUC of about 0.54 except the tick-volume ratio (`vol_ratio20`, AUC 0.53 to 0.60: the bar before a runner start has about 20 to 45 percent more tick volume than the average bar) "
  "and, weaker, the 10-bar efficiency ratio (0.50 to 0.53) and the volatility percentiles and Bollinger width percentile (lower than average before a start: AUC 0.46 to 0.49). "
  "The directional features show the largest differences: before an up runner the 20-bar range position is about 0.31 (all bars 0.51), before a down runner about 0.69 (AUC as max(AUC, 1-AUC) 0.57 to 0.63 on H1). "
  "That is largely the definition at work: a swing low is by construction near the bottom of its window. The 250-bar position and EMA agreement differ much less. "
  "Higher-timeframe ER and ADX, ADX itself, Bollinger width percentile, position in the 55-bar range and time since the 55-bar high or low are all within about 0.47 to 0.53. "
  "The largest AUCs in the whole table sit in small groups (long-track crypto H4: 5 instruments and about 160 starts, up to 0.69) and should not be read as findings.")
w("")
w("**Meaning for strategy design.** Nothing in these 19 features marks the moment before a runner clearly enough to be a filter on its own; the one consistent pattern (a start follows a pullback toward the opposite side of the recent range, with a bit more tick volume) is also what any swing point looks like. "
  "A candidate built on one of these has to be judged on outcomes after costs, not on this table.")
w("")
w("**NOT shown.** Whether any feature, alone or in combination, predicts anything at the time the bar closes (the label uses the future, the AUC is not out-of-sample and has no confidence interval here); "
  "spread, relative strength and related-market behaviour listed in the programme for A2 were not part of this batch.")
w("")

# ------------------------------------------------------------------ A3
r3 = srt(T("a3_group.csv"))
w("## A3 Regimes (run %s)" % RID["A3"])
w("")
w("**Measured.** Per instrument: variance ratio VR(q) of close-to-close log returns (overlapping q-bar returns), lag-1 autocorrelation of the sign of non-overlapping q-bar returns, and persistence of the 40-bar efficiency ratio "
  "(P(top third of ER40 at t+40 | top third at t); thirds are the instrument's own full-discovery terciles; the two ER windows do not overlap). Group = median over instruments (VR, autocorrelation) or pooled counts (persistence).")
w("")
w(md(r3[["tf", "track", "group", "n_instruments", "vr4_median", "vr16_median", "vr64_median", "vr64_q25", "vr64_q75", "ac4_median", "ac16_median", "ac64_median", "p_top_stay_pooled", "p_bot_stay_pooled", "uncond_top"]], "%.3f"))
w("")
w("Autocorrelation of 64-bar signs is blank where an instrument has too few non-overlapping blocks (fewer than 10 sign pairs, mainly recent-track D1 shares). Interquartile ranges for every statistic: `tables/a3_group.csv`.")
w("")
w("**What it shows.** VR(64) is below 1 in 29 of 31 cells (exceptions: long-track crypto H4, 1.19, and recent-track ETF H4, 1.01): about 0.89 to 0.91 on H1 FX, 0.82 on H1 indices, 0.53 to 0.85 on D1 shares. "
  "VR(4) is below 1 in 28 of 31 cells (0.87 to 1.11). Returns over longer spans are less variable than a random walk with the one-bar variance would give: on average the series reverts, it does not run. "
  "Sign autocorrelation of block returns is within +/-0.07 in every group at 4 bars and in 29 of 31 at 16 bars, i.e. no persistence of the direction of consecutive blocks. "
  "ER40 persistence: of bars in the top third at t, 27 to 35 percent are in the top third 40 bars later (chance 33 percent), for the bottom third 27 to 35 percent; for H1 FX 31 to 33 percent. "
  "A strongly trending 40-bar window is not followed more often than chance by another one: the pooled share is below one third in 28 of 31 cells for the top third and in 27 of 31 for the bottom third.")
w("")
w("**Meaning for strategy design.** On these timeframes the market state defined by ER40 is not persistent, so a rule that says \"trade only while the market is trending\" cannot rely on the last 40 bars telling the next 40. "
  "Rules should expect mean reversion at the 16 to 64 bar scale in the average case and earn their keep from the rarer runners (A1), not from steady trend persistence.")
w("")
w("**NOT shown.** Whether other regime measures (volatility regimes, ADX, higher-timeframe agreement, switches over shorter horizons) persist; nothing about chop recognised early (programme question), only that ER40 does not persist at lag 40. "
  "VR is dominated by volatility clustering and fat tails in some cells and has no standard error here; D1 FX includes the placeholder-bar years (limit 3).")
w("")

# ------------------------------------------------------------------ A4
st = T("a4_stability.csv")
w("## A4 Time structure (run %s)" % RID["A4"])
w("")
w("**Measured.** Bar return in A = (close - previous close) / A of the previous bar. H1: mean |return| and mean signed return by hour of week (168 buckets) and by weekday; D1: by weekday and by turn-of-month bucket "
  "(first 3 bars of the calendar month, last 3, rest; the first month of each series is excluded). Stability = correlation between the profile of the first and the second half of each instrument's discovery period, median over the group's instruments. "
  "Flag = signed mean with |t| > 3 in both halves, same sign (t pooled over the group's instruments, treating bars as independent: overstated; the column `n_instr_flagged` counts instruments flagged on their own).")
w("")
s2 = srt(st[(st.profile.isin(["how", "weekday", "tom"]) & (st.tf == "H1")) | ((st.tf == "D1") & (st.group.isin(["fx_major_minor", "fx_cross", "index", "share_us"])))])
w(md(s2[["tf", "track", "group", "profile", "statistic", "n_instruments", "median_corr_halves", "q25", "q75"]], "%.2f"))
w("")
fl = T("a4_flags.csv")
fl = fl[fl.flag_pooled]
fl = srt(fl)
w("Buckets flagged (pooled |t| > 3 in both halves, same sign; the profile files hold all buckets):")
w("")
w(md(fl[["tf", "track", "group", "profile", "bucket", "n_obs", "median_abs_A", "median_signed_A", "pooled_t_half1", "pooled_t_half2", "n_instr_flagged"]], "%.2f"))
w("")
w("Full profiles: `tables/a4_profiles.csv`; stability for all groups: `tables/a4_stability.csv`. Figure: `figures/a4_h1_hour_of_week_fx.png`.")
w("")
w("**What it shows.** Size of movement by hour is a stable, strong pattern in FX and indices: the half-to-half correlation of the 168-bucket mean |return| profile is 0.80 to 0.92 (median over pairs), with the London/New York hours (server 09 to 18) two to three times as active as the late-evening and Asian hours. "
  "The signed mean (direction) profile is not stable: correlation between halves is 0.15 to 0.22 on H1 and between -0.26 and 0.68 on D1 weekday profiles. "
  "The flagged H1 FX buckets are server hour 00 on Tuesday to Friday (flagged on all 4 days for crosses and on 2 of 4 for majors and minors; mean signed bar return -0.02 to -0.05 A, pooled |t| above 4 in both halves) and the bar at Saturday 00, the end of the Friday session (-0.11 A crosses, -0.18 A majors; the FX D1 Saturday bar is flagged too, -0.04 to -0.10 A). Monday 01 is +0.09 A but not flagged (first half t 0.55). "
  "These coincide with the rollover hour and the weekend close, when the broker's spread widens; bars here are bid prices, so a wider spread alone lowers the bid. I have not tested that explanation. "
  "No bucket on H1 indices is flagged. On D1, shares in the recent track show a positive first-3-days-of-month mean (about +0.10 to +0.23 A in share_us, share_au, share_uk, etf_us, crypto) and a negative last-3-days mean (about -0.07 to -0.14 A), with the same signs in both halves; the long-track groups do not show it.")
w("")
w("**Meaning for strategy design.** Activity is concentrated in known hours, which matters for stop width and for cost per R (A6). The directional patterns found are either at the rollover hour and weekend close (possibly a spread effect on bid prices, untested) or limited to a 2016-2021 share sample (a rising market). "
  "Neither is a basis for a rule without testing on confirmation data.")
w("")
w("**NOT shown.** Seasonality in spread (A6 only covers its cost effect), session opens defined in local exchange time (all profiles are in server time, which shifts with daylight saving by one hour), and whether the hour-00 weakness exists in mid prices. "
  "The turn-of-month finding rests on 2016-2021 only and instruments that are strongly correlated.")
w("")

# ------------------------------------------------------------------ A6
c = srt(T("a6_group.csv"))
w("## A6 Cost geometry (run %s)" % RID["A6"])
w("")
w("**Measured.** Cost of one round trip in R at the standard 2 A stop: (median spread at the bar's weekday and hour, in price units, + commission in price units) / (2 A) at every bar, pooled per group (and median of the instrument medians). "
  "`n_spread_only` = instruments with no established commission. Commission in points is from `commission_published.csv`.")
w("")
w(md(c[["tf", "track", "group", "n_instruments", "n_spread_only", "pooled_cost_R_median", "pooled_cost_R_p90", "instr_median_of_medians", "instr_median_of_p90", "instr_max_median"]], "%.3f"))
w("")
hr = T("a6_h1_by_hour.csv").pivot_table(index="hour", columns="group", values="cost_R_median").reset_index()
w("H1 cost in R (median over bars) by server hour of day:")
w("")
w(md(hr, "%.3f"))
w("")
w("Per instrument: `tables/a6_instrument.csv`; H1 90th percentile by hour: `tables/a6_h1_by_hour.csv`.")
w("")
w("**What it shows.** On H1 the typical round trip costs 0.03 to 0.04 R in FX and indices; on D1 it is 0.04 to 0.07 R for FX majors, crosses and shares, 0.14 for exotic FX and about 0.01 for indices. "
  "On H1 and D1 the 90th percentile is about twice the median. In FX the cost is concentrated in the hour 00 bar (0.19 to 0.28 R on H1 against 0.03 to 0.04 R elsewhere); on H4 and D1 the bar that opens at hour 00 is the entry bar, which is why those timeframes show high 90th percentiles (H4 FX 0.09 to 0.15 R). "
  "A group with a typical cost of 0.04 R needs an average edge above 0.04 R per trade before it breaks even, on top of whatever the yardsticks lose to randomness: the yardstick table above shows random entries on H1 FX at -0.04 to -0.06 R.")
w("")
w("**Meaning for strategy design.** Cost per trade in R is small on the liquid groups but is of the same order as the average result of every yardstick; on H1 FX the rollover-hour bar is about six times as expensive as the rest, so rules are best judged with that hour's spread or not entered there, and wider stops (A7) lower cost in R proportionally (cost in R scales as 1/stop distance).")
w("")
w("**NOT shown.** Measured commission (published rates, and 30 symbols spread only), costs in stress conditions, swap, slippage, or intraday spread changes around news. Spreads are today's, applied to history (spreads were probably wider earlier). "
  "Long-track crypto H4 is expensive under this table (median cost 0.06 to 1.0 R by instrument; the export caps spreads at 5000 points).")
w("")

# ------------------------------------------------------------------ A7
a7 = srt(T("a7_group.csv"))
w("## A7 Anatomy of losses (run %s)" % RID["A7"])
w("")
w("**Measured.** Entry at the next open on every bar in both directions, stop 50 A (almost never reached: `share_hit_50A_stop` is at most 1.3 percent with the 32-bar exit (long-track crypto H4) and mostly below 0.1 percent; with the 128-bar exit it is 0.5 to 9 percent in crypto, ETF and some share and D1 FX cells), "
  "time exit after 32 or 128 bars, net of spread and commission; result and excursions converted to units of A. Winner: result above +1 A; loser: below -1 A; the rest flat. "
  "Table: maximum adverse excursion (MAE) of eventual winners, maximum favourable excursion (MFE) of eventual losers, and the share of eventual winners that a stop at that distance would have stopped out (MAE at or above the stop). "
  "This is the population of random entries (every bar), the reference against which a conditioned entry has to be compared.")
w("")
t32 = a7[a7.time_exit_bars == 32]
w("Time exit 32 bars:")
w("")
w(md(t32[["tf", "track", "group", "n_trades", "share_winners", "share_losers", "win_mae_q25", "win_mae_q50", "win_mae_q75", "win_mae_p90", "lose_mfe_q50", "lose_mfe_p90", "winners_stopped_at_1A", "winners_stopped_at_1.5A", "winners_stopped_at_2A", "winners_stopped_at_3A"]], "%.3g"))
w("")
t128 = a7[a7.time_exit_bars == 128]
w("Time exit 128 bars:")
w("")
w(md(t128[["tf", "track", "group", "n_trades", "win_mae_q50", "win_mae_p90", "lose_mfe_q50", "lose_mfe_p90", "winners_stopped_at_1A", "winners_stopped_at_1.5A", "winners_stopped_at_2A", "winners_stopped_at_3A"]], "%.3g"))
w("")
w("Further columns (losers cut at the same stop distances, hit rate of the 50 A stop, counts): `tables/a7_group.csv`. Figure: `figures/a7_winners_stopped_out.png`.")
w("")
w("**What it shows.** For random entries held 32 bars on H1 FX majors, a trade that ends at least 1 A up had gone at least 1 A against the entry in 53 percent of cases, 1.5 A in 34 percent, 2 A in 22 percent and 3 A in 8 percent; "
  "the median MAE of eventual winners is 1.06 A and the 90th percentile 2.8 A. Held 128 bars the same figures are 77, 66, 55 and 38 percent. Other groups and timeframes are within about ten points of these (indices and the recent-track ETFs and shares somewhat higher). "
  "Eventual losers of the 32-bar exit had a median MFE of 0.75 to 1.2 A in every group except long-track crypto H4 (0), i.e. about half of them were at least 1 A in profit at some point; with the 128-bar exit the median is 1.8 to 2.8 A. Excursions grow with the holding period, so the share of winners a stop of a given width kills depends mainly on the holding time, much less on the market.")
w("")
w("**Meaning for strategy design.** With a 2 A stop and a 32-bar hold the harness stops out roughly a fifth of what would otherwise end as a +1 A or better random trade; "
  "a stop that kills fewer than 10 percent of such winners would need to be about 3 A at 32 bars on H1 FX (8 percent; 13 percent on H1 indices) and wider at longer holds. How much a conditioned entry improves on these shares is what an entry idea has to show against this reference.")
w("")
w("**NOT shown.** MAE and MFE of any non-random entry set, results with a trailing stop or target, the effect of the stop on the final result (this table has no stop), and the 1 A threshold sensitivity. "
  "Overlapping trades (every bar is an entry) are not independent, so counts here are descriptive only.")
w("")

# ------------------------------------------------------------------ issues
w("## Open points and decisions that the brief did not fix")
w("")
w("1. Rollover-hour spread in D1 and H4 costs (limit 2): the cost model charges the entry bar's hour; no alternative was run. Decision for the lead: keep, or define a documented cost convention for D1/H4 as a new cost-model version before confirmation.")
w("2. Early D1 FX history (limit 3): D1 files are not trimmed (`trim_sparse_history` returns D1 unchanged by design). A year-based or flat-bar-based trim for D1 would be a new logged rule; I did not apply it.")
w("3. Long-track crypto H4 passes the phase-1 affordability flag but costs 0.06 to 1.0 R per trade under the hour-by-hour spread table with the export's 5000-point cap: the flag and the table disagree. Logged here as an issue; no step skipped.")
w("4. 30 universe symbols have no established commission and ran as spread only (limit 4).")
w("5. Smoke runs: before the full run I ran every study on the first 3 instruments of each group into a scratch folder (not under `runs/`, not registered), including the yardsticks on real discovery data; nothing was changed in any definition afterwards. "
  "The yardstick definitions in the registry were evaluated once in run %s; the diagnostic run %s re-evaluates the same trades without benchmark and is not a new variant." % (RID["Y"], diag["Yd"]))
w("")
Path(C.OUT / "findings.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("written", len(out))
