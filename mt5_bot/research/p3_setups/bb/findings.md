# Search stage 3: price-action setups, findings

Run P3-0070. Footer of every table and figure: `run P3-0070 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`.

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

**S1 (EMA break and retest).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 8894 trades in part A and 5121 in part B; pooled over all its definitions the mean R after costs is -0.065 in part A and -0.081 in part B. 14 of the 18 definitions have at least the part-A minimum of trades; 4 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S1-trend-E3-D1-long:fx_major_minor, part A n=304 mean R 0.141 t 1.11, part B n=119 mean R 0.125 t 0.54. Worst: S1-none-E2-D1-recent:share_us, part A n=536 mean R -0.236 t -2.68, part B n=391 mean R -0.194 t -1.71.

**S11 (Support bounce).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 28665 trades in part A and 22285 in part B; pooled over all its definitions the mean R after costs is -0.034 in part A and -0.173 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 1 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S11-trend-E3-D1-long:fx_major_minor, part A n=1706 mean R 0.143 t 2.28, part B n=855 mean R -0.157 t -2.43. Worst: S11-none-E3-H4-recent:share_us, part A n=2532 mean R -0.161 t -2.39, part B n=2486 mean R -0.260 t -4.92.

**S12 (Resistance break and retest).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 6783 trades in part A and 5520 in part B; pooled over all its definitions the mean R after costs is -0.034 in part A and -0.216 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 1 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S12-trend-E3-D1-long:fx_major_minor, part A n=277 mean R 0.192 t 1.18, part B n=135 mean R -0.291 t -1.41. Worst: S12-none-E3-H4-recent:share_us, part A n=703 mean R -0.227 t -2.24, part B n=737 mean R -0.413 t -4.69.

**S13 (Trend pullback).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 4548 trades in part A and 2948 in part B; pooled over all its definitions the mean R after costs is -0.092 in part A and -0.268 in part B. 12 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S13-none-E2-D1-long:fx_major_minor, part A n=237 mean R -0.020 t -0.19, part B n=107 mean R -0.115 t -0.80. Worst: S13-none-E3-H4-recent:share_us, part A n=511 mean R -0.160 t -1.28, part B n=312 mean R -0.331 t -4.88.

**S2 (Fair value gap).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 27073 trades in part A and 16584 in part B; pooled over all its definitions the mean R after costs is -0.012 in part A and -0.133 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 2 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S2-none-E3-D1-long:fx_major_minor, part A n=1958 mean R 0.071 t 1.02, part B n=896 mean R -0.027 t -0.29. Worst: S2-none-E1-H4-recent:share_us, part A n=3355 mean R -0.103 t -2.92, part B n=2298 mean R -0.114 t -2.80.

**S3 (Order block).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 16229 trades in part A and 10348 in part B; pooled over all its definitions the mean R after costs is -0.078 in part A and -0.130 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S3-trend-E3-H4-recent:share_us, part A n=765 mean R 0.198 t 1.44, part B n=636 mean R -0.270 t -2.54. Worst: S3-none-E3-H4-recent:share_us, part A n=1712 mean R -0.181 t -2.61, part B n=1130 mean R -0.135 t -1.50.

**S4 (Liquidity sweep (swing)).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 26257 trades in part A and 15693 in part B; pooled over all its definitions the mean R after costs is -0.079 in part A and -0.158 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S4-trend-E3-D1-long:fx_major_minor, part A n=994 mean R 0.109 t 1.10, part B n=507 mean R -0.181 t -1.56. Worst: S4-none-E2-D1-recent:share_us, part A n=1572 mean R -0.223 t -3.85, part B n=1026 mean R -0.144 t -2.07.

**S5 (Liquidity sweep (previous day)).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 60747 trades in part A and 34636 in part B; pooled over all its definitions the mean R after costs is -0.069 in part A and -0.206 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 2 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S5-trend-E3-D1-long:fx_major_minor, part A n=1787 mean R 0.053 t 0.73, part B n=962 mean R -0.287 t -3.20. Worst: S5-none-E2-D1-recent:share_us, part A n=3548 mean R -0.221 t -4.31, part B n=2000 mean R -0.152 t -2.58.

**S6 (Sweep then fair value gap).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 14807 trades in part A and 9138 in part B; pooled over all its definitions the mean R after costs is 0.000 in part A and -0.110 in part B. 15 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. Best definition by part-A mean R among those with enough trades: S6-trend-E2-H4-recent:share_us, part A n=895 mean R 0.148 t 1.95, part B n=663 mean R -0.087 t -1.06. Worst: S6-none-E2-H4-recent:share_us, part A n=1894 mean R -0.073 t -1.62, part B n=1182 mean R -0.050 t -0.87.

**S9 (Exhaustion).** 18 definitions (setup x filter x exit x cell) over 2 cells on D1, H4. It produced 578 trades in part A and 162 in part B; pooled over all its definitions the mean R after costs is -0.013 in part A and -0.369 in part B. 0 of the 18 definitions have at least the part-A minimum of trades; 0 of all definitions have a positive mean R in both parts, 0 passed part A of the survivor rule and 0 survived both. No definition has enough part-A trades to be ranked.

## 3. Survivors

No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60% of instruments positive; part B: mean R > 0, weekly t >= 2, at least 60 trades (30 on D1), 60% of instruments). 0 definitions passed part A.

### Part-A passers and what happened in part B

No definition passed part A.

## 4. What was NOT found

- No definition of S1 (EMA break and retest), S11 (Support bounce), S12 (Resistance break and retest), S13 (Trend pullback), S2 (Fair value gap), S3 (Order block), S4 (Liquidity sweep (swing)), S5 (Liquidity sweep (previous day)), S6 (Sweep then fair value gap), S9 (Exhaustion) passed part A.
- No survivor on D1 (120 definitions x cells tested, 0 passed part A).
- No survivor on H4 (60 definitions x cells tested, 0 passed part A).
- 10 of 180 definitions x cells have a positive mean R in both parts; 0 of those have a weekly t of at least 2 in both parts and 0 have a weekly t of at least 3 in part A and 2 in part B whatever their trade count and share of instruments.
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
