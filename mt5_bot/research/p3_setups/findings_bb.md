# Setups S1-S13 (programme 3c), broken-bar rerun (3l, D-046): rerun P3-0070 against published P3-0028

Footer of the rerun tables: run P3-0070 | data 8c1cdac9326c644a | 1987-01-01 .. 2021-12-31 (discovery; long track to 2018-12-31, recent track to 2021-12-31) | cost model cm-mt5-0.1 | 2026-12-03

Rerun = `research/p3_setups/run_stage3.py --tf H4,D1 --cells <three cells> --cell-order tables/s3_cells.csv --bb`; the cell filter is a pure selection, the cell order file fixes the random-benchmark seed key to the position in the published full run, nothing else differs. The first attempt (P3-0069) failed at the registry summary step (a name clash in the uncommitted `--bb` edit) and is marked `failed`, its registry rows removed. `events_A` and `events_B` in the table below are trade counts summed over definitions (a trade is counted once per definition it belongs to); pooled mean R is the trade-weighted mean of the definitions' mean R, net of costs (cm-mt5-0.1).

## Per cell

| tf | track | group | published_tested | rerun_tested | published_passed_A | rerun_passed_A | published_survivors | rerun_survivors | published_pooled_mean_r_A | rerun_pooled_mean_r_A | published_pooled_mean_r_B | rerun_pooled_mean_r_B | published_events_A | rerun_events_A | published_events_B | rerun_events_B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | long | fx_major_minor | 60 | 60 | 0 | 0 | 0 | 0 | 0.0135 | 0.0132 | -0.0858 | -0.0858 | 70872 | 70767 | 33188 | 33188 |
| D1 | recent | share_us | 60 | 60 | 0 | 0 | 0 | 0 | -0.1131 | -0.1153 | -0.2049 | -0.2042 | 27407 | 27282 | 21286 | 21212 |
| H4 | recent | share_us | 60 | 60 | 0 | 0 | 0 | 0 | -0.0799 | -0.0811 | -0.1952 | -0.1953 | 96850 | 96532 | 68059 | 68035 |

Definitions with no trade at all: D1 long:fx_major_minor published 0, rerun 0; D1 recent:share_us published 3, rerun 3; H4 recent:share_us published 0, rerun 0.

Part-B rule met (`pass_B`, only meaningful together with part A): D1 long:fx_major_minor published 0, rerun 0; D1 recent:share_us published 0, rerun 0; H4 recent:share_us published 0, rerun 0.

## Definitions whose status changed

Pass / fail status (part A, survivor) changed for 0 definition(s); present in only one run: 0. Full list with both sets of statistics: `tables/bb_changes_stage3.csv`.

## What the rerun changed

Of the 180 definitions of the three cells, 34 have identical trade counts in A and B in both runs; the others differ through the shortened history of EURNZD, HAS.US and MSTR.US (see `reports/broken_bars_cells.csv`). Published figures of these cells are replaced by the rerun figures (programme 3l); the published run stays in the log.

