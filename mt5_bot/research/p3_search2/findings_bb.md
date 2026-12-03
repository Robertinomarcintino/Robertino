# Search stage 2 (programme 3b), broken-bar rerun (3l, D-046)

Rerun runs: M2 P3-0065, M3 P3-0066, M4 P3-0067; published: M2 P3-0024, M3 P3-0025, M4 P3-0026. M1 (H1 cells only) has no cell among the three and was not rerun (the runner reported 'no selected cell').

Footers of the rerun tables: run P3-0065 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03 / run P3-0066 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03 / run P3-0067 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03

Command: `run_stage2.py --cells <three cells> --out research/p3_search2/bb --bb`; the cell filter is a pure selection (seed keys of the random sets are the positions in the unfiltered cell list, M3 is run on the whole pool of each track and timeframe that contains a named cell, because its model is fitted across the pool: pools D1 long, D1 recent, H4 recent; M3 for H4 long is not rerun). Stage 2 defines no part-A pass rule or survivor rule; the flags below are descriptive and were fixed in `bb_compare_stage2.py` before the rerun tables were read (see its docstring). Pooled mean R = observation-weighted mean of the definitions' mean R, net of costs (M3: part B of the selected events only; the in-sample part A of M3 is not comparable and is not pooled).

## M2 turn of the month (D1 cells only)

| cell | scope | published_tested | published_pos_A | published_pos_AB | published_t2_AB | published_pooled_mean_r_A | published_pooled_mean_r_B | rerun_tested | rerun_pos_A | rerun_pos_AB | rerun_t2_AB | rerun_pooled_mean_r_A | rerun_pooled_mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 long:fx_major_minor | cell | 2 | 1 | 1 | 0.0000 | -0.0103 | -0.0009 | 2 | 1 | 1 | 0.0000 | -0.0105 | -0.0009 |
| D1 recent:share_us | cell | 2 | 2 | 2 | 0.0000 | 0.0757 | 0.0432 | 2 | 2 | 2 | 0.0000 | 0.0796 | 0.0432 |

## M4 yardsticks Y1-Y4

| cell | scope | published_tested | published_pos_A | published_pos_AB | published_beats_y0 | published_below_y0 | published_pooled_mean_r_A | published_pooled_mean_r_B | rerun_tested | rerun_pos_A | rerun_pos_AB | rerun_beats_y0 | rerun_below_y0 | rerun_pooled_mean_r_A | rerun_pooled_mean_r_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 long:fx_major_minor | cell | 4 | 2 | 1 | 0.0000 | 1 | 0.0035 | -0.0195 | 4 | 2 | 1 | 0.0000 | 1 | 0.0083 | -0.0239 |
| D1 recent:share_us | cell | 4 | 2 | 0.0000 | 0.0000 | 2 | -0.0324 | -0.1221 | 4 | 2 | 0.0000 | 0.0000 | 2 | -0.0314 | -0.1204 |
| H4 recent:share_us | cell | 4 | 0.0000 | 0.0000 | 1 | 2 | -0.0548 | -0.0651 | 4 | 0.0000 | 0.0000 | 1 | 2 | -0.0573 | -0.0650 |

## M3 pooled boosted-tree models

| cell | scope | published_tested | published_rule_B | published_pooled_mean_r_B | rerun_tested | rerun_rule_B | rerun_pooled_mean_r_B |
|---|---|---|---|---|---|---|---|
| D1 long:fx_major_minor | group rows of the pool model | 4 | 1 | 0.1505 | 4 | 0.0000 | 0.1516 |
| D1 long:ALL | pool ALL rows (model of D1 long) | 4 | 0.0000 | -0.0655 | 4 | 0.0000 | -0.0559 |
| D1 recent:share_us | group rows of the pool model | 4 | 0.0000 | -0.7565 | 4 | 0.0000 | -0.7565 |
| D1 recent:ALL | pool ALL rows (model of D1 recent) | 4 | 0.0000 | -0.1497 | 4 | 0.0000 | -0.1497 |
| H4 recent:share_us | group rows of the pool model | 4 | 1 | 0.2063 | 4 | 1 | 0.2044 |
| H4 recent:ALL | pool ALL rows (model of H4 recent) | 4 | 0.0000 | 0.1210 | 4 | 0.0000 | 0.1193 |

## Definitions whose flags changed

1 definition(s): full statistics of both runs in `tables/bb_changes_stage2.csv`.

| mechanism | tf | track | group | presence | unit | published_rule_B | rerun_rule_B | published_n_B_selected | rerun_n_B_selected | published_mean_r_B | rerun_mean_r_B | published_t_B | rerun_t_B | published_share_pos_B | rerun_share_pos_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M3 | D1 | long | fx_major_minor | both | long/top10/fx_major_minor | yes | no | 1952 | 2252 | 0.2697 | 0.2491 | 3.8754 | 3.8331 | 0.6667 | 0.5000 |

## M3, D1 long pool (all groups together), part B

| side | selection | n_B_selected_pub | n_B_selected_new | mean_r_B_pub | mean_r_B_new | t_B_pub | t_B_new | share_pos_B_pub | share_pos_B_new | rule_B_pub | rule_B_new |
|---|---|---|---|---|---|---|---|---|---|---|---|
| long | top10 | 9552 | 9673 | 0.0751 | 0.0825 | 2.1064 | 2.4047 | 0.5227 | 0.4545 | no | no |
| long | top2 | 1514 | 1466 | 0.0497 | 0.2104 | 0.6212 | 2.5025 | 0.4861 | 0.5970 | no | no |
| short | top10 | 10801 | 11384 | -0.1818 | -0.1863 | -4.9700 | -5.0351 | 0.2874 | 0.2989 | no | no |
| short | top2 | 1697 | 1865 | -0.2194 | -0.1870 | -3.5229 | -2.8691 | 0.3898 | 0.3448 | no | no |

Rule B = mean R above 0, weekly t of 2 or more, 60% of instruments positive. Neither run meets it at pool level; the rerun's long top-2% selection is closer (t and share of instruments positive in the table) than the published run's best.
