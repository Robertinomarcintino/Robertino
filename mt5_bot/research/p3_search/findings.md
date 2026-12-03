# Phase 3 discovery search, stage 1 (condition scan): findings

DISCOVERY data only (long track to 2018-12-31, recent track to 2021-12-31), enforced per instrument by `dataloader.load_bars(..., period="discovery")`. Run **P3-0020**, data hash `8c1cdac9326c644a`, cost model `cm-mt5-0.1`. Every number below is read from `tables/*.csv` by `make_findings.py`; each table file carries run ID, data hash and date range in its first line. Nothing here is a recommendation to trade.

**N.** This run evaluated **28,334 definitions** (28,318 single-condition definitions of stage 1a, 16 gradient-boosting models of stage 1c). Stage 1b re-uses 1a definitions and adds no variant. They are in `reports/registry_mining_stage1.csv.gz` (one row each, same columns as `registry.csv`, family `mining_s1`; `n_trades` = number of events pooled over parts A and B; for 1c rows, number of part-A training events). One summary row `MINING-S1:P3-0020` was appended to `reports/registry.csv`; its `n_trades` column holds the number of definitions (28,334), **not** a trade count. N before this run: 163 (per the lead). **Cumulative N = 163 + 28,334 = 28,497** (budget 200,000). To recompute N from the registry: count rows of `registry.csv` that are not `MINING-S1:*` and add the `n_trades` of every `MINING-S1:*` row.

## Counts (the number to read first)

Definition = one (state bin, direction, exit, cell). Passed A: part-A mean R > 0, weekly clustered t >= 3.0, n >= 300 events (>= 100 on D1), positive in >= 60% of the instruments. Survivor: passed A and, on part B, mean R > 0, weekly t >= 2.0, positive in >= 60% of instruments. Expected by chance: tested x 0.00135 (pass A), then that x 0.023 (survive). The chance figures ignore the extra conditions (n, 60% breadth), so they overstate what pure noise would give; they also assume independent tests, which these are not (all bins of a cell share the same price paths and, more important, the same market drift).

| tf | track | group | tested | passed_A | survivors | expected_pass_A_by_chance | expected_survivors_by_chance |
|---|---|---|---|---|---|---|---|
| D1 | long | commodity | 1110 | 30 | 2 | 1.500 | 0.034 |
| D1 | long | etf_us | 1110 | 4 | 0 | 1.500 | 0.034 |
| D1 | long | fx_cross | 1110 | 1 | 0 | 1.500 | 0.034 |
| D1 | long | fx_exotic | 1110 | 12 | 0 | 1.500 | 0.034 |
| D1 | long | fx_major_minor | 1110 | 6 | 0 | 1.500 | 0.034 |
| D1 | long | index | 1110 | 1 | 0 | 1.500 | 0.034 |
| D1 | long | share_us | 1110 | 33 | 20 | 1.500 | 0.034 |
| D1 | recent | commodity | 1070 | 0 | 0 | 1.440 | 0.033 |
| D1 | recent | crypto | 1102 | 36 | 34 | 1.490 | 0.034 |
| D1 | recent | etf_us | 680 | 0 | 0 | 0.920 | 0.021 |
| D1 | recent | share_au | 174 | 0 | 0 | 0.230 | 0.005 |
| D1 | recent | share_de | 1096 | 0 | 0 | 1.480 | 0.034 |
| D1 | recent | share_europe_other | 1066 | 0 | 0 | 1.440 | 0.033 |
| D1 | recent | share_uk | 156 | 0 | 0 | 0.210 | 0.005 |
| D1 | recent | share_us | 1096 | 39 | 0 | 1.480 | 0.034 |
| H1 | long | fx_cross | 1248 | 0 | 0 | 1.680 | 0.039 |
| H1 | long | fx_major_minor | 1248 | 0 | 0 | 1.680 | 0.039 |
| H1 | long | index | 1248 | 1 | 0 | 1.680 | 0.039 |
| H4 | long | etf_us | 164 | 0 | 0 | 0.220 | 0.005 |
| H4 | long | fx_cross | 1140 | 0 | 0 | 1.540 | 0.035 |
| H4 | long | fx_major_minor | 1140 | 0 | 0 | 1.540 | 0.035 |
| H4 | long | index | 1140 | 19 | 0 | 1.540 | 0.035 |
| H4 | long | share_us | 1134 | 0 | 0 | 1.530 | 0.035 |
| H4 | recent | commodity | 1140 | 0 | 0 | 1.540 | 0.035 |
| H4 | recent | etf_us | 1134 | 12 | 0 | 1.530 | 0.035 |
| H4 | recent | share_au | 1104 | 0 | 0 | 1.490 | 0.034 |
| H4 | recent | share_europe_other | 1134 | 0 | 0 | 1.530 | 0.035 |
| H4 | recent | share_us | 1134 | 9 | 0 | 1.530 | 0.035 |
| ALL | ALL | ALL | 28318 | 203 | 56 | 38.230 | 0.879 |
| D1 | ALL | ALL | 14210 | 162 | 56 | 19.180 | 0.441 |
| H1 | ALL | ALL | 3744 | 1 | 0 | 5.050 | 0.116 |
| H4 | ALL | ALL | 10364 | 40 | 0 | 13.990 | 0.322 |

Overall: 28,318 tested, **203 passed A** (38.2 expected by chance alone), **56 survivors** (0.88 expected by chance). All 56 survivors are long entries on D1 in three kinds of cell (US shares long track, crypto recent track, commodities long track). The excess over chance is real in the counts but is explained by market drift, see the survivor section. No H1 definition survived (1 of 3,744 passed A); no H4 definition survived (40 of 10,364 passed A, 14.0 expected by chance).

Cells, boundaries, event counts, 1b / 1c sizes (one row per cell used). `h1_skipped_share` is the share of H1 bars skipped as entry bars by the spread test (hour median > 2 x all-hours median).

| tf | track | group | n_instruments | n_bars | boundary_date | boundary_rule | share_bars_before_fixed_date | share_bars_before_boundary | events_A_T32_long | events_B_T32_long | h1_skipped_share | n_passA | n_1b | ml_note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | commodity | 10 | 21492 | 2015-09-01 | quantile | 0.308 | 0.602 | 12576 | 8252 |  | 30 | 30 | events in part A 7942 < 20000 |
| D1 | long | etf_us | 7 | 23881 | 2013-01-01 | fixed | 0.557 | 0.557 | 13000 | 10352 |  | 4 | 4 | events in part A 9507 < 20000 |
| D1 | long | fx_cross | 10 | 60213 | 2013-01-01 | fixed | 0.717 | 0.717 | 42703 | 16756 |  | 1 | 1 | fitted |
| D1 | long | fx_exotic | 23 | 46664 | 2016-02-01 | quantile | 0.292 | 0.603 | 27250 | 17805 |  | 12 | 12 | events in part A 18291 < 20000 |
| D1 | long | fx_major_minor | 18 | 103530 | 2013-01-01 | fixed | 0.705 | 0.705 | 72242 | 30009 |  | 6 | 6 | fitted |
| D1 | long | index | 14 | 35096 | 2013-01-01 | fixed | 0.407 | 0.407 | 13838 | 20297 |  | 1 | 1 | events in part A 8848 < 20000 |
| D1 | long | share_us | 7 | 21342 | 2013-01-01 | fixed | 0.551 | 0.551 | 11537 | 9330 |  | 33 | 33 | events in part A 9042 < 20000 |
| D1 | recent | commodity | 12 | 9925 | 2020-01-01 | fixed | 0.460 | 0.460 | 4160 | 4929 |  | 0 | 0 | events in part A 0 < 20000 |
| D1 | recent | crypto | 5 | 4804 | 2020-12-01 | quantile | 0.390 | 0.607 | 2743 | 1713 |  | 36 | 36 | events in part A 888 < 20000 |
| D1 | recent | etf_us | 18 | 10772 | 2021-02-01 | quantile | 0.255 | 0.612 | 6043 | 3619 |  | 0 | 0 | events in part A 26 < 20000 |
| D1 | recent | share_au | 33 | 16746 | 2021-04-01 | quantile | 0.000 | 0.622 | 8992 | 5305 |  | 0 | 0 | events in part A 0 < 20000 |
| D1 | recent | share_de | 7 | 2789 | 2021-06-01 | quantile | 0.271 | 0.620 | 1468 | 842 |  | 0 | 0 | events in part A 586 < 20000 |
| D1 | recent | share_europe_other | 8 | 7838 | 2020-01-01 | fixed | 0.480 | 0.480 | 3427 | 3825 |  | 0 | 0 | events in part A 0 < 20000 |
| D1 | recent | share_uk | 33 | 9263 | 2021-08-01 | quantile | 0.000 | 0.619 | 4534 | 2508 |  | 0 | 0 | events in part A 0 < 20000 |
| D1 | recent | share_us | 262 | 97865 | 2021-07-01 | quantile | 0.012 | 0.657 | 53761 | 25421 |  | 39 | 39 | events in part A 863 < 20000 |
| H1 | long | fx_cross | 10 | 1022629 | 2013-01-01 | fixed | 0.637 | 0.637 | 629654 | 357586 | 0.034 | 0 | 0 | fitted |
| H1 | long | fx_major_minor | 18 | 1690760 | 2013-01-01 | fixed | 0.605 | 0.605 | 964202 | 632704 | 0.055 | 0 | 0 | fitted |
| H1 | long | index | 9 | 114834 | 2017-12-01 | quantile | 0.000 | 0.625 | 69003 | 41959 | 0.029 | 1 | 1 | fitted |
| H4 | long | etf_us | 6 | 2502 | 2018-09-01 | quantile | 0.000 | 0.602 | 1254 | 810 |  | 0 | 0 | events in part A 0 < 20000 |
| H4 | long | fx_cross | 10 | 261527 | 2013-01-01 | fixed | 0.638 | 0.638 | 166537 | 94254 |  | 0 | 0 | fitted |
| H4 | long | fx_major_minor | 18 | 431868 | 2013-01-01 | fixed | 0.606 | 0.606 | 261126 | 169453 |  | 0 | 0 | fitted |
| H4 | long | index | 10 | 36462 | 2017-12-01 | quantile | 0.000 | 0.614 | 22076 | 13727 |  | 19 | 19 | events in part A 18084 < 20000 |
| H4 | long | share_us | 5 | 10801 | 2016-12-01 | quantile | 0.392 | 0.603 | 6464 | 4056 |  | 0 | 0 | events in part A 5965 < 20000 |
| H4 | recent | commodity | 6 | 22637 | 2021-01-01 | quantile | 0.317 | 0.626 | 13878 | 8288 |  | 0 | 0 | events in part A 10884 < 20000 |
| H4 | recent | etf_us | 10 | 15876 | 2021-03-01 | quantile | 0.228 | 0.625 | 9656 | 5638 |  | 12 | 12 | events in part A 5220 < 20000 |
| H4 | recent | share_au | 10 | 10354 | 2021-06-01 | quantile | 0.000 | 0.627 | 6057 | 3554 |  | 0 | 0 | events in part A 1067 < 20000 |
| H4 | recent | share_europe_other | 7 | 17898 | 2020-01-01 | fixed | 0.437 | 0.437 | 7528 | 9837 |  | 0 | 0 | events in part A 4534 < 20000 |
| H4 | recent | share_us | 146 | 156638 | 2021-05-01 | quantile | 0.046 | 0.642 | 94548 | 51568 |  | 9 | 9 | fitted |

Cells and instruments left out by correction D-034 (also in `tables/s1_excluded_instruments_and_cells.csv`):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H1 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H1 |
| H4 | long | index | US500 | NoHistory (D-034): no qualifying year for US500 on H4 |
| H4 | long | commodity | Copper | NoHistory (D-034): no qualifying year for Copper on H4 |
| H4 | long | commodity | Soybeans | NoHistory (D-034): no qualifying year for Soybeans on H4 |
| H4 | long | commodity | Wheat | NoHistory (D-034): no qualifying year for Wheat on H4 |
| H4 | long | commodity | (cell) | cell dropped (D-034): 4 instruments left, minimum 5 |
| H4 | long | crypto | BTCAUD | NoHistory (D-034): no qualifying year for BTCAUD on H4 |
| H4 | long | crypto | BTCEUR | NoHistory (D-034): no qualifying year for BTCEUR on H4 |
| H4 | long | crypto | ETHEUR | NoHistory (D-034): no qualifying year for ETHEUR on H4 |
| H4 | long | crypto | ETHGBP | NoHistory (D-034): no qualifying year for ETHGBP on H4 |
| H4 | long | crypto | (cell) | cell dropped (D-034): 1 instruments left, minimum 5 |
| H4 | recent | crypto | ETCUSD | NoHistory (D-034): no qualifying year for ETCUSD on H4 |
| H4 | recent | crypto | ETHAUD | NoHistory (D-034): no qualifying year for ETHAUD on H4 |
| H4 | recent | crypto | (cell) | cell dropped (D-034): 3 instruments left, minimum 5 |

"-24" copies left out because their base symbol is in the same cell:

| tf | track | group | symbol |
|---|---|---|---|
| H4 | recent | share_us | BABA.US-24 |
| H4 | recent | share_us | BIDU.US-24 |
| H4 | recent | share_us | GME.US-24 |
| D1 | recent | share_us | ADBE.US-24 |
| D1 | recent | share_us | BABA.US-24 |
| D1 | recent | share_us | BIDU.US-24 |
| D1 | recent | share_us | GME.US-24 |
| D1 | recent | share_us | GOOG.US-24 |
| D1 | recent | share_us | INTC.US-24 |
| D1 | recent | share_us | JNJ.US-24 |
| D1 | recent | share_us | KO.US-24 |
| D1 | recent | share_us | MSFT.US-24 |
| D1 | recent | share_us | UBER.US-24 |
| D1 | recent | share_us | UNH.US-24 |
| D1 | long | share_us | PYPL.US-24 |

Of 766 instrument-timeframe units in the brief's universe, 732 entered the scan. Three cells were dropped (H4 long commodity with 4 instruments left, H4 long crypto with 1, H4 recent crypto with 3). H1 has 3 cells (long fx_major_minor, fx_cross, index; index lost US500, whose H1 file holds daily bars).

## Harness conventions (D-031, D-034) and limits

1. **History start (D-034 replaces D-031 (1)).** H1 and H4: first calendar year with >= 1,000 H1 bars and at least half of the steps between consecutive bars in that year exactly 3,600 s; none in discovery: left out of H1 and H4 (table above). D1: first calendar year with >= 200 D1 bars and fewer than 5% with high = low; none: left out of D1.
2. **Inner split (D-034).** Per cell the A/B boundary is 2013-01-01 (long) or 2020-01-01 (recent) if 40-80% of the cell's bars lie before it; otherwise the time below which 60% of the cell's bars lie, moved to the first day of the next calendar month (part B starts there). The boundary used is in the cells table. Of 28 cells, 12 kept the fixed date; 16 used the 60% rule. The 1c purge (64 bars) applies at whatever boundary was used.
3. **"-24" symbols** are left out when the base symbol is in the same cell (list above).
4. **Entry cost (D-031 (2)).** H4 and D1: the spread of every bar is the median spread of the first hour at or after the bar's open whose median is <= 2 x the instrument's all-hours median (`SpreadTable.overall`); the entry price stays the bar open. H1: the bar's own hour spread; a signal whose entry bar (i+1) falls in an hour that fails the test is not taken (outcome NaN, so the state is evaluated and the entry skipped, in both the event study and the unconditional base). The share of H1 bars so skipped is in the cells table (3-5% per H1 cell). Where an instrument's all-hours median is 0 points only hours with median 0 pass; this rule is kept as written. H4/D1 entries are then charged the spread of the first passing hour (0 points for such instruments) plus commission.
5. **Commission** from `commission_published.csv` (NaN = spread only = 0).
6. **No overnight financing (swap).** The screening engine charges none. This flatters every long hold, above all CH3 on D1 (up to 256 days) and T32 on D1 (up to 32 days). Every survivor must be re-run in the event simulator with financing before it means anything. All 56 survivors are long D1 trades held for weeks to months.
7. **Costs on exits.** The same per-bar effective spread array is used for exit fills, not only for entries (the engine takes one spread array); this keeps short exits off the rollover-hour spread on H4/D1.

Binning of every state feature (continuous: causal rolling rank over the previous 2,000 bars of the instrument, window ends at the current bar, NaN until 500 values; low < 1/3, mid, high > 2/3; discrete: own values). `how` is excluded from the states; 60 features, 211 bins in total.

| feature | kind | n_bins | bins | rule |
|---|---|---|---|---|
| A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ret1_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ret4_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ret16_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ret64_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| tr_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| rv_ratio_20_120 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| A_pct120 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| A_pct500 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| bb_width_pct120 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| bb_z | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| er10 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| er40 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| adx14 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| plus_di14 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| minus_di14 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_hh20_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_ll20_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| range_pos20 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_hh20 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_ll20 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_hh55_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_ll55_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| range_pos55 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_hh55 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_ll55 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_hh250_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| dist_ll250_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| range_pos250 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_hh250 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| since_ll250 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ema20_slope_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ema50_slope_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ema200_slope_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| ema_agree | discrete | 7 | -3,-2,-1,+0,+1,+2,+3 | own value -3..+3 |
| consec_up | discrete | 6 | 0,1,2,3,4,5+ | own value, capped: 0,1,2,3,4,5+ |
| consec_dn | discrete | 6 | 0,1,2,3,4,5+ | own value, capped: 0,1,2,3,4,5+ |
| body_share | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| upper_wick_share | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| lower_wick_share | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| inside_bar | discrete | 2 | 0,1 | own value 0/1 |
| outside_bar | discrete | 2 | 0,1 | own value 0/1 |
| gap_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| vol_ratio20 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| vol_ratio_how60 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| hour | discrete | 24 | h00,h01,h02,h03,h04,h05,h06,h07,h08,h09,h10,h11,h12,h13,h14,h15,h16,h17,h18,h19,h20,h21,h22,h23 | own value 0..23 (server time) |
| weekday | discrete | 5 | Mon,Tue,Wed,Thu,Fri | own value 0..4 (Mon..Fri; other days not a state) |
| pd_high_dist_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| pd_low_dist_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| pd_close_dist_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf4_ret4_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf4_ema20_slope_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf4_close_vs_ema20_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf4_er10 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf4_adx14 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf24_ret4_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf24_ema20_slope_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf24_close_vs_ema20_A | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf24_er10 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |
| htf24_adx14 | continuous | 3 | low,mid,high | causal rolling percentile rank over the trailing 2000 bars (incl. current), NaN until 500 values; low < 1/3 <= mid <= 2/3 < high |

Statistic definitions. Events = every bar in the state with a finite outcome (entry next bar open). Mean R is pooled over the cell's instruments, after costs. Weekly clustered t: events of the cell are grouped by ISO week of the entry bar, S_w = sum of R in week w, W = number of weeks with at least one event, t = mean(S_w) / (sd(S_w, ddof 1) / sqrt(W)); NaN if W < 10. Share positive = share of instruments with at least one event in the state whose mean R is positive. Part A requires the entry AND exit to be before the boundary (the holding period is purged); part B starts at the boundary. Unconditional base = the same statistics over all bars (`tables/s1a_baseline_unconditional.csv`).

## The survivors

Plain reading: a survivor is a state (for example "the previous bar was an inside bar", "Tuesday") in which a long position, held with the stated exit, had a positive average result after costs both before 2013 (or the cell's boundary) and after it, in at least 60% of the cell's instruments, with weekly t >= 3 in the first part and >= 2 in the second. The columns `base_mean_r_A/B` give the average result of buying on every bar of the cell, which is what a state must beat; `excess_r_A/B` is the difference. `trades_*`, `trade_mean_r_*`, `trade_t_B`, `bench_*` come from stage 1b: the same state turned into one-position-at-a-time trades with `screen.trades_from_mask`, and compared with 500 resamples of random entries with the same long/short counts, stop, exit and costs (`bench_mean` = mean of the random resamples, `bench_p95` = their 95th percentile, `bench_pctile` = percent of random resamples below the state's result; seed 20261204).

| tf | track | group | feature | bin_label | direction | exit | n_A | mean_r_A | t_A | share_pos_A | n_B | mean_r_B | t_B | share_pos_B | base_mean_r_A | base_mean_r_B | excess_r_A | excess_r_B | trades_A | trade_mean_r_A | bench_pctile_A | trades_B | trade_mean_r_B | trade_t_B | bench_mean_B | bench_p95_B | bench_pctile_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | commodity | htf24_ema20_slope_A | mid | long | CH3 | 1024 | 0.283 | 3.14 | 0.667 | 1816 | 0.206 | 2.39 | 0.667 | 0.045 | 0.121 | 0.238 | 0.0852 | 46 | 0.644 | 97.4 | 95 | 0.217 | 1.42 | 0.186 | 0.349 | 58.4 |
| D1 | long | commodity | htf4_adx14 | low | long | CH3 | 2851 | 0.323 | 4.44 | 0.625 | 2264 | 0.196 | 2.27 | 0.6 | 0.045 | 0.121 | 0.277 | 0.0749 | 161 | 0.05 | 20 | 134 | 0.0348 | 0.279 | 0.132 | 0.254 | 13.2 |
| D1 | recent | crypto | weekday | Thu | long | CH3 | 484 | 0.873 | 5.64 | 1 | 92 | 2.01 | 4.93 | 1 | 0.788 | 1.86 | 0.085 | 0.148 | 111 | 0.669 | 40.4 | 25 | 1.49 | 3.21 | 1.21 | 1.5 | 93.6 |
| D1 | recent | crypto | weekday | Tue | long | CH3 | 488 | 0.893 | 5.78 | 1 | 92 | 1.93 | 4.81 | 1 | 0.788 | 1.86 | 0.104 | 0.0685 | 106 | 0.551 | 33 | 24 | 1.57 | 3.51 | 1.23 | 1.56 | 95.4 |
| D1 | recent | crypto | hour | h00 | long | CH3 | 2826 | 0.788 | 5.73 | 1 | 593 | 1.86 | 4.66 | 1 | 0.788 | 1.86 | 0 | 0 | 123 | 0.564 | 92.7 | 42 | 0.651 | 1.95 | 0.641 | 0.664 | 69.1 |
| D1 | recent | crypto | outside_bar | 0 | long | CH3 | 2561 | 0.783 | 5.64 | 1 | 540 | 1.88 | 4.64 | 1 | 0.788 | 1.86 | -0.00555 | 0.0216 | 121 | 0.585 | 97.4 | 41 | 0.677 | 2.03 | 0.656 | 0.698 | 64.2 |
| D1 | recent | crypto | inside_bar | 0 | long | CH3 | 2194 | 0.781 | 5.55 | 1 | 489 | 1.99 | 4.54 | 1 | 0.788 | 1.86 | -0.00767 | 0.131 | 123 | 0.549 | 73.4 | 41 | 0.673 | 1.98 | 0.645 | 0.7 | 47.4 |
| D1 | recent | crypto | weekday | Fri | long | CH3 | 485 | 0.869 | 5.65 | 1 | 86 | 1.83 | 4.46 | 1 | 0.788 | 1.86 | 0.0805 | -0.0354 | 105 | 0.564 | 50.6 | 21 | 1.41 | 2.96 | 1.38 | 1.79 | 49.6 |
| D1 | recent | crypto | weekday | Wed | long | CH3 | 482 | 0.722 | 4.83 | 1 | 93 | 1.84 | 4.43 | 1 | 0.788 | 1.86 | -0.0668 | -0.0237 | 113 | 0.499 | 16.2 | 25 | 1.41 | 3.07 | 1.17 | 1.48 | 88 |
| D1 | recent | crypto | consec_up | 1 | long | CH3 | 758 | 0.763 | 5.41 | 1 | 154 | 1.92 | 4.41 | 1 | 0.788 | 1.86 | -0.025 | 0.0625 | 111 | 0.556 | 19.8 | 25 | 1.48 | 3.3 | 1.17 | 1.48 | 94.4 |
| D1 | recent | crypto | weekday | Mon | long | CH3 | 485 | 0.915 | 5.71 | 1 | 94 | 1.78 | 4.21 | 1 | 0.788 | 1.86 | 0.126 | -0.0856 | 104 | 0.624 | 32.6 | 33 | 0.887 | 2.38 | 0.785 | 0.991 | 71.6 |
| D1 | recent | crypto | consec_dn | 0 | long | CH3 | 1420 | 0.739 | 5.25 | 1 | 350 | 1.78 | 4.17 | 1 | 0.788 | 1.86 | -0.0491 | -0.0833 | 112 | 0.563 | 23 | 29 | 1.19 | 2.91 | 0.962 | 1.22 | 92.8 |
| D1 | recent | crypto | consec_dn | 3 | long | CH3 | 161 | 1.17 | 4.36 | 1 | 20 | 1.83 | 4.14 | 1 | 0.788 | 1.86 | 0.385 | -0.0315 | 76 | 0.628 | 50.2 | 15 | 1.51 | 2.63 | 1.54 | 2.26 | 47.8 |
| D1 | recent | crypto | consec_up | 0 | long | CH3 | 1423 | 0.829 | 5.58 | 1 | 243 | 1.98 | 4.01 | 1 | 0.788 | 1.86 | 0.0406 | 0.12 | 123 | 0.559 | 87.4 | 37 | 0.761 | 2.12 | 0.687 | 0.83 | 67.2 |
| D1 | recent | crypto | consec_up | 2 | long | CH3 | 347 | 0.744 | 4.37 | 1 | 84 | 1.66 | 3.84 | 1 | 0.788 | 1.86 | -0.0447 | -0.206 | 98 | 0.614 | 63.4 | 23 | 1.67 | 3.22 | 1.25 | 1.64 | 96.4 |
| D1 | recent | crypto | consec_dn | 1 | long | CH3 | 762 | 0.753 | 5.3 | 1 | 156 | 1.84 | 3.74 | 1 | 0.788 | 1.86 | -0.0351 | -0.0176 | 112 | 0.615 | 7.4 | 32 | 0.85 | 2.16 | 0.785 | 0.99 | 60.4 |
| D1 | recent | crypto | ema_agree | +3 | long | CH3 | 549 | 0.651 | 3.22 | 0.75 | 370 | 1.41 | 3.69 | 1 | 0.788 | 1.86 | -0.138 | -0.449 | 54 | 0.276 | 5.8 | 37 | 0.587 | 1.69 | 0.671 | 0.693 | 0.6 |
| D1 | recent | crypto | consec_up | 3 | long | CH3 | 171 | 0.839 | 3.17 | 1 | 47 | 1.87 | 3.44 | 1 | 0.788 | 1.86 | 0.0508 | 0.00975 | 83 | 0.605 | 43.8 | 20 | 1.76 | 3.03 | 1.39 | 1.9 | 86.6 |
| D1 | recent | crypto | inside_bar | 1 | long | CH3 | 632 | 0.815 | 4.97 | 1 | 104 | 1.25 | 3.4 | 1 | 0.788 | 1.86 | 0.0266 | -0.615 | 102 | 0.628 | 57.2 | 28 | 1.09 | 2.77 | 0.991 | 1.27 | 66.2 |
| D1 | recent | crypto | consec_dn | 2 | long | CH3 | 347 | 0.816 | 4.36 | 1 | 60 | 2.46 | 3.22 | 1 | 0.788 | 1.86 | 0.0275 | 0.596 | 102 | 0.627 | 72.8 | 20 | 1.78 | 3.42 | 1.33 | 1.8 | 94.4 |
| D1 | recent | crypto | outside_bar | 1 | long | CH3 | 265 | 0.842 | 4.28 | 1 | 53 | 1.64 | 2.78 | 1 | 0.788 | 1.86 | 0.0536 | -0.22 | 79 | 0.595 | 43 | 22 | 1.55 | 2.57 | 1.32 | 1.74 | 79.4 |
| D1 | recent | crypto | consec_up | 0 | long | T32 | 1383 | 0.828 | 4.22 | 1 | 777 | 0.737 | 3.02 | 1 | 0.814 | 0.849 | 0.0134 | -0.113 | 128 | 0.483 | 9.6 | 74 | 1.02 | 1.86 | 0.747 | 0.965 | 2.6 |
| D1 | recent | crypto | weekday | Tue | long | T32 | 472 | 0.809 | 4 | 1 | 252 | 0.995 | 3.01 | 1 | 0.814 | 0.849 | -0.00517 | 0.146 | 118 | 0.397 | 6.8 | 62 | 1.04 | 2.33 | 0.889 | 1.35 | 68.8 |
| D1 | recent | crypto | weekday | Mon | long | T32 | 467 | 0.878 | 4.12 | 1 | 257 | 0.995 | 2.86 | 1 | 0.814 | 0.849 | 0.0631 | 0.146 | 114 | 0.593 | 75 | 67 | 1.13 | 2.34 | 0.855 | 1.26 | 87.2 |
| D1 | recent | crypto | weekday | Thu | long | T32 | 472 | 0.872 | 4.17 | 1 | 253 | 0.88 | 2.86 | 1 | 0.814 | 0.849 | 0.0573 | 0.0311 | 114 | 0.735 | 98.2 | 64 | 1.2 | 2.28 | 0.839 | 1.31 | 89 |
| D1 | recent | crypto | inside_bar | 0 | long | T32 | 2124 | 0.801 | 3.98 | 1 | 1425 | 0.938 | 2.77 | 1 | 0.814 | 0.849 | -0.0132 | 0.0882 | 129 | 0.435 | 10.8 | 76 | 0.665 | 2.36 | 0.743 | 1.09 | 25.8 |
| D1 | recent | crypto | consec_dn | 2 | long | T32 | 339 | 0.85 | 3.46 | 1 | 212 | 0.788 | 2.73 | 1 | 0.814 | 0.849 | 0.0357 | -0.0612 | 105 | 0.774 | 94.4 | 56 | 1.12 | 2.06 | 0.874 | 1.38 | 78.2 |
| D1 | recent | crypto | weekday | Wed | long | T32 | 465 | 0.652 | 3.54 | 1 | 253 | 0.916 | 2.72 | 1 | 0.814 | 0.849 | -0.163 | 0.067 | 111 | 0.677 | 90.4 | 62 | 1.38 | 2.25 | 0.861 | 1.34 | 96.6 |
| D1 | recent | crypto | hour | h00 | long | T32 | 2743 | 0.814 | 4.18 | 1 | 1713 | 0.849 | 2.69 | 1 | 0.814 | 0.849 | 0 | 0 | 129 | 0.462 | 59 | 75 | 0.638 | 2.49 | 0.749 | 1.09 | 28.2 |
| D1 | recent | crypto | outside_bar | 0 | long | T32 | 2489 | 0.824 | 4.13 | 1 | 1565 | 0.862 | 2.68 | 1 | 0.814 | 0.849 | 0.0099 | 0.0127 | 124 | 0.575 | 30.6 | 72 | 0.728 | 2.54 | 0.772 | 1.15 | 52 |
| D1 | recent | crypto | consec_dn | 1 | long | T32 | 738 | 0.778 | 3.8 | 1 | 442 | 0.745 | 2.62 | 1 | 0.814 | 0.849 | -0.0368 | -0.104 | 122 | 0.669 | 7.8 | 69 | 1.08 | 1.84 | 0.83 | 1.16 | 17.4 |
| D1 | recent | crypto | weekday | Fri | long | T32 | 470 | 0.821 | 3.96 | 1 | 247 | 0.783 | 2.47 | 1 | 0.814 | 0.849 | 0.00613 | -0.0664 | 107 | 0.65 | 76.8 | 64 | 1.04 | 1.91 | 0.838 | 1.28 | 76 |
| D1 | recent | crypto | consec_up | 1 | long | T32 | 735 | 0.761 | 3.9 | 1 | 444 | 0.739 | 2.38 | 1 | 0.814 | 0.849 | -0.0532 | -0.11 | 121 | 0.478 | 26 | 75 | 1.18 | 1.58 | 0.744 | 1.15 | 19.8 |
| D1 | recent | crypto | consec_dn | 0 | long | T32 | 1377 | 0.797 | 3.69 | 1 | 936 | 0.943 | 2.25 | 1 | 0.814 | 0.849 | -0.0173 | 0.0936 | 124 | 0.486 | 17 | 73 | 0.787 | 1.96 | 0.76 | 1.18 | 13.6 |
| D1 | recent | crypto | consec_up | 2 | long | T32 | 339 | 1.03 | 3.52 | 1 | 230 | 0.866 | 2.23 | 1 | 0.814 | 0.849 | 0.215 | 0.0171 | 106 | 0.694 | 83.2 | 62 | 1.06 | 2.33 | 0.829 | 1.26 | 78 |
| D1 | recent | crypto | consec_dn | 3 | long | T32 | 158 | 1.01 | 3.35 | 1 | 84 | 0.551 | 2.08 | 1 | 0.814 | 0.849 | 0.2 | -0.299 | 80 | 0.527 | 24.8 | 41 | 0.618 | 2.05 | 0.756 | 1.5 | 41.4 |
| D1 | long | share_us | range_pos20 | mid | long | CH3 | 3061 | 0.156 | 3.06 | 0.6 | 2319 | 0.326 | 3.75 | 0.667 | 0.0257 | 0.3 | 0.13 | 0.0266 | 319 | 0.0668 | 68.2 | 232 | 0.289 | 2.29 | 0.274 | 0.369 | 57.8 |
| D1 | long | share_us | dist_hh20_A | mid | long | CH3 | 3172 | 0.165 | 3.25 | 0.6 | 2284 | 0.338 | 3.59 | 0.667 | 0.0257 | 0.3 | 0.139 | 0.0381 | 314 | 0.0449 | 51.8 | 224 | 0.284 | 2.27 | 0.276 | 0.367 | 54 |
| D1 | long | share_us | minus_di14 | mid | long | T32 | 3025 | 0.21 | 3.67 | 0.8 | 2707 | 0.31 | 4.25 | 0.857 | 0.0965 | 0.265 | 0.113 | 0.0448 | 300 | 0.0944 | 60.6 | 284 | 0.235 | 2.35 | 0.255 | 0.358 | 35.2 |
| D1 | long | share_us | since_ll55 | mid | long | T32 | 2971 | 0.193 | 3.14 | 0.8 | 2835 | 0.357 | 4.23 | 0.714 | 0.0965 | 0.265 | 0.0962 | 0.0915 | 248 | 0.15 | 78.2 | 225 | 0.423 | 3.35 | 0.247 | 0.369 | 98.2 |
| D1 | long | share_us | pd_high_dist_A | mid | long | T32 | 3046 | 0.15 | 3.13 | 0.6 | 2797 | 0.239 | 4.11 | 0.714 | 0.0965 | 0.265 | 0.0537 | -0.0263 | 388 | 0.104 | 82.6 | 366 | 0.219 | 2.46 | 0.24 | 0.306 | 30 |
| D1 | long | share_us | er10 | low | long | T32 | 3086 | 0.189 | 3.41 | 0.8 | 2747 | 0.279 | 4.04 | 0.714 | 0.0965 | 0.265 | 0.0925 | 0.0137 | 357 | 0.134 | 91.6 | 334 | 0.25 | 2.58 | 0.235 | 0.311 | 60.8 |
| D1 | long | share_us | since_ll250 | mid | long | T32 | 2741 | 0.242 | 3.83 | 0.6 | 2800 | 0.331 | 4.04 | 0.833 | 0.0965 | 0.265 | 0.146 | 0.0657 | 172 | 0.112 | 44.2 | 179 | 0.268 | 2.03 | 0.26 | 0.432 | 54.8 |
| D1 | long | share_us | ema20_slope_A | mid | long | T32 | 3054 | 0.18 | 3.27 | 0.8 | 2728 | 0.31 | 4.01 | 0.714 | 0.0965 | 0.265 | 0.0838 | 0.0452 | 316 | 0.0858 | 61.8 | 284 | 0.228 | 2.37 | 0.246 | 0.355 | 40.2 |
| D1 | long | share_us | vol_ratio20 | mid | long | T32 | 3029 | 0.149 | 3.15 | 0.6 | 2828 | 0.239 | 3.93 | 0.714 | 0.0965 | 0.265 | 0.0522 | -0.0265 | 394 | 0.0923 | 76 | 359 | 0.259 | 2.82 | 0.227 | 0.296 | 75.8 |
| D1 | long | share_us | dist_hh20_A | mid | long | T32 | 3171 | 0.197 | 3.7 | 0.6 | 2777 | 0.245 | 3.66 | 0.714 | 0.0965 | 0.265 | 0.101 | -0.0204 | 344 | 0.0874 | 55.6 | 311 | 0.16 | 1.71 | 0.243 | 0.333 | 5.6 |
| D1 | long | share_us | range_pos20 | mid | long | T32 | 3055 | 0.203 | 3.83 | 0.8 | 2847 | 0.254 | 3.61 | 0.714 | 0.0965 | 0.265 | 0.106 | -0.011 | 341 | 0.135 | 86.2 | 322 | 0.153 | 1.64 | 0.241 | 0.324 | 4.4 |
| D1 | long | share_us | htf4_ema20_slope_A | mid | long | T32 | 3090 | 0.224 | 3.64 | 0.6 | 2848 | 0.264 | 3.6 | 0.857 | 0.0965 | 0.265 | 0.127 | -0.000837 | 241 | 0.172 | 88.2 | 240 | 0.208 | 1.87 | 0.253 | 0.379 | 27.6 |
| D1 | long | share_us | ema50_slope_A | mid | long | T32 | 3020 | 0.187 | 3.21 | 0.6 | 2798 | 0.243 | 3.36 | 0.857 | 0.0965 | 0.265 | 0.0908 | -0.0226 | 258 | 0.115 | 66.4 | 251 | 0.195 | 1.85 | 0.244 | 0.357 | 25.4 |
| D1 | long | share_us | ema_agree | +1 | long | T32 | 1679 | 0.24 | 3.13 | 0.6 | 1186 | 0.284 | 3.21 | 0.714 | 0.0965 | 0.265 | 0.143 | 0.0185 | 250 | 0.129 | 70.8 | 220 | 0.132 | 1.19 | 0.245 | 0.378 | 7 |
| D1 | long | share_us | htf24_er10 | low | long | T32 | 3141 | 0.277 | 4.12 | 0.8 | 2547 | 0.242 | 3.12 | 0.714 | 0.0965 | 0.265 | 0.181 | -0.0229 | 194 | 0.143 | 62.4 | 168 | 0.169 | 1.31 | 0.258 | 0.424 | 20.8 |
| D1 | long | share_us | htf4_close_vs_ema20_A | mid | long | T32 | 3070 | 0.182 | 3.09 | 0.6 | 2715 | 0.204 | 2.91 | 0.857 | 0.0965 | 0.265 | 0.0851 | -0.0615 | 285 | 0.122 | 71.2 | 253 | 0.157 | 1.54 | 0.245 | 0.362 | 12.2 |
| D1 | long | share_us | er40 | mid | long | T32 | 2953 | 0.186 | 3.42 | 0.6 | 2660 | 0.189 | 2.85 | 0.857 | 0.0965 | 0.265 | 0.0899 | -0.0761 | 357 | 0.106 | 73.4 | 300 | 0.252 | 2.55 | 0.249 | 0.344 | 51.8 |
| D1 | long | share_us | plus_di14 | mid | long | T32 | 2953 | 0.183 | 3.21 | 0.8 | 2820 | 0.197 | 2.82 | 0.714 | 0.0965 | 0.265 | 0.0864 | -0.0682 | 312 | 0.116 | 75.4 | 297 | 0.175 | 1.73 | 0.246 | 0.341 | 10.6 |
| D1 | long | share_us | dist_hh250_A | mid | long | T32 | 2565 | 0.199 | 3.34 | 0.8 | 2364 | 0.15 | 2.17 | 0.667 | 0.0965 | 0.265 | 0.103 | -0.115 | 213 | 0.229 | 92.8 | 204 | 0.297 | 2.4 | 0.249 | 0.39 | 69.8 |
| D1 | long | share_us | ema200_slope_A | mid | long | T32 | 2306 | 0.262 | 3.87 | 0.6 | 2541 | 0.152 | 2.07 | 0.833 | 0.0965 | 0.265 | 0.166 | -0.113 | 183 | 0.238 | 92.2 | 190 | 0.179 | 1.49 | 0.248 | 0.395 | 22.2 |

What the 56 survivors say:

* **They are the market's drift, not conditions.** All 56 are long. Their cells have a positive unconditional long result in part B: US shares D1 long track +0.265 R per T32 trade-event in part B (+0.096 in A); recent-track crypto D1 CH3 +1.86 R in B (+0.79 in A) and T32 +0.85 (+0.81); commodities D1 CH3 +0.12 (+0.045). Buying on every bar of those cells already clears most of the survivor rule. Of the 56, only 19 beat the unconditional base in both parts, 26 beat it in part B and 40 in part A; the median excess is +0.06 R in A and 0.00 R in B (maximum +0.39 in A, +0.60 in B). Many crypto survivors are states that cover most bars (`weekday`, `inside_bar = 0`, `outside_bar = 0`, `consec` values); on D1 `hour` has a single value (h00) and is identical to the base (excess exactly 0), and it appears among the survivors for crypto (CH3 and T32).
* **Crypto, recent track (34 survivors; 19 CH3, 15 T32).** Five instruments, the cell's boundary is 2020-12-01, part A has only 888 events at the T32 floor and part B sits inside the 2021 bull market. The trade-level numbers (1b) are 54-129 trades in A (median 112) and 15-76 in B (median 41); the random-entry resamples have almost the same mean as the state (percentile of random entries in B: 2 of 34 survivors reach the 95th percentile; median trade t in B 2.2-2.8). This is five instruments, one rising market, and very few independent weeks.
* **US shares, long track D1 (20 survivors; 18 T32, 2 CH3).** Seven instruments (the D1 share cell after the "-24" exclusion), boundary 2013-01-01. The states are mostly the middle tercile of a trend or position feature (`since_ll55 mid`, `range_pos20 mid`, `er10 low`, `ema*_slope mid`, ...). Part B base is +0.265 R, so a mean R of +0.15 to +0.42 R in B is at or below buying everything in 12 of 20 cases (8 of the 20 beat the base in B). Trade-level (1b): 172-394 trades in A, trade-level mean R in B 0.13-0.42 (median 0.22) against a random-entry mean of 0.23-0.28; only `since_ll55 mid` (T32) sits above the 95th percentile of random entries in B (98.2) with trade t = 3.35, and its A percentile is 78. It is one of 20 correlated states in one cell with 7 instruments.
* **Commodities, long track D1 (2 survivors, both CH3).** `htf24_ema20_slope_A mid` and `htf4_adx14 low`: trade-level mean R in B 0.22 and 0.04, random-entry means 0.19 and 0.13; percentiles 58 and 13. Not distinguishable from random entries.
* Of the 56 survivors, 4 exceed the 95th percentile of random entries in B and 3 do so in A; none does both.

Unconditional bases that themselves clear a survivor-type threshold (shown to make the drift visible; these are not counted definitions):

| tf | track | group | direction | exit | n_A | mean_r_A | t_A | n_B | mean_r_B | t_B |
|---|---|---|---|---|---|---|---|---|---|---|
| H4 | recent | share_us | short | T32 | 95297 | -0.347 | -4.09 | 51568 | -0.103 | -1.56 |
| H4 | recent | share_us | short | CH3 | 95291 | -0.347 | -5.39 | 18864 | -0.054 | -0.749 |
| H4 | recent | share_us | short | T8 | 96734 | -0.17 | -4.35 | 55072 | -0.116 | -3.3 |
| D1 | recent | share_us | long | T32 | 53761 | 0.313 | 3.79 | 25421 | 0.0456 | 0.461 |
| D1 | recent | share_us | short | T32 | 53756 | -0.435 | -3.89 | 25421 | -0.233 | -3.85 |
| D1 | recent | share_us | short | T8 | 57422 | -0.176 | -3.27 | 31709 | -0.157 | -2.86 |
| H1 | long | fx_major_minor | long | T32 | 964202 | -0.0286 | -3.64 | 632704 | -0.046 | -4.33 |
| H1 | long | fx_major_minor | short | T32 | 964364 | -0.0375 | -3.93 | 632704 | -0.0661 | -5.57 |
| H1 | long | fx_major_minor | long | CH3 | 964299 | -0.0543 | -5.92 | 628896 | -0.0463 | -3.8 |
| H1 | long | fx_major_minor | short | CH3 | 964443 | -0.0611 | -6.12 | 628896 | -0.0777 | -6.5 |
| H1 | long | fx_major_minor | long | T8 | 964439 | -0.0359 | -12.9 | 633111 | -0.0432 | -11.8 |
| H1 | long | fx_major_minor | short | T8 | 964467 | -0.0406 | -13.6 | 633111 | -0.0549 | -13.9 |
| H1 | long | fx_cross | long | T32 | 629654 | -0.0326 | -2.89 | 357586 | -0.0678 | -2.64 |
| H1 | long | fx_cross | short | T32 | 629774 | -0.0632 | -4.8 | 357586 | -0.0891 | -4.1 |
| H1 | long | fx_cross | long | CH3 | 629681 | -0.0622 | -4.81 | 355436 | -0.0597 | -3.11 |
| H1 | long | fx_cross | short | CH3 | 629774 | -0.09 | -6.23 | 355436 | -0.124 | -7.61 |
| H1 | long | fx_cross | long | T8 | 629816 | -0.0375 | -9.25 | 357816 | -0.0605 | -6.22 |
| H1 | long | fx_cross | short | T8 | 629835 | -0.0556 | -12.4 | 357816 | -0.0758 | -10.5 |
| H1 | long | index | short | T32 | 69041 | -0.175 | -3.7 | 41959 | 0.0358 | 0.356 |
| H1 | long | index | short | CH3 | 69083 | -0.172 | -4.21 | 39972 | -0.02 | -0.267 |
| H1 | long | index | short | T8 | 69089 | -0.0972 | -5.24 | 42172 | -0.0168 | -0.482 |
| H4 | long | fx_major_minor | long | T32 | 261126 | -0.00583 | -0.415 | 169453 | -0.0352 | -2.06 |
| H4 | long | fx_major_minor | short | CH3 | 261295 | -0.0378 | -2.45 | 165421 | -0.0563 | -3.09 |
| H4 | long | fx_major_minor | long | T8 | 261385 | -0.0119 | -2.37 | 169885 | -0.0188 | -2.99 |
| H4 | long | fx_major_minor | short | T8 | 261415 | -0.0164 | -2.9 | 169885 | -0.0237 | -3.34 |
| H4 | long | index | short | T32 | 22137 | -0.223 | -3.34 | 13727 | 0.161 | 0.914 |
| H4 | long | index | short | CH3 | 22161 | -0.202 | -3.6 | 11487 | 0.0725 | 0.492 |
| H4 | long | index | short | T8 | 22192 | -0.1 | -3.32 | 13967 | 0.0236 | 0.374 |
| D1 | recent | share_au | long | T32 | 8992 | -0.0342 | -0.367 | 5305 | 0.203 | 2.48 |
| D1 | recent | share_au | short | T32 | 9247 | 0.0283 | 0.147 | 5305 | -0.338 | -4.7 |
| D1 | recent | share_au | short | T8 | 9553 | 0.00341 | 0.0391 | 6097 | -0.206 | -4.97 |
| D1 | recent | share_uk | long | T32 | 4534 | 0.0206 | 0.212 | 2508 | -0.346 | -3.14 |
| D1 | recent | share_uk | short | T32 | 4361 | -0.39 | -5.38 | 2508 | -0.0164 | -0.144 |
| D1 | recent | share_uk | short | CH3 | 826 | -0.435 | -5.34 | 0 |  |  |
| D1 | recent | share_uk | short | T8 | 4855 | -0.192 | -4.27 | 3300 | -0.125 | -1.62 |
| H4 | long | fx_cross | long | T8 | 166705 | -0.0196 | -2.6 | 94494 | -0.0368 | -2.11 |
| H4 | recent | etf_us | long | CH3 | 9697 | 0.198 | 2.09 | 3398 | -0.284 | -2.91 |
| H4 | recent | share_au | short | T32 | 6148 | -0.139 | -1.38 | 3554 | -0.22 | -2.14 |
| H4 | recent | share_au | short | CH3 | 6174 | -0.23 | -3.31 | 1314 | -0.462 | -3.99 |
| H4 | recent | share_au | short | T8 | 6227 | -0.088 | -1.98 | 3794 | -0.18 | -3.83 |
| D1 | long | fx_exotic | short | T32 | 27271 | -0.144 | -5.95 | 17805 | -0.096 | -2.3 |
| D1 | long | fx_exotic | long | CH3 | 27316 | -0.00425 | -0.15 | 12653 | -0.154 | -3.59 |
| D1 | long | fx_exotic | short | CH3 | 27262 | -0.155 | -6.55 | 12653 | -0.0318 | -0.677 |
| D1 | long | fx_exotic | long | T8 | 27541 | -0.024 | -1.55 | 18357 | -0.0545 | -2.24 |
| D1 | long | fx_exotic | short | T8 | 27545 | -0.0941 | -6.72 | 18357 | -0.0832 | -3.69 |
| H4 | recent | share_europe_other | long | T32 | 7528 | -0.0408 | -0.515 | 9837 | 0.155 | 2.06 |
| H4 | recent | share_europe_other | long | CH3 | 7498 | -0.135 | -2.18 | 8269 | 0.313 | 3.97 |
| H4 | long | etf_us | long | T32 | 1254 | -0.108 | -0.938 | 810 | -0.786 | -8.24 |
| H4 | long | etf_us | short | T32 | 1293 | -0.353 | -3.33 | 810 | 1.31 | 3.5 |
| H4 | long | etf_us | short | CH3 | 852 | -0.369 | -3.23 | 0 |  |  |
| H4 | long | etf_us | long | T8 | 1350 | -0.0471 | -0.604 | 954 | -0.421 | -3.55 |
| H4 | long | etf_us | short | T8 | 1346 | -0.0973 | -1.17 | 954 | 0.395 | 2.62 |
| H4 | recent | commodity | short | CH3 | 13934 | -0.0343 | -0.535 | 6944 | -0.203 | -2.7 |
| H4 | recent | commodity | short | T8 | 14011 | -0.0529 | -2.08 | 8432 | -0.0808 | -2.23 |
| D1 | recent | etf_us | short | T32 | 6028 | -0.144 | -0.705 | 3619 | -0.234 | -2.54 |
| H4 | long | share_us | long | T32 | 6464 | 0.0193 | 0.358 | 4056 | 0.396 | 3.52 |
| H4 | long | share_us | short | T32 | 6487 | -0.223 | -4.65 | 4056 | -0.398 | -5.14 |
| H4 | long | share_us | long | CH3 | 6471 | -7.52e-05 | -0.00129 | 2936 | 0.749 | 5.67 |
| H4 | long | share_us | short | CH3 | 6487 | -0.318 | -7.89 | 2936 | -0.459 | -7.42 |
| H4 | long | share_us | short | T8 | 6487 | -0.14 | -5.64 | 4176 | -0.168 | -3.2 |
| D1 | long | index | short | T32 | 13936 | -0.0974 | -1.69 | 20297 | -0.225 | -4.62 |
| D1 | long | index | short | CH3 | 13935 | -0.101 | -2.12 | 17161 | -0.191 | -4.27 |
| D1 | recent | commodity | long | T32 | 4160 | 0.00912 | 0.148 | 4929 | 0.263 | 3.76 |
| D1 | recent | commodity | short | T32 | 4265 | -0.125 | -2.28 | 4929 | -0.258 | -3.93 |
| D1 | recent | commodity | long | CH3 | 4056 | 0.00316 | 0.0556 | 2292 | 0.557 | 5.09 |
| D1 | recent | commodity | short | CH3 | 4266 | -0.171 | -3.89 | 2292 | -0.26 | -2.77 |
| D1 | recent | commodity | short | T8 | 4332 | -0.0758 | -2.27 | 5217 | -0.113 | -2.51 |
| D1 | long | commodity | short | T32 | 12570 | -0.0224 | -0.536 | 8252 | -0.176 | -3.65 |
| D1 | long | commodity | long | CH3 | 12671 | 0.045 | 1.14 | 6012 | 0.121 | 2.12 |
| D1 | long | commodity | short | CH3 | 12531 | -0.000654 | -0.0153 | 6012 | -0.267 | -5.71 |
| D1 | long | fx_cross | short | CH3 | 42874 | -0.0673 | -3.74 | 14516 | -0.0617 | -1.32 |
| D1 | long | share_us | long | T32 | 11537 | 0.0965 | 2.61 | 9330 | 0.265 | 5.28 |
| D1 | long | share_us | short | T32 | 11586 | -0.172 | -4.85 | 9330 | -0.284 | -6.7 |
| D1 | long | share_us | long | CH3 | 11553 | 0.0257 | 0.771 | 7762 | 0.3 | 4.65 |
| D1 | long | share_us | short | CH3 | 11587 | -0.16 | -5.01 | 7762 | -0.321 | -9.2 |
| D1 | long | share_us | short | T8 | 11620 | -0.109 | -5.12 | 9498 | -0.146 | -5.32 |
| D1 | recent | share_europe_other | long | T32 | 3427 | -0.042 | -0.588 | 3825 | 0.158 | 2.14 |
| D1 | recent | share_europe_other | long | CH3 | 3392 | -0.0796 | -1.23 | 2033 | 0.321 | 2.55 |
| D1 | recent | share_europe_other | short | CH3 | 3528 | -0.26 | -4.95 | 2033 | 0.0227 | 0.146 |
| D1 | long | etf_us | short | T32 | 13058 | -0.176 | -4.05 | 10352 | -0.104 | -1.83 |
| D1 | long | etf_us | short | CH3 | 13058 | -0.186 | -5.11 | 8784 | -0.0736 | -1.4 |
| D1 | long | etf_us | short | T8 | 13123 | -0.1 | -3.43 | 10520 | -0.0556 | -1.6 |
| D1 | recent | share_de | long | T32 | 1468 | 0.137 | 1.44 | 842 | 0.522 | 2.39 |
| D1 | recent | share_de | short | T32 | 1469 | -0.324 | -4.14 | 842 | -0.42 | -2.48 |
| D1 | recent | share_de | short | CH3 | 987 | -0.347 | -5.84 | 0 |  |  |
| D1 | recent | share_de | short | T8 | 1548 | -0.172 | -3.65 | 1010 | -0.306 | -3.48 |
| D1 | recent | crypto | long | T32 | 2743 | 0.814 | 4.18 | 1713 | 0.849 | 2.69 |
| D1 | recent | crypto | short | T32 | 2818 | -0.23 | -2.9 | 1713 | -0.45 | -3.98 |
| D1 | recent | crypto | long | CH3 | 2826 | 0.788 | 5.73 | 593 | 1.86 | 4.66 |
| D1 | recent | crypto | short | CH3 | 2827 | -0.326 | -4.64 | 593 | -0.714 | -8.17 |
| D1 | recent | crypto | long | T8 | 2824 | 0.17 | 2.24 | 1833 | 0.25 | 2.16 |
| D1 | recent | crypto | short | T8 | 2818 | -0.171 | -3.51 | 1833 | -0.167 | -2.05 |

## 1a definitions that passed A but not B (the shrinkage)

203 definitions passed A; 182 of them have a part-B t (the rest have no part-B events). 53% have positive mean R in B, the median B t is 0.5, and 56 (28%) survive. By cell the B behaviour of A-passers: US shares D1 long track 33 passers, all with positive B mean (median t 3.6); crypto D1 recent 36 passers, all positive (median t 3.2); US shares D1 recent 39 passers, 33% positive (median t 0.45; the cell's part A has 863 events, so most passers rest on 100-300 events); commodities D1 long 30 passers, 23% positive (median t -1.3); fx_exotic D1 long 12 passers, 8% positive (median t -2.0); H4 recent ETF 12 passers, none positive (median t -2.3); H4 long index 19 passers, 53% positive (median t 0.16); H4 recent US shares 9 passers, 11% positive. Figure: `figures/s1_partB_t_partA_passers.png` (part-B t of the A-passers against the other definitions with n_B >= 300 and the unconditional values).

Stage 1b covered all 203 passers (cap 200 per cell never bound). 147 non-survivors are in `tables/s1b_partA_passers_trades.csv`; examples of the shrinkage at trade level: H4 US shares `ema_agree +1` (T32) had 1,733 trades in A with mean R +0.36 (99.8th percentile of random entries) and -0.12 R in B (t -2.6). Some rows have no random benchmark (NaN) where the resampler could not draw the requested trade counts (39 rows in B, 19 in A, `short_draws` in `screen`); several D1 passers have only 5-30 one-at-a-time trades in A because the CH3 exit (256 bars) lets one position per instrument block the rest.

## 1c: gradient-boosting filter

Cells with >= 20,000 part-A events (T32 long, with feature history): 8 cells, 16 models. Model: HistGradientBoostingRegressor, max_depth 3, learning rate 0.05, 300 iterations, min_samples_leaf 200, `early_stopping=False`, random_state 20261204, trained on part A with the last 64 bars before the boundary dropped, target the T32 R of a long (and separately a short) entry, features = all 61 (continuous as causal rank, discrete raw). Thresholds = 90th and 98th percentile of the model's part-A predictions; applied once to part B. `excess_r_B` is the selected events' mean R minus the mean R of all part-B events; `mean_r_A_insample` shows how much of the fit is memorised.

| tf | track | group | side | selection | events_A_train | events_B | n_B_selected | share_B_selected | mean_r_B | t_B | share_pos_B | base_mean_r_B_all_events | excess_r_B | mean_r_A_insample |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H4 | recent | share_us | long | top10 | 21429 | 50606 | 16446 | 0.325 | -0.00866 | -0.0903 | 0.493 | -0.0693 | 0.0606 | 2.23 |
| H4 | recent | share_us | long | top2 | 21429 | 50606 | 5272 | 0.104 | 0.116 | 1.02 | 0.58 | -0.0693 | 0.185 | 3.86 |
| H4 | recent | share_us | short | top10 | 21429 | 50606 | 1870 | 0.037 | -0.0662 | -0.573 | 0.428 | -0.104 | 0.0379 | 1.8 |
| H4 | recent | share_us | short | top2 | 21429 | 50606 | 57 | 0.00113 | 0.775 |  | 0.625 | -0.104 | 0.879 | 2.96 |
| H1 | long | fx_major_minor | long | top10 | 954889 | 632704 | 61287 | 0.0969 | 0.000991 | 0.0434 | 0.556 | -0.046 | 0.047 | 0.375 |
| H1 | long | fx_major_minor | long | top2 | 954889 | 632704 | 9707 | 0.0153 | 0.0167 | 0.364 | 0.556 | -0.046 | 0.0627 | 0.808 |
| H1 | long | fx_major_minor | short | top10 | 954889 | 632704 | 61423 | 0.0971 | -0.0166 | -0.782 | 0.5 | -0.0661 | 0.0495 | 0.398 |
| H1 | long | fx_major_minor | short | top2 | 954889 | 632704 | 11276 | 0.0178 | -0.0228 | -0.63 | 0.5 | -0.0661 | 0.0433 | 0.808 |
| H1 | long | fx_cross | long | top10 | 624420 | 357586 | 35160 | 0.0983 | -0.0895 | -1.15 | 0.3 | -0.0678 | -0.0217 | 0.483 |
| H1 | long | fx_cross | long | top2 | 624420 | 357586 | 6208 | 0.0174 | -0.158 | -0.769 | 0.4 | -0.0678 | -0.0903 | 0.985 |
| H1 | long | fx_cross | short | top10 | 624420 | 357586 | 35729 | 0.0999 | -0.0388 | -1.32 | 0.3 | -0.0891 | 0.0503 | 0.473 |
| H1 | long | fx_cross | short | top2 | 624420 | 357586 | 6201 | 0.0173 | -0.0913 | -1.6 | 0.2 | -0.0891 | -0.00226 | 0.947 |
| H1 | long | index | long | top10 | 65393 | 40961 | 5663 | 0.138 | -0.121 | -1.18 | 0.333 | -0.0541 | -0.0671 | 1.62 |
| H1 | long | index | long | top2 | 65393 | 40961 | 1131 | 0.0276 | -0.0338 | -0.171 | 0.444 | -0.0541 | 0.0203 | 2.71 |
| H1 | long | index | short | top10 | 65393 | 40961 | 3283 | 0.0801 | -0.12 | -1.17 | 0.444 | 0.0346 | -0.154 | 1.43 |
| H1 | long | index | short | top2 | 65393 | 40961 | 622 | 0.0152 | -0.256 | -1.62 | 0.333 | 0.0346 | -0.29 | 2.84 |
| H4 | long | fx_major_minor | long | top10 | 251381 | 169453 | 16331 | 0.0964 | 0.00934 | 0.245 | 0.444 | -0.0352 | 0.0446 | 0.807 |
| H4 | long | fx_major_minor | long | top2 | 251381 | 169453 | 3489 | 0.0206 | 0.134 | 1.49 | 0.611 | -0.0352 | 0.169 | 1.46 |
| H4 | long | fx_major_minor | short | top10 | 251381 | 169453 | 15130 | 0.0893 | -0.0449 | -1.01 | 0.444 | -0.0324 | -0.0125 | 0.754 |
| H4 | long | fx_major_minor | short | top2 | 251381 | 169453 | 1948 | 0.0115 | -0.0403 | -0.413 | 0.5 | -0.0324 | -0.00786 | 1.49 |
| H4 | long | fx_cross | long | top10 | 161143 | 94254 | 9565 | 0.101 | 0.00699 | 0.129 | 0.4 | -0.0697 | 0.0767 | 0.872 |
| H4 | long | fx_cross | long | top2 | 161143 | 94254 | 1618 | 0.0172 | 0.0452 | 0.511 | 0.7 | -0.0697 | 0.115 | 1.68 |
| H4 | long | fx_cross | short | top10 | 161143 | 94254 | 8364 | 0.0887 | -0.0359 | -0.641 | 0.2 | 0.0193 | -0.0552 | 1.06 |
| H4 | long | fx_cross | short | top2 | 161143 | 94254 | 1605 | 0.017 | -0.0232 | -0.168 | 0.6 | 0.0193 | -0.0426 | 2.03 |
| D1 | long | fx_major_minor | long | top10 | 62588 | 29971 | 3528 | 0.118 | 0.0979 | 1.9 | 0.5 | -0.0172 | 0.115 | 1.51 |
| D1 | long | fx_major_minor | long | top2 | 62588 | 29971 | 407 | 0.0136 | 0.0283 | 0.197 | 0.529 | -0.0172 | 0.0455 | 2.41 |
| D1 | long | fx_major_minor | short | top10 | 62588 | 29971 | 1779 | 0.0594 | 0.0597 | 0.756 | 0.444 | -0.0263 | 0.0861 | 1.48 |
| D1 | long | fx_major_minor | short | top2 | 62588 | 29971 | 166 | 0.00554 | 0.0184 | 0.0814 | 0.429 | -0.0263 | 0.0447 | 2.27 |
| D1 | long | fx_cross | long | top10 | 37327 | 16756 | 907 | 0.0541 | 0.0283 | 0.303 | 0.6 | -0.101 | 0.129 | 1.79 |
| D1 | long | fx_cross | long | top2 | 37327 | 16756 | 69 | 0.00412 | 0.703 | 2.75 | 0.667 | -0.101 | 0.804 | 3.15 |
| D1 | long | fx_cross | short | top10 | 37327 | 16756 | 887 | 0.0529 | -0.108 | -1.35 | 0.5 | -0.0553 | -0.0526 | 1.67 |
| D1 | long | fx_cross | short | top2 | 37327 | 16756 | 24 | 0.00143 | -0.0119 | -0.0352 | 0.571 | -0.0553 | 0.0434 | 2.83 |

Result: no model produced a usable filter. The top-10% selections have a part-B mean R between -0.12 and +0.10 R with weekly t between -1.35 and +1.90; none reaches t = 2 and in 10 of 16 the mean R is negative. The top-2% selections reach t >= 2 in one row only (D1 fx_cross long model, 69 events selected out of 16,756, mean R 0.70, t 2.75, 67% of instruments positive), beside 15 other top-2% rows without an effect (mean R from -0.26 to +0.77, 8 negative); with 16 models and two cut-offs one such row is within chance. Selected events beat the part-B average of all events in 21 of 32 rows, which is partly because that average is negative in most cells (-0.10 to +0.03 R); the top-10% selections are still negative in 8 of the 14 FX and index models (see table). In-sample (part A) the top 10% earn +0.4 to +2.2 R and the top 2% +0.8 to +3.9 R, against about 0 for all events, so the model memorises part A and almost none of it transfers.

Permutation importance on part B (up to 100,000 randomly chosen B events, 3 repeats, seed logged); the leading features are range/position and higher-timeframe trend measures, in line with a model that mostly rediscovers momentum and mean-reversion flavours of position in the range:

| tf | track | group | side | top-3 by permutation importance on part B (MSE increase) |
|---|---|---|---|---|
| D1 | long | fx_cross | long | htf24_ret4_A (0.0342), htf24_adx14 (0.0186), plus_di14 (0.0175) |
| D1 | long | fx_cross | short | htf24_ema20_slope_A (0.0188), plus_di14 (0.0165), since_hh250 (0.0080) |
| D1 | long | fx_major_minor | long | htf24_close_vs_ema20_A (0.0148), since_hh250 (0.0101), A (0.0087) |
| D1 | long | fx_major_minor | short | since_hh250 (0.0165), htf24_close_vs_ema20_A (0.0111), htf24_ret4_A (0.0104) |
| H1 | long | fx_cross | long | range_pos250 (0.0058), dist_ll250_A (0.0048), how (0.0033) |
| H1 | long | fx_cross | short | dist_ll250_A (0.0564), range_pos250 (0.0477), A (0.0472) |
| H1 | long | fx_major_minor | long | dist_hh20_A (0.0206), range_pos250 (0.0202), dist_hh250_A (0.0069) |
| H1 | long | fx_major_minor | short | dist_ll250_A (0.0357), dist_ll20_A (0.0284), range_pos250 (0.0261) |
| H1 | long | index | long | dist_ll250_A (0.0251), range_pos250 (0.0196), adx14 (0.0115) |
| H1 | long | index | short | A_pct120 (0.0214), adx14 (0.0151), A_pct500 (0.0100) |
| H4 | long | fx_cross | long | htf24_close_vs_ema20_A (0.0076), htf24_adx14 (0.0065), dist_hh55_A (0.0048) |
| H4 | long | fx_cross | short | ema200_slope_A (0.0083), range_pos250 (0.0065), since_ll250 (0.0061) |
| H4 | long | fx_major_minor | long | dist_ll250_A (0.0078), htf24_ema20_slope_A (0.0067), dist_ll55_A (0.0061) |
| H4 | long | fx_major_minor | short | A_pct500 (0.0161), A_pct120 (0.0125), htf24_close_vs_ema20_A (0.0046) |
| H4 | recent | share_us | long | htf24_adx14 (0.1085), since_ll250 (0.0465), htf4_ema20_slope_A (0.0439) |
| H4 | recent | share_us | short | htf24_er10 (0.1043), ema200_slope_A (0.0164), range_pos250 (0.0161) |

## What was NOT found

* No H1 state of any FX or index cell survived; 1 of 3,744 H1 definitions passed A (expected 5.05) and it failed part B. H1 FX has 1.7M bars per major cell and an unconditional T32 result of about -0.03 to -0.09 R per event after costs: states shift it, none lifts it above zero with t >= 3.
* No H4 state survived (10,364 tested, 40 passed A against 14 expected by chance, 0 survivors). The H4 index group's 19 A-passers (hourly history of indices only starts in 2017, so part A and B are short) have a trade-level mean R of +0.25 in A (median) and -0.02 in B (range -0.09 to +0.08), median part-B event t 0.16.
* No short definition survived. 7 short definitions passed A (6 in D1 long-track commodities, 1 in D1 long-track indices); all 7 reversed in part B (mean R -0.16 to -0.39 R, weekly t -2.6 to -4.6).
* No exit effect was found beyond drift: T8 had 15 A-passers and none survived.
* No evidence that a condition improves on random entries over the base rate in a way that survives breadth, both halves and costs; the survivors are explained by drift in the cell, and the best trade-level result (US shares `since_ll55 mid`, T32) is one of 20 correlated states.
* The recent-track cells are weak tests: the A/B boundary rule moved them to 2020-12 .. 2021-08, so part A often holds fewer than a thousand events (2,271 definitions have zero part-A events, so they cannot pass A at all). Recent-track D1 ETF, share_au, share_uk, share_de, share_europe_other, commodity: no A-passers (D1 recent US shares: 39 A-passers, none survive).
* The ML filter found no part-B effect (above).

## Limits to keep in mind

Everything is screening: no swap, no portfolio constraint, spread medians by hour of week applied to the whole history (including years in which spreads were wider), weekly t values assume independent weeks (neighbouring weeks of one trending market are not), and the 56 survivors out of 203 A-passers must be read next to the drift of the cells they sit in. Survivors are not candidates: they have not met the guard rails of the programme (beat random entries, a stated reason) and none would go forward as it stands.
