# Phase 3 programme — addendum 4

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c with the random
benchmark for anything that passes part A, counting toward N, rule D-074.

## 3am. Closing candle, opening candle and the direction of the session; and "use it while it works" (owner instruction O-040)

**The owner's observation, in his words:** bearish candles at the close are mostly followed by
a bearish opening candle the next day, and the session then continues that way; look at 15,
30 and 45 minutes; test the long history and a short recent window, because something that
works only in the current period could still be used while it works. The chart sent with
the instruction lies in the sealed period and is not used (I-026).

**Data.** M15 bars; 30- and 45-minute candles are built from them (k = 1, 2, 3 bars).
A = ATR(14) of M15 at the last closed bar; D = ATR(14) of completed daily bars.

**Sessions.** Per instrument and calendar year: the session open = the server time of day at
which a trading break of at least 45 minutes most often ends; the session close = the time of
the last bar before that break. A session is used when its first M15 bar, its last M15 bar
and at least 80% of the M15 bars between them exist, and the same holds for the session
before it. Instruments without such a daily break are not part of this section.

**Candles.** OP(k), the opening candle = the first k M15 bars of the session taken as one
candle. CL(k), the closing candle = the last k M15 bars of the previous session. A candle is
UP when its close is above its open and its body is at least 10% of its range, DOWN in the
mirror case, otherwise NEUTRAL. PS = the direction of the whole previous session (its last
close against its first open). Because of issue I-029 (the bid dips around the break), part 1
also reports every figure with OP taken from the bars after the first M15 bar and CL from the
bars before the last one.

**Cells** (M15): the commodity+metal list of §3x; the M15 index cell of the harness; and the
soft commodities of that list as a cell of their own (cocoa, coffee, cotton and the two
sugars: the owner's example; its boundary is the one of the commodity+metal list). The softs
appear in two cells; both are counted.

**Part 1, descriptive (part A only, not counted).** Per k, cell and instrument, and by year:
- the share of UP and DOWN among opening candles and among closing candles;
- how often OP has the direction of CL, against what the two shares alone would give;
- REST = from the open of bar k+1 of the session to the open of its last M15 bar: how often
  REST has the direction of OP, and the mean REST in D in the direction of OP, for all
  sessions; for sessions where CL and OP agree; where they disagree; where PS, CL and OP all
  agree.

**Part 2, counted.** Entry at the open of M15 bar k+1 of the session. No target. Exit at the
open of the last M15 bar of the session. Stop: SO = the far end of the opening candle plus
0.1 A, or SD = 0.5 D from the entry.
- OPEN-F: in the direction of OP.
- AGREE-F: only when CL(k) and OP(k) have the same direction; in that direction.
- DISAGREE-F: only when they are opposite; in the direction of OP.
- AGREE3-F: only when PS, CL(k) and OP(k) all have the same direction; in that direction.
- CL-F: in the direction of CL(k), whatever the opening candle does; entry at the open of the
  second M15 bar of the session (D-074); stop SD.
Four rules × 3 k × 2 stops = 24, plus CL-F × 3 k = 3: 27 definitions per cell, 81 in all.
Long and short together; reported apart. Reported with it: each instrument alone (information,
not a tested definition), cost per trade in R, results at zero cost. Under D-074 a part-A
passer is also run with the exit one M15 bar earlier.

**Part 3, counted: does a rule that worked lately go on working?** Units = each instrument
of a cell with each of the 27 definitions. At the start of every calendar half-year, from
the first one with 12 months of trades behind it:
- W12: the units with at least 30 trades in the 12 months before, a mean R above zero and a
  t of the trade results of at least 2 are chosen and traded for the following six months.
- W6: the same with the 6 months before and at least 20 trades.
RECENT-W12 and RECENT-W6 = all trades of chosen units in their following six months, pooled
per cell. REST-W12 and REST-W6 = the trades of the units not chosen, in the same six months
(the comparison). Four definitions per cell, 12 in all, judged by the survivor rule on the
pooled trades with the cell's part boundary. Reported with it: the number of units chosen
at each date against the number expected by chance; the share of chosen units whose
following six months are positive against the same share of the units not chosen; the mean
R of chosen and not chosen units per half-year.

81 + 12 = 93 definitions.
