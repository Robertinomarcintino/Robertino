# Phase 3 programme, addendum 12: §3au exits on the settlement-spike entry (O-058)

Frozen before anything in it is built or run. Programme v1.33 and addenda 1-11 unchanged. Discovery data only
(M1 loader, 2017-07-14 .. 2021-12-31, parts A / B as in §3as). Cost model cm-mt5-0.1. Survivor rule §3c unchanged.

## Why
Owner, O-058: "what about different exits like previous swing high\low or channel or trailing stoploss from my
indicator or whatever possible?" §3as and §3at used the stop, a time exit, fixed targets and a break-even stop only.

## Caveat, stated before the run
This is the fourth study on the same sessions. Everything is in-sample. §3at measured that the direction after the
spike is about 50/50 at zero cost and that a round trip costs about 0.12 of a normal day's range (D). An exit rule
must therefore add more than that per trade. Nothing here can become a candidate without the frozen tests on later data.

## Whose values these are
The owner named the kinds of exit. Every number below (bars, lengths, multiples, fallbacks, horizons) is the LEAD'S,
"mine, not yours". X7 is the owner's own trailing stop from his strategy CZ-3.4, used exactly as he wrote it.

## Definitions
Units: cocoa; softs (the §3as soft unit). Entry exactly as §3as: spike bar P, direction DC, entry at the open of the
M1 bar at L-2. Kind: with the spike / against the spike (mirror).
M15 bars: resampled from the M1 bars of the instrument (aligned to :00/:15/:30/:45 server time), completed bars only.
An exit decided on a completed M15 bar is executed at the open of the next M1 bar. Stops are hit inside M1 bars as in
§3at (adverse extreme first, gaps filled at the open).

Initial stop (2): SS = session extreme +0.05 D as in §3as; F100 = 1.0 D from the fill.

Exit (7):
- X1 near swing target. Long: the lowest confirmed M15 swing high (3 bars each side, confirmed before the entry) of the
  entry session and the session before it that lies above the fill by at least 0.10 D; if none, +0.5 D. Short: mirror.
- X2 far swing target. Long: the highest confirmed M15 swing high of the five sessions up to the entry that lies above
  the fill; if none, +1.0 D. Short: mirror.
- X3 channel 20. Long leaves when an M15 bar closes below the lowest low of the 20 M15 bars before it. Short: mirror.
- X4 channel 40. As X3 with 40 bars.
- X5 trail 2.0. Stop = highest M15 close since the entry - 2.0 x ATR14(M15), never loosened, from the first completed
  M15 bar after the entry. Short: mirror.
- X6 trail 3.0. As X5 with 3.0.
- X7 the owner's 5-stage structural trailing stop of CZ-3.4 (stages as in his source, constants unchanged, adds off),
  run on M15 bars from the entry with the existing port `research/p3_cz34/`. If the trail cannot be separated from his
  entry logic without changing it, X7 is NOT run, the reason is logged, and the count is reduced accordingly.

Horizon (2): H1 = position closed 5 minutes before the next session's close at the latest; H3 = 5 minutes before the
close of the third session after the entry at the latest. Overnight financing as in the cost model for every night held.

Counted definitions: 2 units x 2 kinds x 2 stops x 7 exits x 2 horizons = 112 (96 if X7 is not run).

## Reported
Per definition, parts A and B: n, mean R and mean D after costs and at zero cost, win rate, weekly t, share of exits by
kind (stop, target, channel, trail, time), mean holding time. Summary per exit family against the §3at baseline
(same stop, no target, time exit). Random-side benchmark only if a definition passes part A. Negatives in full.
