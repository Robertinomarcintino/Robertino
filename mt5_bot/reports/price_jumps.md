# Price-level jumps: D-051 scan and share split scan (run DT-008)

Scan and report only. Discovery data only (long track to 2018-12-31, recent track to 2021-12-31), through `harness.load_unit` (D-034 history start, D-046 on), nothing from 2025-12-01. No bar changed, removed or adjusted; the loader and every rule are unchanged. Run `runs/DT-008/run.json`, data hash `8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0`, script `research/p3_search/scan_price_jumps.py`, tables `reports/price_jumps_d051.csv`, `price_jumps_shares.csv`, `price_jumps_summary.csv` (plus `price_jumps_share_instruments.csv`, `price_jumps_share_cells.csv`).

## 1. D-051 on D1 of forex, index and commodity

101 series scanned, 6 with at least one reverting bar (23 bars).

| symbol | group | track | reverting_bars | last_reverting_bar | history_start_under_rule | bars_lost | share_lost |
|---|---|---|---|---|---|---|---|
| NatGas | commodity | recent | 2 | 2018-11-15 | 2018-11-16 | 227 | 0.2197 |
| SpotBrent | commodity | recent | 1 | 2019-09-16 | 2019-09-17 | 442 | 0.4271 |
| FRA40 | index | long | 1 | 2009-03-17 | 2009-03-18 | 53 | 0.02054 |
| HK50 | index | long | 1 | 2008-10-27 | 2008-10-28 | 197 | 0.07248 |
| JPN225 | index | long | 10 | 2008-02-11 | 2008-02-12 | 237 | 0.07745 |
| VIX | index | recent | 8 | 2021-11-29 | 2021-11-30 | 458 | 0.9522 |

Reading (descriptive): JPN225 2007 to early 2008 is a run of alternating jumps of 14% to 87% (10 bars): price-level errors. FRA40 2009-03-17 (-14.6%, then +14.9%) looks like one. The others coincide with real market events (HK50 2008-10-27, Brent 2019-09-16, NatGas November 2018, VIX in 2020-2021): for VIX a 10% daily move reversed by half is ordinary, so the rule would cut a volatility index at 2021-11-29 for no data reason and leave it 5% of its bars (458 of 481 lost). Cells touched: D1 long index (FRA40, HK50, JPN225) and D1 recent commodity (NatGas, SpotBrent); VIX is in recent index, which has no stage-1 D1 cell.

Single-bar moves of 10% or more that are NOT reversed (no rule; every row is in the CSV, `kind` = unreversed): 104 rows: commodity 34, fx_cross 7, fx_exotic 7, fx_major_minor 8, index 48. Largest by group in the CSV.

## 2. Shares: moves with ratio <= 0.70 or >= 1.40

717 share D1 series scanned (616 plain, 101 `-24` copies), 41 with at least one such move; 82 rows (61 plain, the rest `-24` duplicates). Classes (rules in the script header: split-like = pure overnight gap with at least 80% of the log move in the gap, ordinary range (at most 3 times the median of the 20 earlier bars), ratio within 2% of a simple ratio, not reversed by half within 5 closes; reverting = reversed by half within 5 closes; real-move-like = no simple ratio, large range or intraday part, heavy tick volume (at least 3 times the median)):

| class | rows_incl_-24_copies | rows_plain_only |
|---|---|---|
| real-move-like | 23 | 16 |
| reverting error | 19 | 13 |
| split-like gap | 2 | 2 |
| unclear | 38 | 30 |

Only 2 moves meet the strict split-like definition: CSX.US 2021-06-29 and GOOGL.US 2014-04-03. The 2% tolerance is tight: ISRG.US 2021-10-05 is a 3-for-1 split day (ratio 0.343, 2.8% off, the stock moved a little that day) and CZR.US 2020-07-21 is a pure gap of 3.08 (2.6% off 3). With 3% tolerance the count is 4, with 5% it is 7 (also NVDA 2008-07-03 and TMUS 2013-05-01, which are probably real earnings gaps): CSX.US 2021-06-29; CZR.US 2020-07-21; GOOGL.US 2014-04-03; ISRG.US 2021-10-05; NVDA.US 2008-07-03; NVDA.US-24 2008-07-03; TMUS.US 2013-05-01. 18 moves in all are pure gaps with ordinary range and no reversal whatever the ratio, so that test alone does not separate splits from earnings gaps. H1 and H4 show the same step at the same time for the split-like and the near-split cases that have intraday data (CSX, GOOGL, CZR, ISRG, EVRG, GEN), as expected for a series that is not adjusted. Moves with fewer than 5 earlier bars (2 rows) cannot be assessed.

### 15 clearest candidates (plain series, pure gap, ordinary range, no reversal, sorted by distance to a simple ratio)

| symbol | time | ratio | nearest_split | split_dist | tickvol_ratio_bar | h1_same_step | h4_same_step | class |
|---|---|---|---|---|---|---|---|---|
| CSX.US | 2021-06-29 | 0.3315 | 0.3333 | 0.005361 | 0.2934 | 1 | 1 | split-like gap |
| GOOGL.US | 2014-04-03 | 0.5031 | 0.5 | 0.006165 | 0.7856 | 1 | 1 | split-like gap |
| CZR.US | 2020-07-21 | 3.078 | 3 | 0.0261 |  | 1 | 1 | unclear |
| ISRG.US | 2021-10-05 | 0.3428 | 0.3333 | 0.02847 | 0.8662 | 1 | 1 | unclear |
| NVDA.US | 2008-07-03 | 0.6889 | 0.6667 | 0.03333 | 0.8522 |  |  | unclear |
| TMUS.US | 2013-05-01 | 0.6976 | 0.6667 | 0.04645 | 1.789 |  |  | unclear |
| C.US | 2008-11-24 | 1.578 | 1.5 | 0.05217 | 1.21 |  |  | unclear |
| NFLX.US | 2013-01-24 | 1.419 | 1.5 | 0.05405 | 4.098 |  |  | unclear |
| NVDA.US | 2000-03-07 | 1.417 | 1.5 | 0.05556 | 3.893 |  |  | unclear |
| GAW.GB | 2018-07-11 | 6.552 | 7 | 0.06393 | 1.038 | 1 | 1 | unclear |
| AMD.US | 1992-06-18 | 0.6207 | 0.6667 | 0.06897 | 2.128 |  |  | unclear |
| C.US | 2009-02-27 | 0.6098 | 0.6667 | 0.08537 | 1.723 |  |  | unclear |
| GEN.US | 2020-02-03 | 0.6017 | 0.6667 | 0.09747 |  | 1 | 1 | unclear |
| EVRG.US | 2021-05-20 | 0.5908 | 0.6667 | 0.1138 | 2.449 | 1 | 1 | unclear |

### 10 most doubtful (unclear, or pure gaps with a heavy-volume reading)

| symbol | time | ratio | nearest_split | split_dist | gap_share_of_move | range_vs_prior20 | tickvol_ratio_bar | h1_same_step | class |
|---|---|---|---|---|---|---|---|---|---|
| CZR.US | 2020-07-21 | 3.078 | 3 | 0.0261 | 1.025 | 2.296 |  | 1 | unclear |
| ISRG.US | 2021-10-05 | 0.3428 | 0.3333 | 0.02847 | 1.012 | 1.55 | 0.8662 | 1 | unclear |
| NVDA.US | 2008-07-03 | 0.6889 | 0.6667 | 0.03333 | 0.9148 | 1.613 | 0.8522 |  | unclear |
| TMUS.US | 2013-05-01 | 0.6976 | 0.6667 | 0.04645 | 1.046 | 2.091 | 1.789 |  | unclear |
| C.US | 2008-11-24 | 1.578 | 1.5 | 0.05217 | 1.062 | 1.675 | 1.21 |  | unclear |
| NFLX.US | 2013-01-24 | 1.419 | 1.5 | 0.05405 | 0.889 | 1.744 | 4.098 |  | unclear |
| NVDA.US | 2000-03-07 | 1.417 | 1.5 | 0.05556 | 0.8259 | 2.118 | 3.893 |  | unclear |
| GAW.GB | 2018-07-11 | 6.552 | 7 | 0.06393 | 1.003 | 0.9399 | 1.038 | 1 | unclear |
| AMD.US | 1992-06-18 | 0.6207 | 0.6667 | 0.06897 | 0.9722 | 2.994 | 2.128 |  | unclear |
| C.US | 2009-02-27 | 0.6098 | 0.6667 | 0.08537 | 0.9207 | 2.605 | 1.723 |  | unclear |

Also doubtful as a class: GME.US January to March 2021 (13 moves, several reverted by half within 5 closes, volumes 20 to 90 times normal) and PCG.US 2020-03-09/10 (-70% then +227%, volume not available): the 'reverting error' label there describes the pattern, not a proven error; GAW.GB 2018-07-09 to 11 (0.154 then 6.55, volume nearly zero) looks like a bad price for two days.

## 3. Counts and history lost

Share instruments with at least one split-like gap in discovery: 2 series (2 plain: CSX.US, GOOGL.US; no `-24` copy of CSX or GOOGL is flagged; I did not check why).

History lost on D1 (all 559,497 discovery bars of the share series): R-a (start after the last split-like gap): of 559497 bars = 0.28%; R-b (start after the last move of any kind with ratio <= 0.70 or >= 1.40): of 559497 bars = 7.21%.
R-a cuts 2 instruments (median 52% of their history; GOOGL.US loses 1445 bars), R-b cuts 41 instruments (median 30%); no instrument has fewer than 50 bars left under either.

| key | note |
|---|---|
| R-a|long|share_de | of 39252 bars = 0.00%; instruments cut 0 of 13; below 50 left 0 |
| R-a|long|share_uk | of 85567 bars = 0.00%; instruments cut 0 of 24; below 50 left 0 |
| R-a|long|share_us | of 191757 bars = 0.75%; instruments cut 1 of 56; below 50 left 0 |
| R-a|recent|share_au | of 22786 bars = 0.00%; instruments cut 0 of 45; below 50 left 0 |
| R-a|recent|share_de | of 3809 bars = 0.00%; instruments cut 0 of 11; below 50 left 0 |
| R-a|recent|share_europe_other | of 8862 bars = 0.00%; instruments cut 0 of 9; below 50 left 0 |
| R-a|recent|share_uk | of 24313 bars = 0.00%; instruments cut 0 of 81; below 50 left 0 |
| R-a|recent|share_us | of 183151 bars = 0.07%; instruments cut 1 of 478; below 50 left 0 |
| R-b|long|share_de | of 39252 bars = 2.42%; instruments cut 2 of 13; below 50 left 0 |
| R-b|long|share_uk | of 85567 bars = 16.64%; instruments cut 7 of 24; below 50 left 0 |
| R-b|long|share_us | of 191757 bars = 11.57%; instruments cut 11 of 56; below 50 left 0 |
| R-b|recent|share_au | of 22786 bars = 0.00%; instruments cut 0 of 45; below 50 left 0 |
| R-b|recent|share_de | of 3809 bars = 0.00%; instruments cut 0 of 11; below 50 left 0 |
| R-b|recent|share_europe_other | of 8862 bars = 8.72%; instruments cut 1 of 9; below 50 left 0 |
| R-b|recent|share_uk | of 24313 bars = 0.02%; instruments cut 1 of 81; below 50 left 0 |
| R-b|recent|share_us | of 183151 bars = 1.18%; instruments cut 19 of 478; below 50 left 0 |

Stage-1 share cells (n_bars from `s1_cells.csv`, history lost computed on the cell members, `-24` copies in the cell rule left out):

| tf | track | group | n_instruments | n_bars | split_like_instruments | bars_lost_Ra | share_lost_Ra | flagged_instruments | bars_lost_Rb | share_lost_Rb |
|---|---|---|---|---|---|---|---|---|---|---|
| H4 | recent | share_us | 146 | 156638 | CSX.US | 580 | 0.003703 | CSX.US;CZR.US;EVRG.US;GME.US;ISRG.US;PZZA.US;UBER.US;W.US;ZM.US | 4444 | 0.02837 |
| D1 | recent | share_us | 262 | 97865 | CSX.US | 123 | 0.001257 | CSX.US;CZR.US;EVRG.US;FANG.US;GME.US;ISRG.US;PTEN.US;PZZA.US;UBER.US;W.US;ZM.US | 1226 | 0.01253 |
| D1 | recent | share_au | 33 | 16746 |  | 0 | 0 |  | 0 | 0 |
| D1 | recent | share_uk | 33 | 9263 |  | 0 | 0 | MCG.GB | 5 | 0.0005398 |
| H4 | recent | share_au | 10 | 10354 |  | 0 | 0 |  | 0 | 0 |
| H4 | recent | share_europe_other | 7 | 17898 |  | 0 | 0 | NOKIA.FI | 457 | 0.02553 |
| H4 | long | share_us | 5 | 10801 |  | 0 | 0 | C.US | 0 | 0 |
| D1 | long | share_us | 7 | 21342 |  | 0 | 0 | C.US | 4830 | 0.2263 |
| D1 | recent | share_europe_other | 8 | 7838 |  | 0 | 0 | NOKIA.FI | 773 | 0.09862 |
| D1 | recent | share_de | 7 | 2789 |  | 0 | 0 |  | 0 | 0 |

Earlier results touched: D1 recent:share_us (cell of the two P3-0050 survivors and of the D1 recent US share results of later stages) contains CSX.US and ISRG.US-type steps: R-a removes 123 bars of 97,865 (0.1%) in that cell, R-b 1,226 (1.3%, 11 instruments); H4 recent:share_us 580 bars (0.4%) under R-a, 4,444 (2.8%) under R-b. D1 long:share_us (stage-1 survivors, 20 of the 56): no instrument has a split-like gap under the strict rule; under R-b one instrument (C.US) loses 4,830 of the cell's 21,342 bars (22.6%). The strict split-like rule touches no other cell. Which specific P3-0050 survivor definitions use CSX.US is not determined here (no trade-level data was read).

## 4. Recommendation

Prefer R-a, but with a looser test than the strict one: use the pure-gap test with a 3% tolerance (4 cases) or review the 7 cases at 5%. Reasons: R-b removes 7.2% of all share history (11.6% in long US shares, 16.6% in long UK shares, 22.6% of the D1 long:share_us cell) because it also cuts at real earnings crashes and the 2020 March and January 2021 squeezes, i.e. it discards real moves that a strategy has to survive; R-a changes 0.28% of history, touches only true steps (every near-split case also shows the step in H1 and H4 at the same time) and keeps the volatility regime intact. R-b is simpler to state but is a data-snooping-prone rule: it removes the largest real moves. Open: whether non-split level steps (CZR symbol change, EVRG -41%) should count; they are pure gaps at no simple ratio and I could not tell them from earnings gaps with these data.

## Could not verify

- Whether a given step is a corporate action: no corporate-action file is in the export; ISRG, CSX, GOOGL being splits is from my general knowledge, not from the data.
- Tick volume is missing for some early recent-track bars (NaN ratios); volume of -24 copies equals the plain series where listed.
- The scan sees only discovery bars (recent track to 2021-12-31, long track to 2018-12-31): later steps (confirmation, validation) were not read, so a rule chosen now says nothing about them.
- ETFs (`etf_us`) and crypto are not in this share scan; forex/index/commodity D1 only for part 1 (D-051 groups of the §3o builder).
