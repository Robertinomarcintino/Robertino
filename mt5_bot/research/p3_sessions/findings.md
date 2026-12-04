# addendum 3 sessions (s3af London sweep, s3ag gold overnight, s3ah index cash open, s3al FOMC drift): decisions, verification, results

Addendum 3 SHA-256 bfa1481dba943f078058c70e58549205fd7539d4c4e9e3d3cef827d6cd4aca8b (D-073); programme v1.33 SHA-256 38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca; loader rules v5
(all three asserted by every run and recorded in the run record). Discovery data only. Lists `cells_af.txt`, `ib_instruments.txt`, `gold_unit.txt` written by `make_lists.py` before any run (SHA-256 in the run records).

## Decisions (written before any real run; nothing changed after a result)
- SS-1 Time. Server time to UTC as in s3ac (`p3_windows.windows`: server = UTC+3 in US summer time, UTC+2 otherwise); New York and Frankfurt (Europe/Berlin) local times from the time-zone database
  (`zoneinfo`) applied to the UTC time, so daylight saving of both sides is honoured, also in the weeks where US and Europe differ. "The bar at hh:mm" = the bar opening at that time; a missing bar means no
  signal for that day. Test: the DST weeks of 2021 (US 14 March, Europe 28 March) map to the right UTC and local times.
- SS-2 A = ATR(14) Wilder of the chart bars (`trend.atr14`) at the signal bar (a closed bar); for the Asian range at the last Asian bar (the 06:45 bar). D = daily ATR(14) of completed daily bars before the bar
  (`segments.entry_daily`). Daily trend state TA from the last daily bar closed before the chart bar opened (`trend.daily_arrays`, `completed_index`); state 0 days are not traded with WITH/AGAINST (ALL trades them).
- SS-3 Kernel. A copy of the stage-3 kernel with per-signal forced exit at the open (or close) of a given bar, stop orders, targets as level / multiple of R / none (`sessions._core_ses`); bid bars, ask on long
  fills, stop before target, floor 0.5 A and skip 4 A on the structural stop distance (s3af, s3ah; for s3ag none: the stop is 3 D, R = that distance), D-035 entry-hour test, one position per definition and
  instrument. A test shows it equals the stage-3 kernel for market entries.
- SS-4 s3af cells. "The M15 cells of the harness of the classes fx_major_minor, fx_cross and index" = the cells returned by `p3_m15.common.universe()` with those groups (long:fx_major_minor 9, long:fx_cross 5,
  long:index 5 instruments) plus the commodity+metal list (19 listed, all with M15 history, track "mixed", boundary rule "recent"): 4 cells x 20 = 80 counted definitions. Instruments outside the 15% M15 cost rule
  or without M15 history are listed in `cells_af_left_out.txt` and not run.
- SS-5 Asian range: UTC day Monday to Friday, bars opening 00:00 to 06:45 UTC (28 bars), at least 20 present; AH, AL over the bars present; W < 2 A: no trade that day. Only bars opening before 07:00 UTC are used.
- SS-6 Sweep: window bars opening 07:00 to 09:45 UTC. Upper sweep bar = first window bar with close < AH while the highest high of the window up to and including that bar is > AH (a bar that closes above AH is
  not a sweep bar; the first later bar that closes back below AH is). E = highest high of the window through that bar. Sell at the next bar's open (the 10:00 bar open after a 09:45 signal is allowed),
  stop E + 0.25 A. Mirror for buys. First signal of the day, whichever side comes first; if both sides qualify at the same bar: no signal, counted. A missing next bar: no signal, counted.
- SS-7 Exits: OPP target AL (short) / AH (long); MID the middle of the range; 2R of the floored stop distance. A target not on the profit side of the fill: skipped by the kernel (status logged). Still open:
  closed at the open of the 20:00 UTC bar (or the last bar of the day if there is none). For the phantom the targets are those of the range shifted by 0.5 W in the swept direction.
- SS-8 WITH/AGAINST: side x state; WITH = upper sweep sold in a down state / lower sweep bought in an up state; AGAINST = opposite; ALL = every signal, state 0 included.
- SS-9 Phantom (PH): the swept edge is AH + 0.5 W (AL - 0.5 W), sweep rule applied to that level, W >= 2 A condition on the real range. Test: the phantom signals equal the real rule run on a series where the range is shifted.
- SS-10 TIME control: on days with a valid Asian range and an up / down state, entry at the open of the 08:00 UTC bar, side = state (WITH) or against it, stop 0.5 W from the fill, target 2R, closed at the 20:00 bar.
  The 08:00 bar entry uses the state and A of the 07:45 bar.
- SS-11 "Effect" rule (reported beside the survivor rule): a sweep definition is called an effect where its mean R is above the mean R of its phantom twin and above TIME-WITH (for WITH/ALL/AGAINST the same
  TIME-WITH comparator, WITH-2R against TIME-WITH, all in the same cell) in both part A and part B. Reported as a table; it does not change the survivor count.
- SS-12 Descriptive extras of s3af (not counted): share of days with a signal (days with a valid range), share of signals whose trade direction agrees with the trend (WITH), share reaching the middle / the
  opposite side before the protective stop (real vs phantom; computed on the signal's own stop, from the entry bar to the forced exit).
- SS-13 s3ah unit. All index CFDs of the cost map were listed with cash-session time zone before the run (`ib_instruments.txt`). Included = cash session of one of the two named kinds AND the instrument is a
  member of the harness M15 index cell (M15 history in discovery, within the 15% cost rule): US30, NAS100, US2000 (09:30-16:00 New York), FRA40 (09:00-17:30, Frankfurt time; Paris trades the same hours). Not
  included, with reason in the list: GER40 and US500 (no M15 history in discovery), UK100 (London hours, outside the two kinds, and outside the cost rule), EUSTX50, SPA35, NETH25, SWI20 (outside the cost rule).
  The unit has 4 instruments (a named unit, exempt from the 5-instrument rule). Part boundary = that of the harness M15 index cell (track long: 2013-01-01 if the cell's share of bars before it lies in 40-80%, else the quantile rule).
- SS-14 s3ah sessions. Session = a local weekday date on which the first bar of the cash session opens exactly at the cash open and the first five M15 bars follow without a gap. IBH/IBL = highest high / lowest low
  of the first four bars, c = close of the fourth bar; c = IBM or IBW = 0: no trade. NARROW = IBW < 0.58 x the mean IBW of the previous 20 sessions of the instrument (sessions with fewer than 20 previous sessions: not
  NARROW and not "wide", so excluded from the non-NARROW definitions). "Not NARROW (6)" = filter WIDE. Signals at the fourth bar's close, entries from the fifth bar.
- SS-15 IB-HALF: market at the next open; target IBH (UP) / IBL (DOWN), stop IBL / IBH, skipped when the fill is not below IBH (kernel target rule). IB-BREAK / IB-OTHER: stop order at IBH + 1 point (IBL - 1 point),
  valid from the fifth bar until two hours before the cash close (the last 8 M15 bars of the session are out), fills at the stop price or the open if it gaps through (ask added for longs); stop IBM; target 2R of the
  distance from the fill, or none (CLOSE). Everything open is closed at the open of the last M15 bar of the session. The floor and skip apply to the distance from the stop price.
- SS-16 First-break table: for each session (c != IBM) the first bar after the fourth in which the high exceeds IBH or the low breaks IBL until the last bar of the session; outcomes half_side, other_side, both_same_bar,
  none; shares with half_side / other_side as denominator reported both ways (denominator all sessions, and denominator sessions with a break); for all, NARROW and wide sessions, per instrument.
- SS-17 s3ag. XAUUSD H1 (loader, D-034 history start; track "recent", boundary 2020-01-01, as the H1 commodity+metal list). Entry = open of the first H1 bar at or after 18:00 New York time of date d, exit = open of the
  first H1 bar at or after 03:00 New York time of date d+1 (must exist on d+1). MON-THU: d = Monday to Thursday; SUN-THU: d = Sunday to Thursday. Stop 3 D from the fill (D = daily ATR(14), completed daily bars), R = that
  distance, no floor / skip. Long only. Bars with `ok` False (D-035 test) do not enter. The survivor rule counts the single instrument as 100% positive or 0%.
- SS-18 s3ag descriptive: mean in basis points gross (exit open - fill, fill on the ask; before commission) and net (also commission, in basis points of the fill), by New York weekday of the entry and by year.
  Rollover: 18:00 New York = 01:00 server time and 03:00 New York = 10:00 server time all year, so the window lies inside one server day and does not contain the server midnight; reported as the measured
  share of trades with nights >= 1 (expected 0), plus the time-of-day of entry / exit in server time.
- SS-19 Cost per trade in R = (spread at the entry for longs / at the exit for shorts + commission) / R. Share open at rollover = nights >= 1 (a server midnight between entry and exit). Zero-cost: spreads and commission 0.
- SS-20 Random benchmark (part-A passers, 500 sets, SEED 20261207): random market entries at any eligible bar, long share of the definition, stop distance, target distance (A; none where the definition has none) and
  holding length (bars, closed at the last bar of the length) drawn jointly from the realised trades of the definition in the cell, same kernel, percentiles as stage 3.
- SS-21 s3al. The Federal Reserve's calendar must come from federalreserve.gov by the web-fetch tool. The host is not reachable from this environment (ENOTFOUND, outside the allowed network domains). The
  section is skipped as the addendum says and logged in `open_issues.md`; nothing was worked around, no dates typed from memory, no calendar file written, no run, no registry row.

- SS-22 s3ag data range, found by the smoke run before the real run (not a result): XAUUSD is a long-track instrument, so the loader's discovery cut ends 2018-12-31 (H1 history from 2016-01-04). The addendum's
  part B (2020-01-01 to 2021-12-31) has no bars: the run uses the boundary as written (2020-01-01), part B is empty, the survivor rule cannot be met (part B n = 0 < 60), and the section can only describe part A (2016-2018).
  I did not change the boundary (a changed boundary would be a new logged variant); the lead decides whether a variant with the long-track boundary (2013-01-01) is wanted.

## Verification
- `research/tests/test_p3_sessions.py`, 14 tests passing before any real run: a known daylight-saving week (US 14 March 2021, Europe 28 March 2021) maps to the right UTC and New York / Frankfurt times; the Asian range
  uses only bars before 07:00 UTC and needs 20 of 28 bars; sweep signal, stop and targets by hand, ignored narrow days; mirror of the lower sweep and first signal of the day; phantom equals the real rule on a
  shifted series; each exit (target, stop, gap, time at the open); stop entry fill / expiry / protective stop; the kernel equals the stage-3 kernel for market entries; mirror symmetry of s3af trades; twin-series
  no look-ahead (truncated and garbage-after series) for the s3af signals; IB sessions across the US / European switch weeks; IB definitions (entries, stops, targets); IB mirror and twin; overnight entries and
  exits across the US spring switch.
- Smoke runs of all three sections on scratch folders before the real runs (--limit); registry rows checked: 21 comma-separated fields, in the stage registries and the three summary rows.
- Not verified: no external source for the numbers (the source figures 77% / 74% of the first-break share are not reproduced from a file); readings SS-6, SS-11, SS-14, SS-15 are my reading of the text; the s3ah
  random benchmark and the s3ag bps tables were not run on a part-B-capable sample.

## Runs
- s3af P3-0140 (80 definitions, registry `reports/registry_stage3af.csv.gz`, summary row `LSW-S3AF:P3-0140`); s3ah P3-0141 (8 definitions, `registry_stage3ah.csv.gz`, `IBO-S3AH:P3-0141`);
  s3ag P3-0142 (2 definitions, `registry_stage3ag.csv.gz`, `GOV-S3AG:P3-0142`). s3al: skipped (open_issues.md OI-S1). Tables in `tables/`.

## Lead's check of run P3-0142 (gold overnight), 2026-12-04

Descriptive, not counted, discovery data through the common loader
(`diag/gold_hours.py`, `diag/gold_m15_reopen.py`; tables `diag_gold_hours_P3-0142.csv`,
`diag_m15_reopen_P3-0142.csv`).

- XAUUSD H1 2016–2018, mean open-to-next-open return by server hour: the first hour after the
  daily break (01:00) +4.64 bp (t 10.2; +5.1, +4.0, +4.8 bp in the three years); the last hour
  before the break (23:00, to the reopening) −2.99 bp (t −6.6); hours 02:00–09:00 together
  +1.73 bp. Of the 6.4 bp gross of the tested window, 4.6 bp come from the first hour.
- XAUUSD M15 2017–2018: from the last bar before the break to the reopening −2.49 bp
  (t −8.4); the first 15 minutes after the reopening +3.96 bp (t 9.8); the next three
  quarter-hours +0.60, +0.41, −0.43 bp. XAGUSD: −12.29 bp (t −19.0) across the break, +11.62 bp
  (t 15.4) in the first 15 minutes.
- The bars are bid prices. The bid falls into the break and comes back in the first minutes
  after it, more in silver than in gold: the pattern of a spread that is wide at the
  reopening. The cost model charges the hourly mean spread (0.14 for gold at 01:00), so a
  buy at the first open after the break is booked several basis points better than it can be
  filled. The part-A pass of P3-0142 is this artefact (issue I-029), not an effect to trade.
