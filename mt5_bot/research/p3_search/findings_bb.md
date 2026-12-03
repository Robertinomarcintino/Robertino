# Search stage 1 (programme 3a), broken-bar rerun (3l, D-046): rerun P3-0058 against published P3-0020

Footer of the rerun tables: run P3-0058 | data 8c1cdac9326c644a | discovery bars of the cells (long track to 2018-12-31, recent track to 2021-12-31); A/B boundary per cell (fixed 2013-01-01 long / 2020-01-01 recent, or 60%-of-bars month end, see s1_cells.csv) | cost model cm-mt5-0.1 | 2026-12-03

Command: `run_stage1.py --cells <three cells> --out research/p3_search/bb --nproc 2 --bb` (a pure cell selection; every unit loaded through `harness.load_unit` is asserted to carry the D-046 attribute; same seeds, definitions, bins, exits, boundaries and costs; a test in `research/tests/test_p3_bb_rerun.py` checks that a small run with and without the filter gives identical tables for the cell). Pooled mean R = event-weighted mean of the definitions' mean R in the cell, net of costs, part A (events up to the A/B boundary) and part B.

## Per cell (stage 1a, definitions of the single-condition scan; 1c models and 1b trade check below)

| tf | track | group | published_tested | rerun_tested | published_passed_A | rerun_passed_A | published_survivors | rerun_survivors | published_pooled_mean_r_A | rerun_pooled_mean_r_A | published_pooled_mean_r_B | rerun_pooled_mean_r_B | published_events_A | rerun_events_A | published_events_B | rerun_events_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | fx_major_minor | 1110 | 1110 | 6 | 6 | 0 | 0 | 0.0009 | 0.0013 | -0.0125 | -0.0125 | 22725705 | 22667703 | 10318428 | 10318428 |
| D1 | recent | share_us | 1096 | 1096 | 39 | 39 | 0 | 0 | -0.0460 | -0.0443 | -0.0632 | -0.0631 | 2006387 | 1995858 | 795786 | 795292 |
| H4 | recent | share_us | 1134 | 1134 | 9 | 8 | 0 | 0 | -0.0988 | -0.0991 | -0.0788 | -0.0790 | 10596830 | 10581113 | 13272054 | 13215564 |

Machine learning (1c, top 10% of the part-A prediction, part B):

| tf | track | group | published_ml_defs | rerun_ml_defs | published_ml_top10_long_mean_r_B | rerun_ml_top10_long_mean_r_B | published_ml_top10_long_t_B | rerun_ml_top10_long_t_B | published_ml_top10_short_mean_r_B | rerun_ml_top10_short_mean_r_B | published_ml_top10_short_t_B | rerun_ml_top10_short_t_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | fx_major_minor | 2 | 2 | 0.0979 | 0.0925 | 1.9029 | 1.8048 | 0.0597 | 0.0313 | 0.7558 | 0.4329 |
| D1 | recent | share_us | 0.0000 | 0.0000 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| H4 | recent | share_us | 2 | 2 | -0.0087 | -0.0153 | -0.0903 | -0.1611 | -0.0662 | -0.0666 | -0.5734 | -0.5795 |

Trade-level check (1b) of the part-A passers:

| tf | track | group | published_1b_checked | rerun_1b_checked | published_1b_trade_mean_r_B_pooled | rerun_1b_trade_mean_r_B_pooled |
|---|---|---|---|---|---|---|
| D1 | long | fx_major_minor | 6 | 6 | 0.0062 | 0.0062 |
| D1 | recent | share_us | 39 | 39 | 0.1059 | 0.1061 |
| H4 | recent | share_us | 9 | 8 | -0.1038 | -0.1020 |

## Survivors

Stage 1 published 56 survivors on D1 (all in P3-0020). Survivors by cell on D1: long:commodity 2; long:share_us 20; recent:crypto 34. **In the three cells: 0** (published) and 0 (rerun, over all cells of the rerun: 0).
The D1 `long:share_us` cell (20 survivors) is a different cell from D1 `recent:share_us`.

## Definitions whose pass / survivor status changed

1 definition(s) (full statistics in `tables/bb_changes_stage1.csv`).

| tf | track | group | feature | bin | direction | exit | presence | published_pass_A | rerun_pass_A | published_survivor | rerun_survivor | published_n_A | rerun_n_A | published_mean_r_A | rerun_mean_r_A | published_t_A | rerun_t_A | published_share_pos_A | rerun_share_pos_A | published_n_B | rerun_n_B | published_mean_r_B | rerun_mean_r_B | published_t_B | rerun_t_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H4 | recent | share_us | hour | 20 | long | CH3 | both | yes | no | no | no | 40290 | 40105 | 0.1831 | 0.1791 | 3.0578 | 2.9995 | 0.6370 | 0.6301 | 7315 | 7315 | 0.0204 | 0.0201 | 0.2712 | 0.2672 |

