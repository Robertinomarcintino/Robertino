# Phase 3, search stage 2: findings (discovery data only)

Programme v1.5 section 3b. Four logged runs, one per mechanism: **M1 P3-0023, M2 P3-0024, M3 P3-0025, M4 P3-0026**. Data hash `8c1cdac9326c644a` (all four). Cost model `cm-mt5-0.1` with the D-035 spread test. Both parts A and B are discovery data; passing B is not confirmation. Nothing here is a candidate and nothing is a recommendation to trade.

Table headers: M1 `run P3-0023 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery, long track) | cost model cm-mt5-0.1 | 2026-12-03`; M2 `run P3-0024 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`; M3 `run P3-0025 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`; M4 `run P3-0026 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`.

**Costs.** Effective spread (H1: the bar's own hour; H4 and D1: the first hour at or after the open that passes the D-035 test) plus the published round-trip commission. **No financing is charged** (the screening engine has none; anything that holds up must be re-run in the event simulator with financing). The hourly median spreads come from the last 40 days of tick data (10 for shares) and are applied to the whole history, including 1999-2018.

**Counting.** 152 new definitions (M1 12, M2 20, M3 8, M4 112) in `reports/registry_stage2.csv`; cumulative N before this run 28,497, after it 28,649 (the lead merges the file into `registry.csv`; this run did not write to it).

## 1. Summary

| mechanism | definitions | positive in both parts | above 95th pct of random in both parts | best case in plain words |
|---|---|---|---|---|
| M1 weekend-gap fade (H1 FX) | 12 | 5 of 12 | 10 of 12 (5 also positive) | majors/minors, gap above 1 A, 32-bar exit: +0.148 R per trade in A (t 2.7), +0.030 R in B (t 0.5); in A the gain came mostly from fading gaps up, in B from fading gaps down |
| M2 turn of the month (D1) | 20 | 8 of 20 | 5 of 20 (3 also positive) | recent-track shares in 2020-2021 (long, first three days): +0.242 R in A (t 2.7), +0.181 R in B over only 9 months (AU shares); the long-track cells (decades of data) and the FX placebo show nothing |
| M3 pooled boosted trees (H4, D1) | 8 | not defined (judged once, on B): top 10% positive in B in 5 of 8, with weekly t >= 2 in 1 | no random benchmark specified for M3 | long track, D1, long side, top 10%: +0.075 R in B (weekly t 2.1, 52% of instruments positive) against -0.011 R for all events; not a pass (needs 60% of instruments) |
| M4 yardsticks Y1-Y4 (reference line) | 112 | 10 of 112 | 7 of 112 above 95th pct of random entries over the whole period (3 also positive in both parts) | Y2 (EMA 20/60 cross) on FX majors and minors H1 at the 99.6th percentile of random entries while still losing -0.017 R per trade; the reference rules as a whole lose after costs (trade-weighted mean -0.040 R) |

Reading the columns. *Positive in both parts* means mean R after costs above zero in part A and in part B (definitions pooled over both gap directions for M1). *Above the 95th percentile* means the definition's mean R is at or above the 95th percentile of 1,000 random sets in both parts; for M1 the random sets have the same entries and random direction, so this measures whether the direction is better than a coin flip, not whether it makes money (random direction itself loses the cost of every trade). That is why 'above 95th' is far more common than 'positive'. A coin flip would put about 1 in 4 definitions positive in both parts; the definitions inside a mechanism are strongly related (same entries, different exits), so counts of passes overstate the number of independent tests.

## 2. M1 weekend-gap fade in forex (run P3-0023)

Definitions as in programme 3b: break of more than 30 hours between bar open times, gap = (open of the second bar - last close before the break) / ATR(20) of the last bar before the break, trade against the gap at the open of the second bar when |gap| > g (g = 0.5 or 1.0), stop 2 A, exits T8, T32 or a limit at Friday's close with a 32-bar time exit. H1, long track, 18 majors and minors, 10 crosses. Parts: A before 2013-01-01, B from then (entry time). Weekend t = one-sample t of the sum of R over all pairs entered in the same weekend (key: ISO week of the last bar before the break); at least 10 weekends are needed. Random benchmark: same entry bars and exits, direction drawn at random per trade, 1,000 sets, seed 20261206.

**Spread test.** 0 of 12148 break signals at g = 0.5 and 0 of 5648 at g = 1.0 were moved or dropped: the entry bar (second bar after the reopen, Monday 02:00 server time in most weeks) never failed the D-035 test. Across all 28 pairs the hours that fail the test are the daily roll-over hour 00:00 (every pair) and, for USDCAD and USDJPY, hour 23 on some weekdays; none of them is the entry bar of a weekend signal. The fallback rule therefore never changed a trade in this run.

| group | g | breaks >30 h | signals |gap|>g | entry moved | dropped | traded |
|---|---|---|---|---|---|---|
| fx_cross | 0.5 | 8705 | 4385 | 0 | 0 | 4385 |
| fx_cross | 1.0 | 8705 | 1938 | 0 | 0 | 1938 |
| fx_major_minor | 0.5 | 14416 | 7763 | 0 | 0 | 7763 |
| fx_major_minor | 1.0 | 14416 | 3710 | 0 | 0 | 3710 |

### 2.1 The 12 definitions, both gap directions pooled, parts A and B

`pctile` = percentile of the definition's mean R among the 1,000 random-direction sets. `inst+` = share of instruments with a positive sum of R. `t` = weekend-sum t.

| cell | g | exit | n A | mean R A | PF A | win A | t A | inst+ A | pctile A | n B | mean R B | PF B | win B | t B | inst+ B | pctile B | mean R all | t all | pctile all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_cross | 0.5 | T8 | 2746 | -0.005 | 0.98 | 0.49 | -0.27 | 0.30 | 99 | 1639 | -0.021 | 0.92 | 0.47 | -0.79 | 0.40 | 98 | -0.011 | -0.70 | 100 |
| fx_cross | 0.5 | T32 | 2746 | +0.062 | 1.13 | 0.45 | 1.66 | 0.80 | 100 | 1638 | -0.028 | 0.95 | 0.41 | -0.56 | 0.40 | 95 | +0.028 | 0.94 | 100 |
| fx_cross | 0.5 | TGT | 2746 | +0.059 | 1.21 | 0.71 | 2.75 | 0.80 | 100 | 1638 | -0.024 | 0.93 | 0.64 | -0.81 | 0.20 | 96 | +0.028 | 1.60 | 100 |
| fx_cross | 1.0 | T8 | 1174 | -0.013 | 0.95 | 0.50 | -0.41 | 0.30 | 97 | 764 | +0.005 | 1.02 | 0.49 | 0.12 | 0.60 | 100 | -0.006 | -0.24 | 100 |
| fx_cross | 1.0 | T32 | 1174 | +0.103 | 1.20 | 0.45 | 1.77 | 0.80 | 100 | 764 | -0.011 | 0.98 | 0.40 | -0.14 | 0.60 | 85 | +0.058 | 1.23 | 100 |
| fx_cross | 1.0 | TGT | 1174 | +0.076 | 1.20 | 0.61 | 1.87 | 0.80 | 100 | 764 | +0.001 | 1.00 | 0.55 | 0.02 | 0.50 | 98 | +0.046 | 1.45 | 100 |
| fx_major_minor | 0.5 | T8 | 4702 | -0.018 | 0.94 | 0.49 | -0.93 | 0.33 | 91 | 3061 | +0.000 | 1.00 | 0.50 | 0.02 | 0.33 | 100 | -0.011 | -0.72 | 100 |
| fx_major_minor | 0.5 | T32 | 4702 | +0.089 | 1.17 | 0.44 | 2.45 | 0.83 | 100 | 3059 | +0.025 | 1.05 | 0.41 | 0.61 | 0.50 | 100 | +0.064 | 2.33 | 100 |
| fx_major_minor | 0.5 | TGT | 4702 | +0.024 | 1.07 | 0.68 | 1.18 | 0.61 | 100 | 3059 | +0.021 | 1.07 | 0.67 | 0.94 | 0.67 | 100 | +0.023 | 1.51 | 100 |
| fx_major_minor | 1.0 | T8 | 2226 | -0.003 | 0.99 | 0.51 | -0.09 | 0.50 | 99 | 1484 | +0.021 | 1.07 | 0.52 | 0.61 | 0.67 | 100 | +0.007 | 0.32 | 100 |
| fx_major_minor | 1.0 | T32 | 2226 | +0.148 | 1.29 | 0.45 | 2.70 | 0.83 | 100 | 1484 | +0.030 | 1.05 | 0.41 | 0.51 | 0.56 | 100 | +0.101 | 2.49 | 100 |
| fx_major_minor | 1.0 | TGT | 2226 | +0.057 | 1.14 | 0.60 | 1.65 | 0.78 | 100 | 1484 | +0.037 | 1.09 | 0.59 | 0.96 | 0.61 | 100 | +0.049 | 1.89 | 100 |

### 2.2 Gap up against gap down (g = 0.5, exit T32)

Gap up means the trade is a short, gap down a long. `pctile` columns compare with random direction among the same subset of trades.

| cell | gap | trade | part | n | mean R | PF | win | weekend t | weekends | inst+ | random mean R | pctile mean R | pctile t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_cross | up | short | A | 1324 | +0.132 | 1.27 | 0.47 | 2.56 | 506 | 0.80 | -0.048 | 100 | 100 |
| fx_cross | up | short | B | 1039 | -0.077 | 0.86 | 0.38 | -1.26 | 263 | 0.40 | -0.074 | 47 | 72 |
| fx_cross | up | short | all | 2363 | +0.040 | 1.08 | 0.43 | 1.00 | 769 | 0.60 | -0.060 | 100 | 100 |
| fx_cross | down | long | A | 1422 | -0.003 | 0.99 | 0.42 | -0.05 | 524 | 0.50 | -0.026 | 78 | 78 |
| fx_cross | down | long | B | 599 | +0.057 | 1.11 | 0.46 | 0.69 | 202 | 0.40 | -0.069 | 100 | 99 |
| fx_cross | down | long | all | 2021 | +0.015 | 1.03 | 0.43 | 0.36 | 726 | 0.60 | -0.039 | 99 | 98 |
| fx_cross | both | both | A | 2746 | +0.062 | 1.13 | 0.45 | 1.66 | 656 | 0.80 | -0.037 | 100 | 100 |
| fx_cross | both | both | B | 1638 | -0.028 | 0.95 | 0.41 | -0.56 | 302 | 0.40 | -0.074 | 95 | 97 |
| fx_cross | both | both | all | 4384 | +0.028 | 1.06 | 0.43 | 0.94 | 958 | 0.70 | -0.050 | 100 | 100 |
| fx_major_minor | up | short | A | 2330 | +0.133 | 1.27 | 0.45 | 3.04 | 635 | 0.89 | -0.001 | 100 | 100 |
| fx_major_minor | up | short | B | 1876 | -0.057 | 0.90 | 0.38 | -1.32 | 295 | 0.33 | -0.060 | 52 | 69 |
| fx_major_minor | up | short | all | 4206 | +0.048 | 1.09 | 0.42 | 1.54 | 930 | 0.61 | -0.026 | 100 | 100 |
| fx_major_minor | down | long | A | 2372 | +0.045 | 1.08 | 0.43 | 1.05 | 658 | 0.72 | +0.013 | 90 | 78 |
| fx_major_minor | down | long | B | 1183 | +0.156 | 1.31 | 0.46 | 2.46 | 262 | 0.67 | -0.040 | 100 | 100 |
| fx_major_minor | down | long | all | 3555 | +0.082 | 1.16 | 0.44 | 2.31 | 920 | 0.78 | -0.004 | 100 | 100 |
| fx_major_minor | both | both | A | 4702 | +0.089 | 1.17 | 0.44 | 2.45 | 713 | 0.83 | +0.008 | 100 | 100 |
| fx_major_minor | both | both | B | 3059 | +0.025 | 1.05 | 0.41 | 0.61 | 308 | 0.50 | -0.052 | 100 | 100 |
| fx_major_minor | both | both | all | 7761 | +0.064 | 1.12 | 0.43 | 2.33 | 1021 | 0.83 | -0.016 | 100 | 100 |

### 2.3 What it shows

- **Pooled over both directions:** 5 of 12 definitions are positive in both parts (all of them with the 32-bar exit or the target exit; none with the 8-bar exit, which loses after costs in both cells and both parts or is flat). Their size is small: between +0.001 and +0.037 R per trade in part B, against +0.024 to +0.148 in part A. The weekend t in part B is below 1.0 for all of them (best 0.96); in part A the highest of the 12 is 2.75 (fx_cross, g = 0.5, TGT). **No definition has weekend t of 2 or more in both parts.**

- **The direction that earns changes between the parts.** For majors and minors, g = 0.5, T32: gap-up fades (shorts) earn +0.133 R in A (t 3.0) and -0.057 R in B (t -1.3); gap-down fades (longs) earn +0.045 R in A (t 1.1) and +0.156 R in B (t 2.5). The pooled positive result in both parts is therefore the sum of two halves that trade places, not one stable effect. The same swap appears in the crosses (shorts +0.132 R in A and -0.077 R in B; longs -0.003 R in A and +0.057 R in B).

- **Against random direction** the fade does better than a coin flip in 10 of 12 definitions in both parts (the gap direction matters: with-gap trades lose more than against-gap trades). That is a statement about direction, and it is the weaker one: random direction pays the cost on every trade and has a negative mean.

- **Instruments.** Majors and minors, g = 0.5, T32: 83% of pairs positive in A and 50% in B; crosses, same definition: 80% and 40%. At most 3 of the 12 definitions have 60% of instruments positive in both parts.

- **Cumulative R** (figure `figures/m1_cum_r_g0.5_T32.png`, sum over all pairs by entry date, no sizing): majors and minors +494 R over 7763 trades, crosses +125 R over 4385 trades, over 20 years. That is about +0.064 and +0.028 R per trade: small next to the stop of 2 A and to the weekend gaps that can jump it (share of trades whose stop was filled at a gap open, majors and minors, g = 0.5, T32: 0.5%).

- **Target exit.** The limit at Friday's close is reached by 66% of trades (majors and minors, g = 0.5) and lifts the win rate to about two thirds, but the higher win rate does not give a higher mean R than the plain 32-bar exit. The target is compared with the ask for shorts (outcome-library convention); trades whose target already lay behind the entry: 0 in total.


![M1 mean R](figures/m1_mean_r_by_definition.png)

![M1 cumulative R](figures/m1_cum_r_g0.5_T32.png)

## 3. M2 turn of the month (run P3-0024)

D1. Long: open of the first bar of a month to the close of its third bar. Short: open of the third-last weekday to the close of the last weekday (or the last bar of the month). Stop 2 A. All 10 listed cells exist in the stage-1 cell list (none skipped). Parts A / B by entry time; boundary per cell as in stage 1 (long track: 2013-01-01; recent track: 60%% of the cell's bars, which falls between 2020-01 and 2021-08, see `tables/m2_cells.csv`). t = one-sample t of monthly sums over instruments; random sets: entry day drawn within the same month and instrument, same direction and holding bars, 1,000 sets, seed 20261207.

**Length of the samples.** The recent-track D1 cells have only 2 to 6 years of D1 history and part B holds 5 to 24 months, so the monthly t of part B is undefined (fewer than 10 months) in 8 of 12 recent-track rows. Those rows rest on mean R and the random band only.

| cell | side | n A | mean R A | PF A | win A | t A | months A | inst+ A | pctile A | n B | mean R B | PF B | win B | t B | months B | inst+ B | pctile B | mean R all | t all | pctile all | pctile t all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| long index | long | 637 | +0.021 | 1.10 | 0.54 | 0.44 | 155 | 0.60 | 96 | 968 | -0.057 | 0.79 | 0.49 | -1.05 | 72 | 0.21 | 0 | -0.026 | -0.68 | 3 | 17 |
| long index | short | 617 | -0.071 | 0.73 | 0.48 | -1.50 | 154 | 0.10 | 2 | 966 | -0.016 | 0.92 | 0.44 | -0.36 | 72 | 0.43 | 94 | -0.037 | -1.16 | 42 | 79 |
| long etf_us | long | 627 | -0.040 | 0.85 | 0.49 | -0.84 | 179 | 0.14 | 89 | 504 | -0.095 | 0.67 | 0.48 | -1.80 | 72 | 0.00 | 5 | -0.064 | -1.82 | 45 | 95 |
| long etf_us | short | 609 | -0.095 | 0.63 | 0.42 | -2.15 | 174 | 0.00 | 9 | 490 | -0.068 | 0.72 | 0.44 | -1.55 | 70 | 0.00 | 28 | -0.083 | -2.65 | 8 | 62 |
| long share_us | long | 557 | +0.015 | 1.06 | 0.51 | 0.43 | 275 | 0.40 | 99 | 453 | -0.001 | 1.00 | 0.50 | -0.01 | 72 | 0.57 | 42 | +0.008 | 0.28 | 91 | 90 |
| long share_us | short | 543 | -0.071 | 0.72 | 0.46 | -2.13 | 268 | 0.00 | 54 | 445 | -0.040 | 0.83 | 0.47 | -1.04 | 71 | 0.14 | 98 | -0.057 | -2.27 | 96 | 99 |
| recent share_us | long | 2678 | +0.122 | 1.70 | 0.59 | 2.14 | 63 | 0.77 | 100 | 1572 | +0.066 | 1.34 | 0.56 | n/a | 6 | 0.65 | 94 | +0.102 | 2.33 | 100 | 100 |
| recent share_us | short | 2694 | +0.029 | 1.16 | 0.48 | 0.45 | 61 | 0.52 | 100 | 1572 | +0.020 | 1.10 | 0.50 | n/a | 6 | 0.53 | 100 | +0.026 | 0.48 | 100 | 100 |
| recent etf_us | long | 296 | +0.267 | 2.35 | 0.66 | 2.05 | 24 | 1.00 | 100 | 194 | +0.031 | 1.15 | 0.53 | 0.27 | 11 | 0.56 | 85 | +0.174 | 1.91 | 100 | 99 |
| recent etf_us | short | 282 | +0.206 | 2.33 | 0.52 | 1.53 | 23 | 0.93 | 100 | 198 | +0.048 | 1.25 | 0.52 | 0.40 | 11 | 0.67 | 100 | +0.141 | 1.53 | 100 | 100 |
| recent share_au | long | 462 | +0.242 | 2.85 | 0.68 | 2.74 | 14 | 0.91 | 100 | 297 | +0.181 | 2.53 | 0.65 | n/a | 9 | 0.88 | 100 | +0.218 | 3.81 | 100 | 100 |
| recent share_au | short | 428 | +0.227 | 2.67 | 0.67 | 2.07 | 13 | 0.97 | 100 | 297 | -0.061 | 0.73 | 0.45 | n/a | 9 | 0.39 | 100 | +0.109 | 1.45 | 100 | 100 |
| recent share_uk | long | 239 | +0.260 | 4.13 | 0.72 | 2.44 | 18 | 0.88 | 100 | 165 | +0.093 | 1.67 | 0.62 | n/a | 5 | 0.64 | 84 | +0.192 | 3.03 | 100 | 100 |
| recent share_uk | short | 242 | +0.042 | 1.26 | 0.55 | 0.77 | 18 | 0.64 | 100 | 165 | -0.031 | 0.83 | 0.47 | n/a | 5 | 0.33 | 100 | +0.013 | 0.28 | 100 | 100 |
| recent share_de | long | 76 | +0.176 | 2.36 | 0.59 | 2.33 | 52 | 0.86 | 100 | 49 | +0.060 | 1.35 | 0.57 | n/a | 7 | 0.57 | 52 | +0.131 | 2.20 | 100 | 99 |
| recent share_de | short | 76 | -0.015 | 0.93 | 0.49 | -0.26 | 52 | 0.57 | 95 | 49 | -0.131 | 0.45 | 0.31 | n/a | 7 | 0.00 | 74 | -0.060 | -1.11 | 95 | 95 |
| recent share_europe_other | long | 171 | -0.040 | 0.86 | 0.47 | -0.41 | 23 | 0.25 | 18 | 192 | +0.253 | 3.26 | 0.67 | 5.07 | 24 | 1.00 | 100 | +0.115 | 2.04 | 100 | 98 |
| recent share_europe_other | short | 172 | -0.008 | 0.97 | 0.45 | -0.11 | 23 | 0.62 | 81 | 191 | +0.086 | 1.43 | 0.56 | 1.31 | 24 | 0.75 | 100 | +0.041 | 0.87 | 100 | 100 |
| long fx_major_minor (placebo) | long | 3154 | +0.001 | 1.00 | 0.51 | 0.05 | 311 | 0.56 | 68 | 1296 | +0.002 | 1.01 | 0.49 | 0.08 | 72 | 0.67 | 68 | +0.001 | 0.09 | 75 | 74 |
| long fx_major_minor (placebo) | short | 3153 | -0.021 | 0.91 | 0.47 | -1.77 | 311 | 0.39 | 19 | 1293 | -0.004 | 0.98 | 0.49 | -0.19 | 72 | 0.56 | 72 | -0.016 | -1.59 | 34 | 43 |

### 3.1 What it shows

- **Long-track cells (indices, US funds, US shares; decades of data) show no turn-of-month effect.** Long side, parts A / B: index +0.021 / -0.057 R, US funds -0.040 / -0.095 R, US shares +0.015 / -0.001 R. Short side: index -0.071 / -0.016, funds -0.095 / -0.068, shares -0.071 / -0.040 R. None is positive in both parts on the short side; on the long side none passes both parts.

- **Recent-track cells (2016-2021, mostly 2020-2021) are positive**: the long side is positive in both parts in 5 of 6 cells and the short side in 2 of 6 (see table; 3 of the 12 recent-track definitions are positive in both parts and above the 95th percentile of random days in both parts: share_us short; etf_us short; share_au long). The sample is one strongly rising market, a few dozen months, and part B is at most 24 months and often 5-11. The edge over random days within the month is visible in the table, but the period is too short to separate a month-end flow effect from the market's rise in 2020-2021, and the same rule shows nothing over the decades of the long-track cells.

- **Placebo.** Long-track forex majors and minors (no month-end flow reason): long +0.001 R, short -0.016 R over all parts, i.e. nothing, as it should be.

- **By calendar year** (`tables/m2_by_year.csv`): years with a positive mean R / years with trades, long side: long-track etf_us 7/21; long-track fx_major_minor 15/32; long-track index 8/19; long-track share_us 14/29; recent-track etf_us 3/3; recent-track share_au 2/2; recent-track share_de 4/5; recent-track share_europe_other 3/4; recent-track share_uk 2/2; recent-track share_us 3/6. Short side: long-track etf_us 5/21; long-track fx_major_minor 15/32; long-track index 6/19; long-track share_us 9/29; recent-track etf_us 2/3; recent-track share_au 1/2; recent-track share_de 1/5; recent-track share_europe_other 3/4; recent-track share_uk 1/2; recent-track share_us 3/6.

- **Cumulative R** for the long side in share_us (figure `figures/m2_cum_r_long_share_us.png`): long track +8 R over 1010 trades (7 shares, 1990-2018); recent track +432 R over 4250 trades (2016-2021).


![M2 mean R](figures/m2_mean_r_by_cell.png)

![M2 cumulative R](figures/m2_cum_r_long_share_us.png)

## 4. M3 one model across markets (run P3-0025)

One `HistGradientBoostingRegressor` (depth 3, learning rate 0.05, 300 rounds, 200 samples per leaf, no early stopping, random_state 20261205) per track, timeframe and direction, trained on part-A T32 events of all cells of that track and timeframe, all stage-1 features as causal ranks plus the group as an integer-coded categorical input. Each cell keeps its stage-1 boundary; the 64 bars before each boundary are dropped. Thresholds for the top 10%% and top 2%% come from part-A predictions (pooled over the cells of the model). Judged once on part B. Weekly t as stage 1. The base is the mean R of all part-B events (unconditional).

| track | tf | side | selection | A events (train) | B events | B selected | mean R B | weekly t B | inst+ B | B base mean R | excess | mean R A (in sample) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| long | H4 | long | top10 | 436181 | 278624 | 31095 | +0.009 | 0.20 | 0.50 | -0.044 | +0.054 | +0.62 |
| long | H4 | long | top2 | 436181 | 278624 | 6275 | +0.105 | 1.07 | 0.62 | -0.044 | +0.150 | +1.17 |
| long | H4 | short | top10 | 436181 | 278624 | 22485 | -0.073 | -1.97 | 0.23 | -0.008 | -0.065 | +0.62 |
| long | H4 | short | top2 | 436181 | 278624 | 2974 | -0.042 | -0.37 | 0.52 | -0.008 | -0.033 | +1.21 |
| long | D1 | long | top10 | 151616 | 107053 | 9552 | +0.075 | 2.11 | 0.52 | -0.011 | +0.086 | +1.14 |
| long | D1 | long | top2 | 151616 | 107053 | 1514 | +0.050 | 0.62 | 0.49 | -0.011 | +0.061 | +2.07 |
| long | D1 | short | top10 | 151616 | 107053 | 10801 | -0.182 | -4.97 | 0.29 | -0.108 | -0.074 | +1.01 |
| long | D1 | short | top2 | 151616 | 107053 | 1697 | -0.219 | -3.52 | 0.39 | -0.108 | -0.112 | +1.87 |
| recent | H4 | long | top10 | 41872 | 76938 | 15693 | +0.100 | 0.91 | 0.57 | -0.035 | +0.135 | +1.97 |
| recent | H4 | long | top2 | 41872 | 76938 | 4188 | +0.116 | 0.80 | 0.63 | -0.035 | +0.151 | +2.95 |
| recent | H4 | short | top10 | 41872 | 76938 | 4306 | +0.126 | 1.08 | 0.39 | -0.106 | +0.233 | +1.87 |
| recent | H4 | short | top2 | 41872 | 76938 | 619 | +0.656 | 1.45 | 0.34 | -0.106 | +0.763 | +4.34 |
| recent | D1 | long | top10 | 2174 | 11469 | 571 | +0.052 | 0.35 | 0.44 | +0.236 | -0.183 | +3.57 |
| recent | D1 | long | top2 | 2174 | 11469 | 138 | -0.450 | -5.57 | 0.40 | +0.236 | -0.685 | +8.91 |
| recent | D1 | short | top10 | 2174 | 11469 | 533 | -0.300 | -3.66 | 0.21 | -0.231 | -0.069 | +2.73 |
| recent | D1 | short | top2 | 2174 | 11469 | 5 | +1.066 | n/a | 0.67 | -0.231 | +1.297 | +5.53 |

### 4.1 What it shows

- Top 10%: mean R in B above zero in 5 of 8 models, weekly t of at least 2 in 1 (long track, D1, long side: +0.075 R, t 2.11, but only 52% of instruments positive, below the 60% rule). Top 2%: weekly t of at least 2 in 0.

- The selection beats the unconditional base of its own model in part B in 4 of 8 top-10% rows, but in sample (part A) the same selections earn +0.6 to +3.6 R per trade, so the models overfit as in stage 1c; the correlation between prediction and outcome in part B is between -0.070 and +0.044.

- Short-side models lose more than the base in the long-track cells (D1 short top 10%: -0.182 R against a base of -0.108; H4 short: -0.073 against -0.008). The recent-track D1 models were trained on only 2174 part-A events (an event needs 500 bars of rank history, rare in 2-3 year histories) and are not informative.

- Per group (table below, 50 model-group rows at top 10%): 2 have positive mean R and weekly t of at least 2 in part B. The largest is long-track forex majors and minors, D1, long side (+0.270 R, t 3.88, 67% of instruments positive, base -0.017). With 50 rows to look at, one or two such cells are what chance alone would give; it is listed as the best case of M3 and as nothing more.


### 4.2 Per group, top 10%, part B

| track | tf | side | group | B selected | mean R B | weekly t B | inst+ B | group base mean R B | group base t B |
|---|---|---|---|---|---|---|---|---|---|
| long | H4 | long | etf_us | 0 | n/a | n/a | n/a | n/a | n/a |
| long | H4 | long | fx_cross | 6226 | +0.104 | 1.33 | 0.70 | -0.070 | -1.43 |
| long | H4 | long | fx_major_minor | 16133 | -0.017 | -0.45 | 0.39 | -0.035 | -2.06 |
| long | H4 | long | index | 8316 | -0.025 | -0.22 | 0.50 | -0.042 | -0.41 |
| long | H4 | long | share_us | 420 | +0.264 | 1.39 | 0.50 | +0.325 | 2.22 |
| long | H4 | short | etf_us | 0 | n/a | n/a | n/a | n/a | n/a |
| long | H4 | short | fx_cross | 8626 | -0.039 | -0.71 | 0.20 | +0.019 | 0.39 |
| long | H4 | short | fx_major_minor | 13459 | -0.093 | -2.13 | 0.22 | -0.032 | -1.65 |
| long | H4 | short | index | 175 | +0.198 | 0.69 | 0.25 | +0.168 | 0.94 |
| long | H4 | short | share_us | 225 | -0.357 | -1.95 | 0.33 | -0.357 | -3.53 |
| long | D1 | long | commodity | 2663 | -0.130 | -2.00 | 0.20 | -0.026 | -0.45 |
| long | D1 | long | etf_us | 1060 | +0.213 | 1.65 | 0.71 | -0.028 | -0.55 |
| long | D1 | long | fx_cross | 529 | +0.075 | 0.58 | 0.60 | -0.101 | -1.89 |
| long | D1 | long | fx_exotic | 1653 | +0.015 | 0.20 | 0.48 | -0.047 | -1.19 |
| long | D1 | long | fx_major_minor | 1952 | +0.270 | 3.88 | 0.67 | -0.017 | -0.85 |
| long | D1 | long | index | 688 | +0.042 | 0.30 | 0.31 | +0.014 | 0.30 |
| long | D1 | long | share_us | 1007 | +0.216 | 1.97 | 0.86 | +0.240 | 4.60 |
| long | D1 | short | commodity | 419 | -0.201 | -1.66 | 0.11 | -0.176 | -3.64 |
| long | D1 | short | etf_us | 277 | -0.335 | -2.19 | 0.43 | -0.104 | -1.83 |
| long | D1 | short | fx_cross | 856 | +0.037 | 0.22 | 0.30 | -0.055 | -1.37 |
| long | D1 | short | fx_exotic | 1177 | -0.200 | -1.95 | 0.36 | -0.099 | -2.43 |
| long | D1 | short | fx_major_minor | 2345 | +0.068 | 1.08 | 0.50 | -0.026 | -1.16 |
| long | D1 | short | index | 5312 | -0.298 | -5.46 | 0.07 | -0.192 | -3.76 |
| long | D1 | short | share_us | 415 | -0.390 | -3.56 | 0.00 | -0.276 | -6.31 |
| recent | H4 | long | commodity | 328 | +0.198 | 0.71 | 0.50 | +0.054 | 0.67 |
| recent | H4 | long | etf_us | 2678 | -0.258 | -1.78 | 0.44 | -0.264 | -2.33 |
| recent | H4 | long | share_au | 1038 | +0.168 | 0.77 | 0.60 | +0.065 | 0.54 |
| recent | H4 | long | share_europe_other | 660 | +0.431 | 2.46 | 0.86 | +0.157 | 2.13 |
| recent | H4 | long | share_us | 10989 | +0.158 | 1.31 | 0.57 | -0.069 | -0.95 |
| recent | H4 | short | commodity | 648 | -0.241 | -1.92 | 0.00 | -0.170 | -1.90 |
| recent | H4 | short | etf_us | 333 | -0.509 | -2.54 | 0.22 | -0.109 | -0.83 |
| recent | H4 | short | share_au | 75 | -0.517 | -1.38 | 0.22 | -0.220 | -2.14 |
| recent | H4 | short | share_europe_other | 599 | +0.936 | 1.40 | 0.86 | -0.017 | -0.16 |
| recent | H4 | short | share_us | 2651 | +0.131 | 1.14 | 0.41 | -0.104 | -1.54 |
| recent | D1 | long | commodity | 253 | +0.378 | 1.88 | 0.60 | +0.306 | 4.38 |
| recent | D1 | long | crypto | 6 | -1.000 | n/a | 0.00 | +0.804 | 2.15 |
| recent | D1 | long | etf_us | 3 | -1.035 | n/a | 0.00 | -0.109 | -0.82 |
| recent | D1 | long | share_au | 0 | n/a | n/a | n/a | n/a | n/a |
| recent | D1 | long | share_de | 1 | +1.228 | n/a | 1.00 | +1.573 | 6.67 |
| recent | D1 | long | share_europe_other | 211 | +0.088 | 0.43 | 0.43 | +0.126 | 1.77 |
| recent | D1 | long | share_uk | 0 | n/a | n/a | n/a | n/a | n/a |
| recent | D1 | long | share_us | 97 | -0.789 | -5.84 | 0.00 | -0.178 | -0.69 |
| recent | D1 | short | commodity | 180 | -0.248 | -2.01 | 0.22 | -0.282 | -4.19 |
| recent | D1 | short | crypto | 74 | -0.503 | -2.62 | 0.25 | -0.399 | -3.29 |
| recent | D1 | short | etf_us | 41 | -0.185 | -0.63 | 0.33 | -0.198 | -1.77 |
| recent | D1 | short | share_au | 0 | n/a | n/a | n/a | n/a | n/a |
| recent | D1 | short | share_de | 2 | -1.007 | n/a | 0.00 | -0.996 | -31.39 |
| recent | D1 | short | share_europe_other | 236 | -0.289 | -2.26 | 0.12 | -0.156 | -1.60 |
| recent | D1 | short | share_uk | 0 | n/a | n/a | n/a | n/a | n/a |
| recent | D1 | short | share_us | 0 | n/a | n/a | n/a | +0.801 | 4.14 |

Top 2% per group is in `tables/m3_results.csv`.

## 5. M4 yardsticks under the corrected data rules (run P3-0026)

Y1-Y4 with the same masks, exits (stop 2 A; time exit 32 bars, Y3: 8 bars; one position at a time), 1,000 random sets and seed 20261203 as batch 1, but with D-034 unit loading, the D-035 spread test, on the 28 cells of stage 1 (the cell list was checked against stage 1: identical). Full table in batch-1 layout: `tables/m4_yardsticks.csv` (112 cells x yardsticks x 3 legs). Part split (entry time against the cell boundary, one-at-a-time walk over the whole series): `tables/m4_parts.csv`. No random benchmark is computed per part.

| tf | cells x yardsticks | trades | trade-weighted mean R | mean R > 0 | above 95th pct of random | below 5th pct of random |
|---|---|---|---|---|---|---|
| H1 | 12 | 221009 | -0.044 | 1 | 2 | 2 |
| H4 | 40 | 70572 | -0.028 | 13 | 5 | 7 |
| D1 | 60 | 30462 | -0.044 | 18 | 0 | 10 |
| all | 112 | 322043 | -0.040 | 32 | 7 | 19 |

By yardstick (trade-weighted mean R after costs): Y1 -0.034; Y2 -0.026; Y3 -0.057; Y4 -0.033.


Positive in both parts A and B (10 of 112 cells x yardsticks):

| yardstick | tf | track | group | n_trades | mean_r | mean_r_A | mean_r_B | n_A | n_B | percentile_vs_y0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Y1 | D1 | long | fx_major_minor | 2095 | 0.036 | 0.046 | 0.011 | 1493 | 602 | 90.7 |
| Y1 | D1 | recent | commodity | 211 | 0.094 | 0.062 | 0.122 | 97 | 114 | 71.8 |
| Y2 | D1 | recent | commodity | 151 | 0.017 | 0.033 | 0.002 | 74 | 77 | 61.3 |
| Y4 | D1 | recent | commodity | 107 | 0.116 | 0.17 | 0.09 | 35 | 72 | 55.9 |
| Y1 | D1 | recent | crypto | 83 | 0.782 | 0.874 | 0.629 | 52 | 31 | 83.3 |
| Y2 | D1 | recent | crypto | 63 | 0.495 | 0.479 | 0.529 | 43 | 20 | 71.4 |
| Y4 | D1 | recent | crypto | 55 | 0.628 | 0.301 | 1.05 | 31 | 24 | 57.0 |
| Y2 | H4 | long | etf_us | 28 | 0.566 | 0.282 | 1.006 | 17 | 11 | 96.5 |
| Y1 | H4 | long | share_us | 215 | 0.182 | 0.17 | 0.201 | 129 | 86 | 95.5 |
| Y2 | H4 | recent | etf_us | 227 | 0.356 | 0.582 | 0.054 | 130 | 97 | 100.0 |

**Against batch 1** (run P3-0007, D-031 loading, old spread test; 112 matching cells x yardsticks): the trade-weighted mean R moves from -0.046 to -0.044 on H1, from -0.059 to -0.028 on H4 and from -0.040 to -0.044 on D1; the Spearman correlation of the mean R across the matching cells is 0.77. The correction (spread floor, hourly-bar test, daily history start) leaves the FX H1 reference lines where they were and makes H4 less negative.

This is the reference line for stage 2: on the same footing as M1 to M3, simple trend and mean-reversion rules lose after costs on average, and the few positive cells are small, short samples (ETFs on H4 with 28 to 227 trades) or markets that rose (recent-track crypto and commodities on D1).

## 6. What was not found

- No definition of M1 or M2 reaches weekend or monthly t of 2 in both parts. M1 gives small positive pooled means (a few hundredths of R per trade) that rest on two sides trading places between the halves of discovery; M2 shows a clean effect only in the 2020-2021 sample of recent-track shares and funds.

- The turn-of-month pattern measured in A4 for recent-track shares is present in that period (recent-track cells, both parts) but absent in the long-track indices, US funds and US shares over 1990-2018 and in the forex placebo. It is not shown to be a general effect.

- The pooled boosted-tree models (M3) find no selection that meets the stage-1 part-B rule (mean R above 0, weekly t of 2 or more, 60% of instruments positive); short-side selections lose more than the base; in-sample results are very large and out-of-sample ones are not.

- The yardsticks lose after costs in the aggregate (M4). Of 112 cells x yardsticks, 3 are positive in both parts and above the 95th percentile of random entries: Y2 H4 long etf_us (28 trades, A +0.28 R, B +1.01 R, 67% of instruments positive); Y1 H4 long share_us (215 trades, A +0.17 R, B +0.20 R, 40% of instruments positive); Y2 H4 recent etf_us (227 trades, A +0.58 R, B +0.05 R, 90% of instruments positive). All three are H4 cells of US funds or US shares with short histories; two have small trade counts or a part-B result close to zero.

- Nothing here has been run with financing or in the event simulator.

## 7. Limits

- Costs: hourly median spreads from the last 40 days of ticks applied to 1987-2021; weekend and holiday spreads at the entry hour are medians, not the wide spreads that follow some weekend gaps. Financing is not charged. M1's weekend trades are the case where this matters most.

- Bars are bid prices. M1 enters at the second bar after the reopen (usually Monday 02:00 server time); the 'first bar' result in P3-0022 is not used, as the programme says.

- Both parts are inside discovery. The A/B split is by entry time (not purged for trades that straddle the boundary, except in M3, which follows the stage-1c purge).

- Recent-track D1 samples are very short (2 to 6 years); the monthly t of part B is undefined for several rows; the recent-track D1 models of M3 are trained on very few events.

- Multiplicity: 152 new definitions, cumulative N = 28,649. Related definitions (same entries, other exits; both gap sides; long and short of one cell) are not independent tests. Chance alone passes about 1 in 4 definitions on the 'positive in both parts' criterion.

- M1's random benchmark changes direction only, so it is silent on whether the entry timing matters; M2's random days stay in the same month, so it controls for the market's drift inside the month but not for effects that hold across all days of a month.

## 8. Decisions the brief did not fix

See the numbered list in the reply to the lead; the same list is in `decisions.md`.

## 9. Files

Code: `conv.py`, `tradesim.py`, `bench.py`, `m1_gapfade.py`, `m2_turnofmonth.py`, `m3_pooled_ml.py`, `m4_yardsticks.py`, `figs.py`, `run_stage2.py`, `tables_md.py`, `make_findings.py`. Tests: `research/tests/test_p3_search2.py`. Tables: `tables/`. Figures: `figures/`. Registry: `reports/registry_stage2.csv`. Run folders: `runs/P3-0023`, `runs/P3-0024`, `runs/P3-0025`, `runs/P3-0026`.
