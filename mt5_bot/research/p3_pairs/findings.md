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

