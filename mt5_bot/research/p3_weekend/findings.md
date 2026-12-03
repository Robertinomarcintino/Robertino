# A9: Holding over breaks, risk against reward (discovery data only)

Runs: part 1 P3-0016, part 2 P3-0017, part 3 P3-0018, part 4 P3-0019. Data hash `8c1cdac9326c644a`. Definitions: `library/00_phase3_programme.md` v1.3 section 2b (fixed). Cost model cm-mt5-0.1. Footers of the tables: part 1 `run P3-0016 | data 8c1cdac9326c644a | 1999-01-04 .. 2021-12-31 (discovery) | cost model cm-mt5-0.1 | 2026-12-03`; part 3 `run P3-0018 | data 8c1cdac9326c644a | 1999-01-04 .. 2021-12-31 (discovery) | cost model cm-mt5-0.1 | 2026-12-03`.

This is a description of what happened on discovery bars. It is not a recommendation to trade. The entries of part 3 are the reference rule Y1 and random entries, not a strategy.

## 1. Plain answer: holding over the weekend

Per cell of part 3 (timeframe, track, group). Y1 entries, exit CH3 (stop 2 A, chandelier 3 A, at most 256 bars). 'Mean effect per trade' is the paired difference in R per signal against simply holding (FLAT minus HOLD, REENTER minus HOLD), with the t-statistic of weekly sums. 'Cost of avoiding' is the median cost of one extra exit and entry at a weekend break (part 2: spread before + spread after + commission, in R of a 2 A stop, group-wide, H1 bars). 'Random' = the same difference averaged over 100 sets of random entries (mean t and the 5th-95th percentile band of t). A verdict says 'better/worse' only when |t| >= 2.

| cell | signals | met weekend | HOLD mean R | FLAT-HOLD (t) | REENTER-HOLD (t) | worst signal HOLD / FLAT / REENTER | cost of avoiding (R, median) | Y1 verdict FLAT / REENTER | random FLAT t [p05,p95] | random REENTER t [p05,p95] |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 long fx_cross | 17503 | 0.181 | -0.055 | +0.022 (3.7) | -0.012 (-3.0) | -6.5 / -3.6 / -3.9 | 0.053 | better / worse | 3.5 [1.7, 5.2] | -1.9 [-3.1, -0.5] |
| H1 long fx_major_minor | 29640 | 0.168 | -0.051 | +0.021 (4.6) | -0.010 (-3.7) | -12.9 / -2.2 / -2.2 | 0.045 | better / worse | 3.4 [2.1, 5.0] | -3.6 [-4.9, -2.2] |
| H1 long index | 2201 | 0.181 | 0.051 | -0.027 (-1.3) | -0.025 (-1.8) | -6.5 / -6.5 / -6.5 | 0.108 | no clear difference / no clear difference | -0.6 [-1.8, 0.7] | -1.2 [-2.5, 0.2] |
| H4 long etf_us | 9 | 0.667 | -0.266 | -0.008 (-0.0) | -0.516 (-2.7) | -1.1 / -1.1 / -1.5 | 0.224 | no clear difference / worse | -0.2 [-1.6, 1.5] | -1.1 [-2.4, 0.4] |
| H4 long fx_cross | 4780 | 0.533 | -0.053 | +0.055 (3.1) | -0.018 (-1.8) | -3.6 / -1.1 / -1.9 | 0.053 | better / no clear difference | 0.9 [-0.6, 2.3] | -0.7 [-2.1, 0.9] |
| H4 long fx_major_minor | 7984 | 0.543 | -0.024 | +0.032 (2.0) | -0.021 (-2.5) | -2.8 / -1.4 / -2.5 | 0.045 | no clear difference / worse | 1.7 [0.1, 3.5] | -1.2 [-2.6, 0.2] |
| H4 long index | 650 | 0.546 | 0.094 | -0.044 (-0.6) | +0.005 (0.1) | -2.1 / -1.1 / -2.7 | 0.108 | no clear difference / no clear difference | -0.8 [-1.8, 0.2] | -0.9 [-2.3, 0.6] |
| H4 recent commodity | 419 | 0.487 | 0.058 | -0.028 (-0.5) | -0.070 (-2.2) | -1.6 / -1.0 / -2.0 | 0.353 | no clear difference / worse | -0.6 [-2.0, 0.9] | -1.2 [-2.7, 0.7] |
| H4 recent etf_us | 295 | 0.685 | -0.117 | +0.063 (0.6) | -0.163 (-1.8) | -6.5 / -6.5 / -6.5 | 0.456 | no clear difference / no clear difference | -0.5 [-1.6, 1.0] | -2.4 [-3.6, -1.0] |
| H4 recent share_au | 152 | 0.691 | -0.317 | +0.132 (1.8) | -0.029 (-0.5) | -2.3 / -1.5 / -2.3 | 0.194 | no clear difference / no clear difference | -0.2 [-1.4, 1.3] | -0.9 [-2.2, 0.8] |
| H4 recent share_europe_other | 312 | 0.683 | 0.043 | -0.061 (-0.6) | -0.070 (-0.9) | -2.6 / -2.6 / -2.6 | 0.167 | no clear difference / no clear difference | -0.6 [-1.7, 0.8] | -1.4 [-2.6, -0.2] |
| H4 recent share_us | 2300 | 0.707 | -0.031 | -0.009 (-0.2) | -0.150 (-6.1) | -4.8 / -4.8 / -4.8 | 0.472 | no clear difference / worse | -1.7 [-2.6, -0.5] | -5.4 [-6.7, -4.0] |

Groups that have no part-3 cell (fewer than 5 usable instruments on H1 / H4, or no H1 long-track cell) are covered by parts 1, 2 and 4 only.

### Part 1 and 2 in one line per group (weekend / holiday breaks, H1 bars)

| track | group | instr | breaks | mean gap, long (A) | p01 long | long worse -1 A | long worse -2 A | winning worse -1 A | winning worse -2 A | avoid cost, median R | avoid cost, p90 R |
|---|---|---|---|---|---|---|---|---|---|---|---|
| long | commodity | 7 | 1071 | -0.036 | -3.414 | 0.069 | 0.024 | 0.065 | 0.022 | 0.318 | 1.047 |
| long | crypto | 1 | 107 | 22.063 | -9.611 | 0.243 | 0.140 | 0.350 | 0.200 | 0.327 | 6.695 |
| long | etf_us | 10 | 520 | 0.066 | -4.171 | 0.117 | 0.058 | 0.156 | 0.039 | 0.224 | 1.423 |
| long | fx_cross | 10 | 8705 | -0.112 | -3.239 | 0.116 | 0.030 | 0.109 | 0.033 | 0.053 | 0.160 |
| long | fx_exotic | 31 | 8971 | -0.146 | -4.091 | 0.172 | 0.047 | 0.144 | 0.048 | 0.705 | 3.515 |
| long | fx_major_minor | 18 | 14416 | -0.006 | -2.942 | 0.123 | 0.029 | 0.129 | 0.034 | 0.045 | 0.154 |
| long | index | 12 | 1874 | 0.057 | -4.045 | 0.132 | 0.053 | 0.167 | 0.068 | 0.108 | 0.426 |
| long | share_de | 13 | 624 | -0.200 | -3.416 | 0.159 | 0.051 | 0.146 | 0.057 | 0.301 | 1.075 |
| long | share_uk | 23 | 1128 | -0.844 | -7.423 | 0.311 | 0.150 | 0.304 | 0.149 | 0.611 | 2.908 |
| long | share_us | 29 | 8815 | -0.035 | -3.475 | 0.150 | 0.042 | 0.154 | 0.041 | 0.469 | 1.097 |
| recent | commodity | 12 | 2120 | 0.034 | -4.024 | 0.120 | 0.042 | 0.120 | 0.044 | 0.353 | 0.627 |
| recent | crypto | 4 | 415 | 0.255 | -12.808 | 0.352 | 0.243 | 0.397 | 0.256 | 0.362 | 1.165 |
| recent | etf_us | 40 | 5489 | -0.251 | -9.764 | 0.289 | 0.180 | 0.284 | 0.139 | 0.456 | 2.649 |
| recent | fx_exotic | 1 | 188 | -0.177 | -2.836 | 0.165 | 0.037 | 0.095 | 0.012 | 0.454 | 0.736 |
| recent | index | 5 | 684 | 0.142 | -4.655 | 0.111 | 0.050 | 0.139 | 0.052 | 0.604 | 1.353 |
| recent | share_au | 45 | 4443 | -0.256 | -4.368 | 0.234 | 0.092 | 0.249 | 0.084 | 0.194 | 0.429 |
| recent | share_de | 11 | 1040 | -0.095 | -4.405 | 0.183 | 0.069 | 0.159 | 0.036 | 0.355 | 0.731 |
| recent | share_europe_other | 9 | 1768 | -0.217 | -4.893 | 0.233 | 0.095 | 0.202 | 0.060 | 0.167 | 0.588 |
| recent | share_uk | 81 | 7023 | -0.212 | -4.470 | 0.259 | 0.096 | 0.241 | 0.076 | 0.403 | 0.750 |
| recent | share_us | 404 | 39714 | -0.148 | -4.587 | 0.217 | 0.078 | 0.185 | 0.052 | 0.472 | 1.334 |

Reading the numbers: a gap worse than -1 A means a 2 A stop loses half its distance again before it can act; worse than -2 A means a 2 A stop is jumped (fills at the open beyond it). The first-half / second-half split of part 1 is below.

**Which way the numbers point (Y1 reference entries, discovery, bars and median spreads only):**

- FX majors/minors and crosses (H1 and H4, four cells): FLAT minus HOLD is positive in all four cells, with weekly t of 3.7 and 4.6 on H1 and 3.1 and 2.0 on H4 (the last one sits on the threshold). The random-entry sets point the same way on H1 (band of t above 0) and weakly on H4 (the 5th-95th band of t includes 0 for fx_cross). The gain comes mainly from removing the worst gap cases (worst signal and the share of legs below -1.2 R fall). REENTER gives that gain back: on H1 and H4 FX it is below HOLD (paired t between -1.8 and -3.7, random sets agree on H1 fx_major_minor and fx_cross) because the second entry pays spread and commission again and restarts the stop at 2 A. The pre-declared sensitivity reading (REENTER_SKIPWIDE, H1 only: re-entry not taken when the reopening hour is wide) lands close to HOLD (paired t -1.2 to 0.1).

- Index, commodity and share cells: no cell shows a gain from closing at |t| >= 2. FLAT minus HOLD is negative or near zero in index (H1 t -1.3, H4 -0.6), commodity (-0.5) and share_us (-0.2), and positive but not significant in share_au (t 1.8) and etf_us recent (0.6). REENTER is clearly worse than HOLD in share_us H4 recent (t -6.1, random sets t -5.4) and in commodity H4 recent (-2.2, random sets inside their band); in the other cells the sign is negative but within noise.

- Cells with few signals (H4 long etf_us: 9 signals) carry no information; its Y1 numbers are listed only because the cell passed the 5-instrument rule.

- Not significant is not zero: with the stated numbers of signals the weekly t-statistics cannot separate a cost of about 0.03 R per signal from zero in most non-FX cells.

## 2. Harness conventions (D-031, D-034)

- Bars only through `dataloader.load_bars(..., period="discovery")` (long track to 2018-12-31, recent track to 2021-12-31). Nothing generated, filled or altered; H4 is a resampling of the real (trimmed) H1 bars.
- **D-034 history start (replaces the D-031 start rule):** history starts at the first calendar year in which the H1 series has at least 1,000 bars and at least half of the steps between consecutive bars in that year are exactly 3,600 s; D1 (only for A in part 4): first year with at least 200 bars and fewer than 5% with high = low. No such year: the instrument is left out and listed (`tables/p1w_skipped_units.csv` etc.): 15 instruments in part 1 (listed: Copper, Soybeans, Wheat, BTCAUD, BTCEUR, BTCGBP, ETHEUR, ETHGBP, SDY.US, SCI25, US500, PLUS.GB, NOK.US, ETCUSD, ETHAUD). The 5-instrument minimum per part-3 cell was re-checked after exclusions: dropped cells are H4 long commodity (4 of 7 usable); H4 long crypto (1 of 5 usable); H4 recent crypto (3 of 5 usable).

- Symbols ending in `-24` whose base symbol is in the universe are left out (117 symbols, `tables/dropped_24_symbols.csv`).

- D-031 entry timing: H1 entries in an hour whose median spread exceeds 2x the instrument's all-hours median are not taken; on H4 the entry (and every exit) is charged the median spread of the first hour at or after the bar's open that passes the test. Commission as published (NaN = 0).

- Parts 1, 2 and 4 use every long/recent, non-duplicate instrument on H1 (no affordability filter) that survives D-034: 766 instruments in part 1. Part 3 uses the cells of the programme (H1 long track: groups with >= 5 affordable instruments; all H4 cells).

- Note on the spread test: the tick table holds integer median spreads in points. Where the all-hours median is 0 (EURUSD) the test `median <= 2 x overall` passes only hours whose median is 0, so about 70% of EURUSD H1 hours are valid entry hours.

## 3. Part 1: what a break does to an open position (run P3-0016)

Gap = first open after the break minus last close before it, in A = ATR(20) at the last bar before the break, signed by the position. Kinds: long only; with the 20-bar trend; with the 100-bar trend; winning trend position (100-bar trend and at least 2 A in profit against the price 32 bars earlier). Halves: first / second half of each instrument's own discovery period (midpoint in time). `sd` is inflated by a few extreme gaps in some groups (see data notes); the percentiles and shares are robust.

**fx_major_minor (long track), weekend_holiday breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 14416 | -0.006 | 1.206 | -2.942 | -1.623 | 1.604 | 0.123 | 0.029 |
| long | first_half | 7179 | 0.009 | 1.169 | -2.605 | -1.484 | 1.509 | 0.108 | 0.022 |
| long | second_half | 7237 | -0.020 | 1.241 | -3.336 | -1.783 | 1.684 | 0.138 | 0.037 |
| trend20 | all | 14358 | -0.021 | 1.207 | -3.142 | -1.640 | 1.591 | 0.124 | 0.032 |
| trend20 | first_half | 7128 | -0.006 | 1.171 | -2.810 | -1.458 | 1.528 | 0.110 | 0.025 |
| trend20 | second_half | 7230 | -0.035 | 1.242 | -3.494 | -1.807 | 1.658 | 0.138 | 0.040 |
| trend100 | all | 14393 | 0.002 | 1.206 | -3.130 | -1.600 | 1.624 | 0.120 | 0.030 |
| trend100 | first_half | 7157 | -0.005 | 1.170 | -2.809 | -1.464 | 1.516 | 0.109 | 0.023 |
| trend100 | second_half | 7236 | 0.008 | 1.242 | -3.349 | -1.721 | 1.719 | 0.132 | 0.037 |
| winning | all | 6227 | -0.010 | 1.271 | -3.171 | -1.644 | 1.650 | 0.129 | 0.034 |
| winning | first_half | 2969 | -0.000 | 1.325 | -3.173 | -1.523 | 1.635 | 0.118 | 0.030 |
| winning | second_half | 3258 | -0.020 | 1.219 | -3.147 | -1.723 | 1.657 | 0.139 | 0.037 |

**index (long track), weekend_holiday breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 1874 | 0.057 | 1.448 | -4.045 | -2.112 | 2.166 | 0.132 | 0.053 |
| long | first_half | 914 | -0.049 | 1.472 | -4.072 | -2.303 | 2.049 | 0.137 | 0.062 |
| long | second_half | 960 | 0.159 | 1.418 | -4.013 | -1.857 | 2.177 | 0.128 | 0.045 |
| trend20 | all | 1862 | -0.035 | 1.451 | -4.898 | -2.163 | 2.147 | 0.152 | 0.057 |
| trend20 | first_half | 906 | 0.058 | 1.473 | -4.877 | -1.820 | 2.534 | 0.126 | 0.043 |
| trend20 | second_half | 956 | -0.123 | 1.425 | -5.190 | -2.367 | 1.865 | 0.177 | 0.070 |
| trend100 | all | 1818 | -0.060 | 1.469 | -4.902 | -2.437 | 1.988 | 0.157 | 0.067 |
| trend100 | first_half | 859 | -0.107 | 1.513 | -5.121 | -2.699 | 1.923 | 0.156 | 0.075 |
| trend100 | second_half | 959 | -0.018 | 1.428 | -4.439 | -2.203 | 2.027 | 0.157 | 0.059 |
| winning | all | 908 | -0.059 | 1.428 | -4.885 | -2.497 | 2.002 | 0.167 | 0.068 |
| winning | first_half | 418 | -0.032 | 1.458 | -4.885 | -2.579 | 2.082 | 0.146 | 0.067 |
| winning | second_half | 490 | -0.082 | 1.404 | -4.341 | -2.403 | 1.942 | 0.186 | 0.069 |

**share_us (long track), weekend_holiday breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 8815 | -0.035 | 1.268 | -3.475 | -1.824 | 1.797 | 0.150 | 0.042 |
| long | first_half | 4272 | -0.031 | 1.143 | -2.972 | -1.678 | 1.558 | 0.135 | 0.032 |
| long | second_half | 4543 | -0.039 | 1.374 | -4.223 | -2.003 | 1.966 | 0.164 | 0.050 |
| trend20 | all | 8781 | -0.003 | 1.268 | -3.068 | -1.769 | 1.847 | 0.145 | 0.038 |
| trend20 | first_half | 4255 | -0.044 | 1.142 | -2.766 | -1.631 | 1.627 | 0.135 | 0.030 |
| trend20 | second_half | 4526 | 0.036 | 1.376 | -3.391 | -1.906 | 2.050 | 0.155 | 0.045 |
| trend100 | all | 8548 | -0.054 | 1.282 | -3.380 | -1.860 | 1.795 | 0.160 | 0.042 |
| trend100 | first_half | 4013 | -0.067 | 1.170 | -3.120 | -1.714 | 1.599 | 0.144 | 0.034 |
| trend100 | second_half | 4535 | -0.042 | 1.374 | -3.580 | -2.003 | 1.966 | 0.173 | 0.050 |
| winning | all | 3987 | -0.045 | 1.368 | -3.331 | -1.823 | 1.806 | 0.154 | 0.041 |
| winning | first_half | 1809 | -0.112 | 1.288 | -3.053 | -1.784 | 1.603 | 0.143 | 0.039 |
| winning | second_half | 2178 | 0.012 | 1.429 | -3.409 | -1.897 | 1.986 | 0.163 | 0.044 |

**share_us (long track), overnight breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 35477 | -0.068 | 1.328 | -3.190 | -1.897 | 1.681 | 0.161 | 0.044 |
| long | first_half | 19058 | -0.051 | 1.411 | -3.093 | -2.017 | 1.848 | 0.191 | 0.051 |
| long | second_half | 16419 | -0.088 | 1.223 | -3.340 | -1.725 | 1.404 | 0.126 | 0.036 |
| trend20 | all | 35254 | -0.207 | 1.313 | -3.265 | -2.059 | 1.442 | 0.193 | 0.054 |
| trend20 | first_half | 18921 | -0.353 | 1.368 | -3.329 | -2.256 | 1.399 | 0.259 | 0.075 |
| trend20 | second_half | 16333 | -0.038 | 1.226 | -3.115 | -1.613 | 1.500 | 0.118 | 0.030 |
| trend100 | all | 34447 | -0.120 | 1.338 | -3.172 | -1.972 | 1.624 | 0.179 | 0.048 |
| trend100 | first_half | 18061 | -0.198 | 1.428 | -3.217 | -2.187 | 1.697 | 0.234 | 0.065 |
| trend100 | second_half | 16386 | -0.034 | 1.226 | -3.099 | -1.600 | 1.514 | 0.118 | 0.030 |
| winning | all | 15471 | -0.294 | 1.317 | -3.561 | -2.232 | 1.377 | 0.218 | 0.067 |
| winning | first_half | 7681 | -0.516 | 1.354 | -3.719 | -2.500 | 1.276 | 0.314 | 0.102 |
| winning | second_half | 7790 | -0.076 | 1.241 | -3.293 | -1.672 | 1.462 | 0.122 | 0.033 |

**share_us (recent track), weekend_holiday breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 39714 | -0.148 | 6.236 | -4.587 | -2.487 | 1.891 | 0.217 | 0.078 |
| long | first_half | 19680 | 0.060 | 8.753 | -4.615 | -2.476 | 2.379 | 0.200 | 0.077 |
| long | second_half | 20034 | -0.352 | 1.321 | -4.532 | -2.491 | 1.432 | 0.233 | 0.079 |
| trend20 | all | 39576 | -0.015 | 6.247 | -3.844 | -2.087 | 2.355 | 0.182 | 0.055 |
| trend20 | first_half | 19611 | 0.058 | 8.767 | -3.849 | -2.135 | 2.754 | 0.181 | 0.057 |
| trend20 | second_half | 19965 | -0.087 | 1.364 | -3.835 | -2.057 | 1.934 | 0.184 | 0.053 |
| trend100 | all | 38660 | 0.005 | 1.588 | -3.958 | -2.098 | 2.305 | 0.183 | 0.056 |
| trend100 | first_half | 18649 | 0.023 | 1.794 | -4.204 | -2.226 | 2.604 | 0.196 | 0.064 |
| trend100 | second_half | 20011 | -0.013 | 1.367 | -3.654 | -1.961 | 2.065 | 0.170 | 0.048 |
| winning | all | 17112 | 0.010 | 1.631 | -3.589 | -2.035 | 2.447 | 0.185 | 0.052 |
| winning | first_half | 8471 | 0.059 | 1.853 | -3.468 | -2.097 | 2.865 | 0.195 | 0.055 |
| winning | second_half | 8641 | -0.037 | 1.377 | -3.744 | -1.978 | 2.108 | 0.176 | 0.049 |

**share_us (recent track), overnight breaks**

| kind | half | n_breaks | mean | sd | p01 | p05 | p95 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|---|---|
| long | all | 148988 | -0.182 | 1.753 | -3.391 | -1.901 | 1.473 | 0.175 | 0.044 |
| long | first_half | 73750 | -0.059 | 2.112 | -3.191 | -1.841 | 1.705 | 0.160 | 0.040 |
| long | second_half | 75238 | -0.302 | 1.297 | -3.636 | -1.969 | 1.209 | 0.190 | 0.048 |
| trend20 | all | 148541 | -0.005 | 1.764 | -2.962 | -1.695 | 1.735 | 0.141 | 0.032 |
| trend20 | first_half | 73518 | 0.041 | 2.115 | -2.848 | -1.706 | 1.852 | 0.140 | 0.032 |
| trend20 | second_half | 75023 | -0.051 | 1.331 | -3.098 | -1.682 | 1.602 | 0.142 | 0.033 |
| trend100 | all | 144721 | -0.054 | 1.776 | -3.219 | -1.768 | 1.655 | 0.151 | 0.036 |
| trend100 | first_half | 69568 | -0.009 | 2.157 | -3.114 | -1.788 | 1.780 | 0.152 | 0.037 |
| trend100 | second_half | 75153 | -0.096 | 1.328 | -3.324 | -1.747 | 1.520 | 0.151 | 0.036 |
| winning | all | 65945 | -0.057 | 2.204 | -3.073 | -1.776 | 1.685 | 0.158 | 0.036 |
| winning | first_half | 32324 | 0.008 | 2.901 | -3.042 | -1.807 | 1.901 | 0.159 | 0.037 |
| winning | second_half | 33621 | -0.119 | 1.195 | -3.139 | -1.736 | 1.483 | 0.156 | 0.035 |

Named instruments, weekend/holiday breaks, all discovery (US500 is absent from parts 1 to 3 and part 4 H1/H4: its exported H1 file holds daily bars and fails D-034 a):

| symbol | kind | n_breaks | mean | p01 | p05 | share_lt_m1 | share_lt_m2 |
|---|---|---|---|---|---|---|---|
| XAUUSD | long | 153 | -0.162 | -3.540 | -1.067 | 0.059 | 0.033 |
| XAUUSD | trend20 | 152 | -0.004 | -2.763 | -0.993 | 0.053 | 0.020 |
| XAUUSD | trend100 | 149 | 0.008 | -2.867 | -0.878 | 0.034 | 0.020 |
| XAUUSD | winning | 66 | -0.029 | -3.728 | -0.927 | 0.045 | 0.030 |
| EURUSD | long | 1051 | -0.067 | -3.466 | -1.522 | 0.104 | 0.026 |
| EURUSD | trend20 | 1048 | 0.122 | -2.931 | -1.290 | 0.070 | 0.021 |
| EURUSD | trend100 | 1048 | 0.096 | -2.931 | -1.399 | 0.077 | 0.024 |
| EURUSD | winning | 509 | 0.129 | -2.812 | -1.224 | 0.067 | 0.026 |
| GER40 | long | 52 | 0.191 | -1.532 | -1.230 | 0.115 | 0.000 |
| GER40 | trend20 | 52 | -0.158 | -4.364 | -1.770 | 0.154 | 0.038 |
| GER40 | trend100 | 48 | 0.124 | -2.219 | -1.596 | 0.125 | 0.021 |
| GER40 | winning | 25 | -0.043 | -2.299 | -1.625 | 0.200 | 0.040 |

Every group, weekend/holiday, kinds long and winning, all discovery: see `tables/p1_gap_by_group.csv` (also daily and overnight breaks, both halves). Figure: `figures/p1_gap_distribution_fx_index.png`.

## 4. Part 2: what avoiding a break costs (run P3-0017)

One extra exit and entry. `full` = spread of the last hour before + spread of the first hour after + one round trip of commission, in R of a 2 A stop (A = ATR(20) at the last bar before the break). `engine` = what the simulator of part 3 charges (mean of a long, which pays the spread on the way in, and a short, which pays it on the way out, + commission). `tick open` = replace the bar's first hour by the first hour of the week that has ticks in the tick table (Monday 00:00 server time for FX): the exported bars' first bar after the weekend is mostly 01:00, so the bars hide the wide first hour that the ticks show. Spread: recent ticks applied to all history; A: from the bars of that time (same limit as A6).

| track | group | n_instruments | n_breaks | full_R_median | full_R_p90 | engine_R_median | good_R_median | tickopen_R_median | tickopen_R_p90 | comm_R_median |
|---|---|---|---|---|---|---|---|---|---|---|
| long | commodity | 7 | 1071 | 0.318 | 1.047 | 0.159 | 0.318 | 0.320 | 1.053 | 0.000 |
| long | crypto | 1 | 107 | 0.327 | 6.695 | 0.164 | 0.327 | 0.327 | 6.695 | 0.000 |
| long | etf_us | 10 | 520 | 0.224 | 1.423 | 0.152 | 0.217 | 0.265 | 1.721 | 0.059 |
| long | fx_cross | 10 | 8705 | 0.053 | 0.160 | 0.035 | 0.052 | 0.407 | 0.804 | 0.018 |
| long | fx_exotic | 31 | 8971 | 0.705 | 3.515 | 0.366 | 0.509 | 1.204 | 3.828 | 0.028 |
| long | fx_major_minor | 18 | 14416 | 0.045 | 0.154 | 0.033 | 0.043 | 0.294 | 0.580 | 0.020 |
| long | index | 12 | 1874 | 0.108 | 0.426 | 0.054 | 0.107 | 0.185 | 0.481 | 0.000 |
| long | share_de | 13 | 624 | 0.301 | 1.075 | 0.202 | 0.301 | 0.309 | 1.066 | 0.086 |
| long | share_uk | 23 | 1128 | 0.611 | 2.908 | 0.354 | 0.611 | 0.612 | 2.862 | 0.104 |
| long | share_us | 29 | 8815 | 0.469 | 1.097 | 0.267 | 0.447 | 0.581 | 1.243 | 0.052 |
| recent | commodity | 12 | 2120 | 0.353 | 0.627 | 0.176 | 0.351 | 0.353 | 0.632 | 0.000 |
| recent | crypto | 4 | 415 | 0.362 | 1.165 | 0.181 | 0.362 | 0.362 | 1.181 | 0.000 |
| recent | etf_us | 40 | 5489 | 0.456 | 2.649 | 0.317 | 0.419 | 0.466 | 2.658 | 0.100 |
| recent | fx_exotic | 1 | 188 | 0.454 | 0.736 | 0.232 | 0.242 | 0.511 | 0.765 | 0.011 |
| recent | index | 5 | 684 | 0.604 | 1.353 | 0.302 | 0.486 | 0.680 | 1.477 | 0.000 |
| recent | share_au | 45 | 4443 | 0.194 | 0.429 | 0.145 | 0.189 | 0.201 | 0.429 | 0.089 |
| recent | share_de | 11 | 1040 | 0.355 | 0.731 | 0.230 | 0.355 | 0.358 | 0.731 | 0.105 |
| recent | share_europe_other | 9 | 1768 | 0.167 | 0.588 | 0.083 | 0.166 | 0.169 | 0.591 | 0.000 |
| recent | share_uk | 81 | 7023 | 0.403 | 0.750 | 0.265 | 0.395 | 0.405 | 0.752 | 0.119 |
| recent | share_us | 404 | 39714 | 0.472 | 1.334 | 0.255 | 0.346 | 0.494 | 1.342 | 0.024 |

Named instruments (weekend/holiday):

| symbol | n_breaks | full_R_median | full_R_p90 | engine_R_median | tickopen_R_median | tickopen_R_p90 | full_A_median |
|---|---|---|---|---|---|---|---|
| XAUUSD | 153 | 0.0582 | 0.0782 | 0.0291 | 0.0582 | 0.0782 | 0.1164 |
| EURUSD | 1051 | 0.0189 | 0.0368 | 0.0175 | 0.1690 | 0.2606 | 0.0378 |
| GER40 | 52 | 0.0149 | 0.0286 | 0.0074 | 0.0514 | 0.0986 | 0.0298 |

Overnight breaks (share groups etc.) are in `tables/p2_cost_by_group.csv` (break_class = overnight).

## 5. Part 3: whole trades, three ways of handling weekends (run P3-0018)

Entries Y1 (close beyond the previous 55-bar high / low), one position at a time, built with HOLD, identical for the three variants. FLAT: closed at the close of the last bar before a break of more than 30 hours. REENTER: reopened at the first bar after the break, new 2 A stop, remaining bars, unless the open is beyond the stop in force. Costs are those of `sim/outcomes.py` (see decisions below).

**HOLD cross-check against the outcome library (CH3), same arrays, every bar and direction:**

| symbol | tf | n_bars | n_compared | max_abs_dr | max_abs_dbars | nan_pattern_equal |
|---|---|---|---|---|---|---|
| EURUSD | H1 | 124024 | 247498 | 0 | 0 | True |
| GBPUSD | H1 | 123939 | 247328 | 0 | 0 | True |
| USDJPY | H1 | 123928 | 247306 | 0 | 0 | True |
| AUDUSD | H1 | 123911 | 247272 | 0 | 0 | True |
| XAUUSD | H4 | 4453 | 8356 | 0 | 0 | True |
| GER40 | H1 | 2177 | 3804 | 0 | 0 | True |

**Y1, per cell and variant**

| tf | track | group | variant | signals | share_met_weekend | mean_r | profit_factor | win_rate | worst_signal | p01_signal | share_legs_worse_m1p2 | legs_per_signal | paired_mean_vs_hold | paired_t_weekly |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | HOLD | 17503 | 0.181 | -0.055 | 0.898 | 0.334 | -6.474 | -1.133 | 0.008 | 1.000 |  |  |
| H1 | long | fx_cross | FLAT | 17503 | 0.181 | -0.033 | 0.934 | 0.362 | -3.618 | -1.082 | 0.005 | 1.000 | 0.022 | 3.719 |
| H1 | long | fx_cross | REENTER | 17503 | 0.181 | -0.067 | 0.877 | 0.332 | -3.889 | -1.355 | 0.005 | 1.178 | -0.012 | -2.959 |
| H1 | long | fx_cross | REENTER_SKIPWIDE | 17503 | 0.181 | -0.060 | 0.889 | 0.335 | -3.889 | -1.339 | 0.005 | 1.165 | -0.005 | -1.171 |
| H1 | long | fx_major_minor | HOLD | 29640 | 0.168 | -0.051 | 0.904 | 0.332 | -12.949 | -1.049 | 0.004 | 1.000 |  |  |
| H1 | long | fx_major_minor | FLAT | 29640 | 0.168 | -0.031 | 0.938 | 0.360 | -2.183 | -1.045 | 0.001 | 1.000 | 0.021 | 4.569 |
| H1 | long | fx_major_minor | REENTER | 29640 | 0.168 | -0.061 | 0.886 | 0.330 | -2.183 | -1.298 | 0.001 | 1.163 | -0.010 | -3.674 |
| H1 | long | fx_major_minor | REENTER_SKIPWIDE | 29640 | 0.168 | -0.051 | 0.904 | 0.336 | -2.183 | -1.229 | 0.001 | 1.137 | 0.000 | 0.106 |
| H1 | long | index | HOLD | 2201 | 0.181 | 0.051 | 1.095 | 0.333 | -6.498 | -1.078 | 0.008 | 1.000 |  |  |
| H1 | long | index | FLAT | 2201 | 0.181 | 0.024 | 1.048 | 0.358 | -6.498 | -1.000 | 0.004 | 1.000 | -0.027 | -1.343 |
| H1 | long | index | REENTER | 2201 | 0.181 | 0.027 | 1.049 | 0.333 | -6.498 | -1.255 | 0.003 | 1.172 | -0.025 | -1.820 |
| H1 | long | index | REENTER_SKIPWIDE | 2201 | 0.181 | 0.029 | 1.054 | 0.335 | -6.498 | -1.186 | 0.004 | 1.149 | -0.022 | -1.587 |
| H4 | long | etf_us | HOLD | 9 | 0.667 | -0.266 | 0.550 | 0.333 | -1.068 | -1.068 | 0.000 | 1.000 |  |  |
| H4 | long | etf_us | FLAT | 9 | 0.667 | -0.274 | 0.369 | 0.333 | -1.068 | -1.068 | 0.000 | 1.000 | -0.008 | -0.021 |
| H4 | long | etf_us | REENTER | 9 | 0.667 | -0.782 | 0.174 | 0.111 | -1.451 | -1.441 | 0.000 | 2.778 | -0.516 | -2.729 |
| H4 | long | etf_us | REENTER_SKIPWIDE | 9 | 0.667 | -0.782 | 0.174 | 0.111 | -1.451 | -1.441 | 0.000 | 2.778 | -0.516 | -2.729 |
| H4 | long | fx_cross | HOLD | 4780 | 0.533 | -0.053 | 0.899 | 0.331 | -3.594 | -1.021 | 0.001 | 1.000 |  |  |
| H4 | long | fx_cross | FLAT | 4780 | 0.533 | 0.002 | 1.005 | 0.428 | -1.113 | -1.020 | 0.000 | 1.000 | 0.055 | 3.094 |
| H4 | long | fx_cross | REENTER | 4780 | 0.533 | -0.072 | 0.870 | 0.333 | -1.903 | -1.513 | 0.000 | 1.681 | -0.018 | -1.842 |
| H4 | long | fx_cross | REENTER_SKIPWIDE | 4780 | 0.533 | -0.072 | 0.870 | 0.333 | -1.903 | -1.513 | 0.000 | 1.681 | -0.018 | -1.842 |
| H4 | long | fx_major_minor | HOLD | 7984 | 0.543 | -0.024 | 0.955 | 0.339 | -2.783 | -1.022 | 0.002 | 1.000 |  |  |
| H4 | long | fx_major_minor | FLAT | 7984 | 0.543 | 0.008 | 1.022 | 0.439 | -1.392 | -1.020 | 0.000 | 1.000 | 0.032 | 1.999 |
| H4 | long | fx_major_minor | REENTER | 7984 | 0.543 | -0.044 | 0.917 | 0.342 | -2.534 | -1.546 | 0.000 | 1.683 | -0.021 | -2.499 |
| H4 | long | fx_major_minor | REENTER_SKIPWIDE | 7984 | 0.543 | -0.044 | 0.917 | 0.342 | -2.534 | -1.546 | 0.000 | 1.683 | -0.021 | -2.499 |
| H4 | long | index | HOLD | 650 | 0.546 | 0.094 | 1.178 | 0.362 | -2.080 | -1.059 | 0.003 | 1.000 |  |  |
| H4 | long | index | FLAT | 650 | 0.546 | 0.050 | 1.127 | 0.457 | -1.115 | -1.000 | 0.000 | 1.000 | -0.044 | -0.620 |
| H4 | long | index | REENTER | 650 | 0.546 | 0.099 | 1.188 | 0.358 | -2.700 | -1.600 | 0.000 | 1.717 | 0.005 | 0.144 |
| H4 | long | index | REENTER_SKIPWIDE | 650 | 0.546 | 0.099 | 1.188 | 0.358 | -2.700 | -1.600 | 0.000 | 1.717 | 0.005 | 0.144 |
| H4 | recent | commodity | HOLD | 419 | 0.487 | 0.058 | 1.112 | 0.344 | -1.576 | -1.000 | 0.002 | 1.000 |  |  |
| H4 | recent | commodity | FLAT | 419 | 0.487 | 0.030 | 1.073 | 0.418 | -1.046 | -1.000 | 0.000 | 1.000 | -0.028 | -0.535 |
| H4 | recent | commodity | REENTER | 419 | 0.487 | -0.012 | 0.977 | 0.346 | -1.972 | -1.483 | 0.000 | 1.592 | -0.070 | -2.232 |
| H4 | recent | commodity | REENTER_SKIPWIDE | 419 | 0.487 | -0.012 | 0.977 | 0.346 | -1.972 | -1.483 | 0.000 | 1.592 | -0.070 | -2.232 |
| H4 | recent | etf_us | HOLD | 295 | 0.685 | -0.117 | 0.807 | 0.285 | -6.500 | -1.893 | 0.041 | 1.000 |  |  |
| H4 | recent | etf_us | FLAT | 295 | 0.685 | -0.054 | 0.851 | 0.492 | -6.500 | -1.744 | 0.017 | 1.000 | 0.063 | 0.612 |
| H4 | recent | etf_us | REENTER | 295 | 0.685 | -0.280 | 0.538 | 0.285 | -6.500 | -1.909 | 0.016 | 2.186 | -0.163 | -1.838 |
| H4 | recent | etf_us | REENTER_SKIPWIDE | 295 | 0.685 | -0.280 | 0.538 | 0.285 | -6.500 | -1.909 | 0.016 | 2.186 | -0.163 | -1.838 |
| H4 | recent | share_au | HOLD | 152 | 0.691 | -0.317 | 0.541 | 0.250 | -2.331 | -1.697 | 0.053 | 1.000 |  |  |
| H4 | recent | share_au | FLAT | 152 | 0.691 | -0.185 | 0.534 | 0.375 | -1.543 | -1.386 | 0.020 | 1.000 | 0.132 | 1.775 |
| H4 | recent | share_au | REENTER | 152 | 0.691 | -0.346 | 0.536 | 0.263 | -2.329 | -1.900 | 0.026 | 2.513 | -0.029 | -0.463 |
| H4 | recent | share_au | REENTER_SKIPWIDE | 152 | 0.691 | -0.346 | 0.536 | 0.263 | -2.329 | -1.900 | 0.026 | 2.513 | -0.029 | -0.463 |
| H4 | recent | share_europe_other | HOLD | 312 | 0.683 | 0.043 | 1.079 | 0.343 | -2.585 | -1.354 | 0.022 | 1.000 |  |  |
| H4 | recent | share_europe_other | FLAT | 312 | 0.683 | -0.019 | 0.946 | 0.410 | -2.585 | -1.120 | 0.010 | 1.000 | -0.061 | -0.636 |
| H4 | recent | share_europe_other | REENTER | 312 | 0.683 | -0.027 | 0.951 | 0.337 | -2.585 | -2.084 | 0.010 | 2.292 | -0.070 | -0.925 |
| H4 | recent | share_europe_other | REENTER_SKIPWIDE | 312 | 0.683 | -0.027 | 0.951 | 0.337 | -2.585 | -2.084 | 0.010 | 2.292 | -0.070 | -0.925 |
| H4 | recent | share_us | HOLD | 2300 | 0.707 | -0.031 | 0.945 | 0.341 | -4.764 | -1.543 | 0.030 | 1.000 |  |  |
| H4 | recent | share_us | FLAT | 2300 | 0.707 | -0.040 | 0.884 | 0.442 | -4.764 | -1.265 | 0.012 | 1.000 | -0.009 | -0.198 |
| H4 | recent | share_us | REENTER | 2300 | 0.707 | -0.181 | 0.708 | 0.311 | -4.764 | -1.988 | 0.015 | 2.432 | -0.150 | -6.058 |
| H4 | recent | share_us | REENTER_SKIPWIDE | 2300 | 0.707 | -0.181 | 0.708 | 0.311 | -4.764 | -1.988 | 0.015 | 2.432 | -0.150 | -6.058 |

**Random entries (100 sets, seed 20261204, same count and long/short mix per instrument as Y1): mean over sets, 5th-95th percentile band, and where Y1 sits**

| tf | track | group | variant | mean_r | mean_r_p05 | mean_r_p95 | y1_mean_r | y1_percentile_among_sets | share_legs_worse_m1p2 | worst_signal_mean | paired_mean_vs_hold | paired_t_weekly | paired_t_p05 | paired_t_p95 | y1_paired_mean_percentile_among_sets |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | long | fx_cross | HOLD | -0.078 | -0.095 | -0.056 | -0.055 | 97 | 0.008 | -18.612 |  |  |  |  |  |
| H1 | long | fx_cross | FLAT | -0.060 | -0.074 | -0.042 | -0.033 | 100 | 0.005 | -4.336 | 0.018 | 3.526 | 1.672 | 5.186 | 83.000 |
| H1 | long | fx_cross | REENTER | -0.084 | -0.101 | -0.066 | -0.067 | 91 | 0.005 | -4.503 | -0.006 | -1.924 | -3.131 | -0.453 | 4.000 |
| H1 | long | fx_cross | REENTER_SKIPWIDE | -0.078 | -0.094 | -0.059 | -0.060 | 93 | 0.005 | -4.503 | 0.000 | -0.039 | -1.284 | 1.339 | 8.000 |
| H1 | long | fx_major_minor | HOLD | -0.056 | -0.069 | -0.045 | -0.051 | 72 | 0.003 | -10.056 |  |  |  |  |  |
| H1 | long | fx_major_minor | FLAT | -0.043 | -0.055 | -0.033 | -0.031 | 97 | 0.001 | -3.386 | 0.013 | 3.433 | 2.056 | 5.020 | 100.000 |
| H1 | long | fx_major_minor | REENTER | -0.065 | -0.078 | -0.054 | -0.061 | 68 | 0.001 | -4.268 | -0.009 | -3.581 | -4.934 | -2.212 | 28.000 |
| H1 | long | fx_major_minor | REENTER_SKIPWIDE | -0.057 | -0.070 | -0.046 | -0.051 | 78 | 0.001 | -4.268 | -0.001 | -0.470 | -1.585 | 0.785 | 79.000 |
| H1 | long | index | HOLD | -0.010 | -0.056 | 0.034 | 0.051 | 100 | 0.011 | -4.618 |  |  |  |  |  |
| H1 | long | index | FLAT | -0.021 | -0.062 | 0.020 | 0.024 | 97 | 0.005 | -4.072 | -0.011 | -0.618 | -1.767 | 0.737 | 13.000 |
| H1 | long | index | REENTER | -0.023 | -0.070 | 0.020 | 0.027 | 99 | 0.005 | -4.542 | -0.014 | -1.224 | -2.468 | 0.173 | 9.000 |
| H1 | long | index | REENTER_SKIPWIDE | -0.019 | -0.067 | 0.026 | 0.029 | 96 | 0.005 | -4.518 | -0.009 | -0.749 | -1.950 | 0.806 | 8.000 |
| H4 | long | etf_us | HOLD | 0.098 | -0.462 | 0.725 | -0.266 | 20 | 0.017 | -1.116 |  |  |  |  |  |
| H4 | long | etf_us | FLAT | -0.058 | -0.372 | 0.336 | -0.274 | 19 | 0.002 | -0.895 | -0.157 | -0.238 | -1.584 | 1.520 | 67.000 |
| H4 | long | etf_us | REENTER | -0.249 | -0.735 | 0.250 | -0.782 | 4 | 0.003 | -1.661 | -0.348 | -1.091 | -2.396 | 0.363 | 30.000 |
| H4 | long | etf_us | REENTER_SKIPWIDE | -0.249 | -0.735 | 0.250 | -0.782 | 4 | 0.003 | -1.661 | -0.348 | -1.091 | -2.396 | 0.363 | 30.000 |
| H4 | long | fx_cross | HOLD | -0.032 | -0.080 | 0.011 | -0.053 | 22 | 0.002 | -39.349 |  |  |  |  |  |
| H4 | long | fx_cross | FLAT | -0.011 | -0.039 | 0.016 | 0.002 | 81 | 0.000 | -1.258 | 0.021 | 0.902 | -0.615 | 2.293 | 89.000 |
| H4 | long | fx_cross | REENTER | -0.044 | -0.078 | -0.016 | -0.072 | 12 | 0.000 | -2.379 | -0.012 | -0.722 | -2.102 | 0.921 | 45.000 |
| H4 | long | fx_cross | REENTER_SKIPWIDE | -0.044 | -0.078 | -0.016 | -0.072 | 12 | 0.000 | -2.379 | -0.012 | -0.722 | -2.102 | 0.921 | 45.000 |
| H4 | long | fx_major_minor | HOLD | -0.029 | -0.047 | -0.008 | -0.024 | 68 | 0.002 | -5.072 |  |  |  |  |  |
| H4 | long | fx_major_minor | FLAT | -0.009 | -0.025 | 0.008 | 0.008 | 95 | 0.000 | -1.489 | 0.020 | 1.680 | 0.102 | 3.464 | 89.000 |
| H4 | long | fx_major_minor | REENTER | -0.038 | -0.057 | -0.018 | -0.044 | 33 | 0.000 | -3.083 | -0.009 | -1.224 | -2.630 | 0.181 | 2.000 |
| H4 | long | fx_major_minor | REENTER_SKIPWIDE | -0.038 | -0.057 | -0.018 | -0.044 | 33 | 0.000 | -3.083 | -0.009 | -1.224 | -2.630 | 0.181 | 2.000 |
| H4 | long | index | HOLD | 0.026 | -0.058 | 0.111 | 0.094 | 91 | 0.006 | -2.814 |  |  |  |  |  |
| H4 | long | index | FLAT | -0.018 | -0.080 | 0.046 | 0.050 | 96 | 0.002 | -2.537 | -0.044 | -0.850 | -1.820 | 0.164 | 50.000 |
| H4 | long | index | REENTER | -0.000 | -0.080 | 0.094 | 0.099 | 95 | 0.002 | -3.280 | -0.026 | -0.868 | -2.303 | 0.638 | 85.000 |
| H4 | long | index | REENTER_SKIPWIDE | -0.000 | -0.080 | 0.094 | 0.099 | 95 | 0.002 | -3.280 | -0.026 | -0.868 | -2.303 | 0.638 | 85.000 |
| H4 | recent | commodity | HOLD | 0.002 | -0.103 | 0.094 | 0.058 | 82 | 0.005 | -2.342 |  |  |  |  |  |
| H4 | recent | commodity | FLAT | -0.030 | -0.121 | 0.052 | 0.030 | 90 | 0.000 | -1.108 | -0.032 | -0.593 | -2.018 | 0.898 | 52.000 |
| H4 | recent | commodity | REENTER | -0.034 | -0.111 | 0.052 | -0.012 | 62 | 0.001 | -1.930 | -0.035 | -1.173 | -2.745 | 0.668 | 11.000 |
| H4 | recent | commodity | REENTER_SKIPWIDE | -0.034 | -0.111 | 0.052 | -0.012 | 62 | 0.001 | -1.930 | -0.035 | -1.173 | -2.745 | 0.668 | 11.000 |
| H4 | recent | etf_us | HOLD | -0.002 | -0.142 | 0.128 | -0.117 | 9 | 0.042 | -3.176 |  |  |  |  |  |
| H4 | recent | etf_us | FLAT | -0.044 | -0.129 | 0.026 | -0.054 | 41 | 0.011 | -2.612 | -0.042 | -0.492 | -1.636 | 1.043 | 90.000 |
| H4 | recent | etf_us | REENTER | -0.131 | -0.223 | -0.047 | -0.280 | 1 | 0.017 | -2.870 | -0.129 | -2.376 | -3.571 | -0.953 | 27.000 |
| H4 | recent | etf_us | REENTER_SKIPWIDE | -0.131 | -0.223 | -0.047 | -0.280 | 1 | 0.017 | -2.870 | -0.129 | -2.376 | -3.571 | -0.953 | 27.000 |
| H4 | recent | share_au | HOLD | -0.050 | -0.222 | 0.148 | -0.317 | 1 | 0.048 | -2.619 |  |  |  |  |  |
| H4 | recent | share_au | FLAT | -0.074 | -0.172 | 0.044 | -0.185 | 3 | 0.018 | -1.779 | -0.024 | -0.180 | -1.442 | 1.283 | 96.000 |
| H4 | recent | share_au | REENTER | -0.115 | -0.267 | 0.117 | -0.346 | 2 | 0.022 | -2.413 | -0.066 | -0.858 | -2.170 | 0.761 | 72.000 |
| H4 | recent | share_au | REENTER_SKIPWIDE | -0.115 | -0.267 | 0.117 | -0.346 | 2 | 0.022 | -2.413 | -0.066 | -0.858 | -2.170 | 0.761 | 72.000 |
| H4 | recent | share_europe_other | HOLD | 0.044 | -0.094 | 0.176 | 0.043 | 50 | 0.020 | -3.287 |  |  |  |  |  |
| H4 | recent | share_europe_other | FLAT | -0.005 | -0.074 | 0.084 | -0.019 | 42 | 0.007 | -2.221 | -0.049 | -0.594 | -1.750 | 0.753 | 37.000 |
| H4 | recent | share_europe_other | REENTER | -0.040 | -0.165 | 0.080 | -0.027 | 54 | 0.008 | -2.947 | -0.084 | -1.420 | -2.638 | -0.163 | 60.000 |
| H4 | recent | share_europe_other | REENTER_SKIPWIDE | -0.040 | -0.165 | 0.080 | -0.027 | 54 | 0.008 | -2.947 | -0.084 | -1.420 | -2.638 | -0.163 | 60.000 |
| H4 | recent | share_us | HOLD | 0.010 | -0.043 | 0.059 | -0.031 | 12 | 0.035 | -11.223 |  |  |  |  |  |
| H4 | recent | share_us | FLAT | -0.051 | -0.077 | -0.023 | -0.040 | 77 | 0.015 | -4.645 | -0.061 | -1.681 | -2.626 | -0.535 | 96.000 |
| H4 | recent | share_us | REENTER | -0.131 | -0.192 | -0.090 | -0.181 | 7 | 0.017 | -11.246 | -0.141 | -5.369 | -6.673 | -4.037 | 29.000 |
| H4 | recent | share_us | REENTER_SKIPWIDE | -0.131 | -0.192 | -0.090 | -0.181 | 7 | 0.017 | -11.246 | -0.141 | -5.369 | -6.673 | -4.037 | 29.000 |

Figure: `figures/p3_variants_by_cell.png`. Registry rows (3 per cell, family `weekend_structure`): `reports/registry_weekend.csv`. Re-entry diagnostics per instrument: `tables/p3_instruments.csv`.

On H4, REENTER and REENTER_SKIPWIDE are identical by construction (every H4 entry is charged the first good hour's spread).

## 6. Part 4: spread as a share of risk (run P3-0019)

Cost in R of entering = spread / (2 A) at the 25/50/75/90/99th percentile of the tick spread of that weekday and hour. Spread from the last 40 days of ticks (10 for shares); A = median ATR(20) of the last 250 discovery bars on that timeframe (so the spread is recent and A is from the end of discovery: 2018 on the long track, 2021 on the recent track; same limit as A6). Group value = median over the group's instruments at each hour of the week.

| track | group | tf | n_instruments | hourly_median_of_cost_R_p50 | hourly_median_of_cost_R_p90 | worst_hour_cost_R_p50 | worst_hour_cost_R_p90 | worst_hour_cost_R_p99 | share_hours_p50_gt_0.1R |
|---|---|---|---|---|---|---|---|---|---|
| long | commodity | H1 | 7 | 0.111 | 0.116 | 0.222 | 0.245 | 0.296 | 1.000 |
| long | commodity | H4 | 7 | 0.063 | 0.066 | 0.125 | 0.139 | 0.167 | 0.391 |
| long | commodity | D1 | 10 | 0.029 | 0.029 | 0.037 | 0.044 | 0.087 | 0.000 |
| long | crypto | H1 | 1 | 0.157 | 0.157 | 0.157 | 0.244 | 0.511 | 1.000 |
| long | crypto | H4 | 1 | 0.062 | 0.062 | 0.062 | 0.096 | 0.202 | 0.000 |
| long | crypto | D1 | 6 | 0.092 | 0.092 | 0.092 | 0.095 | 0.095 | 0.000 |
| long | etf_us | H1 | 10 | 0.072 | 0.093 | 0.673 | 0.676 | 0.830 | 0.231 |
| long | etf_us | H4 | 10 | 0.049 | 0.063 | 0.445 | 0.462 | 0.533 | 0.154 |
| long | etf_us | D1 | 11 | 0.047 | 0.054 | 0.299 | 0.299 | 0.442 | 0.038 |
| long | fx_cross | H1 | 10 | 0.021 | 0.027 | 0.480 | 0.629 | 0.748 | 0.042 |
| long | fx_cross | H4 | 10 | 0.011 | 0.014 | 0.274 | 0.349 | 0.392 | 0.042 |
| long | fx_cross | D1 | 10 | 0.004 | 0.006 | 0.100 | 0.127 | 0.163 | 0.000 |
| long | fx_exotic | H1 | 31 | 0.188 | 0.201 | 1.084 | 1.261 | 1.306 | 1.000 |
| long | fx_exotic | H4 | 31 | 0.113 | 0.118 | 0.584 | 0.628 | 0.634 | 1.000 |
| long | fx_exotic | D1 | 31 | 0.041 | 0.044 | 0.212 | 0.240 | 0.250 | 0.042 |
| long | fx_major_minor | H1 | 18 | 0.018 | 0.022 | 0.446 | 0.552 | 0.623 | 0.042 |
| long | fx_major_minor | H4 | 18 | 0.009 | 0.011 | 0.223 | 0.300 | 0.318 | 0.042 |
| long | fx_major_minor | D1 | 18 | 0.004 | 0.005 | 0.095 | 0.125 | 0.138 | 0.000 |
| long | index | H1 | 12 | 0.026 | 0.031 | 0.060 | 0.140 | 0.178 | 0.000 |
| long | index | H4 | 12 | 0.015 | 0.017 | 0.031 | 0.080 | 0.102 | 0.000 |
| long | index | D1 | 14 | 0.009 | 0.010 | 0.018 | 0.048 | 0.062 | 0.000 |
| long | share_de | H1 | 13 | 0.102 | 0.164 | 0.216 | 0.415 | 0.577 | 0.578 |
| long | share_de | H4 | 13 | 0.058 | 0.097 | 0.126 | 0.223 | 0.312 | 0.111 |
| long | share_de | D1 | 13 | 0.048 | 0.066 | 0.073 | 0.134 | 0.188 | 0.000 |
| long | share_uk | H1 | 23 | 0.252 | 0.357 | 0.378 | 0.607 | 0.646 | 1.000 |
| long | share_uk | H4 | 23 | 0.142 | 0.193 | 0.209 | 0.357 | 0.416 | 0.978 |
| long | share_uk | D1 | 24 | 0.085 | 0.117 | 0.149 | 0.223 | 0.258 | 0.133 |
| long | share_us | H1 | 29 | 0.091 | 0.160 | 0.774 | 0.854 | 1.042 | 0.346 |
| long | share_us | H4 | 29 | 0.070 | 0.118 | 0.516 | 0.740 | 0.791 | 0.192 |
| long | share_us | D1 | 30 | 0.046 | 0.076 | 0.358 | 0.456 | 0.499 | 0.038 |
| recent | commodity | H1 | 12 | 0.128 | 0.131 | 0.162 | 0.212 | 0.338 | 0.913 |
| recent | commodity | H4 | 12 | 0.058 | 0.061 | 0.069 | 0.085 | 0.174 | 0.000 |
| recent | commodity | D1 | 12 | 0.025 | 0.026 | 0.031 | 0.037 | 0.086 | 0.000 |
| recent | crypto | H1 | 4 | 0.080 | 0.081 | 0.081 | 0.086 | 0.307 | 0.000 |
| recent | crypto | H4 | 4 | 0.023 | 0.024 | 0.024 | 0.025 | 0.090 | 0.000 |
| recent | crypto | D1 | 6 | 0.008 | 0.008 | 0.008 | 0.009 | 0.030 | 0.000 |
| recent | etf_us | H1 | 40 | 0.067 | 0.129 | 0.703 | 0.706 | 0.920 | 0.192 |
| recent | etf_us | H4 | 40 | 0.038 | 0.061 | 0.371 | 0.379 | 0.454 | 0.038 |
| recent | etf_us | D1 | 39 | 0.024 | 0.039 | 0.224 | 0.235 | 0.292 | 0.038 |
| recent | fx_exotic | H1 | 1 | 0.136 | 0.147 | 0.530 | 0.530 | 0.530 | 1.000 |
| recent | fx_exotic | H4 | 1 | 0.055 | 0.059 | 0.214 | 0.214 | 0.214 | 0.042 |
| recent | fx_exotic | D1 | 1 | 0.023 | 0.025 | 0.090 | 0.090 | 0.090 | 0.000 |
| recent | index | H1 | 5 | 0.517 | 0.517 | 0.527 | 0.594 | 0.650 | 1.000 |
| recent | index | H4 | 5 | 0.205 | 0.205 | 0.205 | 0.230 | 0.283 | 1.000 |
| recent | index | D1 | 5 | 0.085 | 0.085 | 0.085 | 0.085 | 0.131 | 0.000 |
| recent | share_au | H1 | 45 | 0.046 | 0.080 | 0.081 | 0.131 | 0.200 | 0.000 |
| recent | share_au | H4 | 45 | 0.027 | 0.047 | 0.047 | 0.075 | 0.114 | 0.000 |
| recent | share_au | D1 | 45 | 0.016 | 0.026 | 0.028 | 0.046 | 0.067 | 0.000 |
| recent | share_de | H1 | 11 | 0.102 | 0.150 | 0.176 | 0.270 | 0.393 | 0.511 |
| recent | share_de | H4 | 11 | 0.049 | 0.080 | 0.088 | 0.144 | 0.192 | 0.000 |
| recent | share_de | D1 | 11 | 0.030 | 0.048 | 0.054 | 0.085 | 0.112 | 0.000 |
| recent | share_europe_other | H1 | 9 | 0.053 | 0.122 | 0.139 | 0.161 | 0.214 | 0.067 |
| recent | share_europe_other | H4 | 9 | 0.027 | 0.064 | 0.073 | 0.080 | 0.107 | 0.000 |
| recent | share_europe_other | D1 | 9 | 0.017 | 0.034 | 0.039 | 0.067 | 0.067 | 0.000 |
| recent | share_uk | H1 | 81 | 0.113 | 0.183 | 0.180 | 0.220 | 0.225 | 0.756 |
| recent | share_uk | H4 | 81 | 0.065 | 0.104 | 0.096 | 0.123 | 0.130 | 0.000 |
| recent | share_uk | D1 | 81 | 0.038 | 0.059 | 0.055 | 0.072 | 0.077 | 0.000 |
| recent | share_us | H1 | 404 | 0.103 | 0.192 | 0.686 | 0.767 | 0.858 | 0.500 |
| recent | share_us | H4 | 404 | 0.064 | 0.116 | 0.408 | 0.463 | 0.511 | 0.231 |
| recent | share_us | D1 | 403 | 0.041 | 0.077 | 0.271 | 0.281 | 0.336 | 0.192 |

Named instruments (typical hour = median over the 168 hours; worst hour = maximum over the week):

| symbol | tf | typical cost_R_p25 | typical cost_R_p50 | typical cost_R_p75 | typical cost_R_p90 | typical cost_R_p99 | worst-hour p50 | worst-hour p90 | worst-hour p99 |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | D1 | 0.0000 | 0.0000 | 0.0006 | 0.0006 | 0.0012 | 0.0401 | 0.0644 | 0.0796 |
| EURUSD | H1 | 0.0000 | 0.0000 | 0.0033 | 0.0033 | 0.0067 | 0.2200 | 0.3534 | 0.4367 |
| EURUSD | H4 | 0.0000 | 0.0000 | 0.0017 | 0.0017 | 0.0033 | 0.1103 | 0.1772 | 0.2190 |
| GER40 | D1 | 0.0025 | 0.0025 | 0.0025 | 0.0028 | 0.0036 | 0.0166 | 0.0166 | 0.0166 |
| GER40 | H1 | 0.0090 | 0.0090 | 0.0090 | 0.0100 | 0.0130 | 0.0599 | 0.0599 | 0.0599 |
| GER40 | H4 | 0.0046 | 0.0046 | 0.0046 | 0.0051 | 0.0066 | 0.0306 | 0.0306 | 0.0306 |
| US500 | D1 | 0.0058 | 0.0058 | 0.0058 | 0.0058 | 0.0058 | 0.0058 | 0.0058 | 0.0174 |
| US500 | H1 |  |  |  |  |  |  |  |  |
| US500 | H4 |  |  |  |  |  |  |  |  |
| XAUUSD | D1 | 0.0037 | 0.0046 | 0.0050 | 0.0054 | 0.0062 | 0.0071 | 0.0071 | 0.0112 |
| XAUUSD | H1 | 0.0198 | 0.0242 | 0.0264 | 0.0286 | 0.0330 | 0.0374 | 0.0374 | 0.0593 |
| XAUUSD | H4 | 0.0108 | 0.0132 | 0.0144 | 0.0156 | 0.0179 | 0.0203 | 0.0203 | 0.0323 |

A (price units) used: XAUUSD H1 2.275; XAUUSD H4 4.1784; XAUUSD D1 12.05; EURUSD H1 0.0014999; EURUSD H4 0.0029914; EURUSD D1 0.0082305; GER40 H1 50.065; GER40 H4 97.963; GER40 D1 181.17; US500 H1 nan; US500 H4 nan; US500 D1 34.45. Figure: `figures/p4_eurusd_cost_in_R_by_hour.png`. Full hour-by-hour tables: `tables/p4_group_by_hour.csv`, `tables/p4_named_by_hour.csv`.

## 7. What is NOT shown

- Bars cannot show the spread during the first minutes after the open. Part 2 uses hourly median spreads (and, as a sensitivity, the tick table's first hour of the week); the real cost of reopening at the very first quote can be larger, and the exported bars' first bar after the weekend is mostly 01:00 server time, not 00:00.
- Reference entries (Y1, random) are not a strategy. A rule that already avoids weekend holding, or enters with the trend, can behave differently from a 55-bar breakout entered at any time.
- One position at a time per instrument: no portfolio effect, no simultaneous weekend gap across correlated positions.
- No swap or financing is charged (the outcome library charges none); holding over the weekend carries a (usually tripled) swap on most instruments, so the 'hold' side is flattered against reality.
- Spreads come from the last 40 days of ticks (10 for shares) and are applied to the whole history; A is from the history. The split in R is therefore mixed-era. Commission is the published figure (NaN = 0, listed per instrument in `p3_instruments.csv`).
- Stop fills use the bar's open when jumped, nothing worse: gaps are not extended by slippage or by a stop-out (no margin model). Gaps in the exported bars are what the bars show; a few extreme gaps are very likely data artefacts or one-off events (see data notes) and were not removed.
- Part 3 handles weekend / holiday breaks (> 30 h) only; overnight breaks of shares are in parts 1 and 2 but not simulated in part 3. No split into halves of discovery for part 3.
- Discovery only: nothing here is confirmation. The Y1 rows count toward N (36 rows, family `weekend_structure`).

## 8. Data notes

- Part 1 `sd` is dominated by a few extreme gaps in some groups: largest standard deviations among instruments (long-position weekend gaps, in A): BTCUSD 219.2; ACB.US 128.1; EURCHF 19.4; GAW.GB 17.9. EURCHF includes the January 2015 franc event. Percentiles and shares are not affected by single events.

- The cell list after D-034: H1: fx_cross, fx_major_minor, index (long track; US500 left out); H4: etf_us, fx_cross, fx_major_minor, index (long track), commodity, etf_us, share_au, share_europe_other, share_us (recent track). H4 commodity and crypto on the long track and crypto on the recent track fell below 5 usable instruments and are dropped (`p3_cells_dropped_below_5.csv`).

## 9. Decisions the brief did not fix

1. D-034 (history start by hourly share, D1 flat bars) and the `-24` rule were implemented as sent by the lead, in `wk_common.py`, not in the engine.
2. Exits use the same per-bar spread array as entries (D-031 effective spread: on H1 the bar's own hour, on H4 the first good hour at or after the bar's open); a long exits at bid, a short at ask = bid + that spread, exactly as `outcomes.py`. No stress slippage, no swap.
3. REENTER (registered) re-enters at the open of the first bar after the break whatever the spread of that hour and charges that bar's effective spread. A second, pre-declared sensitivity reading, REENTER_SKIPWIDE, applies the D-031 H1 rule literally (re-entry not taken when the hour fails the 2x test). I added it after a smoke check on EURUSD H1 showed that the literal reading re-entered only 1 of 389 positions (so it would have been nearly identical to FLAT); I had not seen any cell result. It is reported, not registered, and identical to REENTER on H4.
4. The re-entry skip test (`open beyond the old stop`) uses the stop in force after the update at the last close before the break (initial or trailed), compared on the bid / ask side that triggers the stop.
5. The new leg's A is ATR(20) at the last bar before the break; its chandelier is fresh (highest high since the new entry); bar limit = 256 minus bars used by earlier legs (entry bar and forced-exit bar both count); commission is charged again per leg on that leg's own risk.
6. A weekend break is any step of more than 30 hours between consecutive bar open times, on H1 and on H4 (so holidays count). 'Met a weekend' = the FLAT variant closed the first leg by the weekend rule (a stop or time exit on the very last bar before the break is not 'met').
7. Paired t: weekly sums of the per-signal difference by Monday-based week of the entry bar (equals ISO week), pooled over the instruments of the cell, weeks with at least one signal, t = mean / (sd(ddof 1) / sqrt(weeks)).
8. Random sets: 100 per instrument, seed 20261204 combined with a CRC32 of symbol and timeframe, eligibility and one-at-a-time walk copied from `screen._random_trades` (K doubling), using my HOLD bars; exactly the Y1 long and short counts of that instrument. Sets are pooled over the instruments of a cell by set index; reported: mean of the 100 set means, 5th-95th percentile, and the percentile of Y1 among them. 1st percentiles are reported for Y1 only. Instruments with no Y1 trade contribute nothing.

9. The Y1 mask is `y_yardsticks.masks(...)['Y1']` (imported, not modified); the entry list is `screen.trades_from_mask` applied to my HOLD arrays, after the D-031 skip of H1 entries in failing hours.
10. Part 1 pools breaks over all instruments of a (track, group) (not instrument-weighted); 20- and 100-bar trends count bars, not time; a zero trend gives no position; 'winning' = direction x (close - close 32 bars earlier) / A >= 2 with the 100-bar direction. Halves = first / second half of each instrument's own history in time.
11. Part 2 counts one commission round trip per extra exit+entry. `full` adds both spreads; `engine` is the mean of the two directions' actual charge. The reopening spread uses the bar's own hour (empty tick buckets take the instrument's overall median, as `costs.SpreadTable` does); `tick open` is an extra sensitivity.
12. Part 4: percentiles come straight from the table (hours without ticks stay empty); the group value is the median over instruments; the number of instruments differs by timeframe where D-034 leaves out an H1 or D1 series. A for H4 = median ATR(20) over the last 250 H4 bars (resampled from H1).
13. Share of legs worse than -1.2 R is counted per leg including costs, as in the brief; because costs are inside R it is larger than the share of jumped stops. The share of legs whose stop was filled at a gap open is in `p3_cells_y1.csv` (`share_legs_stop_gapped`).
14. Registry: 36 rows in `reports/registry_weekend.csv` (variant ids like `Y1-CH3-HOLD-H1-long:fx_cross`; n_trades = signals; win rate and profit factor per signal; equity columns empty). `registry.csv` was not touched. Run P3-0018.
15. An earlier complete run of the same four parts under the same D-034 rules (P3-0012 to P3-0015) was superseded because the table of dropped cells carried the footer date range 'pending'; no result differed and none was used. Its output files were overwritten; its run folders remain in `runs/`.
16. Part 3 cells with very few signals (H4 long etf_us, 9 signals) were kept because the cell passed the 5-instrument rule.
17. Engine: no bug found; my HOLD equals `outcomes` CH3 exactly (differences 0.0) on every bar and direction of six instrument series (table above).
