# M15: library, opening range, fill-bar check (programme v1.15 s3k)

- Part 1 (library, counted): `run P3-0052 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery, M15 bars after the M15 history rule; long track to 2018-12-31) | cost model cm-mt5-0.1 | 2026-12-03`
- Part 2 (opening range, counted): `run P3-0051 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery, M15 bars after the M15 history rule; long track to 2018-12-31) | cost model cm-mt5-0.1 | 2026-12-03`
- Part 3 (fill-bar check, descriptive): `run P3-0053 | data 8c1cdac9326c644a | discovery bars from each instrument's first M15 bar (M15 history rule) to the end of the discovery window | cost model cm-mt5-0.1 | 2026-12-03`

Financing is not charged in screening (I-018): any survivor still has to be re-run in the event simulator with financing before anything else is done with it. Costs: spread by hour (D-035), published commission; "zero" columns are a second pass inside the same run with spread 0 and commission 0 (same signals; zero spread changes which stop and limit orders fill and which stops are hit, so its trade counts differ; not counted).

## Universe and cells

Instruments within the 15% M15 cost rule with M15 history in discovery; cells with at least 5 of them. A / B boundary by the rule of s3a on the cell's M15 bars.

| cell | n_instruments | instruments | boundary_date | boundary_rule | n_definitions |
|---|---|---|---|---|---|
| long:fx_cross | 5 | EURCHF,EURGBP,EURJPY,GBPCHF,GBPJPY | 2013-01-01 | fixed | 261 |
| long:fx_major_minor | 9 | AUDUSD,EURAUD,EURUSD,GBPAUD,GBPUSD,NZDUSD,USDCAD,USDCHF,USDJPY | 2013-01-01 | fixed | 261 |
| long:index | 5 | FRA40,HK50,NAS100,US2000,US30 | 2018-05-01 | quantile | 273 |

| group | symbol | first M15 year | M15 bars | first bar |
|---|---|---|---|---|
| fx_cross | EURCHF | 1999 | 493162 | 1999-01-04 |
| fx_cross | EURGBP | 1999 | 487140 | 1999-01-04 |
| fx_cross | EURJPY | 1999 | 481823 | 1999-01-04 |
| fx_cross | GBPCHF | 1999 | 490136 | 1999-01-05 |
| fx_cross | GBPJPY | 1999 | 493883 | 1999-01-04 |
| fx_major_minor | AUDUSD | 1999 | 493633 | 1999-01-04 |
| fx_major_minor | EURAUD | 2004 | 357810 | 2004-06-17 |
| fx_major_minor | EURUSD | 1999 | 494852 | 1999-01-04 |
| fx_major_minor | GBPAUD | 2007 | 279996 | 2007-08-21 |
| fx_major_minor | GBPUSD | 1999 | 493965 | 1999-01-04 |
| fx_major_minor | NZDUSD | 2000 | 468408 | 2000-01-03 |
| fx_major_minor | USDCAD | 1999 | 491406 | 1999-01-04 |
| fx_major_minor | USDCHF | 1999 | 493553 | 1999-01-04 |
| fx_major_minor | USDJPY | 1999 | 494314 | 1999-01-04 |
| index | FRA40 | 2017 | 24549 | 2017-01-02 |
| index | HK50 | 2017 | 21509 | 2017-01-03 |
| index | NAS100 | 2017 | 39014 | 2017-01-03 |
| index | US2000 | 2017 | 36093 | 2017-01-03 |
| index | US30 | 2017 | 39098 | 2017-01-03 |

Instruments left out because they are outside the 15% M15 cost rule: 195 (listed in `tables/lib_skipped_units.csv`; reasons: no 127, no_data 68).
Within the cost rule but not run:

- ATMUSD (crypto): ValueError: ATMUSD has track none: it has no discovery data (PLAN v1.2 section 4)
- AUS200 (index): no M15 history in discovery: no qualifying year for AUS200 on M15
- ETCUSD (crypto): no M15 history in discovery: no qualifying year for ETCUSD on M15
- GER40-F (duplicate_contract): no M15 history in discovery: no qualifying year for GER40-F on M15
- GER40 (index): no M15 history in discovery: no qualifying year for GER40 on M15
- GLMRUSD (crypto): ValueError: GLMRUSD has track none: it has no discovery data (PLAN v1.2 section 4)
- KSMUSD (crypto): ValueError: KSMUSD has track none: it has no discovery data (PLAN v1.2 section 4)
- SANUSD (crypto): ValueError: SANUSD has track none: it has no discovery data (PLAN v1.2 section 4)
- US500-PERP (duplicate_contract): no M15 history in discovery: no qualifying year for US500-PERP on M15
- US500 (index): no M15 history in discovery: no qualifying year for US500 on M15
- XAUUSD (commodity): cell long:commodity has 1 instruments with M15 history, minimum 5 (listed, not run)
- WTOIL-PERP (duplicate_contract): cell long:duplicate_contract has 1 instruments with M15 history, minimum 5 (listed, not run)
- BRENTOIL-PERP (duplicate_contract): cell recent:duplicate_contract has 1 instruments with M15 history, minimum 5 (listed, not run)

## Part 1: the library on M15 (counted)

All 795 definitions x cells: tested 795 definition x cell, passed part A 3, survivors 0; expected by chance 1.07 passing part A and 0.025 surviving (the stage-3 yardstick: 0.1350% and 0.00311% of the tested definitions).

| filter | tested | passed A | passed B | survivors |
|---|---|---|---|---|
| none | 265 | 1 | 0 | 0 |
| trend | 265 | 2 | 0 | 0 |
| trend_session | 265 | 0 | 0 | 0 |

Survivors: 0.

Part-A passers with the random benchmark (500 sets; percentile of the observed value among the random sets):

| variant_id | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | mean_r_B | t_weekly_B | pass_B | survivor | pct_mean_A | pct_t_A | mean_r_A_zero |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S7-trend-EN-M15-long:fx_cross | 25138 | 0.045 | 5.709 | 0.600 | -0.101 | -8.610 | False | False | 100.000 | 100.000 | 0.141 |
| I3-none-EN-M15-long:fx_cross | 79283 | 0.027 | 6.323 | 0.600 | -0.111 | -18.756 | False | False | 100.000 | 100.000 | 0.122 |
| I3-trend-EN-M15-long:fx_cross | 68352 | 0.028 | 6.452 | 0.600 | -0.115 | -18.934 | False | False | 100.000 | 100.000 | 0.125 |

The ten definitions with the highest part-A t (closest to passing):

| variant_id | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | mean_r_B | mean_r_A_zero |
|---|---|---|---|---|---|---|
| I3-trend-EN-M15-long:fx_cross | 68352 | 0.028 | 6.452 | 0.600 | -0.115 | 0.125 |
| I3-none-EN-M15-long:fx_cross | 79283 | 0.027 | 6.323 | 0.600 | -0.111 | 0.122 |
| S7-trend-EN-M15-long:fx_cross | 25138 | 0.045 | 5.709 | 0.600 | -0.101 | 0.141 |
| I3-trend_session-EN-M15-long:fx_cross | 30118 | 0.013 | 2.117 | 0.600 | -0.115 | 0.090 |
| I15-trend_session-E2-M15-long:index | 122 | 0.217 | 1.453 | 0.800 | -0.037 | 0.281 |
| I2-trend_session-E2-M15-long:fx_cross | 44 | 0.302 | 1.397 | 0.800 | -0.428 | 0.331 |
| I8-trend_session-E3-M15-long:index | 272 | 0.248 | 1.355 | 0.600 | -0.181 | 0.433 |
| I15-trend-E2-M15-long:index | 177 | 0.157 | 1.344 | 0.600 | -0.065 | 0.261 |
| I15-trend-E3-M15-long:index | 183 | 0.177 | 1.306 | 0.600 | -0.150 | 0.236 |
| S5-trend-E2-M15-long:index | 63 | 0.320 | 1.202 | 1.000 | -0.256 | 0.431 |

Pooled by family, filter none (trade-weighted over exits and cells; win rate and mean R per trade, net and at zero cost):

| setup | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|
| I1 | 9 | 323649 | 174677 | 26.9% | 26.8% | -0.133 | -0.144 | -0.046 | -0.016 |
| I10 | 6 | 246156 | 122737 | 23.0% | 23.5% | -0.290 | -0.248 | -0.229 | -0.147 |
| I11 | 9 | 131006 | 84996 | 27.5% | 27.3% | -0.129 | -0.135 | -0.053 | -0.031 |
| I12 | 9 | 190270 | 87368 | 24.6% | 25.0% | -0.174 | -0.157 | -0.087 | -0.037 |
| I13 | 9 | 564284 | 239717 | 21.9% | 25.6% | -0.294 | -0.161 | -0.220 | -0.039 |
| I14 | 12 | 30062 | 15251 | 39.9% | 38.4% | -0.072 | -0.090 | -0.033 | -0.030 |
| I15 | 12 | 87191 | 43241 | 35.0% | 34.7% | -0.118 | -0.102 | -0.070 | -0.033 |
| I16 | 9 | 53712 | 38652 | 30.5% | 29.0% | -0.103 | -0.141 | -0.045 | -0.054 |
| I2 | 9 | 56979 | 31804 | 28.2% | 28.2% | -0.124 | -0.145 | -0.038 | -0.023 |
| I3 | 12 | 679328 | 354467 | 39.3% | 35.2% | -0.062 | -0.113 | 0.032 | 0.033 |
| I4 | 9 | 354994 | 168529 | 29.3% | 29.5% | -0.131 | -0.121 | -0.060 | -0.014 |
| I5 | 9 | 203434 | 87620 | 30.2% | 30.5% | -0.135 | -0.105 | -0.081 | -0.025 |
| I6 | 9 | 196629 | 95710 | 27.2% | 27.0% | -0.135 | -0.148 | -0.037 | -0.005 |
| I7 | 12 | 807566 | 392521 | 32.6% | 30.8% | -0.122 | -0.152 | -0.014 | -0.000 |
| I8 | 9 | 90400 | 40774 | 21.2% | 23.7% | -0.281 | -0.185 | -0.178 | -0.047 |
| I9 | 6 | 421703 | 200340 | 23.8% | 26.5% | -0.259 | -0.178 | -0.201 | -0.077 |
| S1 | 9 | 159212 | 73892 | 24.1% | 24.3% | -0.206 | -0.192 | -0.110 | -0.050 |
| S10 | 4 | 1972 | 1196 | 29.7% | 30.9% | -0.063 | -0.007 | 0.039 | 0.065 |
| S11 | 9 | 596005 | 263923 | 25.0% | 24.9% | -0.178 | -0.169 | -0.091 | -0.038 |
| S12 | 9 | 159357 | 77677 | 22.4% | 22.4% | -0.223 | -0.242 | -0.094 | -0.055 |
| S13 | 9 | 35097 | 17520 | 23.6% | 23.6% | -0.204 | -0.197 | -0.101 | -0.053 |
| S2 | 9 | 255768 | 168550 | 24.6% | 23.9% | -0.127 | -0.179 | 0.008 | -0.007 |
| S3 | 9 | 194366 | 109429 | 26.0% | 24.5% | -0.093 | -0.167 | 0.018 | -0.020 |
| S4 | 9 | 464830 | 214376 | 23.6% | 23.5% | -0.191 | -0.211 | -0.063 | -0.013 |
| S5 | 9 | 67188 | 29759 | 24.2% | 24.8% | -0.184 | -0.152 | -0.072 | 0.028 |
| S6 | 9 | 52701 | 35941 | 31.5% | 30.2% | -0.040 | -0.069 | 0.033 | 0.031 |
| S7 | 12 | 829552 | 442693 | 32.5% | 29.6% | -0.078 | -0.105 | 0.004 | 0.023 |
| S8 | 9 | 12856 | 6204 | 19.2% | 22.4% | -0.348 | -0.240 | -0.237 | -0.067 |
| S9 | 9 | 5740 | 5290 | 30.4% | 29.5% | -0.040 | -0.074 | 0.011 | -0.007 |

Pooled by filter (all families, exits and cells):

| filter | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|
| none | 265 | 7272007 | 3624854 | 28.3% | 27.8% | -0.156 | -0.152 | -0.066 | -0.018 |
| trend | 265 | 3372288 | 1618871 | 27.8% | 27.5% | -0.176 | -0.168 | -0.083 | -0.029 |
| trend_session | 265 | 1895396 | 907864 | 27.9% | 27.4% | -0.156 | -0.144 | -0.078 | -0.025 |

Pooled by cell and filter:

| cell | filter | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|---|
| long:fx_cross | none | 87 | 2656176 | 1252104 | 27.4% | 27.0% | -0.207 | -0.198 | -0.105 | -0.033 |
| long:fx_cross | trend | 87 | 1239113 | 559560 | 26.9% | 26.4% | -0.226 | -0.217 | -0.121 | -0.046 |
| long:fx_cross | trend_session | 87 | 686245 | 320823 | 27.8% | 26.7% | -0.189 | -0.180 | -0.107 | -0.041 |
| long:fx_major_minor | none | 87 | 4446806 | 2262291 | 28.8% | 28.3% | -0.127 | -0.130 | -0.045 | -0.011 |
| long:fx_major_minor | trend | 87 | 2057749 | 1009656 | 28.3% | 28.1% | -0.148 | -0.144 | -0.064 | -0.020 |
| long:fx_major_minor | trend_session | 87 | 1156730 | 552674 | 28.1% | 27.8% | -0.137 | -0.124 | -0.064 | -0.016 |
| long:index | none | 91 | 169025 | 110459 | 26.6% | 27.9% | -0.122 | -0.086 | -0.005 | 0.008 |
| long:index | trend | 91 | 75426 | 49655 | 26.6% | 27.4% | -0.113 | -0.107 | 0.007 | -0.014 |
| long:index | trend_session | 91 | 52421 | 34367 | 24.6% | 25.7% | -0.135 | -0.123 | -0.004 | -0.020 |

## Part 2: opening-range breakout and failed breakout (counted)

All 96 definitions x cells: tested 96 definition x cell, passed part A 0, survivors 0; expected by chance 0.13 passing part A and 0.003 surviving (the stage-3 yardstick: 0.1350% and 0.00311% of the tested definitions).

Index sessions: NAS100, US30 and US2000 at 16:30, FRA40 at 10:00; HK50 left out of part 2 (cash open moves against server time). In the index cell a session therefore has 3 (16:30) or 1 (10:00) contributing instruments; the survivor rule's instrument share is taken over the instruments that traded.

Filter none, pooled over the cells (trade-weighted):

| session | N | reading | exit | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10:00 | 2 | breakout | E1 | 3 | 45625 | 21076 | 32.4% | 34.6% | -0.128 | -0.055 | -0.071 | 0.036 |
| 10:00 | 2 | breakout | ED | 3 | 45648 | 21094 | 26.5% | 25.6% | -0.127 | 0.003 | -0.071 | 0.091 |
| 10:00 | 2 | failed breakout | E1 | 3 | 31755 | 14614 | 34.5% | 34.5% | -0.081 | -0.088 | -0.013 | 0.001 |
| 10:00 | 2 | failed breakout | ED | 3 | 31765 | 14622 | 28.7% | 27.8% | -0.069 | -0.049 | -0.004 | 0.037 |
| 10:00 | 4 | breakout | E1 | 3 | 42098 | 18651 | 35.6% | 37.4% | -0.086 | -0.001 | -0.039 | 0.071 |
| 10:00 | 4 | breakout | ED | 3 | 42128 | 18677 | 33.1% | 32.5% | -0.083 | 0.022 | -0.041 | 0.088 |
| 10:00 | 4 | failed breakout | E1 | 3 | 29637 | 14051 | 34.0% | 34.2% | -0.103 | -0.101 | -0.035 | -0.016 |
| 10:00 | 4 | failed breakout | ED | 3 | 29650 | 14059 | 29.1% | 28.1% | -0.081 | -0.063 | -0.017 | 0.020 |
| 16:30 | 2 | breakout | E1 | 3 | 46505 | 21014 | 32.4% | 34.9% | -0.174 | -0.111 | -0.112 | -0.015 |
| 16:30 | 2 | breakout | ED | 3 | 46510 | 21020 | 34.4% | 35.9% | -0.159 | -0.086 | -0.106 | -0.008 |
| 16:30 | 2 | failed breakout | E1 | 3 | 31243 | 14729 | 34.8% | 34.4% | -0.142 | -0.149 | -0.063 | -0.048 |
| 16:30 | 2 | failed breakout | ED | 3 | 31259 | 14738 | 39.4% | 38.3% | -0.104 | -0.091 | -0.046 | -0.017 |
| 16:30 | 4 | breakout | E1 | 3 | 42752 | 19184 | 36.5% | 37.5% | -0.148 | -0.102 | -0.097 | -0.021 |
| 16:30 | 4 | breakout | ED | 3 | 42763 | 19193 | 40.2% | 41.7% | -0.111 | -0.055 | -0.072 | 0.001 |
| 16:30 | 4 | failed breakout | E1 | 3 | 28377 | 13619 | 33.7% | 33.2% | -0.163 | -0.193 | -0.073 | -0.069 |
| 16:30 | 4 | failed breakout | ED | 3 | 28390 | 13631 | 40.1% | 39.4% | -0.117 | -0.116 | -0.056 | -0.037 |

Filter trend, pooled over the cells (trade-weighted):

| session | N | reading | exit | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10:00 | 2 | breakout | E1 | 3 | 27074 | 13062 | 30.4% | 32.1% | -0.181 | -0.124 | -0.120 | -0.032 |
| 10:00 | 2 | breakout | ED | 3 | 27083 | 13069 | 24.3% | 23.4% | -0.190 | -0.079 | -0.132 | 0.013 |
| 10:00 | 2 | failed breakout | E1 | 3 | 11996 | 6277 | 32.5% | 33.4% | -0.121 | -0.109 | -0.049 | -0.019 |
| 10:00 | 2 | failed breakout | ED | 3 | 11999 | 6277 | 25.6% | 25.4% | -0.103 | -0.076 | -0.033 | 0.017 |
| 10:00 | 4 | breakout | E1 | 3 | 22553 | 10470 | 34.2% | 36.2% | -0.113 | -0.029 | -0.064 | 0.045 |
| 10:00 | 4 | breakout | ED | 3 | 22563 | 10475 | 31.5% | 30.9% | -0.114 | -0.013 | -0.068 | 0.056 |
| 10:00 | 4 | failed breakout | E1 | 3 | 8943 | 4676 | 31.8% | 32.7% | -0.144 | -0.129 | -0.072 | -0.041 |
| 10:00 | 4 | failed breakout | ED | 3 | 8947 | 4676 | 25.3% | 25.9% | -0.123 | -0.062 | -0.056 | 0.027 |
| 16:30 | 2 | breakout | E1 | 3 | 28167 | 12964 | 29.7% | 31.6% | -0.244 | -0.192 | -0.179 | -0.096 |
| 16:30 | 2 | breakout | ED | 3 | 28165 | 12965 | 31.7% | 33.1% | -0.229 | -0.171 | -0.173 | -0.091 |
| 16:30 | 2 | failed breakout | E1 | 3 | 13225 | 6505 | 33.8% | 33.6% | -0.147 | -0.155 | -0.057 | -0.031 |
| 16:30 | 2 | failed breakout | ED | 3 | 13222 | 6504 | 38.1% | 37.4% | -0.124 | -0.112 | -0.062 | -0.029 |
| 16:30 | 4 | breakout | E1 | 3 | 22954 | 10582 | 35.2% | 35.9% | -0.175 | -0.133 | -0.118 | -0.051 |
| 16:30 | 4 | breakout | ED | 3 | 22952 | 10574 | 38.3% | 40.0% | -0.144 | -0.099 | -0.103 | -0.040 |
| 16:30 | 4 | failed breakout | E1 | 3 | 9205 | 4853 | 33.0% | 33.0% | -0.162 | -0.180 | -0.055 | -0.039 |
| 16:30 | 4 | failed breakout | ED | 3 | 9203 | 4853 | 38.7% | 38.5% | -0.142 | -0.127 | -0.077 | -0.044 |

By cell, filter none:

| cell | session | reading | exit | defs | trades A | trades B | win A | win B | net A | net B | zero A | zero B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| long:fx_cross | 10:00 | breakout | E1 | 2 | 33471 | 13780 | 33.6% | 34.7% | -0.145 | -0.070 | -0.089 | 0.028 |
| long:fx_cross | 10:00 | breakout | ED | 2 | 33479 | 13787 | 30.5% | 28.4% | -0.127 | -0.036 | -0.077 | 0.054 |
| long:fx_cross | 10:00 | failed breakout | E1 | 2 | 22651 | 9981 | 33.4% | 34.6% | -0.138 | -0.103 | -0.064 | -0.004 |
| long:fx_cross | 10:00 | failed breakout | ED | 2 | 22654 | 9981 | 29.3% | 29.5% | -0.138 | -0.053 | -0.073 | 0.038 |
| long:fx_cross | 16:30 | breakout | E1 | 2 | 34268 | 14575 | 31.1% | 35.1% | -0.262 | -0.165 | -0.193 | -0.053 |
| long:fx_cross | 16:30 | breakout | ED | 2 | 34278 | 14580 | 34.3% | 37.6% | -0.222 | -0.112 | -0.172 | -0.036 |
| long:fx_cross | 16:30 | failed breakout | E1 | 2 | 22883 | 10122 | 32.3% | 32.7% | -0.223 | -0.225 | -0.109 | -0.071 |
| long:fx_cross | 16:30 | failed breakout | ED | 2 | 22895 | 10125 | 38.5% | 38.6% | -0.152 | -0.118 | -0.086 | -0.029 |
| long:fx_major_minor | 10:00 | breakout | E1 | 2 | 53884 | 25698 | 34.2% | 36.6% | -0.085 | -0.008 | -0.034 | 0.066 |
| long:fx_major_minor | 10:00 | breakout | ED | 2 | 53886 | 25701 | 29.1% | 29.0% | -0.092 | 0.038 | -0.043 | 0.110 |
| long:fx_major_minor | 10:00 | failed breakout | E1 | 2 | 38453 | 18479 | 34.8% | 34.2% | -0.065 | -0.090 | -0.001 | -0.009 |
| long:fx_major_minor | 10:00 | failed breakout | ED | 2 | 38458 | 18482 | 28.6% | 27.2% | -0.037 | -0.055 | 0.025 | 0.025 |
| long:fx_major_minor | 16:30 | breakout | E1 | 2 | 54153 | 25140 | 36.4% | 36.7% | -0.100 | -0.074 | -0.051 | 0.002 |
| long:fx_major_minor | 16:30 | breakout | ED | 2 | 54159 | 25150 | 39.1% | 39.2% | -0.084 | -0.046 | -0.041 | 0.017 |
| long:fx_major_minor | 16:30 | failed breakout | E1 | 2 | 35994 | 17612 | 35.4% | 34.3% | -0.109 | -0.146 | -0.042 | -0.056 |
| long:fx_major_minor | 16:30 | failed breakout | ED | 2 | 36010 | 17620 | 40.6% | 38.8% | -0.086 | -0.099 | -0.030 | -0.029 |
| long:index | 10:00 | breakout | E1 | 2 | 368 | 249 | 31.0% | 33.7% | -0.171 | -0.056 | -0.139 | 0.023 |
| long:index | 10:00 | breakout | ED | 2 | 411 | 283 | 32.8% | 35.0% | -0.137 | -0.069 | -0.107 | -0.011 |
| long:index | 10:00 | failed breakout | E1 | 2 | 288 | 205 | 34.7% | 33.7% | -0.050 | -0.050 | 0.021 | 0.040 |
| long:index | 10:00 | failed breakout | ED | 2 | 303 | 218 | 32.7% | 24.8% | -0.033 | -0.232 | 0.102 | -0.140 |
| long:index | 16:30 | breakout | E1 | 2 | 836 | 483 | 35.6% | 35.6% | -0.037 | -0.063 | 0.045 | -0.048 |
| long:index | 16:30 | breakout | ED | 2 | 836 | 483 | 33.4% | 37.3% | 0.049 | -0.112 | 0.149 | -0.097 |
| long:index | 16:30 | failed breakout | E1 | 2 | 743 | 614 | 38.1% | 40.2% | -0.059 | 0.032 | 0.000 | 0.106 |
| long:index | 16:30 | failed breakout | ED | 2 | 744 | 624 | 38.3% | 41.5% | -0.034 | 0.011 | 0.027 | 0.076 |

The ten definitions with the highest part-A t:

| variant_id | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | mean_r_B | mean_r_A_zero |
|---|---|---|---|---|---|---|
| OF-1630-2-trend-ED-M15-long:index | 152 | 0.267 | 2.303 | 1.000 | -0.067 | 0.334 |
| OB-1630-4-none-ED-M15-long:index | 373 | 0.158 | 1.513 | 1.000 | -0.021 | 0.217 |
| OF-1630-4-trend-ED-M15-long:index | 90 | 0.149 | 1.286 | 0.667 | -0.215 | 0.217 |
| OF-1630-2-trend-E1-M15-long:index | 152 | 0.120 | 1.157 | 0.667 | -0.100 | 0.157 |
| OF-1630-4-trend-E1-M15-long:index | 90 | 0.105 | 0.926 | 0.667 | -0.311 | 0.197 |
| OF-1630-2-none-ED-M15-long:index | 400 | 0.059 | 0.679 | 0.333 | 0.016 | 0.121 |
| OB-1630-4-none-E1-M15-long:index | 373 | 0.032 | 0.398 | 0.333 | 0.025 | 0.122 |
| OF-1000-2-trend-ED-M15-long:index | 67 | 0.044 | 0.176 | 1.000 | -0.448 | 0.336 |
| OF-1000-4-none-ED-M15-long:index | 148 | 0.023 | 0.168 | 1.000 | -0.323 | 0.112 |
| OB-1630-4-trend-ED-M15-long:index | 234 | 0.006 | 0.062 | 0.333 | 0.036 | 0.073 |

Part-A passers: 0; survivors: 0.

## Part 3: fill-bar check (descriptive, not counted)

I9, I10, I13 on H1 over the M15 universe, filter none. H1 rule = the stage-3f result on H1 bars; M15-resolved = the same H1 orders run on the M15 bars, so that the protective stop counts only inside the one M15 bar that fills. Part A / B by the cell's M15 boundary; from each instrument's first M15 bar.

| cell | setup | exit | part | trades H1 | trades M15 | fill-hour stop-outs H1 | fill-hour stop-outs M15 | share remaining | net R H1 | net R M15 | zero R H1 | zero R M15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| long:fx_cross | I10 | E3 | A | 11108 | 10515 | 1228 | 492 | 40.1% | -0.188 | -0.127 | -0.147 | -0.085 |
| long:fx_cross | I10 | E3 | B | 5337 | 4881 | 992 | 426 | 42.9% | -0.229 | -0.127 | -0.158 | -0.054 |
| long:fx_cross | I10 | EC | A | 9839 | 9307 | 1099 | 450 | 40.9% | -0.167 | -0.104 | -0.129 | -0.065 |
| long:fx_cross | I10 | EC | B | 4795 | 4389 | 900 | 390 | 43.3% | -0.228 | -0.130 | -0.159 | -0.061 |
| long:fx_cross | I13 | E1 | A | 17081 | 17030 | 708 | 710 | 100.3% | -0.223 | -0.220 | -0.170 | -0.166 |
| long:fx_cross | I13 | E1 | B | 6798 | 6792 | 216 | 216 | 100.0% | -0.148 | -0.146 | -0.057 | -0.053 |
| long:fx_cross | I13 | E2 | A | 16396 | 16749 | 696 | 712 | 102.3% | -0.245 | -0.245 | -0.193 | -0.190 |
| long:fx_cross | I13 | E2 | B | 6595 | 6732 | 204 | 209 | 102.5% | -0.144 | -0.142 | -0.064 | -0.067 |
| long:fx_cross | I13 | E3 | A | 15869 | 15845 | 695 | 698 | 100.4% | -0.254 | -0.254 | -0.195 | -0.194 |
| long:fx_cross | I13 | E3 | B | 6298 | 6286 | 213 | 211 | 99.1% | -0.146 | -0.146 | -0.063 | -0.064 |
| long:fx_cross | I9 | E3 | A | 16622 | 16240 | 884 | 428 | 48.4% | -0.148 | -0.123 | -0.100 | -0.075 |
| long:fx_cross | I9 | E3 | B | 8067 | 7762 | 741 | 360 | 48.6% | -0.167 | -0.122 | -0.095 | -0.049 |
| long:fx_cross | I9 | EC | A | 21398 | 20817 | 1214 | 528 | 43.5% | -0.182 | -0.152 | -0.140 | -0.111 |
| long:fx_cross | I9 | EC | B | 9816 | 9365 | 1009 | 456 | 45.2% | -0.171 | -0.116 | -0.098 | -0.042 |
| long:fx_major_minor | I10 | E3 | A | 18798 | 17515 | 2758 | 1167 | 42.3% | -0.187 | -0.102 | -0.160 | -0.075 |
| long:fx_major_minor | I10 | E3 | B | 9448 | 8692 | 1856 | 862 | 46.4% | -0.183 | -0.072 | -0.145 | -0.034 |
| long:fx_major_minor | I10 | EC | A | 16776 | 15584 | 2523 | 1086 | 43.0% | -0.175 | -0.089 | -0.150 | -0.063 |
| long:fx_major_minor | I10 | EC | B | 8542 | 7837 | 1674 | 775 | 46.3% | -0.176 | -0.064 | -0.140 | -0.027 |
| long:fx_major_minor | I13 | E1 | A | 27998 | 27867 | 1007 | 989 | 98.2% | -0.115 | -0.113 | -0.082 | -0.080 |
| long:fx_major_minor | I13 | E1 | B | 12652 | 12624 | 421 | 420 | 99.8% | -0.063 | -0.057 | -0.011 | -0.005 |
| long:fx_major_minor | I13 | E2 | A | 26586 | 27151 | 922 | 941 | 102.1% | -0.111 | -0.114 | -0.078 | -0.080 |
| long:fx_major_minor | I13 | E2 | B | 12131 | 12380 | 391 | 398 | 101.8% | -0.068 | -0.064 | -0.015 | -0.015 |
| long:fx_major_minor | I13 | E3 | A | 24905 | 24857 | 915 | 908 | 99.2% | -0.113 | -0.114 | -0.076 | -0.077 |
| long:fx_major_minor | I13 | E3 | B | 11180 | 11170 | 371 | 371 | 100.0% | -0.079 | -0.080 | -0.023 | -0.024 |
| long:fx_major_minor | I9 | E3 | A | 27957 | 27187 | 1858 | 884 | 47.6% | -0.108 | -0.075 | -0.080 | -0.048 |
| long:fx_major_minor | I9 | E3 | B | 13932 | 13405 | 1278 | 634 | 49.6% | -0.092 | -0.041 | -0.051 | -0.001 |
| long:fx_major_minor | I9 | EC | A | 34364 | 33292 | 2474 | 1107 | 44.7% | -0.132 | -0.095 | -0.103 | -0.067 |
| long:fx_major_minor | I9 | EC | B | 17012 | 16313 | 1669 | 787 | 47.2% | -0.093 | -0.037 | -0.052 | 0.003 |
| long:index | I10 | E3 | A | 1019 | 940 | 234 | 131 | 56.0% | -0.158 | -0.056 | -0.115 | -0.004 |
| long:index | I10 | E3 | B | 462 | 410 | 89 | 23 | 25.8% | -0.101 | 0.051 | -0.039 | 0.107 |
| long:index | I10 | EC | A | 916 | 841 | 214 | 121 | 56.5% | -0.172 | -0.072 | -0.130 | -0.022 |
| long:index | I10 | EC | B | 403 | 357 | 75 | 18 | 24.0% | -0.055 | 0.101 | 0.004 | 0.149 |
| long:index | I13 | E1 | A | 1182 | 1160 | 31 | 29 | 93.5% | -0.003 | 0.023 | 0.043 | 0.069 |
| long:index | I13 | E1 | B | 540 | 536 | 15 | 15 | 100.0% | 0.028 | 0.020 | 0.063 | 0.051 |
| long:index | I13 | E2 | A | 1117 | 1091 | 30 | 28 | 93.3% | 0.021 | 0.034 | 0.041 | 0.062 |
| long:index | I13 | E2 | B | 524 | 524 | 20 | 20 | 100.0% | -0.005 | -0.018 | 0.037 | 0.029 |
| long:index | I13 | E3 | A | 1030 | 1027 | 37 | 36 | 97.3% | 0.103 | 0.087 | 0.154 | 0.127 |
| long:index | I13 | E3 | B | 486 | 484 | 16 | 16 | 100.0% | -0.071 | -0.116 | -0.019 | -0.061 |
| long:index | I9 | E3 | A | 1485 | 1414 | 229 | 134 | 58.5% | -0.088 | -0.031 | -0.038 | 0.018 |
| long:index | I9 | E3 | B | 711 | 673 | 82 | 31 | 37.8% | -0.065 | -0.002 | -0.009 | 0.046 |
| long:index | I9 | EC | A | 1821 | 1723 | 310 | 186 | 60.0% | -0.107 | -0.042 | -0.062 | 0.002 |
| long:index | I9 | EC | B | 880 | 821 | 123 | 48 | 39.0% | -0.075 | 0.008 | -0.039 | 0.037 |

Pooled over the three cells:

| setup | exit | part | trades H1 | trades M15 | fill-hour stop-outs H1 | M15 | share remaining | net R H1 | net R M15 | zero R H1 | zero R M15 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| I10 | E3 | A | 30925 | 28970 | 4220 | 1790 | 42.4% | -0.186 | -0.110 | -0.154 | -0.077 |
| I10 | E3 | B | 15247 | 13983 | 2937 | 1311 | 44.6% | -0.196 | -0.088 | -0.146 | -0.037 |
| I10 | EC | A | 27531 | 25732 | 3836 | 1657 | 43.2% | -0.172 | -0.094 | -0.142 | -0.063 |
| I10 | EC | B | 13740 | 12583 | 2649 | 1183 | 44.7% | -0.190 | -0.082 | -0.142 | -0.034 |
| I13 | E1 | A | 46261 | 46057 | 1746 | 1728 | 99.0% | -0.152 | -0.149 | -0.111 | -0.108 |
| I13 | E1 | B | 19990 | 19952 | 652 | 651 | 99.8% | -0.090 | -0.085 | -0.025 | -0.019 |
| I13 | E2 | A | 44099 | 44991 | 1648 | 1681 | 102.0% | -0.157 | -0.159 | -0.117 | -0.117 |
| I13 | E2 | B | 19250 | 19636 | 615 | 627 | 102.0% | -0.092 | -0.089 | -0.030 | -0.031 |
| I13 | E3 | A | 41804 | 41729 | 1647 | 1642 | 99.7% | -0.161 | -0.162 | -0.115 | -0.116 |
| I13 | E3 | B | 17964 | 17940 | 600 | 598 | 99.7% | -0.102 | -0.104 | -0.037 | -0.039 |
| I9 | E3 | A | 46064 | 44841 | 2971 | 1446 | 48.7% | -0.122 | -0.091 | -0.086 | -0.056 |
| I9 | E3 | B | 22710 | 21840 | 2101 | 1025 | 48.8% | -0.118 | -0.068 | -0.065 | -0.017 |
| I9 | EC | A | 57583 | 55832 | 3998 | 1821 | 45.5% | -0.150 | -0.115 | -0.116 | -0.081 |
| I9 | EC | B | 27708 | 26499 | 2801 | 1291 | 46.1% | -0.120 | -0.064 | -0.068 | -0.012 |

Cells x exits x parts with a positive net M15-resolved mean R: 7 of 42.

## Decisions

1. Universe: instruments within the 15% M15 cost rule (`reports/cost_map_m15.csv`, affordable_M15 = yes) with M15 history in discovery by the Data module's loader (history rule and D-046 on); cells with at least 5 such instruments (long:fx_major_minor 9, long:fx_cross 5, long:index 5). HK50 is in the index cell for part 1 and left out of part 2.
2. The D-035 entry-hour spread test is applied to every M15 bar by its hour of the week (the H1 rule on M15 bars); the hour's spread is charged. An entry bar in a failing hour is not taken.
3. The stage-3 and stage-3f signal modules are called with the timeframe label H1 on M15 bars (their step table has no M15); `trend_ok` is replaced by the H1 trend. An H1 bar is used for an M15 bar only if it ends at or before that M15 bar's start (the most conservative reading of 'completed before the signal bar'); trend = close above the EMA20 of H1 closes and the EMA rising (the engine's 5-bar slope); short is the mirror. The session filter (09:00-18:59) is read from the hour of the next bar's open, as on H1.
4. S7, S8 and S10 are written for H1; on M15 they run as written by bar counts (VWAP from the first bar of the server day, the sixth bar of the day is the sixth M15 bar; the break of more than 6 hours); S10 only in the index cell. Bar counts of all setups and exits are unchanged (64 bars = 16 hours).
5. Part 2: the range bars must be consecutive M15 bars from T (a day with a missing bar has no range); A is ATR(20) at the bar where the order is placed (breakout: last range bar; failed breakout: the confirming bar); the trend flag is that bar's. Breakout stop orders at range high + 0.1 A and range low - 0.1 A valid 16 bars, stop at the other side of the range, floor 0.5 A and skip beyond 4 A as in s3f.
6. Failed breakout: every pattern of a bar closing beyond the range within 16 bars and the first close back inside [low, high] within the next 4 bars is a candidate; the first candidate of the day that survives the filter is the trade (one per session and day). Stop: extreme since the range ended +/- 0.25 A.
7. Exit ED closes at the open of the first bar at or after 22:45 of the same server day (the 22:45 bar when it exists; a short pays the ask), at the close of the last bar of the day when there is none. An entry in the last bar before that exit, or later, is not a trade. E1 positions may run into the next day and then block that day's orders (one position per definition).
8. The order loop of part 2 is the stage-3f loop copied with one added limit (the last bar a position may use); a test shows identical trades to the original loop when the limit does not bind.
9. The zero-cost pass inside each counted run uses the same signals with spread 0 and commission 0; zero spread changes which orders fill and which stops are hit, so trade counts differ and pooled zero-cost figures are weighted by their own trade counts. It is not counted.
10. Part A / B by the rule of s3a on the cell's M15 bars; thresholds unchanged. The index cell's rule gives a boundary of 2018-05-01 (index M15 data start in 2017 and discovery ends in 2018), so index part B is eight months.
11. Random benchmark for part-A passers: the stage-3f routine (500 sets, market entries at random eligible bars with the definition's own stop distances and exit). It does not support exit ED; no part-A passer used ED.
12. Part 3: the same H1 orders (same A, stops, rows) are placed at the close of the last M15 bar of the signal hour and run on M15 bars; trails of EC and E3 are H1 quantities made effective at the last M15 bar of the completing H1 bar; time limits are 4 times the H1 counts (a time exit can differ by up to 3 M15 bars); E2's break-even test and the targets are evaluated on M15 bars in the resolved run. Rows need M15 bars for the signal hour and the order's life.
13. Financing is not charged in screening (I-018); any survivor still needs the event simulator with financing.

