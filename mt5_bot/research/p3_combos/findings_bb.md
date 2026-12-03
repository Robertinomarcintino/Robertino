# Broken-bar rerun (programme v1.16 section 3l, I-022): p3_combos

Rerun run(s): P3-0057, P3-0062 (loader rule D-046, only the loader differs). Published tables: `tables/`, rerun tables: `bb_run/tables/`, comparison tables `tables/bb_compare.csv`, `bb_changes.csv`, `bb_crosscheck.csv`. The three cells are D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us. Pooled mean R is trade-weighted over the definitions of the cell (part A, or the last third of A for the H2 rules, and part B), net unless stated. Every number is read from the logged tables of the published run and of the rerun.

## Published against rerun, per cell

| set | tf | cell | tested_pub | tested_rerun | passed_A_pub | passed_A_rerun | survivors_pub | survivors_rerun | meanR_net_A_pub | meanR_net_A_rerun | meanR_net_B_pub | meanR_net_B_rerun | n_defs_unmatched | n_defs_numbers_changed | n_status_changed | meanR_zero_A_pub | meanR_zero_A_rerun | meanR_zero_B_pub | meanR_zero_B_rerun |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 rules C1-C4 part A (variant a) | D1 | long:fx_major_minor | 16 | 16 | 0 | 0 | 0 | 0 | 0.02444 | 0.02373 | -0.08673 | -0.08599 | 0 | 16 | 0 |  |  |  |  |
| H1 rules C1-C4 part A (variant a) | D1 | recent:share_us | 16 | 16 | 0 | 0 | 0 | 0 | -0.03574 | -0.039 | -0.2282 | -0.2303 | 0 | 16 | 0 |  |  |  |  |
| H1 rules C1-C4 part A (variant a) | H4 | recent:share_us | 16 | 16 | 0 | 0 | 0 | 0 | -0.07753 | -0.08115 | -0.1807 | -0.1814 | 0 | 16 | 0 |  |  |  |  |
| H2 context model part L (variant a) | D1 | long:fx_major_minor | 3 | 3 | 0 | 0 | 0 | 0 |  |  | -0.06268 | -0.04345 | 0 | 3 | 0 |  |  |  |  |
| H2 context model part L (variant a) | D1 | recent:share_us | 3 | 3 | 0 | 3 | 0 | 0 | 0.1307 | 0.1834 | -0.06913 | -0.05456 | 0 | 3 | 3 |  |  |  |  |
| H2 context model part L (variant a) | H4 | recent:share_us | 3 | 3 | 0 | 0 | 0 | 0 | -0.1043 | -0.0961 | -0.03745 | -0.07392 | 0 | 3 | 0 |  |  |  |  |
| H1 rules C1-C4 part A (variant b) | D1 | long:fx_major_minor | 16 | 16 | 0 | 0 | 0 | 0 | 0.0201 | 0.02027 | -0.03492 | -0.03528 | 0 | 16 | 0 |  |  |  |  |
| H1 rules C1-C4 part A (variant b) | D1 | recent:share_us | 16 | 16 | 0 | 0 | 0 | 0 | -0.1034 | -0.1054 | -0.197 | -0.199 | 0 | 16 | 0 |  |  |  |  |
| H1 rules C1-C4 part A (variant b) | H4 | recent:share_us | 16 | 16 | 0 | 0 | 0 | 0 | -0.04901 | -0.05025 | -0.1936 | -0.1938 | 0 | 16 | 0 |  |  |  |  |
| H2 context model part L (variant b) | D1 | long:fx_major_minor | 3 | 3 | 0 | 0 | 0 | 0 |  |  | -0.04996 | -0.03541 | 0 | 3 | 0 |  |  |  |  |
| H2 context model part L (variant b) | D1 | recent:share_us | 3 | 3 | 0 | 0 | 0 | 0 | 0.05362 | 0.09001 | -0.05705 | -0.02135 | 0 | 3 | 0 |  |  |  |  |
| H2 context model part L (variant b) | H4 | recent:share_us | 3 | 3 | 0 | 0 | 0 | 0 | -0.08351 | -0.1045 | -0.05889 | -0.08289 | 0 | 3 | 0 |  |  |  |  |

## Definitions whose pass / fail status changed (both sets of statistics)

| set | tf | cell | variant_id | n_L_pub | mean_r_L_pub | t_weekly_L_pub | share_inst_pos_L_pub | n_B_pub | mean_r_B_pub | t_weekly_B_pub | share_inst_pos_B_pub | pass_L_pub | pass_B_pub | survivor_pub | n_L_rer | mean_r_L_rer | t_weekly_L_rer | share_inst_pos_L_rer | n_B_rer | mean_r_B_rer | t_weekly_B_rer | share_inst_pos_B_rer | pass_L_rer | pass_B_rer | survivor_rer |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H2 context model part L (variant a) | D1 | recent:share_us | K1-none-E1-D1-recent:share_us | 887 | 0.1295 | 1.856 | 0.543 | 800 | -0.1624 | -1.796 | 0.3349 | False | False | False | 779 | 0.1963 | 2.517 | 0.5522 | 699 | -0.08845 | -1.09 | 0.408 | True | False | False |
| H2 context model part L (variant a) | D1 | recent:share_us | K2-none-E1-D1-recent:share_us | 2000 | 0.1375 | 1.94 | 0.6178 | 1359 | -0.01356 | -0.2019 | 0.4385 | False | False | False | 2100 | 0.1912 | 2.521 | 0.636 | 1390 | -0.01828 | -0.2829 | 0.4275 | True | False | False |
| H2 context model part L (variant a) | D1 | recent:share_us | K3-none-E1-D1-recent:share_us | 1449 | 0.1222 | 1.679 | 0.5859 | 1100 | -0.06993 | -1.004 | 0.3831 | False | False | False | 1255 | 0.1623 | 2.05 | 0.6017 | 988 | -0.08163 | -1.085 | 0.4163 | True | False | False |

## Cross-check of the base E1 rows against P3-0050 (which ran under D-046)

Not applicable for this module (no base E1 rows).

## Units

| tf | cell | instruments_pub | instruments_rerun | units_changed | changed_and_in_P3_0050_list | touched_not_changed |
|---|---|---|---|---|---|---|
| D1 | long:fx_major_minor | 18 | 18 | 1 | 1 | 0 |
| D1 | recent:share_us | 262 | 262 | 2 | 2 | 0 |
| H4 | recent:share_us | 146 | 146 | 1 | 1 | 0 |

Per-unit table: `tables/bb_units.csv`.

* variant a h1: cells outside the three (H4 / D1, 352 definitions x cells matched): 0 differ in n or mean R from the published run
* variant a h2: cells outside the three (H4 / D1, 66 definitions x cells matched): 66 differ in n or mean R from the published run
* variant b h1: cells outside the three (H4 / D1, 352 definitions x cells matched): 0 differ in n or mean R from the published run
* variant b h2: cells outside the three (H4 / D1, 66 definitions x cells matched): 66 differ in n or mean R from the published run

## Verification and decisions

1. Same code: the stage runner and kernels are the published ones; the only wrapper is `research/p3_bb/run_bb.py` (a pure cell selection for stages 3f and 3i, tested by `research/tests/test_p3_bb.py`; the D-046 attribute asserted for every unit, also inside `conv.prep_unit`). Every unit loaded by the rerun carries `broken_bar_rule == D-046` (no assertion failure in any `skipped_units` table); the raw cache of each run is its own run folder (`runs/<id>/raw`), created after the loader change; the numba cache is private.
2. Only the instruments listed under Units changed their bars; every other unit of the three cells is bar-for-bar the published unit. Definitions of cells outside the three are not part of the comparison, except for the H2 model (point 4).
3. The random benchmark of a part-A passer draws its sets with a seed key that includes the position of the cell among the cells of the run; a cell filter changes that position, so a benchmark percentile of a passer in a rerun would not be the one an unfiltered run would give. No definition of the three cells passed part A under the part-A rule in any of these reruns (families, combinations H1 rules, mirror: see passed_A_rerun and the runs' n_partA_passers), so the benchmark was not run and no percentile is affected. The H2 rules (last third of A) have no benchmark in the published run either.
4. Combinations only: the H2 context model is fitted per timeframe on all cells of that timeframe together, as written in programme 3h. The rerun therefore ran every H4 / D1 cell and registered only the three; the H2 results of the other cells move with the model (the note lines below count them) and are NOT replaced; their published figures stay. H1 rules C1-C4 of the other cells are identical to the published run, which also shows the code is unchanged.
5. Zero-cost pooled means: only the stage-3f and stage-3i runs have a zero-cost pass; the combinations runs have none, so those columns are empty.
6. Pooled means are weighted by the number of trades of each definition (definitions overlap in trades; this is a summary of the table, not a trade-level statistic). For the H2 rules 'part A' is the last third of A (column L).

Runs P3-0057, P3-0062 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1