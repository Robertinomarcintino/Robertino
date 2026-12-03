# Q6 time windows (programme v1.17 s3m): S1-S13 and I1-I16 inside UTC windows

Run P3-0071 | data 8c1cdac9326c644a | 1999-01-04 .. 2018-12-31 (discovery; H1 and M15 long track to 2018-12-31; M15 bars after the M15 history rule) | cost model cm-mt5-0.1 | Q6 time windows (programme v1.17 s3m)

## Result in one paragraph

Run P3-0071 tested 3180 definition x cell rows (counted toward N; the zero-cost pass is not counted). 8 passed part A (expected by chance alone: 4.3), 0 are survivors (expected by chance: 0.10). Pooled over all definitions, the means after costs are in the table below next to the unfiltered base of the same cells, filters and exits (published runs S1-S13 H1 P3-0028, S1-S13 H1 zero cost P3-0033, I1-I16 H1 P3-0037, I1-I16 H1 zero cost P3-0038, M15 library P3-0052).

## What was run

S1-S13 (programme 3c) and I1-I16 (3f) with all their exits, filters none and trend, signals allowed only when the signal bar opens inside a window (UTC): W1 13:00-17:59, W2 07:00-09:59, W3 00:00-05:59. Cells: the H1 cells of 3c (long:fx_cross, long:fx_major_minor, long:index) and the M15 cells of 3k (long:fx_major_minor, long:fx_cross, long:index). Loader: D-046 on (asserted on every unit), M15 start rule on. Costs cm-mt5-0.1, no financing (screening). The kernels, signal modules, cost handling, part A / B boundaries and survivor rule are the published ones; the window is one more signal filter, applied to the signal list after the trend filter, where the session filter acts, before the one-position rule. Random benchmark of part-A passers: 500 sets, entries drawn at random eligible bars whose signal bar opens inside the same window.

## Decisions (written before reading results)

1. **Reference bar (W-1).** The programme says entries are allowed only when the signal bar opens inside a window. The session filter of 3c tests the open of the bar after the signal bar (the entry bar). The programme text is followed literally: the window tests the open of the SIGNAL bar (`i_sig`); for a market entry at the next open the entry therefore happens one bar later, which at the window's last bar is outside it by up to one bar (15 minutes on M15, 1 hour on H1). For resting orders (S2, S3, S6 limit orders, I9, I10, I13 stop orders) only the signal bar is tested, not the fill bar. The random benchmark applies the same rule: the bar before a random entry bar must open inside the window.
2. **UTC conversion (W-2).** Server time = UTC+3 while the United States is on summer time, UTC+2 otherwise. US rule: second Sunday of March to first Sunday of November from 2007; first Sunday of April to last Sunday of October before 2007; the switch at 02:00 New York time. The server clock is taken to change at the same instant (09:00 server clock on the switch day: 07:00 UTC in spring, 06:00 UTC in autumn). Approximation stated: the repeated server hour 08:00-08:59 after the autumn switch counts as summer time; no instrument of these cells has bars at the switch moment (it falls in the weekend closure). The conversion depends only on the bar's time stamp (tested for dates on both sides of every switch, for the old and the new rule).
3. **Filters (W-3).** Only none and trend; trend + session is not part of Q6 (the windows replace the session filter). The M15 trend is the H1 trend of 3k (EMA20 of completed H1 bars).
4. **Definitions (W-4).** Per cell: applicable setups (S7, S8 and S10 as in 3c on H1; on M15 as written, as in 3k) x filters (2) x windows (3) x exits (as written for each setup). Each is one count toward N. No window combination, no tuning.
5. **Base (W-5).** The unfiltered base next to the windows is not rerun: it is the published runs listed above, pooled over the same cells, filters and exits (trade-weighted). A 24-hour window reproduces the published pipeline exactly on synthetic data (test). The unit check below compares the bars of every instrument with the base runs.
6. **Pooling (W-6).** Pooled mean R is the trade-weighted mean over the definitions of the row (definitions of different exits overlap in time; this summarises the table, it is not a trade-level statistic). Win rate: trade-weighted. Zero cost: the zero-cost pass of the same run (spread 0, commission 0, same signals); for the bases the logged zero-cost runs of the base stages.
7. **Part B / minimum trades.** Survivor rule of 3c: part A mean R > 0, t >= 3, at least 200 trades, 60% of instruments positive; part B mean R > 0, t >= 2, at least 60 trades, 60% of instruments. Windows cut the number of trades, so many definitions cannot reach the minimum; they are tested all the same and counted.

## Counts by window, timeframe and filter (tested, passed part A, survivors; expected by chance)

| tf | window | filter | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|---|---|
| H1 | W1 | none | 265 | 0 | 0 | 0.3578 | 0.008228 | 0 |
| H1 | W1 | trend | 265 | 0 | 0 | 0.3578 | 0.008228 | 0 |
| H1 | W2 | none | 265 | 0 | 0 | 0.3578 | 0.008228 | 0 |
| H1 | W2 | trend | 265 | 0 | 0 | 0.3578 | 0.008228 | 0 |
| H1 | W3 | none | 265 | 1 | 0 | 0.3578 | 0.008228 | 0 |
| H1 | W3 | trend | 265 | 1 | 0 | 0.3578 | 0.008228 | 0 |
| M15 | W1 | none | 265 | 1 | 0 | 0.3578 | 0.008228 | 4 |
| M15 | W1 | trend | 265 | 1 | 0 | 0.3578 | 0.008228 | 4 |
| M15 | W2 | none | 265 | 0 | 0 | 0.3578 | 0.008228 | 0 |
| M15 | W2 | trend | 265 | 0 | 0 | 0.3578 | 0.008228 | 3 |
| M15 | W3 | none | 265 | 2 | 0 | 0.3578 | 0.008228 | 0 |
| M15 | W3 | trend | 265 | 2 | 0 | 0.3578 | 0.008228 | 0 |

Chance expectation over everything: 4.29 definitions passing part A, 0.099 survivors (tested x 0.00135; x 0.023 of those for part B).

## Pooled means: window x timeframe x filter, next to the unfiltered base

| window | tf | filter | definitions | trades | win_rate | meanR_net_A | meanR_net_B | n_A | n_B | meanR_zero_A | meanR_zero_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base (all hours) | H1 | none | 265 | 5023239 | 0.2875 | -0.09641 | -0.1145 | 3060815 | 1962424 | -0.03108 | -0.02485 |
| W1 | H1 | none | 265 | 1919998 | 0.2828 | -0.117 | -0.132 | 1176438 | 743560 | -0.05004 | -0.0392 |
| W2 | H1 | none | 265 | 1346014 | 0.2941 | -0.06708 | -0.09043 | 838251 | 507763 | -0.0105 | -0.01029 |
| W3 | H1 | none | 265 | 1480440 | 0.2818 | -0.08121 | -0.07876 | 894353 | 586087 | -0.01997 | 0.002142 |
| base (all hours) | H1 | trend | 265 | 2633249 | 0.286 | -0.1024 | -0.1182 | 1610318 | 1022931 | -0.03849 | -0.02719 |
| W1 | H1 | trend | 265 | 917031 | 0.2766 | -0.1334 | -0.151 | 562488 | 354543 | -0.06781 | -0.05729 |
| W2 | H1 | trend | 265 | 635346 | 0.2966 | -0.06465 | -0.09189 | 397325 | 238021 | -0.009247 | -0.01107 |
| W3 | H1 | trend | 265 | 696553 | 0.2885 | -0.08069 | -0.05625 | 422611 | 273942 | -0.01881 | 0.02681 |
| base (all hours) | M15 | none | 265 | 10896861 | 0.2812 | -0.1563 | -0.1522 | 7272007 | 3624854 | -0.06596 | -0.01774 |
| W1 | M15 | none | 265 | 3188560 | 0.2929 | -0.1696 | -0.1721 | 2138185 | 1050375 | -0.089 | -0.05238 |
| W2 | M15 | none | 265 | 2690410 | 0.275 | -0.1225 | -0.1126 | 1784983 | 905427 | -0.04537 | 0.003793 |
| W3 | M15 | none | 265 | 3234347 | 0.2688 | -0.1617 | -0.1264 | 2159606 | 1074741 | -0.06877 | 0.01268 |
| base (all hours) | M15 | trend | 265 | 4991159 | 0.2768 | -0.1759 | -0.1678 | 3372288 | 1618871 | -0.0835 | -0.02859 |
| W1 | M15 | trend | 265 | 1231326 | 0.2881 | -0.1895 | -0.1743 | 834492 | 396834 | -0.1081 | -0.05063 |
| W2 | M15 | trend | 265 | 1087521 | 0.2694 | -0.1396 | -0.1403 | 728700 | 358821 | -0.0628 | -0.02406 |
| W3 | M15 | trend | 265 | 1528776 | 0.2653 | -0.1808 | -0.1563 | 1033864 | 494912 | -0.08759 | -0.01623 |

## Per family (setup): window x timeframe x filter

Full table: `tables/w_by_family.csv` (base row first in each group). Here the pooled mean R net in part A / part B of each setup, filters pooled by trades:

### H1

| setup | R net A W1 | R net A W2 | R net A W3 | R net A base | R net B W1 | R net B W2 | R net B W3 | R net B base |
|---|---|---|---|---|---|---|---|---|
| I1 | -0.09826 | -0.05248 | -0.1097 | -0.122 | -0.1117 | -0.03416 | -0.075 | -0.1209 |
| I2 | -0.06019 | -0.1843 | -0.09707 | -0.08069 | -0.1374 | 0.01688 | -0.03701 | -0.08606 |
| I3 | -0.1049 | -0.02124 | -0.01132 | -0.03134 | -0.1145 | -0.08589 | -0.0163 | -0.05728 |
| I4 | -0.04721 | -0.01165 | -0.07553 | -0.07238 | -0.08281 | -0.0159 | -0.06268 | -0.06841 |
| I5 | 0.008506 | 0.006821 | -0.01597 | -0.02061 | -0.07531 | -0.002224 | -0.03169 | -0.0418 |
| I6 | -0.06075 | -0.06122 | -0.08333 | -0.08375 | -0.1148 | -0.04097 | -0.01422 | -0.07791 |
| I7 | -0.1636 | -0.03133 | -0.09296 | -0.1187 | -0.1436 | -0.08851 | -0.05431 | -0.1368 |
| I8 | -0.0488 | -0.07297 | 0.01774 | -0.05895 | -0.09174 | -0.1091 | 0.0406 | -0.07938 |
| I9 | -0.131 | -0.1004 | -0.1068 | -0.1485 | -0.159 | -0.1051 | -0.09697 | -0.1621 |
| I10 | -0.1471 | -0.1069 | -0.1043 | -0.1822 | -0.1891 | -0.127 | -0.1147 | -0.2181 |
| I11 | -0.1067 | 0.03947 | -0.02599 | -0.0615 | -0.1267 | -0.1074 | -0.06145 | -0.1181 |
| I12 | -0.1379 | -0.05436 | -0.1336 | -0.1133 | -0.1685 | -0.1088 | -0.02286 | -0.1334 |
| I13 | -0.2177 | -0.1202 | -0.1775 | -0.1872 | -0.2067 | -0.09029 | -0.07796 | -0.1536 |
| I14 | 0.01536 | -0.02345 | 0.06496 | -0.01612 | -0.1701 | 0.1144 | -0.02916 | -0.06387 |
| I15 | -0.02481 | -0.04256 | -0.02662 | -0.02948 | -0.01415 | -0.02091 | -0.04258 | -0.04991 |
| I16 | -0.0562 | -0.08268 | -0.04303 | -0.06634 | -0.0352 | -0.1262 | -0.05417 | -0.09204 |
| S1 | -0.06324 | -0.1221 | -0.09304 | -0.07966 | -0.1067 | -0.07351 | -0.1282 | -0.1177 |
| S2 | -0.05904 | -0.07051 | -0.02767 | -0.04568 | -0.1546 | -0.122 | -0.09002 | -0.1243 |
| S3 | -0.02766 | -0.07565 | -0.03369 | -0.05251 | -0.1249 | -0.1103 | -0.1262 | -0.1158 |
| S4 | -0.1732 | -0.1017 | -0.1447 | -0.1451 | -0.1979 | -0.1355 | -0.08782 | -0.1538 |
| S5 | -0.1552 | -0.1338 | -0.148 | -0.1344 | -0.1666 | -0.1118 | -0.1215 | -0.1428 |
| S6 | -0.01064 | -0.09587 | -0.03872 | -0.04027 | -0.06846 | -0.03346 | -0.0165 | -0.04734 |
| S7 | -0.1264 | -0.06275 | -0.02661 | -0.07892 | -0.08716 | -0.1137 | -0.08475 | -0.1008 |
| S8 | -0.2879 | -0.03282 | -0.1771 | -0.1228 | -0.1548 | -0.2549 | -0.2084 | -0.2098 |
| S9 | -0.01392 | 0.2936 | 0.03507 | 0.03845 | -0.0912 | -0.09207 | 0.3883 | -0.08079 |
| S10 | -0.3325 | 0.03225 | -0.1707 | -0.186 |  | 0.1511 | -0.04702 | -0.007133 |
| S11 | -0.1224 | -0.06015 | -0.09102 | -0.1018 | -0.1619 | -0.06394 | -0.08002 | -0.1207 |
| S12 | -0.1495 | -0.1068 | -0.11 | -0.132 | -0.2094 | -0.03721 | -0.1418 | -0.1604 |
| S13 | -0.1731 | -0.0624 | -0.03289 | -0.09131 | -0.07658 | -0.1721 | -0.1261 | -0.1212 |

### M15

| setup | R net A W1 | R net A W2 | R net A W3 | R net A base | R net B W1 | R net B W2 | R net B W3 | R net B base |
|---|---|---|---|---|---|---|---|---|
| I1 | -0.1687 | -0.08816 | -0.09469 | -0.1317 | -0.165 | -0.09741 | -0.06736 | -0.1432 |
| I2 | -0.1667 | -0.04472 | -0.103 | -0.1231 | -0.1836 | -0.1236 | -0.02745 | -0.1459 |
| I3 | -0.09419 | -0.05262 | -0.05972 | -0.0641 | -0.1284 | -0.1264 | -0.09721 | -0.1139 |
| I4 | -0.1622 | -0.04702 | -0.1019 | -0.1274 | -0.1724 | -0.06915 | -0.05153 | -0.121 |
| I5 | -0.1089 | -0.09283 | -0.1232 | -0.1277 | -0.1085 | -0.0427 | -0.06496 | -0.1009 |
| I6 | -0.1694 | -0.08693 | -0.1229 | -0.1355 | -0.1939 | -0.1085 | -0.08998 | -0.1424 |
| I7 | -0.1667 | -0.09599 | -0.1245 | -0.1256 | -0.1756 | -0.1246 | -0.136 | -0.1599 |
| I8 | -0.1172 | -0.1685 | -0.2861 | -0.2657 | -0.1013 | -0.0632 | -0.1925 | -0.1811 |
| I9 | -0.2152 | -0.1992 | -0.2562 | -0.2596 | -0.1975 | -0.1195 | -0.1442 | -0.1832 |
| I10 | -0.2386 | -0.2217 | -0.2622 | -0.2801 | -0.2313 | -0.1844 | -0.2183 | -0.2332 |
| I11 | -0.1483 | -0.05081 | -0.1236 | -0.1302 | -0.1573 | -0.06108 | -0.1219 | -0.1334 |
| I12 | -0.1907 | -0.1221 | -0.2111 | -0.1776 | -0.2099 | -0.1067 | -0.1467 | -0.1619 |
| I13 | -0.2933 | -0.2415 | -0.3852 | -0.3228 | -0.1838 | -0.09577 | -0.1909 | -0.1869 |
| I14 | -0.07353 | -0.07533 | -0.02142 | -0.06958 | -0.1094 | -0.08706 | -0.06215 | -0.0864 |
| I15 | -0.07474 | -0.06953 | -0.158 | -0.1114 | -0.1068 | -0.0125 | -0.1145 | -0.1017 |
| I16 | -0.1083 | -0.0581 | -0.09642 | -0.1038 | -0.1397 | -0.05698 | -0.1006 | -0.139 |
| S1 | -0.1744 | -0.1479 | -0.218 | -0.2019 | -0.1897 | -0.1185 | -0.1701 | -0.1933 |
| S2 | -0.1174 | -0.08408 | -0.1347 | -0.1298 | -0.18 | -0.1485 | -0.1891 | -0.1842 |
| S3 | -0.1054 | -0.0499 | -0.1154 | -0.09337 | -0.1977 | -0.1369 | -0.1908 | -0.1663 |
| S4 | -0.2201 | -0.1822 | -0.2185 | -0.2005 | -0.2425 | -0.1676 | -0.2073 | -0.2172 |
| S5 | -0.2036 | -0.2217 | -0.2174 | -0.1936 | -0.193 | -0.2069 | -0.1692 | -0.1654 |
| S6 | -0.07213 | 0.01025 | -0.07232 | -0.0498 | -0.08696 | -0.07061 | -0.07627 | -0.07766 |
| S7 | -0.1401 | -0.09019 | -0.05064 | -0.07283 | -0.1211 | -0.1224 | -0.07658 | -0.1011 |
| S8 | -0.4089 | -0.06633 | -0.2807 | -0.3406 | -1 | 0.3221 | -0.3 | -0.2376 |
| S9 | -0.1628 | 0.01681 | -0.04748 | -0.03913 | -0.04427 | -0.04647 | 0.00773 | -0.07965 |
| S10 |  | -0.1469 | -0.1169 | -0.08458 |  | 0.2949 | -0.04926 | 0.004764 |
| S11 | -0.1724 | -0.1312 | -0.2083 | -0.1841 | -0.1725 | -0.1121 | -0.1804 | -0.1794 |
| S12 | -0.2172 | -0.1644 | -0.258 | -0.2235 | -0.1904 | -0.19 | -0.2877 | -0.2442 |
| S13 | -0.2092 | -0.05394 | -0.1991 | -0.2046 | -0.1774 | -0.09398 | -0.1411 | -0.1966 |

## Part-A passers with random-benchmark percentiles

| variant_id | tf | cell | setup | filter | window | exit | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | n_B | mean_r_B | t_weekly_B | mean_r_A_zero | mean_r_B_zero | pass_B | survivor | pct_mean_A | pct_t_A | pct_mean_B | pct_t_B | rand_mean_p95_A | rand_mean_p50_A |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I3-none-W3-EN-H1-long:fx_cross | H1 | long:fx_cross | I3 | none | W3 | EN | 9265 | 0.04223 | 4.302 | 0.6 | 5361 | -0.03821 | -2.905 | 0.1023 | 0.05111 | False | False | 100 | 100 | 100 | 100 | -0.02494 | -0.03741 |
| I3-trend-W3-EN-H1-long:fx_cross | H1 | long:fx_cross | I3 | trend | W3 | EN | 6938 | 0.03875 | 3.38 | 0.7 | 3877 | -0.02747 | -1.762 | 0.09901 | 0.06182 | False | False | 100 | 100 | 100 | 99.8 | -0.02249 | -0.03685 |
| S7-none-W3-EN-M15-long:fx_cross | M15 | long:fx_cross | S7 | none | W3 | EN | 30604 | 0.07645 | 9.033 | 0.6 | 13890 | -0.08116 | -6.673 | 0.1769 | 0.09165 | False | False | 100 | 100 | 100 | 100 | -0.1031 | -0.1125 |
| S7-trend-W3-EN-M15-long:fx_cross | M15 | long:fx_cross | S7 | trend | W3 | EN | 11503 | 0.07135 | 6.254 | 0.6 | 5480 | -0.09443 | -5.733 | 0.1773 | 0.07743 | False | False | 100 | 100 | 100 | 100 | -0.09091 | -0.105 |
| I3-none-W1-EN-M15-long:fx_cross | M15 | long:fx_cross | I3 | none | W1 | EN | 16607 | 0.03283 | 4.282 | 0.6 | 7539 | -0.08879 | -7.103 | 0.1102 | 0.03899 | False | False | 100 | 100 | 100 | 96.2 | -0.05449 | -0.06323 |
| I3-none-W3-EN-M15-long:fx_cross | M15 | long:fx_cross | I3 | none | W3 | EN | 21678 | 0.03383 | 5.318 | 0.6 | 10355 | -0.0976 | -10.27 | 0.1331 | 0.06992 | False | False | 100 | 100 | 100 | 100 | -0.06199 | -0.07008 |
| I3-trend-W1-EN-M15-long:fx_cross | M15 | long:fx_cross | I3 | trend | W1 | EN | 14074 | 0.03666 | 4.518 | 0.6 | 6414 | -0.09804 | -7.039 | 0.1144 | 0.03076 | False | False | 100 | 100 | 100 | 96.6 | -0.05325 | -0.06515 |
| I3-trend-W3-EN-M15-long:fx_cross | M15 | long:fx_cross | I3 | trend | W3 | EN | 18875 | 0.03148 | 4.686 | 0.6 | 8973 | -0.09889 | -10.03 | 0.1313 | 0.06884 | False | False | 100 | 100 | 100 | 100 | -0.06134 | -0.06967 |

## Survivors

None. (A survivor is not a candidate: it would still need a stated reason, the comparison with yardsticks and the event simulator with financing.)

## Unit check against the base runs

| base_table | base_run | tf | units_run | units_base | units_in_both | units_with_different_bars |
|---|---|---|---|---|---|---|
| p3_setups/tables/s3_instruments.csv | P3-0028 | H1 | 37 | 37 | 37 | 0 |
| p3_indicators/tables/i_instruments.csv | P3-0037 | H1 | 37 | 37 | 37 | 0 |
| p3_m15/tables/lib_instruments.csv | P3-0052 | M15 | 19 | 19 | 19 | 0 |

(units_with_different_bars = 0 means every instrument of this run has exactly the bars of the base run.)

## Not verified / limits

* The windows are tested on discovery data with today's costs (I-023: early-year spreads were wider); a window result that depends on years before about 2010 is not evidence.
* The UTC conversion rests on the stated rule; it was not checked against an external time source (no such source in the data). A one-hour error in the conversion would move the windows by one hour in the affected weeks.
* Pooled means mix definitions that overlap in time; they describe the table, not an account.