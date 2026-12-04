# Search stage 3: price-action setups, findings

Run P3-0146. Footer of every table and figure: `run P3-0146 | data 8c1cdac9326c644a | 2000-01-03 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-04`.

Discovery data only (programme v1.6 s3c). Costs: the effective spread of the entry hour (D-035 test, D-034 history start), published round-trip commission, no financing. A definition is a setup x filter x exit in one stage-1 cell; every one counts toward N, including those that produced no trade. Parts A and B are the stage-1 inner split by entry time; passing part B is not confirmation.

## 1. Counts

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 180 | 0 | 0 | 0.24 | 0.0056 | 3 |
| tf=D1 | 120 | 0 | 0 | 0.16 | 0.0037 | 3 |
| tf=H4 | 60 | 0 | 0 | 0.08 | 0.0019 | 0 |

`tested` = definitions x cells (N for this stage). Expected by chance = tested x 0.00135 for part A, then x 0.023 for part B. These expectations treat definitions as independent; they are not (the same setup with three exits, or the same trades with and without a filter, share most of their trades), so the effective number of independent tests is smaller and the real chance count differs. By setup:

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance |
|---|---|---|---|---|---|
| setup=S1 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S11 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S12 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S13 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S2 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S3 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S4 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S5 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S6 | 18 | 0 | 0 | 0.02 | 0.0006 |
| setup=S9 | 18 | 0 | 0 | 0.02 | 0.0006 |

## 2. Setup by setup

**S1 (EMA break and retest).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 5987 trades in part A and 4675 in part B; pooled over all its definitions the mean R after costs is -0.135 in part A and -0.182 in part B. 10 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S1-trend-E3-H4-recent:share_us, part A n=200 mean R 0.037 t 0.18, part B n=160 mean R -0.046 t -0.14. Worst: S1-none-E2-D1-recent:share_us, part A n=535 mean R -0.242 t -2.74, part B n=390 mean R -0.194 t -1.71.

**S11 (Support bounce).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 17146 trades in part A and 19589 in part B; pooled over all its definitions the mean R after costs is -0.119 in part A and -0.188 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S11-none-E3-D1-recent:share_us, part A n=562 mean R 0.052 t 0.55, part B n=531 mean R -0.397 t -4.66. Worst: S11-none-E3-H4-recent:share_us, part A n=2509 mean R -0.165 t -2.42, part B n=2468 mean R -0.263 t -5.05.

**S12 (Resistance break and retest).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 3907 trades in part A and 4776 in part B; pooled over all its definitions the mean R after costs is -0.146 in part A and -0.263 in part B. 12 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S12-none-E3-D1-recent:share_us, part A n=130 mean R 0.135 t 0.37, part B n=155 mean R -0.554 t -4.48. Worst: S12-none-E3-D1-long:index, part A n=135 mean R -0.292 t -1.45, part B n=222 mean R -0.331 t -1.76.

**S13 (Trend pullback).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 3362 trades in part A and 2810 in part B; pooled over all its definitions the mean R after costs is -0.133 in part A and -0.291 in part B. 6 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S13-none-E2-H4-recent:share_us, part A n=522 mean R -0.071 t -0.82, part B n=318 mean R -0.353 t -4.98. Worst: S13-none-E3-H4-recent:share_us, part A n=506 mean R -0.156 t -1.24, part B n=312 mean R -0.332 t -4.85.

**S2 (Fair value gap).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 18906 trades in part A and 15148 in part B; pooled over all its definitions the mean R after costs is -0.048 in part A and -0.176 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S2-trend-E3-H4-recent:share_us, part A n=1174 mean R 0.042 t 0.44, part B n=995 mean R -0.267 t -2.40. Worst: S2-trend-E2-D1-long:index, part A n=147 mean R -0.199 t -1.63, part B n=322 mean R -0.121 t -1.20.

**S3 (Order block).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 11719 trades in part A and 9742 in part B; pooled over all its definitions the mean R after costs is -0.106 in part A and -0.160 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S3-trend-E3-H4-recent:share_us, part A n=758 mean R 0.206 t 1.49, part B n=636 mean R -0.280 t -2.65. Worst: S3-trend-E3-D1-long:index, part A n=91 mean R -0.333 t -2.01, part B n=176 mean R 0.015 t 0.09.

**S4 (Liquidity sweep (swing)).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 17594 trades in part A and 13439 in part B; pooled over all its definitions the mean R after costs is -0.114 in part A and -0.163 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S4-none-E3-D1-long:index, part A n=374 mean R -0.018 t -0.13, part B n=568 mean R -0.089 t -0.71. Worst: S4-none-E2-D1-recent:share_us, part A n=1567 mean R -0.222 t -3.84, part B n=1024 mean R -0.142 t -2.04.

**S5 (Liquidity sweep (previous day)).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 45211 trades in part A and 31228 in part B; pooled over all its definitions the mean R after costs is -0.090 in part A and -0.194 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 2 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S5-trend-E3-H4-recent:share_us, part A n=3057 mean R 0.021 t 0.23, part B n=2210 mean R -0.320 t -6.43. Worst: S5-none-E2-D1-recent:share_us, part A n=3533 mean R -0.204 t -4.53, part B n=1995 mean R -0.147 t -2.48.

**S6 (Sweep then fair value gap).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 11312 trades in part A and 8513 in part B; pooled over all its definitions the mean R after costs is 0.010 in part A and -0.131 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S6-none-E3-D1-long:index, part A n=206 mean R 0.250 t 1.62, part B n=370 mean R -0.287 t -3.81. Worst: S6-trend-E1-D1-long:index, part A n=77 mean R -0.105 t -0.69, part B n=186 mean R -0.114 t -1.02.

**S9 (Exhaustion).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 467 trades in part A and 230 in part B; pooled over all its definitions the mean R after costs is -0.081 in part A and -0.171 in part B. 0 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. No definition has enough part-A trades to be ranked.

## 3. Survivors

No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60% of instruments positive; part B: mean R > 0, weekly t >= 2, at least 60 trades (30 on D1), 60% of instruments). 0 definitions passed part A.

### Part-A passers and what happened in part B

No definition passed part A.

## 4. What was NOT found

- No definition of S1 (EMA break and retest), S11 (Support bounce), S12 (Resistance break and retest), S13 (Trend pullback), S2 (Fair value gap), S3 (Order block), S4 (Liquidity sweep (swing)), S5 (Liquidity sweep (previous day)), S6 (Sweep then fair value gap), S9 (Exhaustion) passed part A.
- No survivor on D1 (120 definitions x cells tested, 0 passed part A).
- No survivor on H4 (60 definitions x cells tested, 0 passed part A).
- 2 of 180 definitions x cells have a positive mean R in both parts; 0 of those have a weekly t of at least 2 in both parts and 0 have a weekly t of at least 3 in part A and 2 in part B whatever their trade count and share of instruments.
- 3 definitions x cells produced no trade at all (see the signal funnel); they count toward N.
- Not tested here: lower timeframes (M15, M5: not uploaded), financing, real volume, any discretionary reading of the concepts, other parameter values of the fixed readings (each would be a new logged variant).

## 5. Limits

- No financing (swap) is charged in this stage; anything that survives must be re-run in the event simulator with financing before it is believed.
- Volume in the VWAP and exhaustion readings is tick volume (number of price changes), not real traded volume, which does not exist for these markets.
- Each concept has exactly one mechanical reading (programme s3c). A failure of a reading does not show that the concept never works; a success shows only that this reading worked on discovery data.
- Bars carry no intrabar order. When a stop and a target (or a stop and a limit fill) are touched in the same bar the stop is taken first (a limit order that fills in a bar can be stopped in the same bar; its target only counts from the next bar). On H1 this is a conservative guess, and on H4 and D1 it matters more.
- The spread is the median of the hour (from the tick table of the last days of data) applied to the whole history, plus the D-035 test; old years had wider real spreads, so costs are understated early on.
- Parts A and B are halves of discovery, not independent data: part B is a second look at the same period of history. Trades are split by entry time and are not purged, so a part-A trade can close after the boundary.
- The t-statistic uses weekly sums of R; trades of different instruments in the same week are treated as one cluster, but cross-instrument dependence beyond the week is not modelled. The expected-by-chance counts assume independent definitions, which these are not.
- Skipped signals are not counted as losses: those whose entry hour fails the spread test, whose stop is more than 4 A away, limit orders never filled, and signals blocked by an open position. Their counts per definition are in the signal funnel table.
- A trade that has not exited when the data end is dropped.

Skipped instruments, cells and steps are listed in `tables/s3_skipped_units.csv` (14 entries).
