# Phase 3 discovery search, stage 1 (condition scan): findings

DISCOVERY data only (long track to 2018-12-31, recent track to 2021-12-31), enforced per instrument by `dataloader.load_bars(..., period="discovery")`. Run **P3-0020**, data hash `8c1cdac9326c644a`, cost model `cm-mt5-0.1`. Every number below is read from `tables/*.csv` by `make_findings.py`; each table file carries run ID, data hash and date range in its first line. Nothing here is a recommendation to trade.

**N.** This run evaluated **28,334 definitions** (28,318 single-condition definitions of stage 1a, 16 gradient-boosting models of stage 1c). Stage 1b re-uses 1a definitions and adds no variant. They are in `reports/registry_mining_stage1.csv.gz` (one row each, same columns as `registry.csv`, family `mining_s1`; `n_trades` = number of events pooled over parts A and B; for 1c rows, number of part-A training events). One summary row `MINING-S1:P3-0020` was appended to `reports/registry.csv`; its `n_trades` column holds the number of definitions (28,334), **not** a trade count. N before this run: 163 (per the lead). **Cumulative N = 163 + 28,334 = 28,497** (budget 200,000). To recompute N from the registry: count rows of `registry.csv` that are not `MINING-S1:*` and add the `n_trades` of every `MINING-S1:*` row.

## Counts (the number to read first)

Definition = one (state bin, direction, exit, cell). Passed A: part-A mean R > 0, weekly clustered t >= 3.0, n >= 300 events (>= 100 on D1), positive in >= 60% of the instruments. Survivor: passed A and, on part B, mean R > 0, weekly t >= 2.0, positive in >= 60% of instruments. Expected by chance: tested x 0.00135 (pass A), then that x 0.023 (survive). The chance figures ignore the extra conditions (n, 60% breadth), so they overstate what pure noise would give; they also assume independent tests, which these are not (all bins of a cell share the same price paths and, more important, the same market drift).

{{table:counts}}

Overall: 28,318 tested, **203 passed A** (38.2 expected by chance alone), **56 survivors** (0.88 expected by chance). All 56 survivors are long entries on D1 in three kinds of cell (US shares long track, crypto recent track, commodities long track). The excess over chance is real in the counts but is explained by market drift, see the survivor section. No H1 definition survived (1 of 3,744 passed A); no H4 definition survived (40 of 10,364 passed A, 14.0 expected by chance).

Cells, boundaries, event counts, 1b / 1c sizes (one row per cell used). `h1_skipped_share` is the share of H1 bars skipped as entry bars by the spread test (hour median > 2 x all-hours median).

{{table:cells}}

Cells and instruments left out by correction D-034 (also in `tables/s1_excluded_instruments_and_cells.csv`):

{{table:excluded}}

"-24" copies left out because their base symbol is in the same cell:

{{table:dash24}}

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

{{table:binning}}

Statistic definitions. Events = every bar in the state with a finite outcome (entry next bar open). Mean R is pooled over the cell's instruments, after costs. Weekly clustered t: events of the cell are grouped by ISO week of the entry bar, S_w = sum of R in week w, W = number of weeks with at least one event, t = mean(S_w) / (sd(S_w, ddof 1) / sqrt(W)); NaN if W < 10. Share positive = share of instruments with at least one event in the state whose mean R is positive. Part A requires the entry AND exit to be before the boundary (the holding period is purged); part B starts at the boundary. Unconditional base = the same statistics over all bars (`tables/s1a_baseline_unconditional.csv`).

## The survivors

Plain reading: a survivor is a state (for example "the previous bar was an inside bar", "Tuesday") in which a long position, held with the stated exit, had a positive average result after costs both before 2013 (or the cell's boundary) and after it, in at least 60% of the cell's instruments, with weekly t >= 3 in the first part and >= 2 in the second. The columns `base_mean_r_A/B` give the average result of buying on every bar of the cell, which is what a state must beat; `excess_r_A/B` is the difference. `trades_*`, `trade_mean_r_*`, `trade_t_B`, `bench_*` come from stage 1b: the same state turned into one-position-at-a-time trades with `screen.trades_from_mask`, and compared with 500 resamples of random entries with the same long/short counts, stop, exit and costs (`bench_mean` = mean of the random resamples, `bench_p95` = their 95th percentile, `bench_pctile` = percent of random resamples below the state's result; seed 20261204).

{{table:survivors}}

What the 56 survivors say:

* **They are the market's drift, not conditions.** All 56 are long. Their cells have a positive unconditional long result in part B: US shares D1 long track +0.265 R per T32 trade-event in part B (+0.096 in A); recent-track crypto D1 CH3 +1.86 R in B (+0.79 in A) and T32 +0.85 (+0.81); commodities D1 CH3 +0.12 (+0.045). Buying on every bar of those cells already clears most of the survivor rule. Of the 56, only 19 beat the unconditional base in both parts, 26 beat it in part B and 40 in part A; the median excess is +0.06 R in A and 0.00 R in B (maximum +0.39 in A, +0.60 in B). Many crypto survivors are states that cover most bars (`weekday`, `inside_bar = 0`, `outside_bar = 0`, `consec` values); on D1 `hour` has a single value (h00) and is identical to the base (excess exactly 0), and it appears among the survivors for crypto (CH3 and T32).
* **Crypto, recent track (34 survivors; 19 CH3, 15 T32).** Five instruments, the cell's boundary is 2020-12-01, part A has only 888 events at the T32 floor and part B sits inside the 2021 bull market. The trade-level numbers (1b) are 54-129 trades in A (median 112) and 15-76 in B (median 41); the random-entry resamples have almost the same mean as the state (percentile of random entries in B: 2 of 34 survivors reach the 95th percentile; median trade t in B 2.2-2.8). This is five instruments, one rising market, and very few independent weeks.
* **US shares, long track D1 (20 survivors; 18 T32, 2 CH3).** Seven instruments (the D1 share cell after the "-24" exclusion), boundary 2013-01-01. The states are mostly the middle tercile of a trend or position feature (`since_ll55 mid`, `range_pos20 mid`, `er10 low`, `ema*_slope mid`, ...). Part B base is +0.265 R, so a mean R of +0.15 to +0.42 R in B is at or below buying everything in 12 of 20 cases (8 of the 20 beat the base in B). Trade-level (1b): 172-394 trades in A, trade-level mean R in B 0.13-0.42 (median 0.22) against a random-entry mean of 0.23-0.28; only `since_ll55 mid` (T32) sits above the 95th percentile of random entries in B (98.2) with trade t = 3.35, and its A percentile is 78. It is one of 20 correlated states in one cell with 7 instruments.
* **Commodities, long track D1 (2 survivors, both CH3).** `htf24_ema20_slope_A mid` and `htf4_adx14 low`: trade-level mean R in B 0.22 and 0.04, random-entry means 0.19 and 0.13; percentiles 58 and 13. Not distinguishable from random entries.
* Of the 56 survivors, 4 exceed the 95th percentile of random entries in B and 3 do so in A; none does both.

Unconditional bases that themselves clear a survivor-type threshold (shown to make the drift visible; these are not counted definitions):

{{table:baseline}}

## 1a definitions that passed A but not B (the shrinkage)

203 definitions passed A; 182 of them have a part-B t (the rest have no part-B events). 53% have positive mean R in B, the median B t is 0.5, and 56 (28%) survive. By cell the B behaviour of A-passers: US shares D1 long track 33 passers, all with positive B mean (median t 3.6); crypto D1 recent 36 passers, all positive (median t 3.2); US shares D1 recent 39 passers, 33% positive (median t 0.45; the cell's part A has 863 events, so most passers rest on 100-300 events); commodities D1 long 30 passers, 23% positive (median t -1.3); fx_exotic D1 long 12 passers, 8% positive (median t -2.0); H4 recent ETF 12 passers, none positive (median t -2.3); H4 long index 19 passers, 53% positive (median t 0.16); H4 recent US shares 9 passers, 11% positive. Figure: `figures/s1_partB_t_partA_passers.png` (part-B t of the A-passers against the other definitions with n_B >= 300 and the unconditional values).

Stage 1b covered all 203 passers (cap 200 per cell never bound). 147 non-survivors are in `tables/s1b_partA_passers_trades.csv`; examples of the shrinkage at trade level: H4 US shares `ema_agree +1` (T32) had 1,733 trades in A with mean R +0.36 (99.8th percentile of random entries) and -0.12 R in B (t -2.6). Some rows have no random benchmark (NaN) where the resampler could not draw the requested trade counts (39 rows in B, 19 in A, `short_draws` in `screen`); several D1 passers have only 5-30 one-at-a-time trades in A because the CH3 exit (256 bars) lets one position per instrument block the rest.

## 1c: gradient-boosting filter

Cells with >= 20,000 part-A events (T32 long, with feature history): 8 cells, 16 models. Model: HistGradientBoostingRegressor, max_depth 3, learning rate 0.05, 300 iterations, min_samples_leaf 200, `early_stopping=False`, random_state 20261204, trained on part A with the last 64 bars before the boundary dropped, target the T32 R of a long (and separately a short) entry, features = all 61 (continuous as causal rank, discrete raw). Thresholds = 90th and 98th percentile of the model's part-A predictions; applied once to part B. `excess_r_B` is the selected events' mean R minus the mean R of all part-B events; `mean_r_A_insample` shows how much of the fit is memorised.

{{table:ml}}

Result: no model produced a usable filter. The top-10% selections have a part-B mean R between -0.12 and +0.10 R with weekly t between -1.35 and +1.90; none reaches t = 2 and in 10 of 16 the mean R is negative. The top-2% selections reach t >= 2 in one row only (D1 fx_cross long model, 69 events selected out of 16,756, mean R 0.70, t 2.75, 67% of instruments positive), beside 15 other top-2% rows without an effect (mean R from -0.26 to +0.77, 8 negative); with 16 models and two cut-offs one such row is within chance. Selected events beat the part-B average of all events in 21 of 32 rows, which is partly because that average is negative in most cells (-0.10 to +0.03 R); the top-10% selections are still negative in 8 of the 14 FX and index models (see table). In-sample (part A) the top 10% earn +0.4 to +2.2 R and the top 2% +0.8 to +3.9 R, against about 0 for all events, so the model memorises part A and almost none of it transfers.

Permutation importance on part B (up to 100,000 randomly chosen B events, 3 repeats, seed logged); the leading features are range/position and higher-timeframe trend measures, in line with a model that mostly rediscovers momentum and mean-reversion flavours of position in the range:

{{table:importance}}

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
