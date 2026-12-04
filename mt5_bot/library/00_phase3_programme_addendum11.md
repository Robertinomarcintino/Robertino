# Phase 3 programme — addendum 11

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) without changing that
file or an earlier addendum. Everything in the programme applies: discovery data only, the
cost model, the survivor rule of §3c with a random benchmark for anything that passes part
A, counting toward N. Data, sessions, spike bar, direction rule DC, entry, D, part
boundaries, units and fill rules: exactly those of §3as (addendum 10), from the same code.

## 3at. What a stop, a target and a break-even stop can do after the entry at the close (owner instruction O-053)

**The owner's instruction, in his words:** "you wrote it without propper logic to be stopped
out most of the cases with loss. go deep in the logic, find mistakes and make bulletproof
logic for entries, stoplosses, break even stop loss etc." He leaves the design to the lead;
every value below is the lead's, not his.

**What is known before this section is run** (§3as, P3-0179/0180, and the owner's tester run
T-CV-1): with the swing stop on 1-minute candles the stop is about 0.2 D from the entry and
one round trip costs about 0.12 D; 70–82% of trades end at the stop; the next session closes
in the spike's direction in 53% / 50% of cocoa sessions (parts A / B). Where the spike move
is 0.15 D or more the next session went against it (softs in both parts, cocoa in part B).
**These definitions are written after those results were seen on the same data. A result
here is in-sample; a survivor would still need the confirmation period before it means
anything.**

**Part 1, description (part A first, then B; not counted).** Units: cocoa; the five softs.
Trades: entry as §3as in the direction DC ("with"), the opposite ("against"), and as
controls always long and always short; held without any stop to the exit XC of §3as.
1. The loss of §3as split into its parts, per trade in D: the result without stop and
   without cost; the cost of the round trip; the difference made by each stop of §3as.
2. From the entry to XC, on the bid path, in D: the largest move in favour (MFE) and against
   (MAE): quartiles; and where the extreme falls (before the close; in the gap at the
   reopening; in the first hour; later).
3. First passage: for X and Y in {0.1, 0.2, 0.3, 0.5, 0.75, 1.0} D, the share of trades that
   reach +X before −Y, −Y before +X, or neither by XC; "with" beside "against" (if the two
   are equal the spike's direction holds no information for any stop or target), and beside
   always long / always short.
4. For each Y: the share of stops passed by the gap at the reopening, and the mean fill
   beyond the stop in D.
5. The swing stop of §3as in spreads: the share of trades whose stop distance is below 2, 3
   and 5 spreads (cost-model spread, and the bars' own spread where it is not a placeholder).

**Part 2, counted.** Entry as §3as. Exit XC unless stopped or at target.
- Stop (7): SW and SS of §3as; fixed 0.25, 0.5, 0.75, 1.0, 1.5 D from the entry.
- Target (4): none; 0.5, 1.0, 2.0 D from the entry.
- Break-even (3): none; the stop is moved to the entry fill price once a completed 1-minute
  bar has closed 0.25 D in profit; the same at 0.5 D. (Not applied when it would loosen the
  stop.)
- Side (2): with the spike; against the spike.
- Sessions (2): all; only those with a cluster move of 0.15 D or more.
- Units (2): cocoa; the five softs.
7 × 4 × 3 × 2 × 2 × 2 = 672 definitions, all counted. Within one bar a stop counts before a
target; stops of short trades are hit by the ask (bid plus the cost-model spread), targets of
long trades by the bid; a gap fills at the open. 1 R = the stop distance at the entry;
every result is also given in D so that different stops can be compared. Survivor rule of
§3c; random benchmark for part-A passers: the same sessions with a random side, same stop,
target and break-even rule. Reported: after costs and at zero cost; share ended by stop,
target, break-even stop, time; by year; long and short apart; "with" beside "against" for
every cell; the best cell of part A followed into part B beside the average of all cells.
