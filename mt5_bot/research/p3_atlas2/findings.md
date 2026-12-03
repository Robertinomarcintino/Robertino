# Phase 3 market atlas, batch 2: A8 gaps over breaks and A5 cross-market (findings)

DISCOVERY data only (long track to 2018-12-31, recent track to 2021-12-31, enforced per instrument by `dataloader.load_bars(..., period="discovery")`). Cost model `cm-mt5-0.1`. Data hash (first 16 hex of the manifest SHA-256) `8c1cdac9326c644a`. Descriptive only: no trading rule, nothing registered, nothing counts toward N. Every number below is read from `tables/*.csv`, which carry the run ID and data hash in their first line; figures carry the same footer. Code: `a8_gaps.py`, `a5_crossmarket.py`, `run_batch2.py` (one command, 11.6 s wall time), tests in `research/tests/test_p3_atlas2.py`.

| study | run ID | wall s | what |
|---|---|---|---|
| A8 | P3-0010 | 3.6 | gaps over daily breaks, overnight and weekend / holiday breaks, H1 |
| A5 | P3-0011 | 7.9 | lead-lag on H1, relative-strength persistence on D1 and H4, D1 dispersion |

## Read these limits first

1. **Some exported "H1" series are not hourly.** `tables/a8_data_density.csv` lists, per instrument, the calendar years in which fewer than half of the steps between bars are exactly one hour. US500 is one bar per day in all 20 of its years (it cannot be used for hourly work at all); GER40 (3 years) and AUS200 (2 years) hold 4-hour steps before 2018; the three long-track ETFs (KBE.US, KRE.US, XBI.US) are not hourly for 12 to 13 years; NKE.US for 27; the recent-track ETCUSD for all 6. The brief defines a break as any step above one hour, so in those years a missing hour is counted as a "daily break". I report **two variants** side by side: `as_defined` (the brief, all steps) and `hourly_years` (only bars in calendar years that are hourly by the 50% test above). The headline is `as_defined`; where the two differ materially the text says so. The variant is a data-validity check made after seeing the density table, not a result-driven choice, but it is an addition to the brief.
2. **Bars are BID prices**, so a gap includes any widening of the spread at the reopen. The spread table is the tick table of the last 40 days only (about 10 days for shares; 1 to 6 days per weekday-hour cell, `n_days`); it describes today's spreads, not the 2000-2021 spreads that go with the gaps.
3. **Instruments are not independent** (FX pairs share currencies, indices and shares share markets) and pairs and windows overlap; counts and t statistics show relative size, not p-values.
4. **Duplicate shares inside the groups.** The universe table does not mark the 24-hour copies ("-24" symbols) as duplicates. They are in the D1 / H4 relative-strength and dispersion groups: 13 of the affordable D1 units, 4 of the H4 units (none on H1). BABA.US and BABA.US-24 have identical closes, which makes the recent `share_us` dispersion exactly 1.00 in 2016 to 2018 (those two were the only instruments with data); years with fewer than 5 instruments are in `a5_dispersion_by_year.csv` but not read in the text.
5. **Single events set the maximum.** The largest |gap| are BTCUSD 2,268 A, ACB.US 1,202 A, EURCHF 626 A and CZR.US 468 A (`tables/a8_instrument.csv`). The maximum is shown as measured; read the percentiles.
6. **Index history on H1 is short.** Most long-track indices start in 2015 or 2016 on H1 (`n_joined_bars` in the A5 tables); only the FX pairs, gold and crude go back to 1999 to 2016.

# A8 Gaps over breaks (run P3-0010)

**What was measured.** On H1 bars of every instrument affordable on H1, both tracks (long and recent; group size not restricted, the number of instruments is in every table): every step between consecutive bars longer than one hour is a break, classed as daily (more than 1 h, up to 6 h), overnight (up to 30 h) or weekend / holiday (longer). The gap is the open of the first bar after the break minus the close of the last bar before it, in A = ATR(20) Wilder of that H1 series at the last bar before the break. A stop "d A away" is jumped when the open is beyond it; each break is counted as one hypothetical long and one hypothetical short (both directions pooled, 2 x breaks positions); the excess is the distance past the stop in A. Tables: `a8_instrument.csv`, `a8_group.csv`, `a8_jumped_stop.csv`, `a8_continuation.csv`, `a8_spread_group.csv`, `a8_spread_instrument.csv`, `a8_exceedance.csv`, `a8_data_density.csv`; figures `figures/a8_gap_size_by_class.png`, `a8_jumped_stop_shares.png`.

## Size of the gap (|gap| in A; shares of breaks; variant `as_defined`)

| group | track | class | n_instr | n_breaks | breaks/yr | median | p75 | p90 | p99 | max | >0.25A | >0.5A | >1A | >2A | mean signed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_major_minor | long | all | 18 | 15599 | 56.7 | 0.495 | 0.952 | 1.59 | 4.08 | 32.4 | 0.717 | 0.495 | 0.233 | 0.0599 | -0.0107 |
| fx_major_minor | long | daily | 18 | 995 | 2.54 | 0.26 | 0.525 | 0.94 | 2.58 | 5.79 | 0.511 | 0.27 | 0.0864 | 0.0141 | -0.024 |
| fx_major_minor | long | overnight | 18 | 188 | 0.56 | 0.888 | 1.58 | 2.96 | 8.56 | 9.2 | 0.793 | 0.622 | 0.394 | 0.207 | -0.317 |
| fx_major_minor | long | weekend_holiday | 18 | 14416 | 52.8 | 0.512 | 0.976 | 1.61 | 4.08 | 32.4 | 0.73 | 0.509 | 0.241 | 0.0611 | -0.00583 |
| fx_cross | long | all | 10 | 9405 | 56.4 | 0.458 | 0.882 | 1.51 | 4.29 | 626 | 0.697 | 0.465 | 0.207 | 0.0554 | -0.108 |
| fx_cross | long | daily | 10 | 607 | 3.85 | 0.226 | 0.468 | 0.839 | 2.16 | 4.29 | 0.448 | 0.232 | 0.0692 | 0.0115 | -0.047 |
| fx_cross | long | overnight | 10 | 93 | 0.554 | 0.772 | 1.4 | 2.38 | 6.75 | 8.08 | 0.753 | 0.634 | 0.419 | 0.151 | -0.142 |
| fx_cross | long | weekend_holiday | 10 | 8705 | 52.8 | 0.476 | 0.902 | 1.54 | 4.38 | 626 | 0.714 | 0.48 | 0.215 | 0.0574 | -0.112 |
| index | long | all | 10 | 16759 | 245 | 0.0426 | 0.226 | 0.67 | 2.57 | 16.8 | 0.237 | 0.137 | 0.0589 | 0.0189 | -0.0312 |
| index | long | daily | 10 | 10792 | 171 | 0.032 | 0.105 | 0.34 | 1.11 | 4.53 | 0.14 | 0.0574 | 0.0135 | 0.00324 | -0.0417 |
| index | long | overnight | 10 | 3455 | 7.22 | 0.0961 | 0.54 | 1.17 | 3.57 | 16.8 | 0.394 | 0.265 | 0.126 | 0.0376 | -0.0478 |
| index | long | weekend_holiday | 10 | 2512 | 51.8 | 0.169 | 0.645 | 1.4 | 4.4 | 7.91 | 0.441 | 0.307 | 0.162 | 0.0601 | 0.0369 |
| share_us | long | all | 3 | 7997 | 243 | 0.167 | 0.309 | 0.58 | 2.39 | 14.8 | 0.33 | 0.128 | 0.0429 | 0.0135 | 0.0096 |
| share_us | long | daily | 3 | 0 | 0 |  |  |  |  |  |  |  |  |  |  |
| share_us | long | overnight | 3 | 6259 | 189 | 0.162 | 0.297 | 0.542 | 2.3 | 14.8 | 0.317 | 0.115 | 0.0358 | 0.0125 | 0.00973 |
| share_us | long | weekend_holiday | 3 | 1738 | 54 | 0.185 | 0.38 | 0.749 | 2.61 | 6.13 | 0.377 | 0.176 | 0.0685 | 0.0173 | 0.0091 |
| share_us | recent | all | 34 | 17091 | 253 | 0.539 | 1.04 | 1.78 | 4.59 | 1.2e+03 | 0.724 | 0.526 | 0.266 | 0.078 | -0.00729 |
| share_us | recent | daily | 34 | 5 | 0 | 0.598 | 0.787 | 1.32 | 1.64 | 1.67 | 1 | 0.6 | 0.2 | 0 | 0.317 |
| share_us | recent | overnight | 34 | 13474 | 199 | 0.512 | 0.997 | 1.69 | 4.23 | 468 | 0.712 | 0.508 | 0.248 | 0.0681 | -0.0673 |
| share_us | recent | weekend_holiday | 34 | 3612 | 53.1 | 0.657 | 1.24 | 2.16 | 5.75 | 1.2e+03 | 0.77 | 0.591 | 0.331 | 0.115 | 0.216 |

The hourly-years variant for the two groups where it changes the picture:

| group | track | class | n_instr | n_breaks | breaks/yr | median | p75 | p90 | p99 | max | >0.25A | >0.5A | >1A | >2A | mean signed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| index | long | all | 10 | 8002 | 253 | 0.161 | 0.493 | 1.09 | 3.59 | 16.8 | 0.405 | 0.246 | 0.113 | 0.0376 | -0.0452 |
| index | long | overnight | 10 | 1770 | 6.72 | 0.461 | 0.973 | 1.68 | 3.97 | 16.8 | 0.66 | 0.472 | 0.24 | 0.0723 | -0.0733 |
| index | long | weekend_holiday | 10 | 1305 | 51.8 | 0.506 | 1.08 | 2.08 | 5.44 | 7.91 | 0.688 | 0.503 | 0.274 | 0.107 | 0.0841 |
| share_us | long | all | 3 | 1213 | 243 | 0.247 | 0.658 | 1.42 | 5.12 | 14.8 | 0.495 | 0.319 | 0.167 | 0.0561 | 0.036 |
| share_us | long | overnight | 3 | 942 | 189 | 0.198 | 0.503 | 1.26 | 5.38 | 14.8 | 0.43 | 0.254 | 0.125 | 0.0488 | 0.0174 |
| share_us | long | weekend_holiday | 3 | 271 | 54 | 0.561 | 1.2 | 1.8 | 4.4 | 6.13 | 0.72 | 0.546 | 0.314 | 0.0812 | 0.101 |
| share_us | recent | all | 34 | 17091 | 253 | 0.539 | 1.04 | 1.78 | 4.59 | 1.2e+03 | 0.724 | 0.526 | 0.266 | 0.078 | -0.00729 |
| share_us | recent | overnight | 34 | 13474 | 199 | 0.512 | 0.997 | 1.69 | 4.23 | 468 | 0.712 | 0.508 | 0.248 | 0.0681 | -0.0673 |
| share_us | recent | weekend_holiday | 34 | 3612 | 53.1 | 0.657 | 1.24 | 2.16 | 5.75 | 1.2e+03 | 0.77 | 0.591 | 0.331 | 0.115 | 0.216 |

Other groups (as defined):

| group | track | class | n_instr | n_breaks | breaks/yr | median | p75 | p90 | p99 | max | >0.25A | >0.5A | >1A | >2A | mean signed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| commodity | long | all | 3 | 2283 | 255 | 0.176 | 0.37 | 0.63 | 2.03 | 7.75 | 0.387 | 0.158 | 0.0416 | 0.0105 | 0.0441 |
| commodity | long | overnight | 3 | 51 | 5.38 | 0.0322 | 0.0758 | 0.267 | 0.936 | 1.17 | 0.118 | 0.0392 | 0.0196 | 0 | 0.0313 |
| commodity | long | weekend_holiday | 3 | 459 | 51.4 | 0.316 | 0.589 | 1.22 | 4.04 | 7.75 | 0.59 | 0.318 | 0.129 | 0.0436 | 0.0315 |
| commodity | recent | all | 3 | 1989 | 259 | 0.248 | 0.495 | 0.879 | 2.55 | 22.1 | 0.497 | 0.247 | 0.0734 | 0.0166 | -0.07 |
| commodity | recent | overnight | 3 | 18 | 0 | 0.375 | 0.532 | 1.1 | 1.39 | 1.43 | 0.778 | 0.333 | 0.167 | 0 | 0.119 |
| commodity | recent | weekend_holiday | 3 | 404 | 52.8 | 0.429 | 0.898 | 1.73 | 4.26 | 22.1 | 0.673 | 0.441 | 0.228 | 0.0743 | -0.0138 |
| etf_us | long | all | 3 | 9644 | 252 | 0.203 | 0.373 | 0.609 | 1.4 | 5.35 | 0.418 | 0.151 | 0.0257 | 0.00207 | 0.0283 |
| etf_us | long | overnight | 3 | 7552 | 198 | 0.198 | 0.361 | 0.586 | 1.27 | 5.35 | 0.41 | 0.142 | 0.0209 | 0.00146 | 0.0271 |
| etf_us | long | weekend_holiday | 3 | 2092 | 54.7 | 0.224 | 0.406 | 0.702 | 1.57 | 3.92 | 0.45 | 0.181 | 0.043 | 0.0043 | 0.0328 |
| etf_us | recent | all | 5 | 3195 | 253 | 0.491 | 1.14 | 1.86 | 4.15 | 9.9 | 0.701 | 0.494 | 0.285 | 0.0836 | -0.0117 |
| etf_us | recent | overnight | 5 | 2438 | 198 | 0.427 | 0.884 | 1.58 | 2.86 | 6.67 | 0.679 | 0.442 | 0.215 | 0.0513 | -0.0269 |
| etf_us | recent | weekend_holiday | 5 | 672 | 54.7 | 1.19 | 1.83 | 2.72 | 7.1 | 9.9 | 0.86 | 0.743 | 0.571 | 0.21 | 0.0425 |
| crypto | long | all | 1 | 155 | 74 | 0.963 | 2.86 | 5.61 | 22.6 | 2.27e+03 | 0.652 | 0.606 | 0.49 | 0.348 | 15.3 |
| crypto | long | overnight | 1 | 43 | 20.5 | 0 | 0.013 | 0.0339 | 12.1 | 18 | 0.0465 | 0.0465 | 0.0465 | 0.0465 | 0.326 |
| crypto | long | weekend_holiday | 1 | 107 | 51.1 | 1.72 | 3.92 | 6.78 | 27.3 | 2.27e+03 | 0.897 | 0.832 | 0.682 | 0.477 | 22.1 |
| crypto | recent | all | 1 | 1967 | 363 | 0.00129 | 0.0096 | 0.0205 | 0.0526 | 0.105 | 0 | 0 | 0 | 0 | 0.000147 |
| crypto | recent | overnight | 1 | 1967 | 363 | 0.00129 | 0.0096 | 0.0205 | 0.0526 | 0.105 | 0 | 0 | 0 | 0 | 0.000147 |
| crypto | recent | weekend_holiday | 1 | 0 | 0 |  |  |  |  |  |  |  |  |  |  |
| share_europe_other | recent | all | 6 | 5364 | 249 | 0.274 | 0.612 | 1.37 | 4.22 | 31.1 | 0.536 | 0.311 | 0.147 | 0.052 | -0.0473 |
| share_europe_other | recent | overnight | 6 | 4216 | 196 | 0.228 | 0.459 | 0.872 | 3.53 | 19.6 | 0.468 | 0.227 | 0.0859 | 0.0278 | -0.0496 |
| share_europe_other | recent | weekend_holiday | 6 | 1141 | 53.4 | 0.717 | 1.44 | 2.33 | 7.41 | 31.1 | 0.787 | 0.621 | 0.371 | 0.142 | -0.0408 |

**What it shows.**

- FX has the largest gaps relative to its own hourly ATR, and almost all of its breaks are weekends. In `fx_major_minor` (18 pairs, 15,599 breaks, about 57 a year per pair, 92% of them weekend or holiday) the median |gap| is 0.50 A, the 90th percentile 1.59 A, the 99th 4.08 A; 23% of breaks are larger than 1 A and 6% larger than 2 A. `fx_cross` is the same (median 0.46, p90 1.51, p99 4.29). Daily breaks in FX are rare (about 2.5 a year per pair) and smaller (median 0.26 A); the few overnight breaks are the largest (median 0.89 A, p90 2.96 A for majors and minors, 188 events). The mean signed gap is about zero for majors and minors (-0.01 A) and slightly negative for crosses (-0.11 A, helped by a few very large negative gaps).
- Indices (10, 16,759 breaks, about 245 a year per index) are dominated by daily breaks that move almost nothing (median 0.03 A, p99 1.1 A) because the market is closed for an hour or two. Overnight and weekend breaks are as large as in FX at the top end (p90 1.2 and 1.4 A, p99 3.6 and 4.4 A). In the hourly-years variant the whole group is larger (median 0.16 A, p90 1.09 A, p99 3.59 A), because the removed 4-hour and daily steps were many small "breaks" that are not market breaks.
- Share CFDs have a gap every session. Long track (3 instruments only, AMC, NKE, PYPL; most of the NKE history is not hourly): median 0.17 A, p90 0.58 A. Recent track (34 instruments, 17,091 breaks, 2016 to 2021): median 0.54 A, p75 1.04 A, p90 1.78 A, p99 4.59 A; 27% of breaks are larger than 1 A and 8% larger than 2 A, and weekend / holiday gaps are larger again (median 0.66 A, p90 2.16 A). The long-track and recent-track figures do not agree; the hourly-years long track (median 0.25 A, 1,213 breaks) moves toward the recent one but rests on a few instruments.
- Commodities (gold, crude, silver, long track): daily breaks are small (median 0.15 A), weekends median 0.32 A, p90 1.2 A. US ETFs: overnight median 0.20 A on the long track (3 ETFs), 0.43 A on the recent track (5 ETFs; weekends 1.19 A).

## Jumped stops (share of hypothetical positions with the stop jumped; in brackets the median / 90th percentile of the excess beyond the stop in A)

Variant `as_defined`, stops 1, 1.5, 2 and 3 A from the last close before the break:

| group | track | class | n_breaks | stop 1 A | stop 1.5 A | stop 2 A | stop 3 A |
|---|---|---|---|---|---|---|---|
| fx_major_minor | long | all | 15599 | 11.67% (0.47 / 1.94) | 5.63% (0.55 / 2.37) | 2.99% (0.67 / 2.91) | 1.09% (0.93 / 4.12) |
| fx_major_minor | long | daily | 995 | 4.32% (0.34 / 1.67) | 1.66% (0.43 / 2.37) | 0.70% (0.95 / 2.81) | 0.30% (1.25 / 2.34) |
| fx_major_minor | long | overnight | 188 | 19.68% (1.08 / 3.32) | 13.83% (0.85 / 3.44) | 10.37% (0.95 / 4.16) | 4.79% (0.88 / 5.68) |
| fx_major_minor | long | weekend_holiday | 14416 | 12.07% (0.47 / 1.89) | 5.80% (0.54 / 2.34) | 3.06% (0.66 / 2.85) | 1.10% (0.93 / 3.99) |
| fx_cross | long | all | 9405 | 10.37% (0.49 / 2.16) | 5.08% (0.61 / 2.79) | 2.77% (0.73 / 3.63) | 1.18% (1.06 / 5.20) |
| fx_cross | long | daily | 607 | 3.46% (0.41 / 1.26) | 1.40% (0.38 / 1.58) | 0.58% (0.36 / 1.90) | 0.16% (0.96 / 1.22) |
| fx_cross | long | overnight | 93 | 20.97% (0.72 / 4.23) | 11.83% (0.87 / 4.83) | 7.53% (2.19 / 4.58) | 4.30% (2.25 / 4.07) |
| fx_cross | long | weekend_holiday | 8705 | 10.74% (0.49 / 2.15) | 5.27% (0.61 / 2.75) | 2.87% (0.73 / 3.61) | 1.22% (1.01 / 5.34) |
| index | long | all | 16759 | 2.94% (0.53 / 2.29) | 1.52% (0.70 / 2.60) | 0.94% (0.67 / 2.62) | 0.36% (0.97 / 3.91) |
| index | long | daily | 10792 | 0.68% (0.39 / 1.58) | 0.27% (0.64 / 2.24) | 0.16% (0.46 / 2.09) | 0.05% (1.03 / 1.37) |
| index | long | overnight | 3455 | 6.28% (0.51 / 2.18) | 3.20% (0.61 / 2.37) | 1.88% (0.58 / 2.43) | 0.71% (0.81 / 4.49) |
| index | long | weekend_holiday | 2512 | 8.10% (0.64 / 2.70) | 4.56% (0.81 / 3.01) | 3.01% (0.74 / 3.33) | 1.25% (1.04 / 3.53) |
| share_us | long | all | 7997 | 2.14% (0.52 / 2.67) | 1.10% (0.80 / 3.38) | 0.68% (0.86 / 3.62) | 0.31% (1.38 / 5.08) |
| share_us | long | daily | 0 | nan% (-) | nan% (-) | nan% (-) | nan% (-) |
| share_us | long | overnight | 6259 | 1.79% (0.57 / 3.13) | 0.95% (0.86 / 3.65) | 0.62% (0.90 / 4.15) | 0.30% (1.61 / 5.39) |
| share_us | long | weekend_holiday | 1738 | 3.42% (0.48 / 1.88) | 1.64% (0.57 / 2.13) | 0.86% (0.75 / 2.54) | 0.32% (1.02 / 2.47) |
| share_us | recent | all | 17091 | 13.29% (0.51 / 2.17) | 6.79% (0.62 / 2.58) | 3.90% (0.69 / 3.03) | 1.50% (0.90 / 4.16) |
| share_us | recent | daily | 5 | 10.00% (0.67 / 0.67) | 10.00% (0.17 / 0.17) | 0.00% (-) | 0.00% (-) |
| share_us | recent | overnight | 13474 | 12.42% (0.49 / 1.96) | 6.16% (0.57 / 2.38) | 3.41% (0.64 / 2.94) | 1.20% (0.90 / 4.03) |
| share_us | recent | weekend_holiday | 3612 | 16.54% (0.59 / 2.54) | 9.15% (0.81 / 2.88) | 5.74% (0.87 / 3.50) | 2.62% (0.85 / 4.28) |

Hourly-years variant (index and long-track shares):

| group | track | class | n_breaks | stop 1 A | stop 1.5 A | stop 2 A | stop 3 A |
|---|---|---|---|---|---|---|---|
| index | long | all | 8002 | 5.64% (0.56 / 2.38) | 3.01% (0.71 / 2.57) | 1.88% (0.68 / 2.53) | 0.72% (0.95 / 3.50) |
| index | long | overnight | 1770 | 11.98% (0.52 / 2.14) | 6.16% (0.61 / 2.31) | 3.62% (0.57 / 2.25) | 1.33% (0.80 / 3.40) |
| index | long | weekend_holiday | 1305 | 13.68% (0.70 / 2.78) | 8.08% (0.83 / 3.12) | 5.36% (0.79 / 3.34) | 2.26% (1.04 / 3.63) |
| share_us | long | all | 1213 | 8.37% (0.59 / 3.37) | 4.45% (0.77 / 3.84) | 2.80% (0.87 / 4.25) | 1.32% (1.76 / 5.84) |
| share_us | long | overnight | 942 | 6.26% (0.63 / 4.00) | 3.40% (0.95 / 4.87) | 2.44% (1.34 / 6.11) | 1.27% (2.02 / 6.18) |
| share_us | long | weekend_holiday | 271 | 15.68% (0.56 / 1.88) | 8.12% (0.51 / 2.27) | 4.06% (0.81 / 2.46) | 1.48% (1.20 / 2.51) |

**What it shows.** A 2 A stop was jumped in 3.0% of the hypothetical FX positions over a break (6.0% of FX breaks have one of the two sides jumped); over weekends the loss beyond the stop had a median of 0.66 A and a 90th percentile of 2.9 A; for a 1 A stop the share is 11.7%. In indices the total share is lower (0.9% at 2 A) only because the many tiny daily breaks dilute it: over weekends 3.0% of 2 A stops are jumped (5.4% in the hourly-years variant) and overnight 1.9% (3.6%). In recent-track shares 3.9% of all 2 A stops are jumped, 3.4% overnight and 5.7% over weekends, with a median excess of 0.65 to 0.87 A and a 90th percentile of 2.9 to 3.5 A. Any group with overnight or weekend closures shows stops jumped by more than a stop-distance's worth of the plan in a few percent of breaks; only hourly continuous trading is spared.

**For the execution rules and strategy design.** Rule 2 (re-check price at the reopen) will cancel a large share of entries after a weekend: in FX about half of weekend reopenings are more than 0.5 A from the previous close and a quarter more than 1 A (against a 2 A stop that is 0.25 and 0.5 of the stop distance); in recent-track shares half of the overnight reopenings are more than 0.5 A. The fraction is a declared parameter of the candidate and this table prices each choice. Gap losses beyond the stop are not an edge case for the simulator: with a 2 A stop, holding through every weekend loses more than planned in about 3% of FX positions per side and 3 to 6% of index and share positions, with a tail of several A.

## Does the gap continue or reverse? (return in A from the open of the first bar after the break to the close of the 8th or 32nd bar, signed in the direction of the gap; positive = continues; variant `as_defined`)

Gaps above 0.5 A and above 1 A, all break classes together (`share continue` = share of cases with a positive signed return; `contig` = windows with no further break inside; 1st / 2nd half = first / second half of each instrument's discovery period):

| group | track | class | gap > | bars | n | mean | median | share continue | n contig | mean contig | mean 1st half | n 1st | mean 2nd half | n 2nd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_major_minor | long | all | 0.500 | 8 | 7726 | -0.200 | -0.210 | 0.435 | 7659 | -0.197 | -0.133 | 3688 | -0.260 | 4038 |
| fx_major_minor | long | all | 0.500 | 32 | 7718 | -0.307 | -0.363 | 0.447 | 7359 | -0.309 | -0.325 | 3688 | -0.290 | 4030 |
| fx_major_minor | long | all | 1.000 | 8 | 3640 | -0.304 | -0.300 | 0.415 | 3611 | -0.300 | -0.221 | 1665 | -0.374 | 1975 |
| fx_major_minor | long | all | 1.000 | 32 | 3639 | -0.422 | -0.502 | 0.438 | 3463 | -0.421 | -0.445 | 1665 | -0.402 | 1974 |
| fx_cross | long | all | 0.500 | 8 | 4375 | -0.242 | -0.198 | 0.424 | 4328 | -0.241 | -0.154 | 1994 | -0.315 | 2381 |
| fx_cross | long | all | 0.500 | 32 | 4370 | -0.350 | -0.383 | 0.443 | 4192 | -0.314 | -0.294 | 1994 | -0.397 | 2376 |
| fx_cross | long | all | 1.000 | 8 | 1951 | -0.388 | -0.348 | 0.393 | 1932 | -0.391 | -0.245 | 790 | -0.485 | 1161 |
| fx_cross | long | all | 1.000 | 32 | 1948 | -0.542 | -0.621 | 0.419 | 1870 | -0.492 | -0.441 | 790 | -0.610 | 1158 |
| index | long | all | 0.500 | 8 | 2300 | 0.011 | -0.064 | 0.485 | 1283 | -0.006 | 0.041 | 925 | -0.009 | 1375 |
| index | long | all | 0.500 | 32 | 2290 | -0.047 | -0.146 | 0.484 | 57 | -0.512 | -0.112 | 925 | -0.002 | 1365 |
| index | long | all | 1.000 | 8 | 984 | -0.011 | -0.104 | 0.485 | 516 | -0.024 | 0.009 | 403 | -0.026 | 581 |
| index | long | all | 1.000 | 32 | 981 | -0.009 | -0.164 | 0.484 | 18 | 0.591 | -0.103 | 403 | 0.056 | 578 |
| share_us | long | all | 0.500 | 8 | 1021 | -0.112 | -0.070 | 0.487 | 0 |  | -0.059 | 424 | -0.149 | 597 |
| share_us | long | all | 0.500 | 32 | 1019 | -0.260 | -0.202 | 0.473 | 0 |  | -0.168 | 424 | -0.327 | 595 |
| share_us | long | all | 1.000 | 8 | 342 | -0.207 | -0.060 | 0.485 | 0 |  | -0.197 | 125 | -0.212 | 217 |
| share_us | long | all | 1.000 | 32 | 342 | -0.300 | -0.206 | 0.477 | 0 |  | -0.462 | 125 | -0.207 | 217 |
| share_us | recent | all | 0.500 | 8 | 8967 | -0.068 | -0.115 | 0.474 | 1032 | -0.013 | 0.009 | 4560 | -0.147 | 4407 |
| share_us | recent | all | 0.500 | 32 | 8923 | -0.035 | -0.163 | 0.481 | 0 |  | 0.177 | 4560 | -0.257 | 4363 |
| share_us | recent | all | 1.000 | 8 | 4535 | -0.082 | -0.164 | 0.469 | 657 | 0.029 | 0.001 | 2281 | -0.166 | 2254 |
| share_us | recent | all | 1.000 | 32 | 4520 | -0.079 | -0.290 | 0.470 | 0 |  | 0.124 | 2281 | -0.285 | 2239 |

By break class, FX majors and minors and indices, gaps above 0.5 A, 8 and 32 bars:

| group | track | class | gap > | bars | n | mean | median | share continue | n contig | mean contig | mean 1st half | n 1st | mean 2nd half | n 2nd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fx_major_minor | long | daily | 0.500 | 8 | 269 | -0.235 | -0.272 | 0.424 | 241 | -0.198 | -0.234 | 190 | -0.235 | 79 |
| fx_major_minor | long | daily | 0.500 | 32 | 269 | -0.418 | -0.658 | 0.435 | 157 | -0.169 | -0.213 | 190 | -0.912 | 79 |
| fx_major_minor | long | overnight | 0.500 | 8 | 117 | 0.012 | -0.232 | 0.427 | 99 | 0.115 | 0.489 | 67 | -0.626 | 50 |
| fx_major_minor | long | overnight | 0.500 | 32 | 117 | -0.015 | 0.107 | 0.521 | 76 | -0.277 | 0.788 | 67 | -1.091 | 50 |
| fx_major_minor | long | weekend_holiday | 0.500 | 8 | 7340 | -0.202 | -0.206 | 0.436 | 7319 | -0.201 | -0.140 | 3431 | -0.256 | 3909 |
| fx_major_minor | long | weekend_holiday | 0.500 | 32 | 7332 | -0.308 | -0.362 | 0.446 | 7126 | -0.312 | -0.353 | 3431 | -0.267 | 3901 |
| index | long | daily | 0.500 | 8 | 619 | -0.107 | -0.139 | 0.454 | 423 | -0.154 | 0.032 | 252 | -0.203 | 367 |
| index | long | daily | 0.500 | 32 | 618 | -0.257 | -0.332 | 0.468 | 6 | -1.985 | 0.113 | 252 | -0.512 | 366 |
| index | long | overnight | 0.500 | 8 | 914 | 0.117 | 0.137 | 0.526 | 398 | 0.163 | 0.095 | 354 | 0.131 | 560 |
| index | long | overnight | 0.500 | 32 | 912 | 0.294 | 0.237 | 0.515 | 0 |  | 0.099 | 354 | 0.418 | 558 |
| index | long | weekend_holiday | 0.500 | 8 | 767 | -0.021 | -0.135 | 0.460 | 462 | -0.017 | -0.013 | 319 | -0.027 | 448 |
| index | long | weekend_holiday | 0.500 | 32 | 760 | -0.284 | -0.331 | 0.461 | 51 | -0.339 | -0.524 | 319 | -0.111 | 441 |

**What it shows.** In FX the move after a gap is on average against the gap: for gaps above 0.5 A the mean over the next 8 bars is -0.20 A (median -0.21; 43.5% of cases continue) and over 32 bars -0.31 A; for gaps above 1 A -0.30 A and -0.42 A. The sign is the same in both halves of the discovery period (8 bars: -0.13 and -0.26). Crosses are similar (-0.26 A over weekends at 8 bars). The overnight FX class (117 events) has a mean near zero and a negative median. Indices show no direction: mean +0.01 A, median -0.06 A, 48.5% continue; the classes differ in sign (daily -0.11, overnight +0.12, weekend -0.02 A at 8 bars) and the 32-bar windows nearly always contain another break (57 contiguous windows of 2,303). Shares: small negative means (-0.11 A long track, -0.07 A recent track at 8 bars), 47 to 49% continue, and the two halves of the recent track disagree (+0.01 and -0.15 A).

**For strategy design.** In FX the gap tends to retrace partly within the next hours (about 0.2 A against a median gap of 0.5 A), so an entry in the gap direction at the reopen pays for that retrace. Nothing consistent is shown for indices or shares. Bars are bid, and the spread is wider at the reopen (next section), which can by itself make the first bar's open look like an overshoot; I did not separate the two.

## Spread after the break (tick table: last 40 days of ticks, about 10 days for shares)

Median over instruments of [median spread in the bucket of the modal reopening hour] / [all-hours median spread], by weekday of the reopening (0 = Monday). Cell: ratio (number of instruments, modal reopening server hour h). The modal hour is the most frequent hour of the first bar after a break on that weekday, from discovery bars, all break classes pooled; weekdays with fewer than 20 reopenings are left out:

| track | group | weekday 0 | weekday 1 | weekday 2 | weekday 3 | weekday 4 |
|---|---|---|---|---|---|---|
| long | commodity | 1.27 (n=3, h1) | 1.27 (n=3, h1) | 1.27 (n=3, h1) | 1.27 (n=3, h1) | 1.27 (n=3, h1) |
| long | fx_cross | 1.29 (n=10, h1) | 1.33 (n=4, h1) | 1.07 (n=4, h1) | 1.33 (n=4, h1) | 1.28 (n=4, h1) |
| long | fx_major_minor | 1.17 (n=17, h1) | 1.50 (n=6, h1) | 1.50 (n=4, h1) | 1.25 (n=6, h1) | 1.39 (n=8, h1) |
| long | index | 1.00 (n=9, h2) | 1.00 (n=9, h2) | 1.00 (n=9, h2) | 1.00 (n=9, h2) | 1.00 (n=9, h2) |
| long | share_us | 1.33 (n=2, h16) | 1.67 (n=2, h16) | 1.25 (n=2, h16) |  | 1.08 (n=2, h16) |
| recent | commodity | 1.90 (n=3, h1) | 1.88 (n=3, h1) | 1.90 (n=3, h1) | 1.88 (n=3, h1) | 1.88 (n=3, h1) |
| recent | share_us | 2.50 (n=33, h16) | 2.62 (n=33, h16) | 2.82 (n=33, h16) |  | 2.54 (n=33, h16) |

**What it shows.** FX spreads in the first hour after the reopen are about 1.2 to 1.5 times the all-hours median (majors and minors: Monday 1.17, Tuesday 1.50, Wednesday 1.50, Thursday 1.25, Friday 1.39; crosses 1.07 to 1.33), indices 1.0 (the daily break is short and the reopening hour is already at the normal level; modal hour 2), recent-track shares 2.5 to 2.8 (hour 16), long-track shares 1.1 to 1.7 (2 instruments). The second hour is back at 1.0 to 1.2 for FX and indices (`median_ratio_second_hour` in the table). This describes the last 40 days only; the gap analysis uses 2000 to 2021 prices. Where an instrument has several kinds of break on the same weekday (indices have a daily break and a weekend break on Monday) the modal hour is the daily one and the weekend reopening is not separated.

**What is NOT shown (A8).** Gaps in the confirmation, validation or sealed periods; gaps on the ask side; any path inside a gap (a stop can be hit before the first bar of the reopen is formed; the bar's own high and low are not used); whether a break is a market closure or a hole in the export (bars cannot tell: a missing hour looks like a 2-hour break); spreads before the last 40 days; the effect of the 24-hour copy symbols; costs; any rule.

# A5 Cross-market (run P3-0011)

## Lead-lag (H1, long track)

**What was measured.** 69 fixed unordered pairs: each of the 10 long-track indices affordable on H1 against each other index (45); XAUUSD against EURUSD, USDJPY and US500 (3); each other `fx_major_minor` pair against EURUSD (17); AUDUSD and NZDUSD against XAUUSD and US500 (4). Series are joined on time (inner join, nothing filled); returns are log close-to-close; for k = 1, 4, 24 **joined** bars the correlation of r_x(t-k..t) with r_y(t..t+k) at every bar t (windows overlap), both directions, separately on the first and the second half of the common period (midpoint in time). The bar: same sign in both halves and |corr| of at least 0.03 in both. Control (an addition to the brief): the same statistic with the target returns shifted by 52 weeks of joined bars (8,736 positions), which breaks the pairing and keeps the distributions; it shows how often the bar is met by chance in this data. Tables: `a5_leadlag_pairs.csv`, `a5_leadlag_flags.csv`, `a5_leadlag_summary.csv`, `a5_leadlag_untested_pairs.csv`.

| variant | pair_type | k_bars | n_tested | meets bar | control meets bar | same sign both halves | median |corr| | max |corr| |
|---|---|---|---|---|---|---|---|---|
| as_defined | all | all | 342 | 54 | 17 | 202 | 0.0252 | 0.379 |
| as_defined | audusd_nzdusd_vs_xau_us500 | all | 12 | 1 | 0 | 7 | 0.041 | 0.181 |
| as_defined | fx_pair_vs_eurusd | all | 102 | 1 | 0 | 48 | 0.00744 | 0.208 |
| as_defined | index_index | all | 216 | 52 | 16 | 142 | 0.0384 | 0.379 |
| as_defined | xau_vs_eurusd_usdjpy_us500 | all | 12 | 0 | 1 | 5 | 0.0379 | 0.361 |
| as_defined | all | 1 | 114 | 18 | 1 | 55 | 0.0243 | 0.379 |
| as_defined | all | 4 | 114 | 18 | 3 | 75 | 0.0186 | 0.108 |
| as_defined | all | 24 | 114 | 18 | 13 | 72 | 0.0318 | 0.217 |
| hourly_years | all | all | 282 | 28 | 11 | 165 | 0.0213 | 0.361 |
| hourly_years | audusd_nzdusd_vs_xau_us500 | all | 12 | 1 | 0 | 7 | 0.041 | 0.181 |
| hourly_years | fx_pair_vs_eurusd | all | 102 | 1 | 0 | 48 | 0.00744 | 0.208 |
| hourly_years | index_index | all | 156 | 26 | 10 | 105 | 0.0325 | 0.293 |
| hourly_years | xau_vs_eurusd_usdjpy_us500 | all | 12 | 0 | 1 | 5 | 0.0379 | 0.361 |
| hourly_years | all | 1 | 94 | 9 | 0 | 44 | 0.0152 | 0.361 |
| hourly_years | all | 4 | 94 | 9 | 5 | 63 | 0.0186 | 0.108 |
| hourly_years | all | 24 | 94 | 10 | 6 | 58 | 0.0246 | 0.113 |

Tested = pair x lag x direction rows with at least 500 windows in each half. The full design is 69 x 3 x 2 = 414. In `as_defined` the 12 pairs with US500 could not be tested (its "H1" file is one bar per day: joined series of 12 to 1,375 bars). In `hourly_years` 16 pairs cannot be joined for the same reason or because AUS200 / GER40 have almost no hourly years, and 6 more have fewer than 500 windows in a half at some lag. Pairs that could not be joined:

| variant | x | y | reason |
|---|---|---|---|
| as_defined | AUS200 | US500 | joined series too short (107 bars) |
| as_defined | FRA40 | US500 | joined series too short (250 bars) |
| as_defined | GER40 | US500 | joined series too short (304 bars) |
| as_defined | HK50 | US500 | joined series too short (12 bars) |
| as_defined | JPN225 | US500 | joined series too short (36 bars) |
| as_defined | NAS100 | US500 | joined series too short (221 bars) |
| as_defined | UK100 | US500 | joined series too short (185 bars) |
| as_defined | US2000 | US500 | joined series too short (433 bars) |
| as_defined | US30 | US500 | joined series too short (199 bars) |
| as_defined | XAUUSD | US500 | joined series too short (36 bars) |
| as_defined | AUDUSD | US500 | joined series too short (1375 bars) |
| as_defined | NZDUSD | US500 | joined series too short (1368 bars) |
| hourly_years | AUS200 | FRA40 | joined series too short (1619 bars) |
| hourly_years | AUS200 | GER40 | joined series too short (1314 bars) |
| hourly_years | AUS200 | HK50 | joined series too short (1464 bars) |
| hourly_years | AUS200 | US500 | joined series too short (0 bars) |
| hourly_years | FRA40 | US500 | joined series too short (0 bars) |
| hourly_years | GER40 | HK50 | joined series too short (1465 bars) |
| hourly_years | GER40 | US500 | joined series too short (0 bars) |
| hourly_years | HK50 | US500 | joined series too short (0 bars) |
| hourly_years | JPN225 | US500 | joined series too short (0 bars) |
| hourly_years | NAS100 | US500 | joined series too short (0 bars) |
| hourly_years | UK100 | US500 | joined series too short (0 bars) |
| hourly_years | US2000 | US500 | joined series too short (0 bars) |
| hourly_years | US30 | US500 | joined series too short (0 bars) |
| hourly_years | XAUUSD | US500 | joined series too short (0 bars) |
| hourly_years | AUDUSD | US500 | joined series too short (0 bars) |
| hourly_years | NZDUSD | US500 | joined series too short (0 bars) |

The 14 largest flagged pair-lags (as defined; same-time = correlation of r_x(t-k..t) with r_y(t-k..t) over the whole period; control columns are the shifted statistic on each half):

| pair_type | leader | follower | k_bars | n_joined_bars | corr_all | corr_h1 | corr_h2 | same_time_corr_all | control_corr_h1 | control_corr_h2 |
|---|---|---|---|---|---|---|---|---|---|---|
| index_index | GER40 | FRA40 | 1 | 4877 | 0.379 | 0.386 | 0.360 | 0.394 | 0.001 | 0.011 |
| index_index | AUS200 | UK100 | 1 | 5334 | 0.342 | 0.418 | 0.221 | 0.212 | -0.013 | -0.007 |
| index_index | AUS200 | JPN225 | 1 | 5336 | 0.339 | 0.404 | 0.236 | 0.218 | -0.002 | -0.006 |
| index_index | AUS200 | US30 | 1 | 5373 | 0.331 | 0.406 | 0.284 | 0.228 | -0.002 | -0.014 |
| index_index | GER40 | US30 | 1 | 4075 | 0.312 | 0.343 | 0.309 | 0.292 | 0.013 | 0.026 |
| index_index | GER40 | JPN225 | 1 | 4093 | 0.299 | 0.320 | 0.267 | 0.379 | -0.007 | 0.024 |
| index_index | AUS200 | US2000 | 1 | 5010 | 0.291 | 0.360 | 0.209 | 0.294 | 0.037 | 0.011 |
| index_index | GER40 | US2000 | 1 | 4193 | 0.290 | 0.333 | 0.239 | 0.322 | -0.043 | -0.034 |
| index_index | AUS200 | NAS100 | 1 | 5328 | 0.282 | 0.351 | 0.232 | 0.225 | 0.023 | -0.003 |
| index_index | GER40 | UK100 | 1 | 4091 | 0.273 | 0.261 | 0.296 | 0.363 | 0.009 | -0.015 |
| index_index | AUS200 | FRA40 | 1 | 3463 | 0.267 | 0.303 | 0.206 | 0.376 | -0.027 | 0.002 |
| index_index | GER40 | NAS100 | 1 | 4073 | 0.263 | 0.289 | 0.252 | 0.325 | 0.006 | 0.022 |
| index_index | GER40 | HK50 | 1 | 3678 | 0.262 | 0.296 | 0.194 | 0.321 | -0.002 | -0.017 |
| index_index | HK50 | AUS200 | 24 | 3165 | -0.217 | -0.312 | -0.144 | 0.422 | 0.052 | -0.054 |

**What it shows.**

- Of 342 tested pair-lags (57 pairs), 54 meet the bar (16%); the shifted control meets it 17 times (5%). Same sign in both halves, regardless of size, happens in 202 (59%). In the hourly-years variant 28 of 282 meet the bar and the control 11.
- All the strength is in index pairs: 52 of 216 index-index pair-lags meet the bar (control 16), against 1 of 102 FX pairs versus EURUSD (control 0), 1 of 12 for AUDUSD / NZDUSD versus gold and US500 (control 0) and 0 of 12 for gold versus EURUSD, USDJPY and US500 (control 1). Lagged correlations between FX pairs and EURUSD are essentially nil (median |corr| 0.007): no hourly lead-lag within FX, and none between gold and FX or US500 that holds in both halves.
- By lag: k = 1 gives 18 of 114 (control 1), k = 4 gives 18 of 114 (control 3), k = 24 gives 18 of 114 (control 13). At 24 bars the shifted control meets the bar almost as often as the real pairs, so the 24-bar flags are consistent with chance (overlapping 24-bar windows make the correlation noisy: standard error about sqrt(24 / n) = 0.03 for n = 25,000). k = 1 and k = 4 are well above the control.
- The k = 1 flags are all index pairs, and 14 of the 18 have AUS200 or GER40 as the leader, with correlations of 0.17 to 0.38 (GER40 to FRA40: 0.38, 0.39 in the first half, 0.36 in the second) and same-time correlations of 0.2 to 0.4. GER40 and AUS200 are exactly the series with 4-hour steps in their early years; in the hourly-years variant the GER40 flags disappear. AUS200 as a leader stays (5 pairs, corr 0.37 to 0.54 in the first half and 0.04 to 0.09 in the second, about 2,500 joined bars each, i.e. one year of hourly data). What a lagged correlation measures here is largely the order of trading sessions and the irregular joined bars: the leader's window can end before the follower's window starts, and consecutive joined bars can be hours apart. I did not test this explanation.
- Same-time correlation for context: index pairs 0.21 to 0.84 (median 0.56, k = 1 returns); `fx_major_minor` pairs against EURUSD -0.75 to 0.61 (median 0.07; the sign depends on the quote convention).

**For strategy design.** There is no linear hourly lead-lag inside FX or between gold, FX and US stock indices that survives both halves, so a cross-market filter of the form "EURUSD or gold moved, so the other will follow" has nothing to stand on in this data. Between indices a sequence effect exists but it looks like session timing between markets open at different hours, usable (if at all) as "what the earlier session did", with its data caveats (short history, sparse early bars), not as a lead-lag between simultaneously open markets.

## Relative strength persistence inside groups (D1 and H4; groups with at least 8 instruments; costs NOT included)

**What was measured.** At every L-th point of the group calendar (times at which at least 8, and at least half of the instruments active that year, have a bar), instruments with a bar at t-L, t and t+L are ranked by their L-bar change of close divided by their A at t. The spread is the average next-L-bar change (same A) of the top third minus the bottom third (n // 3 names each; at least 8 participants). L = 5, 20, 60 on D1 and 6, 30, 120 on H4. `n reb.` is the number of rebalance dates; t is the mean over its standard error across those non-overlapping dates; `share >0` the share of positive periods; the halves split the rebalance dates at their midpoint in time. Positive = past leaders kept winning (persistence), negative = they reverted. Table `a5_relative_strength.csv`; figure `figures/a5_relative_strength_spread.png`.

| tf | track | group | L | n_instr | avg names | n reb. | mean spread A | t | share >0 | 1st half | t 1st | 2nd half | t 2nd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | commodity | 5 | 10 | 9.92 | 150 | 0.0603 | 0.531 | 0.56 | 0.0514 | 0.28 | 0.0692 | 0.515 |
| D1 | long | commodity | 20 | 10 | 9.84 | 37 | -0.371 | -1.03 | 0.432 | -0.354 | -0.614 | -0.386 | -0.849 |
| D1 | long | commodity | 60 | 10 | 9.45 | 11 | -0.608 | -0.504 | 0.455 | -1.12 | -0.457 | -0.183 | -0.163 |
| D1 | long | fx_cross | 5 | 10 | 9.86 | 642 | -0.102 | -1.34 | 0.494 | -0.121 | -1.14 | -0.0835 | -0.762 |
| D1 | long | fx_cross | 20 | 10 | 9.76 | 160 | -0.666 | -2.43 | 0.394 | -0.633 | -1.58 | -0.698 | -1.85 |
| D1 | long | fx_cross | 60 | 10 | 9.77 | 52 | 0.938 | 0.896 | 0.5 | 0.528 | 0.365 | 1.35 | 0.877 |
| D1 | long | fx_exotic | 5 | 23 | 16.9 | 310 | -0.0765 | -1.08 | 0.497 | -0.0128 | -0.126 | -0.136 | -1.38 |
| D1 | long | fx_exotic | 20 | 23 | 16.5 | 77 | -0.17 | -0.682 | 0.481 | -0.55 | -1.32 | 0.182 | 0.657 |
| D1 | long | fx_exotic | 60 | 23 | 16.4 | 25 | -0.709 | -0.916 | 0.36 | -0.0656 | -0.0631 | -1.3 | -1.13 |
| D1 | long | fx_major_minor | 5 | 18 | 13.6 | 1073 | 0.0413 | 0.778 | 0.518 | 0.152 | 1.88 | -0.0697 | -1.02 |
| D1 | long | fx_major_minor | 20 | 18 | 13.5 | 268 | -0.229 | -0.986 | 0.466 | 0.0295 | 0.0798 | -0.487 | -1.73 |
| D1 | long | fx_major_minor | 60 | 18 | 13.5 | 88 | 0.166 | 0.223 | 0.489 | 0.114 | 0.0918 | 0.218 | 0.261 |
| D1 | long | index | 5 | 14 | 13.9 | 149 | 0.0764 | 0.95 | 0.523 | -0.0146 | -0.139 | 0.166 | 1.36 |
| D1 | long | index | 20 | 14 | 13.9 | 37 | 0.128 | 0.553 | 0.486 | -0.0968 | -0.335 | 0.34 | 0.953 |
| D1 | long | index | 60 | 14 | 13.7 | 11 | 1.28 | 1.23 | 0.455 | 0.632 | 0.532 | 1.82 | 1.06 |
| D1 | long | share_us | 5 | 8 | 8 | 46 | -0.272 | -0.962 | 0.478 | -0.22 | -0.81 | -0.324 | -0.644 |
| D1 | long | share_us | 20 | 8 | 8 | 11 | -2.21 | -2.27 | 0.0909 | -1.87 | -2.18 | -2.49 | -1.45 |
| D1 | long | share_us | 60 | 8 | 8 | 3 | 3.29 | 1.07 | 0.667 | 1.15 |  | 4.37 |  |
| D1 | recent | commodity | 5 | 12 | 11 | 98 | -0.117 | -0.888 | 0.48 | -0.0796 | -0.398 | -0.153 | -0.876 |
| D1 | recent | commodity | 20 | 12 | 11.4 | 24 | 0.308 | 0.46 | 0.542 | 0.704 | 0.649 | -0.088 | -0.108 |
| D1 | recent | commodity | 60 | 12 | 11.1 | 7 | -0.0851 | -0.0365 | 0.286 | 0.938 | 0.25 | -1.45 | -0.503 |
| D1 | recent | etf_us | 5 | 18 | 14.7 | 147 | -0.0322 | -0.399 | 0.51 | -0.051 | -0.439 | -0.0136 | -0.12 |
| D1 | recent | etf_us | 20 | 18 | 14.5 | 36 | -0.455 | -1.05 | 0.417 | -0.756 | -1.07 | -0.155 | -0.3 |
| D1 | recent | etf_us | 60 | 18 | 14 | 11 | -0.218 | -0.238 | 0.545 | 1.09 | 1.62 | -1.31 | -0.874 |
| D1 | recent | share_au | 5 | 33 | 32.8 | 97 | 0.0894 | 1.22 | 0.495 | 0.102 | 0.919 | 0.0766 | 0.798 |
| D1 | recent | share_au | 20 | 33 | 32.8 | 24 | -0.0624 | -0.159 | 0.5 | 0.0841 | 0.119 | -0.209 | -0.558 |
| D1 | recent | share_au | 60 | 33 | 33 | 7 | 1.71 | 1.41 | 0.571 | 1.19 | 0.64 | 2.41 | 1.38 |
| D1 | recent | share_europe_other | 5 | 8 | 8 | 94 | 0.177 | 1.23 | 0.574 | 0.0955 | 0.504 | 0.258 | 1.18 |
| D1 | recent | share_europe_other | 20 | 8 | 8 | 23 | -0.347 | -0.563 | 0.435 | 0.437 | 0.643 | -1.2 | -1.17 |
| D1 | recent | share_europe_other | 60 | 8 | 8 | 7 | 2.13 | 1.37 | 0.857 | 0.742 | 0.373 | 3.98 | 1.61 |
| D1 | recent | share_uk | 5 | 33 | 31.8 | 79 | -0.136 | -1.71 | 0.43 | -0.129 | -1.05 | -0.144 | -1.41 |
| D1 | recent | share_uk | 20 | 33 | 32.2 | 19 | -0.00844 | -0.0339 | 0.526 | 0.273 | 0.95 | -0.321 | -0.785 |
| D1 | recent | share_uk | 60 | 33 | 29.8 | 5 | -2.02 | -2.18 | 0.2 | -2.09 |  | -1.97 | -3.09 |
| D1 | recent | share_us | 5 | 273 | 221 | 104 | 0.0311 | 0.462 | 0.529 | 0.105 | 0.948 | -0.0275 | -0.332 |
| D1 | recent | share_us | 20 | 273 | 212 | 26 | 0.254 | 0.933 | 0.692 | 0.936 | 4.85 | -0.246 | -0.603 |
| D1 | recent | share_us | 60 | 273 | 197 | 8 | 0.316 | 0.359 | 0.625 | 0.437 | 0.169 | 0.244 | 0.584 |
| H4 | long | fx_cross | 6 | 10 | 9.9 | 3042 | -0.00501 | -0.135 | 0.5 | 0.0337 | 0.642 | -0.0435 | -0.826 |
| H4 | long | fx_cross | 30 | 10 | 9.87 | 606 | 0.0443 | 0.219 | 0.495 | 0.103 | 0.401 | -0.0139 | -0.0447 |
| H4 | long | fx_cross | 120 | 10 | 9.79 | 151 | -1.63 | -2.17 | 0.404 | -0.756 | -0.701 | -2.49 | -2.39 |
| H4 | long | fx_major_minor | 6 | 18 | 13.9 | 4992 | 0.000535 | 0.0204 | 0.49 | -0.0121 | -0.31 | 0.0132 | 0.379 |
| H4 | long | fx_major_minor | 30 | 18 | 13.9 | 996 | 0.061 | 0.442 | 0.511 | -0.0503 | -0.239 | 0.172 | 0.962 |
| H4 | long | fx_major_minor | 120 | 18 | 13.8 | 248 | -0.033 | -0.0616 | 0.512 | 0.348 | 0.424 | -0.414 | -0.597 |
| H4 | long | index | 6 | 11 | 9.23 | 441 | 0.118 | 2.26 | 0.54 | 0.0219 | 0.304 | 0.209 | 2.76 |
| H4 | long | index | 30 | 11 | 9.23 | 86 | 0.505 | 1.65 | 0.64 | 0.499 | 1.29 | 0.511 | 1.07 |
| H4 | long | index | 120 | 11 | 8.95 | 21 | -1.04 | -0.837 | 0.429 | 2.26 | 1.81 | -3.52 | -2.12 |
| H4 | recent | etf_us | 6 | 10 | 9.3 | 157 | -0.156 | -1.5 | 0.427 | -0.223 | -1.73 | -0.0894 | -0.547 |
| H4 | recent | etf_us | 30 | 10 | 9.17 | 30 | 0.555 | 1.2 | 0.567 | 0.111 | 0.169 | 1 | 1.53 |
| H4 | recent | etf_us | 120 | 10 | 9.17 | 6 | 4.68 | 2.76 | 0.833 | 1.95 | 1.76 | 7.4 | 3.11 |
| H4 | recent | share_au | 6 | 10 | 9.98 | 168 | 0.044 | 0.38 | 0.494 | -0.162 | -0.99 | 0.181 | 1.14 |
| H4 | recent | share_au | 30 | 10 | 10 | 33 | -0.762 | -0.936 | 0.485 | 0.25 | 0.189 | -1.42 | -1.37 |
| H4 | recent | share_au | 120 | 10 | 10 | 7 | 1.56 | 0.647 | 0.571 | 1.4 | 0.655 | 1.68 | 0.395 |
| H4 | recent | share_us | 6 | 149 | 97.1 | 220 | -0.312 | -1.07 | 0.505 | -0.573 | -1.07 | -0.00962 | -0.11 |
| H4 | recent | share_us | 30 | 149 | 92 | 43 | 0.338 | 0.671 | 0.512 | 0.237 | 0.298 | 0.453 | 0.758 |
| H4 | recent | share_us | 120 | 149 | 78.7 | 10 | 4.68 | 2.75 | 0.7 | 7.5 | 3.42 | 1.85 | 0.902 |

**What it shows.**

- Of 54 (timeframe, group, L) cells only 7 have |t| above 2 (about 3 would be expected by chance if the cells were independent, which they are not). Four are negative (D1 `fx_cross` L = 20: -0.67 A, t -2.43; D1 long `share_us` L = 20: -2.21 A, t -2.27 on 11 dates and 8 shares; D1 recent `share_uk` L = 60; H4 `fx_cross` L = 120: -1.63 A, t -2.17) and three positive (H4 long `index` L = 6: +0.118 A, t 2.26; H4 recent `etf_us` L = 120 and `share_us` L = 120, +4.68 A each, t 2.76 and 2.75, on 6 and 10 dates only). None of the 7 has |t| above 2 in both halves with the same sign.
- The cells with the most rebalance dates are the most reliable and show nothing: D1 `fx_major_minor` L = 5: +0.04 A, t 0.78 (1,073 dates); H4 `fx_major_minor` L = 6: +0.001 A, t 0.02 (4,992 dates); H4 `fx_cross` L = 6: -0.005 A, t -0.13 (3,042 dates). The one short-horizon cell with a sizeable t is H4 long `index` L = 6 (441 dates, 54% positive periods): +0.02 A in the first half of the dates (t 0.30) and +0.21 A in the second (t 2.76), so it rests on the second half. Longer horizons have 3 to 21 rebalance dates and their t statistics carry no weight.
- Across groups the sign is mixed. On D1 at L = 5, 11 of 12 groups have a spread within +/-0.2 A; at L = 20, 9 of 12 are negative (strongest `fx_cross`, negative in both halves). Two groups are positive at all three D1 horizons (long `index`, recent `share_us`), none of them with |t| above 1.3.

**For strategy design.** Ranking inside a group by past return and holding the top against the bottom shows no persistent advantage in this data, before costs; the nearest thing to a pattern is a mild reversal at 20 days on D1 in most groups, which is not significant cell by cell. Per-instrument momentum or mean-reversion ideas get no support from relative strength inside a group.

## Dispersion (D1, median pairwise same-day correlation of returns by calendar year)

`a5_dispersion_by_year.csv` has every year; the summary uses years with at least 5 instruments (those with at least 60 returns in the year). `median_corr` is the signed median over years of the yearly median over pairs, `median_abs_corr` the same for |corr| (FX pairs are quoted both ways, so the signed number is near zero for a group that is in fact tightly linked). Figure `figures/a5_dispersion_by_year.png`.

| track | group | years | first | last | n_instr_last | median_corr | median_abs_corr | lowest_year | highest_year |
|---|---|---|---|---|---|---|---|---|---|
| long | commodity | 3 | 2016 | 2018 | 10 | 0.191 | 0.197 | 0.161 | 0.231 |
| long | etf_us | 13 | 2006 | 2018 | 7 | 0.579 | 0.579 | 0.299 | 0.795 |
| long | fx_cross | 20 | 1999 | 2018 | 10 | 0.19 | 0.362 | -0.0342 | 0.289 |
| long | fx_exotic | 12 | 2007 | 2018 | 23 | 0.242 | 0.3 | 0.0968 | 0.674 |
| long | fx_major_minor | 20 | 1999 | 2018 | 18 | 0.0185 | 0.394 | -0.134 | 0.245 |
| long | index | 4 | 2015 | 2018 | 14 | 0.632 | 0.632 | 0.501 | 0.709 |
| long | share_us | 12 | 2007 | 2018 | 8 | 0.398 | 0.398 | 0.101 | 0.638 |
| recent | commodity | 5 | 2017 | 2021 | 12 | 0.097 | 0.097 | 0.083 | 0.143 |
| recent | crypto | 2 | 2020 | 2021 | 5 | 0.67 | 0.67 | 0.646 | 0.694 |
| recent | etf_us | 3 | 2019 | 2021 | 18 | 0.72 | 0.72 | 0.509 | 0.771 |
| recent | share_au | 2 | 2020 | 2021 | 33 | 0.307 | 0.307 | 0.196 | 0.418 |
| recent | share_de | 2 | 2020 | 2021 | 7 | 0.283 | 0.283 | 0.23 | 0.336 |
| recent | share_europe_other | 4 | 2018 | 2021 | 8 | 0.244 | 0.244 | 0.226 | 0.466 |
| recent | share_uk | 2 | 2020 | 2021 | 33 | 0.303 | 0.303 | 0.247 | 0.358 |
| recent | share_us | 3 | 2019 | 2021 | 273 | 0.336 | 0.336 | 0.191 | 0.351 |

**What it shows.** US ETFs, indices (2015 to 2018 only), crypto (5 instruments), recent-track US shares and long-track US shares behave much like one market (median pairwise correlation 0.3 to 0.7; recent-track US shares 0.34 in 2019, 0.35 in 2020 and 0.19 in 2021). `fx_major_minor` has a median |corr| of about 0.4 (signed near 0), `fx_cross` about 0.36 (signed 0.19), `fx_exotic` about 0.30 and commodities 0.1 to 0.2: the least "one market" groups. Dispersion is not constant over time: FX majors and minors reach a yearly median |corr| of 0.54 in 2008 and 0.29 in 2015.

**For strategy design.** Ten positions in an index group or in US shares behave as far fewer than ten independent positions (pairwise correlation 0.3 to 0.7); FX, crosses and commodities offer more diversification at group level. This matters for the portfolio open-risk cap and for guard rails such as "at least 60% of the group's instruments", which count correlated instruments as independent evidence.

**What is NOT shown (A5).** Lead-lag at M5 to M30 (only H1 was asked and run); lead-lag on the recent track; conditional lead-lag (after large moves, by session); costs, swap or trading of any ranking; relative strength by sector or across groups; confirmation or later periods; a significance test (counts are compared with the shifted control only, and pairs and windows overlap).

# Open points and decisions that the brief did not fix

(The first smoke runs, on 2 instruments per group and then on all data, went to a scratch run folder, not under `runs/`; one change followed them, item 12.)

1. A8 universe: H1 on both tracks (batch 1 used long only for H1) and no minimum group size, because the headline asks for `share_us` and only 3 long-track shares are H1-affordable (34 on the recent track). Both are shown as separate rows.
2. The `hourly_years` variant and the data-density table (limit 1) are additions; the primary variant is the brief's.
3. D-031 (1) start rule: D1 is clipped to start at the first calendar year in which the unit's H1 series has at least 1,000 bars (`common2.load_unit_d31`); where no year reaches 1,000 H1 bars the first bar's year is used (US500, ETCUSD and similar). H1 and H4 use batch 1's trim. D-031 (2) (entry timing on H4 / D1) is not used in descriptive studies.
4. Years of data (for breaks per year): sum over calendar years of (last bar minus first bar) in that year; for the hourly variant only the hourly years.
5. A gap with a missing or non-positive A (warm-up) is dropped; a gap of exactly 0 counts as a break with |gap| 0.
6. Jumped-stop share: positions = 2 x breaks (one long, one short each); the share of breaks with at least one side jumped is in the same table. Excess = |gap| - d over jumped positions.
7. Continuation: from the open of the first bar after the break to the close of the N-th bar (that bar counts as bar 1), A before the break, sign of the gap; threshold on |gap| above 0.5 A or 1 A; all windows by bar count, plus a "contiguous" column without further breaks; halves by the time of the first bar after the break within each instrument's discovery period.
8. Spread: "modal break hour" = the most frequent server hour of the first bar after a break, per instrument and per weekday of that bar, all classes pooled, at least 20 events; "first hour after" = that hour's bucket; "all-hours median" = `SpreadTable.overall` (n_days-weighted median of the bucket medians); a second-hour ratio is added; group value = median across instruments.
9. Lead-lag: log returns; k counted in joined bars; every bar t, overlapping windows; halves at the time midpoint of the joined series; at least 500 valid windows per half; "index" = the 10 long-track indices affordable on H1 (AUS200, FRA40, GER40, HK50, JPN225, NAS100, UK100, US2000, US30, US500); each unordered pair in both directions; AUDUSD and NZDUSD are in the FX-versus-EURUSD set and again versus gold and US500; the shifted control and the `hourly_years` variant are additions.
10. Relative strength: groups with at least 8 affordable instruments on the timeframe, both tracks; rebalance every L-th point of the group calendar starting at point L; thirds of n // 3 names; score and outcome divided by A at the rebalance bar; at least 8 participants; halves by rebalance time; no costs.
11. Dispersion: D1 only, log returns, pairs with at least 60 common returns in the year, `median_abs_corr` added, years with fewer than 5 instruments not read in the text.
12. **Group calendar rule changed once after a smoke run.** The first version kept every time stamp at which at least 8 instruments had a bar. In the smoke run the recent-track `share_us` H4 group then showed 14 participants on average out of 149, because sparse extra time stamps counted as rebalance points. The rule became "at least max(8, half of the instruments active in that calendar year)", applied to all groups, before the logged run. No relative-strength conclusion had been drawn from the smoke output.
13. The "-24" 24-hour copies and any other unflagged duplicate series stay in the groups (limit 4); excluding them would be a rule change.
14. Outputs: batch 1's `Ctx` writes into `p3_atlas/`; `common2.Ctx2` redirects tables and figures to `p3_atlas2/` and leaves batch 1 untouched.
15. Not written because outside the allowed folders: entries in `run_log.md` / `open_issues.md`. Worth logging there: limits 1, 4 and 5 (missing hourly bars of US500, GER40, AUS200 and three ETFs; unflagged "-24" duplicates).
