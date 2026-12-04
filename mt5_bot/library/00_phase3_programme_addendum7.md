# Phase 3 programme — addendum 7

**Status: FROZEN 2026-12-04, written before anything in it is built or run, and before any
result of §3an exists.** Adds a section to `00_phase3_programme.md` (v1.33, SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) without changing that
file or addendum 5. Everything in the programme applies: discovery data only, the common
loader with its rules, the cost model, the survivor rule of §3c with the random benchmark
for anything that passes part A, counting toward N, rule D-074.

## 3ap. Volume in the last 15 minutes of the session and the next session (owner instruction O-044)

**The owner's correction to §3an, in his words:** in cocoa the spike should be looked for in
the last 15-minute candles, not in the last two hours; with an exact rule for the entry at
the open, a buffer for the stop and an exit the next day. §3an stays as frozen (its window
leaves the last bar out); this section is the owner's version.

**Data and sessions.** M15 bars; sessions by the clock rule of §3am. The last M15 bar of a
session holds the last 15 minutes; its tick volume is the sum of the 1-minute volumes of
those minutes. D = ATR(14) of completed daily bars.

**Signal.** LAST = the last M15 bar of the session. RV = its tick volume ÷ the median tick
volume of the last bar of the previous 20 used sessions (all 20 needed). Direction: up when
LAST closes above its open with a body of at least 10% of its range, down in the mirror
case, otherwise no signal. Volume classes: ANY (no volume condition: the control), RV at
least 1.5, at least 2, at least 3.

**Trade**, in the direction of LAST, in the next session:
- entry OPEN: at the open of the first M15 bar of the next session (the owner's rule);
  entry OPEN2: at the open of its second M15 bar (rule D-074: a pass with OPEN counts only if
  OPEN2 passes as well);
- stop buffer: 0.5 D or 1 D from the entry;
- exit: at the open of the last M15 bar of that session. No target.
4 volume classes × 2 entries × 2 stops = 16 definitions per unit.

**Units:** the three cells of §3am (commodity+metal, soft commodities, indices) and cocoa
alone as a unit of one instrument (part boundary of the commodity+metal list; the
instrument-share condition is met by the single instrument; with fewer than 200 trades in
part A a cocoa definition cannot meet the survivor rule and is run for sign and size).
16 × 4 = 64 definitions, counted.

**Reported with it** (part 1, descriptive, part A, and by year): the share of sessions in
each volume class; the usual volume of the last bar against the rest of the session; for
each class the move from the close to the next open, and the next session from its open and
from its second bar to its last bar, as the share in the direction of LAST and as the mean in
D; long and short apart; cocoa and each other soft alone; cost per trade in R; results at
zero cost; share of trades held over the daily rollover (none expected). A volume class is
called an effect of the volume only where it is above the ANY control in both parts. Because
of issue I-029 the direction of LAST and the first bar of the next session carry the bid dip
around the break; OPEN2 and the zero-cost figures show how much of a result that is.
