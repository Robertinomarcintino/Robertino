# s3ae sloped structures (programme addendum 2): decisions, verification, results

Programme v1.33 SHA-256 38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca; addendum 2 SHA-256 edada2e0eed9d13abadb5be32ad3507f23b703a00abaf3090c278d7d2a49e2fa (both asserted by every run);
loader rules v5; discovery data only. Instrument list `cells_list.txt` (SHA-256 recorded in the run record) written before any run.

## Decisions (written before any real run; nothing changed after a result)
- SL-1 Cells. "The H1, H4 and D1 cells of the harness" = every cell returned by `conv.cell_rows(tf)` for the three timeframes (3 + 13 + 15 = 31 cells), plus the commodity+metal cells of H1 and H4 from the
  s3z list files (track "mixed", boundary rule "recent"): 33 cells x 40 = 1320 counted definitions. (s3z used only the index cell of the harness; here the text says the cells of the harness, so all.)
- SL-2 Detection runs on the chart bars of the cell's timeframe (H1, H4, D1 bars of the loader), A = ATR(14) Wilder of those bars (`trend.atr14`) at the confirmation bar, fixed for the structure's life and
  used for every distance of the structure's trades and for the kernel floor (0.5 A) and skip (4 A).
- SL-3 Pivot: bar whose high is >= every high of the 3 bars before and 3 after (ties count, as the stage-3 swing code `core.swing_known`); known at the close of the bar 3 later; mirror for lows.
  A bar that is a high and a low pivot at once, or two pivots at the same bar among the four, makes the four non-alternating: no structure.
- SL-4 A structure is evaluated only at a bar where a pivot is confirmed (the fourth pivot is the latest one and is confirmed at that bar). Four pivots sorted by position must alternate. "20 to 120 bars" =
  confirmation bar minus first pivot bar, both ends included. Lines go through the pivot extremes (highs for the upper, lows for the lower). Close between the lines = lower <= close <= upper at the
  confirmation bar. W0 <= 0 (lines already crossed at the first pivot) is ignored (r undefined); W1 < 1 A ignored.
- SL-5 u and l = line slope x S / A; W0, W1 = U - L at the first and at the last pivot (lines extended back for the one that has no pivot there); r = W1 / W0. Class thresholds literally as written (strict > 1,
  < -1, <= 1 in absolute value, r inclusive at 0.75 and 1.33, strict < 0.6 / < 0.75).
- SL-6 Life: from the confirmation bar; at the close of each later bar b the first of: close >= upper + 0.25 A (break up), close <= lower - 0.25 A (break down), upper <= lower (cross), b - confirmation >= S
  (time). In that order if more than one holds at a bar. The end bar is not a live bar. A new structure is taken only at a confirmation bar after the end bar of the previous one (not at it), and
  a structure that would have formed while one was live is dropped (not queued). A structure still live at the end of the data has end reason "open at data end".
- SL-7 Trades are signalled at the bar whose close shows the condition and enter via the stage-3 kernel conventions (market at the next open, ask for longs; limit as stage 3; floor 0.5 A and skip 4 A decided
  at signal time; stop before target; bid bars; D-035 entry-hour test on H1). The distance R is measured from the actual fill after the floor. Maximum S bars counted from the entry bar (entry bar = bar 1).
  The per-signal maximum is the reason for a kernel of my own (`sloped._core_sl`, a copy of the stage-3 kernel with per-signal maximum bars and target); a test shows it equals the stage-3 kernel.
- SL-8 BREAK-2R / BREAK-W: signal at the break bar; stop = line value at the break bar -/+ 0.75 A; target 2 R of the floored distance, or line value at the break bar +/- W1. RETEST-W: limit at the line value
  at the break bar, pending bars break+1 .. break+16 (a touch at break+16 fills, at break+17 not), stop 0.75 A inside, target line +/- W1, no cancel level; the target does not count in the fill bar (stage-3 limit rule).
  If a target is already behind the fill: no trade (stage-3 status).
- SL-9 IN-OPP / IN-MID: the live bars are the confirmation bar up to the bar before the end bar. Lower touch: low <= lower line + 0.1 A and close > lower line (values at that bar): buy at the next open, stop
  lower line (at that bar) - 0.5 A, target upper line / middle (values at the entry bar). Mirror at the upper line. A bar qualifying on both sides gives no signal (ambiguous direction), counted in part 1.
- SL-10 One position per definition and instrument (stage-3 rule); each class x trade is its own definition, so a BREAK trade and an IN trade of the same structure can be open together.
- SL-11 Part 1 (descriptive, part A only): all series cut at the cell boundary before anything is computed. Instrument-years = part-A calendar span of each instrument. Structures with unresolved paths
  (data end) are excluded from the shares and counted. Part 1 uses the cells of SL-1.
- SL-12 Measured move after a break at bar e (direction d): target = broken line (at e) +/- W1. Scan bars e+1 .. e+S: success if a bar's high (low) reaches the target before a close back inside (close at or
  inside the broken line, extended). A bar that reaches the target and closes back counts as success. Neither within S bars = failure ("time"). Data end first = unresolved.
- SL-13 Control: events = bars whose close is >= the highest high of the previous 20 bars + 0.25 A (<= lowest low - 0.25 A for down), A = ATR(14) of the event bar, matched by instrument and direction. For a
  structure with measured move m = W1 / A and S, the control share = share of that instrument's control events that reach the 20-bar extreme +/- m x A(event) within S bars before closing back; "closing
  back by 0.25 A" is read literally = close <= extreme - 0.25 A (primary, as written). Sensitivity, also fixed now: close back at the extreme (0 A), like-for-like with the structure rule. Class
  control share = mean over the class's structures of their matched shares.
- SL-14 Line touches while live (part 1): the IN-signal condition of SL-9, first bar of each run of consecutive qualifying bars of the same line in the same structure. Outcome from the entry bar for S bars:
  reached the middle / the opposite line (values at the entry bar; the opposite line implies the middle) before a close beyond the touched line by 0.25 A; unresolved at data end excluded.
- SL-15 Folklore (addendum): rising wedge down, falling wedge up, ascending triangle up, descending triangle down. No direction is stated for channels, ranges and the symmetrical triangle; they are shown
  without a folklore column.
- SL-16 Random benchmark (part-A passers, 500 sets, SEED 20261207): random market entries at any eligible bar, long share of the definition, stop distance, target distance (both in A) and maximum bars drawn
  jointly from the definition's own realised trades of the cell, same kernel. Percentiles as in stage 3.
- SL-17 "Share of trades open at the daily rollover" = trades with at least one server midnight between entry and exit (nights >= 1). Cost per trade in R = (spread paid at the entry for longs / at the exit
  for shorts + commission) / R. No financing (not asked).
- SL-18 Part 2 survivor rule of s3c as in stage 3 (n >= 200 / 60 on D1, weekly t >= 3 in A, mean > 0, >= 60% of instruments positive; part B t >= 2, n >= 60 / 30 on D1), judged on the real-cost result.

## Verification
- `research/tests/test_p3_sloped.py`, 21 tests passing (run before any real run): pivots known only 3 bars later and the structure formed at that bar; lines through the pivots; u, l, W0, W1, r on hand-made bars for all
  eight classes; exactly one or none of the eight classes over a grid including the boundaries; ignored structures (W1 < 1 A, close outside the lines, span 19 / 121); life (break at 0.25 A not at 0.2 A, break down, time, cross,
  one live structure); mirror symmetry of detection, signals and trades on random bars; twin-series no look-ahead (truncated and garbage-after series, detection and every signal of every definition);
  BREAK-2R, BREAK-W (up and down), RETEST-W (fill on bar 16 yes, bar 17 no; stop and target from the line value at the break bar), IN-OPP and IN-MID (entry bar, stop, target at the entry bar, mirror, S-bar time exit);
  both-sides bar gives no signal; kernel equal to the stage-3 kernel (E1 and EN) on 3000 random bars with random limit / market signals.
- `verify_real.py`: naive pure-python detection from the text against the numba code on real bars (EURUSD H4, XAUUSD H1, US30 D1; 482 structures): identical (bar, class, end bar, end reason, lines).
- Not verified: no external source for the structures; ties in pivots (SL-3) and the readings in SL-4 / SL-6 / SL-13 are my reading of the text.

## Runs
- Part 1 (descriptive, part A only, not counted): P3-0135. Part 2 (counted): P3-0136; registry `reports/registry_stage3ae.csv.gz` (1200 rows, prefix SLP-), summary row `SLP-S3AE:P3-0136`.
- Three of the 33 cells have fewer than 5 instruments with history under the loader and were not run (logged in skipped_units): H4 long commodity (4), H4 long crypto (1), H4 recent crypto (3).
  So 30 cells x 40 = 1200 counted definitions, not 1320. Also logged: 24-hour copies dropped (D-034), instruments without history or without part-A bars.
- Part 2: 770 instruments, 47,357 structures, 318,217 signals, 221,647 trades (net pass). Part A passers 0, survivors 0 (1.62 and 0.037 expected by chance). Largest part-A weekly t = 2.52
  (WEDGE-DN BREAK-W D1 long fx_cross, n 45). No random benchmark ran (no part-A passer). Two definitions pass part B but have negative part A (RANGE IN-MID H4 fx_major_minor, WEDGE-UP RETEST-W D1 index).
