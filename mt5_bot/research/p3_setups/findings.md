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

## Why the setups lose (diagnostics, run P3-0033)

Diagnostic run P3-0033 on the cached data of P3-0028. It defines no variant, changes no rule and adds nothing to the registry or to N. Scopes: H1 forex, H4 forex and D1 shares, all filters and exits of the P3-0028 definitions pooled by trade count (table 1, 3) or the filter-none definitions of the nine named cells (table 2). Zero cost means spread 0 and commission 0 with the same signals, stops, floors, exits and one-position rule; zero spread changes which limit orders fill and which stops are hit, so the trade set differs and the cost per trade is a difference of two means over different trade sets. Details: `tables/d1_costs_by_definition.csv.gz`, `d1_costs_by_setup_tf.csv`, `d2_timing_by_definition.csv`, `d2_timing_by_setup.csv`, `d3_anatomy.csv`.

### H1 forex

**Table 1: gross mean R, cost per trade in R, net mean R (all parts)**

| setup | net trades | gross mean R | cost per trade (R) | net mean R | mean stop (A, part A) |
|---|---|---|---|---|---|
| S1 | 141910 | -0.013 | 0.078 | -0.092 | 1.49 |
| S11 | 745649 | -0.032 | 0.074 | -0.106 | 1.46 |
| S12 | 149770 | -0.026 | 0.111 | -0.138 | 0.97 |
| S13 | 75122 | -0.040 | 0.067 | -0.106 | 1.50 |
| S2 | 338979 | 0.025 | 0.103 | -0.078 | 1.08 |
| S3 | 233102 | 0.008 | 0.086 | -0.078 | 1.25 |
| S4 | 504132 | -0.049 | 0.101 | -0.150 | 1.00 |
| S5 | 262223 | -0.042 | 0.100 | -0.142 | 0.99 |
| S6 | 74955 | 0.008 | 0.052 | -0.044 | 2.13 |
| S7 | 1190332 | -0.017 | 0.071 | -0.089 | 1.32 |
| S8 | 44428 | -0.060 | 0.087 | -0.147 | 1.05 |
| S9 | 5127 | -0.013 | 0.032 | -0.045 | 2.13 |

At zero cost 9 of 12 setups still have a negative pooled mean R; the cost per trade ranges from 0.032 to 0.111 R. The net figures are the P3-0028 results.

**Table 2: comparison with random entries using the same stops (200 random sets per definition, seed 20261207, net of costs)**

| setup | definitions | mean R A | random mean A | mean R B | random mean B | above 95th both | below 5th both |
|---|---|---|---|---|---|---|---|
| S1 | 6 | -0.089 | -0.103 | -0.139 | -0.124 | 0 | 0 |
| S11 | 6 | -0.099 | -0.094 | -0.124 | -0.122 | 0 | 0 |
| S12 | 6 | -0.126 | -0.171 | -0.180 | -0.186 | 0 | 0 |
| S13 | 6 | -0.091 | -0.092 | -0.141 | -0.115 | 0 | 0 |
| S2 | 6 | -0.034 | -0.141 | -0.135 | -0.160 | 2 | 0 |
| S3 | 6 | -0.045 | -0.115 | -0.113 | -0.139 | 1 | 0 |
| S4 | 6 | -0.147 | -0.165 | -0.154 | -0.180 | 1 | 0 |
| S5 | 6 | -0.139 | -0.175 | -0.132 | -0.185 | 4 | 0 |
| S6 | 6 | -0.027 | -0.062 | -0.072 | -0.088 | 1 | 0 |
| S7 | 8 | -0.088 | -0.094 | -0.107 | -0.120 | 0 | 0 |
| S8 | 6 | -0.138 | -0.150 | -0.230 | -0.159 | 0 | 0 |
| S9 | 6 | -0.042 | -0.048 | -0.051 | -0.071 | 0 | 0 |

Of 74 definitions, 9 lie above the random 95th percentile in both parts and 0 below the 5th in both. Percentile cut-offs are strict (above 95, below 5).

**Table 3: win rate and average win / loss (filter none, exits E1-E3, all cells of the scope; exit shares of the same trades)**

| setup | trades | win rate | mean R winners | mean R losers | 0.5 A floor share | win rate (D2 cells) | random win rate | stop share | target share | time share |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 90646 | 26% | 2.120 | -0.888 | 1% | 26% | 26% | 56% | 15% | 3% |
| S11 | 342935 | 26% | 2.123 | -0.888 | 0% | 26% | 26% | 54% | 15% | 3% |
| S12 | 95922 | 24% | 2.505 | -0.960 | 15% | 24% | 23% | 64% | 16% | 1% |
| S13 | 29655 | 25% | 2.158 | -0.878 | 0% | 25% | 26% | 52% | 15% | 2% |
| S2 | 192377 | 25% | 2.404 | -0.916 | 0% | 25% | 24% | 59% | 17% | 1% |
| S3 | 123986 | 26% | 2.300 | -0.893 | 1% | 26% | 24% | 57% | 17% | 1% |
| S4 | 286363 | 24% | 2.464 | -0.950 | 10% | 24% | 23% | 65% | 17% | 1% |
| S5 | 163372 | 23% | 2.514 | -0.946 | 12% | 23% | 23% | 65% | 16% | 1% |
| S6 | 45024 | 31% | 1.697 | -0.805 | 2% | 31% | 29% | 46% | 13% | 10% |
| S7 | 427025 | 25% | 2.258 | -0.881 | 0% | 25% | 32% | 57% | 17% | 1% |
| S8 | 28254 | 22% | 2.527 | -0.946 | 0% | 22% | 23% | 65% | 16% | 0% |
| S9 | 3186 | 31% | 1.709 | -0.844 | 0% | 31% | 29% | 50% | 13% | 8% |

Win rate and average win and loss are in R per trade, net of costs; the random win rate is the pooled random sets of the D2 cells, compared with the definitions' win rate in the same cells.

### H4 forex

**Table 1: gross mean R, cost per trade in R, net mean R (all parts)**

| setup | net trades | gross mean R | cost per trade (R) | net mean R | mean stop (A, part A) |
|---|---|---|---|---|---|
| S1 | 32954 | -0.006 | 0.027 | -0.033 | 1.52 |
| S11 | 151434 | -0.010 | 0.027 | -0.037 | 1.45 |
| S12 | 35964 | -0.033 | 0.044 | -0.076 | 0.93 |
| S13 | 15598 | -0.081 | 0.024 | -0.105 | 1.55 |
| S2 | 87873 | 0.024 | 0.043 | -0.019 | 1.09 |
| S3 | 50650 | -0.000 | 0.039 | -0.040 | 1.13 |
| S4 | 109922 | -0.071 | 0.043 | -0.115 | 0.96 |
| S5 | 185863 | -0.055 | 0.046 | -0.101 | 0.90 |
| S6 | 39557 | 0.013 | 0.022 | -0.009 | 2.07 |
| S9 | 725 | 0.012 | 0.012 | 0.000 | 2.18 |

At zero cost 7 of 10 setups still have a negative pooled mean R; the cost per trade ranges from 0.012 to 0.046 R. The net figures are the P3-0028 results.

**Table 2: comparison with random entries using the same stops (200 random sets per definition, seed 20261207, net of costs)**

| setup | definitions | mean R A | random mean A | mean R B | random mean B | above 95th both | below 5th both |
|---|---|---|---|---|---|---|---|
| S1 | 3 | 0.004 | -0.031 | -0.034 | -0.054 | 0 | 0 |
| S11 | 3 | -0.007 | -0.026 | -0.033 | -0.045 | 0 | 0 |
| S12 | 3 | -0.068 | -0.062 | -0.061 | -0.080 | 0 | 0 |
| S13 | 3 | -0.074 | -0.012 | -0.165 | -0.038 | 0 | 0 |
| S2 | 3 | 0.005 | -0.041 | -0.049 | -0.064 | 0 | 0 |
| S3 | 3 | -0.012 | -0.039 | -0.064 | -0.060 | 0 | 0 |
| S4 | 3 | -0.088 | -0.057 | -0.124 | -0.078 | 0 | 1 |
| S5 | 3 | -0.091 | -0.062 | -0.084 | -0.081 | 0 | 0 |
| S6 | 3 | 0.018 | -0.020 | -0.016 | -0.036 | 0 | 0 |
| S9 | 3 | 0.174 | 0.001 | 0.062 | -0.011 | 0 | 0 |

Of 30 definitions, 0 lie above the random 95th percentile in both parts and 1 below the 5th in both. Percentile cut-offs are strict (above 95, below 5).

**Table 3: win rate and average win / loss (filter none, exits E1-E3, all cells of the scope; exit shares of the same trades)**

| setup | trades | win rate | mean R winners | mean R losers | 0.5 A floor share | win rate (D2 cells) | random win rate | stop share | target share | time share |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 24291 | 28% | 2.163 | -0.859 | 1% | 28% | 27% | 55% | 16% | 3% |
| S11 | 88938 | 27% | 2.188 | -0.865 | 0% | 28% | 27% | 54% | 17% | 2% |
| S12 | 26735 | 25% | 2.562 | -0.930 | 17% | 25% | 24% | 65% | 17% | 1% |
| S13 | 7799 | 25% | 2.080 | -0.848 | 0% | 25% | 27% | 51% | 15% | 2% |
| S2 | 59432 | 26% | 2.454 | -0.887 | 1% | 26% | 25% | 59% | 18% | 1% |
| S3 | 33584 | 25% | 2.485 | -0.888 | 1% | 25% | 25% | 60% | 17% | 1% |
| S4 | 75741 | 23% | 2.587 | -0.938 | 11% | 23% | 24% | 66% | 17% | 1% |
| S5 | 120942 | 24% | 2.586 | -0.941 | 14% | 24% | 24% | 66% | 18% | 0% |
| S6 | 26399 | 30% | 1.845 | -0.797 | 2% | 30% | 29% | 47% | 14% | 7% |
| S9 | 536 | 32% | 1.839 | -0.879 | 0% | 35% | 30% | 53% | 13% | 8% |

Win rate and average win and loss are in R per trade, net of costs; the random win rate is the pooled random sets of the D2 cells, compared with the definitions' win rate in the same cells.

### D1 shares

**Table 1: gross mean R, cost per trade in R, net mean R (all parts)**

| setup | net trades | gross mean R | cost per trade (R) | net mean R | mean stop (A, part A) |
|---|---|---|---|---|---|
| S1 | 5043 | -0.080 | 0.079 | -0.159 | 1.21 |
| S11 | 11405 | 0.028 | 0.073 | -0.045 | 1.37 |
| S12 | 2689 | -0.124 | 0.111 | -0.235 | 0.94 |
| S13 | 1260 | 0.057 | 0.076 | -0.018 | 1.51 |
| S2 | 11249 | 0.020 | 0.101 | -0.082 | 1.12 |
| S3 | 8950 | -0.051 | 0.069 | -0.120 | 1.10 |
| S4 | 14039 | -0.056 | 0.108 | -0.164 | 0.98 |
| S5 | 28757 | -0.021 | 0.103 | -0.124 | 0.99 |
| S6 | 5614 | 0.006 | 0.058 | -0.052 | 2.03 |
| S9 | 312 | -0.238 | 0.025 | -0.263 | 2.17 |

At zero cost 6 of 10 setups still have a negative pooled mean R; the cost per trade ranges from 0.025 to 0.111 R. The net figures are the P3-0028 results.

**Table 2: comparison with random entries using the same stops (200 random sets per definition, seed 20261207, net of costs)**

| setup | definitions | mean R A | random mean A | mean R B | random mean B | above 95th both | below 5th both |
|---|---|---|---|---|---|---|---|
| S1 | 6 | -0.104 | -0.102 | -0.166 | -0.177 | 0 | 0 |
| S11 | 6 | -0.016 | -0.027 | -0.125 | -0.103 | 0 | 0 |
| S12 | 6 | -0.021 | -0.103 | -0.405 | -0.160 | 0 | 0 |
| S13 | 6 | -0.452 | 0.316 | -0.010 | 0.160 | 0 | 1 |
| S2 | 6 | -0.062 | -0.027 | -0.112 | -0.101 | 0 | 1 |
| S3 | 6 | -0.051 | -0.045 | -0.106 | -0.134 | 0 | 0 |
| S4 | 6 | -0.208 | -0.110 | -0.156 | -0.211 | 0 | 0 |
| S5 | 6 | -0.130 | -0.119 | -0.150 | -0.214 | 0 | 0 |
| S6 | 6 | 0.001 | 0.019 | -0.074 | -0.066 | 0 | 0 |
| S9 | 6 | 0.222 | -0.087 | -1.010 | -0.150 | 0 | 0 |

Of 60 definitions, 0 lie above the random 95th percentile in both parts and 2 below the 5th in both. Percentile cut-offs are strict (above 95, below 5).

**Table 3: win rate and average win / loss (filter none, exits E1-E3, all cells of the scope; exit shares of the same trades)**

| setup | trades | win rate | mean R winners | mean R losers | 0.5 A floor share | win rate (D2 cells) | random win rate | stop share | target share | time share |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 4584 | 24% | 2.344 | -0.946 | 10% | 23% | 23% | 55% | 16% | 1% |
| S11 | 8059 | 27% | 2.350 | -0.923 | 4% | 25% | 26% | 49% | 18% | 1% |
| S12 | 2204 | 20% | 2.622 | -0.999 | 23% | 21% | 23% | 63% | 15% | 0% |
| S13 | 630 | 27% | 2.198 | -0.861 | 4% | 28% | 31% | 40% | 20% | 0% |
| S2 | 9673 | 25% | 2.512 | -0.960 | 6% | 25% | 26% | 54% | 18% | 1% |
| S3 | 7698 | 24% | 2.595 | -0.956 | 5% | 23% | 25% | 54% | 17% | 0% |
| S4 | 12209 | 22% | 2.676 | -0.996 | 23% | 22% | 22% | 61% | 17% | 1% |
| S5 | 24964 | 24% | 2.560 | -1.003 | 20% | 23% | 23% | 59% | 18% | 1% |
| S6 | 4811 | 29% | 1.967 | -0.862 | 4% | 29% | 30% | 44% | 16% | 5% |
| S9 | 279 | 23% | 1.934 | -0.945 | 4% | 29% | 28% | 56% | 12% | 3% |

Win rate and average win and loss are in R per trade, net of costs; the random win rate is the pooled random sets of the D2 cells, compared with the definitions' win rate in the same cells.

These are descriptions of the P3-0028 results; no rule or parameter is changed by them.
