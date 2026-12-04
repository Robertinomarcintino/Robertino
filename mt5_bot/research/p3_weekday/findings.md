# §3ao day of the week, parts 1 and 2 — decisions and results (run P3-0158)

Written by the lead from the Strategy lab's report. Definition:
`library/00_phase3_programme_addendum6.md` (SHA-256 `227cc47b…`; reuses the §3am definitions
of addendum 4, `0a6f2e9d…`). Owner instruction O-043. Data `8c1cdac9326c644a`, cost model
cm-mt5-0.1, loader rules v5, discovery data only. Decisions fixed before the first real run.
Part 3 (the setup library per weekday) is a separate run.

## Decisions
- **WD-1** Weekday = Monday to Friday by the server date of the session's first bar. Sessions
  opening on Saturday or Sunday belong to no weekday definition; none exist in this data.
- **WD-2** The weekday restriction masks only which sessions are traded; the previous
  session's information is untouched. Proven by the union proof.
- **WD-3** Part 2: market entry at the open of the session's second bar, exit at the open of
  its last bar, stop 0.5 D; kernel floor and the skip of stops beyond 4 A as in §3am's SD stop
  (77,360 of 244,132 signals skipped over both parts, as in §3am).
- **WD-4** D-074 as in §3am: a part-A passer is also run with the exit one bar earlier.
- **WD-5/6** 145 definitions per cell, 435 in all, all counted; one run, one summary row.
- **WD-7** "Best weekday" = highest part-A mean R, compared with the mean of the other four
  in part B; rank correlation = Spearman over the five weekdays, averaged over base definitions.
- **WD-8** Plain move = (open of last bar − open of second bar) ÷ D, per used session.
- **WD-9** Union proof compares signals and kernel outcomes after costs.

## Union proof on the real data
1,682 checks (instrument × base definition, as defined and with the exit moved): the five
weekday versions together give exactly the unrestricted §3am definition. Signals 488,264
against 488,264; trades 318,452 against 318,452; outcome mismatches 0.

## Results
**435 tested, 0 passed part A, 0 survivors** (0.59 passes expected by luck). Highest weekly
t in part A: 1.98 (indices, buy every Tuesday session: +0.561 R on 31 trades, +0.230 R on 39
in part B, t 0.68).

| Part and group | Definitions | Positive after costs: A / B / both | Positive before costs in both parts | With at least 200 trades in part A |
|---|---|---|---|---|
| Open/close rules, commodity+metal | 135 | 1 / 1 / 0 | 40 | 78 |
| Open/close rules, softs | 135 | 2 / 1 / 0 | 49 | 41 |
| Open/close rules, indices | 135 | 75 / 60 / 30 | 35 | 0 |
| Session direction, commodity+metal | 10 | 0 / 0 / 0 | 5 | 10 |
| Session direction, softs | 10 | 0 / 0 / 0 | 4 | 10 |
| Session direction, indices | 10 | 5 / 5 / 1 | 1 | 0 |

Index weekday definitions hold 4 to about 50 trades in part A; none can meet the trade count.

Does a weekday carry over from the older half to the newer half? Best weekday of part A
above the other four in part B (50% expected), and rank correlation of the five weekdays
between the parts (0 expected), over the 27 open/close rules: commodity+metal 17 of 27,
+0.21; indices 11 of 27, −0.10; softs 8 of 27, −0.14. The 27 rules share sessions, so these
are not 27 separate cases.

Plain session move, share of sessions up, part A | part B:
- commodity+metal: Mon 46.5 | 49.9, Tue 48.7 | 51.6, Wed 50.9 | 53.7, Thu 49.7 | 47.0, Fri 52.5 | 51.9
- softs: Mon 42.1 | 47.3, Tue 45.0 | 53.5, Wed 49.7 | 51.1, Thu 47.2 | 47.6, Fri 50.0 | 48.2
- indices: Mon 50.8 | 41.8, Tue 63.4 | 59.7, Wed 59.0 | 52.2, Thu 53.5 | 54.3, Fri 54.8 | 50.9
- cocoa (69–94 sessions per weekday and part): Mon 46.4 | 55.3, Tue 50.0 | 48.3, Wed 53.5 | 45.7, Thu 48.2 | 53.2, Fri 54.2 | 52.8

## Lead's check
Run record read (three hashes, loader rules, data hash, union proof flag); 435 registry rows
of 21 fields and the summary row confirmed; pass counts recomputed from
`wd_P3-0158_definitions.csv.gz` (0); union-proof table summed; 7 unit tests rerun and pass.
Not verified: session times against exchange calendars; the benchmark and moved-exit paths
did not run (no passer).
