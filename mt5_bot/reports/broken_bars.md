# Broken bars (D-046) and spikes: scan of all discovery data

Discovery data only, through the loader (`harness.load_unit`, history-start rules applied; the scan runs with the broken-bar rule off and computes the cut from the unrepaired frame). Scripts `research/p3_search/scan_broken_bars.py` and `scan_broken_cells.py`. Nothing repaired or replaced. Tables: `reports/broken_bars.csv` (every instrument with track long or recent, every timeframe with a file), `reports/spike_bars.csv`, `reports/broken_bars_cells.csv`.

Rule: a bar with any price at or below zero or not finite is broken; the history of the series on that timeframe starts after its last broken bar. H4 is built from H1 (after the D-034 start), so a broken H1 bar breaks its H4 bucket and the cut falls on that bucket: no kept H4 bar contains a broken H1 bar. D1 and M15 are native files.

## Summary by timeframe

Series = instrument-timeframe with a loadable discovery history. 53 series could not be loaded (no qualifying year under D-034 or the M15 rule); none of them has a broken bar in its discovery base series. No series is emptied by the cut. No non-finite price anywhere.

| timeframe | series | series_with_broken | broken_bars | bars_lost_by_cut | bars_total |
|---|---|---|---|---|---|
| D1 | 897 | 4 | 10 | 729 | 9.626e+05 |
| H1 | 882 | 3 | 36 | 5118 | 7.802e+06 |
| H4 | 882 | 3 | 14 | 1469 | 2.191e+06 |
| M15 | 113 | 0 | 0 | 0 | 1.757e+07 |

Instrument-timeframe series with broken bars: 10, instruments: 4.

| symbol | group | track | timeframe | broken_bars | first_broken | last_broken | bars_lost_by_cut | share_lost |
|---|---|---|---|---|---|---|---|---|
| EURNZD | fx_major_minor | long | D1 | 1 | 1999-08-19 00:00:00 | 1999-08-19 00:00:00 | 162 | 0.03087 |
| HAS.US | share_us | recent | H1 | 1 | 2021-02-03 02:00:00 | 2021-02-03 02:00:00 | 1853 | 0.5345 |
| HAS.US | share_us | recent | H4 | 1 | 2021-02-03 00:00:00 | 2021-02-03 00:00:00 | 532 | 0.5363 |
| HAS.US | share_us | recent | D1 | 1 | 2021-02-03 00:00:00 | 2021-02-03 00:00:00 | 267 | 0.5372 |
| HAS.US-24 | share_us | recent | H1 | 1 | 2021-02-03 02:00:00 | 2021-02-03 02:00:00 | 1853 | 0.5345 |
| HAS.US-24 | share_us | recent | H4 | 1 | 2021-02-03 00:00:00 | 2021-02-03 00:00:00 | 532 | 0.5363 |
| HAS.US-24 | share_us | recent | D1 | 1 | 2021-02-03 00:00:00 | 2021-02-03 00:00:00 | 267 | 0.5372 |
| MSTR.US | share_us | recent | H1 | 34 | 2021-02-08 22:00:00 | 2021-02-19 18:00:00 | 1412 | 0.4822 |
| MSTR.US | share_us | recent | H4 | 12 | 2021-02-08 20:00:00 | 2021-02-19 16:00:00 | 405 | 0.4833 |
| MSTR.US | share_us | recent | D1 | 7 | 2021-02-08 00:00:00 | 2021-02-19 00:00:00 | 33 | 0.132 |

HAS.US and its 24-hour copy HAS.US-24 are broken on H1 and H4 as well as D1 (one bad hourly bar, 2021-02-03 02:00); the cut removes about 53% of their loaded bars. MSTR.US: 34 H1, 12 H4, 7 D1 bars; the cut removes about 48% of H1 and H4 and 13% of D1. EURNZD D1: one bar, 1999-08-19, the cut removes 3.1% (162 bars). M15: no broken bar in any of the 113 loadable discovery series.

## Cells touched (stage-1 cells as built by run_stage1; `reports/broken_bars_cells.csv`)

| tf | track | group | instruments_before | instruments_after | shortened | boundary_before | boundary_after | boundary_changed |
|---|---|---|---|---|---|---|---|---|
| H4 | recent | share_us | 146 | 146 | MSTR.US(-405) | 2021-05-01 | 2021-05-01 | 0 |
| D1 | long | fx_major_minor | 18 | 18 | EURNZD(-162) | 2013-01-01 | 2013-01-01 | 0 |
| D1 | recent | share_us | 262 | 262 | HAS.US(-267);MSTR.US(-33) | 2021-07-01 | 2021-07-01 | 0 |

Only 3 of the 28 cells contain a shortened instrument: D1 long fx_major_minor (EURNZD), D1 recent share_us (HAS.US, MSTR.US), H4 recent share_us (MSTR.US). No cell loses an instrument, none falls below 5, and none changes its part A / part B boundary (same date and same rule; the share of bars before the boundary moves in the fourth digit). HAS.US H1 and H4 and the `-24` copies are in no stage-1 cell as run. H1 cells contain no broken bar. M15 is not part of the stage-1 cells.

## Spike report (descriptive; no rule applied, nothing excluded)

Bars (after the history start, before any broken-bar cut) whose close is more than 50% away from both the previous and the next close, or whose high is more than 1.5 times the larger neighbouring high, or whose low is less than half the smaller neighbouring low; the three bars have all prices positive. Columns in `spike_bars.csv`: kind, the three closes, high, low. 35 rows, 12 instruments. Rows by group and timeframe:

| group | D1 | H1 | H4 |
|---|---|---|---|
| crypto | 7 | 0 | 0 |
| index | 7 | 0 | 0 |
| share_uk | 1 | 1 | 1 |
| share_us | 7 | 4 | 7 |

Instruments per group: crypto 6, index 1, share_uk 1, share_us 4. Whether any row is a bad tick is for the lead to judge from the table.
