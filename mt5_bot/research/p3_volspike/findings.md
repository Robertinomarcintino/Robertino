# §3an volume spikes — decisions and results (runs P3-0148, P3-0149)

Written by the lead from the Strategy lab's report (the module's own write of this file was
refused and it did not work around that). Definition: `library/00_phase3_programme_addendum5.md`
(SHA-256 `0fa37f1a…`). Data `8c1cdac9326c644a`, cost model cm-mt5-0.1, loader rules v5,
discovery data only. All decisions were fixed before the first real run.

## Decisions
- **VS-1** Sessions: the clock rule of §3am (`oc.session_times`); cells, list file and part
  boundaries imported from `p3_openclose` (index 2018-05-01, commodity+metal and softs
  2020-01-01). Session q and the next session must both be used.
- **VS-2** Relative volume: tick volume of the loader frame ÷ median of the bars at the same
  server time of day in the 20 used sessions before q; all 20 needed; a missing bar blocks
  only that clock time; later bars and sessions are never read.
- **VS-3** Offsets: first bar 0, last bar M (M ≥ 11). LATE = M-7..M-1; BODY = 4..M-1. Spike =
  highest RV (ties: earliest) at or above 2, 3, 5. Control = highest RV finite and below 1.5.
- **VS-4** BAR: spike bar closes above its open with body ≥ 10% of range (mirror for down).
- **VS-5** AFTER: sign of (open of the end bar − open of the spike bar); no signal below 0.1 A.
- **VS-6** Look-ahead in the frozen text, found by the module before any run: the window
  includes bar M-1 and AFTER ends at the open of bar M, both later than the OVN entry (open of
  bar M-1). For OVN trades (spike and control) the window is cut at M-2 and AFTER ends at the
  open of the entry bar. NXT uses the text as written. Part 1 reports both ("spec" = the text,
  "clean" = the OVN version). This is an error of the lead's addendum, corrected in the only
  direction that removes information.
- **VS-7** OVN: entry at the open of bar M-1, stop 1 D, exit at the open of the last bar of
  the next session. NXT: entry at the open of the second bar of the next session, stop 0.5 D,
  exit at the open of its last bar. Kernel conventions of §3am (bid bars, long pays the spread).
- **VS-8** One position per definition and instrument: an OVN signal one bar before the exit
  of the previous OVN trade is blocked (25–31% of OVN signals); counted as blocked, not changed.
- **VS-9** No stop floor and no skip of wide stops (stops are given in D; mean stop 4–10 A).
- **VS-10** D-074: both exits are at the last bar before a break, so a part-A passer must also
  pass with the exit one bar earlier (-X1, counted). No passer, so none run.
- **VS-11** Part 1 base: part A, q and q+1 used, RV exists, D > 0, next session's second bar
  exists. "Follows" = move strictly above zero in the spike direction.
- **VS-12** Counting: 32 per cell, 96; summary row `VSP-S3AN:P3-0149`.
- **VS-13** "An effect of the volume" = above its control in mean R after costs in both parts.
- **VS-14** Share held over the rollover from the kernel; financing not charged (I-018, I-027).

## Results
Part 2 (P3-0149): **96 tested, 0 passed part A, 0 survivors** (0.13 and 0.003 expected by luck).

| Cell | Spike definitions | Positive after costs, part A / part B | Positive before costs in both parts | Above control in both parts (after / before costs) | Cost per trade, R |
|---|---|---|---|---|---|
| Commodity+metal | 24 | 0 / 1 | 4 | 10 / 3 | 0.07–0.18 |
| Soft commodities | 24 | 0 / 2 | 6 | 3 / 3 | 0.11–0.27 |
| Indices | 24 | 10 / 3 | 1 | 1 / 1 | 0.01–0.03 |

Highest weekly t in part A: 1.47 (index, OVN BODY RV3 AFTER: +0.110 R in A, −0.059 in B).
The one index definition above control and positive in both parts has 17 and 21 trades. On
indices the quiet-session controls are positive in both parts in 7 of 8 cases (small counts).

Part 1 (P3-0148, part A, not counted): a spike of twice normal volume occurs somewhere in
the session in 69–82% of sessions and in the last two hours in 27–33%; five times normal in
the last two hours in 1–5%. Overnight move in the spike's direction: commodity+metal 36–47%
(control 43–54%), softs 25–48%, indices 43–53%. Next session in the spike's direction: 47–52%
in the larger groups. Cocoa alone, next session, last two hours, bar rule: 55.6% of 72
sessions at twice normal, 61.5% of 13 at three times; control 51.7% of 149. Cocoa trades
after costs: −0.31 / −0.06 R (NXT LATE AFTER, twice normal, part A / B), control −0.21 / −0.21.

## Lead's check
Run records (hashes of programme and addendum 5, loader rules, data hash) read; 96 registry
rows of 21 fields and the summary row confirmed; pass counts recomputed from
`vs_P3-0149_results.csv.gz` (0 part-A passes; commodity+metal and softs negative after costs
in part A in all 64 definitions); 13 unit tests rerun and pass. Not verified: session times
against exchange calendars; the random-benchmark and -X1 paths did not run (no passer).
