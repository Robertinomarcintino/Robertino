# Phase 3 programme — addendum 10

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) without changing that
file or an earlier addendum. Everything in the programme applies: discovery data only, the
cost model, the survivor rule of §3c with the random benchmark for anything that passes part
A, counting toward N. Data: the owner's 1-minute bars (`mt5bot_export_m1`, loader
`research/common/m1loader.py`, its rules string and data hash asserted in every run).

## 3as. The volume spike before the close and the next session, on 1-minute bars (owner instructions O-042, O-044, O-050, O-051)

**The owner's rule, in his words (O-051):** "around 16:50 you can see spike all the time. then
there is volume fade till end of the session and then next trading session mostly the trade
goes as ws big buys or sells session before (not always and therefore we can have stop loss
above previous session last swing high + some buffer". And O-050: the entry "is on close the
session. after spike so we know which direction big buyers or sellers steped in".

**What is known before this section is run** (P3-0175, volumes only, no prices): on cocoa,
2017–2021, the minute with the highest tick volume of the last three hours of the session is
18:48 or 18:49 server time in 62.1% of 1,123 sessions (16:48–16:49 UTC in winter, the time the
owner names); its volume is 3.8 times the median of the hour before (median over sessions).
Coffee, sugar, cotton and London sugar have the same kind of spike at their own fixed minute.
The stated reason to test: these minutes are the daily settlement window of the futures, when
large orders are executed. §3an and §3ap tested other things (15-minute bars, entry at the
next open) and are not tests of this rule.

**Definitions.** Session: bars separated by a break of at least 45 minutes
(`m1loader.sessions`); only sessions with at least 300 bars. L = the time of the session's
last bar plus one minute (the close). D = ATR(14) of completed daily bars, a daily bar being
one session of the 1-minute data.
- **Spike bar P:** the bar with the highest tick volume among the bars whose open time lies
  from L − 150 minutes to L − 20 minutes (the earliest if tied). It is known 20 minutes before
  the close. RV = its volume ÷ the median volume of the 60 bars before it.
- **Direction of the spike** (up / down; none when the difference is zero):
  DC (cluster) = close of bar P+1 minus open of bar P−1;
  DP (candle) = close minus open of bar P;
  DH (held) = close of the bar that opens at L − 3 minutes minus open of bar P−1.
- **Control** (the day, not the spike): DD = close of the bar at L − 3 minutes minus the
  session's first open.
- **Entry:** at the open of the bar that opens at L − 2 minutes (a market order: bought at
  the ask, sold at the bid), in the direction of the spike. If that bar does not exist, the
  next existing bar before L; none, no trade.
- **Stop** (for a short; long is the mirror), all known at the entry:
  SW: the last swing high of the session before the entry (a bar whose high is above the
  highs of the 5 bars before it and the 5 bars after it, all completed) that lies above the
  entry price, plus 0.05 D; when there is none, the session's high plus 0.05 D.
  SS: the session's high plus 0.05 D.
  SA: 0.5 D from the entry.
  A stop is filled at its price, or at the open of the bar that opens beyond it (the gap
  after the break included). 1 R = the stop distance at the entry.
- **Exit:** XC at the open of the bar at L′ − 5 minutes of the next session (L′ = that
  session's close); XO at the open of the bar 60 minutes after the next session's first bar.
  If the next session has fewer than 300 bars the trade is closed at its last bar.

**Part 1, description (part A first, then B; not counted).** Per unit, per direction rule
and for the control, in the direction given: the move, as the share in that direction and
as the mean in D with its t, of (1) the close of bar P+1 → the session's last close; (2) the
last close → the next session's first open; (3) the next session's first open → 15 minutes,
60 minutes, that session's own spike bar, its last bar; (4) the entry price → the next
session's last close. By year; long and short apart; by RV class (below 3, 3 to 6, 6 and
more); by size of the cluster move (below 0.05 D, 0.05 to 0.15 D, 0.15 D and more); how
often DC, DP, DH and DD agree, and the same moves when DC and DD disagree. Beside it the cost
of one round trip in D and in R of each stop, from the cost model and from the bars' own
spread field where it is not a placeholder. Because of issue I-029 leg (2) and the first
minutes of leg (3) carry the bid dip around the break; leg (3) is also reported from the
second bar of the next session.

**Part 2, counted.** 3 directions × 3 stops × 2 exits = 18 definitions per unit, with the
spike; the same 18 against the spike are reported, not counted (they are the mirror at zero
cost). Units: cocoa alone (the owner's market); the five soft commodities together (cocoa,
coffee, sugar, cotton, London sugar), each with its own spike bar by the rule above. 36
definitions. Part boundaries: those of §3ap for the cocoa unit and for the soft-commodity
cell. Survivor rule of §3c (a single instrument meets the instrument-share condition by
itself); random benchmark for part-A passers: entries at the same bar of random sessions
with a random side, same stop rule and exit. Reported: after costs and at zero cost, in R
and in D; nights and weekends held; Friday entries apart; by year; results without
financing and with the two treatments of §3z.

**What this is not.** The entry is 2 minutes before the close on bid bars with the cost
model's spread; the real spread near the close and at the reopening can be wider (I-029,
I-031). A positive result here is a reason to run the owner's Expert Advisor on the same
years in the Strategy Tester and compare trade by trade, not a candidate.
