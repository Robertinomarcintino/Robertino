# Decisions the brief did not fix (stage 2, runs P3-0023 to P3-0026)

1. One logged run per mechanism (four run IDs) instead of one run for all.
2. M1 weekend key (sums and t) = ISO week of the last bar before the break (bar j-1); at least 10 weekends for a t.
3. M1 breaks are detected on bar open times (step above 30 h); breaks without a valid ATR at bar j-1 or without bar j+1 are not signals; the number of breaks counted is the valid ones.
4. M1 entry fallback looks at bars j+2..j+4 by bar index (not by clock time); the stop distance keeps A of bar j-1 and the gap stays as measured at j+1 when the entry moves. (Never triggered: 0 moved, 0 dropped.)
5. M1/M2/M4 parts A/B by ENTRY time only (A before the boundary, B at or after); no exit-before-boundary purge (M3 keeps the stage-1c purge). Trades that straddle the boundary count in A.
6. M1 target: limit at Friday's close, a bid price; for shorts compared with the ask (low + spread), as `outcomes.py` does; filled at the limit price (no credit for a favourable gap); stop first when both are touched in a bar. 0 trades had the target behind the entry.
7. M1 random-direction benchmark for TGT: the opposite direction uses the mirror image of Friday's close about the entry open (2 x open - close[j-1]); for T8/T32 no target. Random sets are drawn separately for each definition x part x gap direction (up / down / both), seeds [20261206, cell, g, exit, part, direction].
8. Percentiles use the stage-1 convention (share of sets strictly below, ties half).
9. M2 long needs the previous bar to lie in the preceding calendar month (a data hole gives no signal) and the month to have at least 3 bars; M2 short exit = last bar of the month dated on or before the last weekday and on or after the entry bar (T = number of bars from entry to exit, can be 1 or 2 when bars are missing); entry bar missing = no trade (counted in `n_months_no_entry_bar`).
10. A bar's calendar date is the date of its open time on the raw server-time axis; weekday means Monday to Friday by that date.
11. M2 month key for the monthly sums = calendar month of the entry. Random days: any bar of the same month with index >= 1 that leaves the same number of bars inside the month; A of the bar before the drawn day; seed [20261207, cell, side, part].
12. M2 cells: all 10 listed cells are in the stage-1 cell list; none skipped (`tables/m2_skipped_cells.csv` is empty).
13. D-035 implemented by passing max(2 x median, median + 2 points) as the limit to the stage-1 `effective_spread_points` with factor 1.0; stage-1 code untouched (its 22 tests pass). For M1 and M4 on H1 an entry hour that fails is not taken (M4: signal skipped as in stage 1).
14. Costs on exits use the per-bar effective spread array (H1: own hour) as in stage 1; commission NaN = 0.
15. M3: group code appended as the last column and passed as `categorical_features`; thresholds taken from the pooled part-A predictions (one threshold for all groups of a model); columns with no finite value in the part-A training rows are dropped (sklearn fails on them; none was dropped in the 8 models, count in `n_features_dropped_allnan_in_A`); features computed again in this run (not read from the P3-0020 cache), outcomes with D-035 spreads; random_state 20261205.
16. M3 per-group rows use the group's own weekly t and share of instruments; selection share = selected events / the group's part-B events.
17. M4: the batch-1 rules (`Y.masks`, exits, one position at a time over the whole series, 1,000 sets, seed 20261203) reused by import; part split by entry time of the pooled trades; no random benchmark per part; registry rows = one per yardstick x cell (leg "both"), 112.
18. M4 cell list: 28 cells, identical to stage 1 (`tables/m4_cell_list_check.csv` empty); 31 active groups before D-034 exclusions, 3 dropped (H4 long commodity and crypto, H4 recent crypto).
19. Registry: one row per definition x cell; M1 n_trades = trades of the definition in all parts, both directions; M2 likewise per side; M3 n_trades = part-A training events; family names as in the brief; file written once at the end of a full run (rows of a family are replaced if a mechanism is re-run).
20. Figure footers carry the run ID of the mechanism's run; the M1 figures show the random 5-95% band of each subset (up / down / both) next to its marker.
21. Stage-1 code, loader, engine, gate, PLAN and programme files were not edited.
