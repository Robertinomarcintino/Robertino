# s3o portfolio-level effects (programme v1.19 / v1.20) - findings

Footer: runs P3-0078, P3-0079 (L1), P3-0080 (L2), P3-0081, P3-0091 (L4), P3-0092 (L5), P3-0093 (L3) | data hash 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0 | cost model cm-mt5-0.1 | date ranges per run in the run records (L1 and L2 1987-01-01 .. 2018-12-31; L4 and L5 shares up to 2021-12-31 on the recent track; L3 2017-01-02 .. 2018-12-31); programme file SHA-256 08504ce65371c9332af927b4c3a7dc3bd42185452556ed965f6b45ce90c83114.

Counted variants: 64 definition x universe rows with a result (registry `reports/registry_stage3o.csv.gz`), plus 4 definitions listed as not run (universe with fewer than 10 instruments). Part-A passers: 0. Survivors under s3c: 0.

## What happened to the runs (read first)

- P3-0078 (L1) ran 12 of 30 definitions (fx_major_minor and fx_cross). The other 18 raised an error in my own code (a placeholder order volume of 0.01 lots is invalid for instruments whose minimum volume is 0.1 or 1.0: JPN225, Wheat, C.US) and were listed as errors, not hidden. The fix changes no rule and no number of the 12 definitions that had run. The 18 were rerun as P3-0079 with `--only`; every definition therefore counts once. Rows of P3-0078 stay in the registry.
- P3-0081 (L4) ran the 8 `share_us_recent` definitions; the 8 `share_us_long` definitions stopped in my statistics code (an account without any trade has no weekly series). Fixed (new test) and rerun as P3-0091 with `--only`. The fix is in the statistics only, no rule changed; because the P3-0091 run was started before the test was added and the new test failed once for a reason in the test (duplicate instrument names in a hand-made fixture), the run was made one step before the green suite; the suite is green now (see test list) and P3-0091 has no trades at all, which is what the rule N < 20 gives for 7 shares.
- Run IDs are P3-0078 and above, not P3-0080 and above: other agents' runs and mine were interleaved, the next free ID at the time of the first run was below 80 (reported to the lead).
- The `date_range` text in the notes of P3-0078 .. P3-0093 ends with the words 'long and recent tracks to 2025-11-30'; that sentence is wrong and meaningless, the dates before it are the real range of the data (the recent track's discovery ends 2021-12-31, the long track's 2018-12-31). No data from 2025-12-01 on was read. Corrected in the script for later runs.
- No definition had 90% or more of its orders declined for minimum volume (largest share 0.81), so no 100k account-size variant was run.

## Numbered decisions

1. Own sizing in the strategy at the fill: lots = floor(frac x equity / (5 Ad x value per price unit)), frac = min(0.5%, 4% / N), N = instruments of the universe with a valid signal at that rebalance (L5: 2 x number of pairs formed; L3: 0.5% for 2 A). The engine's risk caps are not used (H0 has no stop, which the caps count as infinite risk). Ad = ATR(20) of the decision bar. A fill whose lots round to zero is DECLINED and counted ('declined for minimum volume'); it is not rounded up.
2. H5 stop = fill -+ 5 Ad, set at the fill; a stopped position stays flat until the next rebalance. H0: no stop. Rebalance: the old position is closed at the next open and the new one opened at the same open, every period, also when the direction is unchanged (conservative on cost).
3. Weekly returns: ISO weeks ending Sunday from the daily marked equity, counted from the first week with a position; part of a week by the week's end date against the cell boundary of each universe (harness `cell_boundary`). Part A: mean > 0, t >= 3, >= 100 weeks, >= 60% of instruments with a positive total result; part B: mean > 0, t >= 2, >= 60%. Positive share over instruments with at least one ticket in that part, by ticket exit time.
4. Return per year = compound rate of the final balance over the years between the first and last bar of the universe. Maximum drawdown from the daily marked equity. Cost shares = cost / gross result and are 'n/a' when the gross result is not positive; absolute dollars are in the tables. Turnover = tickets per year. Zero-cost account: spread 0, commission none, financing 0, same orders (not counted).
5. D1 market orders: the specification's trading sessions are not applied on D1 (a D1 bar opens at 00:00 server time, before the first session second, so the engine would leave every market order waiting for ever). Fills are at the D1 bar's open by the stage-3 convention. No price or bar was changed. M15 (L3) keeps the sessions.
6. D-051 is applied in this module's own loader wrapper (`universe.py`), not in `harness.py`: on D1 for forex, index and commodity instruments the history starts after the last bar that moves by >= 10% and is reversed by at least half on the next bar; nothing is repaired. Table `tables/d051_moves.csv`: JPN225 starts 2008-02-12 (last jump bar 2008-02-11), FRA40 starts 2009-03-18 (jump bar 2009-03-17). Not applied to shares (the rule names forex, index, commodity).
7. Soybeans (roll gaps 2013-07-01 and 2014-07-07) is left out of L1 and L5. No other instrument showed that pattern in the roll check (`roll_check_NOT_LOGGED.md`, unlogged, descriptive; not used for any number here).
8. Universes are in `tables/universes.csv` (written before the first run, unchanged): one instrument per underlying, metals USD-quoted only (XAUUSD, XAGUSD, XPTUSD), USDX out of `index`, HK50 out of L3 (and out of L1 index / all_long because USDHKD has no discovery data), AUDNZD out of L1 forex (no NZD conversion series that starts early enough). L2 universe: 17 USD pairs. 'Left out' rows carry their reason.
9. L1: the direction is the sign of the close-to-close return over k bars at the last bar before the first bar of the month; a zero return is no position. Monthly period = calendar month of the bar's own server time. L2: log returns, the currency return of a pair quoted USDXXX is the inverse; top and bottom floor(N/3) with ties by (return, symbol); fewer than 3 valid currencies means no trade.
10. L4: decile = floor(N/10) of the shares with a valid signal; fewer than 20 valid shares means no trade that period (a decile of fewer than 2 shares is not defined by the programme), so `share_us_long` (7 shares) runs with no trades and is still counted. Ties by (return, symbol): bottom decile = first in ascending order, top = last. Weekly = ISO week, daily = every bar; (5,5) holds until the next week's rebalance. Condition: the 20-day standard deviation of the equal-weighted daily return of the universe above its 250-day median, taken at the decision day (false until 250 values exist).
11. L5: see the header of `pairs.py` (union-calendar periods of 250 + 125 days, 95% formation coverage, normalisation at the first common day, 20 pairs or 5 below 30 instruments, open > 2 sigma, close at zero crossing or the pair's last common day of the period, no new opening on that day, S4 closes for good at 4 sigma, no per-leg stop, an instrument may be in several pairs, each pair has its own positions). Commodity (6) and share_us_long (7) have fewer than 10 instruments: not run.
12. L3: see the header of `intraday.py` (sessions in server time, close-to-close returns, any missing needed bar means no trade, exit at the session's last bar close). The M15 universe is the long-track index cell without HK50: FRA40, NAS100, US2000, US30. Part A has fewer than 100 weeks in every L3 definition (2017-2018 only), so no L3 definition can pass part A on the programme's weeks rule.
13. Every definition on every universe counts toward N, including the 18 definitions that first failed on an error and the 8 with no trades.

## Universes

| effect | universe | in | out |
|---|---|---|---|
| L1 | all_long | 82 | 8 |
| L1 | commodity | 6 | 4 |
| L1 | fx_cross | 10 | 0 |
| L1 | fx_major_minor | 17 | 1 |
| L1 | index | 12 | 2 |
| L2 | fx_usd_pairs | 17 | 34 |
| L3 | index_m15 | 4 | 1 |
| L4 | share_us_long | 7 | 1 |
| L4 | share_us_recent | 262 | 11 |
| L5 | commodity | 6 | 4 |
| L5 | fx_cross | 10 | 0 |
| L5 | fx_major_minor | 17 | 1 |
| L5 | index | 12 | 2 |
| L5 | share_us_long | 7 | 1 |
| L5 | share_us_recent | 262 | 11 |

Full lists with reasons for the instruments left out: `research/p3_portfolio/tables/universes.csv`; start-date moves of D-051: `tables/d051_moves.csv`.


## L1 time-series momentum

Pooled over the 30 definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means -0.0059, median -0.0031, lowest -0.0354, highest 0.0107; definitions with a positive part-A mean: 12 of 30; with t >= 3: 0; part-A passers: 0; survivors: 0; expected part-A passers by chance (as stage 3 convention): see `counts` tables; definitions without any trade: 0. The same accounts at zero cost: mean of the part-A weekly means 0.0074, definitions with a positive part-A mean 25. Part-B weekly means: mean -0.0035, positive in 10.

| id | run | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | pos_share | ret_per_year | max_dd | spread_share | commission_share | financing_share | turnover_per_year | declined_share | zero_A_mean | zero_A_t | zero_ret_per_year | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1-fx_major_minor-k21-H5 | P3-0078 | 0.0074 | 1.19 | 1352 | 0.67 | 0.0032 | 0.599 | 314 | 0.58 | 0.71 | 0.333 | 6.55 | 0.0183 | 0.0431 | 0.391 | 34.7 | 0.73 | 0.0118 | 1.84 | 0.546 | False | False |
| L1-fx_major_minor-k21-H0 | P3-0078 | 0.0066 | 1.05 | 1352 | 0.67 | 0.0023 | 0.492 | 314 | 0.45 | 0.71 | 0.291 | 6.23 | 0.0195 | 0.0461 | 0.416 | 33.9 | 0.74 | 0.0117 | 1.81 | 0.535 | False | False |
| L1-fx_major_minor-k63-H5 | P3-0078 | 0.0107 | 1.59 | 1344 | 0.85 | -0.0037 | -0.51 | 314 | 0.33 | 0.64 | 0.4 | 6.54 | 0.0183 | 0.0417 | 0.329 | 37.2 | 0.71 | 0.0152 | 2.14 | 0.573 | False | False |
| L1-fx_major_minor-k63-H0 | P3-0078 | 0.0090 | 1.34 | 1344 | 0.69 | -0.0048 | -0.726 | 314 | 0.25 | 0.50 | 0.319 | 6.46 | 0.0198 | 0.046 | 0.365 | 34.5 | 0.73 | 0.0141 | 2.03 | 0.51 | False | False |
| L1-fx_major_minor-k252-H5 | P3-0078 | 0.0083 | 1.22 | 1296 | 0.50 | -0.0001 | -0.0192 | 314 | 0.58 | 0.50 | 0.322 | 8.36 | 0.0176 | 0.0398 | 0.409 | 32.9 | 0.73 | 0.0133 | 1.9 | 0.439 | False | False |
| L1-fx_major_minor-k252-H0 | P3-0078 | 0.0086 | 1.27 | 1296 | 0.58 | -0.0016 | -0.363 | 314 | 0.50 | 0.57 | 0.32 | 7.29 | 0.0176 | 0.0396 | 0.403 | 32.2 | 0.74 | 0.0148 | 2.05 | 0.447 | False | False |
| L1-fx_cross-k21-H5 | P3-0078 | -0.0119 | -1.52 | 996 | 0.50 | 0.0271 | 0.73 | 314 | 0.44 | 0.70 | -0.161 | 14.1 | 0.121 | 0.131 | 1.62 | 33.9 | 0.64 | 0.0019 | 0.228 | 0.548 | False | False |
| L1-fx_cross-k21-H0 | P3-0078 | -0.0124 | -1.5 | 996 | 0.50 | 0.0351 | 0.936 | 314 | 0.44 | 0.50 | -0.0877 | 14.3 | 0.086 | 0.092 | 1.2 | 34.4 | 0.64 | -0.0001 | -0.00878 | 0.561 | False | False |
| L1-fx_cross-k63-H5 | P3-0078 | -0.0052 | -0.642 | 996 | 0.56 | 0.0132 | 0.371 | 314 | 0.30 | 0.40 | -0.0721 | 10.2 | 0.0822 | 0.0868 | 1.12 | 37.2 | 0.61 | 0.0063 | 0.722 | 0.747 | False | False |
| L1-fx_cross-k63-H0 | P3-0078 | -0.0044 | -0.513 | 996 | 0.56 | 0.0024 | 0.0668 | 314 | 0.40 | 0.40 | -0.17 | 10.2 | 0.0993 | 0.105 | 1.47 | 37.3 | 0.61 | 0.0080 | 0.879 | 0.704 | False | False |
| L1-fx_cross-k252-H5 | P3-0078 | -0.0018 | -0.219 | 996 | 0.33 | -0.0059 | -0.167 | 314 | 0.10 | 0.30 | -0.17 | 12 | 0.122 | 0.127 | 1.55 | 37.4 | 0.59 | 0.0123 | 1.3 | 0.671 | False | False |
| L1-fx_cross-k252-H0 | P3-0078 | -0.0018 | -0.208 | 996 | 0.33 | -0.0072 | -0.191 | 314 | 0.20 | 0.30 | -0.19 | 10.7 | 0.112 | 0.116 | 1.59 | 36.9 | 0.60 | 0.0151 | 1.52 | 0.666 | False | False |
| L1-index-k21-H5 | P3-0079 | -0.0354 | -2.58 | 330 | 0.12 | -0.0286 | -1.68 | 184 | 0.00 | 0.11 | -1.55 | 16.9 | n/a | n/a | n/a | 41.2 | 0.63 | -0.0192 | -1.38 | -0.776 | False | False |
| L1-index-k21-H0 | P3-0079 | -0.0258 | -1.84 | 330 | 0.25 | -0.0334 | -1.78 | 184 | 0.00 | 0.22 | -1.34 | 14.6 | n/a | n/a | n/a | 42.1 | 0.62 | -0.0120 | -0.83 | -0.586 | False | False |
| L1-index-k63-H5 | P3-0079 | -0.0205 | -1.3 | 322 | 0.38 | -0.0117 | -0.589 | 184 | 0.29 | 0.33 | -0.81 | 13.3 | 3.82 | 0 | 38.5 | 42 | 0.62 | 0.0038 | 0.226 | 0.152 | False | False |
| L1-index-k63-H0 | P3-0079 | -0.0064 | -0.391 | 322 | 0.38 | -0.0171 | -0.774 | 184 | 0.43 | 0.33 | -0.493 | 10.6 | 0.203 | 0 | 2.18 | 43.2 | 0.61 | 0.0146 | 0.85 | 0.392 | False | False |
| L1-index-k252-H5 | P3-0079 | -0.0124 | -0.725 | 287 | 0.38 | -0.0152 | -0.697 | 184 | 0.29 | 0.44 | -0.597 | 9.36 | 0.282 | 0 | 3.27 | 38.9 | 0.61 | 0.0073 | 0.41 | 0.159 | False | False |
| L1-index-k252-H0 | P3-0079 | 0.0035 | 0.182 | 287 | 0.50 | -0.0223 | -0.846 | 184 | 0.29 | 0.44 | -0.306 | 6.49 | 0.116 | 0 | 1.46 | 39.8 | 0.60 | 0.0294 | 1.44 | 0.741 | False | False |
| L1-commodity-k21-H5 | P3-0079 | -0.0175 | -4.31 | 722 | 0.00 | -0.0073 | -0.727 | 314 | 0.67 | 0.50 | -0.748 | 14.3 | n/a | n/a | n/a | 12.5 | 0.63 | 0.0011 | 0.256 | -0.0667 | False | False |
| L1-commodity-k21-H0 | P3-0079 | -0.0169 | -4.06 | 722 | 0.00 | -0.0050 | -0.466 | 314 | 0.67 | 0.50 | -0.691 | 13.1 | n/a | n/a | n/a | 12.5 | 0.63 | 0.0012 | 0.272 | -0.0652 | False | False |
| L1-commodity-k63-H5 | P3-0079 | -0.0171 | -4.5 | 713 | 0.00 | 0.0052 | 0.49 | 314 | 0.67 | 0.50 | -0.53 | 14.6 | 0.424 | 0 | 8.71 | 12.2 | 0.64 | -0.0006 | -0.161 | 0.0639 | False | False |
| L1-commodity-k63-H0 | P3-0079 | -0.0167 | -4.15 | 713 | 0.00 | 0.0077 | 0.698 | 314 | 0.67 | 0.50 | -0.479 | 14.1 | 0.324 | 0 | 6.33 | 12.2 | 0.64 | -0.0009 | -0.225 | 0.0587 | False | False |
| L1-commodity-k252-H5 | P3-0079 | -0.0194 | -5.37 | 678 | 0.00 | 0.0036 | 0.351 | 314 | 0.33 | 0.25 | -0.604 | 13.6 | 0.1 | 0 | 3.45 | 10.9 | 0.65 | 0.0055 | 1.51 | 0.264 | False | False |
| L1-commodity-k252-H0 | P3-0079 | -0.0184 | -4.74 | 678 | 0.00 | 0.0077 | 0.691 | 314 | 0.67 | 0.50 | -0.506 | 13.4 | 0.0812 | 0 | 2.57 | 11.1 | 0.65 | 0.0058 | 1.5 | 0.276 | False | False |
| L1-all_long-k21-H5 | P3-0079 | 0.0009 | 0.23 | 1352 | 0.52 | -0.0131 | -2.58 | 314 | 0.20 | 0.39 | -0.0955 | 8.75 | 0.352 | 0.312 | 1.14 | 75.3 | 0.81 | 0.0097 | 2.42 | 0.372 | False | False |
| L1-all_long-k21-H0 | P3-0079 | -0.0010 | -0.252 | 1352 | 0.57 | -0.0127 | -2.4 | 314 | 0.21 | 0.43 | -0.171 | 8.14 | 0.546 | 0.484 | 1.81 | 74.3 | 0.81 | 0.0071 | 1.77 | 0.264 | False | False |
| L1-all_long-k63-H5 | P3-0079 | 0.0051 | 1.22 | 1344 | 0.58 | -0.0110 | -2.14 | 314 | 0.25 | 0.53 | 0.0993 | 7.61 | 0.171 | 0.153 | 0.619 | 76.1 | 0.81 | 0.0114 | 2.7 | 0.451 | False | False |
| L1-all_long-k63-H0 | P3-0079 | 0.0047 | 1.13 | 1344 | 0.60 | -0.0100 | -1.82 | 314 | 0.25 | 0.47 | 0.0946 | 6.08 | 0.17 | 0.152 | 0.628 | 75.6 | 0.81 | 0.0120 | 2.81 | 0.491 | False | False |
| L1-all_long-k252-H5 | P3-0079 | 0.0005 | 0.122 | 1296 | 0.33 | -0.0012 | -0.206 | 314 | 0.50 | 0.43 | 0.00362 | 5.26 | 0.179 | 0.163 | 0.828 | 70.3 | 0.81 | 0.0088 | 2.16 | 0.441 | False | False |
| L1-all_long-k252-H0 | P3-0079 | 0.0021 | 0.51 | 1296 | 0.38 | -0.0009 | -0.153 | 314 | 0.39 | 0.37 | 0.0707 | 4.23 | 0.147 | 0.134 | 0.709 | 70.4 | 0.81 | 0.0113 | 2.66 | 0.55 | False | False |

Costs and size (US dollars on the 10,000 account; gross = before spread, commission and financing):

| id | tickets | orders | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | stop_outs |
|---|---|---|---|---|---|---|---|---|---|
| L1-fx_major_minor-k21-H5 | 1110 | 4137 | 1981 | 36 | 85 | 774 | 1122 | 1902 | 0 |
| L1-fx_major_minor-k21-H0 | 1086 | 4137 | 1807 | 35 | 83 | 751 | 973 | 1860 | 0 |
| L1-fx_major_minor-k63-H5 | 1190 | 4114 | 2168 | 40 | 90 | 714 | 1363 | 2004 | 0 |
| L1-fx_major_minor-k63-H0 | 1105 | 4114 | 1822 | 36 | 84 | 664 | 1074 | 1766 | 0 |
| L1-fx_major_minor-k252-H5 | 1052 | 3965 | 1966 | 35 | 78 | 804 | 1084 | 1505 | 0 |
| L1-fx_major_minor-k252-H0 | 1031 | 3965 | 1928 | 34 | 76 | 777 | 1075 | 1533 | 0 |
| L1-fx_cross-k21-H5 | 912 | 2562 | 561 | 68 | 74 | 911 | -423 | 1581 | 0 |
| L1-fx_cross-k21-H0 | 925 | 2562 | 810 | 70 | 74 | 968 | -233 | 1620 | 0 |
| L1-fx_cross-k63-H5 | 998 | 2550 | 930 | 76 | 81 | 1041 | -192 | 2212 | 0 |
| L1-fx_cross-k63-H0 | 1003 | 2550 | 782 | 78 | 82 | 1147 | -447 | 2075 | 0 |
| L1-fx_cross-k252-H5 | 1005 | 2461 | 656 | 80 | 83 | 1019 | -446 | 1967 | 0 |
| L1-fx_cross-k252-H0 | 991 | 2461 | 703 | 79 | 81 | 1120 | -498 | 1953 | 0 |
| L1-index-k21-H5 | 453 | 1229 | -910 | 83 | 0 | 663 | -1572 | -820 | 0 |
| L1-index-k21-H0 | 463 | 1229 | -634 | 86 | 0 | 743 | -1378 | -625 | 0 |
| L1-index-k63-H5 | 461 | 1203 | 23 | 87 | 0 | 877 | -855 | 169 | 0 |
| L1-index-k63-H0 | 475 | 1203 | 447 | 91 | 0 | 976 | -529 | 439 | 0 |
| L1-index-k252-H5 | 427 | 1101 | 281 | 79 | 0 | 917 | -637 | 176 | 0 |
| L1-index-k252-H0 | 437 | 1101 | 715 | 83 | 0 | 1047 | -331 | 844 | 0 |
| L1-commodity-k21-H5 | 250 | 683 | -148 | 57 | 0 | 1244 | -1393 | -132 | 0 |
| L1-commodity-k21-H0 | 250 | 683 | -81 | 57 | 0 | 1212 | -1294 | -129 | 0 |
| L1-commodity-k63-H5 | 243 | 670 | 131 | 55 | 0 | 1139 | -1008 | 129 | 0 |
| L1-commodity-k63-H0 | 243 | 670 | 172 | 56 | 0 | 1087 | -915 | 118 | 0 |
| L1-commodity-k252-H5 | 218 | 625 | 466 | 47 | 0 | 1607 | -1141 | 541 | 0 |
| L1-commodity-k252-H0 | 221 | 625 | 613 | 50 | 0 | 1577 | -964 | 567 | 0 |
| L1-all_long-k21-H5 | 2408 | 12755 | 662 | 233 | 207 | 756 | -301 | 1261 | 0 |
| L1-all_long-k21-H0 | 2378 | 12755 | 413 | 225 | 200 | 747 | -534 | 879 | 0 |
| L1-all_long-k63-H5 | 2436 | 12604 | 1415 | 242 | 217 | 876 | 323 | 1550 | 0 |
| L1-all_long-k63-H0 | 2418 | 12604 | 1399 | 238 | 213 | 879 | 307 | 1697 | 0 |
| L1-all_long-k252-H5 | 2248 | 11911 | 1178 | 210 | 192 | 975 | 12 | 1511 | 0 |
| L1-all_long-k252-H0 | 2253 | 11911 | 1451 | 213 | 194 | 1028 | 229 | 1918 | 0 |

## L2 currency cross-section

Pooled over the 6 definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means -0.0038, median -0.0037, lowest -0.0087, highest -0.0002; definitions with a positive part-A mean: 0 of 6; with t >= 3: 0; part-A passers: 0; survivors: 0; expected part-A passers by chance (as stage 3 convention): see `counts` tables; definitions without any trade: 0. The same accounts at zero cost: mean of the part-A weekly means -0.0003, definitions with a positive part-A mean 4. Part-B weekly means: mean -0.0096, positive in 0.

| id | run | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | pos_share | ret_per_year | max_dd | spread_share | commission_share | financing_share | turnover_per_year | declined_share | zero_A_mean | zero_A_t | zero_ret_per_year | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2-fx_usd_pairs-k21-H5 | P3-0080 | -0.0051 | -1.29 | 1244 | 0.36 | -0.0050 | -1.07 | 314 | 0.42 | 0.36 | -0.252 | 8.88 | n/a | n/a | n/a | 17.8 | 0.71 | -0.0011 | -0.264 | 0.0113 | False | False |
| L2-fx_usd_pairs-k21-H0 | P3-0080 | -0.0087 | -2.13 | 1244 | 0.18 | -0.0082 | -1.66 | 314 | 0.25 | 0.29 | -0.423 | 13.4 | n/a | n/a | n/a | 16.8 | 0.73 | -0.0037 | -0.903 | -0.146 | False | False |
| L2-fx_usd_pairs-k63-H5 | P3-0080 | -0.0002 | -0.0399 | 1239 | 0.36 | -0.0047 | -1.01 | 314 | 0.36 | 0.43 | -0.0575 | 7.91 | 0.206 | 0.109 | 1.34 | 17.9 | 0.71 | 0.0016 | 0.356 | 0.0576 | False | False |
| L2-fx_usd_pairs-k63-H0 | P3-0080 | -0.0014 | -0.312 | 1239 | 0.36 | -0.0083 | -1.69 | 314 | 0.45 | 0.36 | -0.138 | 8.2 | 0.479 | 0.255 | 3.25 | 17.7 | 0.71 | 0.0010 | 0.218 | 0.0215 | False | False |
| L2-fx_usd_pairs-k252-H5 | P3-0080 | -0.0034 | -0.827 | 1200 | 0.60 | -0.0139 | -3.49 | 314 | 0.27 | 0.43 | -0.269 | 11.2 | n/a | n/a | n/a | 17.8 | 0.70 | 0.0003 | 0.0731 | -0.0664 | False | False |
| L2-fx_usd_pairs-k252-H0 | P3-0080 | -0.0039 | -0.924 | 1200 | 0.50 | -0.0175 | -3.97 | 314 | 0.20 | 0.38 | -0.323 | 12.7 | n/a | n/a | n/a | 17.6 | 0.70 | 0.0003 | 0.0724 | -0.0908 | False | False |

Costs and size (US dollars on the 10,000 account; gross = before spread, commission and financing):

| id | tickets | orders | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | stop_outs |
|---|---|---|---|---|---|---|---|---|---|
| L2-fx_usd_pairs-k21-H5 | 569 | 1970 | -149 | 81 | 45 | 580 | -774 | 36 | 0 |
| L2-fx_usd_pairs-k21-H0 | 537 | 1970 | -663 | 71 | 42 | 561 | -1267 | -458 | 0 |
| L2-fx_usd_pairs-k63-H5 | 574 | 1954 | 410 | 85 | 45 | 547 | -182 | 186 | 0 |
| L2-fx_usd_pairs-k63-H0 | 566 | 1954 | 173 | 83 | 44 | 562 | -433 | 69 | 0 |
| L2-fx_usd_pairs-k252-H5 | 568 | 1866 | -161 | 73 | 45 | 619 | -825 | -210 | 0 |
| L2-fx_usd_pairs-k252-H0 | 564 | 1866 | -283 | 71 | 45 | 655 | -983 | -286 | 0 |

## L4 short-term reversal in shares

Pooled over the 16 definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means -0.0165, median -0.0099, lowest -0.0481, highest 0.0007; definitions with a positive part-A mean: 1 of 16; with t >= 3: 0; part-A passers: 0; survivors: 0; expected part-A passers by chance (as stage 3 convention): see `counts` tables; definitions without any trade: 8. The same accounts at zero cost: mean of the part-A weekly means 0.0019, definitions with a positive part-A mean 7. Part-B weekly means: mean -0.0108, positive in 1.

| id | run | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | pos_share | ret_per_year | max_dd | spread_share | commission_share | financing_share | turnover_per_year | declined_share | zero_A_mean | zero_A_t | zero_ret_per_year | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L4-share_us_recent-f5h5-always-H5 | P3-0081 | -0.0072 | -0.966 | 73 | 0.45 | -0.0097 | -1.2 | 27 | 0.40 | 0.44 | -0.136 | 0.89 | n/a | n/a | n/a | 395 | 0.38 | 0.0039 | 0.525 | 0.0363 | False | False |
| L4-share_us_recent-f5h5-always-H0 | P3-0081 | -0.0091 | -1.02 | 73 | 0.46 | -0.0094 | -1.17 | 27 | 0.40 | 0.45 | -0.158 | 1.02 | n/a | n/a | n/a | 394 | 0.38 | 0.0021 | 0.231 | 0.0143 | False | False |
| L4-share_us_recent-f5h5-vol-H5 | P3-0081 | -0.0001 | -0.0215 | 67 | 0.54 | -0.0001 | -0.0348 | 27 | 0.50 | 0.50 | -0.00155 | 0.361 | 1.32 | 0.855 | 0.239 | 93.1 | 0.34 | 0.0026 | 0.712 | 0.0379 | False | False |
| L4-share_us_recent-f5h5-vol-H0 | P3-0081 | 0.0007 | 0.185 | 67 | 0.55 | 0.0000 | 0.000996 | 27 | 0.50 | 0.51 | 0.00748 | 0.357 | 0.855 | 0.552 | 0.155 | 93.1 | 0.34 | 0.0034 | 0.932 | 0.0475 | False | False |
| L4-share_us_recent-f1h1-always-H5 | P3-0081 | -0.0471 | -6.18 | 74 | 0.37 | -0.0255 | -3.5 | 27 | 0.34 | 0.31 | -0.713 | 4.18 | n/a | n/a | n/a | 1.92e+03 | 0.38 | 0.0006 | 0.0826 | 0.021 | False | False |
| L4-share_us_recent-f1h1-always-H0 | P3-0081 | -0.0481 | -6.01 | 74 | 0.37 | -0.0254 | -3.53 | 27 | 0.35 | 0.31 | -0.726 | 4.25 | n/a | n/a | n/a | 1.92e+03 | 0.38 | -0.0002 | -0.0209 | 0.0115 | False | False |
| L4-share_us_recent-f1h1-vol-H5 | P3-0081 | -0.0106 | -2.59 | 68 | 0.36 | -0.0083 | -2.3 | 27 | 0.35 | 0.32 | -0.162 | 0.942 | n/a | n/a | n/a | 470 | 0.35 | 0.0015 | 0.406 | 0.0161 | False | False |
| L4-share_us_recent-f1h1-vol-H0 | P3-0081 | -0.0106 | -2.59 | 68 | 0.36 | -0.0083 | -2.3 | 27 | 0.35 | 0.32 | -0.162 | 0.942 | n/a | n/a | n/a | 470 | 0.35 | 0.0015 | 0.406 | 0.0161 | False | False |
| L4-share_us_long-f5h5-always-H5 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f5h5-always-H0 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f5h5-vol-H5 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f5h5-vol-H0 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f1h1-always-H5 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f1h1-always-H0 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f1h1-vol-H5 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |
| L4-share_us_long-f1h1-vol-H0 | P3-0091 | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | 0 | 0 | n/a | n/a | n/a | 0 | 0.00 | n/a | n/a | 0 | False | False |

Costs and size (US dollars on the 10,000 account; gross = before spread, commission and financing):

| id | tickets | orders | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | stop_outs |
|---|---|---|---|---|---|---|---|---|---|
| L4-share_us_recent-f5h5-always-H5 | 2305 | 3700 | -33 | 54 | 34 | 12 | -79 | 21 | 0 |
| L4-share_us_recent-f5h5-always-H0 | 2301 | 3700 | -45 | 54 | 34 | 12 | -92 | 8 | 0 |
| L4-share_us_recent-f5h5-vol-H5 | 543 | 820 | 10 | 13 | 8 | 2 | -1 | 22 | 0 |
| L4-share_us_recent-f5h5-vol-H0 | 543 | 820 | 15 | 13 | 8 | 2 | 4 | 28 | 0 |
| L4-share_us_recent-f1h1-always-H5 | 11217 | 18046 | -239 | 255 | 159 | 12 | -409 | 12 | 0 |
| L4-share_us_recent-f1h1-always-H0 | 11214 | 18046 | -246 | 255 | 159 | 12 | -416 | 7 | 0 |
| L4-share_us_recent-f1h1-vol-H5 | 2741 | 4238 | -52 | 62 | 40 | 2 | -94 | 9 | 0 |
| L4-share_us_recent-f1h1-vol-H0 | 2741 | 4238 | -52 | 62 | 40 | 2 | -94 | 9 | 0 |
| L4-share_us_long-f5h5-always-H5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f5h5-always-H0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f5h5-vol-H5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f5h5-vol-H0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f1h1-always-H5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f1h1-always-H0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f1h1-vol-H5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L4-share_us_long-f1h1-vol-H0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## L5 pairs

Pooled over the 8 definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means -0.0120, median -0.0070, lowest -0.0365, highest 0.0017; definitions with a positive part-A mean: 1 of 8; with t >= 3: 0; part-A passers: 0; survivors: 0; expected part-A passers by chance (as stage 3 convention): see `counts` tables; definitions without any trade: 0. The same accounts at zero cost: mean of the part-A weekly means -0.0088, definitions with a positive part-A mean 3. Part-B weekly means: mean -0.0040, positive in 5.

| id | run | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | pos_share | ret_per_year | max_dd | spread_share | commission_share | financing_share | turnover_per_year | declined_share | zero_A_mean | zero_A_t | zero_ret_per_year | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L5-fx_major_minor-S4 | P3-0092 | -0.0068 | -2 | 1281 | 0.22 | 0.0019 | 0.352 | 314 | 0.55 | 0.31 | -0.258 | 11.2 | n/a | n/a | n/a | 5.5 | 0.66 | -0.0034 | -0.989 | -0.12 | False | False |
| L5-fx_major_minor-S0 | P3-0092 | -0.0095 | -2.01 | 1281 | 0.33 | 0.0047 | 0.652 | 314 | 0.73 | 0.54 | -0.338 | 16.2 | n/a | n/a | n/a | 5.34 | 0.68 | -0.0056 | -1.16 | -0.155 | False | False |
| L5-fx_cross-S4 | P3-0092 | 0.0017 | 0.486 | 930 | 0.67 | 0.0102 | 1.24 | 314 | 0.67 | 0.89 | 0.175 | 2.89 | 0.0152 | 0.0169 | 0.421 | 7 | 0.61 | 0.0031 | 0.857 | 0.245 | False | False |
| L5-fx_cross-S0 | P3-0092 | -0.0015 | -0.305 | 930 | 0.50 | 0.0053 | 0.575 | 314 | 0.67 | 0.67 | 0.003 | 6.87 | 0.018 | 0.0204 | 0.968 | 7.07 | 0.63 | 0.0025 | 0.492 | 0.269 | False | False |
| L5-index-S4 | P3-0092 | -0.0016 | -0.24 | 282 | 0.50 | 0.0012 | 0.114 | 184 | 0.50 | 0.38 | -0.024 | 2.54 | 0.108 | 0 | 1.14 | 9.1 | 0.47 | 0.0008 | 0.119 | 0.129 | False | False |
| L5-index-S0 | P3-0092 | -0.0072 | -0.929 | 282 | 0.50 | -0.0089 | -0.722 | 184 | 0.38 | 0.25 | -0.337 | 4.92 | n/a | n/a | n/a | 9.56 | 0.46 | -0.0054 | -0.668 | -0.0873 | False | False |
| L5-share_us_recent-S4 | P3-0092 | -0.0365 | -2.02 | 67 | 0.31 | -0.0142 | -1.55 | 27 | 0.38 | 0.36 | -0.485 | 3.09 | n/a | n/a | n/a | 7.2 | 0.00 | -0.0328 | -1.82 | -0.43 | False | False |
| L5-share_us_recent-S0 | P3-0092 | -0.0345 | -0.989 | 67 | 0.50 | -0.0323 | -2.51 | 27 | 0.35 | 0.40 | -0.549 | 3.68 | n/a | n/a | n/a | 7.54 | 0.00 | -0.0298 | -0.835 | -0.465 | False | False |

Costs and size (US dollars on the 10,000 account; gross = before spread, commission and financing):

| id | tickets | orders | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | stop_outs |
|---|---|---|---|---|---|---|---|---|---|
| L5-fx_major_minor-S4 | 176 | 522 | -562 | 5 | 13 | 220 | -795 | -376 | 0 |
| L5-fx_major_minor-S0 | 171 | 542 | -656 | 6 | 12 | 359 | -1027 | -486 | 0 |
| L5-fx_cross-S4 | 188 | 476 | 856 | 13 | 14 | 360 | 481 | 679 | 0 |
| L5-fx_cross-S0 | 190 | 518 | 721 | 13 | 15 | 698 | 8 | 749 | 0 |
| L5-index-S4 | 100 | 188 | 184 | 20 | 0 | 211 | -26 | 142 | 0 |
| L5-index-S0 | 105 | 196 | -102 | 21 | 0 | 262 | -364 | -95 | 0 |
| L5-share_us_recent-S4 | 42 | 42 | -255 | 7 | 2 | 22 | -280 | -248 | 0 |
| L5-share_us_recent-S0 | 44 | 44 | -270 | 7 | 2 | 44 | -316 | -268 | 0 |

Not run (listed, not counted):

| id | error |
|---|---|
| L5-commodity-S4 | NOT RUN (v1.20): universe has 6 instruments, fewer than 10 |
| L5-commodity-S0 | NOT RUN (v1.20): universe has 6 instruments, fewer than 10 |
| L5-share_us_long-S4 | NOT RUN (v1.20): universe has 7 instruments, fewer than 10 |
| L5-share_us_long-S0 | NOT RUN (v1.20): universe has 7 instruments, fewer than 10 |

## L3 intraday momentum in indices (M15)

Pooled over the 4 definitions of this effect (weekly returns in percent of equity, part A): mean of the weekly means -0.6832, median -0.6789, lowest -0.8711, highest -0.5039; definitions with a positive part-A mean: 0 of 4; with t >= 3: 0; part-A passers: 0; survivors: 0; expected part-A passers by chance (as stage 3 convention): see `counts` tables; definitions without any trade: 0. The same accounts at zero cost: mean of the part-A weekly means -0.2151, definitions with a positive part-A mean 0. Part-B weekly means: mean -0.3622, positive in 0.

| id | run | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | pos_share | ret_per_year | max_dd | spread_share | commission_share | financing_share | turnover_per_year | declined_share | zero_A_mean | zero_A_t | zero_ret_per_year | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L3-index_m15-P1-H2 | P3-0093 | -0.8711 | -4.6 | 49 | 0.00 | -0.5243 | -2.37 | 36 | 0.00 | 0.00 | -26.9 | 48.5 | n/a | n/a | n/a | 764 | 0.00 | -0.2681 | -1.37 | -7.75 | False | False |
| L3-index_m15-P1-H0 | P3-0093 | -0.8454 | -4.28 | 49 | 0.00 | -0.5492 | -2.43 | 36 | 0.00 | 0.00 | -26.8 | 48.3 | n/a | n/a | n/a | 764 | 0.00 | -0.2185 | -1.09 | -7.24 | False | False |
| L3-index_m15-P2-H2 | P3-0093 | -0.5124 | -3.06 | 49 | 0.00 | -0.1576 | -1.19 | 36 | 0.00 | 0.00 | -14.5 | 30.2 | n/a | n/a | n/a | 392 | 0.00 | -0.1872 | -1.13 | -3.66 | False | False |
| L3-index_m15-P2-H0 | P3-0093 | -0.5039 | -2.93 | 49 | 0.00 | -0.2177 | -1.5 | 36 | 0.00 | 0.00 | -15.3 | 31.2 | n/a | n/a | n/a | 392 | 0.00 | -0.1866 | -1.12 | -4.47 | False | False |

Costs and size (US dollars on the 10,000 account; gross = before spread, commission and financing):

| id | tickets | orders | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | stop_outs |
|---|---|---|---|---|---|---|---|---|---|
| L3-index_m15-P1-H2 | 1524 | 1524 | -4650 | 3466 | 0 | 0 | -4650 | -1486 | 0 |
| L3-index_m15-P1-H0 | 1524 | 1524 | -4633 | 3445 | 0 | 0 | -4633 | -1392 | 0 |
| L3-index_m15-P2-H2 | 782 | 782 | -2687 | 1980 | 0 | 0 | -2687 | -716 | 0 |
| L3-index_m15-P2-H0 | 782 | 782 | -2817 | 1961 | 0 | 0 | -2817 | -872 | 0 |

## Part-A passers and survivors

None. No definition passed part A (mean > 0, t >= 3, >= 100 weeks, >= 60% of instruments positive), so there is no survivor, and no per-year or per-instrument table has to be printed for a passer. The per-year returns and the per-instrument results of every definition are in the run tables (`*_per_year.csv.gz`, `*_per_instrument.csv.gz`).

## Tests

`research/tests/test_p3_portfolio.py`: sizing rule (5 Ad move loses min(0.5%, 4%/N)), H5 stop and no re-entry before the next rebalance, no stop in H0, financing on held positions, D-051 (threshold and history start), L2 sign convention and thirds, L4 deciles with ties and N < 20, L4 condition, L5 pair selection from the formation window only and open / close / stop thresholds in formation sigma, L5 leg sizing, L3 session times, direction rule, missing bars and the FRA40 session, twin series (no look-ahead) for L1, L2, L4, L5, L3, minimum volume above 0.01, a definition without trades.


## Open items (nothing decided here)

- Shares: close-to-close moves of 40% or more exist in `share_us_recent` that look like unadjusted splits (CSX 2021-06-29 -67%, ISRG 2021-10-05 -66%, EVRG 2021-05-20 -41%) next to real moves (GME January 2021, March 2020); list in `share_jump_check_NOT_LOGGED.md` (unlogged, descriptive). L4 and L5 on `share_us_recent` use the series as the loader gives them. A D-051-like rule for shares is a rule change and needs the lead.
- A weekly-return count of part A below 100 weeks (L3, L4 and L5 share_us_recent) is a property of the data span, reported as it is.
