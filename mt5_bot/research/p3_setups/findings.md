# Search stage 3: price-action setups, findings

Run P3-0028. Footer of every table and figure: `run P3-0028 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`.

Discovery data only (programme v1.6 s3c). Costs: the effective spread of the entry hour (D-035 test, D-034 history start), published round-trip commission, no financing. A definition is a setup x filter x exit in one stage-1 cell; every one counts toward N, including those that produced no trade. Parts A and B are the stage-1 inner split by entry time; passing part B is not confirmation.

## 1. Counts

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 1845 | 0 | 0 | 2.49 | 0.0573 | 24 |
| tf=D1 | 900 | 0 | 0 | 1.22 | 0.0279 | 18 |
| tf=H1 | 345 | 0 | 0 | 0.47 | 0.0107 | 0 |
| tf=H4 | 600 | 0 | 0 | 0.81 | 0.0186 | 6 |

`tested` = definitions x cells (N for this stage). Expected by chance = tested x 0.00135 for part A, then x 0.023 for part B. These expectations treat definitions as independent; they are not (the same setup with three exits, or the same trades with and without a filter, share most of their trades), so the effective number of independent tests is smaller and the real chance count differs. By setup:

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance |
|---|---|---|---|---|---|
| setup=S1 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S10 | 12 | 0 | 0 | 0.02 | 0.0004 |
| setup=S11 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S12 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S13 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S2 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S3 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S4 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S5 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S6 | 177 | 0 | 0 | 0.24 | 0.0055 |
| setup=S7 | 36 | 0 | 0 | 0.05 | 0.0011 |
| setup=S8 | 27 | 0 | 0 | 0.04 | 0.0008 |
| setup=S9 | 177 | 0 | 0 | 0.24 | 0.0055 |

## 2. Setup by setup

**S1 (EMA break and retest).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 129808 trades in part A and 81899 in part B; pooled over all its definitions the mean R after costs is -0.071 in part A and -0.100 in part B. 81 of the 177 definitions have at least the part-A minimum of trades; 20 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S1-none-E3-D1-long:commodity, part A n=139 mean R 0.166 t 0.81, part B n=108 mean R -0.452 t -4.01. Worst: S1-none-E1-D1-long:etf_us, part A n=167 mean R -0.348 t -3.02, part B n=121 mean R -0.076 t -0.53.

**S10 (Session gap fill (H1)).** 12 definitions (setup x filter x exit x cell) over 1 cells on H1. It produced 3850 trades in part A and 2451 in part B; pooled over all its definitions the mean R after costs is -0.198 in part A and 0.017 in part B. 8 of the 12 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S10-none-E3-H1-long:index, part A n=548 mean R -0.123 t -1.42, part B n=346 mean R 0.049 t 0.45. Worst: S10-trend-E1-H1-long:index, part A n=295 mean R -0.267 t -3.33, part B n=166 mean R -0.122 t -1.16.

**S11 (Support bounce).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 649701 trades in part A and 393428 in part B; pooled over all its definitions the mean R after costs is -0.084 in part A and -0.103 in part B. 128 of the 177 definitions have at least the part-A minimum of trades; 17 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S11-none-E3-D1-recent:crypto, part A n=76 mean R 0.588 t 1.50, part B n=51 mean R -0.252 t -0.99. Worst: S11-trend-E3-H1-long:fx_cross, part A n=20323 mean R -0.187 t -11.47, part B n=10324 mean R -0.167 t -6.17.

**S12 (Resistance break and retest).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 134996 trades in part A and 85679 in part B; pooled over all its definitions the mean R after costs is -0.111 in part A and -0.141 in part B. 78 of the 177 definitions have at least the part-A minimum of trades; 18 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S12-trend-E3-D1-long:fx_major_minor, part A n=277 mean R 0.192 t 1.18, part B n=135 mean R -0.291 t -1.41. Worst: S12-none-E3-D1-long:etf_us, part A n=151 mean R -0.462 t -3.60, part B n=111 mean R -0.137 t -0.56.

**S13 (Trend pullback).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 66520 trades in part A and 43073 in part B; pooled over all its definitions the mean R after costs is -0.090 in part A and -0.127 in part B. 60 of the 177 definitions have at least the part-A minimum of trades; 14 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S13-none-E3-D1-long:fx_exotic, part A n=63 mean R 0.247 t 0.71, part B n=54 mean R -0.281 t -1.65. Worst: S13-none-E3-H4-recent:share_us, part A n=512 mean R -0.161 t -1.29, part B n=312 mean R -0.331 t -4.88.

**S2 (Fair value gap).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 309713 trades in part A and 224924 in part B; pooled over all its definitions the mean R after costs is -0.037 in part A and -0.111 in part B. 124 of the 177 definitions have at least the part-A minimum of trades; 10 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S2-trend-E3-D1-long:commodity, part A n=134 mean R 0.484 t 1.78, part B n=107 mean R -0.531 t -2.92. Worst: S2-trend-E3-D1-long:etf_us, part A n=91 mean R -0.534 t -3.25, part B n=119 mean R -0.224 t -1.33.

**S3 (Order block).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 206108 trades in part A and 144887 in part B; pooled over all its definitions the mean R after costs is -0.054 in part A and -0.112 in part B. 117 of the 177 definitions have at least the part-A minimum of trades; 10 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S3-none-E3-D1-recent:etf_us, part A n=98 mean R 0.354 t 0.64, part B n=93 mean R -0.349 t -1.64. Worst: S3-trend-E3-D1-long:index, part A n=95 mean R -0.362 t -2.27, part B n=176 mean R 0.015 t 0.09.

**S4 (Liquidity sweep (swing)).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 446188 trades in part A and 276662 in part B; pooled over all its definitions the mean R after costs is -0.131 in part A and -0.149 in part B. 122 of the 177 definitions have at least the part-A minimum of trades; 5 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S4-none-E3-D1-recent:crypto, part A n=73 mean R 0.402 t 0.55, part B n=52 mean R -0.242 t -0.60. Worst: S4-none-E3-D1-long:share_us, part A n=328 mean R -0.336 t -2.98, part B n=276 mean R 0.026 t 0.09.

**S5 (Liquidity sweep (previous day)).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 399913 trades in part A and 252497 in part B; pooled over all its definitions the mean R after costs is -0.104 in part A and -0.132 in part B. 147 of the 177 definitions have at least the part-A minimum of trades; 10 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S5-none-E3-D1-recent:crypto, part A n=102 mean R 2.065 t 1.94, part B n=65 mean R -0.721 t -5.66. Worst: S5-trend-E3-H4-recent:commodity, part A n=334 mean R -0.371 t -3.27, part B n=220 mean R -0.194 t -1.01.

**S6 (Sweep then fair value gap).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 96180 trades in part A and 69508 in part B; pooled over all its definitions the mean R after costs is -0.029 in part A and -0.055 in part B. 100 of the 177 definitions have at least the part-A minimum of trades; 15 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S6-none-E3-D1-recent:share_au, part A n=97 mean R 0.332 t 1.50, part B n=56 mean R -0.140 t -0.75. Worst: S6-none-E3-D1-recent:etf_us, part A n=88 mean R -0.395 t -2.36, part B n=50 mean R -0.396 t -2.08.

**S7 (VWAP reversion (H1)).** 36 definitions (setup x filter x exit x cell) over 3 cells on H1. It produced 754983 trades in part A and 481602 in part B; pooled over all its definitions the mean R after costs is -0.080 in part A and -0.101 in part B. 36 of the 36 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S7-trend-EN-H1-long:fx_major_minor, part A n=32450 mean R -0.032 t -3.26, part B n=20587 mean R -0.086 t -7.42. Worst: S7-trend_session-E3-H1-long:fx_cross, part A n=15693 mean R -0.151 t -7.48, part B n=9294 mean R -0.122 t -4.30.

**S8 (VWAP trend pullback (H1)).** 27 definitions (setup x filter x exit x cell) over 3 cells on H1. It produced 30701 trades in part A and 16312 in part B; pooled over all its definitions the mean R after costs is -0.107 in part A and -0.201 in part B. 21 of the 27 definitions have at least the part-A minimum of trades; 1 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S8-trend_session-E2-H1-long:fx_cross, part A n=313 mean R 0.139 t 1.37, part B n=248 mean R -0.144 t -1.44. Worst: S8-none-E3-H1-long:index, part A n=291 mean R -0.212 t -1.47, part B n=183 mean R 0.090 t 0.32.

**S9 (Exhaustion).** 177 definitions (setup x filter x exit x cell) over 15 cells on D1, H1, H4. It produced 4442 trades in part A and 4293 in part B; pooled over all its definitions the mean R after costs is 0.015 in part A and -0.114 in part B. 3 of the 177 definitions have at least the part-A minimum of trades; 9 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S9-none-E3-H1-long:fx_major_minor, part A n=273 mean R -0.016 t -0.17, part B n=319 mean R 0.006 t 0.06. Worst: S9-none-E2-H1-long:fx_major_minor, part A n=273 mean R -0.034 t -0.34, part B n=320 mean R 0.019 t 0.19.

## 3. Survivors

No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60% of instruments positive; part B: mean R > 0, weekly t >= 2, at least 60 trades (30 on D1), 60% of instruments). 0 definitions passed part A.

### Part-A passers and what happened in part B

No definition passed part A.

## 4. What was NOT found

- No definition of S1 (EMA break and retest), S10 (Session gap fill (H1)), S11 (Support bounce), S12 (Resistance break and retest), S13 (Trend pullback), S2 (Fair value gap), S3 (Order block), S4 (Liquidity sweep (swing)), S5 (Liquidity sweep (previous day)), S6 (Sweep then fair value gap), S7 (VWAP reversion (H1)), S8 (VWAP trend pullback (H1)), S9 (Exhaustion) passed part A.
- No survivor on D1 (900 definitions x cells tested, 0 passed part A).
- No survivor on H1 (345 definitions x cells tested, 0 passed part A).
- No survivor on H4 (600 definitions x cells tested, 0 passed part A).
- 129 of 1845 definitions x cells have a positive mean R in both parts; 0 of those have a weekly t of at least 2 in both parts and 0 have a weekly t of at least 3 in part A and 2 in part B whatever their trade count and share of instruments.
- 24 definitions x cells produced no trade at all (see the signal funnel); they count toward N.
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

Skipped instruments, cells and steps are listed in `tables/s3_skipped_units.csv` (29 entries).
