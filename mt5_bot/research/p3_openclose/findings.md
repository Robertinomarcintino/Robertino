# addendum 4 (s3am): closing candle, opening candle and the direction of the session; use-it-while-it-works. Decisions, verification, results

Addendum 4 SHA-256 0a6f2e9d2c805375156cdaaa7aa074241fc49f19782de164343b9a4e5de3a32a (D-075); programme v1.33 SHA-256 38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca; loader rules v5
(all asserted and recorded by every run). Discovery data only. Cell list `cells_am.txt` (SHA-256 in the run records) written by `make_lists.py` before any run.
Reused from `research/p3_sessions/`: kernel `sessions._core_ses` / `run_ses`, signal containers (`make_sig`), generic workers of `libses` (instrument worker with two passes, cell statistics, random benchmark;
registered for the new section through small hooks added to libses: `DEFS_EXTRA`, `RULES_EXTRA`, `task["defs"]`), `run_section.summary_row` / `pool`, the s3ae / s3af registry and table conventions. New: `oc.py`, `libam.py`.

## Decisions (written before any real run; nothing changed after a result)
- SM-1 Break and session times. A trading break of at least 45 minutes = the next M15 bar opens at least 45 minutes after the end of the previous bar (open-to-open gap >= 60 minutes). Per instrument and calendar
  year (of the bar that ends the break): E = the server time of day (clock of the server timestamps) at which breaks most often end (ties: earliest time of day), C = the time of day of the last bar before those
  breaks (most frequent). Holes in the data are breaks too, as the rule says; they hardly ever end at the modal time.
- SM-2 "Instruments without a daily break": an instrument-year has a daily break when the modal end time occurs on at least 40% of the weekdays with bars of that year (and at least 20 times). An instrument with no
  year with a break and a usable session is not run (logged in skipped_units). A cell with fewer than 5 such instruments is not run and not counted.
- SM-3 Sessions. A session slot = the clock window E .. E + ((C - E) mod 24h) of one day; the slot exists when any bar lies in it. The first bar must be the bar at E that follows a break; the last bar = the bar at
  start + ((C - E) mod 24h). A session is OK when the first bar, the last bar and at least 80% of the bars between them (by clock count) exist. USED = OK, and the previous slot with bars is OK and starts at most
  four days before (a holiday without bars is not a slot; a day whose first bar is missing is a failing slot, so the day after is not used).
- SM-4 Candles from M15 bars: OP(k) = bars 1..k of the session (all k must exist), open of the first, close of the last, range = highest high - lowest low; UP when close > open and |body| >= 10% of range,
  DOWN mirror, otherwise NEUTRAL (also when range = 0). CL(k) = the last k bars of the previous session. PS = sign(last close - first open) of the previous session. "One bar away from the break" (shift): OP from
  bars 2..k+1, CL from the k bars before the last one; REST of the shifted figures starts at the open of bar k+2 (REST of the plain figures at the open of bar k+1, as written).
- SM-5 Part 1 (part A only = sessions starting before the cell boundary; not counted): per k = 1, 2, 3, mode (as defined / shifted), cell, instrument, year. Sessions enter the base when USED with OP, CL and REST available and D > 0.
  Shares of UP / DOWN / NEUTRAL over the base. Agreement OP = CL: among sessions with both non-neutral: observed share against the share the two marginals give (sum over directions of the product of the shares among those
  sessions). REST direction = sign(open of the last bar - open of bar k+1); "follows OP" = same sign (strict); mean REST in D in the direction of OP, D = daily ATR(14) of the last completed daily bar before the session;
  groups all (OP non-neutral), agree, disagree, all three agree (PS, CL, OP the same non-neutral direction). Session times found and the share of weekdays used are saved per instrument and year.
- SM-6 Cells. commodity+metal list (19), the M15 index cell of the harness (FRA40, HK50, NAS100, US2000, US30), the softs of the list (Cocoa, Coffee, Cotton, LDSugar, Sugar: all five softs in the list; NatGas and
  the spot oils are not soft) as their own cell (track "mixed", group "soft"). Boundaries: commodity+metal cell = the harness rule for the "recent" track from the times of its listed instruments (2020-01-01 as in s3x
  if the share is in 40-80%); soft cell = the same epoch; index cell = the harness rule for the long track from its times (quantile rule when the share before 2013 is outside 40-80%).
- SM-7 Part 2 entries. Signal bar = the bar before the entry bar (k-th bar of the session; CL-F: the first bar); entry at the open of bar k+1 (CL-F: bar 2), market, long fills at open + spread, short at the open; the
  bars from the first bar of the session to the entry bar must exist. No target. Exit at the open of the last M15 bar of the session (-X1: the open of the bar before it). Stop SO: long: lowest low of the k opening bars -
  0.1 A (short: highest high + 0.1 A) where A = ATR(14) of M15 at the signal bar; SD: entry-bar open -/+ 0.5 D. Kernel conventions of every stage: stop before target, floor 0.5 A and skip 4 A on the stop distance
  (so SD trades with a stop beyond 4 A are skipped and logged in the funnel), D-035 entry-hour test, one position per definition and instrument, bid bars.
- SM-8 Rules. OPEN-F: direction of OP(k) (neutral: no trade). AGREE-F: CL(k) and OP(k) the same non-neutral direction. DISAGREE-F: opposite non-neutral, trade in OP's direction. AGREE3-F: PS = CL(k) = OP(k), non-neutral.
  CL-F: CL(k)'s direction (non-neutral), entry at bar 2, stop SD. 4 x 3 x 2 + 3 = 27 per cell.
- SM-9 D-074. Entry at bar k+1 is not on the first bar after a break; the exit at the open of the last bar is on the last bar before a break. A definition is a part-A pass under D-074 only if the version with the exit
  one bar earlier (-X1) also meets the part-A thresholds of the survivor rule. The -X1 versions are run for part-A passers only (second pass, own raw files), are logged and counted (own registry rows). Survivor
  (D-074) = D-074 part-A pass and part B passed by the definition as run. Both the plain and the D-074 counts are reported. The random benchmark is run for the part-A passers as defined (not the -X1).
- SM-10 Part 3. Units = (instrument, definition of the 27), trades of part 2 at real costs. Dates = every 1 January and 1 July from the first at which the unit's instrument has 12 months of data behind it
  (instrument history start <= date - 12 months; the same first date for W12 and W6). Statistics of a unit at a date use only trades that were ENTERED within the window (12 or 6 months) and EXITED before the date;
  eligible: W12 n >= 30, W6 n >= 20; chosen: eligible, mean R > 0 and t = mean / (sd / sqrt(n)) >= 2. RECENT = trades of chosen units entered in [date, date + 6 months); REST = the same for the units with history that were
  not chosen (including those not eligible). Pooled per cell with the cell boundary, judged by the survivor rule (instrument share = instruments of the pooled trades). Number expected by chance at a date = sum over
  the eligible units of P(t >= 2) under a t distribution with n - 1 degrees of freedom. Positive share = share of units with trades in the following half-year whose mean R is above zero. The same units and dates are
  used at zero cost (choice always made on the real-cost trades). No random benchmark for the part 3 definitions (it has no unit structure); stated here, not an omission.
- SM-11 Part 3 duplicates: the 27 definitions share trades (the same session of the same instrument can enter several units); the pooled trades are therefore not independent; the weekly t is as computed by the
  standard pooled statistic and is therefore generous. Reported as such.
- SM-12 The owner's chart (sealed period) is not used; no part of this module reads data after the loader's discovery end.

## Verification
- `research/tests/test_p3_openclose.py`, 9 tests passing before any real run (23 with the s3af-s3ah-s3ag tests): session times from the clock rule on hand-made data with holes (a missing first bar, 21 of 41 bars missing,
  holes of 5 and 3 bars, instrument with no daily break); candle direction and the one-bar-away candles; entry at bar k+1 / bar 2 and exit at the open of the last bar (X1 one earlier), no target; twin-series no
  look-ahead for every one of the 54 definitions (prices after the entry bar replaced, signals known at the cut identical); mirror symmetry of signals and of trades (zero spread); SO stop, SD stop, gap through the
  stop, session-end exit and the -X1 exit; AGREE / DISAGREE / AGREE3 / CL-F filters; part-3 choice uses only trades that exited before the date (changing later trades and a straddling trade changes nothing), 12 months of
  history needed, n >= 30 threshold.
- Stage B (D-074 variants) and the registry paths were exercised on a scratch run with the part-A rule forced (smoke only, nothing logged) because the real run had no part-A passer.
- Not verified: no outside source for any figure; part 3 on a sample where units are chosen (the real run chose 1 unit); the session-time rule against the exchange calendars (only against the data).

## Runs
- Part 1 (descriptive, part A only, not counted): P3-0143. Parts 2 and 3 (counted): P3-0144; registry `reports/registry_stage3am.csv.gz` (93 rows, no D-074 variants because there was no part-A passer),
  summary row `OCS-S3AM:P3-0144`. All three cells ran: index 5, commodity+metal 19, softs 5 instruments (none skipped).
