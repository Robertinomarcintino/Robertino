# Search stage 3f: indicator and pattern families I1 to I16, findings

Main run P3-0037. Footer of every table and figure: `run P3-0037 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03`.

Zero-cost diagnostic run P3-0038 (spread 0 and commission 0, everything else identical; separate logged run, no new variant, nothing added to N). Footer: `run P3-0038 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03 | zero-cost diagnostic of P3-0037 (spread 0, commission 0)`.

Discovery data only (programme v1.9 s3f, common parts of s3c). Costs: effective spread of the entry hour (D-035 test, D-034 history start) and published round-trip commission, no financing. A definition is a family x filter x exit in one stage-1 cell; every one counts toward N, including those that produced no trade. Parts A and B are the stage-1 inner split by entry time; passing part B is not confirmation. Opening-range breakout is not part of this run (needs M15 bars).

## 1. Counts

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 2950 | 0 | 0 | 3.98 | 0.0916 | 20 |
| tf=D1 | 1500 | 0 | 0 | 2.02 | 0.0466 | 13 |
| tf=H1 | 450 | 0 | 0 | 0.61 | 0.0140 | 0 |
| tf=H4 | 1000 | 0 | 0 | 1.35 | 0.0311 | 7 |

`tested` = definitions x cells. Expected by chance = tested x 0.00135 for part A, then x 0.023 for part B. These expectations treat definitions as independent; they are not (the same family with three exits, or with and without a filter, shares most trades), so the real chance count differs.

| family | tested | passed_A | survivors | defs_with_no_trade |
|---|---|---|---|---|
| I1 | 177 | 0 | 0 | 0 |
| I2 | 177 | 0 | 0 | 12 |
| I3 | 236 | 0 | 0 | 0 |
| I4 | 177 | 0 | 0 | 0 |
| I5 | 177 | 0 | 0 | 0 |
| I6 | 177 | 0 | 0 | 0 |
| I7 | 236 | 0 | 0 | 0 |
| I8 | 177 | 0 | 0 | 0 |
| I9 | 118 | 0 | 0 | 0 |
| I10 | 118 | 0 | 0 | 0 |
| I11 | 177 | 0 | 0 | 0 |
| I12 | 177 | 0 | 0 | 0 |
| I13 | 177 | 0 | 0 | 0 |
| I14 | 236 | 0 | 0 | 8 |
| I15 | 236 | 0 | 0 | 0 |
| I16 | 177 | 0 | 0 | 0 |

## 2. Pooled mean R per trade by family

Trade-weighted over all definitions (filters, exits) and all cells; R after costs. Net = main run. Zero cost = diagnostic run. Cost per trade in R = zero-cost mean minus net mean (the trade sets differ slightly because zero spread changes which stop orders fill and which stops are hit, so this is not a per-trade difference on identical trades).

| setup | name | n_A | mean_A | n_B | mean_B | zmean_A | zmean_B | cost_A | cost_B |
|---|---|---|---|---|---|---|---|---|---|
| I1 | RSI oversold turn | 330657 | -0.103 | 213322 | -0.112 | -0.044 | -0.035 | +0.059 | +0.078 |
| I2 | RSI divergence | 56186 | -0.065 | 36643 | -0.085 | -0.017 | -0.019 | +0.048 | +0.066 |
| I3 | RSI(2) pullback in an up-trend | 868640 | -0.031 | 578642 | -0.061 | +0.023 | +0.012 | +0.053 | +0.074 |
| I4 | MACD signal cross | 347078 | -0.052 | 218324 | -0.063 | -0.011 | -0.009 | +0.041 | +0.054 |
| I5 | MACD zero cross | 169529 | -0.015 | 102123 | -0.040 | +0.016 | +0.000 | +0.031 | +0.040 |
| I6 | MACD divergence | 197052 | -0.062 | 124735 | -0.081 | -0.007 | -0.005 | +0.055 | +0.075 |
| I7 | Bollinger re-entry | 798027 | -0.106 | 495978 | -0.124 | -0.037 | -0.033 | +0.068 | +0.091 |
| I8 | Bollinger squeeze breakout | 93183 | -0.037 | 58158 | -0.067 | +0.020 | +0.004 | +0.056 | +0.070 |
| I9 | Turtle 20 | 404524 | -0.120 | 262191 | -0.154 | -0.081 | -0.098 | +0.040 | +0.056 |
| I10 | Turtle 55 | 236375 | -0.147 | 155773 | -0.205 | -0.110 | -0.151 | +0.037 | +0.054 |
| I11 | Engulfing | 138956 | -0.048 | 106591 | -0.104 | -0.006 | -0.047 | +0.042 | +0.057 |
| I12 | Pin bar | 163774 | -0.100 | 101442 | -0.124 | -0.046 | -0.053 | +0.054 | +0.070 |
| I13 | Inside-bar break | 596581 | -0.159 | 348991 | -0.150 | -0.108 | -0.076 | +0.051 | +0.073 |
| I14 | Double bottom | 29540 | -0.017 | 17897 | -0.042 | +0.009 | -0.009 | +0.026 | +0.033 |
| I15 | Inverse head and shoulders | 87313 | -0.024 | 56078 | -0.045 | +0.005 | -0.005 | +0.029 | +0.040 |
| I16 | Flag | 85264 | -0.060 | 66322 | -0.090 | -0.025 | -0.044 | +0.035 | +0.045 |

Columns: `mean_A` / `mean_B` net, part A / part B; `zmean_*` zero cost; `cost_*` cost per trade in R.

By group of families:

| group | n_A | mean_A | n_B | mean_B | zmean_A | zmean_B | cost_A | cost_B |
|---|---|---|---|---|---|---|---|---|
| RSI | 1255483 | -0.051 | 828607 | -0.076 | +0.003 | -0.001 | +0.055 | +0.074 |
| MACD | 713659 | -0.046 | 445182 | -0.063 | -0.003 | -0.006 | +0.043 | +0.057 |
| Bollinger | 891210 | -0.098 | 554136 | -0.118 | -0.031 | -0.029 | +0.067 | +0.089 |
| Turtle | 640899 | -0.130 | 417964 | -0.173 | -0.091 | -0.118 | +0.039 | +0.055 |
| Candle | 899311 | -0.131 | 557024 | -0.136 | -0.081 | -0.066 | +0.050 | +0.070 |
| Chart | 202117 | -0.038 | 140297 | -0.066 | -0.007 | -0.024 | +0.031 | +0.042 |

By timeframe (all families):

| tf | n_A | mean_A | n_B | mean_B | zmean_A | zmean_B | cost_A | cost_B |
|---|---|---|---|---|---|---|---|---|
| H1 | 3287735 | -0.100 | 2087268 | -0.112 | -0.043 | -0.031 | +0.057 | +0.081 |
| H4 | 936948 | -0.058 | 602430 | -0.087 | -0.023 | -0.046 | +0.035 | +0.041 |
| D1 | 377996 | -0.027 | 253512 | -0.104 | +0.011 | -0.060 | +0.038 | +0.044 |

## 3. Win rate, average win and average loss (net, R)

| setup | win%_A | avg_win_A | avg_loss_A | win%_B | avg_win_B | avg_loss_B |
|---|---|---|---|---|---|---|
| I1 | 26.1% | +2.138 | -0.900 | 26.0% | +2.146 | -0.911 |
| I2 | 28.3% | +1.961 | -0.867 | 28.2% | +1.929 | -0.880 |
| I3 | 37.1% | +1.411 | -0.887 | 35.1% | +1.496 | -0.910 |
| I4 | 30.3% | +1.745 | -0.836 | 29.7% | +1.788 | -0.850 |
| I5 | 34.6% | +1.387 | -0.761 | 32.7% | +1.475 | -0.781 |
| I6 | 27.8% | +2.034 | -0.875 | 27.4% | +2.065 | -0.896 |
| I7 | 30.1% | +1.839 | -0.947 | 29.5% | +1.867 | -0.961 |
| I8 | 28.1% | +2.126 | -0.888 | 27.4% | +2.132 | -0.901 |
| I9 | 30.5% | +1.407 | -0.790 | 29.2% | +1.471 | -0.824 |
| I10 | 28.3% | +1.658 | -0.860 | 26.0% | +1.752 | -0.892 |
| I11 | 29.2% | +1.924 | -0.868 | 27.6% | +1.915 | -0.877 |
| I12 | 25.6% | +2.205 | -0.897 | 25.3% | +2.242 | -0.931 |
| I13 | 24.5% | +2.141 | -0.910 | 24.7% | +2.163 | -0.914 |
| I14 | 42.9% | +1.006 | -0.786 | 40.9% | +1.048 | -0.797 |
| I15 | 38.3% | +1.266 | -0.827 | 36.8% | +1.305 | -0.834 |
| I16 | 29.3% | +1.834 | -0.850 | 27.7% | +1.898 | -0.860 |

Zero cost (diagnostic run):

| setup | win%_A | avg_win_A | avg_loss_A | win%_B | avg_win_B | avg_loss_B |
|---|---|---|---|---|---|---|
| I1 | 27.1% | +2.165 | -0.954 | 27.2% | +2.182 | -0.955 |
| I2 | 28.9% | +1.994 | -0.918 | 29.2% | +1.973 | -0.925 |
| I3 | 38.0% | +1.450 | -0.937 | 36.3% | +1.554 | -0.949 |
| I4 | 31.0% | +1.769 | -0.887 | 30.7% | +1.820 | -0.900 |
| I5 | 35.3% | +1.403 | -0.798 | 33.6% | +1.497 | -0.822 |
| I6 | 28.6% | +2.072 | -0.930 | 28.6% | +2.109 | -0.941 |
| I7 | 31.2% | +1.885 | -0.979 | 30.9% | +1.927 | -0.981 |
| I8 | 29.0% | +2.160 | -0.948 | 28.5% | +2.165 | -0.953 |
| I9 | 31.4% | +1.422 | -0.772 | 30.7% | +1.486 | -0.799 |
| I10 | 29.1% | +1.667 | -0.842 | 27.2% | +1.764 | -0.868 |
| I11 | 29.9% | +1.950 | -0.930 | 28.6% | +1.944 | -0.935 |
| I12 | 26.3% | +2.241 | -0.957 | 26.3% | +2.283 | -0.981 |
| I13 | 25.2% | +2.162 | -0.960 | 25.9% | +2.191 | -0.961 |
| I14 | 43.6% | +1.021 | -0.818 | 41.6% | +1.071 | -0.830 |
| I15 | 38.9% | +1.284 | -0.860 | 37.7% | +1.332 | -0.872 |
| I16 | 29.8% | +1.860 | -0.913 | 28.5% | +1.927 | -0.921 |

All trades of all definitions and cells of the family, parts A and B separately; wins and losses are trades with R above / below zero.

## 4. Family by family

**I1 RSI oversold turn.** 177 definitions over 15 cells. 330657 trades in part A, 213322 in part B; pooled mean R net -0.103 / -0.112. 124 definitions have enough part-A trades; 22 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I1-none-E3-D1-recent:share_au, A n=242 mean +0.506 t 1.20, B n=168 mean -0.460 t -3.50. Worst: I1-none-E3-D1-long:etf_us, A n=381 mean -0.387 t -3.67, B n=290 mean -0.236 t -1.93.

**I2 RSI divergence.** 177 definitions over 15 cells. 56186 trades in part A, 36643 in part B; pooled mean R net -0.065 / -0.085. 66 definitions have enough part-A trades; 16 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I2-none-E3-D1-recent:share_au, A n=60 mean +0.620 t 1.08, B n=36 mean +0.120 t 0.26. Worst: I2-none-E3-D1-long:etf_us, A n=76 mean -0.422 t -2.90, B n=55 mean -0.239 t -1.36.

**I3 RSI(2) pullback in an up-trend.** 236 definitions over 15 cells. 868640 trades in part A, 578642 in part B; pooled mean R net -0.031 / -0.061. 184 definitions have enough part-A trades; 20 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I3-none-E3-D1-recent:share_us, A n=856 mean +0.375 t 2.19, B n=737 mean -0.345 t -2.67. Worst: I3-none-E2-D1-recent:crypto, A n=79 mean -0.335 t -1.92, B n=43 mean +0.328 t 0.97.

**I4 MACD signal cross.** 177 definitions over 15 cells. 347078 trades in part A, 218324 in part B; pooled mean R net -0.052 / -0.063. 122 definitions have enough part-A trades; 22 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I4-none-E3-D1-recent:crypto, A n=68 mean +1.237 t 1.72, B n=36 mean +0.198 t 0.66. Worst: I4-none-E3-D1-recent:share_uk, A n=150 mean -0.348 t -3.54, B n=91 mean -0.467 t -4.82.

**I5 MACD zero cross.** 177 definitions over 15 cells. 169529 trades in part A, 102123 in part B; pooled mean R net -0.015 / -0.040. 95 definitions have enough part-A trades; 23 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I5-trend-E3-D1-long:commodity, A n=63 mean +0.460 t 1.67, B n=53 mean -0.363 t -2.90. Worst: I5-none-E1-D1-recent:etf_us, A n=62 mean -0.305 t -0.97, B n=40 mean -0.526 t -2.95.

**I6 MACD divergence.** 177 definitions over 15 cells. 197052 trades in part A, 124735 in part B; pooled mean R net -0.062 / -0.081. 105 definitions have enough part-A trades; 15 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I6-trend-E2-D1-long:commodity, A n=75 mean +0.467 t 2.31, B n=56 mean -0.301 t -1.63. Worst: I6-none-E3-D1-recent:share_uk, A n=85 mean -0.412 t -2.61, B n=49 mean -0.522 t -3.14.

**I7 Bollinger re-entry.** 236 definitions over 15 cells. 798027 trades in part A, 495978 in part B; pooled mean R net -0.106 / -0.124. 180 definitions have enough part-A trades; 27 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I7-trend-E3-D1-long:commodity, A n=196 mean +0.486 t 1.77, B n=191 mean -0.241 t -1.66. Worst: I7-none-E3-D1-recent:share_de, A n=72 mean -0.401 t -1.51, B n=33 mean -0.251 t -0.74.

**I8 Bollinger squeeze breakout.** 177 definitions over 15 cells. 93183 trades in part A, 58158 in part B; pooled mean R net -0.037 / -0.067. 75 definitions have enough part-A trades; 36 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I8-trend-E3-H4-recent:share_us, A n=301 mean +0.564 t 0.83, B n=177 mean -0.236 t -1.64. Worst: I8-none-E2-H4-recent:share_us, A n=610 mean -0.223 t -2.79, B n=351 mean -0.128 t -1.43.

**I9 Turtle 20.** 118 definitions over 15 cells. 404524 trades in part A, 262191 in part B; pooled mean R net -0.120 / -0.154. 92 definitions have enough part-A trades; 10 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I9-none-EC-D1-recent:crypto, A n=123 mean +1.408 t 1.45, B n=70 mean +0.589 t 1.11. Worst: I9-none-E3-H4-long:share_us, A n=291 mean -0.319 t -3.78, B n=167 mean +0.104 t 0.54.

**I10 Turtle 55.** 118 definitions over 15 cells. 236375 trades in part A, 155773 in part B; pooled mean R net -0.147 / -0.205. 81 definitions have enough part-A trades; 17 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I10-none-E3-D1-recent:crypto, A n=70 mean +1.345 t 1.96, B n=34 mean +0.239 t 0.35. Worst: I10-none-EC-D1-recent:share_au, A n=202 mean -0.353 t -2.63, B n=126 mean -0.283 t -2.05.

**I11 Engulfing.** 177 definitions over 15 cells. 138956 trades in part A, 106591 in part B; pooled mean R net -0.048 / -0.104. 87 definitions have enough part-A trades; 27 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I11-none-E3-D1-recent:share_au, A n=89 mean +0.331 t 0.85, B n=44 mean +0.175 t 0.40. Worst: I11-none-E3-D1-recent:etf_us, A n=80 mean -0.223 t -0.73, B n=38 mean -0.242 t -1.09.

**I12 Pin bar.** 177 definitions over 15 cells. 163774 trades in part A, 101442 in part B; pooled mean R net -0.100 / -0.124. 84 definitions have enough part-A trades; 15 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I12-none-E3-D1-recent:share_au, A n=73 mean +0.324 t 0.59, B n=48 mean -0.216 t -0.61. Worst: I12-none-E2-D1-long:share_us, A n=121 mean -0.470 t -4.04, B n=103 mean -0.221 t -1.49.

**I13 Inside-bar break.** 177 definitions over 15 cells. 596581 trades in part A, 348991 in part B; pooled mean R net -0.159 / -0.150. 144 definitions have enough part-A trades; 12 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I13-none-E3-D1-recent:crypto, A n=84 mean +1.726 t 2.26, B n=45 mean +0.147 t 0.41. Worst: I13-none-E3-D1-recent:share_uk, A n=204 mean -0.363 t -2.81, B n=119 mean -0.772 t -7.14.

**I14 Double bottom.** 236 definitions over 15 cells. 29540 trades in part A, 17897 in part B; pooled mean R net -0.017 / -0.042. 44 definitions have enough part-A trades; 38 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I14-none-E2-D1-recent:share_us, A n=98 mean +0.248 t 1.78, B n=50 mean -0.426 t -3.03. Worst: I14-none-E2-H4-long:fx_cross, A n=297 mean -0.228 t -3.56, B n=139 mean -0.076 t -0.75.

**I15 Inverse head and shoulders.** 236 definitions over 15 cells. 87313 trades in part A, 56078 in part B; pooled mean R net -0.024 / -0.045. 92 definitions have enough part-A trades; 35 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I15-none-E2-D1-long:fx_major_minor, A n=401 mean +0.074 t 0.98, B n=168 mean -0.140 t -1.33. Worst: I15-none-E3-D1-long:etf_us, A n=86 mean -0.220 t -2.20, B n=70 mean +0.015 t 0.12.

**I16 Flag.** 177 definitions over 15 cells. 85264 trades in part A, 66322 in part B; pooled mean R net -0.060 / -0.090. 81 definitions have enough part-A trades; 18 of all definitions are positive in both parts; 0 passed part A, 0 survived. Best by part-A mean R among those with enough trades: I16-none-E1-D1-recent:share_au, A n=75 mean +0.275 t 1.48, B n=40 mean +0.039 t 0.17. Worst: I16-none-E1-D1-long:fx_exotic, A n=137 mean -0.325 t -2.81, B n=83 mean -0.150 t -0.92.

## 5. What happened to the signals (filter none, first exit of each family; counts over all cells)

| setup | signals_before_filter | n_taken | n_blocked_one_position | n_stop_beyond_4A | n_limit_not_filled | n_cancelled_other_side_of_pair | n_entry_hour_fails_spread_test | n_incomplete_at_data_end | n_natural_target_behind_entry |
|---|---|---|---|---|---|---|---|---|---|
| I1 | 888952 | 137116 | 732543 | 16123 | 0 | 0 | 2863 | 301 | 0 |
| I2 | 26980 | 24972 | 666 | 841 | 0 | 0 | 407 | 92 | 0 |
| I3 | 360226 | 165636 | 191241 | 121 | 0 | 0 | 2905 | 299 | 0 |
| I4 | 212567 | 119001 | 86067 | 4244 | 0 | 0 | 2758 | 482 | 0 |
| I5 | 102014 | 50418 | 33355 | 16601 | 0 | 0 | 1350 | 278 | 0 |
| I6 | 84640 | 69600 | 12135 | 1586 | 0 | 0 | 1092 | 225 | 0 |
| I7 | 261418 | 200627 | 56171 | 974 | 0 | 0 | 3294 | 337 | 0 |
| I8 | 72106 | 30754 | 40041 | 1046 | 0 | 0 | 217 | 45 | 0 |
| I9 | 8506196 | 211952 | 5691522 | 0 | 2389306 | 212474 | 0 | 522 | 0 |
| I10 | 8454956 | 102952 | 4415818 | 0 | 3831770 | 103345 | 0 | 393 | 0 |
| I11 | 61191 | 49030 | 10772 | 838 | 0 | 0 | 407 | 144 | 0 |
| I12 | 61797 | 54080 | 6592 | 579 | 0 | 0 | 471 | 71 | 0 |
| I13 | 937774 | 178148 | 494556 | 6682 | 79476 | 178503 | 0 | 355 | 0 |
| I14 | 10893 | 7387 | 629 | 2701 | 0 | 0 | 125 | 50 | 0 |
| I15 | 28949 | 21819 | 3040 | 3692 | 0 | 0 | 254 | 139 | 0 |
| I16 | 38662 | 31335 | 6186 | 379 | 0 | 0 | 654 | 106 | 0 |

`limit_not_filled` also counts stop orders that never filled. `cancelled_other_side_of_pair` = the other side of an OCO pair after one side filled.

## 6. Survivors and position against the random benchmark

No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60% of instruments positive; part B: mean R > 0, weekly t >= 2, at least 60 trades (30 on D1), 60% of instruments positive). 0 definitions passed part A. 
Because no definition passed part A, none was benchmarked against the 500 random sets; there is no position to report. Per-family comparisons with random entries were not part of this run.

## 7. Skipped units (every one)

29 entries (cell drops under D-034, 24-hour copies of shares, instruments without history or spread statistics, errors):

| tf | track | group | symbol | error |
|---|---|---|---|---|
| H4 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| H4 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| H4 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |
| D1 | long | share_us | PYPL.US-24 | excluded (D-034): 24-hour copy of PYPL.US in the same cell |
| D1 | recent | share_us | ADBE.US-24 | excluded (D-034): 24-hour copy of ADBE.US in the same cell |
| D1 | recent | share_us | BABA.US-24 | excluded (D-034): 24-hour copy of BABA.US in the same cell |
| D1 | recent | share_us | BIDU.US-24 | excluded (D-034): 24-hour copy of BIDU.US in the same cell |
| D1 | recent | share_us | GME.US-24 | excluded (D-034): 24-hour copy of GME.US in the same cell |
| D1 | recent | share_us | GOOG.US-24 | excluded (D-034): 24-hour copy of GOOG.US in the same cell |
| D1 | recent | share_us | INTC.US-24 | excluded (D-034): 24-hour copy of INTC.US in the same cell |
| D1 | recent | share_us | JNJ.US-24 | excluded (D-034): 24-hour copy of JNJ.US in the same cell |
| D1 | recent | share_us | KO.US-24 | excluded (D-034): 24-hour copy of KO.US in the same cell |
| D1 | recent | share_us | MSFT.US-24 | excluded (D-034): 24-hour copy of MSFT.US in the same cell |
| D1 | recent | share_us | UBER.US-24 | excluded (D-034): 24-hour copy of UBER.US in the same cell |
| D1 | recent | share_us | UNH.US-24 | excluded (D-034): 24-hour copy of UNH.US in the same cell |
| H1 | long | index | US500 | NoHistory: no qualifying year for US500 on H1 |
| H4 | long | commodity | Copper | NoHistory: no qualifying year for Copper on H4 |
| H4 | long | commodity | Soybeans | NoHistory: no qualifying year for Soybeans on H4 |
| H4 | long | commodity | Wheat | NoHistory: no qualifying year for Wheat on H4 |
| H4 | long | crypto | BTCAUD | NoHistory: no qualifying year for BTCAUD on H4 |
| H4 | long | crypto | BTCEUR | NoHistory: no qualifying year for BTCEUR on H4 |
| H4 | long | crypto | ETHEUR | NoHistory: no qualifying year for ETHEUR on H4 |
| H4 | long | crypto | ETHGBP | NoHistory: no qualifying year for ETHGBP on H4 |
| H4 | long | index | US500 | NoHistory: no qualifying year for US500 on H4 |
| H4 | recent | crypto | ETCUSD | NoHistory: no qualifying year for ETCUSD on H4 |
| H4 | recent | crypto | ETHAUD | NoHistory: no qualifying year for ETHAUD on H4 |
| H4 | long | commodity | (cell) | cell dropped (D-034): 4 instruments left, minimum 5 |
| H4 | long | crypto | (cell) | cell dropped (D-034): 1 instruments left, minimum 5 |
| H4 | recent | crypto | (cell) | cell dropped (D-034): 3 instruments left, minimum 5 |


Zero-cost run skipped units: 29 entries (same rules; the list should be identical to the main run's).
Identical to the main run's list: yes.

## 8. Decisions where the programme text leaves something open (numbered; applied everywhere)

1. **I1 is a per-bar condition.** RSI(14) above 30 on the bar and at least one RSI value below 30 among the 10 bars before it. The text says "closes above 30 after at least one close below 30", not "the first close"; so it can fire on several consecutive bars after one dip (the one-position rule then thins it out). Stop: lowest low of the last 10 bars including the signal bar.
2. **RSI (Wilder).** Average gain and average loss are exponential means with alpha = 1/N, seeded by the first change (the convention of the engine's ATR); first value at bar N. Average loss 0 with some gain gives 100; no change at all gives 50.
3. **Consecutive swing lows (I2, I6, I14, I15)** are consecutive entries in the sequence of swing lows of the stage-3 library (7-bar window, ties count, so two equal lows next to each other are two swing lows). Distances are in bars between the swing bars. A at the signal bar is used for every threshold written in A.
4. **I2 / I6 readings.** The oscillator is read at the bars of the two swing lows. "Lower in price by at least 0.1 A" and "at least 3 points higher" are >=; "below 35" and "negative" are strict; "higher" histogram is strict. Signal bar = the bar at which the second swing becomes known (j2 + 3).
5. **I4.** Previous bar MACD <= signal, this bar MACD > signal, and on this bar both are below zero. The signal line is the EMA9 of the MACD starting at its first value (bar 25).
6. **I5.** MACD above zero and the 10 closes immediately before all strictly below zero (so it is always the first close above zero).
7. **Bollinger.** The standard deviation is the population one (divisor 20). I7: an episode starts with the first close below the lower band (bar b); the signal is the first later close above the lower band (strictly) at bar i with i - b <= 5, measured from the first close outside, as the stop wording ("lowest low since the first close outside") implies; an episode that has not returned by b + 5 lapses and a new one can start at the next close below the band. Stop: lowest low of bars b..i. EN target: SMA20 of the signal bar.
8. **I8.** Band width = upper - lower = 4 standard deviations; ratio = width / |SMA20|. A squeeze bar k: its ratio is <= every ratio of bars k-119..k (ties count). The condition "at some bar among the previous 5" means k in i-5..i-1. It fires on every bar that closes above the upper band while that holds. Stop: SMA20 of the signal bar - 0.25 A.
9. **I9 / I10 orders.** At the close of every bar (while flat) a buy stop at the highest high of the bars i-N+1..i is placed for bar i+1 only (N = 20 / 55); it is re-placed every bar. The mirror image (sell stop at the lowest low) is placed at the same time, so the two form a one-cancels-other pair. If both triggers are touched in one bar, the trigger nearer to that bar's open fills first (a trigger already passed by the open takes priority; a tie goes to the long). "A of the bar before the fill" = A of the bar at whose close the order was placed. The stop is 2 A from the ACTUAL fill (a gapped fill is therefore 2 A below the gapped price). "No skip rule" = no Turtle volatility filter; the stage-3 cap of 4 A applies and never binds at 2 A. The trend filter keeps only the order on the side of the trend.
10. **EC.** At the close of each bar, from the close of the entry bar, the stop is raised (lowered for shorts) to the lowest low (highest high) of the previous k bars (k = 10 for I9, 20 for I10; the bars may include bars before the entry), if that is better than the current stop; effective from the next bar; no offset; at most 256 bars. E3 for I9 / I10 is the stage-3 swing trail with the 2 A initial stop.
11. **Stop entries (general).** Fills need the D-035 hour test of the fill bar (as limit orders). The open of the bar that fills a stop entry is not tested against the protective stop (the order was not live then); the protective stop counts in that bar when the bar's low (long) or high + spread (short) touches it, at the stop price; the target does not count in the fill bar. The 4 A skip rule is decided at signal time from trigger to stop. The 0.5 A floor works from the actual fill.
12. **I11.** Previous bar a down bar (close < open), this bar an up bar (close > open); "covers" = open <= previous close and close >= previous open; body = close - open >= 0.75 A; the lower of the two lows must be <= the lowest low of the last 10 bars including the signal bar (ties count). Stop: that lower low - 0.25 A.
13. **I12.** Range >= 1 A; lower wick = min(open, close) - low >= 2/3 of the range; low <= the lowest low of the last 10 bars including the bar.
14. **I13.** "Wholly inside" = high <= mother high and low >= mother low (touching counts). The mother range >= 1 A with A of the inside bar. Orders live for bars i+1..i+3. A mother wider than 4 A is skipped on both sides. A pair that does not fill frees the instrument at the close of bar i+3.
15. **I14 / I15 neckline and timing.** Neckline = highest high of the bars strictly between the swing bars (I15: the higher of the two such maxima). "First close above the neckline within 20 bars of the last swing becoming known" = the first close above it among bars kn..kn+20 (kn = the bar at which the last swing is known); a close above it before kn does not count. The pattern is used up by that first close, whether or not its A-based tests then hold. All A-based tests (0.25 A, 2 A, 0.5 A, 1 A) use A at that signal bar. I14 target = neckline + (neckline - lower low); I15 target = neckline + (neckline - middle low); EM.
16. **I16.** Pole = the 8 bars ending at p; the first lowest low must come before the last highest high; rise >= 4 A tested at the signal bar. Flag = the bars after the pole, 4 to 15 of them; the flag range (highest high - lowest low of the flag bars) <= 40% of the pole range; every flag low strictly above the pole midpoint; the signal is the first close above the highest high of the flag bars so far; a breakout after fewer than 4 flag bars ends that structure; a flag that breaks the range or midpoint limit ends it. Every 8-bar window is a candidate pole (overlapping poles allowed); the earliest qualifying pole decides the stop on a bar.
17. **Filters.** trend_ok and session_ok as in stage 3 (higher-timeframe features of the engine; session = hour of the open of the bar after the signal bar). For orders that rest for several bars (I13) the session test is not repeated at the fill.
18. **Exits.** As §3f: E1, E2, E3 for I1 to I8 and I11 to I16; plus EN (32 bars) for I3, I7; plus EM (64 bars) for I14, I15; I9 and I10 only EC and E3. A target already behind the fill gives no trade.
19. **All families run on all timeframes and all cells.** None of I1 to I16 is limited to H1. Opening-range breakout is not run (needs M15).
20. **Benchmark.** Random entries are market entries at random bars with the definition's own stop distances (in A) and the same exit (EC with the family's k); done for part-A passers only, as in stage 3.

## 9. Verification

See `research/tests/test_p3_indicators.py` (signals against independent loop references on random and regime-switching bars, hand-built fixtures, prefix invariance, stop-entry / OCO / EC / EM kernel tests, identity with the stage-3 kernel on market and limit signals, mirror symmetry, benchmark, and the event-simulator cross-check). Counts of the last cross-check are in the report of the run's hand-over, taken from the test output.

## Are breakout losses at zero cost real?

Diagnostic run P3-0039 (descriptive, zero cost, not counted, no variant). Footer: `run P3-0039 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery) | cost model cm-mt5-0.1 | 2026-12-03 | zero cost (spread 0, commission 0), diagnostic, not counted | bars cached by P3-0038`. Tables below are H1 long:fx_major_minor; all three cells (fx_major_minor, fx_cross, index) are in `tables/d4a_anatomy.csv`, `d4b_continuation.csv.gz`, `d4c_breakout_bar.csv`.

**D4a. Anatomy and bounds (I9, I10 exit EC; I13 exit E1; filter none).** (i) = as run; (ii) = no exit allowed in the fill bar.

| family | exit | part | n_trades | share_exit_in_fill_bar | share_fillbar_stop | mean_r_fill_bar_exits | mean_r_other_trades | mean_r_i_as_run | t_weekly_i_as_run | mean_r_ii_optimistic | t_weekly_ii_optimistic | n_ii_optimistic |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I9 | EC | A | 49991 | 6.4% | 6.4% | -1.000 | -0.041 | -0.103 | -11.18 | -0.059 | -6.19 | 49991 |
| I9 | EC | B | 32876 | 8.6% | 8.6% | -1.000 | +0.007 | -0.079 | -6.26 | -0.006 | -0.43 | 32876 |
| I10 | EC | A | 24448 | 13.5% | 13.5% | -1.000 | -0.001 | -0.135 | -8.19 | -0.020 | -1.07 | 24448 |
| I10 | EC | B | 16584 | 17.1% | 17.1% | -1.000 | +0.018 | -0.156 | -7.23 | +0.016 | 0.62 | 16584 |
| I13 | E1 | A | 42076 | 3.5% | 3.5% | -1.000 | -0.056 | -0.089 | -10.48 | -0.082 | -9.70 | 42076 |
| I13 | E1 | B | 25753 | 3.2% | 3.2% | -1.000 | -0.007 | -0.039 | -3.45 | -0.031 | -2.79 | 25753 |

**D4b. Move from the touched level to the close of bar i+k, in A (positive = continuation), pooled sides, event repeats skipped.**

| line | part | k | n | mean | median | t_weekly | share_pos |
|---|---|---|---|---|---|---|---|
| N20 | A | 0 | 115334 | -0.050 | -0.086 | -14.98 | 41.0% |
| N20 | A | 4 | 115334 | -0.071 | -0.159 | -8.71 | 44.4% |
| N20 | A | 24 | 115334 | -0.025 | -0.095 | -1.00 | 48.5% |
| N20 | A | 48 | 115334 | -0.021 | -0.089 | -0.55 | 49.1% |
| N20 | B | 0 | 75091 | +0.012 | -0.031 | 1.93 | 46.8% |
| N20 | B | 4 | 75085 | -0.009 | -0.062 | -0.79 | 48.1% |
| N20 | B | 24 | 75048 | -0.015 | -0.074 | -0.43 | 49.1% |
| N20 | B | 48 | 75008 | -0.062 | -0.083 | -1.21 | 49.2% |
| N55 | A | 0 | 66839 | -0.050 | -0.088 | -10.76 | 41.3% |
| N55 | A | 4 | 66839 | -0.065 | -0.160 | -5.68 | 44.6% |
| N55 | A | 24 | 66839 | -0.028 | -0.110 | -0.75 | 48.3% |
| N55 | A | 48 | 66839 | -0.029 | -0.103 | -0.48 | 48.9% |
| N55 | B | 0 | 43390 | +0.024 | -0.024 | 2.79 | 47.6% |
| N55 | B | 4 | 43390 | -0.001 | -0.052 | -0.07 | 48.4% |
| N55 | B | 24 | 43373 | -0.038 | -0.121 | -0.77 | 48.6% |
| N55 | B | 48 | 43352 | -0.102 | -0.115 | -1.27 | 49.0% |
| P0.5 | A | 0 | 454194 | -0.054 | -0.070 | -32.01 | 42.3% |
| P0.5 | A | 4 | 454194 | -0.069 | -0.095 | -30.63 | 46.4% |
| P0.5 | A | 24 | 454194 | -0.063 | -0.079 | -16.15 | 48.9% |
| P0.5 | A | 48 | 454194 | -0.067 | -0.072 | -12.73 | 49.3% |
| P0.5 | B | 0 | 291112 | -0.011 | -0.025 | -4.66 | 47.0% |
| P0.5 | B | 4 | 291076 | -0.023 | -0.043 | -7.14 | 48.5% |
| P0.5 | B | 24 | 290917 | -0.016 | -0.023 | -2.88 | 49.7% |
| P0.5 | B | 48 | 290731 | -0.016 | -0.030 | -2.04 | 49.7% |
| P1.0 | A | 0 | 185358 | -0.044 | -0.074 | -16.96 | 42.7% |
| P1.0 | A | 4 | 185358 | -0.060 | -0.122 | -11.85 | 46.1% |
| P1.0 | A | 24 | 185358 | -0.018 | -0.053 | -1.67 | 49.3% |
| P1.0 | A | 48 | 185358 | -0.018 | -0.042 | -1.11 | 49.6% |
| P1.0 | B | 0 | 125752 | +0.003 | -0.032 | 0.57 | 46.7% |
| P1.0 | B | 4 | 125741 | -0.017 | -0.066 | -2.39 | 48.1% |
| P1.0 | B | 24 | 125669 | -0.012 | -0.032 | -0.79 | 49.6% |
| P1.0 | B | 48 | 125603 | -0.015 | -0.043 | -0.67 | 49.6% |

All k (0, 1, 4, 12, 24, 48), long and short separately and both repeat rules are in `tables/d4b_continuation.csv.gz`.

**D4c. The breakout bar itself (pooled sides, all events).**

| line | part | n_events | share_low_le_P_minus_2A | share_low_le_P_minus_1A | median_depth_A | median_range_A |
|---|---|---|---|---|---|---|
| N20 | A | 218865 | 3.9% | 34.0% | 0.82 | 1.23 |
| N20 | B | 146049 | 5.3% | 31.4% | 0.77 | 1.22 |
| N55 | A | 125975 | 4.9% | 36.2% | 0.84 | 1.26 |
| N55 | B | 84108 | 6.4% | 33.4% | 0.79 | 1.25 |

In plain words (numbers from the tables above, P3-0039, H1 fx_major_minor, zero cost): the fill-bar stop rule explains part of the loss but not all. A share of 6.4% (part A) and 8.6% (part B) of I9 trades, 13.5% / 17.1% of I10 trades and 3.5% / 3.2% of I13 trades exit in the fill bar, every one at -1 R; if such exits are not allowed, I9 moves from -0.103 / -0.079 to -0.059 / -0.006, I10 from -0.135 / -0.156 to -0.020 / +0.016, and I13 only from -0.089 / -0.039 to -0.082 / -0.031. So decision 12 is the main cause of the part B losses of I9 and I10 and about half of the part A loss of I9, but it is a conservative bound, not the truth (the low may have come after the breakout), and the true value lies between (i) and (ii).

The order-free check shows a residual that does not depend on any stop: from the touched level to the close of the same bar the mean is -0.050 A (part A, t -15.0) for the 20-bar high and -0.050 A for the 55-bar high, but the meaningless comparison lines show the same (open + 0.5 A: -0.054, t -32.0; open + 1.0 A: -0.044, t -17.0). In part B these are near zero or slightly positive at k = 0 (N20 +0.012, N55 +0.024, P1.0 +0.003). This is a short-term reversal after an intrabar excursion in part A, a feature of the bars and not of breakouts as such; it fades by 24 to 48 bars (N20 part A -0.025 and -0.021, t -1.0 and -0.55). The 2 A stop is touched inside the breakout bar in only 3.9% (part A) and 5.3% (part B) of N20 events, and a 1 A depth in 34.0% and 31.4%.
