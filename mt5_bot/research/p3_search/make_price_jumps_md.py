#!/usr/bin/env python3
"""Writes reports/price_jumps.md from the CSV tables of scan_price_jumps.py (DT-008). python -I make_price_jumps_md.py"""
import json
import sys
from pathlib import Path

import pandas as pd

MT5 = Path(__file__).resolve().parents[2]
R = MT5 / "reports"
run = json.loads((MT5 / "runs/DT-008/run.json").read_text())
d = pd.read_csv(R / "price_jumps_d051.csv")
sh = pd.read_csv(R / "price_jumps_shares.csv")
inst = pd.read_csv(R / "price_jumps_share_instruments.csv")
cells = pd.read_csv(R / "price_jumps_share_cells.csv")
sm = pd.read_csv(R / "price_jumps_summary.csv")


def md(df, fmt="%.4g"):
    cols = list(df.columns)
    o = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        o.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v)) else (fmt % v if isinstance(v, float) else str(v)) for v in r) + " |")
    return "\n".join(o)


def val(sec, key):
    return sm[(sm.section == sec) & (sm.key == key)]["value"].iloc[0]


ev = d[d["table"] == "event"]
summ = d[d["table"] == "instrument_summary"]
rev = ev[ev["kind"] == "reverting (D-051)"]
ins = summ[summ["reverting_bars"] > 0][["symbol", "group", "track", "reverting_bars", "last_reverting_bar", "history_start_under_rule", "bars_lost", "share_lost"]]
unrev = ev[ev["kind"] != "reverting (D-051)"]
plain = sh[~sh["symbol"].str.endswith("-24")]
pg = plain[plain["pure_gap_ordinary_range"] == 1].sort_values("split_dist")
top = pg.head(15)[["symbol", "time", "ratio", "nearest_split", "split_dist", "tickvol_ratio_bar", "h1_same_step", "h4_same_step", "class"]]
doubt = plain[(plain["class"] == "unclear") | ((plain["class"] == "real-move-like") & (plain["pure_gap_ordinary_range"] == 1))]
doubt = doubt.assign(score=(plain["split_dist"] + (1 - plain["pure_gap_ordinary_range"]) * 1.0)).sort_values("score")
dbt = doubt.head(10)[["symbol", "time", "ratio", "nearest_split", "split_dist", "gap_share_of_move", "range_vs_prior20", "tickvol_ratio_bar", "h1_same_step", "class"]]
cls = sh["class"].value_counts().rename_axis("class").reset_index(name="rows_incl_-24_copies")
clp = plain["class"].value_counts().rename_axis("class").reset_index(name="rows_plain_only")
ha = sm[sm.section == "history_lost"]
L = ["# Price-level jumps: D-051 scan and share split scan (run DT-008)", "",
     "Scan and report only. Discovery data only (long track to 2018-12-31, recent track to 2021-12-31), through `harness.load_unit` (D-034 history start, D-046 on), nothing from 2025-12-01. No bar changed, removed or adjusted; the loader and every rule are unchanged. Run `runs/DT-008/run.json`, data hash `%s`, script `research/p3_search/scan_price_jumps.py`, tables `reports/price_jumps_d051.csv`, `price_jumps_shares.csv`, `price_jumps_summary.csv` (plus `price_jumps_share_instruments.csv`, `price_jumps_share_cells.csv`)." % run["data_hash"], "",
     "## 1. D-051 on D1 of forex, index and commodity", "",
     "%d series scanned, %d with at least one reverting bar (%d bars)." % (len(summ), len(ins), len(rev)), "", md(ins), "",
     "Reading (descriptive): JPN225 2007 to early 2008 is a run of alternating jumps of 14% to 87% (10 bars): price-level errors. FRA40 2009-03-17 (-14.6%, then +14.9%) looks like one. The others coincide with real market events (HK50 2008-10-27, Brent 2019-09-16, NatGas November 2018, VIX in 2020-2021): for VIX a 10% daily move reversed by half is ordinary, so the rule would cut a volatility index at 2021-11-29 for no data reason and leave it 5% of its bars (458 of 481 lost). Cells touched: D1 long index (FRA40, HK50, JPN225) and D1 recent commodity (NatGas, SpotBrent); VIX is in recent index, which has no stage-1 D1 cell.", "",
     "Single-bar moves of 10%% or more that are NOT reversed (no rule; every row is in the CSV, `kind` = unreversed): %d rows: %s. Largest by group in the CSV." % (len(unrev), ", ".join("%s %d" % (g, n) for g, n in unrev.groupby("group").size().items())), "",
     "## 2. Shares: moves with ratio <= 0.70 or >= 1.40", "",
     "%d share D1 series scanned (%d plain, %d `-24` copies), %d with at least one such move; %d rows (%d plain, the rest `-24` duplicates). Classes (rules in the script header: split-like = pure overnight gap with at least 80%% of the log move in the gap, ordinary range (at most 3 times the median of the 20 earlier bars), ratio within 2%% of a simple ratio, not reversed by half within 5 closes; reverting = reversed by half within 5 closes; real-move-like = no simple ratio, large range or intraday part, heavy tick volume (at least 3 times the median)):" % (
         len(inst), int((~inst["symbol"].str.endswith("-24")).sum()), int(inst["symbol"].str.endswith("-24").sum()), int((inst["flagged"] > 0).sum()), len(sh), len(plain)), "",
     md(cls.merge(clp, on="class", how="outer")), "",
     "Only 2 moves meet the strict split-like definition: CSX.US 2021-06-29 and GOOGL.US 2014-04-03. The 2% tolerance is tight: ISRG.US 2021-10-05 is a 3-for-1 split day (ratio 0.343, 2.8% off, the stock moved a little that day) and CZR.US 2020-07-21 is a pure gap of 3.08 (2.6% off 3). With 3% tolerance the count is 4, with 5% it is 7 (also NVDA 2008-07-03 and TMUS 2013-05-01, which are probably real earnings gaps): " + str(sm[sm.key == "split_like_if_tolerance_0.05"]["note"].iloc[0]) + ". 18 moves in all are pure gaps with ordinary range and no reversal whatever the ratio, so that test alone does not separate splits from earnings gaps. H1 and H4 show the same step at the same time for the split-like and the near-split cases that have intraday data (CSX, GOOGL, CZR, ISRG, EVRG, GEN), as expected for a series that is not adjusted. Moves with fewer than 5 earlier bars (2 rows) cannot be assessed.", "",
     "### 15 clearest candidates (plain series, pure gap, ordinary range, no reversal, sorted by distance to a simple ratio)", "", md(top), "",
     "### 10 most doubtful (unclear, or pure gaps with a heavy-volume reading)", "", md(dbt), "",
     "Also doubtful as a class: GME.US January to March 2021 (13 moves, several reverted by half within 5 closes, volumes 20 to 90 times normal) and PCG.US 2020-03-09/10 (-70% then +227%, volume not available): the 'reverting error' label there describes the pattern, not a proven error; GAW.GB 2018-07-09 to 11 (0.154 then 6.55, volume nearly zero) looks like a bad price for two days.", "",
     "## 3. Counts and history lost", "",
     "Share instruments with at least one split-like gap in discovery: %d series (2 plain: CSX.US, GOOGL.US; no `-24` copy of CSX or GOOGL is flagged; I did not check why)." % int(val("share_series", "series_with_split_like")), "",
     "History lost on D1 (all %s discovery bars of the share series): R-a (start after the last split-like gap): %s; R-b (start after the last move of any kind with ratio <= 0.70 or >= 1.40): %s." % (
         format(int(inst["bars"].sum()), ","), sm[sm.key == "R-a_bars_lost_all_share_D1"]["note"].iloc[0], sm[sm.key == "R-b_bars_lost_all_share_D1"]["note"].iloc[0]),
     "R-a cuts %d instruments (median %.0f%% of their history; GOOGL.US loses %d bars), R-b cuts %d instruments (median %.0f%%); no instrument has fewer than 50 bars left under either." % (
         int(val("history_lost", "R-a_instruments_cut")), 100 * val("history_lost", "R-a_median_share_lost_of_cut_instruments"), int(inst["lost_Ra"].max()),
         int(val("history_lost", "R-b_instruments_cut")), 100 * val("history_lost", "R-b_median_share_lost_of_cut_instruments")), "",
     md(sm[sm.section == "history_lost_by_group_D1"][["key", "note"]]), "",
     "Stage-1 share cells (n_bars from `s1_cells.csv`, history lost computed on the cell members, `-24` copies in the cell rule left out):", "",
     md(cells[["tf", "track", "group", "n_instruments", "n_bars", "split_like_instruments", "bars_lost_Ra", "share_lost_Ra", "flagged_instruments", "bars_lost_Rb", "share_lost_Rb"]]), "",
     "Earlier results touched: D1 recent:share_us (cell of the two P3-0050 survivors and of the D1 recent US share results of later stages) contains CSX.US and ISRG.US-type steps: R-a removes 123 bars of 97,865 (0.1%) in that cell, R-b 1,226 (1.3%, 11 instruments); H4 recent:share_us 580 bars (0.4%) under R-a, 4,444 (2.8%) under R-b. D1 long:share_us (stage-1 survivors, 20 of the 56): no instrument has a split-like gap under the strict rule; under R-b one instrument (C.US) loses 4,830 of the cell's 21,342 bars (22.6%). The strict split-like rule touches no other cell. Which specific P3-0050 survivor definitions use CSX.US is not determined here (no trade-level data was read).", "",
     "## 4. Recommendation", "",
     "Prefer R-a, but with a looser test than the strict one: use the pure-gap test with a 3% tolerance (4 cases) or review the 7 cases at 5%. Reasons: R-b removes 7.2% of all share history (11.6% in long US shares, 16.6% in long UK shares, 22.6% of the D1 long:share_us cell) because it also cuts at real earnings crashes and the 2020 March and January 2021 squeezes, i.e. it discards real moves that a strategy has to survive; R-a changes 0.28% of history, touches only true steps (every near-split case also shows the step in H1 and H4 at the same time) and keeps the volatility regime intact. R-b is simpler to state but is a data-snooping-prone rule: it removes the largest real moves. Open: whether non-split level steps (CZR symbol change, EVRG -41%) should count; they are pure gaps at no simple ratio and I could not tell them from earnings gaps with these data.", "",
     "## Could not verify", "",
     "- Whether a given step is a corporate action: no corporate-action file is in the export; ISRG, CSX, GOOGL being splits is from my general knowledge, not from the data.",
     "- Tick volume is missing for some early recent-track bars (NaN ratios); volume of -24 copies equals the plain series where listed.",
     "- The scan sees only discovery bars (recent track to 2021-12-31, long track to 2018-12-31): later steps (confirmation, validation) were not read, so a rule chosen now says nothing about them.",
     "- ETFs (`etf_us`) and crypto are not in this share scan; forex/index/commodity D1 only for part 1 (D-051 groups of the §3o builder)."]
(R / "price_jumps.md").write_text("\n".join(L) + "\n")
print(len(L))
