# Phase 3 programme — addendum 2

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c, counting toward N.

## 3ae. Sloped structures: channels, ranges, triangles and wedges; break, retest and trading inside from line to line (owner instructions O-014 to O-017; listed as never tested)

**Why.** Tested so far: flags, double bottoms, head and shoulders, break and retest of
horizontal levels, support bounce. Never tested: structures bounded by two sloped lines, and
trading inside them from one line to the other.

**Detection, from closed bars only.** Swing high: a bar whose high is the highest of the 3
bars before and the 3 bars after it (known 3 bars later); swing low: mirror. A structure is
formed by the last two confirmed swing highs and the last two confirmed swing lows when they
alternate (high, low, high, low or low, high, low, high), the first of the four is 20 to 120
bars before the bar at which the fourth is confirmed, and the close of that bar lies between
the two lines. Upper line: through the two highs; lower line: through the two lows; both are
extended forward. A = ATR(14) at the confirmation bar. S = bars from the first to the last
of the four pivots. u and l = the rise of the upper and of the lower line over S bars, in A.
W0 and W1 = distance between the lines at the first and at the last pivot; r = W1 ÷ W0.
Structures with W1 below 1 A are ignored.

**Classes** (each structure gets exactly one, or none):
- CH-UP: u > 1, l > 1, 0.75 ≤ r ≤ 1.33. CH-DN: u < −1, l < −1, same r.
- RANGE: |u| ≤ 1, |l| ≤ 1, 0.75 ≤ r ≤ 1.33.
- TRI-SYM: u < −1, l > 1, r < 0.6. TRI-ASC: |u| ≤ 1, l > 1, r < 0.75. TRI-DESC: u < −1,
  |l| ≤ 1, r < 0.75.
- WEDGE-UP: u > 1, l > 1, r < 0.6. WEDGE-DN: u < −1, l < −1, r < 0.6.

**Life.** A structure is live from its confirmation bar until the first of: a close beyond a
line by 0.25 A or more (the break); S bars have passed; the lines cross. One live structure
per instrument: a newer one replaces an older one only after the older has ended.

**Part 1, descriptive (part A only, not counted).** Per class, timeframe and instrument
class: structures per instrument-year; share that end by a break up, a break down, by time;
after a break, the share that reaches the measured move (W1 from the line) before closing
back inside the structure, against a control (after closes beyond the 20-bar high or low by
0.25 A, the share that goes on by the same number of A before closing back by 0.25 A); while
live, the share of line touches that are followed by a move to the middle and to the opposite
line before a close beyond the touched line by 0.25 A.

**Part 2, counted.** Per class, five trades (described for the upper side or long; mirrored):
- BREAK-2R and BREAK-W: after the break bar, enter at the next open in the direction of the
  break; stop 0.75 A back inside the broken line (line value at the break bar); target 2 R, or
  the measured move W1 from the line.
- RETEST-W: after a break, a limit order at the broken line (its value at the break bar),
  valid 16 bars; stop 0.75 A beyond the line on the inside; target the measured move.
- IN-OPP and IN-MID (trading inside): while the structure is live, a bar whose low comes
  within 0.1 A of the lower line (or below it) and that closes above the line: buy at the
  next open; stop 0.5 A below the line (value at that bar); target the opposite line (value at
  the entry bar) or the middle between the lines. Mirror at the upper line.
Every trade is closed after at most S bars. Kernel floor and skip as in every stage.
8 classes × 5 trades = 40 definitions per cell, on the H1, H4 and D1 cells of the harness and
the commodity+metal cells of H1 and H4 (the list files of §3z). Counted toward N; survivor
rule of §3c with the random benchmark. Reported with it: break direction by class against
the folklore (rising wedge down, ascending triangle up, and so on); long and short; by
instrument class; cost per trade in R; share of trades open at the daily rollover.
