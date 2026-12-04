# Phase 3 programme — addendum 5

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds a section
to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c with the random
benchmark for anything that passes part A, counting toward N, rule D-074.

## 3an. Volume spikes inside the session and the direction of the next session (owner instruction O-042)

**The owner's observation, in his words:** spikes in the volume of candles suggest the next
day's direction; large traders may be buying before the next day's open; he looks at
1-minute charts. The charts sent with the instruction lie in the sealed period and are not
used (I-026). The project holds no 1-minute bars; this section tests the idea on 15-minute
bars. Volume here is tick volume (the number of price changes in the bar), the only volume
the broker gives for these markets.

**Data and sessions.** M15 bars. Sessions by the clock rule of §3am (session open and close
per instrument and calendar year; a session is used when its first bar, its last bar and at
least 80% of the bars between exist). A = ATR(14) of M15; D = ATR(14) of completed daily bars.

**Relative volume.** RV of a bar = its tick volume ÷ the median tick volume of the bars at
the same clock time in the previous 20 used sessions (all 20 needed). This removes the usual
shape of the day (busy open, quiet middle).

**Window.** LATE = the last eight M15 bars of the session without the very last one (seven
bars: the last two hours, away from the break, I-029). BODY = every bar from the fifth bar
of the session to the bar before the last one.

**Spike.** The bar with the highest RV in the window, when its RV is at least the threshold:
2, 3 or 5. One spike per session and definition.

**Direction of the spike.** BAR: up when the spike bar closes above its open with a body of
at least 10% of its range, down in the mirror case, otherwise no signal. AFTER: the sign of
the move from the spike bar's open to the open of the session's last bar (what price did
from the spike to the close); no signal when that move is below 0.1 A.

**Cells** (M15): the commodity+metal list of §3x, the M15 index cell of the harness, and the
soft commodities of that list as their own cell, as in §3am.

**Part 1, descriptive (part A only, not counted).** Per cell, window, threshold and direction
rule, per instrument, and by year: how many sessions have a spike; at which clock time the
spikes fall; the overnight move (from the open of the session's last bar to the open of the
second bar of the next session) and the next session's move (from the open of its second bar
to the open of its last bar), each as the share in the direction of the spike and as the
mean in D in that direction. Control: the same figures for sessions whose highest RV in the
window is below 1.5, with the direction taken from that bar in the same way.

**Part 2, counted.** In the direction of the spike:
- OVN: entry at the open of the session's last bar but one (one bar away from the break,
  D-074); exit at the open of the last bar of the next session; stop 1 D.
- NXT: entry at the open of the second bar of the next session; exit at the open of that
  session's last bar; stop 0.5 D.
No target. 2 windows × 3 thresholds × 2 direction rules × 2 trades = 24 definitions per cell.
Control, counted: the same four trades (2 direction rules × 2 trades) per window for the
sessions whose highest RV in the window is below 1.5: 8 per cell. 32 per cell, 96 in all.
Long and short together, reported apart; each instrument alone (information); cost per trade
in R; results at zero cost; share of trades held over the daily rollover (financing is not
charged by the kernel, I-018 and I-027). A spike definition is called an effect of the
volume only where it is above its control in both parts.
