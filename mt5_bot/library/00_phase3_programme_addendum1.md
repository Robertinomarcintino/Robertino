# Phase 3 programme — addendum 1

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** This file adds
sections to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file, because modules that are running assert its hash. Everything in
the programme applies here: discovery data only, the common loader with its rules, the cost
model, the survivor rule of §3c, counting toward N.

## 3ac. Time-of-day drift on indices, commodities and metals (owner instructions O-037 and O-038; knowledge-report shortlist)

**Why.** The owner asks for intraday trades without overnight fees, on indices and
commodities. Never tested here: whether these markets drift in one direction in a fixed part
of the day (the overnight drift of share indices and the session pattern of gold are
described in the literature the knowledge report lists; not verified against the sources).
Hour-of-day states were mined for forex and indices in §3a; commodities and metals never,
and a plain hold over a session segment never.

**Segments**, UTC (server time converted as in `p3_windows`), on H1 bars: ASIA 00:00–06:59,
EUROPE 07:00–12:59, US 13:00–19:59, LATE 20:00 to the first bar at or after 00:00 of the next
trading day (this one holds through the daily break and, on Friday, the weekend). A segment
trade enters at the open of the segment's first bar and leaves at the open of the next
segment's first bar. A day on which the segment has fewer than half of its usual bars is
skipped for that segment. D = ATR(14) of completed daily bars.

**Universe.** The index cell of the harness on H1 and the commodity+metal cell on H1
(instrument list written to a file before the run, SHA-256 in the run record; boundary as in
§3z).

**Part 1, descriptive (part A only, not counted).** Per instrument, per class: mean segment
return in D and in %, weekly t, share of days positive; by day of week; by year; the
round-trip cost (spread at the entry and exit hour, commission) in D beside it. Number of
instrument × segment cells looked at, and how many exceed t 2 and t 3 against chance.
Selection rule fixed here: an instrument × segment × side is carried forward only if in part
A its mean exceeds twice its round-trip cost, its weekly t is at least 3, and it is positive
in at least 60% of the part-A calendar years (at least 3 years). Each carried-forward item is
written into the run log as a counted single-instrument test before its part B is read, once.

**Part 2, counted.** Per cell: segment (4) × side (long, short) × filter (none; only with the
daily trend state TA of §3z) = 16 definitions; 32 in all. Stop 1 D from the entry (the risk
unit), exit at the segment end, one trade per instrument, day and segment. Screening kernel
with costs; survivor rule of §3c; random benchmark = entries at random hours of the same
instruments with the same holding length and stop. Reported with it: by instrument, by year,
long and short, cost per trade in R, and for LATE the result without financing and with
today's swap table (I-027).

## 3ad. The two rule survivors of the stop audit on cleaned share data (issue I-025)

The two definitions that the survivor rule passed in run P3-0050 (long, US shares, 2020–2021)
were run before the loader cut unadjusted share splits (D-056). They are run again exactly
as defined, on the loader rules now in force, in their own cells, once; counted as 2 new
variants (suffix `-v5`). Reported: part A and part B as before and now, the random benchmark,
and whether the survivor rule still passes them. Whatever the outcome, neither is a candidate
(not better than random entries in P3-0050).
