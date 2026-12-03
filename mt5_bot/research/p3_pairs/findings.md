# s3r named pairs (programme v1.22) - findings

Footer: runs P3-0094 (part 1, descriptive, not counted) and P3-0095 (part 2, counted) | data hash 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0 | cost model cm-mt5-0.1 | D1 discovery bars of the tracks (long to 2018-12-31, recent to 2021-12-31) | programme SHA-256 fc733dabc1b94ab5c4228eb3676a8d49cd9532caaa25ef97770ccc2077681725

Part 2: 6 definitions run (counted toward N), 2 not run; part-A passers 0, survivors 0. Registry `reports/registry_stage3r.csv.gz` (6 rows).

## Numbered decisions (written before the full run)

1. Spread s = ln(close 1) - ln(close 2) on COMMON days only (days on which both instruments have a D1 bar). z_k = (s_k - mean(s_{k-n..k-1})) / sd(s_{k-n..k-1}); sample standard deviation (ddof 1); the
    current value is not in the window; z is undefined (no signal) until n previous values exist or when the window sd is zero (below 1e-12: floating-point noise of an exactly constant spread).
 2. Events are decided at the close of common day k and filled at the NEXT open of each leg (engine convention, as s3o); 'open at the close' is read as 'decide at the close'.
 3. Open (part 2): flat, armed, |z_{k-1}| <= 2 < |z_k| (a crossing from inside), and |z_k| < 4 (a jump straight beyond 4 is not opened: the relation is already broken). z > 0: sell leg 1 and buy
    leg 2; z < 0 the reverse. Armed: True at the start, False after an opening, True again at the first common day with |z| < 1 (strictly).
 4. Close at the first common day after the opening with |z| >= 4 (stop), else z at zero or across zero (sign differs from the opening side or z = 0), else when 60 common days have passed since the opening day.
    The checks are in this order. A position still open on the last common day is closed by the engine at the last bar of the data.
 5. Sizing: notional per leg N = 0.5% x equity / (2 x sd of the window): a move of z from 2 to 4 is a move of 2 sd of the log spread, which loses N x 2 sd on equal-notional legs. The equity is that at the decision
    close, lots = floor(N / (close x value per price unit)) per leg, each leg rounded down on its own; if either leg rounds to zero the pair is not opened (declined for minimum volume, counted).
 6. Part 1 uses the same z, the same fills and the same exit rules as part 2 but every crossing counts (no armed rule, no overlap rule), and a time exit after 60 bars is reported as 'timeout'.
 7. Track and boundary: a pair is on the 'recent' track when one of its instruments exists only on the recent track (SpotBrent, XPDUSD), else on the 'long' track. A definition (n x group) is on the 'recent' track
    when any of its pairs is; its boundary is the s3a boundary of that track from the bar times of the instruments of the definition (harness cell_boundary). Part 1 uses the boundary of each pair's own track
    and the pair's own instruments.
 8. A pair whose instrument has no usable D1 discovery history or conversion series is left out with the reason; no other symbol is substituted.

9. Energy (SpotBrent-SpotCrude) is left out: SpotBrent exists only on the recent track (D1 from 2018-01-02) and D-051 moves its start to 2019-09-17 (last reverting-jump bar 2019-09-16); SpotCrude's discovery data end 2018-12-31, so the pair has no common day. Both energy definitions (n 60 and 120) are therefore not run and not counted: 6 of the 8 definitions ran. Nothing was substituted.
10. Judging uses the s3o `account` figures: the 60% rule counts instruments (symbols) with a positive result in the part; per-pair results are reported next to it. Metals have no established commission (the specification says 'not set'): the engine charges 0 for them, so metal costs are spread and financing only (stated, not repaired).
11. Not modelled, stated with the result: dividends on short share CFDs (no shares run), changes of financing rates over time (today's specification rates for the whole history).

## Pairs

Left out or not run:

| group | pair | reason | id |
|---|---|---|---|
| energy | SpotBrent-SpotCrude | 0 common days after D-046/D-051 (fewer than 200): no usable history | n/a |
| n/a | n/a | no pair of the group has a common D1 discovery history (see pairs_left_out) | S3R-n60-energy |
| n/a | n/a | no pair of the group has a common D1 discovery history (see pairs_left_out) | S3R-n120-energy |

Not run yet (share price-jump rule of I-025 missing): KO.US-PEP.US, V.US-MA.US, XOM.US-CVX.US, HD.US-LOW.US, JPM.US-BAC.US, GOOG.US-GOOGL.US.

D-051 start-date moves of this module's instruments:

| universe | symbol | group | last_jump_date | new_start |
|---|---|---|---|---|
| pairs_long | FRA40 | index | 2009-03-17 | 2009-03-18 |
| pairs_recent | SpotBrent | commodity | 2019-09-16 | 2019-09-17 |

## Part 1 (descriptive, part A only, not counted; run P3-0094)

Each first close with |z| beyond 2 after |z| <= 2. 'returned' = z reached zero before 4 within 60 bars. Gross and cost in percent of the two-leg notional (entry and exit at the next open of each leg); financing at today's rates.

Per pair:

| group | pair | n | events | returned_before_4 | stopped_at_4 | timeout | median_bars_all | median_bars_returned | gross_pct_mean | cost_pct_mean | net_pct_mean | spread_pct_mean | commission_pct_mean | financing_pct_mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| indices | GER40-EUSTX50 | 60 | 34 | 0.706 | 0.029 | 0.265 | 38.500 | 22.500 | -0.269 | 0.390 | -0.659 | 0.032 | 0 | 0.358 |
| indices | GER40-EUSTX50 | 120 | 35 | 0.457 | 0.000 | 0.543 | 60.000 | 25.000 | -0.020 | 0.507 | -0.527 | 0.032 | 0 | 0.475 |
| indices | GER40-FRA40 | 60 | 63 | 0.730 | 0.032 | 0.238 | 33.000 | 21.500 | -0.369 | 0.349 | -0.719 | 0.022 | 0 | 0.327 |
| indices | GER40-FRA40 | 120 | 25 | 0.640 | 0.160 | 0.200 | 32.000 | 30.000 | 0.168 | 0.363 | -0.195 | 0.021 | 0 | 0.342 |
| indices | UK100-EUSTX50 | 60 | 34 | 0.853 | 0.000 | 0.147 | 29.000 | 22.000 | 0.369 | 0.382 | -0.014 | 0.041 | 0 | 0.341 |
| indices | UK100-EUSTX50 | 120 | 23 | 0.435 | 0.043 | 0.522 | 60.000 | 31.000 | -0.452 | 0.562 | -1.014 | 0.040 | 0 | 0.522 |
| indices | US500-NAS100 | 60 | 43 | 0.767 | 0.093 | 0.140 | 30.000 | 30.000 | -0.061 | 0.327 | -0.389 | 0.024 | 0 | 0.303 |
| indices | US500-NAS100 | 120 | 23 | 0.435 | 0.000 | 0.565 | 60.000 | 29.500 | -0.077 | 0.485 | -0.562 | 0.023 | 0 | 0.461 |
| indices | US500-US2000 | 60 | 39 | 0.821 | 0.103 | 0.077 | 30.000 | 29.000 | 0.151 | 0.332 | -0.181 | 0.024 | 0 | 0.309 |
| indices | US500-US2000 | 120 | 28 | 0.500 | 0.000 | 0.500 | 59.000 | 27.500 | 0.016 | 0.466 | -0.449 | 0.023 | 0 | 0.442 |
| indices | US500-US30 | 60 | 35 | 0.771 | 0.000 | 0.229 | 17.000 | 13.000 | -0.003 | 0.298 | -0.302 | 0.017 | 0 | 0.281 |
| indices | US500-US30 | 120 | 18 | 0.444 | 0.000 | 0.556 | 60.000 | 43.000 | -0.140 | 0.502 | -0.642 | 0.016 | 0 | 0.486 |
| metals | XAUUSD-XAGUSD | 60 | 56 | 0.750 | 0.089 | 0.161 | 29.500 | 26.500 | -0.949 | 1.071 | -2.020 | 0.083 | 0 | 0.988 |
| metals | XAUUSD-XAGUSD | 120 | 30 | 0.500 | 0.167 | 0.333 | 43.000 | 39.000 | -0.545 | 1.175 | -1.720 | 0.074 | 0 | 1.101 |
| metals | XAUUSD-XPTUSD | 60 | 37 | 0.811 | 0.000 | 0.189 | 29.000 | 24.000 | 0.709 | 0.515 | 0.194 | 0.134 | 0 | 0.381 |
| metals | XAUUSD-XPTUSD | 120 | 27 | 0.444 | 0.037 | 0.519 | 60.000 | 25.000 | 0.108 | 0.901 | -0.793 | 0.134 | 0 | 0.767 |
| metals | XPTUSD-XPDUSD | 60 | 6 | 0.500 | 0.333 | 0.167 | 29.500 | 46.000 | 0.427 | 0.594 | -0.167 | 0.421 | 0 | 0.173 |
| metals | XPTUSD-XPDUSD | 120 | 4 | 0.000 | 0.000 | 1.000 | 60.000 | n/a | -10.642 | 0.824 | -11.466 | 0.378 | 0 | 0.446 |

Per group:

| group | n | events | returned_before_4 | stopped_at_4 | timeout | median_bars_all | median_bars_returned | gross_pct_mean | cost_pct_mean | net_pct_mean | spread_pct_mean | commission_pct_mean | financing_pct_mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| indices | 60 | 248 | 0.770 | 0.044 | 0.185 | 30 | 23.000 | -0.068 | 0.346 | -0.413 | 0.026 | 0 | 0.320 |
| indices | 120 | 152 | 0.487 | 0.033 | 0.480 | 57 | 28.500 | -0.070 | 0.480 | -0.551 | 0.027 | 0 | 0.453 |
| metals | 60 | 99 | 0.758 | 0.071 | 0.172 | 29 | 26.000 | -0.246 | 0.834 | -1.080 | 0.122 | 0 | 0.712 |
| metals | 120 | 61 | 0.443 | 0.098 | 0.459 | 57 | 35.000 | -0.918 | 1.030 | -1.949 | 0.120 | 0 | 0.910 |

Pooled:

| allg | n | events | returned_before_4 | stopped_at_4 | timeout | median_bars_all | median_bars_returned | gross_pct_mean | cost_pct_mean | net_pct_mean | spread_pct_mean | commission_pct_mean | financing_pct_mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 60 | 347 | 0.767 | 0.052 | 0.182 | 30 | 24.500 | -0.118 | 0.485 | -0.604 | 0.054 | 0 | 0.432 |
| all | 120 | 213 | 0.474 | 0.052 | 0.474 | 57 | 32.000 | -0.313 | 0.638 | -0.951 | 0.053 | 0 | 0.584 |

## Part 2 (counted; run P3-0095)

| id | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | zero_A_mean | zero_A_t | zero_B_mean | zero_B_t | ret_per_year | max_dd | tickets | declined_share | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3R-n60-metals | -0.013 | -1.605 | 382 | 0.000 | -0.026 | -2.916 | 383 | 0.000 | -0.002 | -0.201 | -0.009 | -0.882 | -0.651 | 14.352 | 88 | 0.443 | False | False |
| S3R-n120-metals | -0.005 | -1.884 | 375 | 0.500 | -0.009 | -2.118 | 383 | 0.000 | -0.004 | -1.626 | -0.001 | -0.289 | -0.225 | 5.277 | 28 | 0.696 | False | False |
| S3R-n60-indices | -0.072 | -2.829 | 311 | 0.125 | -0.074 | -1.670 | 184 | 0.625 | -0.019 | -0.730 | 0.022 | 0.511 | -3.295 | 32.794 | 358 | 0.011 | False | False |
| S3R-n120-indices | -0.037 | -2.192 | 274 | 0.500 | -0.052 | -2.185 | 184 | 0.375 | -0.008 | -0.484 | -0.008 | -0.310 | -1.808 | 18.163 | 182 | 0.032 | False | False |
| S3R-n60-all | -0.074 | -3.540 | 412 | 0.182 | -0.088 | -3.650 | 353 | 0.500 | -0.021 | -1.018 | 0.007 | 0.306 | -2.672 | 46.518 | 408 | 0.215 | False | False |
| S3R-n120-all | -0.027 | -2.421 | 405 | 0.500 | -0.052 | -3.790 | 353 | 0.364 | -0.012 | -1.118 | 0.000 | 0.012 | -1.275 | 25.617 | 194 | 0.307 | False | False |

Costs (USD on the 10,000 account). Shares of the gross result are not defined when the gross result is not positive, which holds for every definition here, so dollars are given:

| id | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | pair_signals | declined_min_volume | rejected_margin | stop_outs | commission_established |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S3R-n60-metals | -582.6 | 134.8 | 0 | 811.1 | -1393.8 | -401.5 | 79 | 35 | 0 | 0 | False |
| S3R-n120-metals | -253.6 | 29.7 | 0 | 252.2 | -505.8 | -191.2 | 46 | 32 | 0 | 0 | False |
| S3R-n60-indices | -635.3 | 229.0 | 0 | 2444.3 | -3079.6 | -252.7 | 181 | 2 | 0 | 0 | True |
| S3R-n120-indices | -355.9 | 83.7 | 0 | 1460.4 | -1816.3 | -372.7 | 94 | 3 | 0 | 0 | True |
| S3R-n60-all | -1018.5 | 297.8 | 0 | 3615.8 | -4634.3 | -662.8 | 260 | 56 | 0 | 0 | False |
| S3R-n120-all | -398.9 | 94.6 | 0 | 2156.3 | -2555.3 | -491.6 | 140 | 43 | 0 | 0 | False |

Per pair and part (USD, by exit time of the tickets):

| id | pair | part | tickets | net_usd | gross_usd |
|---|---|---|---|---|---|
| S3R-n60-metals | XAUUSD-XAGUSD | A | 30 | -438.8 | -187.3 |
| S3R-n60-metals | XAUUSD-XAGUSD | B | 20 | -369.2 | -121.2 |
| S3R-n60-metals | XAUUSD-XPTUSD | A | 6 | -59.1 | 47.9 |
| S3R-n60-metals | XAUUSD-XPTUSD | B | 30 | -478.1 | -274.0 |
| S3R-n60-metals | XPTUSD-XPDUSD | B | 2 | -48.5 | -48.0 |
| S3R-n120-metals | XAUUSD-XAGUSD | A | 6 | -174.1 | -146.1 |
| S3R-n120-metals | XAUUSD-XAGUSD | B | 16 | -305.9 | -62.6 |
| S3R-n120-metals | XAUUSD-XPTUSD | B | 6 | -25.8 | -44.9 |
| S3R-n60-indices | GER40-EUSTX50 | A | 18 | -174.3 | -22.1 |
| S3R-n60-indices | GER40-EUSTX50 | B | 40 | -351.3 | -95.3 |
| S3R-n60-indices | GER40-FRA40 | A | 52 | -981.5 | -612.0 |
| S3R-n60-indices | GER40-FRA40 | B | 34 | -195.6 | -36.3 |
| S3R-n60-indices | UK100-EUSTX50 | A | 22 | 108.3 | 206.5 |
| S3R-n60-indices | UK100-EUSTX50 | B | 32 | -79.7 | 33.1 |
| S3R-n60-indices | US500-NAS100 | A | 22 | -364.1 | -126.0 |
| S3R-n60-indices | US500-NAS100 | B | 30 | -253.6 | -73.9 |
| S3R-n60-indices | US500-US2000 | A | 16 | -276.3 | -175.1 |
| S3R-n60-indices | US500-US2000 | B | 34 | -24.1 | 136.4 |
| S3R-n60-indices | US500-US30 | A | 24 | -333.6 | -49.8 |
| S3R-n60-indices | US500-US30 | B | 34 | -153.9 | 179.3 |
| S3R-n120-indices | GER40-EUSTX50 | A | 6 | -55.1 | 13.7 |
| S3R-n120-indices | GER40-EUSTX50 | B | 20 | -211.7 | -49.7 |
| S3R-n120-indices | GER40-FRA40 | A | 22 | -214.7 | -70.6 |
| S3R-n120-indices | GER40-FRA40 | B | 12 | -203.4 | -83.3 |
| S3R-n120-indices | UK100-EUSTX50 | A | 10 | -200.3 | -131.4 |
| S3R-n120-indices | UK100-EUSTX50 | B | 18 | -70.0 | -10.3 |
| S3R-n120-indices | US500-NAS100 | A | 10 | -198.2 | -93.4 |
| S3R-n120-indices | US500-NAS100 | B | 20 | -136.5 | -6.2 |
| S3R-n120-indices | US500-US2000 | A | 14 | 9.5 | 99.7 |
| S3R-n120-indices | US500-US2000 | B | 22 | -234.8 | -108.2 |
| S3R-n120-indices | US500-US30 | A | 8 | -265.1 | -173.3 |
| S3R-n120-indices | US500-US30 | B | 20 | -35.9 | 257.1 |
| S3R-n60-all | GER40-EUSTX50 | A | 14 | -271.3 | -141.9 |
| S3R-n60-all | GER40-EUSTX50 | B | 42 | -470.1 | 138.2 |
| S3R-n60-all | GER40-FRA40 | A | 52 | -881.5 | -529.4 |
| S3R-n60-all | GER40-FRA40 | B | 34 | -250.2 | -97.1 |
| S3R-n60-all | UK100-EUSTX50 | A | 20 | 155.0 | 226.8 |
| S3R-n60-all | UK100-EUSTX50 | B | 30 | -345.7 | -7.5 |
| S3R-n60-all | US500-NAS100 | A | 18 | -351.0 | -146.9 |
| S3R-n60-all | US500-NAS100 | B | 34 | -226.5 | -34.9 |
| S3R-n60-all | US500-US2000 | A | 14 | -272.8 | -184.9 |
| S3R-n60-all | US500-US2000 | B | 36 | -118.1 | 162.5 |
| S3R-n60-all | US500-US30 | A | 22 | -305.1 | -54.4 |
| S3R-n60-all | US500-US30 | B | 36 | -77.4 | 257.4 |
| S3R-n60-all | XAUUSD-XAGUSD | A | 28 | -473.3 | -227.8 |
| S3R-n60-all | XAUUSD-XAGUSD | B | 8 | -359.6 | -163.1 |
| S3R-n60-all | XAUUSD-XPTUSD | A | 6 | -180.9 | -81.3 |
| S3R-n60-all | XAUUSD-XPTUSD | B | 12 | -157.1 | -86.2 |
| S3R-n60-all | XPTUSD-XPDUSD | B | 2 | -48.5 | -48.0 |
| S3R-n120-all | GER40-EUSTX50 | A | 6 | -55.1 | 13.7 |
| S3R-n120-all | GER40-EUSTX50 | B | 20 | -345.2 | -11.1 |
| S3R-n120-all | GER40-FRA40 | A | 22 | -196.2 | -52.0 |
| S3R-n120-all | GER40-FRA40 | B | 12 | -203.4 | -83.3 |
| S3R-n120-all | UK100-EUSTX50 | A | 8 | -86.4 | -33.8 |
| S3R-n120-all | UK100-EUSTX50 | B | 20 | -370.5 | -51.0 |
| S3R-n120-all | US500-NAS100 | A | 8 | -151.9 | -81.7 |
| S3R-n120-all | US500-NAS100 | B | 22 | -293.4 | 32.3 |
| S3R-n120-all | US500-US2000 | A | 12 | -11.8 | 68.7 |
| S3R-n120-all | US500-US2000 | B | 24 | -199.1 | -61.4 |
| S3R-n120-all | US500-US30 | A | 8 | -265.1 | -173.3 |
| S3R-n120-all | US500-US30 | B | 20 | -48.3 | 248.8 |
| S3R-n120-all | XAUUSD-XAGUSD | A | 6 | -174.1 | -146.1 |
| S3R-n120-all | XAUUSD-XAGUSD | B | 4 | -187.6 | -92.9 |
| S3R-n120-all | XAUUSD-XPTUSD | B | 2 | 32.6 | 24.2 |

Part-A passers and survivors: none. No definition passed part A, so there are no survivors; per-year, per-instrument and per-pair tables of every definition are in the run tables.

Tests: `research/tests/test_p3_pairs.py` (z without look-ahead, open/close/stop/time/re-arm rules, part-1 outcomes, equal-notional legs and sizing, costs on both legs, minimum-volume decline of the pair, common-day alignment, part-1 leg costs, real-data smoke with the D-051 start of FRA40).



# s3r energy and shares, s3s extreme stretch (programme v1.27) - findings

Footer: runs P3-0101 (s3r part 1), P3-0102 (s3r part 2, counted), P3-0103 (s3s part 1, not counted), P3-0104 (s3s part 2 metals / indices / all, counted), P3-0105 (s3s part 2 energy, counted), P3-0106 (s3s part 2 shares, counted) | data hash 8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0 | loader loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061 | cost model cm-mt5-0.1 | D1 discovery bars of the tracks | programme SHA-256 3cbdec38c997c33c836bd076fec95194a223433eb8398e4f0999405f163000f3

## Numbered decisions (s1-s8; s3r decisions 1-8 as in the first part of this file, except that D-051 is no longer applied by this module)

s1. Armed at the start and again at the first common day with |z| < 1 (strictly), whether or not a trade was made; armed is not changed by an open position. A threshold bar is the first
     finite z with |z| >= k while armed and z of the previous common day is finite; at the threshold bar armed becomes False.
 s2. T0: the decision bar is the threshold bar. T1: the decision bar is the first of the next 10 common days whose z has the sign of the threshold bar, |z| < k + 2, |z| <= (highest |z| from the threshold bar to
     the previous day) - 0.25 and |z| >= 1.5; if a day of the wait has the other sign or |z| >= k + 2 the wait ends without a trade, and so it does after 10 days. Days with |z| < 1.5 or a smaller fall do not
     end the wait. A second threshold bar cannot start while a wait runs. Re-arming (|z| < 1) may happen during a wait and is not undone.
 s3. X1 is checked at the decision bar: selling the spread (z > 0) needs s above the 95th percentile of the previous 500 values of s (linear interpolation, current excluded), buying (z < 0) needs s below the 5th;
     fewer than 500 previous values: no trade. X0: nothing.
 s4. No trade when |z| >= k + 2 at the decision bar. Exit: first later common day with |z| >= k + 2 (stop), else z at zero or across zero (cross), else 60 common days after the decision day (time). Fill at the next
     open of each leg. Part 2 takes a signal only when flat at its decision day (a signal during an open pair position is skipped and counts as not taken); no decision on the last common day.
 s5. Sizing: N = 0.5% x equity / (sd x (k + 2 - |z at the decision bar|)); lots rounded down per leg; either leg rounding to zero: the pair is declined (counted). Equity at the decision close.
 s6. Part 1 events are every signal of s1-s4 decided before the boundary (no flat condition); the reference row is k = 2.0, X0, T0 under these rules (armed rule applies; this differs from the every-crossing events of P3-0094).
 s7. D-051 is not applied by this module any more: the loader rules (D-056, D-057, D-061) apply through harness.load_unit; the run scripts assert the loader version string.

 s8. Instruments of the fixed pair list that are on the discovery list but outside the stage-1 active D1 cells (GOOGL.US, JPM.US, MA.US, V.US, long track) are loaded directly from the instrument table with their own track; the loader rules apply the same way.
 s9. A definition's boundary is the s3a boundary of its track from the bar times of ALL instruments of the definition (decision 7 of s3r, unchanged). Where a pair trades only in a short window that lies after that boundary, all its weeks are part B (energy: no part-A weeks at all). A boundary from the common days of the pairs would be a different rule; it was not applied (new variants if wanted).
 s10. Commission: metals have no established commission (specification 'not set'), the engine charges 0. Indices and SpotBrent / SpotCrude are 'spread-only market' (0). Shares: the cost model's published share commission, 0.02 USD per share per side (engine: per-share-side kind, established; part 1: the cost-table round trip). Dividends on short share CFDs and changes of financing rates over time are not modelled (today's specification rates for all history).
 s11. s3s 'all' = metals + indices pairs (9 pairs), as in s3r. Groups energy and shares are run as separate logged runs; their definitions count.

## Pairs: histories, run and left out (loader v5)

| group | pair | common_days | first_common | last_common |
|---|---|---|---|---|
| metals | XAUUSD-XAGUSD | 3141 | 2007-01-01 | 2018-12-31 |
| metals | XPTUSD-XPDUSD | 252 | 2018-01-02 | 2018-12-31 |
| metals | XAUUSD-XPTUSD | 1546 | 2013-01-02 | 2018-12-31 |
| energy | SpotBrent-SpotCrude | 259 | 2018-01-02 | 2018-12-31 |
| indices | US500-NAS100 | 1562 | 2013-01-02 | 2018-12-31 |
| indices | US500-US30 | 1562 | 2013-01-02 | 2018-12-31 |
| indices | US500-US2000 | 1546 | 2013-01-02 | 2018-12-31 |
| indices | GER40-EUSTX50 | 1517 | 2013-01-02 | 2018-12-28 |
| indices | GER40-FRA40 | 2500 | 2009-03-18 | 2018-12-28 |
| indices | UK100-EUSTX50 | 1510 | 2013-01-02 | 2018-12-28 |
| shares | KO.US-PEP.US | 502 | 2020-01-02 | 2021-12-31 |
| shares | V.US-MA.US | 2716 | 2008-03-18 | 2018-12-31 |
| shares | XOM.US-CVX.US | 507 | 2020-01-02 | 2021-12-31 |
| shares | HD.US-LOW.US | 252 | 2021-01-04 | 2021-12-31 |
| shares | JPM.US-BAC.US | 0 | n/a | n/a |
| shares | GOOG.US-GOOGL.US | 0 | n/a | n/a |

Left out:

| group | pair | reason |
|---|---|---|
| shares | JPM.US-BAC.US | 0 common days (fewer than 200): no usable common discovery history |
| shares | GOOG.US-GOOGL.US | 0 common days (fewer than 200): no usable common discovery history |

Energy: SpotBrent-SpotCrude now has a common discovery history (259 days, 2018-01-02 .. 2018-12-31): D-057 no longer cuts SpotBrent's start; only the 2018 overlap exists because SpotCrude's discovery data end 2018-12-31 and SpotBrent starts 2018-01-02. n = 120 leaves about 139 usable days.

Share pairs: KO.US-PEP.US, XOM.US-CVX.US (recent track, 2020-01-02 .. 2021-12-31), HD.US-LOW.US (2021 only), V.US-MA.US (long track 2008 .. 2018). JPM.US-BAC.US (JPM long, BAC recent) and GOOG.US-GOOGL.US (GOOG recent, GOOGL long) have no common day: left out. Boundaries of the share definitions: see the `boundary_rule` column of the part-2 tables; the shares group uses the recent-track boundary (fixed 2020-01-01 on the pooled times of the definition), so V.US-MA.US (long) falls in part A and the three recent pairs in part B.

## s3r part 1, energy and shares (run P3-0101, part A only, not counted)

| n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct |
|---|---|---|---|---|---|---|---|---|---|
| 60 | energy | 8 | 1.000 | 0.000 | 0.000 | 36 | 0.206 | 0.955 | -0.749 |
| 60 | shares | 81 | 0.815 | 0.074 | 0.111 | 22 | 1.475 | 1.858 | -0.383 |
| 120 | shares | 59 | 0.441 | 0.153 | 0.407 | 42 | 1.192 | 1.859 | -0.666 |

| n | group | pair | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct |
|---|---|---|---|---|---|---|---|---|---|---|
| 60 | energy | SpotBrent-SpotCrude | 8 | 1.000 | 0.000 | 0.000 | 36.000 | 0.206 | 0.955 | -0.749 |
| 60 | shares | HD.US-LOW.US | 7 | 0.857 | 0.000 | 0.143 | 21.000 | 1.408 | 0.431 | 0.978 |
| 60 | shares | KO.US-PEP.US | 7 | 1.000 | 0.000 | 0.000 | 23.000 | 1.990 | 0.377 | 1.613 |
| 60 | shares | V.US-MA.US | 61 | 0.787 | 0.082 | 0.131 | 21.000 | 1.521 | 2.318 | -0.796 |
| 60 | shares | XOM.US-CVX.US | 6 | 0.833 | 0.167 | 0.000 | 38.000 | 0.477 | 0.578 | -0.101 |
| 120 | shares | HD.US-LOW.US | 2 | 1.000 | 0.000 | 0.000 | 19.000 | 1.874 | 0.333 | 1.541 |
| 120 | shares | KO.US-PEP.US | 8 | 0.500 | 0.000 | 0.500 | 38.500 | 2.694 | 0.481 | 2.214 |
| 120 | shares | V.US-MA.US | 42 | 0.405 | 0.214 | 0.381 | 41.000 | 1.020 | 2.387 | -1.366 |
| 120 | shares | XOM.US-CVX.US | 7 | 0.429 | 0.000 | 0.571 | 60.000 | 0.315 | 0.702 | -0.387 |

## s3r part 2, energy and shares (run P3-0102, counted)

| id | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | zero_A_mean | zero_A_t | zero_B_mean | zero_B_t | ret_per_year | max_dd | tickets | declined_share | boundary_rule | passed_A | survivor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3R-n60-energy | n/a | n/a | 0 | n/a | -0.127 | -2.245 | 195 | 0.500 | n/a | n/a | -0.031 | -0.611 | -2.155 | 24.771 | 8 | 0 | quantile | False | False |
| S3R-n120-energy | n/a | n/a | 0 | n/a | -0.053 | -2.099 | 159 | 0.500 | n/a | n/a | -0.015 | -0.614 | -0.722 | 9.725 | 2 | 0 | quantile | False | False |
| S3R-n60-shares | -0.020 | -1.891 | 549 | 0.500 | -0.008 | -0.250 | 105 | 0.667 | 0.021 | 2.111 | 0.018 | 0.558 | -0.795 | 12.454 | 136 | 0 | fixed | False | False |
| S3R-n120-shares | -0.010 | -1.332 | 539 | 0.500 | -0.024 | -1.041 | 105 | 0.833 | 0.006 | 0.780 | 0.021 | 1.000 | -0.540 | 8.454 | 76 | 0 | fixed | False | False |

| id | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd | rejected_margin | stop_outs |
|---|---|---|---|---|---|---|---|---|
| S3R-n60-energy | -647.2 | 5.0 | 0.0 | 1597.0 | -2244.2 | -637.2 | 0 | 0 |
| S3R-n120-energy | -242.2 | 0.7 | 0.0 | 567.9 | -810.1 | -241.6 | 0 | 0 |
| S3R-n60-shares | -369.1 | 1648.0 | 194.4 | 564.5 | -1128.0 | 1401.4 | 0 | 0 |
| S3R-n120-shares | -33.3 | 530.4 | 65.2 | 681.0 | -779.6 | 526.9 | 0 | 0 |

Per pair and part (USD):

| id | pair | part | tickets | net_usd | gross_usd |
|---|---|---|---|---|---|
| S3R-n60-energy | SpotBrent-SpotCrude | B | 8 | -2244.2 | -647.2 |
| S3R-n120-energy | SpotBrent-SpotCrude | B | 2 | -810.1 | -242.2 |
| S3R-n60-shares | HD.US-LOW.US | B | 6 | 133.4 | 164.0 |
| S3R-n60-shares | KO.US-PEP.US | B | 14 | -74.6 | 20.6 |
| S3R-n60-shares | V.US-MA.US | A | 104 | -1049.0 | -479.7 |
| S3R-n60-shares | XOM.US-CVX.US | B | 12 | -137.9 | -73.9 |
| S3R-n120-shares | HD.US-LOW.US | B | 2 | 46.9 | 53.9 |
| S3R-n120-shares | KO.US-PEP.US | B | 12 | 119.6 | 164.0 |
| S3R-n120-shares | V.US-MA.US | A | 54 | -876.2 | -212.7 |
| S3R-n120-shares | XOM.US-CVX.US | B | 8 | -69.8 | -38.5 |

## s3s part 1 (run P3-0103, descriptive, part A only, not counted)

Rows 'rule s3r' are the §3r every-crossing events on the same loader-v5 data (metals + indices, k 2.0): they equal P3-0094 to the last digit (347 and 213 events, same means), so the loader change moved nothing for metals and indices. The row k 2.0 / X0 / T0 under the s3s rules uses the armed rule (one event per excursion until |z| has been inside 1), which gives fewer events than P3-0094.

Metals + indices (the §3r groups):

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3r | 2.000 | X0 | s3r | 60 | metals+indices | 347 | 0.767 | 0.052 | 0.182 | 30.000 | -0.118 | 0.485 | -0.604 | n/a |
| s3r | 2.000 | X0 | s3r | 120 | metals+indices | 213 | 0.474 | 0.052 | 0.474 | 57.000 | -0.313 | 0.638 | -0.951 | n/a |
| s3s | 2.000 | X0 | T0 | 60 | metals+indices | 185 | 0.768 | 0.076 | 0.157 | 27.000 | -0.136 | 0.451 | -0.586 | 2.317 |
| s3s | 2.000 | X0 | T0 | 120 | metals+indices | 97 | 0.464 | 0.082 | 0.454 | 53.000 | -0.383 | 0.617 | -1.000 | 2.210 |
| s3s | 2.500 | X0 | T0 | 60 | metals+indices | 110 | 0.773 | 0.055 | 0.173 | 27.500 | -0.193 | 0.522 | -0.715 | 2.848 |
| s3s | 2.500 | X0 | T0 | 120 | metals+indices | 57 | 0.404 | 0.053 | 0.544 | 60.000 | -0.416 | 0.585 | -1.001 | 2.662 |
| s3s | 2.500 | X0 | T1 | 60 | metals+indices | 104 | 0.788 | 0.029 | 0.183 | 28.000 | -0.295 | 0.520 | -0.815 | 2.353 |
| s3s | 2.500 | X0 | T1 | 120 | metals+indices | 55 | 0.455 | 0.036 | 0.509 | 60.000 | -0.125 | 0.569 | -0.694 | 2.373 |
| s3s | 2.500 | X1 | T0 | 60 | metals+indices | 33 | 0.848 | 0.030 | 0.121 | 25.000 | -0.083 | 0.301 | -0.384 | 2.854 |
| s3s | 2.500 | X1 | T0 | 120 | metals+indices | 22 | 0.364 | 0.000 | 0.636 | 60.000 | -0.469 | 0.508 | -0.977 | 2.682 |
| s3s | 2.500 | X1 | T1 | 60 | metals+indices | 28 | 0.857 | 0.000 | 0.143 | 31.000 | -0.164 | 0.317 | -0.481 | 2.405 |
| s3s | 2.500 | X1 | T1 | 120 | metals+indices | 21 | 0.429 | 0.000 | 0.571 | 60.000 | -0.185 | 0.488 | -0.673 | 2.559 |
| s3s | 3.000 | X0 | T0 | 60 | metals+indices | 59 | 0.814 | 0.017 | 0.169 | 30.000 | -0.121 | 0.492 | -0.613 | 3.387 |
| s3s | 3.000 | X0 | T0 | 120 | metals+indices | 25 | 0.400 | 0.040 | 0.560 | 60.000 | -0.555 | 0.690 | -1.244 | 3.207 |
| s3s | 3.000 | X0 | T1 | 60 | metals+indices | 58 | 0.810 | 0.017 | 0.172 | 29.000 | -0.317 | 0.480 | -0.798 | 2.756 |
| s3s | 3.000 | X0 | T1 | 120 | metals+indices | 25 | 0.440 | 0.040 | 0.520 | 60.000 | -0.518 | 0.673 | -1.192 | 2.950 |
| s3s | 3.000 | X1 | T0 | 60 | metals+indices | 22 | 0.909 | 0.000 | 0.091 | 30.000 | 0.233 | 0.357 | -0.124 | 3.372 |
| s3s | 3.000 | X1 | T0 | 120 | metals+indices | 11 | 0.455 | 0.000 | 0.545 | 60.000 | -1.008 | 0.577 | -1.585 | 3.150 |
| s3s | 3.000 | X1 | T1 | 60 | metals+indices | 20 | 0.900 | 0.000 | 0.100 | 30.500 | 0.098 | 0.374 | -0.276 | 2.781 |
| s3s | 3.000 | X1 | T1 | 120 | metals+indices | 11 | 0.545 | 0.000 | 0.455 | 58.000 | -1.044 | 0.568 | -1.612 | 2.832 |
| s3s | 3.500 | X0 | T0 | 60 | metals+indices | 25 | 0.760 | 0.040 | 0.200 | 32.000 | -0.416 | 0.446 | -0.862 | 3.889 |
| s3s | 3.500 | X0 | T0 | 120 | metals+indices | 11 | 0.455 | 0.000 | 0.545 | 60.000 | 0.630 | 0.799 | -0.169 | 3.737 |
| s3s | 3.500 | X0 | T1 | 60 | metals+indices | 23 | 0.783 | 0.043 | 0.174 | 29.000 | -0.061 | 0.429 | -0.490 | 3.117 |
| s3s | 3.500 | X0 | T1 | 120 | metals+indices | 12 | 0.417 | 0.000 | 0.583 | 60.000 | 0.016 | 0.909 | -0.893 | 3.603 |
| s3s | 3.500 | X1 | T0 | 60 | metals+indices | 8 | 0.875 | 0.000 | 0.125 | 48.000 | -0.338 | 0.410 | -0.749 | 3.720 |
| s3s | 3.500 | X1 | T0 | 120 | metals+indices | 5 | 0.800 | 0.000 | 0.200 | 47.000 | 1.277 | 0.449 | 0.828 | 3.654 |
| s3s | 3.500 | X1 | T1 | 60 | metals+indices | 7 | 0.857 | 0.000 | 0.143 | 47.000 | -0.772 | 0.447 | -1.219 | 3.226 |
| s3s | 3.500 | X1 | T1 | 120 | metals+indices | 5 | 0.800 | 0.000 | 0.200 | 46.000 | 1.317 | 0.439 | 0.878 | 3.205 |

Group metals:

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3r | 2.000 | X0 | s3r | 60 | metals | 99 | 0.758 | 0.071 | 0.172 | 29.000 | -0.246 | 0.834 | -1.080 | n/a |
| s3r | 2.000 | X0 | s3r | 120 | metals | 61 | 0.443 | 0.098 | 0.459 | 57.000 | -0.918 | 1.030 | -1.949 | n/a |
| s3s | 2.000 | X0 | T0 | 60 | metals | 52 | 0.731 | 0.115 | 0.154 | 29.500 | -0.242 | 0.778 | -1.020 | 2.319 |
| s3s | 2.000 | X0 | T0 | 120 | metals | 28 | 0.429 | 0.179 | 0.393 | 44.000 | -0.925 | 0.985 | -1.910 | 2.211 |
| s3s | 2.500 | X0 | T0 | 60 | metals | 33 | 0.697 | 0.061 | 0.242 | 33.000 | -0.688 | 0.976 | -1.664 | 2.846 |
| s3s | 2.500 | X0 | T0 | 120 | metals | 15 | 0.333 | 0.133 | 0.533 | 60.000 | -0.951 | 0.751 | -1.701 | 2.689 |
| s3s | 2.500 | X0 | T1 | 60 | metals | 33 | 0.697 | 0.061 | 0.242 | 32.000 | -0.976 | 0.926 | -1.901 | 2.389 |
| s3s | 2.500 | X0 | T1 | 120 | metals | 13 | 0.385 | 0.077 | 0.538 | 60.000 | -0.096 | 0.751 | -0.846 | 2.388 |
| s3s | 2.500 | X1 | T0 | 60 | metals | 6 | 0.667 | 0.000 | 0.333 | 39.500 | -1.081 | 0.237 | -1.318 | 2.832 |
| s3s | 2.500 | X1 | T0 | 120 | metals | 5 | 0.200 | 0.000 | 0.800 | 60.000 | -1.570 | 0.380 | -1.950 | 2.598 |
| s3s | 2.500 | X1 | T1 | 60 | metals | 6 | 0.667 | 0.000 | 0.333 | 37.000 | -1.390 | 0.226 | -1.616 | 2.420 |
| s3s | 2.500 | X1 | T1 | 120 | metals | 5 | 0.200 | 0.000 | 0.800 | 60.000 | -1.319 | 0.362 | -1.681 | 2.481 |
| s3s | 3.000 | X0 | T0 | 60 | metals | 16 | 0.625 | 0.062 | 0.312 | 39.500 | -1.158 | 0.892 | -2.050 | 3.527 |
| s3s | 3.000 | X0 | T0 | 120 | metals | 7 | 0.286 | 0.143 | 0.571 | 60.000 | -1.580 | 1.125 | -2.705 | 3.293 |
| s3s | 3.000 | X0 | T1 | 60 | metals | 16 | 0.625 | 0.062 | 0.312 | 37.000 | -1.754 | 0.856 | -2.610 | 2.873 |
| s3s | 3.000 | X0 | T1 | 120 | metals | 7 | 0.286 | 0.143 | 0.571 | 60.000 | -1.736 | 1.092 | -2.828 | 3.117 |
| s3s | 3.000 | X1 | T0 | 60 | metals | 3 | 0.667 | 0.000 | 0.333 | 53.000 | -2.353 | 0.508 | -2.861 | 3.394 |
| s3s | 3.000 | X1 | T0 | 120 | metals | 2 | 0.000 | 0.000 | 1.000 | 60.000 | -7.256 | 0.833 | -8.089 | 3.113 |
| s3s | 3.000 | X1 | T1 | 60 | metals | 3 | 0.667 | 0.000 | 0.333 | 51.000 | -2.276 | 0.494 | -2.771 | 2.966 |
| s3s | 3.000 | X1 | T1 | 120 | metals | 2 | 0.000 | 0.000 | 1.000 | 60.000 | -8.360 | 0.836 | -9.197 | 2.579 |
| s3s | 3.500 | X0 | T0 | 60 | metals | 10 | 0.500 | 0.100 | 0.400 | 46.500 | -1.448 | 0.653 | -2.102 | 3.913 |
| s3s | 3.500 | X0 | T0 | 120 | metals | 3 | 0.333 | 0.000 | 0.667 | 60.000 | 0.948 | 1.563 | -0.614 | 3.735 |
| s3s | 3.500 | X0 | T1 | 60 | metals | 9 | 0.556 | 0.111 | 0.333 | 39.000 | -0.442 | 0.612 | -1.054 | 3.229 |
| s3s | 3.500 | X0 | T1 | 120 | metals | 4 | 0.250 | 0.000 | 0.750 | 60.000 | -0.832 | 1.720 | -2.552 | 4.124 |
| s3s | 3.500 | X1 | T0 | 60 | metals | 3 | 0.667 | 0.000 | 0.333 | 52.000 | -0.942 | 0.503 | -1.445 | 3.718 |
| s3s | 3.500 | X1 | T1 | 60 | metals | 3 | 0.667 | 0.000 | 0.333 | 51.000 | -1.484 | 0.502 | -1.986 | 3.086 |

Group indices:

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3r | 2.000 | X0 | s3r | 60 | indices | 248 | 0.770 | 0.044 | 0.185 | 30.000 | -0.068 | 0.346 | -0.413 | n/a |
| s3r | 2.000 | X0 | s3r | 120 | indices | 152 | 0.487 | 0.033 | 0.480 | 57.000 | -0.070 | 0.480 | -0.551 | n/a |
| s3s | 2.000 | X0 | T0 | 60 | indices | 133 | 0.782 | 0.060 | 0.158 | 23.000 | -0.094 | 0.323 | -0.417 | 2.315 |
| s3s | 2.000 | X0 | T0 | 120 | indices | 69 | 0.478 | 0.043 | 0.478 | 56.000 | -0.163 | 0.468 | -0.631 | 2.210 |
| s3s | 2.500 | X0 | T0 | 60 | indices | 77 | 0.805 | 0.052 | 0.143 | 25.000 | 0.019 | 0.328 | -0.309 | 2.849 |
| s3s | 2.500 | X0 | T0 | 120 | indices | 42 | 0.429 | 0.024 | 0.548 | 60.000 | -0.224 | 0.526 | -0.750 | 2.653 |
| s3s | 2.500 | X0 | T1 | 60 | indices | 71 | 0.831 | 0.014 | 0.155 | 25.000 | 0.022 | 0.332 | -0.310 | 2.336 |
| s3s | 2.500 | X0 | T1 | 120 | indices | 42 | 0.476 | 0.024 | 0.500 | 60.000 | -0.134 | 0.513 | -0.647 | 2.369 |
| s3s | 2.500 | X1 | T0 | 60 | indices | 27 | 0.889 | 0.037 | 0.074 | 25.000 | 0.139 | 0.315 | -0.176 | 2.858 |
| s3s | 2.500 | X1 | T0 | 120 | indices | 17 | 0.412 | 0.000 | 0.588 | 60.000 | -0.145 | 0.546 | -0.691 | 2.707 |
| s3s | 2.500 | X1 | T1 | 60 | indices | 22 | 0.909 | 0.000 | 0.091 | 31.000 | 0.171 | 0.342 | -0.172 | 2.400 |
| s3s | 2.500 | X1 | T1 | 120 | indices | 16 | 0.500 | 0.000 | 0.500 | 58.000 | 0.170 | 0.527 | -0.358 | 2.583 |
| s3s | 3.000 | X0 | T0 | 60 | indices | 43 | 0.884 | 0.000 | 0.116 | 30.000 | 0.265 | 0.343 | -0.078 | 3.334 |
| s3s | 3.000 | X0 | T0 | 120 | indices | 18 | 0.444 | 0.000 | 0.556 | 60.000 | -0.156 | 0.520 | -0.676 | 3.174 |
| s3s | 3.000 | X0 | T1 | 60 | indices | 42 | 0.881 | 0.000 | 0.119 | 28.500 | 0.230 | 0.337 | -0.107 | 2.712 |
| s3s | 3.000 | X0 | T1 | 120 | indices | 18 | 0.500 | 0.000 | 0.500 | 59.000 | -0.045 | 0.510 | -0.555 | 2.885 |
| s3s | 3.000 | X1 | T0 | 60 | indices | 19 | 0.947 | 0.000 | 0.053 | 30.000 | 0.641 | 0.333 | 0.308 | 3.368 |
| s3s | 3.000 | X1 | T0 | 120 | indices | 9 | 0.556 | 0.000 | 0.444 | 60.000 | 0.380 | 0.521 | -0.140 | 3.158 |
| s3s | 3.000 | X1 | T1 | 60 | indices | 17 | 0.941 | 0.000 | 0.059 | 29.000 | 0.517 | 0.353 | 0.164 | 2.748 |
| s3s | 3.000 | X1 | T1 | 120 | indices | 9 | 0.667 | 0.000 | 0.333 | 56.000 | 0.582 | 0.508 | 0.073 | 2.888 |
| s3s | 3.500 | X0 | T0 | 60 | indices | 15 | 0.933 | 0.000 | 0.067 | 27.000 | 0.272 | 0.308 | -0.035 | 3.873 |
| s3s | 3.500 | X0 | T0 | 120 | indices | 8 | 0.500 | 0.000 | 0.500 | 59.500 | 0.510 | 0.512 | -0.002 | 3.738 |
| s3s | 3.500 | X0 | T1 | 60 | indices | 14 | 0.929 | 0.000 | 0.071 | 27.000 | 0.184 | 0.311 | -0.127 | 3.045 |
| s3s | 3.500 | X0 | T1 | 120 | indices | 8 | 0.500 | 0.000 | 0.500 | 59.000 | 0.440 | 0.503 | -0.063 | 3.342 |
| s3s | 3.500 | X1 | T0 | 60 | indices | 5 | 1.000 | 0.000 | 0.000 | 48.000 | 0.024 | 0.354 | -0.331 | 3.721 |
| s3s | 3.500 | X1 | T0 | 120 | indices | 5 | 0.800 | 0.000 | 0.200 | 47.000 | 1.277 | 0.449 | 0.828 | 3.654 |
| s3s | 3.500 | X1 | T1 | 60 | indices | 4 | 1.000 | 0.000 | 0.000 | 46.000 | -0.238 | 0.407 | -0.645 | 3.331 |
| s3s | 3.500 | X1 | T1 | 120 | indices | 5 | 0.800 | 0.000 | 0.200 | 46.000 | 1.317 | 0.439 | 0.878 | 3.205 |

Group energy:

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3s | 2.000 | X0 | T0 | 60 | energy | 4 | 1.000 | 0.000 | 0.000 | 39.000 | 0.005 | 1.200 | -1.195 | 2.126 |
| s3s | 2.500 | X0 | T0 | 60 | energy | 1 | 1.000 | 0.000 | 0.000 | 19.000 | 0.863 | 0.832 | 0.030 | 2.792 |
| s3s | 2.500 | X0 | T1 | 60 | energy | 1 | 1.000 | 0.000 | 0.000 | 17.000 | 0.677 | 0.781 | -0.104 | 2.300 |
| s3s | 3.000 | X0 | T0 | 60 | energy | 1 | 1.000 | 0.000 | 0.000 | 15.000 | 1.801 | 0.685 | 1.116 | 3.472 |
| s3s | 3.000 | X0 | T1 | 60 | energy | 1 | 1.000 | 0.000 | 0.000 | 13.000 | 2.085 | 0.576 | 1.509 | 2.995 |

Group shares:

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3s | 2.000 | X0 | T0 | 60 | shares | 48 | 0.896 | 0.021 | 0.083 | 20.500 | 1.215 | 1.844 | -0.629 | 2.316 |
| s3s | 2.000 | X0 | T0 | 120 | shares | 22 | 0.500 | 0.182 | 0.318 | 32.500 | 0.926 | 1.783 | -0.857 | 2.215 |
| s3s | 2.500 | X0 | T0 | 60 | shares | 25 | 0.880 | 0.040 | 0.080 | 20.000 | 1.977 | 1.837 | 0.139 | 2.874 |
| s3s | 2.500 | X0 | T0 | 120 | shares | 15 | 0.533 | 0.000 | 0.467 | 55.000 | 1.865 | 1.749 | 0.116 | 2.784 |
| s3s | 2.500 | X0 | T1 | 60 | shares | 24 | 0.875 | 0.042 | 0.083 | 20.500 | 1.648 | 1.860 | -0.212 | 2.303 |
| s3s | 2.500 | X0 | T1 | 120 | shares | 15 | 0.533 | 0.000 | 0.467 | 54.000 | 1.673 | 1.738 | -0.064 | 2.346 |
| s3s | 2.500 | X1 | T0 | 60 | shares | 3 | 0.333 | 0.000 | 0.667 | 60.000 | -1.083 | 2.317 | -3.401 | 3.099 |
| s3s | 2.500 | X1 | T0 | 120 | shares | 2 | 1.000 | 0.000 | 0.000 | 28.500 | 3.523 | 1.932 | 1.591 | 3.393 |
| s3s | 2.500 | X1 | T1 | 60 | shares | 4 | 0.500 | 0.000 | 0.500 | 50.000 | -0.341 | 2.222 | -2.564 | 2.502 |
| s3s | 2.500 | X1 | T1 | 120 | shares | 3 | 0.667 | 0.000 | 0.333 | 45.000 | 1.889 | 2.134 | -0.245 | 3.005 |
| s3s | 3.000 | X0 | T0 | 60 | shares | 14 | 0.857 | 0.000 | 0.143 | 22.500 | 1.834 | 1.615 | 0.219 | 3.473 |
| s3s | 3.000 | X0 | T0 | 120 | shares | 8 | 0.500 | 0.000 | 0.500 | 53.000 | 2.616 | 1.661 | 0.955 | 3.536 |
| s3s | 3.000 | X0 | T1 | 60 | shares | 15 | 0.867 | 0.000 | 0.133 | 22.000 | 1.691 | 1.625 | 0.066 | 2.642 |
| s3s | 3.000 | X0 | T1 | 120 | shares | 8 | 0.625 | 0.000 | 0.375 | 52.500 | 2.534 | 1.647 | 0.887 | 3.124 |
| s3s | 3.000 | X1 | T0 | 60 | shares | 3 | 0.333 | 0.000 | 0.667 | 60.000 | -0.476 | 2.295 | -2.771 | 3.527 |
| s3s | 3.000 | X1 | T0 | 120 | shares | 2 | 0.500 | 0.000 | 0.500 | 53.000 | 0.550 | 2.310 | -1.760 | 3.856 |
| s3s | 3.000 | X1 | T1 | 60 | shares | 4 | 0.500 | 0.000 | 0.500 | 50.000 | 0.130 | 2.207 | -2.077 | 2.769 |
| s3s | 3.000 | X1 | T1 | 120 | shares | 2 | 0.500 | 0.000 | 0.500 | 52.500 | 1.000 | 2.294 | -1.294 | 3.406 |
| s3s | 3.500 | X0 | T0 | 60 | shares | 6 | 0.833 | 0.000 | 0.167 | 30.500 | 1.595 | 1.569 | 0.026 | 4.243 |
| s3s | 3.500 | X0 | T0 | 120 | shares | 5 | 0.400 | 0.000 | 0.600 | 60.000 | 1.630 | 1.823 | -0.193 | 3.998 |
| s3s | 3.500 | X0 | T1 | 60 | shares | 6 | 0.833 | 0.000 | 0.167 | 29.000 | 2.115 | 1.561 | 0.554 | 3.420 |
| s3s | 3.500 | X0 | T1 | 120 | shares | 5 | 0.600 | 0.000 | 0.400 | 60.000 | 2.050 | 1.819 | 0.232 | 3.496 |
| s3s | 3.500 | X1 | T0 | 60 | shares | 3 | 0.667 | 0.000 | 0.333 | 41.000 | 0.766 | 2.122 | -1.356 | 4.135 |
| s3s | 3.500 | X1 | T0 | 120 | shares | 2 | 0.500 | 0.000 | 0.500 | 53.000 | 0.550 | 2.310 | -1.760 | 3.856 |
| s3s | 3.500 | X1 | T1 | 60 | shares | 3 | 0.667 | 0.000 | 0.333 | 40.000 | 1.047 | 2.107 | -1.060 | 3.049 |
| s3s | 3.500 | X1 | T1 | 120 | shares | 2 | 0.500 | 0.000 | 0.500 | 52.500 | 1.000 | 2.294 | -1.294 | 3.406 |

Pooled over all groups (s3s rules):

| rule | k | X | T | n | group | events | returned_before_stop | stopped | timeout | median_bars | gross_pct | cost_pct | net_pct | mean_entry_absz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s3s | 2.000 | X0 | T0 | 60 | pooled (all groups) | 237 | 0.797 | 0.063 | 0.139 | 26.000 | 0.140 | 0.746 | -0.605 | 2.313 |
| s3s | 2.000 | X0 | T0 | 120 | pooled (all groups) | 119 | 0.471 | 0.101 | 0.429 | 51.000 | -0.141 | 0.833 | -0.974 | 2.211 |
| s3s | 2.500 | X0 | T0 | 60 | pooled (all groups) | 136 | 0.794 | 0.051 | 0.154 | 25.500 | 0.213 | 0.766 | -0.553 | 2.853 |
| s3s | 2.500 | X0 | T0 | 120 | pooled (all groups) | 72 | 0.431 | 0.042 | 0.528 | 60.000 | 0.059 | 0.828 | -0.768 | 2.688 |
| s3s | 2.500 | X0 | T1 | 60 | pooled (all groups) | 129 | 0.806 | 0.031 | 0.163 | 25.000 | 0.074 | 0.772 | -0.698 | 2.343 |
| s3s | 2.500 | X0 | T1 | 120 | pooled (all groups) | 70 | 0.471 | 0.029 | 0.500 | 60.000 | 0.260 | 0.820 | -0.559 | 2.367 |
| s3s | 2.500 | X1 | T0 | 60 | pooled (all groups) | 36 | 0.806 | 0.028 | 0.167 | 25.000 | -0.166 | 0.469 | -0.635 | 2.874 |
| s3s | 2.500 | X1 | T0 | 120 | pooled (all groups) | 24 | 0.417 | 0.000 | 0.583 | 60.000 | -0.136 | 0.627 | -0.763 | 2.741 |
| s3s | 2.500 | X1 | T1 | 60 | pooled (all groups) | 32 | 0.812 | 0.000 | 0.188 | 32.500 | -0.186 | 0.556 | -0.742 | 2.417 |
| s3s | 2.500 | X1 | T1 | 120 | pooled (all groups) | 24 | 0.458 | 0.000 | 0.542 | 60.000 | 0.074 | 0.694 | -0.619 | 2.614 |
| s3s | 3.000 | X0 | T0 | 60 | pooled (all groups) | 74 | 0.824 | 0.014 | 0.162 | 29.000 | 0.275 | 0.707 | -0.432 | 3.404 |
| s3s | 3.000 | X0 | T0 | 120 | pooled (all groups) | 33 | 0.424 | 0.030 | 0.545 | 60.000 | 0.214 | 0.925 | -0.711 | 3.287 |
| s3s | 3.000 | X0 | T1 | 60 | pooled (all groups) | 74 | 0.824 | 0.014 | 0.162 | 28.000 | 0.122 | 0.714 | -0.591 | 2.736 |
| s3s | 3.000 | X0 | T1 | 120 | pooled (all groups) | 33 | 0.485 | 0.030 | 0.485 | 60.000 | 0.222 | 0.909 | -0.688 | 2.992 |
| s3s | 3.000 | X1 | T0 | 60 | pooled (all groups) | 25 | 0.840 | 0.000 | 0.160 | 30.000 | 0.148 | 0.589 | -0.442 | 3.390 |
| s3s | 3.000 | X1 | T0 | 120 | pooled (all groups) | 13 | 0.462 | 0.000 | 0.538 | 60.000 | -0.768 | 0.844 | -1.612 | 3.258 |
| s3s | 3.000 | X1 | T1 | 60 | pooled (all groups) | 24 | 0.833 | 0.000 | 0.167 | 33.000 | 0.104 | 0.680 | -0.576 | 2.779 |
| s3s | 3.000 | X1 | T1 | 120 | pooled (all groups) | 13 | 0.538 | 0.000 | 0.462 | 58.000 | -0.730 | 0.833 | -1.563 | 2.920 |
| s3s | 3.500 | X0 | T0 | 60 | pooled (all groups) | 31 | 0.774 | 0.032 | 0.194 | 32.000 | -0.027 | 0.663 | -0.690 | 3.958 |
| s3s | 3.500 | X0 | T0 | 120 | pooled (all groups) | 16 | 0.438 | 0.000 | 0.562 | 60.000 | 0.942 | 1.119 | -0.177 | 3.819 |
| s3s | 3.500 | X0 | T1 | 60 | pooled (all groups) | 29 | 0.793 | 0.034 | 0.172 | 29.000 | 0.389 | 0.663 | -0.274 | 3.180 |
| s3s | 3.500 | X0 | T1 | 120 | pooled (all groups) | 17 | 0.471 | 0.000 | 0.529 | 60.000 | 0.614 | 1.176 | -0.562 | 3.572 |
| s3s | 3.500 | X1 | T0 | 60 | pooled (all groups) | 11 | 0.818 | 0.000 | 0.182 | 48.000 | -0.037 | 0.877 | -0.914 | 3.833 |
| s3s | 3.500 | X1 | T0 | 120 | pooled (all groups) | 7 | 0.714 | 0.000 | 0.286 | 47.000 | 1.070 | 0.981 | 0.089 | 3.712 |
| s3s | 3.500 | X1 | T1 | 60 | pooled (all groups) | 10 | 0.800 | 0.000 | 0.200 | 46.000 | -0.226 | 0.945 | -1.172 | 3.173 |
| s3s | 3.500 | X1 | T1 | 120 | pooled (all groups) | 7 | 0.714 | 0.000 | 0.286 | 46.000 | 1.227 | 0.969 | 0.257 | 3.262 |

Per pair: `tables/b_P3-0103_per_pair.csv`.

## s3s part 2, metals / indices / all (72 definitions) (run P3-0104, counted)

Definitions 72; part-A passers 0; survivors 0; definitions without a trade 2; with at least 100 part-A weeks 54.

| id | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | zero_A_mean | zero_A_t | zero_B_mean | zero_B_t | tickets | declined_share | max_dd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-metals | -0.023 | -1.798 | 375 | 0.000 | -0.045 | -2.654 | 383 | 0.000 | -0.007 | -0.544 | -0.021 | -1.280 | 74 | 0.351 | 24.123 |
| S3S-k2.5-X0-T0-n120-metals | -0.005 | -1.149 | 368 | 0.000 | -0.006 | -0.928 | 383 | 0.333 | -0.003 | -0.795 | -0.001 | -0.109 | 28 | 0.517 | 5.360 |
| S3S-k2.5-X0-T1-n60-metals | -0.027 | -1.039 | 375 | 0.000 | -0.032 | -3.194 | 383 | 0.000 | -0.020 | -0.787 | -0.021 | -2.296 | 42 | 0.625 | 20.932 |
| S3S-k2.5-X0-T1-n120-metals | -0.002 | -0.438 | 342 | 0.500 | -0.006 | -1.507 | 383 | 0.000 | -0.000 | -0.036 | -0.001 | -0.185 | 12 | 0.786 | 2.955 |
| S3S-k2.5-X1-T0-n60-metals | 0.013 | 1.516 | 31 | 0.500 | -0.005 | -0.467 | 383 | 0.333 | 0.015 | 1.589 | 0.001 | 0.058 | 26 | 0.235 | 5.950 |
| S3S-k2.5-X1-T0-n120-metals | n/a | n/a | 0 | n/a | 0.003 | 0.695 | 339 | 0.333 | n/a | n/a | 0.004 | 1.027 | 14 | 0.500 | 1.669 |
| S3S-k2.5-X1-T1-n60-metals | n/a | n/a | 0 | n/a | -0.002 | -0.299 | 344 | 0.667 | n/a | n/a | -0.004 | -0.652 | 14 | 0.500 | 2.319 |
| S3S-k2.5-X1-T1-n120-metals | n/a | n/a | 0 | n/a | -0.001 | -0.185 | 223 | 0.333 | n/a | n/a | 0.002 | 0.605 | 6 | 0.769 | 1.283 |
| S3S-k3.0-X0-T0-n60-metals | -0.037 | -1.469 | 368 | 0.500 | -0.023 | -2.545 | 383 | 0.250 | -0.028 | -1.171 | -0.013 | -1.454 | 42 | 0.250 | 22.602 |
| S3S-k3.0-X0-T0-n120-metals | 0.001 | 0.138 | 368 | 0.500 | -0.007 | -1.499 | 383 | 0.333 | 0.006 | 0.753 | -0.001 | -0.255 | 18 | 0.526 | 3.793 |
| S3S-k3.0-X0-T1-n60-metals | -0.009 | -0.913 | 367 | 0.000 | -0.014 | -2.362 | 383 | 0.250 | -0.004 | -0.458 | -0.008 | -1.472 | 26 | 0.552 | 8.719 |
| S3S-k3.0-X0-T1-n120-metals | -0.000 | -0.080 | 367 | 0.500 | -0.002 | -0.625 | 383 | 0.000 | 0.003 | 0.513 | -0.001 | -0.227 | 10 | 0.737 | 1.608 |
| S3S-k3.0-X1-T0-n60-metals | n/a | n/a | 0 | n/a | -0.006 | -0.781 | 344 | 0.333 | n/a | n/a | -0.000 | -0.006 | 12 | 0.143 | 3.145 |
| S3S-k3.0-X1-T0-n120-metals | n/a | n/a | 0 | n/a | 0.000 | 0.148 | 332 | 0.333 | n/a | n/a | 0.002 | 0.740 | 8 | 0.600 | 1.190 |
| S3S-k3.0-X1-T1-n60-metals | n/a | n/a | 0 | n/a | 0.001 | 0.208 | 344 | 0.333 | n/a | n/a | 0.001 | 0.288 | 8 | 0.429 | 1.002 |
| S3S-k3.0-X1-T1-n120-metals | n/a | n/a | 0 | n/a | 0.002 | 1.624 | 223 | 1.000 | n/a | n/a | 0.001 | 1.596 | 2 | 0.900 | 0.145 |
| S3S-k3.5-X0-T0-n60-metals | -0.008 | -0.720 | 368 | 0.500 | -0.014 | -1.829 | 383 | 0.250 | -0.004 | -0.410 | -0.005 | -0.726 | 26 | 0.278 | 7.944 |
| S3S-k3.5-X0-T0-n120-metals | -0.001 | -0.262 | 368 | 0.500 | -0.003 | -0.828 | 383 | 0.333 | 0.002 | 0.353 | -0.000 | -0.098 | 8 | 0.200 | 2.028 |
| S3S-k3.5-X0-T1-n60-metals | -0.006 | -0.916 | 367 | 0.000 | -0.002 | -1.215 | 383 | 0.000 | -0.004 | -0.701 | -0.001 | -0.682 | 10 | 0.737 | 3.016 |
| S3S-k3.5-X0-T1-n120-metals | -0.010 | -0.821 | 367 | 0.000 | -0.002 | -1.835 | 383 | 0.000 | -0.005 | -0.418 | -0.002 | -0.910 | 8 | 0.333 | 7.357 |
| S3S-k3.5-X1-T0-n60-metals | n/a | n/a | 0 | n/a | -0.002 | -0.354 | 342 | 0.333 | n/a | n/a | 0.001 | 0.149 | 8 | 0.333 | 2.213 |
| S3S-k3.5-X1-T0-n120-metals | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0.000 | 0.000 |
| S3S-k3.5-X1-T1-n60-metals | n/a | n/a | 0 | n/a | 0.001 | 0.472 | 183 | 0.500 | n/a | n/a | 0.001 | 0.663 | 2 | 0.833 | 0.531 |
| S3S-k3.5-X1-T1-n120-metals | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0.000 | 0.000 |
| S3S-k2.5-X0-T0-n60-indices | -0.020 | -0.692 | 311 | 0.375 | -0.067 | -1.228 | 184 | 0.375 | 0.023 | 0.816 | 0.016 | 0.304 | 242 | 0.000 | 22.855 |
| S3S-k2.5-X0-T0-n120-indices | -0.033 | -2.066 | 274 | 0.375 | -0.038 | -1.671 | 184 | 0.500 | -0.013 | -0.803 | 0.012 | 0.472 | 116 | 0.049 | 14.943 |
| S3S-k2.5-X0-T1-n60-indices | -0.034 | -1.652 | 311 | 0.250 | -0.043 | -1.294 | 184 | 0.500 | -0.009 | -0.438 | 0.042 | 1.145 | 222 | 0.026 | 18.095 |
| S3S-k2.5-X0-T1-n120-indices | -0.025 | -1.827 | 273 | 0.125 | -0.012 | -0.571 | 184 | 0.500 | -0.008 | -0.554 | 0.007 | 0.382 | 108 | 0.100 | 8.978 |
| S3S-k2.5-X1-T0-n60-indices | 0.023 | 1.393 | 207 | 0.571 | -0.020 | -0.568 | 184 | 0.500 | 0.035 | 2.012 | 0.021 | 0.615 | 88 | 0.000 | 7.819 |
| S3S-k2.5-X1-T0-n120-indices | 0.001 | 0.106 | 211 | 0.500 | -0.024 | -1.162 | 184 | 0.375 | 0.014 | 1.244 | 0.012 | 0.640 | 54 | 0.036 | 6.545 |
| S3S-k2.5-X1-T1-n60-indices | 0.004 | 0.392 | 206 | 0.600 | 0.000 | 0.005 | 184 | 0.625 | 0.009 | 0.846 | 0.031 | 1.240 | 72 | 0.027 | 4.979 |
| S3S-k2.5-X1-T1-n120-indices | 0.008 | 0.853 | 210 | 0.500 | -0.009 | -0.610 | 184 | 0.500 | 0.013 | 1.417 | 0.013 | 0.804 | 48 | 0.077 | 3.217 |
| S3S-k3.0-X0-T0-n60-indices | 0.009 | 0.454 | 270 | 0.500 | -0.066 | -1.286 | 184 | 0.375 | 0.029 | 1.479 | 0.048 | 0.906 | 142 | 0.014 | 13.882 |
| S3S-k3.0-X0-T0-n120-indices | -0.017 | -1.651 | 271 | 0.375 | -0.073 | -1.059 | 184 | 0.625 | -0.009 | -0.840 | -0.001 | -0.018 | 58 | 0.065 | 20.766 |
| S3S-k3.0-X0-T1-n60-indices | 0.002 | 0.150 | 270 | 0.625 | 0.004 | 0.149 | 184 | 0.500 | 0.015 | 1.180 | 0.037 | 1.366 | 140 | 0.014 | 4.001 |
| S3S-k3.0-X0-T1-n120-indices | -0.018 | -1.739 | 270 | 0.375 | -0.001 | -0.092 | 184 | 0.500 | -0.012 | -1.159 | 0.011 | 0.917 | 56 | 0.097 | 5.690 |
| S3S-k3.0-X1-T0-n60-indices | 0.020 | 1.931 | 206 | 1.000 | -0.027 | -1.196 | 184 | 0.500 | 0.026 | 2.395 | 0.006 | 0.265 | 52 | 0.037 | 6.134 |
| S3S-k3.0-X1-T0-n120-indices | 0.003 | 0.469 | 143 | 0.500 | -0.073 | -1.063 | 184 | 0.500 | 0.007 | 0.978 | -0.010 | -0.157 | 24 | 0.077 | 18.960 |
| S3S-k3.0-X1-T1-n60-indices | 0.011 | 1.733 | 206 | 0.800 | 0.008 | 0.485 | 184 | 0.625 | 0.014 | 2.148 | 0.035 | 1.964 | 48 | 0.040 | 3.352 |
| S3S-k3.0-X1-T1-n120-indices | 0.001 | 0.132 | 143 | 0.500 | -0.003 | -0.307 | 184 | 0.500 | 0.003 | 0.489 | 0.012 | 1.132 | 22 | 0.154 | 2.648 |
| S3S-k3.5-X0-T0-n60-indices | 0.013 | 1.196 | 270 | 0.714 | -0.021 | -0.640 | 184 | 0.375 | 0.021 | 1.815 | 0.040 | 1.199 | 66 | 0.000 | 7.042 |
| S3S-k3.5-X0-T0-n120-indices | -0.002 | -0.271 | 270 | 0.500 | -0.016 | -0.783 | 184 | 0.500 | 0.001 | 0.143 | 0.014 | 0.661 | 30 | 0.062 | 5.341 |
| S3S-k3.5-X0-T1-n60-indices | 0.003 | 0.642 | 270 | 0.667 | 0.015 | 0.802 | 184 | 0.375 | 0.007 | 1.226 | 0.034 | 1.800 | 62 | 0.031 | 3.371 |
| S3S-k3.5-X0-T1-n120-indices | -0.002 | -0.317 | 270 | 0.250 | 0.006 | 0.599 | 184 | 0.500 | 0.000 | 0.031 | 0.019 | 1.981 | 28 | 0.125 | 1.915 |
| S3S-k3.5-X1-T0-n60-indices | 0.091 | 1.905 | 22 | 0.750 | -0.007 | -0.400 | 184 | 0.571 | 0.103 | 2.058 | 0.016 | 0.949 | 22 | 0.000 | 2.737 |
| S3S-k3.5-X1-T0-n120-indices | 0.008 | 1.069 | 107 | 0.500 | -0.015 | -0.773 | 184 | 0.571 | 0.009 | 1.195 | 0.011 | 0.548 | 16 | 0.111 | 5.021 |
| S3S-k3.5-X1-T1-n60-indices | 0.024 | 1.675 | 15 | 0.500 | 0.019 | 1.451 | 184 | 0.571 | 0.029 | 1.864 | 0.018 | 1.372 | 20 | 0.000 | 1.009 |
| S3S-k3.5-X1-T1-n120-indices | 0.007 | 1.371 | 107 | 1.000 | 0.008 | 1.022 | 184 | 0.667 | 0.008 | 1.450 | 0.019 | 2.280 | 14 | 0.222 | 1.026 |
| S3S-k2.5-X0-T0-n60-all | -0.052 | -2.153 | 405 | 0.182 | -0.113 | -3.537 | 353 | 0.333 | 0.002 | 0.065 | -0.006 | -0.170 | 304 | 0.146 | 46.735 |
| S3S-k2.5-X0-T0-n120-all | -0.029 | -2.459 | 398 | 0.273 | -0.056 | -4.354 | 353 | 0.364 | -0.014 | -1.254 | 0.007 | 0.471 | 136 | 0.244 | 26.882 |
| S3S-k2.5-X0-T1-n60-all | -0.051 | -1.792 | 405 | 0.200 | -0.064 | -2.927 | 353 | 0.333 | -0.027 | -0.968 | 0.006 | 0.268 | 258 | 0.241 | 35.893 |
| S3S-k2.5-X0-T1-n120-all | -0.017 | -1.651 | 372 | 0.200 | -0.040 | -3.134 | 353 | 0.364 | -0.006 | -0.598 | 0.004 | 0.329 | 118 | 0.330 | 18.604 |
| S3S-k2.5-X1-T0-n60-all | 0.020 | 1.220 | 194 | 0.750 | -0.033 | -1.577 | 353 | 0.455 | 0.030 | 1.738 | 0.015 | 0.722 | 114 | 0.066 | 13.260 |
| S3S-k2.5-X1-T0-n120-all | 0.006 | 0.665 | 198 | 1.000 | -0.020 | -1.821 | 353 | 0.455 | 0.014 | 1.397 | 0.009 | 0.820 | 68 | 0.190 | 7.692 |
| S3S-k2.5-X1-T1-n60-all | 0.002 | 0.147 | 193 | 0.750 | -0.013 | -0.931 | 353 | 0.545 | 0.006 | 0.530 | 0.018 | 1.289 | 86 | 0.157 | 7.976 |
| S3S-k2.5-X1-T1-n120-all | 0.010 | 1.216 | 197 | 1.000 | -0.015 | -1.728 | 353 | 0.455 | 0.015 | 1.718 | 0.007 | 0.858 | 54 | 0.308 | 6.132 |
| S3S-k3.0-X0-T0-n60-all | -0.029 | -1.066 | 398 | 0.455 | -0.180 | -5.987 | 353 | 0.417 | -0.009 | -0.352 | -0.000 | -0.011 | 184 | 0.080 | 53.832 |
| S3S-k3.0-X0-T0-n120-all | -0.011 | -1.086 | 398 | 0.400 | -0.068 | -1.890 | 353 | 0.364 | -0.003 | -0.304 | -0.001 | -0.020 | 72 | 0.280 | 26.608 |
| S3S-k3.0-X0-T1-n60-all | -0.010 | -0.833 | 397 | 0.500 | -0.037 | -2.253 | 353 | 0.417 | 0.003 | 0.216 | 0.022 | 1.412 | 166 | 0.170 | 16.368 |
| S3S-k3.0-X0-T1-n120-all | -0.013 | -1.465 | 397 | 0.364 | -0.018 | -2.251 | 353 | 0.364 | -0.004 | -0.560 | 0.006 | 0.966 | 66 | 0.340 | 11.545 |
| S3S-k3.0-X1-T0-n60-all | 0.017 | 1.625 | 193 | 0.800 | -0.018 | -1.307 | 353 | 0.455 | 0.022 | 2.025 | 0.005 | 0.354 | 64 | 0.059 | 7.617 |
| S3S-k3.0-X1-T0-n120-all | 0.004 | 0.468 | 130 | 0.500 | -0.040 | -1.111 | 353 | 0.545 | 0.008 | 0.978 | -0.002 | -0.070 | 30 | 0.348 | 19.640 |
| S3S-k3.0-X1-T1-n60-all | 0.009 | 1.386 | 193 | 0.750 | 0.007 | 0.787 | 353 | 0.636 | 0.012 | 1.759 | 0.021 | 2.177 | 58 | 0.094 | 3.346 |
| S3S-k3.0-X1-T1-n120-all | 0.001 | 0.133 | 130 | 0.500 | -0.001 | -0.118 | 353 | 0.600 | 0.004 | 0.488 | 0.006 | 1.149 | 24 | 0.478 | 2.648 |
| S3S-k3.5-X0-T0-n60-all | -0.002 | -0.134 | 398 | 0.500 | -0.080 | -3.740 | 353 | 0.250 | 0.006 | 0.501 | 0.011 | 0.525 | 90 | 0.118 | 29.894 |
| S3S-k3.5-X0-T0-n120-all | -0.003 | -0.466 | 398 | 0.429 | -0.019 | -1.735 | 353 | 0.300 | 0.001 | 0.202 | 0.006 | 0.537 | 38 | 0.095 | 8.010 |
| S3S-k3.5-X0-T1-n60-all | -0.004 | -0.578 | 397 | 0.500 | -0.012 | -1.157 | 353 | 0.273 | -0.001 | -0.103 | 0.014 | 1.336 | 74 | 0.275 | 9.210 |
| S3S-k3.5-X0-T1-n120-all | -0.011 | -0.880 | 397 | 0.167 | -0.003 | -0.670 | 353 | 0.333 | -0.005 | -0.420 | 0.008 | 1.637 | 34 | 0.227 | 7.357 |
| S3S-k3.5-X1-T0-n60-all | 0.189 | 2.038 | 9 | 1.000 | -0.002 | -0.195 | 353 | 0.500 | 0.207 | 2.108 | 0.004 | 0.399 | 32 | 0.059 | 3.370 |
| S3S-k3.5-X1-T0-n120-all | 0.009 | 1.072 | 94 | 0.500 | -0.008 | -0.774 | 353 | 0.571 | 0.011 | 1.194 | 0.006 | 0.548 | 16 | 0.111 | 5.021 |
| S3S-k3.5-X1-T1-n60-all | 0.065 | 1.490 | 2 | n/a | 0.011 | 1.593 | 353 | 0.556 | 0.077 | 1.932 | 0.011 | 1.553 | 22 | 0.312 | 1.009 |
| S3S-k3.5-X1-T1-n120-all | 0.008 | 1.381 | 94 | 1.000 | 0.004 | 1.022 | 353 | 0.667 | 0.009 | 1.450 | 0.010 | 2.268 | 14 | 0.222 | 1.026 |

| id | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd |
|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-metals | -1134.4 | 153.8 | 0 | 1144.0 | -2278.4 | -1016.2 |
| S3S-k2.5-X0-T0-n120-metals | -192.1 | 38.5 | 0 | 217.7 | -409.9 | -153.6 |
| S3S-k2.5-X0-T1-n60-metals | -1546.3 | 83.5 | 0 | 533.7 | -2080.0 | -1467.3 |
| S3S-k2.5-X0-T1-n120-metals | -53.0 | 20.0 | 0 | 233.6 | -286.6 | -33.0 |
| S3S-k2.5-X1-T0-n60-metals | -16.8 | 79.9 | 0 | 159.7 | -176.5 | 63.1 |
| S3S-k2.5-X1-T0-n120-metals | 109.2 | 21.4 | 0 | 17.1 | 92.1 | 130.6 |
| S3S-k2.5-X1-T1-n60-metals | -184.4 | 28.6 | 0 | -111.1 | -73.4 | -155.9 |
| S3S-k2.5-X1-T1-n120-metals | 42.5 | 12.0 | 0 | 60.7 | -18.2 | 54.5 |
| S3S-k3.0-X0-T0-n60-metals | -1591.5 | 86.5 | 0 | 455.3 | -2046.8 | -1450.6 |
| S3S-k3.0-X0-T0-n120-metals | 134.8 | 29.5 | 0 | 357.7 | -222.9 | 163.5 |
| S3S-k3.0-X0-T1-n60-metals | -604.0 | 44.5 | 0 | 244.6 | -848.6 | -482.9 |
| S3S-k3.0-X0-T1-n120-metals | 87.6 | 15.6 | 0 | 173.6 | -86.0 | 79.4 |
| S3S-k3.0-X1-T0-n60-metals | -35.5 | 30.3 | 0 | 180.2 | -215.6 | -5.2 |
| S3S-k3.0-X1-T0-n120-metals | 86.5 | 13.6 | 0 | 71.6 | 14.9 | 76.8 |
| S3S-k3.0-X1-T1-n60-metals | 15.1 | 16.6 | 0 | -7.6 | 22.7 | 31.7 |
| S3S-k3.0-X1-T1-n120-metals | 28.3 | 3.0 | 0 | -7.3 | 35.6 | 31.3 |
| S3S-k3.5-X0-T0-n60-metals | -483.6 | 49.3 | 0 | 310.8 | -794.4 | -362.2 |
| S3S-k3.5-X0-T0-n120-metals | 27.7 | 12.4 | 0 | 204.4 | -176.7 | 40.2 |
| S3S-k3.5-X0-T1-n60-metals | -208.8 | 15.5 | 0 | 72.8 | -281.6 | -193.4 |
| S3S-k3.5-X0-T1-n120-metals | -242.9 | 11.3 | 0 | 192.9 | -435.8 | -253.8 |
| S3S-k3.5-X1-T0-n60-metals | 44.9 | 15.3 | 0 | 108.7 | -63.9 | 24.8 |
| S3S-k3.5-X1-T0-n120-metals | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X1-T1-n60-metals | 16.0 | 5.9 | 0 | 0.5 | 15.5 | 21.9 |
| S3S-k3.5-X1-T1-n120-metals | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X0-T0-n60-indices | 1128.9 | 250.1 | 0 | 2894.7 | -1765.8 | 984.7 |
| S3S-k2.5-X0-T0-n120-indices | -261.0 | 62.2 | 0 | 1233.3 | -1494.3 | -150.6 |
| S3S-k2.5-X0-T1-n60-indices | 89.5 | 140.7 | 0 | 1804.6 | -1715.0 | 467.7 |
| S3S-k2.5-X0-T1-n120-indices | 26.3 | 50.9 | 0 | 918.0 | -891.7 | -84.6 |
| S3S-k2.5-X1-T0-n60-indices | 1125.2 | 91.2 | 0 | 1032.2 | 93.0 | 1136.5 |
| S3S-k2.5-X1-T0-n120-indices | 346.5 | 32.5 | 0 | 758.8 | -412.3 | 519.6 |
| S3S-k2.5-X1-T1-n60-indices | 743.9 | 48.8 | 0 | 666.9 | 77.0 | 779.7 |
| S3S-k2.5-X1-T1-n120-indices | 470.7 | 24.9 | 0 | 490.4 | -19.6 | 503.2 |
| S3S-k3.0-X0-T0-n60-indices | 979.4 | 157.1 | 0 | 1971.5 | -992.1 | 1723.5 |
| S3S-k3.0-X0-T0-n120-indices | -371.1 | 48.3 | 0 | 1366.7 | -1737.8 | -325.2 |
| S3S-k3.0-X0-T1-n60-indices | 1364.5 | 91.9 | 0 | 1259.1 | 105.4 | 1133.0 |
| S3S-k3.0-X0-T1-n120-indices | -18.6 | 24.9 | 0 | 488.2 | -506.8 | -121.0 |
| S3S-k3.0-X1-T0-n60-indices | 578.2 | 48.4 | 0 | 676.8 | -98.6 | 656.9 |
| S3S-k3.0-X1-T0-n120-indices | -170.6 | 31.7 | 0 | 1112.0 | -1282.7 | -152.4 |
| S3S-k3.0-X1-T1-n60-indices | 859.8 | 33.8 | 0 | 480.0 | 379.8 | 974.6 |
| S3S-k3.0-X1-T1-n120-indices | 237.6 | 11.4 | 0 | 285.3 | -47.7 | 265.9 |
| S3S-k3.5-X0-T0-n60-indices | 1007.9 | 81.9 | 0 | 1065.2 | -57.3 | 1358.8 |
| S3S-k3.5-X0-T0-n120-indices | 188.0 | 19.8 | 0 | 537.3 | -349.2 | 271.8 |
| S3S-k3.5-X0-T1-n60-indices | 923.4 | 39.7 | 0 | 550.3 | 373.1 | 831.4 |
| S3S-k3.5-X0-T1-n120-indices | 342.3 | 11.4 | 0 | 296.1 | 46.2 | 353.5 |
| S3S-k3.5-X1-T0-n60-indices | 485.0 | 23.9 | 0 | 417.0 | 68.0 | 531.8 |
| S3S-k3.5-X1-T0-n120-indices | 225.0 | 14.7 | 0 | 425.3 | -200.4 | 294.1 |
| S3S-k3.5-X1-T1-n60-indices | 616.0 | 14.1 | 0 | 231.7 | 384.3 | 384.1 |
| S3S-k3.5-X1-T1-n120-indices | 426.3 | 7.3 | 0 | 194.8 | 231.5 | 447.4 |
| S3S-k2.5-X0-T0-n60-all | -391.8 | 338.4 | 0 | 4252.1 | -4643.9 | -262.4 |
| S3S-k2.5-X0-T0-n120-all | -475.3 | 88.5 | 0 | 2212.9 | -2688.2 | -322.2 |
| S3S-k2.5-X0-T1-n60-all | -1026.5 | 199.8 | 0 | 2552.1 | -3578.6 | -926.5 |
| S3S-k2.5-X0-T1-n120-all | 123.1 | 67.5 | 0 | 1969.5 | -1846.4 | -117.6 |
| S3S-k2.5-X1-T0-n60-all | 1044.2 | 171.2 | 0 | 1822.3 | -778.1 | 1146.3 |
| S3S-k2.5-X1-T0-n120-all | 496.4 | 52.5 | 0 | 1082.5 | -586.0 | 606.3 |
| S3S-k2.5-X1-T1-n60-all | 559.5 | 77.1 | 0 | 1008.9 | -449.3 | 781.9 |
| S3S-k2.5-X1-T1-n120-all | 513.2 | 37.0 | 0 | 833.5 | -320.2 | 557.7 |
| S3S-k3.0-X0-T0-n60-all | -440.0 | 220.0 | 0 | 4898.2 | -5338.3 | -479.5 |
| S3S-k3.0-X0-T0-n120-all | -151.0 | 67.6 | 0 | 2390.5 | -2541.5 | -228.9 |
| S3S-k3.0-X0-T1-n60-all | 552.8 | 134.8 | 0 | 2168.1 | -1615.3 | 899.2 |
| S3S-k3.0-X0-T1-n120-all | 37.6 | 40.1 | 0 | 1124.8 | -1087.2 | 41.6 |
| S3S-k3.0-X1-T0-n60-all | 527.2 | 78.5 | 0 | 856.2 | -329.0 | 620.0 |
| S3S-k3.0-X1-T0-n120-all | -217.6 | 38.2 | 0 | 1136.1 | -1353.7 | -50.2 |
| S3S-k3.0-X1-T1-n60-all | 918.7 | 52.0 | 0 | 480.3 | 438.4 | 1009.7 |
| S3S-k3.0-X1-T1-n120-all | 266.0 | 14.4 | 0 | 278.1 | -12.1 | 273.5 |
| S3S-k3.5-X0-T0-n60-all | 650.1 | 133.7 | 0 | 3205.2 | -2555.2 | 616.4 |
| S3S-k3.5-X0-T0-n120-all | 192.7 | 30.7 | 0 | 969.1 | -776.4 | 254.8 |
| S3S-k3.5-X0-T1-n60-all | 596.1 | 56.2 | 0 | 1192.9 | -596.8 | 459.6 |
| S3S-k3.5-X0-T1-n120-all | 114.5 | 21.6 | 0 | 639.0 | -524.6 | 86.9 |
| S3S-k3.5-X1-T0-n60-all | 491.4 | 42.3 | 0 | 398.7 | 92.7 | 333.8 |
| S3S-k3.5-X1-T0-n120-all | 225.0 | 14.7 | 0 | 425.3 | -200.4 | 294.1 |
| S3S-k3.5-X1-T1-n60-all | 631.9 | 20.1 | 0 | 232.1 | 399.8 | 406.0 |
| S3S-k3.5-X1-T1-n120-all | 426.3 | 7.3 | 0 | 194.8 | 231.5 | 447.4 |

Per pair and part (USD): `tables/c_P3-0104_per_pair.csv`; per year `tables/c_P3-0104_per_year.csv.gz`; per instrument `tables/c_P3-0104_per_instrument.csv.gz`.

## s3s part 2, energy (24 definitions) (run P3-0105, counted)

Definitions 24; part-A passers 0; survivors 0; definitions without a trade 20; with at least 100 part-A weeks 0.

| id | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | zero_A_mean | zero_A_t | zero_B_mean | zero_B_t | tickets | declined_share | max_dd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-energy | n/a | n/a | 0 | n/a | -0.173 | -2.037 | 188 | 0.500 | n/a | n/a | -0.042 | -0.560 | 4 | 0 | 33.886 |
| S3S-k2.5-X0-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k2.5-X0-T1-n60-energy | n/a | n/a | 0 | n/a | -0.089 | -2.113 | 188 | 0.500 | n/a | n/a | -0.024 | -0.608 | 4 | 0 | 18.372 |
| S3S-k2.5-X0-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k2.5-X1-T0-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k2.5-X1-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k2.5-X1-T1-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k2.5-X1-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X0-T0-n60-energy | n/a | n/a | 0 | n/a | -0.125 | -2.035 | 188 | 0.500 | n/a | n/a | -0.030 | -0.528 | 4 | 0 | 25.769 |
| S3S-k3.0-X0-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X0-T1-n60-energy | n/a | n/a | 0 | n/a | -0.074 | -2.082 | 187 | 0.500 | n/a | n/a | -0.019 | -0.553 | 4 | 0 | 15.827 |
| S3S-k3.0-X0-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X1-T0-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X1-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X1-T1-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.0-X1-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X0-T0-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X0-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X0-T1-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X0-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X1-T0-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X1-T0-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X1-T1-n60-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |
| S3S-k3.5-X1-T1-n120-energy | n/a | n/a | 0 | n/a | n/a | n/a | 0 | n/a | n/a | n/a | n/a | n/a | 0 | 0 | 0.000 |

| id | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd |
|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-energy | -854.0 | 3.8 | 0 | 2022.4 | -2876.5 | -850.2 |
| S3S-k2.5-X0-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X0-T1-n60-energy | -468.2 | 2.3 | 0 | 1094.2 | -1562.4 | -465.9 |
| S3S-k2.5-X0-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X1-T0-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X1-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X1-T1-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k2.5-X1-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X0-T0-n60-energy | -594.5 | 3.2 | 0 | 1551.4 | -2145.9 | -591.3 |
| S3S-k3.0-X0-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X0-T1-n60-energy | -364.4 | 2.0 | 0 | 952.1 | -1316.5 | -362.4 |
| S3S-k3.0-X0-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X1-T0-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X1-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X1-T1-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.0-X1-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X0-T0-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X0-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X0-T1-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X0-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X1-T0-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X1-T0-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X1-T1-n60-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |
| S3S-k3.5-X1-T1-n120-energy | 0.0 | 0.0 | 0 | 0.0 | 0.0 | 0.0 |

Per pair and part (USD): `tables/c_P3-0105_per_pair.csv`; per year `tables/c_P3-0105_per_year.csv.gz`; per instrument `tables/c_P3-0105_per_instrument.csv.gz`.

## s3s part 2, shares (24 definitions) (run P3-0106, counted)

Definitions 24; part-A passers 0; survivors 0; definitions without a trade 0; with at least 100 part-A weeks 24.

| id | A_mean | A_t | A_weeks | A_pos | B_mean | B_t | B_weeks | B_pos | zero_A_mean | zero_A_t | zero_B_mean | zero_B_t | tickets | declined_share | max_dd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-shares | -0.028 | -1.657 | 547 | 0.500 | 0.028 | 0.453 | 105 | 0.667 | 0.019 | 1.168 | 0.058 | 0.942 | 90 | 0 | 18.834 |
| S3S-k2.5-X0-T0-n120-shares | -0.023 | -1.746 | 536 | 0.000 | -0.049 | -1.768 | 105 | 0.667 | -0.000 | -0.019 | 0.012 | 0.540 | 54 | 0 | 16.843 |
| S3S-k2.5-X0-T1-n60-shares | -0.018 | -0.431 | 546 | 0.500 | 0.008 | 0.324 | 105 | 0.500 | 0.013 | 0.325 | 0.024 | 1.014 | 91 | 0 | 30.891 |
| S3S-k2.5-X0-T1-n120-shares | -0.011 | -1.787 | 535 | 0.500 | -0.026 | -1.453 | 105 | 0.667 | -0.000 | -0.062 | 0.005 | 0.307 | 48 | 0 | 8.407 |
| S3S-k2.5-X1-T0-n60-shares | -0.026 | -1.523 | 434 | 0.500 | 0.000 | n/a | 105 | n/a | -0.003 | -0.166 | 0.000 | n/a | 18 | 0 | 10.876 |
| S3S-k2.5-X1-T0-n120-shares | -0.008 | -0.587 | 393 | 0.500 | 0.000 | n/a | 105 | n/a | 0.009 | 0.906 | 0.000 | n/a | 18 | 0 | 5.043 |
| S3S-k2.5-X1-T1-n60-shares | -0.013 | -0.254 | 433 | 0.500 | 0.000 | n/a | 105 | n/a | -0.000 | -0.005 | 0.000 | n/a | 19 | 0 | 28.482 |
| S3S-k2.5-X1-T1-n120-shares | -0.005 | -0.930 | 433 | 0.500 | 0.000 | n/a | 105 | n/a | 0.003 | 0.463 | 0.000 | n/a | 18 | 0 | 2.581 |
| S3S-k3.0-X0-T0-n60-shares | -0.032 | -0.650 | 532 | 0.000 | 0.010 | 0.299 | 105 | 0.500 | 0.007 | 0.138 | 0.029 | 0.880 | 65 | 0 | 35.874 |
| S3S-k3.0-X0-T0-n120-shares | -0.022 | -0.683 | 500 | 0.500 | -0.026 | -1.503 | 105 | 1.000 | 0.005 | 0.159 | 0.015 | 1.240 | 36 | 0 | 14.931 |
| S3S-k3.0-X0-T1-n60-shares | -0.014 | -1.751 | 531 | 0.500 | 0.006 | 0.340 | 105 | 0.500 | 0.006 | 0.817 | 0.017 | 0.998 | 64 | 0 | 8.897 |
| S3S-k3.0-X0-T1-n120-shares | 0.001 | 0.079 | 500 | 0.000 | -0.011 | -0.852 | 105 | 0.750 | 0.015 | 1.170 | 0.012 | 1.028 | 32 | 0 | 5.490 |
| S3S-k3.0-X1-T0-n60-shares | -0.015 | -0.292 | 434 | 0.500 | 0.000 | n/a | 105 | n/a | 0.000 | 0.002 | 0.000 | n/a | 17 | 0 | 28.814 |
| S3S-k3.0-X1-T0-n120-shares | -0.007 | -0.867 | 434 | 0.000 | 0.000 | n/a | 105 | n/a | 0.002 | 0.344 | 0.000 | n/a | 12 | 0 | 3.152 |
| S3S-k3.0-X1-T1-n60-shares | -0.011 | -1.351 | 433 | 0.500 | 0.000 | n/a | 105 | n/a | 0.002 | 0.222 | 0.000 | n/a | 18 | 0 | 6.124 |
| S3S-k3.0-X1-T1-n120-shares | 0.004 | 0.404 | 433 | 0.500 | 0.000 | n/a | 105 | n/a | 0.011 | 1.022 | 0.000 | n/a | 12 | 0 | 2.329 |
| S3S-k3.5-X0-T0-n60-shares | -0.022 | -1.408 | 466 | 0.000 | 0.021 | 1.045 | 105 | 0.750 | 0.006 | 0.452 | 0.025 | 1.214 | 34 | 0 | 10.912 |
| S3S-k3.5-X0-T0-n120-shares | -0.011 | -0.933 | 466 | 0.000 | -0.017 | -1.221 | 105 | 1.000 | 0.003 | 0.322 | 0.011 | 0.985 | 20 | 0 | 7.512 |
| S3S-k3.5-X0-T1-n60-shares | -0.017 | -2.249 | 465 | 0.500 | 0.018 | 1.387 | 105 | 0.750 | -0.004 | -0.540 | 0.020 | 1.531 | 32 | 0 | 8.454 |
| S3S-k3.5-X0-T1-n120-shares | -0.002 | -0.184 | 465 | 0.000 | -0.005 | -0.530 | 105 | 1.000 | 0.007 | 0.899 | 0.008 | 1.005 | 20 | 0 | 4.181 |
| S3S-k3.5-X1-T0-n60-shares | -0.017 | -1.221 | 434 | 0.500 | 0.000 | n/a | 105 | n/a | 0.002 | 0.195 | 0.000 | n/a | 16 | 0 | 7.576 |
| S3S-k3.5-X1-T0-n120-shares | -0.004 | -0.814 | 434 | 0.500 | 0.000 | n/a | 105 | n/a | 0.001 | 0.220 | 0.000 | n/a | 6 | 0 | 2.094 |
| S3S-k3.5-X1-T1-n60-shares | -0.013 | -1.833 | 433 | 0.500 | 0.000 | n/a | 105 | n/a | -0.004 | -0.610 | 0.000 | n/a | 16 | 0 | 6.286 |
| S3S-k3.5-X1-T1-n120-shares | 0.003 | 0.510 | 433 | 1.000 | 0.000 | n/a | 105 | n/a | 0.007 | 1.057 | 0.000 | n/a | 6 | 0 | 1.460 |

| id | gross_usd | spread_usd | commission_usd | financing_usd | net_usd | zero_net_usd |
|---|---|---|---|---|---|---|
| S3S-k2.5-X0-T0-n60-shares | -189.1 | 1708.7 | 205.6 | 816.3 | -1210.9 | 1728.5 |
| S3S-k2.5-X0-T0-n120-shares | -681.0 | 780.1 | 89.4 | 876.4 | -1646.8 | 91.5 |
| S3S-k2.5-X0-T1-n60-shares | -485.0 | 1228.3 | 140.3 | 458.7 | -1084.0 | 763.4 |
| S3S-k2.5-X0-T1-n120-shares | -287.0 | 314.4 | 37.9 | 478.9 | -803.8 | 25.7 |
| S3S-k2.5-X1-T0-n60-shares | -729.6 | 606.5 | 65.4 | 276.7 | -1071.7 | -135.0 |
| S3S-k2.5-X1-T0-n120-shares | -111.2 | 448.1 | 48.8 | 152.8 | -312.8 | 333.0 |
| S3S-k2.5-X1-T1-n60-shares | -653.9 | 425.2 | 42.6 | 66.0 | -762.5 | -243.1 |
| S3S-k2.5-X1-T1-n120-shares | -105.4 | 210.4 | 22.8 | 107.3 | -235.4 | 107.4 |
| S3S-k3.0-X0-T0-n60-shares | -1152.0 | 1436.1 | 166.9 | 476.3 | -1795.2 | 333.4 |
| S3S-k3.0-X0-T0-n120-shares | -574.4 | 852.2 | 96.5 | 737.6 | -1408.5 | 287.2 |
| S3S-k3.0-X0-T1-n60-shares | -177.7 | 665.7 | 80.1 | 422.9 | -680.7 | 513.1 |
| S3S-k3.0-X0-T1-n120-shares | 431.2 | 417.6 | 45.8 | 471.2 | -85.7 | 873.6 |
| S3S-k3.0-X1-T0-n60-shares | -726.3 | 507.3 | 51.4 | 79.7 | -857.5 | -235.7 |
| S3S-k3.0-X1-T0-n120-shares | -125.9 | 223.6 | 24.2 | 154.4 | -304.5 | 98.7 |
| S3S-k3.0-X1-T1-n60-shares | -222.5 | 288.2 | 31.3 | 200.3 | -454.1 | 66.4 |
| S3S-k3.0-X1-T1-n120-shares | 317.9 | 164.2 | 17.7 | 116.4 | 183.7 | 488.2 |
| S3S-k3.5-X0-T0-n60-shares | -243.9 | 755.5 | 84.6 | 453.6 | -782.1 | 529.2 |
| S3S-k3.5-X0-T0-n120-shares | -137.0 | 384.8 | 41.0 | 484.8 | -662.8 | 251.5 |
| S3S-k3.5-X0-T1-n60-shares | -298.6 | 329.6 | 37.3 | 258.6 | -594.5 | 29.0 |
| S3S-k3.5-X0-T1-n120-shares | 171.2 | 243.2 | 26.0 | 272.6 | -127.4 | 420.7 |
| S3S-k3.5-X1-T0-n60-shares | -363.7 | 459.7 | 50.4 | 293.4 | -707.5 | 85.8 |
| S3S-k3.5-X1-T0-n120-shares | -93.0 | 130.3 | 14.1 | 69.5 | -176.7 | 38.1 |
| S3S-k3.5-X1-T1-n60-shares | -376.3 | 201.9 | 22.0 | 166.9 | -565.2 | -181.3 |
| S3S-k3.5-X1-T1-n120-shares | 211.8 | 98.8 | 10.7 | 53.4 | 147.8 | 313.5 |

Per pair and part (USD): `tables/c_P3-0106_per_pair.csv`; per year `tables/c_P3-0106_per_year.csv.gz`; per instrument `tables/c_P3-0106_per_instrument.csv.gz`.

