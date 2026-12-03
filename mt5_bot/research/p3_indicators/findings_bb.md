# Broken-bar rerun (programme v1.16 section 3l, I-022): p3_indicators

Rerun run(s): P3-0054, P3-0055 (loader rule D-046, only the loader differs). Published tables: `tables/`, rerun tables: `bb_run/tables/`, comparison tables `tables/bb_compare.csv`, `bb_changes.csv`, `bb_crosscheck.csv`. The three cells are D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us. Pooled mean R is trade-weighted over the definitions of the cell (part A, or the last third of A for the H2 rules, and part B), net unless stated. Every number is read from the logged tables of the published run and of the rerun.

## Published against rerun, per cell

| set | tf | cell | tested_pub | tested_rerun | passed_A_pub | passed_A_rerun | survivors_pub | survivors_rerun | meanR_net_A_pub | meanR_net_A_rerun | meanR_net_B_pub | meanR_net_B_rerun | n_defs_unmatched | n_defs_numbers_changed | n_status_changed | meanR_zero_A_pub | meanR_zero_A_rerun | meanR_zero_B_pub | meanR_zero_B_rerun |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I1-I16 (all filters and exits) | D1 | long:fx_major_minor | 100 | 100 | 0 | 0 | 0 | 0 | 0.001782 | 0.001968 | -0.08354 | -0.08354 | 0 | 77 | 0 | 0.01181 | 0.01201 | -0.06982 | -0.06982 |
| I1-I16 (all filters and exits) | D1 | recent:share_us | 100 | 100 | 0 | 0 | 0 | 0 | -0.07241 | -0.07105 | -0.2162 | -0.2167 | 0 | 69 | 0 | -0.01914 | -0.01776 | -0.1558 | -0.1564 |
| I1-I16 (all filters and exits) | H4 | recent:share_us | 100 | 100 | 0 | 0 | 0 | 0 | -0.07159 | -0.07376 | -0.1773 | -0.1773 | 0 | 83 | 0 | 0.001349 | -0.001474 | -0.09556 | -0.09564 |

## Definitions whose pass / fail status changed (both sets of statistics)

No definition changed its part-A pass, part-B pass or survivor status.

## Cross-check of the base E1 rows against P3-0050 (which ran under D-046)

P3-0050 base rows: {'identical': 168}. All agree exactly (n and mean R, parts A and B).

| set | status | size |
|---|---|---|
| I1-I16 E1 net | identical | 84 |
| I1-I16 E1 zero cost | identical | 84 |

## Units

| tf | cell | instruments_pub | instruments_rerun | units_changed | changed_and_in_P3_0050_list | touched_not_changed |
|---|---|---|---|---|---|---|
| D1 | long:fx_major_minor | 18 | 18 | 1 | 1 | 0 |
| D1 | recent:share_us | 262 | 262 | 2 | 2 | 0 |
| H4 | recent:share_us | 146 | 146 | 1 | 1 | 0 |

Per-unit table: `tables/bb_units.csv`.


## Verification and decisions

1. Same code: the stage runner and kernels are the published ones; the only wrapper is `research/p3_bb/run_bb.py` (a pure cell selection for stages 3f and 3i, tested by `research/tests/test_p3_bb.py`; the D-046 attribute asserted for every unit, also inside `conv.prep_unit`). Every unit loaded by the rerun carries `broken_bar_rule == D-046` (no assertion failure in any `skipped_units` table); the raw cache of each run is its own run folder (`runs/<id>/raw`), created after the loader change; the numba cache is private.
2. Only the instruments listed under Units changed their bars; every other unit of the three cells is bar-for-bar the published unit. Definitions of cells outside the three are not part of the comparison, except for the H2 model (point 4).
3. The random benchmark of a part-A passer draws its sets with a seed key that includes the position of the cell among the cells of the run; a cell filter changes that position, so a benchmark percentile of a passer in a rerun would not be the one an unfiltered run would give. No definition of the three cells passed part A under the part-A rule in any of these reruns (families, combinations H1 rules, mirror: see passed_A_rerun and the runs' n_partA_passers), so the benchmark was not run and no percentile is affected. The H2 rules (last third of A) have no benchmark in the published run either.
4. Combinations only: the H2 context model is fitted per timeframe on all cells of that timeframe together, as written in programme 3h. The rerun therefore ran every H4 / D1 cell and registered only the three; the H2 results of the other cells move with the model (the note lines below count them) and are NOT replaced; their published figures stay. H1 rules C1-C4 of the other cells are identical to the published run, which also shows the code is unchanged.
5. Zero-cost pooled means: only the stage-3f and stage-3i runs have a zero-cost pass; the combinations runs have none, so those columns are empty.
6. Pooled means are weighted by the number of trades of each definition (definitions overlap in trades; this is a summary of the table, not a trade-level statistic). For the H2 rules 'part A' is the last third of A (column L).

Runs P3-0054, P3-0055 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1