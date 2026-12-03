# Phase 3 market atlas, batch 1, and the yardsticks: findings

DISCOVERY data only (long track to 2018-12-31, recent track to 2021-12-31, enforced per instrument by `dataloader.load_bars(..., period="discovery")`). Cost model `cm-mt5-0.1`. Data hash (first 16 hex of the manifest SHA-256) `8c1cdac9326c644a`. Nothing here is a recommendation to trade. Every number in the tables is read from `tables/*.csv`; each table file carries its run ID and data hash in its first line.

| study | run ID | what |
|---|---|---|
| A1 | P3-0001 | anatomy of runners |
| A2 | P3-0002 | what comes before a runner (description) |
| A3 | P3-0003 | regimes |
| A4 | P3-0004 | time structure |
| A6 | P3-0005 | cost geometry |
| A7 | P3-0006 | anatomy of losses |
| Y | P3-0007 | yardsticks Y1-Y4 against random entries Y0 (1,000 resamples, seed 20261203) |
| Yd | P3-0008 | diagnostic: the Y trades by calendar year of entry (same trades as Y, no new variant, not registered) |
| D1flat | P3-0009 | diagnostic: share of D1 bars with high = low by 5-year block (data description) |

Universe: 766 instrument-timeframe units (H1 38, H4 249, D1 479) in 31 group-timeframe cells; groups are the track plus market class of `universe_groups.csv`, active on a timeframe with at least 5 affordable instruments. H1 is long track only; recent track is H4 and D1 only. No unit failed to load. Total wall time of `run_batch1.py`: 298 s.

## Read these limits first

1. **Runner and "what comes before" labels look ahead.** A1, A2 and A7 describe the past with knowledge of what followed. They are descriptions, not signal tests.
2. **Spread at the bar's own hour.** The engine charges the median spread of the weekday and hour of the entry bar. For D1 bars (server hour 00) and every H4 bar that opens at hour 00 that is the rollover hour, where FX spreads are wide (A6: H1 FX hour 00 costs 0.19-0.28 R per trade against 0.03-0.04 R in other hours). D1 and H4 results therefore carry the rollover spread; a trade placed at a normal hour would pay less. This is the cost model as specified, not a bug, and I did not work around it.
3. **Early D1 FX history is mostly placeholder bars.** In `fx_major_minor` D1 bars with high = low are 83% of bars in 1970-74, 74% in 1975-79, 70% in 1980-84 and 28% in 1985-89 (run P3-0009). These bars give an ATR close to nothing and the yardstick results on them are extreme (Y1 mean R +1.86 before 1990, -0.06 from 1999). I did not exclude them (an exclusion rule would be a new logged variant); D1 long-track FX figures that include them are marked in the text.
4. **Spread only, no commission established (treated as 0), 30 symbols that are in the universe:** BCHUSD, BTCAUD, BTCEUR, BTCUSD, Copper, EDP.PT, ETCUSD, ETHAUD, ETHEUR, ETHGBP, ETHUSD, GALP.PT, KNEBV.FI, LTCUSD, NDA.FI, NESTE.FI, NOKIA.FI, NVG.PT, SAMPO.FI, XAGAUD, XAGEUR, XAGUSD, XAUAUD, XAUCHF, XAUEUR, XAUGBP, XAUJPY, XAUUSD, XPDUSD, XPTUSD.
5. **Pooled t statistics and Y0 percentiles treat trades and instruments as independent. They are not** (FX pairs share currencies, shares share the market). Read them as relative size, not as p-values. Spread is today's measured spread applied to the whole past (PLAN section 7, limits 4 and 5).
6. **Crypto H4 on the long track is not affordable under this cost table** (median spread 400-5000 points, capped at 5000 by the export; A6 median cost 0.06-1.0 R per instrument). Its yardstick results (about -1.5 R) are cost, not market behaviour.

## Summary: the yardsticks against random entries (run P3-0007)

Each cell: mean R per trade after costs (percentile of that mean among 1,000 random-entry resamples with the same number of long and short trades, same stop, exit and costs) and the number of trades. R = result / (2 A). A percentile near 50 means the rule did no better than random entries; Y0 mean R of the group is in the last column (random entries are not zero: costs pull them down, drift in the sample pushes some up).

| tf | track | group | Y1 | Y2 | Y3 | Y4 | Y0 mean R |
|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | -0.047 (87) n=19071 | -0.039 (96) n=15380 | -0.060 (48) n=31290 | -0.073 (32) n=16980 | -0.063 |
| H1 | long | fx_major_minor | -0.044 (50) n=32483 | -0.021 (100) n=25856 | -0.048 (11) n=46114 | -0.036 (84) n=28064 | -0.044 |
| H1 | long | index | +0.008 (90) n=2654 | -0.105 (3) n=1943 | -0.071 (2) n=3730 | -0.029 (42) n=2011 | -0.029 |
| H4 | long | commodity | +0.050 (82) n=490 | +0.023 (67) n=362 | -0.041 (44) n=527 | +0.080 (86) n=358 | -0.013 |
| H4 | long | crypto | -1.487 (75) n=273 | -1.786 (4) n=112 | -1.588 (21) n=295 | -0.113 (100) n=107 | -1.625 |
| H4 | long | etf_us | -0.111 (51) n=506 | -0.146 (39) n=327 | -0.042 (81) n=420 | +0.032 (94) n=346 | -0.111 |
| H4 | long | fx_cross | -0.091 (15) n=5263 | -0.027 (92) n=4224 | -0.087 (4) n=5819 | -0.051 (67) n=4304 | -0.065 |
| H4 | long | fx_major_minor | -0.026 (83) n=8807 | -0.026 (78) n=6925 | -0.068 (0) n=9313 | -0.030 (68) n=7104 | -0.039 |
| H4 | long | index | +0.013 (64) n=993 | -0.043 (36) n=786 | -0.023 (45) n=991 | -0.008 (30) n=699 | -0.005 |
| H4 | long | share_us | +0.123 (96) n=359 | -0.203 (9) n=248 | -0.249 (0) n=397 | -0.059 (27) n=267 | -0.012 |
| H4 | recent | commodity | -0.006 (60) n=468 | -0.081 (30) n=344 | -0.107 (3) n=523 | +0.083 (90) n=347 | -0.022 |
| H4 | recent | crypto | +0.381 (97) n=369 | +0.344 (97) n=280 | -0.361 (0) n=650 | +0.341 (96) n=313 | +0.163 |
| H4 | recent | etf_us | -0.064 (47) n=374 | +0.271 (100) n=228 | -0.108 (21) n=325 | +0.056 (71) n=214 | -0.052 |
| H4 | recent | share_au | -0.170 (6) n=209 | -0.001 (62) n=154 | -0.094 (39) n=202 | -0.067 (17) n=120 | +0.006 |
| H4 | recent | share_europe_other | +0.096 (78) n=356 | +0.036 (65) n=287 | -0.127 (2) n=384 | -0.036 (20) n=262 | +0.029 |
| H4 | recent | share_us | -0.170 (0) n=3418 | -0.108 (86) n=2318 | -0.115 (84) n=3479 | -0.069 (1) n=1969 | -0.070 |
| D1 | long | commodity | -0.076 (28) n=461 | -0.019 (64) n=393 | -0.106 (2) n=443 | -0.027 (36) n=339 | -0.035 |
| D1 | long | etf_us | -0.090 (45) n=555 | -0.106 (44) n=362 | -0.062 (52) n=446 | +0.027 (90) n=377 | -0.083 |
| D1 | long | fx_cross | -0.093 (62) n=1208 | -0.136 (29) n=997 | -0.096 (34) n=1156 | -0.061 (76) n=983 | -0.108 |
| D1 | long | fx_exotic | -0.104 (89) n=973 | -0.196 (25) n=755 | -0.239 (1) n=913 | -0.156 (27) n=682 | -0.155 |
| D1 | long | fx_major_minor | +0.237 (100) n=2519 | +0.094 (92) n=1845 | -0.199 (0) n=2249 | +0.052 (50) n=1899 | +0.046 |
| D1 | long | index | +0.021 (76) n=810 | -0.112 (21) n=594 | -0.053 (11) n=627 | -0.128 (1) n=553 | -0.013 |
| D1 | long | share_us | +0.053 (68) n=492 | -0.152 (7) n=353 | -0.132 (4) n=470 | -0.074 (5) n=343 | +0.020 |
| D1 | recent | commodity | +0.103 (81) n=237 | +0.021 (62) n=174 | -0.041 (43) n=244 | -0.036 (20) n=128 | +0.020 |
| D1 | recent | crypto | +0.760 (88) n=99 | +0.382 (67) n=67 | -0.219 (3) n=200 | +0.404 (39) n=67 | +0.459 |
| D1 | recent | etf_us | +0.071 (47) n=280 | +0.044 (72) n=177 | -0.096 (12) n=257 | -0.123 (8) n=125 | +0.080 |
| D1 | recent | share_au | -0.193 (0) n=279 | -0.183 (9) n=213 | -0.128 (10) n=329 | -0.095 (3) n=99 | +0.117 |
| D1 | recent | share_de | -0.074 (5) n=69 | -0.210 (21) n=53 | -0.257 (8) n=92 | +0.594 (85) n=28 | +0.206 |
| D1 | recent | share_europe_other | -0.130 (15) n=171 | +0.128 (87) n=125 | -0.009 (57) n=190 | -0.037 (26) n=93 | -0.011 |
| D1 | recent | share_uk | -0.328 (0) n=237 | -0.160 (47) n=166 | +0.068 (100) n=248 | -0.310 (2) n=68 | -0.066 |
| D1 | recent | share_us | -0.028 (0) n=2502 | -0.099 (11) n=1527 | -0.060 (85) n=2672 | +0.218 (8) n=817 | +0.131 |

Counts over the 124 cells (31 group-timeframes x 4 yardsticks): mean R positive in 32; at or above the 95th percentile of Y0 in 10; at or below the 5th in 23; positive in both halves of discovery and at or above the 95th percentile in 4 (D1 recent share_uk Y3, and Y1, Y2, Y4 on H4 recent crypto). By yardstick (positive / >= 95th / <= 5th): Y1 12 / 3 / 5, Y2 9 / 4 / 2, Y3 1 / 1 / 12, Y4 10 / 2 / 4.

What the numbers show:

- On the deepest and cheapest ground (H1 and H4 on the 28 long-track FX pairs and crosses) every yardstick loses money after costs, between about -0.02 and -0.09 R per trade, with 0 to 44 percent of instruments positive (most cells below 40). The EMA 20/60 cross (Y2) beats random entries on H1 FX (percentile 96 and 100) but is still negative; the margin over random is about +0.02 to +0.03 R per trade.
- Y3 (traded back from 2.5 standard deviations) is the weakest rule in this set: one positive cell of 31, 12 cells at or below the 5th percentile of random entries. Closes far from the 20-bar mean are on average followed by results worse than random entries over 8 bars with a 2 A stop.
- Positive cells exist, but each sits on a small or special sample: the three trend rules on recent-track crypto H4 (5 instruments, 2016-2021, spread only; Y0 itself is positive there), D1 long-track FX Y1 (+0.24 R, 100th percentile) whose positive result comes from the placeholder-bar years (see limit 3; Yd table below), and H4 long-track share_us Y1 (+0.12 R, 5 instruments, 359 trades). With 124 cells, about 6 cells at or above the 95th percentile would be expected by chance if cells were independent; 10 were found, and the cells are strongly related, so the count says little either way.
- Among the long-track groups (run on three timeframes) only one (group, yardstick) pair is positive on all three: Y1 on indices (+0.008 R on H1, +0.013 on H4, +0.021 on D1; percentiles 90, 64 and 76; none reaches the 95th). On the recent track (H4 and D1) crypto (Y1, Y2, Y4) and ETFs (Y2) are positive on both, in samples where random entries are themselves positive (crypto Y0 +0.16 on H4 and +0.46 on D1).

What is NOT shown: that any yardstick is or is not tradable (they are fixed-parameter reference lines with one exit rule; results are per trade in R, with no portfolio sizing, risk cap or swap); results by market regime; swap; slippage stress; confirmation or later-period behaviour.

Full table (win rate, profit factor, reward-to-risk, t statistic, first and second half, share of instruments positive, Y0 mean and 5th/95th percentile) in `tables/y_yardsticks.csv`; long and short legs are the rows with `leg` = long / short in the same file; per-instrument means in `tables/y_per_instrument.csv`. The H1 groups in full:

| group | yardstick | n_trades | win_rate | profit_factor | reward_risk | mean_r | t_stat | mean_r_first_half | mean_r_second_half | share_instr_positive | y0_mean_r | percentile_vs_y0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_cross | Y1 | 19071 | 0.359 | 0.924 | 1.65 | -0.0469 | -4.38 | -0.0277 | -0.0576 | 0.2 | -0.0631 | 86.8 |
| fx_cross | Y2 | 15380 | 0.376 | 0.934 | 1.55 | -0.0391 | -3.43 | -0.0389 | -0.0392 | 0.4 | -0.066 | 96.3 |
| fx_cross | Y3 | 31290 | 0.456 | 0.849 | 1.01 | -0.0599 | -11.3 | -0.0737 | -0.052 | 0 | -0.06 | 47.5 |
| fx_cross | Y4 | 16980 | 0.371 | 0.882 | 1.49 | -0.0726 | -3.11 | -0.0439 | -0.0914 | 0.2 | -0.0658 | 31.6 |
| fx_major_minor | Y1 | 32483 | 0.359 | 0.928 | 1.66 | -0.0438 | -5.43 | -0.0274 | -0.0514 | 0.0556 | -0.0438 | 49.9 |
| fx_major_minor | Y2 | 25856 | 0.371 | 0.965 | 1.64 | -0.0211 | -2.36 | -0.0218 | -0.0207 | 0.222 | -0.0449 | 99.6 |
| fx_major_minor | Y3 | 46114 | 0.461 | 0.876 | 1.02 | -0.0481 | -11.2 | -0.0483 | -0.048 | 0.0556 | -0.0432 | 10.8 |
| fx_major_minor | Y4 | 28064 | 0.365 | 0.94 | 1.64 | -0.0362 | -4.21 | -0.0175 | -0.0463 | 0.222 | -0.0441 | 83.5 |
| index | Y1 | 2654 | 0.334 | 1.01 | 2.01 | 0.00771 | 0.241 | 0.347 | 0.00604 | 0.5 | -0.0294 | 89.6 |
| index | Y2 | 1943 | 0.313 | 0.843 | 1.85 | -0.105 | -2.97 | 1.06 | -0.107 | 0.3 | -0.0418 | 2.8 |
| index | Y3 | 3730 | 0.431 | 0.84 | 1.1 | -0.0712 | -4.28 | 0.108 | -0.0716 | 0.3 | -0.0393 | 1.8 |
| index | Y4 | 2011 | 0.334 | 0.954 | 1.9 | -0.0292 | -0.834 | -1 | -0.0262 | 0.5 | -0.023 | 42.4 |

Long leg against short leg, H1 long-track FX majors and minors (full set in the csv): Y1 long -0.0448 / short -0.0425; Y2 long -0.0197 / short -0.0103; Y3 long -0.0476 / short -0.0514; Y4 long -0.0274 / short -0.0454 R per trade.

D1 long-track FX by calendar period of entry (run P3-0008; same trades as the table above):

| group | yardstick | before 1990 | 1990-98 | 1999 and later |
|---|---|---|---|---|
| fx_cross | Y1 |  | +0.137 (n=199) | -0.138 (n=1009) |
| fx_cross | Y2 |  | +0.090 (n=151) | -0.176 (n=846) |
| fx_cross | Y3 |  | -0.123 (n=210) | -0.090 (n=946) |
| fx_cross | Y4 |  | +0.276 (n=142) | -0.118 (n=841) |
| fx_major_minor | Y1 | +1.856 (n=356) | +0.111 (n=377) | -0.059 (n=1786) |
| fx_major_minor | Y2 | +1.804 (n=146) | +0.154 (n=255) | -0.090 (n=1444) |
| fx_major_minor | Y3 | -0.762 (n=371) | -0.070 (n=367) | -0.092 (n=1511) |
| fx_major_minor | Y4 | +0.837 (n=227) | +0.050 (n=274) | -0.075 (n=1398) |

## A1 Anatomy of runners (run P3-0001)

**Measured.** Zigzag legs of at least 6 A (A = ATR(20) Wilder at the swing bar) with no setback of 2 A or more, per instrument and timeframe, pooled by group; censored legs excluded; `share_bars_inside` = share of bars between a runner's start and its extreme. Length is the engine's `length_bars` (start to the bar where the 2 A setback is detected).

| tf | track | group | n_instruments | n_runners | runners_per_1000_bars | share_bars_inside | share_up | len_q25 | len_q50 | len_q75 | len_p90 | size_q50 | size_p90 | pb_q50 | pb_p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 10 | 12484 | 12.2 | 0.287 | 0.494 | 13 | 23 | 34 | 48 | 7.43 | 10.9 | 1.65 | 1.94 |
| H1 | long | fx_major_minor | 18 | 22219 | 13.1 | 0.297 | 0.5 | 13 | 23 | 33 | 46 | 7.41 | 10.6 | 1.63 | 1.94 |
| H1 | long | index | 10 | 2114 | 17.1 | 0.37 | 0.5 | 11 | 20 | 29 | 42 | 7.52 | 11.4 | 1.57 | 1.92 |
| H4 | long | commodity | 7 | 356 | 15.2 | 0.335 | 0.531 | 14 | 21 | 30 | 43 | 7.34 | 11.7 | 1.59 | 1.94 |
| H4 | long | crypto | 5 | 167 | 21.2 | 0.441 | 0.635 | 6.5 | 16 | 29 | 43.4 | 8.18 | 13 | 1.58 | 1.93 |
| H4 | long | etf_us | 6 | 383 | 17 | 0.352 | 0.543 | 11 | 19 | 28 | 40.8 | 7.54 | 10.8 | 1.62 | 1.95 |
| H4 | long | fx_cross | 10 | 3541 | 13.5 | 0.313 | 0.493 | 15 | 23 | 32 | 44 | 7.33 | 10.7 | 1.63 | 1.94 |
| H4 | long | fx_major_minor | 18 | 5940 | 13.8 | 0.318 | 0.495 | 16 | 23 | 32 | 44 | 7.37 | 10.5 | 1.63 | 1.94 |
| H4 | long | index | 11 | 729 | 16.2 | 0.385 | 0.527 | 13 | 21 | 32 | 51.4 | 7.77 | 12 | 1.6 | 1.94 |
| H4 | long | share_us | 5 | 271 | 15.5 | 0.32 | 0.598 | 12 | 20 | 29 | 45 | 7.42 | 10.7 | 1.63 | 1.95 |
| H4 | recent | commodity | 6 | 384 | 17 | 0.365 | 0.529 | 14 | 20 | 28 | 40.7 | 7.36 | 11.1 | 1.61 | 1.92 |
| H4 | recent | crypto | 5 | 354 | 17.5 | 0.332 | 0.562 | 9 | 17 | 26 | 41 | 7.8 | 12.2 | 1.62 | 1.95 |
| H4 | recent | etf_us | 10 | 343 | 21.9 | 0.41 | 0.507 | 10 | 16 | 26 | 39.6 | 7.41 | 11.3 | 1.54 | 1.93 |
| H4 | recent | share_au | 10 | 167 | 16.4 | 0.317 | 0.527 | 8.5 | 17 | 24 | 35 | 7.71 | 11 | 1.54 | 1.91 |
| H4 | recent | share_europe_other | 7 | 311 | 17.5 | 0.37 | 0.508 | 11 | 19 | 30 | 44 | 7.73 | 11.9 | 1.61 | 1.96 |
| H4 | recent | share_us | 149 | 2781 | 17.3 | 0.321 | 0.567 | 10 | 16 | 26 | 37 | 7.5 | 11.1 | 1.57 | 1.93 |
| D1 | long | commodity | 10 | 364 | 15.7 | 0.351 | 0.516 | 14 | 22 | 31 | 43 | 7.45 | 11.1 | 1.56 | 1.92 |
| D1 | long | etf_us | 7 | 406 | 16.4 | 0.342 | 0.547 | 12 | 19 | 28.8 | 41 | 7.56 | 10.9 | 1.62 | 1.95 |
| D1 | long | fx_cross | 10 | 806 | 13 | 0.299 | 0.48 | 14 | 22 | 31.8 | 43 | 7.53 | 10.9 | 1.64 | 1.93 |
| D1 | long | fx_exotic | 23 | 610 | 12.9 | 0.295 | 0.569 | 14 | 21 | 33 | 45 | 7.33 | 10.4 | 1.63 | 1.93 |
| D1 | long | fx_major_minor | 18 | 2062 | 17.3 | 0.374 | 0.499 | 13 | 21 | 31 | 43 | 7.68 | 12.7 | 1.56 | 1.92 |
| D1 | long | index | 14 | 585 | 15.7 | 0.378 | 0.561 | 13 | 22 | 34 | 48 | 7.56 | 11.3 | 1.57 | 1.92 |
| D1 | long | share_us | 8 | 391 | 17.2 | 0.343 | 0.573 | 13 | 19 | 29 | 41 | 7.34 | 10.6 | 1.59 | 1.93 |
| D1 | recent | commodity | 12 | 182 | 16.5 | 0.382 | 0.593 | 13 | 20 | 31 | 45 | 7.31 | 11 | 1.59 | 1.91 |
| D1 | recent | crypto | 5 | 114 | 20.9 | 0.417 | 0.658 | 7 | 15 | 25.5 | 50.1 | 8.14 | 14.5 | 1.64 | 1.96 |
| D1 | recent | etf_us | 18 | 266 | 21.5 | 0.414 | 0.523 | 9 | 16 | 27 | 42 | 7.65 | 11 | 1.49 | 1.93 |
| D1 | recent | share_au | 33 | 277 | 17.2 | 0.342 | 0.469 | 8 | 16 | 28 | 38.4 | 7.62 | 11.9 | 1.54 | 1.93 |
| D1 | recent | share_de | 7 | 52 | 14 | 0.353 | 0.692 | 15.8 | 23.5 | 35 | 46.7 | 7.38 | 10.5 | 1.64 | 1.96 |
| D1 | recent | share_europe_other | 8 | 139 | 17.6 | 0.333 | 0.518 | 10 | 19 | 30 | 38.2 | 7.87 | 11.4 | 1.45 | 1.87 |
| D1 | recent | share_uk | 33 | 145 | 11 | 0.232 | 0.566 | 12 | 19 | 31 | 42.6 | 7.22 | 10.1 | 1.57 | 1.92 |
| D1 | recent | share_us | 273 | 2050 | 16 | 0.322 | 0.62 | 10 | 18 | 29 | 43 | 7.44 | 11.1 | 1.58 | 1.93 |

Tail shape (runners per 1,000 bars by minimum size; the 4 A count is every zigzag leg of 4 A or more):

| tf | track | group | per 1000 bars >= 4A | per 1000 bars >= 6A | per 1000 bars >= 8A | per 1000 bars >= 10A |
|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 32.9 | 12.2 | 4.58 | 1.81 |
| H1 | long | fx_major_minor | 35.2 | 13.1 | 4.99 | 1.83 |
| H1 | long | index | 42.7 | 17.1 | 6.95 | 2.93 |
| H4 | long | commodity | 39.8 | 15.2 | 5.87 | 2.72 |
| H4 | long | crypto | 43.7 | 21.2 | 11.5 | 5.83 |
| H4 | long | etf_us | 42.8 | 17 | 6.87 | 2.48 |
| H4 | long | fx_cross | 35.8 | 13.5 | 5.01 | 1.88 |
| H4 | long | fx_major_minor | 37 | 13.8 | 5.1 | 1.86 |
| H4 | long | index | 41.8 | 16.2 | 7.3 | 3.46 |
| H4 | long | share_us | 42.4 | 15.5 | 5.65 | 1.83 |
| H4 | recent | commodity | 41.3 | 17 | 6.48 | 2.66 |
| H4 | recent | crypto | 39.6 | 17.5 | 8.01 | 4.15 |
| H4 | recent | etf_us | 49.5 | 21.9 | 8.22 | 2.93 |
| H4 | recent | share_au | 44.2 | 16.4 | 7.48 | 2.46 |
| H4 | recent | share_europe_other | 42 | 17.5 | 7.49 | 3.94 |
| H4 | recent | share_us | 44.7 | 17.3 | 6.95 | 2.67 |
| D1 | long | commodity | 38.6 | 15.7 | 6.38 | 2.67 |
| D1 | long | etf_us | 42.5 | 16.4 | 6.6 | 2.43 |
| D1 | long | fx_cross | 36.9 | 13 | 5.36 | 2.18 |
| D1 | long | fx_exotic | 36.3 | 12.9 | 4.76 | 1.5 |
| D1 | long | fx_major_minor | 39.9 | 17.3 | 7.66 | 3.78 |
| D1 | long | index | 40.2 | 15.7 | 6.59 | 2.93 |
| D1 | long | share_us | 44.6 | 17.2 | 6.02 | 2.2 |
| D1 | recent | commodity | 38.4 | 16.5 | 5.61 | 2.26 |
| D1 | recent | crypto | 43.7 | 20.9 | 11 | 5.87 |
| D1 | recent | etf_us | 53.1 | 21.5 | 8.96 | 3.87 |
| D1 | recent | share_au | 40.4 | 17.2 | 7.69 | 3.72 |
| D1 | recent | share_de | 39.6 | 14 | 4.58 | 1.89 |
| D1 | recent | share_europe_other | 45.7 | 17.6 | 8.51 | 3.56 |
| D1 | recent | share_uk | 36 | 11 | 3.58 | 1.3 |
| D1 | recent | share_us | 40.5 | 16 | 6.29 | 2.47 |

H1 start hour (server time): share of runner starts in the hour divided by share of all bars in that hour (1 = proportional):

| hour | fx_cross | fx_major_minor | index |
|---|---|---|---|
| 0 | 0.74 | 0.82 | 0.78 |
| 1 | 0.61 | 0.84 | 0.87 |
| 2 | 0.57 | 0.80 | 0.66 |
| 3 | 0.65 | 0.92 | 1.42 |
| 4 | 0.66 | 0.98 | 1.25 |
| 5 | 0.51 | 0.67 | 0.87 |
| 6 | 0.41 | 0.55 | 0.43 |
| 7 | 0.41 | 0.43 | 0.41 |
| 8 | 0.61 | 0.65 | 0.42 |
| 9 | 1.27 | 1.16 | 1.05 |
| 10 | 1.84 | 1.42 | 1.32 |
| 11 | 1.64 | 1.31 | 0.81 |
| 12 | 1.45 | 1.11 | 0.75 |
| 13 | 1.32 | 1.03 | 0.56 |
| 14 | 1.34 | 1.11 | 0.71 |
| 15 | 1.66 | 1.67 | 0.86 |
| 16 | 1.68 | 1.58 | 1.88 |
| 17 | 1.72 | 1.69 | 1.76 |
| 18 | 1.44 | 1.32 | 1.83 |
| 19 | 1.10 | 1.01 | 1.02 |
| 20 | 0.70 | 0.78 | 0.99 |
| 21 | 0.68 | 0.75 | 0.83 |
| 22 | 0.46 | 0.72 | 1.15 |
| 23 | 0.50 | 0.64 | 0.79 |

By weekday and by year: `tables/a1_h1_weekday.csv`, `tables/a1_by_year.csv`; per instrument: `tables/a1_instrument.csv`. Figure: `figures/a1_runner_size_tail.png`.

**What it shows.** Runners of 6 A are a regular feature of every group: roughly 11 to 22 per 1,000 bars, a median runner 15 to 24 bars long and 7.2 to 8.2 A in size, and between 23 and 44 percent of all bars sit inside one. Counts fall by a factor of about 2.6 to 2.7 for each further 2 A of size (H1 FX majors: 35.2, 13.1, 5.0, 1.8 per 1,000 bars at 4, 6, 8, 10 A), a smooth, roughly exponential tail with no visible break. The share of up runners is 0.48 to 0.57 in FX and 0.50 to 0.56 in indices; in the other classes it ranges from 0.47 to 0.69, mostly above 0.5 (the recent track is a rising period). The deepest pullback inside a runner has a median of 1.5 to 1.65 A and, by definition, never reaches 2 A. On H1, runner starts are over-represented in the busy server hours 09 to 18 (ratios 1.0 to 1.8 for FX) and under-represented at 05 to 08 (0.4 to 0.7), and slightly under-represented on Monday (0.83 to 0.93).

D1 long-track FX rows (fx_major_minor, 17.3 per 1,000 bars against 13.1 on H1 and 13.8 on H4) include the 1970-1989 placeholder-bar years (limit 3) and are not comparable with the other FX rows.

**Meaning for strategy design.** A trailing stop that survives the inside of a runner must be wider than the pullbacks: the median deepest pullback is about 1.6 A and the largest allowed by definition is just under 2 A, so a tighter trail than about 2 A cuts runners that the definition counts as intact. The frequency of the largest moves (10 A) is about 2 per 1,000 bars in FX: a rule that waits for them waits long.

**NOT shown.** Whether runners are more frequent or longer than a driftless random walk with the same volatility would give (a null made from synthetic prices is not allowed here, and no real-data null was defined in the brief); so nothing here says the market trends more than chance. Runner starts are known only afterwards. Hour and weekday effects are server time and partly reflect the hours in which volatility (and so the 2 A setback) is reached.

## A2 What comes before (first cut, run P3-0002)

**Measured.** For each runner start s (6 A runner, not censored), the value of 19 causal engine features at bar s-1, against the same feature over all bars of the instrument. `std_diff` = (mean at starts - mean over all bars) / standard deviation over all bars (within instrument, then averaged weighted by number of starts); `auc` = median over instruments of the rank AUC of the feature for the label "a runner starts within the next 3 bars" (bars s-3 to s-1 are positive), `auc_dir` = max(AUC, 1-AUC), `sign` + if high values go with runner starts. **The runner label looks ahead; this is description, not a signal test.** The hour-of-week feature `how` is circular and its mean and AUC have no ordinal meaning.

H1, long track (median AUC over instruments; AUC 0.5 = no separation):

| feature | auc_median fx_cross | auc_median fx_major_minor | auc_median index | std_diff fx_cross | std_diff fx_major_minor | std_diff index |
|---|---|---|---|---|---|---|
| A_pct120 | 0.474 | 0.481 | 0.493 | -0.004 | -0.014 | 0.063 |
| A_pct500 | 0.464 | 0.467 | 0.494 | -0.051 | -0.076 | 0.009 |
| adx14 | 0.492 | 0.493 | 0.493 | 0.011 | -0.045 | -0.013 |
| bb_width_pct120 | 0.459 | 0.482 | 0.465 | -0.082 | -0.064 | -0.075 |
| ema_agree | 0.490 | 0.496 | 0.475 | -0.024 | -0.013 | -0.098 |
| er10 | 0.529 | 0.517 | 0.502 | 0.176 | 0.131 | 0.098 |
| er40 | 0.503 | 0.495 | 0.496 | 0.046 | 0.000 | -0.001 |
| how | 0.528 | 0.521 | 0.521 | 0.094 | 0.074 | 0.070 |
| htf24_adx14 | 0.513 | 0.507 | 0.491 | 0.051 | 0.022 | 0.008 |
| htf24_er10 | 0.505 | 0.502 | 0.474 | 0.008 | -0.008 | -0.047 |
| htf4_adx14 | 0.499 | 0.500 | 0.497 | 0.006 | -0.034 | -0.005 |
| htf4_er10 | 0.500 | 0.493 | 0.492 | 0.007 | -0.031 | -0.011 |
| range_pos20 | 0.496 | 0.498 | 0.471 | -0.023 | -0.014 | -0.130 |
| range_pos250 | 0.494 | 0.497 | 0.476 | -0.021 | -0.010 | -0.093 |
| range_pos55 | 0.490 | 0.497 | 0.463 | -0.038 | -0.011 | -0.128 |
| rv_ratio_20_120 | 0.463 | 0.482 | 0.489 | -0.064 | -0.047 | -0.006 |
| since_hh55 | 0.510 | 0.501 | 0.522 | 0.028 | -0.002 | 0.042 |
| since_ll55 | 0.490 | 0.499 | 0.478 | -0.026 | -0.007 | -0.068 |
| vol_ratio20 | 0.598 | 0.533 | 0.540 | 0.449 | 0.350 | 0.434 |

Directional features, up and down runners separately (median over groups with at least 300 starts; AUC of the raw feature, so 0.5 is no separation and a value below 0.5 means low values go with the runner):

| feature | direction | AUC D1 | AUC H1 | AUC H4 | std_diff D1 | std_diff H1 | std_diff H4 |
|---|---|---|---|---|---|---|---|
| ema_agree | down | 0.536 | 0.530 | 0.540 | 0.215 | 0.177 | 0.215 |
| ema_agree | up | 0.452 | 0.452 | 0.456 | -0.270 | -0.230 | -0.241 |
| range_pos20 | down | 0.620 | 0.610 | 0.613 | 0.539 | 0.631 | 0.568 |
| range_pos20 | up | 0.370 | 0.374 | 0.364 | -0.805 | -0.693 | -0.674 |
| range_pos250 | down | 0.551 | 0.531 | 0.543 | 0.175 | 0.164 | 0.210 |
| range_pos250 | up | 0.471 | 0.454 | 0.438 | -0.213 | -0.225 | -0.290 |
| range_pos55 | down | 0.576 | 0.569 | 0.577 | 0.445 | 0.376 | 0.384 |
| range_pos55 | up | 0.409 | 0.409 | 0.405 | -0.532 | -0.461 | -0.446 |

Strongest group-level separations in the all-direction table, by timeframe (groups with at least 500 starts): H1: long fx_cross vol_ratio20 (auc_dir 0.60, 12484 starts); H4: long index range_pos20 (auc_dir 0.55, 726 starts); D1: long index range_pos20 (auc_dir 0.59, 584 starts).

All groups and features, with up and down split for range position and EMA agreement: `tables/a2_group.csv`; per instrument: `tables/a2_instrument.csv`.

**What it shows.** In the big liquid groups the separation is small. On H1 FX and indices no single feature gets beyond an AUC of about 0.54 except the tick-volume ratio (`vol_ratio20`, AUC 0.53 to 0.60: the bar before a runner start has about 20 to 45 percent more tick volume than the average bar) and, weaker, the 10-bar efficiency ratio (0.50 to 0.53) and the volatility percentiles and Bollinger width percentile (lower than average before a start: AUC 0.46 to 0.49). The directional features show the largest differences: before an up runner the 20-bar range position is about 0.31 (all bars 0.51), before a down runner about 0.69 (AUC as max(AUC, 1-AUC) 0.57 to 0.63 on H1). That is largely the definition at work: a swing low is by construction near the bottom of its window. The 250-bar position and EMA agreement differ much less. Higher-timeframe ER and ADX, ADX itself, Bollinger width percentile, position in the 55-bar range and time since the 55-bar high or low are all within about 0.47 to 0.53. The largest AUCs in the whole table sit in small groups (long-track crypto H4: 5 instruments and about 160 starts, up to 0.69) and should not be read as findings.

**Meaning for strategy design.** Nothing in these 19 features marks the moment before a runner clearly enough to be a filter on its own; the one consistent pattern (a start follows a pullback toward the opposite side of the recent range, with a bit more tick volume) is also what any swing point looks like. A candidate built on one of these has to be judged on outcomes after costs, not on this table.

**NOT shown.** Whether any feature, alone or in combination, predicts anything at the time the bar closes (the label uses the future, the AUC is not out-of-sample and has no confidence interval here); spread, relative strength and related-market behaviour listed in the programme for A2 were not part of this batch.

## A3 Regimes (run P3-0003)

**Measured.** Per instrument: variance ratio VR(q) of close-to-close log returns (overlapping q-bar returns), lag-1 autocorrelation of the sign of non-overlapping q-bar returns, and persistence of the 40-bar efficiency ratio (P(top third of ER40 at t+40 | top third at t); thirds are the instrument's own full-discovery terciles; the two ER windows do not overlap). Group = median over instruments (VR, autocorrelation) or pooled counts (persistence).

| tf | track | group | n_instruments | vr4_median | vr16_median | vr64_median | vr64_q25 | vr64_q75 | ac4_median | ac16_median | ac64_median | p_top_stay_pooled | p_bot_stay_pooled | uncond_top |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 10 | 0.943 | 0.902 | 0.911 | 0.889 | 0.936 | -0.034 | 0.004 | 0.004 | 0.323 | 0.329 | 0.333 |
| H1 | long | fx_major_minor | 18 | 0.939 | 0.911 | 0.891 | 0.864 | 0.910 | -0.034 | -0.000 | 0.003 | 0.313 | 0.323 | 0.333 |
| H1 | long | index | 10 | 1.026 | 0.907 | 0.821 | 0.770 | 0.848 | -0.016 | 0.001 | -0.004 | 0.327 | 0.331 | 0.333 |
| H4 | long | commodity | 7 | 0.964 | 0.936 | 0.877 | 0.800 | 0.964 | -0.028 | 0.017 | -0.107 | 0.295 | 0.321 | 0.333 |
| H4 | long | crypto | 5 | 0.992 | 1.042 | 1.188 | 1.095 | 1.232 | 0.035 | 0.143 | 0.289 | 0.304 | 0.327 | 0.333 |
| H4 | long | etf_us | 6 | 0.874 | 0.752 | 0.727 | 0.644 | 0.806 | -0.018 | -0.007 | 0.084 | 0.279 | 0.289 | 0.333 |
| H4 | long | fx_cross | 10 | 0.956 | 0.957 | 0.892 | 0.876 | 0.901 | 0.005 | 0.013 | -0.022 | 0.323 | 0.326 | 0.333 |
| H4 | long | fx_major_minor | 18 | 0.956 | 0.950 | 0.899 | 0.857 | 0.928 | -0.001 | -0.007 | 0.003 | 0.319 | 0.328 | 0.333 |
| H4 | long | index | 11 | 0.924 | 0.862 | 0.699 | 0.681 | 0.817 | -0.032 | 0.027 | -0.036 | 0.337 | 0.331 | 0.333 |
| H4 | long | share_us | 5 | 0.903 | 0.874 | 0.729 | 0.679 | 0.945 | 0.004 | -0.062 | -0.046 | 0.288 | 0.302 | 0.333 |
| H4 | recent | commodity | 6 | 0.998 | 0.961 | 0.908 | 0.754 | 1.035 | 0.001 | -0.034 | -0.036 | 0.335 | 0.334 | 0.333 |
| H4 | recent | crypto | 5 | 0.934 | 0.901 | 0.995 | 0.900 | 1.070 | -0.040 | -0.052 | -0.067 | 0.278 | 0.305 | 0.333 |
| H4 | recent | etf_us | 10 | 0.945 | 0.962 | 1.009 | 0.472 | 1.249 | -0.017 | -0.003 | -0.073 | 0.310 | 0.332 | 0.333 |
| H4 | recent | share_au | 10 | 0.944 | 1.003 | 0.717 | 0.606 | 0.842 | -0.004 | -0.021 | -0.339 | 0.284 | 0.332 | 0.333 |
| H4 | recent | share_europe_other | 7 | 0.999 | 1.042 | 0.986 | 0.844 | 1.114 | -0.014 | 0.021 | -0.014 | 0.325 | 0.322 | 0.333 |
| H4 | recent | share_us | 149 | 0.940 | 0.853 | 0.682 | 0.563 | 0.878 | -0.024 | -0.050 | -0.123 | 0.306 | 0.312 | 0.333 |
| D1 | long | commodity | 10 | 0.971 | 0.989 | 0.839 | 0.752 | 0.957 | 0.004 | -0.042 | -0.175 | 0.308 | 0.327 | 0.333 |
| D1 | long | etf_us | 7 | 0.892 | 0.822 | 0.735 | 0.669 | 0.828 | -0.024 | -0.031 | 0.144 | 0.283 | 0.293 | 0.333 |
| D1 | long | fx_cross | 10 | 0.976 | 0.898 | 0.805 | 0.747 | 0.901 | -0.021 | -0.017 | -0.025 | 0.330 | 0.326 | 0.333 |
| D1 | long | fx_exotic | 23 | 0.930 | 0.863 | 0.784 | 0.661 | 0.869 | -0.007 | 0.011 | -0.066 | 0.315 | 0.321 | 0.333 |
| D1 | long | fx_major_minor | 18 | 0.938 | 0.894 | 0.886 | 0.758 | 0.944 | 0.011 | -0.023 | -0.051 | 0.316 | 0.325 | 0.333 |
| D1 | long | index | 14 | 0.962 | 0.812 | 0.700 | 0.597 | 0.860 | -0.017 | 0.022 | 0.027 | 0.298 | 0.323 | 0.333 |
| D1 | long | share_us | 8 | 1.004 | 0.787 | 0.767 | 0.647 | 0.933 | -0.050 | -0.001 | -0.092 | 0.325 | 0.307 | 0.333 |
| D1 | recent | commodity | 12 | 0.989 | 0.943 | 0.759 | 0.649 | 0.883 | 0.019 | -0.016 | -0.126 | 0.352 | 0.350 | 0.333 |
| D1 | recent | crypto | 5 | 0.970 | 1.016 | 0.995 | 0.888 | 1.056 | -0.023 | 0.040 | 0.071 | 0.276 | 0.272 | 0.333 |
| D1 | recent | etf_us | 18 | 0.934 | 0.966 | 0.773 | 0.487 | 1.024 | -0.019 | 0.001 | -0.169 | 0.282 | 0.304 | 0.333 |
| D1 | recent | share_au | 33 | 0.932 | 1.095 | 0.715 | 0.501 | 0.971 | -0.014 | 0.049 |  | 0.275 | 0.334 | 0.334 |
| D1 | recent | share_de | 7 | 0.900 | 0.936 | 0.616 | 0.528 | 0.806 | 0.026 | -0.167 | -0.218 | 0.320 | 0.332 | 0.333 |
| D1 | recent | share_europe_other | 8 | 1.115 | 1.107 | 0.852 | 0.673 | 0.976 | 0.063 | -0.041 | -0.267 | 0.295 | 0.350 | 0.333 |
| D1 | recent | share_uk | 33 | 0.898 | 0.734 | 0.530 | 0.422 | 0.745 | -0.059 | -0.046 |  | 0.301 | 0.287 | 0.333 |
| D1 | recent | share_us | 273 | 0.924 | 0.817 | 0.549 | 0.416 | 0.697 | -0.035 | -0.066 | -0.045 | 0.302 | 0.318 | 0.333 |

Autocorrelation of 64-bar signs is blank where an instrument has too few non-overlapping blocks (fewer than 10 sign pairs, mainly recent-track D1 shares). Interquartile ranges for every statistic: `tables/a3_group.csv`.

**What it shows.** VR(64) is below 1 in 29 of 31 cells (exceptions: long-track crypto H4, 1.19, and recent-track ETF H4, 1.01): about 0.89 to 0.91 on H1 FX, 0.82 on H1 indices, 0.53 to 0.85 on D1 shares. VR(4) is below 1 in 28 of 31 cells (0.87 to 1.11). Returns over longer spans are less variable than a random walk with the one-bar variance would give: on average the series reverts, it does not run. Sign autocorrelation of block returns is within +/-0.07 in every group at 4 bars and in 29 of 31 at 16 bars, i.e. no persistence of the direction of consecutive blocks. ER40 persistence: of bars in the top third at t, 27 to 35 percent are in the top third 40 bars later (chance 33 percent), for the bottom third 27 to 35 percent; for H1 FX 31 to 33 percent. A strongly trending 40-bar window is not followed more often than chance by another one: the pooled share is below one third in 28 of 31 cells for the top third and in 27 of 31 for the bottom third.

**Meaning for strategy design.** On these timeframes the market state defined by ER40 is not persistent, so a rule that says "trade only while the market is trending" cannot rely on the last 40 bars telling the next 40. Rules should expect mean reversion at the 16 to 64 bar scale in the average case and earn their keep from the rarer runners (A1), not from steady trend persistence.

**NOT shown.** Whether other regime measures (volatility regimes, ADX, higher-timeframe agreement, switches over shorter horizons) persist; nothing about chop recognised early (programme question), only that ER40 does not persist at lag 40. VR is dominated by volatility clustering and fat tails in some cells and has no standard error here; D1 FX includes the placeholder-bar years (limit 3).

## A4 Time structure (run P3-0004)

**Measured.** Bar return in A = (close - previous close) / A of the previous bar. H1: mean |return| and mean signed return by hour of week (168 buckets) and by weekday; D1: by weekday and by turn-of-month bucket (first 3 bars of the calendar month, last 3, rest; the first month of each series is excluded). Stability = correlation between the profile of the first and the second half of each instrument's discovery period, median over the group's instruments. Flag = signed mean with |t| > 3 in both halves, same sign (t pooled over the group's instruments, treating bars as independent: overstated; the column `n_instr_flagged` counts instruments flagged on their own).

| tf | track | group | profile | statistic | n_instruments | median_corr_halves | q25 | q75 |
|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | how | abs | 10 | 0.92 | 0.86 | 0.94 |
| H1 | long | fx_cross | how | signed | 10 | 0.19 | 0.05 | 0.34 |
| H1 | long | fx_cross | weekday | abs | 10 | 0.92 | 0.78 | 0.98 |
| H1 | long | fx_cross | weekday | signed | 10 | 0.51 | -0.64 | 0.87 |
| H1 | long | fx_major_minor | how | abs | 18 | 0.80 | 0.70 | 0.88 |
| H1 | long | fx_major_minor | how | signed | 18 | 0.22 | 0.10 | 0.29 |
| H1 | long | fx_major_minor | weekday | abs | 18 | 0.95 | -0.94 | 0.99 |
| H1 | long | fx_major_minor | weekday | signed | 18 | 0.77 | 0.27 | 0.92 |
| H1 | long | index | how | abs | 9 | 0.83 | 0.76 | 0.91 |
| H1 | long | index | how | signed | 9 | 0.15 | 0.07 | 0.20 |
| H1 | long | index | weekday | abs | 9 | 0.65 | 0.54 | 0.87 |
| H1 | long | index | weekday | signed | 9 | 0.09 | -0.05 | 0.19 |
| D1 | long | fx_cross | weekday | abs | 10 | 0.97 | 0.95 | 0.99 |
| D1 | long | fx_cross | weekday | signed | 10 | -0.16 | -0.50 | 0.04 |
| D1 | long | fx_cross | tom | abs | 10 | 0.74 | 0.47 | 0.87 |
| D1 | long | fx_cross | tom | signed | 10 | 0.39 | 0.01 | 0.77 |
| D1 | long | fx_major_minor | weekday | abs | 18 | 0.96 | 0.49 | 0.98 |
| D1 | long | fx_major_minor | weekday | signed | 18 | -0.22 | -0.51 | 0.08 |
| D1 | long | fx_major_minor | tom | abs | 18 | 0.80 | 0.59 | 0.96 |
| D1 | long | fx_major_minor | tom | signed | 18 | 0.36 | -0.71 | 0.88 |
| D1 | long | index | weekday | abs | 13 | 0.45 | -0.33 | 0.56 |
| D1 | long | index | weekday | signed | 13 | 0.08 | -0.40 | 0.36 |
| D1 | long | index | tom | abs | 13 | 0.41 | -0.08 | 0.70 |
| D1 | long | index | tom | signed | 13 | -0.13 | -0.69 | 0.08 |
| D1 | long | share_us | weekday | abs | 8 | -0.23 | -0.37 | 0.69 |
| D1 | long | share_us | weekday | signed | 8 | 0.02 | -0.28 | 0.50 |
| D1 | long | share_us | tom | abs | 8 | 0.69 | 0.44 | 0.98 |
| D1 | long | share_us | tom | signed | 8 | 0.32 | -0.35 | 0.77 |
| D1 | recent | share_us | weekday | abs | 273 | 0.16 | -0.33 | 0.49 |
| D1 | recent | share_us | weekday | signed | 273 | -0.09 | -0.51 | 0.34 |
| D1 | recent | share_us | tom | abs | 273 | 0.18 | -0.60 | 0.77 |
| D1 | recent | share_us | tom | signed | 273 | 0.80 | 0.17 | 0.95 |

Buckets flagged (pooled |t| > 3 in both halves, same sign; the profile files hold all buckets):

| tf | track | group | profile | bucket | n_obs | median_abs_A | median_signed_A | pooled_t_half1 | pooled_t_half2 | n_instr_flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | how | 24 | 8467 | 0.28 | -0.04 | -4.98 | -7.56 | 0 |
| H1 | long | fx_cross | how | 48 | 8503 | 0.27 | -0.02 | -4.46 | -4.57 | 0 |
| H1 | long | fx_cross | how | 72 | 8487 | 0.29 | -0.05 | -11.25 | -5.16 | 1 |
| H1 | long | fx_cross | how | 96 | 8426 | 0.26 | -0.03 | -5.08 | -4.78 | 1 |
| H1 | long | fx_cross | how | 97 | 8513 | 0.25 | 0.03 | 3.71 | 5.84 | 0 |
| H1 | long | fx_major_minor | how | 24 | 13974 | 0.33 | -0.04 | -4.94 | -9.61 | 5 |
| H1 | long | fx_major_minor | how | 72 | 14042 | 0.36 | -0.05 | -4.02 | -7.11 | 4 |
| H1 | long | fx_major_minor | how | 120 | 6859 | 0.32 | -0.18 | -6.33 | -28.63 | 2 |
| H1 | long | fx_major_minor | weekday | 5 | 6865 | 0.32 | -0.18 | -6.32 | -28.62 | 2 |
| D1 | long | commodity | weekday | 4 | 4451 | 0.51 | 0.04 | 3.26 | 3.85 | 0 |
| D1 | long | fx_exotic | weekday | 0 | 8903 | 0.48 | 0.06 | 4.64 | 6.98 | 0 |
| D1 | long | fx_exotic | weekday | 5 | 2326 | 0.15 | -0.10 | -18.76 | -21.92 | 5 |
| D1 | long | fx_major_minor | weekday | 5 | 6865 | 0.08 | -0.04 | -6.71 | -25.75 | 3 |
| D1 | recent | crypto | tom | 0 | 612 | 0.57 | 0.23 | 3.14 | 4.77 | 0 |
| D1 | recent | etf_us | tom | 0 | 1733 | 0.71 | 0.19 | 4.48 | 9.65 | 0 |
| D1 | recent | etf_us | tom | 1 | 1785 | 0.59 | -0.12 | -3.76 | -5.19 | 0 |
| D1 | recent | share_au | weekday | 1 | 3230 | 0.54 | 0.11 | 7.61 | 3.04 | 0 |
| D1 | recent | share_au | tom | 0 | 2277 | 0.54 | 0.10 | 4.27 | 5.18 | 0 |
| D1 | recent | share_au | tom | 1 | 2277 | 0.56 | -0.14 | -9.07 | -3.89 | 0 |
| D1 | recent | share_uk | tom | 0 | 1808 | 0.54 | 0.22 | 11.44 | 5.59 | 0 |
| D1 | recent | share_uk | tom | 1 | 1889 | 0.50 | -0.12 | -5.09 | -5.60 | 0 |
| D1 | recent | share_us | weekday | 0 | 24236 | 0.56 | 0.05 | 8.50 | 4.26 | 0 |
| D1 | recent | share_us | weekday | 4 | 25001 | 0.49 | 0.05 | 4.06 | 11.99 | 0 |
| D1 | recent | share_us | tom | 0 | 17850 | 0.56 | 0.14 | 20.65 | 11.16 | 0 |
| D1 | recent | share_us | tom | 1 | 18282 | 0.53 | -0.07 | -5.79 | -10.53 | 0 |
| D1 | recent | share_us | tom | 2 | 91413 | 0.52 | 0.03 | 3.95 | 14.50 | 0 |

Full profiles: `tables/a4_profiles.csv`; stability for all groups: `tables/a4_stability.csv`. Figure: `figures/a4_h1_hour_of_week_fx.png`.

**What it shows.** Size of movement by hour is a stable, strong pattern in FX and indices: the half-to-half correlation of the 168-bucket mean |return| profile is 0.80 to 0.92 (median over pairs), with the London/New York hours (server 09 to 18) two to three times as active as the late-evening and Asian hours. The signed mean (direction) profile is not stable: correlation between halves is 0.15 to 0.22 on H1 and between -0.26 and 0.68 on D1 weekday profiles. The flagged H1 FX buckets are server hour 00 on Tuesday to Friday (flagged on all 4 days for crosses and on 2 of 4 for majors and minors; mean signed bar return -0.02 to -0.05 A, pooled |t| above 4 in both halves) and the bar at Saturday 00, the end of the Friday session (-0.11 A crosses, -0.18 A majors; the FX D1 Saturday bar is flagged too, -0.04 to -0.10 A). Monday 01 is +0.09 A but not flagged (first half t 0.55). These coincide with the rollover hour and the weekend close, when the broker's spread widens; bars here are bid prices, so a wider spread alone lowers the bid. I have not tested that explanation. No bucket on H1 indices is flagged. On D1, shares in the recent track show a positive first-3-days-of-month mean (about +0.10 to +0.23 A in share_us, share_au, share_uk, etf_us, crypto) and a negative last-3-days mean (about -0.07 to -0.14 A), with the same signs in both halves; the long-track groups do not show it.

**Meaning for strategy design.** Activity is concentrated in known hours, which matters for stop width and for cost per R (A6). The directional patterns found are either at the rollover hour and weekend close (possibly a spread effect on bid prices, untested) or limited to a 2016-2021 share sample (a rising market). Neither is a basis for a rule without testing on confirmation data.

**NOT shown.** Seasonality in spread (A6 only covers its cost effect), session opens defined in local exchange time (all profiles are in server time, which shifts with daylight saving by one hour), and whether the hour-00 weakness exists in mid prices. The turn-of-month finding rests on 2016-2021 only and instruments that are strongly correlated.

## A6 Cost geometry (run P3-0005)

**Measured.** Cost of one round trip in R at the standard 2 A stop: (median spread at the bar's weekday and hour, in price units, + commission in price units) / (2 A) at every bar, pooled per group (and median of the instrument medians). `n_spread_only` = instruments with no established commission. Commission in points is from `commission_published.csv`.

| tf | track | group | n_instruments | n_spread_only | pooled_cost_R_median | pooled_cost_R_p90 | instr_median_of_medians | instr_median_of_p90 | instr_max_median |
|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 10 | 0 | 0.035 | 0.072 | 0.033 | 0.067 | 0.060 |
| H1 | long | fx_major_minor | 18 | 0 | 0.032 | 0.061 | 0.033 | 0.057 | 0.053 |
| H1 | long | index | 10 | 0 | 0.041 | 0.082 | 0.036 | 0.057 | 0.070 |
| H4 | long | commodity | 7 | 4 | 0.029 | 0.061 | 0.031 | 0.049 | 0.058 |
| H4 | long | crypto | 5 | 5 | 0.158 | 2.782 | 0.419 | 3.157 | 1.014 |
| H4 | long | etf_us | 6 | 0 | 0.050 | 0.112 | 0.052 | 0.092 | 0.089 |
| H4 | long | fx_cross | 10 | 0 | 0.020 | 0.152 | 0.018 | 0.162 | 0.033 |
| H4 | long | fx_major_minor | 18 | 0 | 0.018 | 0.094 | 0.018 | 0.132 | 0.030 |
| H4 | long | index | 11 | 0 | 0.021 | 0.042 | 0.022 | 0.035 | 0.039 |
| H4 | long | share_us | 5 | 0 | 0.061 | 0.127 | 0.049 | 0.091 | 0.085 |
| H4 | recent | commodity | 6 | 3 | 0.035 | 0.077 | 0.040 | 0.068 | 0.064 |
| H4 | recent | crypto | 5 | 5 | 0.044 | 0.189 | 0.054 | 0.119 | 0.107 |
| H4 | recent | etf_us | 10 | 0 | 0.034 | 0.079 | 0.033 | 0.056 | 0.093 |
| H4 | recent | share_au | 10 | 0 | 0.056 | 0.077 | 0.059 | 0.074 | 0.067 |
| H4 | recent | share_europe_other | 7 | 7 | 0.029 | 0.055 | 0.034 | 0.048 | 0.045 |
| H4 | recent | share_us | 149 | 0 | 0.055 | 0.160 | 0.060 | 0.138 | 0.108 |
| D1 | long | commodity | 10 | 7 | 0.019 | 0.064 | 0.030 | 0.047 | 0.072 |
| D1 | long | etf_us | 7 | 0 | 0.049 | 0.098 | 0.053 | 0.083 | 0.095 |
| D1 | long | fx_cross | 10 | 0 | 0.066 | 0.146 | 0.065 | 0.109 | 0.158 |
| D1 | long | fx_exotic | 23 | 0 | 0.144 | 0.264 | 0.155 | 0.235 | 0.247 |
| D1 | long | fx_major_minor | 18 | 0 | 0.044 | 0.092 | 0.056 | 0.093 | 0.078 |
| D1 | long | index | 14 | 0 | 0.011 | 0.037 | 0.011 | 0.016 | 0.045 |
| D1 | long | share_us | 8 | 0 | 0.052 | 0.088 | 0.053 | 0.079 | 0.092 |
| D1 | recent | commodity | 12 | 5 | 0.040 | 0.073 | 0.039 | 0.049 | 0.076 |
| D1 | recent | crypto | 5 | 5 | 0.026 | 0.123 | 0.020 | 0.099 | 0.067 |
| D1 | recent | etf_us | 18 | 0 | 0.036 | 0.078 | 0.038 | 0.050 | 0.067 |
| D1 | recent | share_au | 33 | 0 | 0.044 | 0.063 | 0.045 | 0.052 | 0.064 |
| D1 | recent | share_de | 7 | 0 | 0.057 | 0.075 | 0.057 | 0.074 | 0.067 |
| D1 | recent | share_europe_other | 8 | 8 | 0.018 | 0.055 | 0.018 | 0.023 | 0.071 |
| D1 | recent | share_uk | 33 | 0 | 0.052 | 0.069 | 0.052 | 0.063 | 0.073 |
| D1 | recent | share_us | 273 | 0 | 0.040 | 0.069 | 0.041 | 0.054 | 0.088 |

H1 cost in R (median over bars) by server hour of day:

| hour | fx_cross | fx_major_minor | index |
|---|---|---|---|
| 0 | 0.282 | 0.188 | 0.011 |
| 1 | 0.037 | 0.033 | 0.051 |
| 2 | 0.036 | 0.032 | 0.052 |
| 3 | 0.036 | 0.032 | 0.045 |
| 4 | 0.036 | 0.032 | 0.041 |
| 5 | 0.036 | 0.032 | 0.043 |
| 6 | 0.036 | 0.032 | 0.045 |
| 7 | 0.038 | 0.033 | 0.047 |
| 8 | 0.039 | 0.033 | 0.044 |
| 9 | 0.036 | 0.032 | 0.041 |
| 10 | 0.036 | 0.032 | 0.040 |
| 11 | 0.035 | 0.031 | 0.040 |
| 12 | 0.034 | 0.031 | 0.040 |
| 13 | 0.034 | 0.031 | 0.039 |
| 14 | 0.034 | 0.031 | 0.042 |
| 15 | 0.033 | 0.030 | 0.042 |
| 16 | 0.032 | 0.030 | 0.040 |
| 17 | 0.031 | 0.029 | 0.036 |
| 18 | 0.030 | 0.028 | 0.039 |
| 19 | 0.031 | 0.029 | 0.043 |
| 20 | 0.031 | 0.029 | 0.042 |
| 21 | 0.032 | 0.029 | 0.040 |
| 22 | 0.032 | 0.029 | 0.042 |
| 23 | 0.035 | 0.032 | 0.051 |

Per instrument: `tables/a6_instrument.csv`; H1 90th percentile by hour: `tables/a6_h1_by_hour.csv`.

**What it shows.** On H1 the typical round trip costs 0.03 to 0.04 R in FX and indices; on D1 it is 0.04 to 0.07 R for FX majors, crosses and shares, 0.14 for exotic FX and about 0.01 for indices. On H1 and D1 the 90th percentile is about twice the median. In FX the cost is concentrated in the hour 00 bar (0.19 to 0.28 R on H1 against 0.03 to 0.04 R elsewhere); on H4 and D1 the bar that opens at hour 00 is the entry bar, which is why those timeframes show high 90th percentiles (H4 FX 0.09 to 0.15 R). A group with a typical cost of 0.04 R needs an average edge above 0.04 R per trade before it breaks even, on top of whatever the yardsticks lose to randomness: the yardstick table above shows random entries on H1 FX at -0.04 to -0.06 R.

**Meaning for strategy design.** Cost per trade in R is small on the liquid groups but is of the same order as the average result of every yardstick; on H1 FX the rollover-hour bar is about six times as expensive as the rest, so rules are best judged with that hour's spread or not entered there, and wider stops (A7) lower cost in R proportionally (cost in R scales as 1/stop distance).

**NOT shown.** Measured commission (published rates, and 30 symbols spread only), costs in stress conditions, swap, slippage, or intraday spread changes around news. Spreads are today's, applied to history (spreads were probably wider earlier). Long-track crypto H4 is expensive under this table (median cost 0.06 to 1.0 R by instrument; the export caps spreads at 5000 points).

## A7 Anatomy of losses (run P3-0006)

**Measured.** Entry at the next open on every bar in both directions, stop 50 A (almost never reached: `share_hit_50A_stop` is at most 1.3 percent with the 32-bar exit (long-track crypto H4) and mostly below 0.1 percent; with the 128-bar exit it is 0.5 to 9 percent in crypto, ETF and some share and D1 FX cells), time exit after 32 or 128 bars, net of spread and commission; result and excursions converted to units of A. Winner: result above +1 A; loser: below -1 A; the rest flat. Table: maximum adverse excursion (MAE) of eventual winners, maximum favourable excursion (MFE) of eventual losers, and the share of eventual winners that a stop at that distance would have stopped out (MAE at or above the stop). This is the population of random entries (every bar), the reference against which a conditioned entry has to be compared.

Time exit 32 bars:

| tf | track | group | n_trades | share_winners | share_losers | win_mae_q25 | win_mae_q50 | win_mae_q75 | win_mae_p90 | lose_mfe_q50 | lose_mfe_p90 | winners_stopped_at_1A | winners_stopped_at_1.5A | winners_stopped_at_2A | winners_stopped_at_3A |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 2044238 | 0.358 | 0.382 | 0.561 | 1.07 | 1.82 | 2.77 | 0.95 | 2.66 | 0.529 | 0.337 | 0.21 | 0.0799 |
| H1 | long | fx_major_minor | 3379684 | 0.372 | 0.39 | 0.531 | 1.06 | 1.84 | 2.78 | 1 | 2.74 | 0.527 | 0.343 | 0.215 | 0.0808 |
| H1 | long | index | 246290 | 0.389 | 0.408 | 0.596 | 1.23 | 2.19 | 3.34 | 1.07 | 3.2 | 0.583 | 0.415 | 0.289 | 0.133 |
| H4 | long | commodity | 46540 | 0.387 | 0.401 | 0.537 | 1.11 | 1.95 | 2.95 | 0.984 | 2.84 | 0.541 | 0.366 | 0.24 | 0.095 |
| H4 | long | crypto | 15456 | 0.277 | 0.546 | 0.673 | 1.52 | 3.2 | 5.34 | 0 | 2.17 | 0.641 | 0.507 | 0.408 | 0.272 |
| H4 | long | etf_us | 44748 | 0.384 | 0.408 | 0.552 | 1.21 | 2.12 | 3.2 | 1.1 | 3.08 | 0.575 | 0.406 | 0.277 | 0.12 |
| H4 | long | fx_cross | 522034 | 0.37 | 0.393 | 0.576 | 1.11 | 1.9 | 2.85 | 0.977 | 2.73 | 0.546 | 0.36 | 0.228 | 0.0861 |
| H4 | long | fx_major_minor | 861900 | 0.381 | 0.396 | 0.54 | 1.09 | 1.9 | 2.81 | 1.02 | 2.75 | 0.537 | 0.357 | 0.228 | 0.0809 |
| H4 | long | index | 89434 | 0.393 | 0.402 | 0.544 | 1.18 | 2.14 | 3.25 | 1.09 | 3.18 | 0.562 | 0.401 | 0.279 | 0.124 |
| H4 | long | share_us | 34702 | 0.375 | 0.406 | 0.534 | 1.13 | 2.02 | 3.06 | 0.925 | 2.87 | 0.549 | 0.378 | 0.255 | 0.106 |
| H4 | recent | commodity | 44662 | 0.384 | 0.402 | 0.575 | 1.19 | 2.06 | 3.16 | 1.04 | 3.02 | 0.571 | 0.396 | 0.263 | 0.113 |
| H4 | recent | crypto | 40138 | 0.368 | 0.397 | 0.561 | 1.12 | 1.92 | 2.85 | 0.816 | 2.59 | 0.551 | 0.368 | 0.231 | 0.0857 |
| H4 | recent | etf_us | 30732 | 0.389 | 0.407 | 0.553 | 1.33 | 2.51 | 4.07 | 1.2 | 3.92 | 0.597 | 0.455 | 0.339 | 0.188 |
| H4 | recent | share_au | 19688 | 0.396 | 0.414 | 0.518 | 1.14 | 2.04 | 3.18 | 1.12 | 3.16 | 0.553 | 0.381 | 0.259 | 0.118 |
| H4 | recent | share_europe_other | 35082 | 0.389 | 0.402 | 0.513 | 1.11 | 2 | 3.12 | 0.995 | 3.03 | 0.541 | 0.371 | 0.251 | 0.111 |
| H4 | recent | share_us | 312402 | 0.377 | 0.412 | 0.661 | 1.32 | 2.25 | 3.38 | 1.04 | 3.08 | 0.614 | 0.441 | 0.304 | 0.137 |
| D1 | long | commodity | 45762 | 0.377 | 0.389 | 0.511 | 1.08 | 1.97 | 2.96 | 0.991 | 2.88 | 0.53 | 0.361 | 0.242 | 0.0957 |
| D1 | long | etf_us | 48958 | 0.385 | 0.406 | 0.536 | 1.18 | 2.06 | 3.11 | 1.1 | 3.05 | 0.565 | 0.395 | 0.264 | 0.11 |
| D1 | long | fx_cross | 122952 | 0.356 | 0.393 | 0.621 | 1.16 | 1.95 | 2.91 | 0.9 | 2.68 | 0.564 | 0.374 | 0.24 | 0.0918 |
| D1 | long | fx_exotic | 93104 | 0.345 | 0.414 | 0.749 | 1.27 | 2.01 | 2.91 | 0.755 | 2.43 | 0.62 | 0.405 | 0.252 | 0.0907 |
| D1 | long | fx_major_minor | 237176 | 0.384 | 0.404 | 0.524 | 1.09 | 1.95 | 2.97 | 0.938 | 2.83 | 0.535 | 0.363 | 0.24 | 0.0977 |
| D1 | long | index | 73496 | 0.391 | 0.397 | 0.528 | 1.18 | 2.1 | 3.12 | 1.12 | 3.07 | 0.561 | 0.4 | 0.272 | 0.111 |
| D1 | long | share_us | 45004 | 0.393 | 0.412 | 0.536 | 1.12 | 2 | 3.08 | 1.03 | 3.01 | 0.548 | 0.376 | 0.251 | 0.107 |
| D1 | recent | commodity | 21342 | 0.379 | 0.396 | 0.505 | 1.06 | 1.88 | 2.95 | 0.919 | 2.8 | 0.522 | 0.337 | 0.225 | 0.0954 |
| D1 | recent | crypto | 10578 | 0.387 | 0.406 | 0.483 | 1.04 | 1.95 | 3.21 | 0.815 | 3 | 0.516 | 0.363 | 0.238 | 0.114 |
| D1 | recent | etf_us | 23634 | 0.401 | 0.413 | 0.499 | 1.21 | 2.29 | 3.52 | 1.17 | 3.51 | 0.567 | 0.425 | 0.307 | 0.156 |
| D1 | recent | share_au | 30126 | 0.382 | 0.4 | 0.474 | 1.04 | 1.93 | 3.11 | 1.01 | 3.08 | 0.516 | 0.35 | 0.238 | 0.109 |
| D1 | recent | share_de | 6970 | 0.374 | 0.398 | 0.538 | 1.11 | 1.9 | 2.86 | 1.01 | 2.8 | 0.548 | 0.357 | 0.223 | 0.0868 |
| D1 | recent | share_europe_other | 15240 | 0.393 | 0.402 | 0.523 | 1.13 | 2.11 | 3.22 | 1.04 | 3.15 | 0.549 | 0.393 | 0.276 | 0.12 |
| D1 | recent | share_uk | 24136 | 0.363 | 0.387 | 0.543 | 1.12 | 1.92 | 2.77 | 1.06 | 2.72 | 0.551 | 0.365 | 0.227 | 0.0772 |
| D1 | recent | share_us | 238320 | 0.385 | 0.403 | 0.544 | 1.12 | 1.99 | 3.06 | 1.02 | 2.96 | 0.548 | 0.373 | 0.248 | 0.105 |

Time exit 128 bars:

| tf | track | group | n_trades | win_mae_q50 | win_mae_p90 | lose_mfe_q50 | lose_mfe_p90 | winners_stopped_at_1A | winners_stopped_at_1.5A | winners_stopped_at_2A | winners_stopped_at_3A |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | 2042318 | 2.17 | 5.85 | 2.06 | 5.76 | 0.772 | 0.645 | 0.535 | 0.358 |
| H1 | long | fx_major_minor | 3376228 | 2.26 | 5.89 | 2.2 | 5.85 | 0.772 | 0.655 | 0.55 | 0.375 |
| H1 | long | index | 244370 | 2.64 | 7.11 | 2.49 | 6.97 | 0.797 | 0.696 | 0.605 | 0.449 |
| H4 | long | commodity | 45196 | 2.45 | 6.92 | 2.34 | 6.8 | 0.778 | 0.675 | 0.578 | 0.419 |
| H4 | long | crypto | 14496 | 3.48 | 9.06 | 0.585 | 4.62 | 0.828 | 0.748 | 0.682 | 0.56 |
| H4 | long | etf_us | 43596 | 2.51 | 6.52 | 2.39 | 6.49 | 0.792 | 0.69 | 0.591 | 0.423 |
| H4 | long | fx_cross | 520114 | 2.3 | 6 | 2.17 | 5.89 | 0.782 | 0.666 | 0.558 | 0.379 |
| H4 | long | fx_major_minor | 858444 | 2.29 | 5.93 | 2.22 | 5.88 | 0.771 | 0.657 | 0.554 | 0.379 |
| H4 | long | index | 87322 | 2.71 | 7.24 | 2.62 | 7.15 | 0.793 | 0.698 | 0.611 | 0.456 |
| H4 | long | share_us | 33742 | 2.27 | 6.07 | 2.08 | 5.84 | 0.766 | 0.653 | 0.551 | 0.384 |
| H4 | recent | commodity | 43510 | 2.43 | 6.48 | 2.3 | 6.36 | 0.78 | 0.677 | 0.578 | 0.412 |
| H4 | recent | crypto | 39178 | 2.29 | 6.69 | 1.99 | 6.39 | 0.772 | 0.658 | 0.555 | 0.387 |
| H4 | recent | etf_us | 28812 | 2.96 | 8.4 | 2.82 | 8.25 | 0.801 | 0.715 | 0.633 | 0.494 |
| H4 | recent | share_au | 17768 | 2.41 | 7.09 | 2.39 | 7.13 | 0.774 | 0.666 | 0.571 | 0.417 |
| H4 | recent | share_europe_other | 33738 | 2.47 | 6.7 | 2.36 | 6.59 | 0.777 | 0.671 | 0.574 | 0.423 |
| H4 | recent | share_us | 283794 | 2.63 | 6.9 | 2.36 | 6.63 | 0.812 | 0.71 | 0.61 | 0.442 |
| D1 | long | commodity | 43842 | 2.26 | 6.04 | 2.17 | 5.96 | 0.762 | 0.652 | 0.549 | 0.37 |
| D1 | long | etf_us | 47614 | 2.45 | 6.48 | 2.38 | 6.5 | 0.785 | 0.68 | 0.58 | 0.411 |
| D1 | long | fx_cross | 121032 | 2.24 | 5.76 | 1.99 | 5.53 | 0.787 | 0.665 | 0.55 | 0.364 |
| D1 | long | fx_exotic | 88688 | 2.31 | 5.75 | 1.83 | 5.31 | 0.814 | 0.685 | 0.567 | 0.371 |
| D1 | long | fx_major_minor | 233720 | 2.29 | 6.64 | 2.14 | 6.48 | 0.763 | 0.654 | 0.554 | 0.389 |
| D1 | long | index | 70808 | 2.38 | 6.18 | 2.32 | 6.15 | 0.777 | 0.672 | 0.57 | 0.39 |
| D1 | long | share_us | 43468 | 2.33 | 6.21 | 2.24 | 6.15 | 0.768 | 0.66 | 0.56 | 0.393 |
| D1 | recent | commodity | 19038 | 2.37 | 7.23 | 2.23 | 7.15 | 0.765 | 0.65 | 0.562 | 0.409 |
| D1 | recent | crypto | 9618 | 2.08 | 6.66 | 1.82 | 6.5 | 0.721 | 0.613 | 0.515 | 0.36 |
| D1 | recent | etf_us | 20178 | 2.67 | 8.27 | 2.63 | 8.23 | 0.768 | 0.68 | 0.599 | 0.46 |
| D1 | recent | share_au | 23790 | 2.04 | 5.74 | 2.01 | 5.75 | 0.727 | 0.604 | 0.508 | 0.349 |
| D1 | recent | share_de | 5626 | 2.27 | 5.11 | 2.16 | 5.07 | 0.747 | 0.628 | 0.539 | 0.367 |
| D1 | recent | share_europe_other | 13704 | 2.65 | 9.11 | 2.57 | 9.05 | 0.779 | 0.686 | 0.598 | 0.447 |
| D1 | recent | share_uk | 17800 | 2.25 | 5.1 | 2.17 | 5.04 | 0.784 | 0.668 | 0.554 | 0.355 |
| D1 | recent | share_us | 185904 | 2.16 | 6.09 | 2.05 | 5.99 | 0.753 | 0.636 | 0.531 | 0.358 |

Further columns (losers cut at the same stop distances, hit rate of the 50 A stop, counts): `tables/a7_group.csv`. Figure: `figures/a7_winners_stopped_out.png`.

**What it shows.** For random entries held 32 bars on H1 FX majors, a trade that ends at least 1 A up had gone at least 1 A against the entry in 53 percent of cases, 1.5 A in 34 percent, 2 A in 22 percent and 3 A in 8 percent; the median MAE of eventual winners is 1.06 A and the 90th percentile 2.8 A. Held 128 bars the same figures are 77, 66, 55 and 38 percent. Other groups and timeframes are within about ten points of these (indices and the recent-track ETFs and shares somewhat higher). Eventual losers of the 32-bar exit had a median MFE of 0.75 to 1.2 A in every group except long-track crypto H4 (0), i.e. about half of them were at least 1 A in profit at some point; with the 128-bar exit the median is 1.8 to 2.8 A. Excursions grow with the holding period, so the share of winners a stop of a given width kills depends mainly on the holding time, much less on the market.

**Meaning for strategy design.** With a 2 A stop and a 32-bar hold the harness stops out roughly a fifth of what would otherwise end as a +1 A or better random trade; a stop that kills fewer than 10 percent of such winners would need to be about 3 A at 32 bars on H1 FX (8 percent; 13 percent on H1 indices) and wider at longer holds. How much a conditioned entry improves on these shares is what an entry idea has to show against this reference.

**NOT shown.** MAE and MFE of any non-random entry set, results with a trailing stop or target, the effect of the stop on the final result (this table has no stop), and the 1 A threshold sensitivity. Overlapping trades (every bar is an entry) are not independent, so counts here are descriptive only.

## Open points and decisions that the brief did not fix

1. Rollover-hour spread in D1 and H4 costs (limit 2): the cost model charges the entry bar's hour; no alternative was run. Decision for the lead: keep, or define a documented cost convention for D1/H4 as a new cost-model version before confirmation.
2. Early D1 FX history (limit 3): D1 files are not trimmed (`trim_sparse_history` returns D1 unchanged by design). A year-based or flat-bar-based trim for D1 would be a new logged rule; I did not apply it.
3. Long-track crypto H4 passes the phase-1 affordability flag but costs 0.06 to 1.0 R per trade under the hour-by-hour spread table with the export's 5000-point cap: the flag and the table disagree. Logged here as an issue; no step skipped.
4. 30 universe symbols have no established commission and ran as spread only (limit 4).
5. Smoke runs: before the full run I ran every study on the first 3 instruments of each group into a scratch folder (not under `runs/`, not registered), including the yardsticks on real discovery data; nothing was changed in any definition afterwards. The yardstick definitions in the registry were evaluated once in run P3-0007; the diagnostic run P3-0008 re-evaluates the same trades without benchmark and is not a new variant.

