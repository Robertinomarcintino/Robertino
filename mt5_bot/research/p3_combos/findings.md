# Stage 3h: combinations (fixed definitions), programme v1.10 section 3h

Run `P3-0040`. Every number below comes from the tables in `tables/` of this run (footer line of each table: run P3-0040 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03).

This is discovery data only (parts A and B). Nothing here touches the test or vault data.

## Short answer

* **H1 (agreement and levels): 448 definition x cell tested, 0 passed part A, 0 survivors** (chance would give about 0.6 passers in A and 0.014 survivors).
* **H2 (context model): 84 definition x cell tested, 0 passed the last third of part A, 0 survivors** (chance would give about 1.9 and 0.044).
* N added to the programme by this run: 532 (H1 448 + H2 84).

## What was run

Base signals: all of S1-S13 and I1-I16 with filter none, on every cell and timeframe where the setup is defined (S7, S8 and S10 follow section 3c). Each base signal carries *agree* (other setup families with a same-direction signal at the signal bar or in the 3 bars before) and *levels* (level classes of section 3d within 0.25 A of the entry price on the protective side or at it). One signal table per instrument, one position at a time across all setups (first signal wins, same bar the lower setup number; S1-S13 come before I1-I16).

**H1:** rules C1 (agree >= 2), C2 (agree >= 3), C3 (levels >= 2), C4 (agree >= 2 and levels >= 2) x filter none / trend x exit E1 / E3 = 16 per cell and timeframe. Survivor rule and random benchmark of section 3c.

**H2:** one gradient-boosted model per timeframe (all cells together) on every base signal simulated alone with E1 net of costs; fitted on the first two thirds of part A by signal date, thresholds on the last third, part B scored once with the frozen model. Rules K1 (above the 90th percentile), K2 (75th), K3 (above 0), exit E1, one-position rule.

Cells and instruments: 28 cells; 732 instruments; units skipped or dropped are listed at the end.

## H1: results

### Counts (tested / passed part A / survivors / expected by chance)

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 448 | 0 | 0 | 0.6048 | 0.01391 | 0 |
| tf=D1 | 240 | 0 | 0 | 0.324 | 0.007452 | 0 |
| tf=H1 | 48 | 0 | 0 | 0.0648 | 0.00149 | 0 |
| tf=H4 | 160 | 0 | 0 | 0.216 | 0.004968 | 0 |
| setup=C1 | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C2 | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C3 | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C4 | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |

### Pooled mean R of the 16 definitions (trade-weighted over cells; net of costs)

| rule | filter | exit | cells | n_A | mean_R_A | n_B | mean_R_B | cells_pos_A_and_B | passed_A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | none | E1 | 28 | 142857 | -0.06987 | 89378 | -0.09544 | 1 | 0 | 0 |
| C1 | none | E3 | 28 | 121582 | -0.07893 | 75402 | -0.1125 | 2 | 0 | 0 |
| C1 | trend | E1 | 28 | 142589 | -0.06705 | 97193 | -0.09895 | 1 | 0 | 0 |
| C1 | trend | E3 | 28 | 138975 | -0.09095 | 92527 | -0.1165 | 4 | 0 | 0 |
| C2 | none | E1 | 28 | 144014 | -0.07012 | 90050 | -0.09716 | 1 | 0 | 0 |
| C2 | none | E3 | 28 | 120961 | -0.0795 | 74466 | -0.1116 | 5 | 0 | 0 |
| C2 | trend | E1 | 28 | 134793 | -0.07096 | 90922 | -0.1014 | 1 | 0 | 0 |
| C2 | trend | E3 | 28 | 130362 | -0.09062 | 85853 | -0.1169 | 5 | 0 | 0 |
| C3 | none | E1 | 28 | 134980 | -0.0673 | 85442 | -0.1036 | 0 | 0 | 0 |
| C3 | none | E3 | 28 | 124965 | -0.08374 | 78127 | -0.1201 | 2 | 0 | 0 |
| C3 | trend | E1 | 28 | 118480 | -0.075 | 79715 | -0.09785 | 2 | 0 | 0 |
| C3 | trend | E3 | 28 | 112977 | -0.09782 | 73223 | -0.1202 | 3 | 0 | 0 |
| C4 | none | E1 | 28 | 135218 | -0.06624 | 85619 | -0.1026 | 1 | 0 | 0 |
| C4 | none | E3 | 28 | 124578 | -0.08267 | 77784 | -0.1198 | 1 | 0 | 0 |
| C4 | trend | E1 | 28 | 117489 | -0.0743 | 78555 | -0.097 | 1 | 0 | 0 |
| C4 | trend | E3 | 28 | 112048 | -0.09631 | 72421 | -0.1186 | 3 | 0 | 0 |

### Survivors

No survivors.

### Part-A passers against the random benchmark

No definition passed part A, so no benchmark was needed.

### The ten highest part-A t-values among definitions with enough trades (for the record, not selected)

| variant_id | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | n_B | mean_r_B | t_weekly_B | pass_A | pass_B |
|---|---|---|---|---|---|---|---|---|---|
| C3-trend-E1-D1-long:commodity | 525 | 0.1592 | 2.437 | 0.6667 | 544 | -0.1979 | -3.068 | False | False |
| C4-trend-E1-D1-long:commodity | 516 | 0.1584 | 2.401 | 0.7778 | 543 | -0.197 | -3.083 | False | False |
| C2-trend-E3-D1-long:commodity | 425 | 0.3237 | 1.998 | 0.5556 | 474 | -0.3696 | -4.239 | False | False |
| C4-trend-E3-D1-long:commodity | 437 | 0.3258 | 1.978 | 0.4444 | 488 | -0.3651 | -4.445 | False | False |
| C3-trend-E3-D1-long:commodity | 438 | 0.3159 | 1.94 | 0.4444 | 488 | -0.3626 | -4.409 | False | False |
| C1-none-E3-D1-recent:share_au | 413 | 0.4397 | 1.926 | 0.5758 | 239 | -0.2675 | -2.129 | False | False |
| C4-none-E3-D1-recent:share_au | 466 | 0.31 | 1.85 | 0.6364 | 261 | -0.2589 | -2.262 | False | False |
| C2-trend-E1-D1-long:fx_major_minor | 4021 | 0.04962 | 1.836 | 0.6667 | 1977 | -0.09906 | -2.525 | False | False |
| C1-trend-E3-D1-long:commodity | 467 | 0.2655 | 1.835 | 0.5556 | 527 | -0.3587 | -4.159 | False | False |
| C2-none-E3-D1-recent:crypto | 105 | 1.146 | 1.828 | 1 | 63 | 0.04586 | 0.1182 | False | False |

## Reading table: mean R of all base signals by agree and by levels

Every base signal simulated alone (no one-position rule), exit E1, discovery data (parts A and B together). *signals* = all base signals with that value; *traded_alone* = those that filled. Zero cost = spread 0 and commission 0 (a separate simulation inside the same run). se = standard error of the mean over trades (trades overlap in time, so it is optimistic). Descriptive, not counted.

### H1 forex (fx_cross and fx_major_minor)

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 516 | 77 | 0.2358 | 0.168 | 0.3203 | 0.1736 |
| 1 | 1789574 | 165061 | -0.1161 | 0.003332 | -0.07058 | 0.003406 |
| 2 | 3715350 | 754500 | -0.09808 | 0.001615 | -0.03507 | 0.001639 |
| 3+ | 8749643 | 2920351 | -0.09819 | 0.0008114 | -0.02875 | 0.0008204 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 821602 | 716894 | -0.0928 | 0.001713 | -0.02016 | 0.00174 |
| 1 | 4523759 | 1335656 | -0.09601 | 0.001183 | -0.02953 | 0.001195 |
| 2 | 5891645 | 1096775 | -0.1017 | 0.001325 | -0.03623 | 0.001341 |
| 3+ | 3018077 | 690664 | -0.1066 | 0.001643 | -0.04096 | 0.00166 |

*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).

| agree_ex | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 659225 | 625809 | -0.08872 | 0.001799 | -0.01324 | 0.001816 |
| 1 | 866826 | 821038 | -0.09251 | 0.001523 | -0.01724 | 0.001533 |
| 2 | 648457 | 608506 | -0.09282 | 0.001876 | -0.01656 | 0.001907 |
| 3+ | 656319 | 593685 | -0.08779 | 0.001761 | -0.01815 | 0.001773 |

### all timeframes and cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 13380 | 1991 | 0.03252 | 0.03273 | 0.07669 | 0.03391 |
| 1 | 2696862 | 276550 | -0.1007 | 0.002607 | -0.06303 | 0.002671 |
| 2 | 5780100 | 1175857 | -0.08785 | 0.001308 | -0.0333 | 0.001329 |
| 3+ | 13751364 | 4566721 | -0.08617 | 0.000673 | -0.02655 | 0.0006813 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 1045928 | 893478 | -0.08533 | 0.00153 | -0.01844 | 0.001552 |
| 1 | 6920479 | 1934097 | -0.08616 | 0.0009975 | -0.02709 | 0.001008 |
| 2 | 9618484 | 1913554 | -0.08731 | 0.001039 | -0.03274 | 0.001054 |
| 3+ | 4656815 | 1279990 | -0.08956 | 0.001307 | -0.03593 | 0.001328 |

*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).

| agree_ex | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 1007387 | 963128 | -0.08136 | 0.001466 | -0.01448 | 0.00148 |
| 1 | 1349893 | 1284151 | -0.08232 | 0.001261 | -0.01667 | 0.00127 |
| 2 | 999225 | 939361 | -0.0856 | 0.001628 | -0.01982 | 0.001655 |
| 3+ | 986275 | 888683 | -0.07515 | 0.001491 | -0.01499 | 0.001501 |

### H1 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 730 | 105 | 0.009713 | 0.135 | 0.05331 | 0.1401 |
| 1 | 1870843 | 173774 | -0.1133 | 0.003252 | -0.06858 | 0.003332 |
| 2 | 3872107 | 787226 | -0.09613 | 0.001581 | -0.03345 | 0.001606 |
| 3+ | 9109683 | 3040565 | -0.09709 | 0.0007952 | -0.02797 | 0.0008046 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 858295 | 747490 | -0.09135 | 0.001675 | -0.01884 | 0.001702 |
| 1 | 4720551 | 1395409 | -0.09425 | 0.001158 | -0.02826 | 0.001172 |
| 2 | 6146517 | 1143268 | -0.1005 | 0.001298 | -0.03541 | 0.001315 |
| 3+ | 3128000 | 715503 | -0.106 | 0.001614 | -0.04077 | 0.001633 |

*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).

| agree_ex | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 686101 | 651061 | -0.08834 | 0.001763 | -0.01303 | 0.00178 |
| 1 | 902645 | 854538 | -0.09159 | 0.001494 | -0.01651 | 0.001505 |
| 2 | 674950 | 632873 | -0.09272 | 0.001836 | -0.0166 | 0.001867 |
| 3+ | 684523 | 618099 | -0.08705 | 0.001727 | -0.01788 | 0.001739 |

### H4 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 3075 | 420 | 0.21 | 0.07265 | 0.2485 | 0.07636 |
| 1 | 488131 | 58039 | -0.09971 | 0.00569 | -0.07791 | 0.005793 |
| 2 | 1255830 | 253822 | -0.07338 | 0.002919 | -0.03737 | 0.002966 |
| 3+ | 3313323 | 1092341 | -0.06676 | 0.001513 | -0.02643 | 0.001536 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 170892 | 139854 | -0.05364 | 0.003839 | -0.01583 | 0.003864 |
| 1 | 1457987 | 413414 | -0.06093 | 0.002237 | -0.02237 | 0.002257 |
| 2 | 2384576 | 498524 | -0.07672 | 0.002207 | -0.03752 | 0.002248 |
| 3+ | 1046904 | 352830 | -0.07457 | 0.002885 | -0.03564 | 0.002949 |

*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).

| agree_ex | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 217342 | 212320 | -0.06191 | 0.003252 | -0.01491 | 0.003287 |
| 1 | 311442 | 300716 | -0.06317 | 0.002847 | -0.01802 | 0.002877 |
| 2 | 231874 | 220452 | -0.07272 | 0.004092 | -0.02906 | 0.004169 |
| 3+ | 221927 | 200096 | -0.05367 | 0.003424 | -0.01317 | 0.003448 |

### D1 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 9575 | 1466 | -0.01671 | 0.03797 | 0.03073 | 0.03919 |
| 1 | 337888 | 44737 | -0.05288 | 0.006758 | -0.02145 | 0.006974 |
| 2 | 652163 | 134809 | -0.06681 | 0.003841 | -0.02468 | 0.003908 |
| 3+ | 1328358 | 433815 | -0.05852 | 0.002146 | -0.01691 | 0.002166 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 16741 | 6134 | -0.07399 | 0.01801 | -0.02903 | 0.01814 |
| 1 | 741941 | 125274 | -0.0793 | 0.004017 | -0.0296 | 0.004035 |
| 2 | 1087391 | 271762 | -0.0512 | 0.002696 | -0.01257 | 0.00274 |
| 3+ | 481911 | 211657 | -0.05896 | 0.003086 | -0.02003 | 0.00313 |

*Diagnostic, not a definition:* agree counted without the stop-order families I9, I10 and I13 (they signal on almost every bar).

| agree_ex | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 103944 | 99747 | -0.07716 | 0.004472 | -0.02301 | 0.004512 |
| 1 | 135806 | 128897 | -0.06556 | 0.003939 | -0.01461 | 0.003946 |
| 2 | 92401 | 86036 | -0.06625 | 0.004854 | -0.0198 | 0.004898 |
| 3+ | 79825 | 70488 | -0.03179 | 0.005435 | 0.005075 | 0.005466 |

## Why part of the base signals never trade (all timeframes and cells)

Status counts of the base signals in the rule definitions, summed over instruments (C1, filter none, exit E1; blocked = another position or pending order was open). Per setup:

| setup | n_taken | n_blocked_one_position | n_no_entry_bar | n_entry_hour_fails_spread_test | n_stop_beyond_4A | n_limit_not_filled | n_incomplete_at_data_end | n_cancelled_other_side_of_pair | share_taken |
|---|---|---|---|---|---|---|---|---|---|
| I1 | 21126 | 863194 | 52 | 444 | 2139 | 0 | 74 | 0 | 0.02382 |
| I10 | 0 | 7118406 | 315 | 0 | 0 | 0 | 0 | 0 | 0 |
| I11 | 0 | 61145 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I12 | 0 | 61711 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I13 | 0 | 935881 | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| I14 | 0 | 10890 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I15 | 0 | 28934 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I16 | 0 | 38559 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 | 570 | 26358 | 1 | 14 | 29 | 0 | 4 | 0 | 0.02113 |
| I3 | 12869 | 346855 | 19 | 421 | 24 | 0 | 38 | 0 | 0.03572 |
| I4 | 5090 | 206870 | 9 | 191 | 242 | 0 | 32 | 0 | 0.02396 |
| I5 | 1911 | 99382 | 5 | 91 | 571 | 0 | 14 | 0 | 0.01874 |
| I6 | 1285 | 83254 | 2 | 40 | 41 | 0 | 4 | 0 | 0.01518 |
| I7 | 7518 | 253268 | 8 | 134 | 111 | 0 | 18 | 0 | 0.0288 |
| I8 | 1424 | 70580 | 2 | 37 | 58 | 0 | 5 | 0 | 0.01975 |
| I9 | 18556 | 6997133 | 315 | 0 | 0 | 106804 | 92 | 15782 | 0.002599 |
| S1 | 4499 | 52037 | 4 | 47 | 189 | 0 | 15 | 0 | 0.07922 |
| S10 | 132 | 969 | 0 | 9 | 0 | 0 | 1 | 0 | 0.1188 |
| S11 | 27106 | 787779 | 29 | 562 | 75 | 0 | 50 | 0 | 0.03323 |
| S12 | 1583 | 52479 | 3 | 30 | 31 | 0 | 2 | 0 | 0.02925 |
| S13 | 656 | 16754 | 5 | 11 | 21 | 0 | 2 | 0 | 0.0376 |
| S2 | 21603 | 177769 | 3 | 0 | 59 | 6417 | 34 | 0 | 0.1049 |
| S3 | 32196 | 112431 | 4 | 0 | 47 | 13311 | 52 | 0 | 0.2037 |
| S4 | 29021 | 153456 | 8 | 300 | 475 | 0 | 42 | 0 | 0.1583 |
| S5 | 12962 | 202219 | 36 | 79 | 353 | 0 | 32 | 0 | 0.0601 |
| S6 | 1014 | 57478 | 0 | 0 | 40 | 221 | 4 | 0 | 0.01726 |
| S7 | 30560 | 320281 | 2 | 808 | 13 | 0 | 1 | 0 | 0.0869 |
| S8 | 372 | 9659 | 0 | 1 | 0 | 0 | 0 | 0 | 0.03708 |
| S9 | 182 | 1840 | 0 | 0 | 21 | 0 | 0 | 0 | 0.08908 |

## H2: results

### Counts

| part | tested | passed_last_third_A | survivors | expected_passed_last_third_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| H2 | 84 | 0 | 0 | 1.932 | 0.04444 | 0 |

### Fit, thresholds and part B (one model per timeframe)

| tf | n_cells | n_fit_rows | n_last_third_rows | n_B_rows | cut_epoch | cut_date | thr_K1 | thr_K2 | thr_K3 | b_reads | model_frozen_before_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 3 | 1672339 | 836141 | 1493190 | 1259841600 | 2009-12-03 | 0.009571 | -0.03806 | 0 | 1 | True |
| H4 | 10 | 577852 | 288880 | 537890 | 1330041600 | 2012-02-24 | 0.07286 | 0.01397 | 0 | 1 | True |
| D1 | 15 | 253753 | 126846 | 234228 | 1385683200 | 2013-11-29 | 0.03066 | -0.02388 | 0 | 1 | True |

### Rank correlation between prediction and R

| tf | rank_corr_last_third_A | rank_corr_B | n_last_third_A | n_B |
|---|---|---|---|---|
| H1 | 0.04392 | 0.1112 | 836141 | 1493190 |
| H4 | 0.001828 | 0.06572 | 288880 | 537890 |
| D1 | 0.1462 | 0.05583 | 126846 | 234228 |

### Mean R by prediction decile (decile 10 = highest prediction)

Part B (scored once with the frozen model):

| tf | sample | decile | n | mean_pred | mean_r |
|---|---|---|---|---|---|
| H1 | B | 1 | 149319 | -0.3559 | -0.2611 |
| H1 | B | 2 | 149319 | -0.2027 | -0.1502 |
| H1 | B | 3 | 149319 | -0.157 | -0.1288 |
| H1 | B | 4 | 149319 | -0.1262 | -0.1169 |
| H1 | B | 5 | 149319 | -0.1017 | -0.103 |
| H1 | B | 6 | 149319 | -0.08002 | -0.0988 |
| H1 | B | 7 | 149319 | -0.05904 | -0.0838 |
| H1 | B | 8 | 149319 | -0.03644 | -0.07082 |
| H1 | B | 9 | 149319 | -0.007801 | -0.04719 |
| H1 | B | 10 | 149319 | 0.04939 | -0.0184 |
| H4 | B | 1 | 53789 | -0.2403 | -0.186 |
| H4 | B | 2 | 53789 | -0.1467 | -0.1289 |
| H4 | B | 3 | 53789 | -0.1105 | -0.09862 |
| H4 | B | 4 | 53789 | -0.08399 | -0.1066 |
| H4 | B | 5 | 53789 | -0.06177 | -0.07726 |
| H4 | B | 6 | 53789 | -0.04136 | -0.06715 |
| H4 | B | 7 | 53789 | -0.02133 | -0.04592 |
| H4 | B | 8 | 53789 | 0.0002328 | -0.03699 |
| H4 | B | 9 | 53789 | 0.02662 | -0.03469 |
| H4 | B | 10 | 53789 | 0.09114 | -0.02288 |
| D1 | B | 1 | 23422 | -0.297 | -0.1397 |
| D1 | B | 2 | 23424 | -0.1672 | -0.1285 |
| D1 | B | 3 | 23423 | -0.1227 | -0.1252 |
| D1 | B | 4 | 23422 | -0.0914 | -0.1157 |
| D1 | B | 5 | 23423 | -0.06461 | -0.08849 |
| D1 | B | 6 | 23423 | -0.03916 | -0.08001 |
| D1 | B | 7 | 23422 | -0.013 | -0.0853 |
| D1 | B | 8 | 23423 | 0.01687 | -0.04902 |
| D1 | B | 9 | 23423 | 0.05639 | -0.04541 |
| D1 | B | 10 | 23423 | 0.1692 | -0.03458 |

Last third of part A (where the thresholds were taken):

| tf | sample | decile | n | mean_pred | mean_r |
|---|---|---|---|---|---|
| H1 | last third of A | 1 | 83614 | -0.3824 | -0.2273 |
| H1 | last third of A | 2 | 83614 | -0.2108 | -0.1573 |
| H1 | last third of A | 3 | 83614 | -0.1617 | -0.113 |
| H1 | last third of A | 4 | 83614 | -0.1297 | -0.09682 |
| H1 | last third of A | 5 | 83614 | -0.1044 | -0.07719 |
| H1 | last third of A | 6 | 83615 | -0.08208 | -0.07063 |
| H1 | last third of A | 7 | 83613 | -0.06059 | -0.0564 |
| H1 | last third of A | 8 | 83614 | -0.03784 | -0.05707 |
| H1 | last third of A | 9 | 83614 | -0.00921 | -0.03105 |
| H1 | last third of A | 10 | 83615 | 0.04923 | 0.002316 |
| H4 | last third of A | 1 | 28888 | -0.2555 | -0.1059 |
| H4 | last third of A | 2 | 28888 | -0.159 | -0.1076 |
| H4 | last third of A | 3 | 28888 | -0.1184 | -0.0942 |
| H4 | last third of A | 4 | 28888 | -0.08823 | -0.08699 |
| H4 | last third of A | 5 | 28888 | -0.0622 | -0.05929 |
| H4 | last third of A | 6 | 28888 | -0.03759 | -0.09235 |
| H4 | last third of A | 7 | 28888 | -0.01282 | -0.09614 |
| H4 | last third of A | 8 | 28888 | 0.0142 | -0.06406 |
| H4 | last third of A | 9 | 28888 | 0.04896 | -0.06432 |
| H4 | last third of A | 10 | 28888 | 0.1365 | -0.08068 |
| D1 | last third of A | 1 | 12685 | -0.2958 | -0.2121 |
| D1 | last third of A | 2 | 12684 | -0.1795 | -0.2433 |
| D1 | last third of A | 3 | 12684 | -0.1415 | -0.2587 |
| D1 | last third of A | 4 | 12685 | -0.1137 | -0.1518 |
| D1 | last third of A | 5 | 12685 | -0.08964 | -0.05119 |
| D1 | last third of A | 6 | 12685 | -0.06799 | 0.001398 |
| D1 | last third of A | 7 | 12684 | -0.04682 | 0.04196 |
| D1 | last third of A | 8 | 12684 | -0.02359 | 0.06806 |
| D1 | last third of A | 9 | 12685 | 0.007668 | 0.1136 |
| D1 | last third of A | 10 | 12685 | 0.1042 | 0.09947 |

### Importance by permutation on the last third of part A (rise in mean squared error when the feature is shuffled)

| tf | feature | importance_mse_increase | std |
|---|---|---|---|
| D1 | side | 0.01925 | 0.0003858 |
| D1 | pos480 | 0.005968 | 0.0004306 |
| D1 | ret24_A | 0.005635 | 0.0002646 |
| D1 | dist_ema200_A | 0.004108 | 0.000179 |
| D1 | rsi14 | 0.003617 | 0.0002812 |
| D1 | vol_ratio20 | 0.002135 | 0.0004354 |
| D1 | with_trend | 0.001056 | 1.897e-05 |
| D1 | spread_over_stop | 0.001017 | 5.757e-05 |
| D1 | stop_A | 0.00087 | 2.865e-05 |
| D1 | setup | 0.0004925 | 5.112e-05 |
| D1 | asset_class | 0.0004 | 0.0004697 |
| D1 | range_A | 0.000378 | 0.0001796 |
| D1 | round_dist_A | 0.000197 | 0.000191 |
| D1 | levels | 0.0001754 | 4.952e-05 |
| D1 | hour | 0 | 0 |
| D1 | weekday | -7.567e-05 | 0.0001047 |
| D1 | agree | -0.0002226 | 0.000162 |
| D1 | A_pct250 | -0.0014 | 0.0001974 |
| H1 | setup | 0.01076 | 0.0001617 |
| H1 | spread_over_stop | 0.008494 | 0.0001383 |
| H1 | rsi14 | 0.008047 | 0.0001241 |
| H1 | side | 0.003881 | 4.792e-05 |
| H1 | hour | 0.003618 | 3.933e-05 |
| H1 | weekday | 0.001814 | 0.0001326 |
| H1 | dist_ema200_A | 0.001639 | 0.0001055 |
| H1 | ret24_A | 0.001358 | 1.435e-05 |
| H1 | stop_A | 0.0009783 | 4.075e-05 |
| H1 | vol_ratio20 | 0.0007398 | 5.519e-05 |
| H1 | A_pct250 | 0.0003574 | 3.971e-05 |
| H1 | asset_class | 0.0003567 | 3.049e-05 |
| H1 | range_A | 2.739e-05 | 1.087e-05 |
| H1 | levels | 2.585e-05 | 4.694e-06 |
| H1 | with_trend | -3.863e-05 | 8.613e-06 |
| H1 | agree | -5.758e-05 | 1.909e-05 |
| H1 | round_dist_A | -0.0002234 | 2.975e-05 |
| H1 | pos480 | -0.0004761 | 5.8e-05 |
| H4 | pos480 | 0.02196 | 0.0002367 |
| H4 | rsi14 | 0.009006 | 0.0001221 |
| H4 | setup | 0.007341 | 0.0004219 |
| H4 | dist_ema200_A | 0.003541 | 0.0002145 |
| H4 | side | 0.003139 | 5.809e-05 |
| H4 | stop_A | 0.0009193 | 0.0001145 |
| H4 | spread_over_stop | 0.0007864 | 0.0001127 |
| H4 | weekday | 0.0006513 | 0.0001441 |
| H4 | vol_ratio20 | 0.0003248 | 0.0001021 |
| H4 | A_pct250 | 0.0002225 | 7.623e-05 |
| H4 | levels | 8.752e-05 | 7.187e-05 |
| H4 | hour | 2.582e-05 | 5.555e-05 |
| H4 | with_trend | -2.149e-05 | 7.462e-05 |
| H4 | range_A | -0.0001013 | 3.354e-05 |
| H4 | round_dist_A | -0.0001063 | 7.25e-05 |
| H4 | agree | -0.0001638 | 2.01e-05 |
| H4 | asset_class | -0.0003171 | 0.0001746 |
| H4 | ret24_A | -0.001187 | 4.59e-05 |

### Pooled results of the three rules (trade-weighted over cells; net of costs)

| tf | rule | cells | n_last_third_A | mean_R_last_third_A | n_B | mean_R_B | passed_last_third_A | passed_B | survivors |
|---|---|---|---|---|---|---|---|---|---|
| D1 | K1 | 15 | 2249 | 0.09204 | 6794 | -0.03625 | 0 | 0 | 0 |
| D1 | K2 | 15 | 4082 | 0.06872 | 8924 | -0.01229 | 0 | 0 | 0 |
| D1 | K3 | 15 | 3254 | 0.06441 | 8168 | -0.03138 | 0 | 0 | 0 |
| H1 | K1 | 3 | 18038 | -0.005724 | 32587 | -0.04822 | 0 | 0 | 0 |
| H1 | K2 | 3 | 24971 | -0.02868 | 44939 | -0.07241 | 0 | 0 | 0 |
| H1 | K3 | 3 | 19677 | -0.01463 | 35472 | -0.04956 | 0 | 0 | 0 |
| H4 | K1 | 10 | 6062 | -0.07316 | 7727 | -0.002822 | 0 | 0 | 0 |
| H4 | K2 | 10 | 8992 | -0.0787 | 15176 | -0.03505 | 0 | 0 | 0 |
| H4 | K3 | 10 | 9371 | -0.06836 | 16135 | -0.0262 | 0 | 0 | 0 |

### H2 survivors

No survivors.

### Definitions that passed the last third of part A

None.

## Skipped and dropped units

29 entries (24-hour share copies excluded by D-034, instruments without a qualifying year, cells dropped). Full list: `tables/skipped_units.csv`.

| tf | error | size |
|---|---|---|
| D1 | excluded (D-034): 24-hour copy of ADBE.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of BABA.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of BIDU.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of GME.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of GOOG.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of INTC.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of JNJ.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of KO.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of MSFT.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of PYPL.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of UBER.US in the same cell | 1 |
| D1 | excluded (D-034): 24-hour copy of UNH.US in the same cell | 1 |
| H1 | NoHistory: no qualifying year for US500 on H1 | 1 |
| H4 | NoHistory: no qualifying year for BTCAUD on H4 | 1 |
| H4 | NoHistory: no qualifying year for BTCEUR on H4 | 1 |
| H4 | NoHistory: no qualifying year for Copper on H4 | 1 |
| H4 | NoHistory: no qualifying year for ETCUSD on H4 | 1 |
| H4 | NoHistory: no qualifying year for ETHAUD on H4 | 1 |
| H4 | NoHistory: no qualifying year for ETHEUR on H4 | 1 |
| H4 | NoHistory: no qualifying year for ETHGBP on H4 | 1 |
| H4 | NoHistory: no qualifying year for Soybeans on H4 | 1 |
| H4 | NoHistory: no qualifying year for US500 on H4 | 1 |
| H4 | NoHistory: no qualifying year for Wheat on H4 | 1 |
| H4 | cell dropped (D-034): 1 instruments left, minimum 5 | 1 |
| H4 | cell dropped (D-034): 3 instruments left, minimum 5 | 1 |
| H4 | cell dropped (D-034): 4 instruments left, minimum 5 | 1 |
| H4 | excluded (D-034): 24-hour copy of BABA.US in the same cell | 1 |
| H4 | excluded (D-034): 24-hour copy of BIDU.US in the same cell | 1 |
| H4 | excluded (D-034): 24-hour copy of GME.US in the same cell | 1 |

## Figures

`figures/reading_agree_levels.png`, `figures/h2_deciles_B.png` (footer: run ID, data hash, date range, cost model).

## Numbered decisions (the programme text left these open; most literal reading taken, nothing tuned after results)

1. **Setup numbers.** S1-S13 are 1-13 and I1-I16 are 14-29. At the same signal bar the lower number is served first; within one setup long before short.
2. **One-position rule.** One merged signal table per instrument, run through the stage-3f kernel unchanged, so the rule is exactly that of sections 3c and 3f: a pending order
   (limit or stop) holds the slot until it fills or expires. A signal that finds the slot taken is blocked, never queued.
3. **Consequence of 1 and 2 (stated, not changed).** I9 and I10 place an order pair on almost every bar. The I9 pair comes before I10-I16 at the same bar, so in every
   merged definition I10-I16 are blocked at all of their signal bars (table "Why part of the base signals never trade"). I1-I8 and S1-S13 come before I9 and are not affected by it
   at their own bar. So in H1 and in the K rules the setups that can actually trade are S1-S13, I1-I9. The H2 sample (every signal alone) contains all 29 setups.
4. **agree** counts every base signal row, including the standing orders of I9, I10 and I13, as a signal of its family. Window: the signal bar and the 3 bars before it; the own
   setup never counts; a setup not defined in the cell (S7, S8, S10 rules of 3c) cannot count. Consequence: I9 and I10 signal on almost every bar and on both sides, so agree is 2 or more for
   nearly every signal and C1 hardly restricts anything (see the reading table, agree 0 and 1 have very few signals). The extra table "agree_ex" (I9, I10, I13 left out of the count)
   is a labelled diagnostic: not a definition, not in N, nothing was traded on it.
5. **Entry price for levels and features.** Limit and stop entries use their order price. Market entries fill at the next open, which is not known at the signal bar; the **close of the
   signal bar** is used instead.
6. **Level values.** Read at bar i_sig + 1 from the census functions of section 3d (value at bar j uses closed bars up to j-1, so only bars up to the signal bar). A class counts once however
   many of its levels qualify. Classes 1-7 contain every level type of that family in the census: family 3 includes today's open, previous close of day and week (not only highs and lows), family 2 includes
   the day VWAP +- 2 SD, family 4 both neighbouring round numbers, family 6 both multi-touch versions. Family 8 and the shifted lines do not count. Protective side: long = level in
   [entry - 0.25 A, entry], short = level in [entry, entry + 0.25 A], limits inclusive, A = A of the signal bar.
7. **Reading table.** Every base signal simulated alone (the H2 sample), exit E1; discovery data, parts A and B together; zero cost = spread 0 and commission 0 in a second simulation of the same
   run (no separate logged run). "H1 forex" = H1 cells fx_cross and fx_major_minor. Signals that do not fill (limit and stop orders, spread test, skip) are in *signals* but not in *traded_alone*.
8. **H2 sample and parts.** A base signal is in the sample when it fills when run alone with E1; target = its net R. Part A / B by ENTRY time against the cell boundary (as every trade statistic).
   The two-thirds cut is the two-thirds quantile of the signal dates of all part-A rows of the timeframe (cells pooled), so one cut date per timeframe. Fit rows = signal date <= cut. A fit trade
   can still be open (up to 64 bars) after the cut and a part-A trade after the boundary (no purge, as in 3c); not changed.
9. **Thresholds** are percentiles (linear interpolation) of the predictions of the sample rows of the last third of part A, pooled over the cells of the timeframe (not per cell); K3 is the
   absolute value 0.
10. **Features.** with the trend = the `trend_ok` flag of the signal (the stage-3 trend filter); hour and weekday of the signal bar's open (server time); A percentile = share of the last 250
    values of A (this bar included) that are <= A, missing before 250 bars; stop distance = the simulator's distance in A after the 0.5 A floor (fixed 2 A for I9 and I10);
    spread ratio = median spread of the entry hour (the hour of bar i_sig + 1, a fixed hour-of-week table) over the stop distance in price; position of the close in the
    480-bar high-low range signed as side x (position - 0.5); volume ratio = signal-bar volume over the mean of the 20 bars ending at it; distance to the nearest round number = distance of the
    entry price to the nearest multiple of the census round step; asset class = the cell's instrument group; setup number and asset class are categorical, missing values are passed as missing.
    Prefix invariance of the whole feature builder (including agree and levels) is tested.
11. **Model settings** exactly as written; `early_stopping=False` (scikit-learn would otherwise stop early above 10,000 rows, which would change the 200 trees). Other settings are the library defaults
    (squared error, 255 bins, at most 31 leaves). Threads limited to 2.
12. **Part B isolation in the code flow.** Part B rows can be read only through a guard that is switched on after the model is fitted and the thresholds are taken (assertion), the fit refuses any
    row whose entry time is not before its cell's boundary, and the guard counts the reads (one per timeframe, table h2_flow). All signals (A and B) are scored in one pass after the freeze; the
    part-B figures read those stored predictions. The K rules are simulated afterwards from the stored predictions over the whole history (one-position rule, E1).
13. **Judging H2.** Last third of A = trades with entry before the boundary and signal date after the cut; part B = entry at or after the boundary. Last third: mean R > 0, weekly t >= 2, at least 100 trades
    (40 on D1); no share-of-instruments condition there (the text asks for it for part B only). Part B: mean R > 0, t >= 2, at least 60 trades (30 D1), at least 60% of instruments positive (function of 3c).
14. **Chance counts.** H1 as in 3c (0.00135 for part A, then 0.023). H2: 0.023 for the last-third test (t >= 2) and 0.023 again for part B.
15. **Importance and deciles.** Permutation importance on all rows of the last third of A, 3 repeats, loss = mean squared error, seed 20261212. Deciles are deciles of the prediction of the sample shown
    (part B's own deciles; last third of A's own deciles). Rank correlation = Spearman over the rows of the sample.
16. **Registry.** `reports/registry_stage3h.csv.gz` has one row per definition x cell (448 H1 + 84 H2). One summary row `COMBOS-S3H:P3-0040` with n_trades = 532 (the definition count) was appended to
    `reports/registry.csv` in one write at the end of the run; the file's header was read right before and nothing else was touched.
17. **Random benchmark.** Runs only for part-A passers; none passed, so none ran (the code path is the stage-3f one and was exercised only in tests of that stage).

## Uncertain or worth the owner's attention

* **Item 3 above.** The stage-3c rule makes a standing I9 order occupy the slot at its own bar; taken literally this removes I10-I16 from every merged definition. If the owner meant the standing orders
  not to compete with the other setups, that is a different definition and would be a new logged variant.
* **Item 4 above.** agree is close to constant under the literal count; C1 and C2 therefore behave almost like "filter none" (C2 needs one more agreeing setup).
* The reading table pools very unequal groups (I9 and I10 generate most signals), so it describes the base-signal population, not one strategy.
* Memory: the machine reported an out-of-memory kill of some process while the run was going; the run finished, every one of the 740 instruments produced its trade file and no error row is logged.
  The 8 instruments without a prediction file are those of the 3 cells dropped by D-034 (fewer than 5 instruments).
* `research/tests/test_p3_structures.py` (another module, written in parallel) has one failing look-ahead test at the time of the last full test run; nothing in stage 3h touches it.

## H1b and H2b (programme v1.11): agreement and context model without the standing orders

Run `P3-0043` (tables `tables/b_*`, footer: run P3-0043 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03). Base = S1-S13, I1-I8, I11, I12, I14-I16; I9, I10 and I13 are removed from the base signals and from the agree count. Everything else is as in H1 and H2 above. Rules C1b, C2b, C3b (C3 on the reduced base), C4b x filter none / trend x exit E1 / E3 = 16 per cell; K1b-K3b = 3 per cell. Both parts count toward N (448 + 84).

### Counts

* **H1b: 448 tested, 0 passed part A, 0 survivors** (chance: 0.60 passers in A, 0.0139 survivors).
* **H2b: 84 tested, 2 passed the last third of part A, 0 survivors** (chance: 1.93 and 0.0444).

| scope | tested | passed_A | survivors | expected_passed_A_by_chance | expected_survivors_by_chance | defs_with_no_trade |
|---|---|---|---|---|---|---|
| all | 448 | 0 | 0 | 0.6048 | 0.01391 | 0 |
| tf=D1 | 240 | 0 | 0 | 0.324 | 0.007452 | 0 |
| tf=H1 | 48 | 0 | 0 | 0.0648 | 0.00149 | 0 |
| tf=H4 | 160 | 0 | 0 | 0.216 | 0.004968 | 0 |
| setup=C1b | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C2b | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C3b | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |
| setup=C4b | 112 | 0 | 0 | 0.1512 | 0.003478 | 0 |

### Pooled mean R of the 16 H1b definitions (trade-weighted over cells; net of costs)

| rule | filter | exit | cells | n_A | mean_R_A | n_B | mean_R_B | cells_pos_A_and_B | passed_A | survivors |
|---|---|---|---|---|---|---|---|---|---|---|
| C1b | none | E1 | 28 | 128480 | -0.07622 | 80780 | -0.1055 | 1 | 0 | 0 |
| C1b | none | E3 | 28 | 109284 | -0.08709 | 67753 | -0.1163 | 3 | 0 | 0 |
| C1b | trend | E1 | 28 | 93549 | -0.07491 | 62504 | -0.1044 | 2 | 0 | 0 |
| C1b | trend | E3 | 28 | 93013 | -0.09544 | 60542 | -0.1282 | 4 | 0 | 0 |
| C2b | none | E1 | 28 | 90268 | -0.07791 | 56925 | -0.09724 | 1 | 0 | 0 |
| C2b | none | E3 | 28 | 82230 | -0.09223 | 51114 | -0.09839 | 2 | 0 | 0 |
| C2b | trend | E1 | 28 | 54652 | -0.07769 | 35563 | -0.1206 | 2 | 0 | 0 |
| C2b | trend | E3 | 28 | 54871 | -0.1013 | 35162 | -0.1337 | 2 | 0 | 0 |
| C3b | none | E1 | 28 | 138251 | -0.07042 | 86633 | -0.09518 | 2 | 0 | 0 |
| C3b | none | E3 | 28 | 122974 | -0.08179 | 76208 | -0.1197 | 3 | 0 | 0 |
| C3b | trend | E1 | 28 | 111608 | -0.06545 | 72836 | -0.08702 | 1 | 0 | 0 |
| C3b | trend | E3 | 28 | 108231 | -0.0864 | 69183 | -0.1076 | 3 | 0 | 0 |
| C4b | none | E1 | 28 | 100264 | -0.07159 | 61463 | -0.08929 | 1 | 0 | 0 |
| C4b | none | E3 | 28 | 93752 | -0.0806 | 57393 | -0.1077 | 3 | 0 | 0 |
| C4b | trend | E1 | 28 | 65128 | -0.07404 | 41287 | -0.09681 | 1 | 0 | 0 |
| C4b | trend | E3 | 28 | 66502 | -0.09698 | 41159 | -0.122 | 1 | 0 | 0 |

### H1b survivors

No survivors.

No H1b definition passed part A, so the random benchmark did not run.

### The ten highest part-A t-values among H1b definitions with enough trades (for the record, not selected)

| variant_id | n_A | mean_r_A | t_weekly_A | share_inst_pos_A | n_B | mean_r_B | t_weekly_B | pass_A | pass_B |
|---|---|---|---|---|---|---|---|---|---|
| C1b-trend-E1-D1-long:commodity | 312 | 0.2045 | 2.361 | 0.6667 | 328 | -0.1638 | -2.123 | False | False |
| C4b-trend-E1-D1-long:commodity | 296 | 0.2052 | 2.275 | 0.6667 | 295 | -0.1925 | -2.521 | False | False |
| C1b-trend-E3-D1-long:commodity | 269 | 0.4296 | 2.115 | 0.4444 | 299 | -0.3395 | -2.843 | False | False |
| C3b-trend-E3-D1-long:commodity | 431 | 0.3249 | 1.966 | 0.4444 | 483 | -0.3482 | -4.267 | False | False |
| C4b-trend-E3-D1-long:commodity | 255 | 0.3879 | 1.905 | 0.4444 | 265 | -0.3275 | -2.618 | False | False |
| C3b-trend-E1-D1-long:commodity | 494 | 0.133 | 1.902 | 0.5556 | 559 | -0.169 | -2.693 | False | False |
| C3b-none-E3-D1-recent:crypto | 117 | 0.9421 | 1.892 | 0.75 | 85 | 0.1588 | 0.2003 | False | False |
| C1b-none-E3-D1-recent:crypto | 101 | 1.184 | 1.816 | 1 | 57 | 0.01896 | 0.05465 | False | False |
| C2b-trend-E3-D1-long:commodity | 155 | 0.5215 | 1.745 | 0.3333 | 142 | -0.3888 | -2.77 | False | False |
| C2b-none-E3-D1-recent:crypto | 62 | 1.415 | 1.668 | 1 | 33 | 0.3053 | 0.6604 | False | False |

### Reading table on the reduced base: mean R of all base signals by agree and by levels

Every reduced-base signal simulated alone, exit E1, parts A and B together; zero cost = spread 0 and commission 0 (second simulation in the same run). Descriptive, not counted.

#### H1 forex (fx_cross and fx_major_minor)

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 659225 | 625809 | -0.08872 | 0.001799 | -0.01324 | 0.001816 |
| 1 | 866826 | 821038 | -0.09251 | 0.001523 | -0.01724 | 0.001533 |
| 2 | 648457 | 608506 | -0.09282 | 0.001876 | -0.01656 | 0.001907 |
| 3+ | 656319 | 593685 | -0.08779 | 0.001761 | -0.01815 | 0.001773 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 703096 | 669690 | -0.08711 | 0.00178 | -0.01409 | 0.001809 |
| 1 | 972944 | 908686 | -0.08606 | 0.001443 | -0.01278 | 0.001453 |
| 2 | 733402 | 677741 | -0.09071 | 0.001713 | -0.01577 | 0.001728 |
| 3+ | 421385 | 392921 | -0.107 | 0.00219 | -0.02942 | 0.002202 |

#### all timeframes and cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 1007387 | 963128 | -0.08136 | 0.001466 | -0.01448 | 0.00148 |
| 1 | 1349893 | 1284151 | -0.08232 | 0.001261 | -0.01667 | 0.00127 |
| 2 | 999225 | 939361 | -0.0856 | 0.001628 | -0.01982 | 0.001655 |
| 3+ | 986275 | 888683 | -0.07515 | 0.001491 | -0.01499 | 0.001501 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 876943 | 829021 | -0.08034 | 0.001595 | -0.01289 | 0.001618 |
| 1 | 1428602 | 1335397 | -0.07943 | 0.00121 | -0.01415 | 0.001218 |
| 2 | 1224435 | 1142734 | -0.08011 | 0.001385 | -0.0161 | 0.0014 |
| 3+ | 812800 | 768171 | -0.08728 | 0.001767 | -0.02514 | 0.001788 |

#### H1 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 686101 | 651061 | -0.08834 | 0.001763 | -0.01303 | 0.00178 |
| 1 | 902645 | 854538 | -0.09159 | 0.001494 | -0.01651 | 0.001505 |
| 2 | 674950 | 632873 | -0.09272 | 0.001836 | -0.0166 | 0.001867 |
| 3+ | 684523 | 618099 | -0.08705 | 0.001727 | -0.01788 | 0.001739 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 734421 | 698203 | -0.08589 | 0.001741 | -0.013 | 0.001769 |
| 1 | 1015384 | 947678 | -0.08575 | 0.001414 | -0.0128 | 0.001425 |
| 2 | 762856 | 704749 | -0.09044 | 0.001679 | -0.01577 | 0.001694 |
| 3+ | 435558 | 405941 | -0.1067 | 0.002155 | -0.02915 | 0.002168 |

#### H4 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 217342 | 212320 | -0.06191 | 0.003252 | -0.01491 | 0.003287 |
| 1 | 311442 | 300716 | -0.06317 | 0.002847 | -0.01802 | 0.002877 |
| 2 | 231874 | 220452 | -0.07272 | 0.004092 | -0.02906 | 0.004169 |
| 3+ | 221927 | 200096 | -0.05367 | 0.003424 | -0.01317 | 0.003448 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 138594 | 128273 | -0.05027 | 0.004021 | -0.0122 | 0.004047 |
| 1 | 301563 | 284860 | -0.05826 | 0.002737 | -0.01443 | 0.002753 |
| 2 | 306933 | 293093 | -0.06585 | 0.003092 | -0.01941 | 0.003135 |
| 3+ | 235495 | 227358 | -0.07288 | 0.003928 | -0.02755 | 0.004001 |

#### D1 all cells

| agree | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 103944 | 99747 | -0.07716 | 0.004472 | -0.02301 | 0.004512 |
| 1 | 135806 | 128897 | -0.06556 | 0.003939 | -0.01461 | 0.003946 |
| 2 | 92401 | 86036 | -0.06625 | 0.004854 | -0.0198 | 0.004898 |
| 3+ | 79825 | 70488 | -0.03179 | 0.005435 | 0.005075 | 0.005466 |

| levels | signals | traded_alone | mean_R_net | se_net | mean_R_zero_cost | se_zero |
|---|---|---|---|---|---|---|
| 0 | 3928 | 2545 | -0.07314 | 0.02836 | -0.01674 | 0.02847 |
| 1 | 111655 | 102859 | -0.07986 | 0.004442 | -0.02584 | 0.004448 |
| 2 | 154646 | 144892 | -0.05874 | 0.003683 | -0.01106 | 0.003712 |
| 3+ | 141747 | 134872 | -0.05321 | 0.003918 | -0.009035 | 0.003949 |

### Status counts by setup (reduced base, C1b, filter none, exit E1; all timeframes and cells)

| setup | n_taken | n_blocked_one_position | n_no_entry_bar | n_entry_hour_fails_spread_test | n_stop_beyond_4A | n_limit_not_filled | n_incomplete_at_data_end | share_taken |
|---|---|---|---|---|---|---|---|---|
| I1 | 29469 | 359009 | 17 | 597 | 1702 | 0 | 92 | 0.07539 |
| I11 | 1328 | 38153 | 0 | 84 | 99 | 0 | 7 | 0.03348 |
| I12 | 1945 | 36011 | 1 | 120 | 346 | 0 | 2 | 0.05062 |
| I14 | 122 | 6882 | 0 | 9 | 129 | 0 | 5 | 0.01707 |
| I15 | 531 | 16325 | 0 | 13 | 184 | 0 | 8 | 0.03112 |
| I16 | 222 | 6611 | 0 | 3 | 1 | 0 | 1 | 0.03247 |
| I2 | 1598 | 21329 | 1 | 46 | 58 | 0 | 7 | 0.06936 |
| I3 | 5346 | 87621 | 4 | 239 | 28 | 0 | 17 | 0.05733 |
| I4 | 4885 | 91312 | 8 | 198 | 327 | 0 | 21 | 0.05049 |
| I5 | 2122 | 55746 | 2 | 74 | 1162 | 0 | 14 | 0.03589 |
| I6 | 2311 | 58563 | 1 | 127 | 112 | 0 | 5 | 0.03781 |
| I7 | 11028 | 140017 | 2 | 499 | 170 | 0 | 19 | 0.07268 |
| I8 | 1184 | 41528 | 0 | 21 | 113 | 0 | 1 | 0.02763 |
| S1 | 6038 | 30067 | 3 | 60 | 194 | 0 | 16 | 0.166 |
| S10 | 120 | 301 | 0 | 9 | 0 | 0 | 0 | 0.2791 |
| S11 | 22550 | 271966 | 7 | 417 | 97 | 0 | 41 | 0.07642 |
| S12 | 1711 | 29300 | 2 | 35 | 31 | 0 | 3 | 0.05505 |
| S13 | 232 | 3841 | 6 | 8 | 15 | 0 | 0 | 0.05656 |
| S2 | 28500 | 96260 | 4 | 0 | 160 | 7083 | 48 | 0.2158 |
| S3 | 18409 | 53282 | 2 | 0 | 53 | 7903 | 26 | 0.2311 |
| S4 | 34311 | 72318 | 4 | 362 | 469 | 0 | 39 | 0.3192 |
| S5 | 11505 | 81204 | 16 | 103 | 362 | 0 | 45 | 0.1234 |
| S6 | 1395 | 49787 | 2 | 0 | 83 | 260 | 12 | 0.02707 |
| S7 | 21767 | 100041 | 2 | 757 | 2 | 0 | 1 | 0.1776 |
| S8 | 283 | 1967 | 0 | 0 | 1 | 0 | 0 | 0.1257 |
| S9 | 348 | 1325 | 0 | 2 | 32 | 0 | 1 | 0.2037 |

### H2b: fit, thresholds, rank correlation

| tf | n_cells | n_fit_rows | n_last_third_rows | n_B_rows | cut_epoch | cut_date | thr_K1 | thr_K2 | thr_K3 | b_reads | model_frozen_before_B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 3 | 1154648 | 577311 | 1024612 | 1258110000 | 2009-11-13 | 0.02769 | -0.02155 | 0 | 1 | True |
| H4 | 10 | 383111 | 191552 | 358921 | 1325678400 | 2012-01-04 | 0.1418 | 0.05645 | 0 | 1 | True |
| D1 | 15 | 158251 | 79107 | 147810 | 1366588800 | 2013-04-22 | 0.02803 | -0.03084 | 0 | 1 | True |

| tf | rank_corr_last_third_A | rank_corr_B | n_last_third_A | n_B |
|---|---|---|---|---|
| H1 | 0.08482 | 0.1517 | 577311 | 1024612 |
| H4 | 0.003854 | 0.08859 | 191552 | 358921 |
| D1 | 0.1465 | 0.09145 | 79107 | 147810 |

### H2b: mean R by prediction decile in part B (frozen model; decile 10 = highest)

| tf | sample | decile | n | mean_pred | mean_r |
|---|---|---|---|---|---|
| H1 | B | 1 | 102462 | -0.3705 | -0.2559 |
| H1 | B | 2 | 102461 | -0.1952 | -0.1507 |
| H1 | B | 3 | 102461 | -0.1483 | -0.1191 |
| H1 | B | 4 | 102461 | -0.1163 | -0.1046 |
| H1 | B | 5 | 102461 | -0.09032 | -0.1046 |
| H1 | B | 6 | 102461 | -0.06717 | -0.09818 |
| H1 | B | 7 | 102461 | -0.04468 | -0.07167 |
| H1 | B | 8 | 102461 | -0.02022 | -0.0606 |
| H1 | B | 9 | 102461 | 0.009881 | -0.04727 |
| H1 | B | 10 | 102462 | 0.06866 | -0.004851 |
| H4 | B | 1 | 35892 | -0.1961 | -0.1996 |
| H4 | B | 2 | 35892 | -0.125 | -0.1258 |
| H4 | B | 3 | 35892 | -0.09094 | -0.09564 |
| H4 | B | 4 | 35892 | -0.06552 | -0.06435 |
| H4 | B | 5 | 35892 | -0.04401 | -0.0434 |
| H4 | B | 6 | 35893 | -0.02421 | -0.05678 |
| H4 | B | 7 | 35892 | -0.004171 | -0.05294 |
| H4 | B | 8 | 35891 | 0.01807 | -0.0416 |
| H4 | B | 9 | 35892 | 0.05037 | -0.04042 |
| H4 | B | 10 | 35893 | 0.1499 | -0.05056 |
| D1 | B | 1 | 14781 | -0.2597 | -0.1599 |
| D1 | B | 2 | 14781 | -0.1631 | -0.1197 |
| D1 | B | 3 | 14781 | -0.1194 | -0.1197 |
| D1 | B | 4 | 14781 | -0.08984 | -0.08771 |
| D1 | B | 5 | 14781 | -0.06462 | -0.05066 |
| D1 | B | 6 | 14781 | -0.04029 | -0.04466 |
| D1 | B | 7 | 14781 | -0.01488 | -0.04511 |
| D1 | B | 8 | 14781 | 0.01463 | -0.02342 |
| D1 | B | 9 | 14781 | 0.05528 | -0.02838 |
| D1 | B | 10 | 14781 | 0.1665 | -0.00557 |

Last third of part A:

| tf | sample | decile | n | mean_pred | mean_r |
|---|---|---|---|---|---|
| H1 | last third of A | 1 | 57731 | -0.3984 | -0.2521 |
| H1 | last third of A | 2 | 57731 | -0.2025 | -0.1723 |
| H1 | last third of A | 3 | 57731 | -0.1521 | -0.139 |
| H1 | last third of A | 4 | 57731 | -0.119 | -0.09447 |
| H1 | last third of A | 5 | 57731 | -0.09201 | -0.08613 |
| H1 | last third of A | 6 | 57732 | -0.06843 | -0.07696 |
| H1 | last third of A | 7 | 57731 | -0.04567 | -0.06527 |
| H1 | last third of A | 8 | 57730 | -0.02132 | -0.0525 |
| H1 | last third of A | 9 | 57731 | 0.00882 | -0.03756 |
| H1 | last third of A | 10 | 57732 | 0.06819 | 0.006611 |
| H4 | last third of A | 1 | 19156 | -0.203 | -0.1321 |
| H4 | last third of A | 2 | 19155 | -0.1242 | -0.07336 |
| H4 | last third of A | 3 | 19155 | -0.086 | -0.09123 |
| H4 | last third of A | 4 | 19155 | -0.05645 | -0.09677 |
| H4 | last third of A | 5 | 19155 | -0.02992 | -0.09 |
| H4 | last third of A | 6 | 19155 | -0.004421 | -0.0895 |
| H4 | last third of A | 7 | 19155 | 0.02304 | -0.09612 |
| H4 | last third of A | 8 | 19155 | 0.05706 | -0.09564 |
| H4 | last third of A | 9 | 19155 | 0.1071 | -0.08469 |
| H4 | last third of A | 10 | 19156 | 0.2182 | -0.04898 |
| D1 | last third of A | 1 | 7911 | -0.2937 | -0.303 |
| D1 | last third of A | 2 | 7911 | -0.2021 | -0.2653 |
| D1 | last third of A | 3 | 7910 | -0.1591 | -0.2317 |
| D1 | last third of A | 4 | 7911 | -0.1271 | -0.1694 |
| D1 | last third of A | 5 | 7910 | -0.1012 | -0.1116 |
| D1 | last third of A | 6 | 7911 | -0.07767 | -0.05084 |
| D1 | last third of A | 7 | 7911 | -0.055 | -0.008966 |
| D1 | last third of A | 8 | 7910 | -0.03051 | 0.02814 |
| D1 | last third of A | 9 | 7911 | 0.002892 | 0.03322 |
| D1 | last third of A | 10 | 7911 | 0.1061 | 0.03315 |

### H2b: importance by permutation on the last third of part A

| tf | feature | importance_mse_increase | std |
|---|---|---|---|
| D1 | side | 0.01803 | 0.0003063 |
| D1 | ret24_A | 0.005065 | 0.0005879 |
| D1 | rsi14 | 0.003449 | 0.0003405 |
| D1 | dist_ema200_A | 0.003176 | 0.0006219 |
| D1 | stop_A | 0.0007245 | 0.0002018 |
| D1 | spread_over_stop | 0.000607 | 0.0001895 |
| D1 | levels | 0.0005914 | 8.039e-05 |
| D1 | with_trend | 0.0004575 | 7.423e-05 |
| D1 | vol_ratio20 | 4.927e-05 | 0.0002549 |
| D1 | hour | 0 | 0 |
| D1 | setup | -0.0001488 | 0.0003592 |
| D1 | agree | -0.0002387 | 0.000142 |
| D1 | A_pct250 | -0.0003183 | 0.0002776 |
| D1 | range_A | -0.0004804 | 0.0001476 |
| D1 | weekday | -0.0005909 | 0.0001322 |
| D1 | pos480 | -0.0006127 | 0.0002981 |
| D1 | asset_class | -0.0007172 | 0.0003346 |
| D1 | round_dist_A | -0.0007919 | 0.0002095 |
| H1 | spread_over_stop | 0.01043 | 0.0006297 |
| H1 | hour | 0.00475 | 0.0001637 |
| H1 | side | 0.003692 | 0.0001039 |
| H1 | dist_ema200_A | 0.002972 | 0.000175 |
| H1 | weekday | 0.00254 | 0.0001599 |
| H1 | setup | 0.001447 | 0.0001128 |
| H1 | vol_ratio20 | 0.0006113 | 4.455e-05 |
| H1 | stop_A | 0.0006009 | 7.869e-05 |
| H1 | pos480 | 0.0005764 | 5.623e-05 |
| H1 | ret24_A | 0.0005617 | 5.87e-05 |
| H1 | asset_class | 0.0005616 | 1.859e-05 |
| H1 | rsi14 | 0.0004098 | 6.218e-05 |
| H1 | with_trend | 0.0001489 | 9.182e-06 |
| H1 | range_A | 0.0001199 | 2.141e-05 |
| H1 | A_pct250 | 8.386e-05 | 4.042e-05 |
| H1 | levels | 2.615e-05 | 1.244e-05 |
| H1 | agree | 5.369e-06 | 1.384e-05 |
| H1 | round_dist_A | -5.553e-05 | 5.126e-05 |
| H4 | pos480 | 0.04382 | 0.0005153 |
| H4 | dist_ema200_A | 0.02223 | 0.0006367 |
| H4 | side | 0.007507 | 0.0001948 |
| H4 | spread_over_stop | 0.001298 | 9.508e-05 |
| H4 | stop_A | 0.001105 | 0.0001177 |
| H4 | asset_class | 0.00108 | 0.0003689 |
| H4 | weekday | 0.001046 | 0.0003077 |
| H4 | range_A | 0.0003109 | 4.748e-05 |
| H4 | setup | 0.0001882 | 0.0001116 |
| H4 | hour | 0.000123 | 9.391e-06 |
| H4 | agree | -7.223e-05 | 1.766e-05 |
| H4 | levels | -8.541e-05 | 6.519e-05 |
| H4 | with_trend | -0.0001163 | 9.745e-06 |
| H4 | A_pct250 | -0.0001545 | 0.0003368 |
| H4 | vol_ratio20 | -0.0004743 | 0.0001003 |
| H4 | ret24_A | -0.000486 | 0.0002089 |
| H4 | round_dist_A | -0.0007922 | 3.559e-05 |
| H4 | rsi14 | -0.001105 | 0.0003677 |

### H2b: pooled results of the three rules (trade-weighted over cells; net)

| tf | rule | cells | n_last_third_A | mean_R_last_third_A | n_B | mean_R_B | passed_last_third_A | passed_B | survivors |
|---|---|---|---|---|---|---|---|---|---|
| D1 | K1b | 15 | 2406 | 0.03753 | 6861 | -0.04469 | 1 | 0 | 0 |
| D1 | K2b | 15 | 4123 | 0.02468 | 9003 | -0.03649 | 0 | 0 | 0 |
| D1 | K3b | 15 | 3229 | 0.01448 | 8054 | -0.03937 | 1 | 0 | 0 |
| H1 | K1b | 3 | 16462 | -0.01386 | 29925 | -0.02542 | 0 | 0 | 0 |
| H1 | K2b | 3 | 24050 | -0.03102 | 42728 | -0.05349 | 0 | 0 | 0 |
| H1 | K3b | 3 | 21128 | -0.0232 | 38174 | -0.04463 | 0 | 0 | 0 |
| H4 | K1b | 10 | 4619 | -0.04641 | 4118 | -0.0432 | 0 | 0 | 0 |
| H4 | K2b | 10 | 7924 | -0.09484 | 11206 | -0.03935 | 0 | 0 | 0 |
| H4 | K3b | 10 | 10039 | -0.0956 | 16649 | -0.03177 | 0 | 0 | 0 |

### H2b survivors

No survivors.

### H2b definitions that passed the last third of part A

| variant_id | n_L | mean_r_L | t_weekly_L | n_B | mean_r_B | t_weekly_B | share_inst_pos_B | pass_B |
|---|---|---|---|---|---|---|---|---|
| K1b-none-E1-D1-recent:crypto | 71 | 0.5414 | 2.923 | 48 | -0.06246 | -0.2767 | 0.2 | False |
| K3b-none-E1-D1-recent:crypto | 82 | 0.4662 | 2.875 | 73 | -0.1767 | -0.9218 | 0 | False |

### Decisions of H1b and H2b

1. Setup numbers are unchanged by the removal (S1-S13 = 1-13, I1-I16 = 14-29), so the setup feature means the same as in H2. The removal is made before anything else: the signal tables, the agree count, the one-position rule and the sample contain no I9, I10 or I13 row.
2. Rule names carry a `b` (C1b, C2b, C3b, C4b, K1b, K2b, K3b); variant ids are e.g. `C1b-none-E1-H1-long:fx_cross`, so they cannot be confused with P3-0040. C3b = C3 (levels >= 2) on the reduced base.
3. H2b is a separate model per timeframe fitted on the reduced sample; the two-thirds cut, the thresholds and the part-B guard use the reduced sample's own signal dates and predictions (table `b_h2_flow.csv`).
4. All other decisions (5-15) of the P3-0040 section stand unchanged. The raw files of P3-0040 were not reused (agree, features and the one-position rule had to be recomputed on the reduced base); nothing of P3-0040 was changed or deleted.
5. Registry: 448 + 84 rows appended to `reports/registry_stage3h.csv.gz`; one summary row `COMBOS-S3HB:P3-0043` (n_trades = 532) appended to `reports/registry.csv` in one write at the end.

29 skipped or dropped units (same list as P3-0040): `tables/b_skipped_units.csv`.
