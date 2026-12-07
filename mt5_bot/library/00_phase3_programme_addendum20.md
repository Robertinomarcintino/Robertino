# Phase 3 programme, addendum 20: §3ba entry at the settlement spike by the colour of its candle, held within the session (O-213, O-214)

Frozen before anything in it is built or run. Programme v1.33 (SHA-256
`38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) and addenda 1-19 unchanged. Discovery data only
(the owner's 1-minute bars, `mt5bot_export_m1`, loader `research/common/m1loader.py`, 2017-07-14 .. 2021-12-31,
parts A / B as in §3as: boundary 2020-01-01). Cost model cm-mt5-0.1, financing for every night held. Survivor rule
§3c unchanged. Unit: cocoa alone (the owner names cocoa only).

## Why
Owner, O-213: "I want to inspect one technique as well. pure intraday for cocoa. yo ucan run this now to see if it has
an edge. On 1m candles, as you see I enter the trade on 16:49 approx when there is a spike and i entered in direction
of the colour of the candle. no stop loss. hold during session and till the point we reach some structural shift or
or support, resistance zones." Owner, O-214: "I went manually as far as i can and it looks like there is always
pattern and mostly its profitable. possible with fixed stop loss around 2.2%".

The four pictures sent with O-213 show 12 to 20 November 2026, inside the sealed period. Nothing in this addendum is
taken from them (run log I-026): the definitions come from his words and, where his words are silent, from the lead's
values marked LEAD'S below. He has been shown these values and asked for his own (message of 2026-12-07).

## Caveat, stated before the run
This is the fifth study on the same cocoa sessions (§3ap, §3as, §3at, §3au before it); everything is in-sample.
Already logged (P3-0179, description): from the close of the minute after the spike candle to the session's last
close, price followed the colour of the spike candle in 50.5% of 566 sessions (part A) and 50.1% of 487 (part B),
mean +0.006 D and -0.001 D (D = ATR(14) of daily sessions); a round trip costs about 0.12 D. §3as to §3au entered
two minutes before the close and held into the next session; none entered at the spike itself, none ran without a
stop, none used a stop in percent, none left at a structure break or a zone. Those are what this section adds.
A result of this section is a result of the definitions below, not of the owner's discretionary trading, and is
reported as a test of HIS rule only for the rows whose LEAD'S values he has confirmed.

## Definitions
Session, its close L and D as in §3as (bars separated by a break of at least 45 minutes; sessions with at least 300
bars; D = ATR(14) of completed daily sessions). Times are server times of the bars. The settlement window of the
cocoa future is fixed on the exchange's clock; it is the owner's "16:49 approx" on his clock. On these bars it is
not always at the same server minute (P3-0200, bar times and tick volumes only, no prices, 1,113 sessions): in the
920 sessions whose first bar opens at 11:45 the busiest minute of 18:30 to 20:10 is 18:48 or 18:49 in 725 and never
19:48 or 19:49; in the 146 sessions whose first bar opens at 12:45 (the winter of 2017/18 and the weeks of spring
and autumn in which clocks change on different dates) it is 19:48 or 19:49 in 80 and 18:48 or 18:49 in 9. The
session's last bar is 20:29 in 1,084 of the 1,113 sessions, of both kinds. So the window is taken from the session's
first bar, which is known when the session opens.

- **Spike candle P** (LEAD'S window and size): the window is the bars whose open time is from 18:44 to 18:54; in a
  session whose first bar opens from 12:30 to 13:29 it is one hour later, 19:44 to 19:54. P = the bar of the window
  with the highest tick volume (the earliest if tied). RV = its volume ÷ the median volume of the 60 bars before it.
  "When there is a spike": G2 = RV at least 2; G4 = RV at least 4. A session without such a bar gives no trade.
- **Direction** (owner's): the colour of P. Close above open = buy, close below open = sell, equal = no trade.
- **Entry** (owner's rule of O-201 for every entry: at the close of the candle on which the signal is painted): at
  the close of P; a buy pays the ask (close plus the cost model's spread at that time), a sell gets the bid close.
  Reported beside every row: the distance from that close to the open of the next bar.
- **Stop:** SN = none (owner's, O-213). SF = 2.2% of the entry price (owner's, O-214), filled at its price or at
  the open of a bar that opens beyond it. 1 R = 2.2% of the entry price in BOTH cases (LEAD'S unit, so that the rows
  with and without the stop can be compared); every result is also given in percent of price and in D.
- **Structure exit** (owner's words "structural shift"; the rules are LEAD'S):
  X0 = none.
  X1 = on the 1-minute bars: for a buy, a bar closes below the last confirmed swing low; for a sell, above the last
  confirmed swing high. Swing low = a bar whose low is below the lows of the 5 bars before it and the 5 bars after
  it, all completed (as §3as); the last one confirmed before the current bar, whether it formed before or after the
  entry. Exit at that bar's close.
  X15 = the same on 15-minute bars built from the 1-minute bars (bars start on the quarter hour; a swing needs 2 bars
  on each side). Exit at the close of the 15-minute bar.
- **Zone exit** (owner's words "support, resistance zones"; the rule is LEAD'S):
  Z0 = none.
  Z1 = the levels known at the entry: the previous session's high and low, and the current session's high and low
  before P. For a buy the lowest of these that lies above the entry price, for a sell the highest that lies below
  it; none, no zone exit. Exit when a bar reaches the level, filled at the level (a bar that opens beyond it: at its
  open).
- **Horizon** (owner's words "hold during session"; two readings, LEAD'S):
  H1 = the close of the last bar of the same session. H2 = the close of the last bar of the next session (a next
  session with fewer than 300 bars: its last bar).
- Inside one bar: stop before zone exit; a structure exit acts at the bar's close. One trade per session.

## Part 1, description (not counted; part A first, then B)
(a) Check of the window: the share of sessions whose busiest bar between 18:30 and 20:10 lies inside the session's
window, by year and by month of the year, and the minute of P. (b) After P, in the direction of its colour: the
move to 5, 15, 30 and 60 minutes later, to
the session's last close and to the next session's last close, as the share that follows and as the mean in percent
of price and in D with its t; by year, by side, by RV class (2 to 4, 4 to 8, 8 and more), by the size of P's body
in D. (c) Without any stop: the largest move against the trade and for it until H1 and until H2, quartiles in
percent, and the share of trades in which 2.2% against is reached. (d) The cost of one round trip in percent, in D
and in R.

## Part 2, counted
2 spike sizes × 2 stops × 3 structure exits × 2 zone exits × 2 horizons = **48 definitions**, with the colour of P.
The same 48 against the colour are reported, not counted. Survivor rule of §3c (a single instrument meets the
instrument-share condition by itself); random benchmark for part-A passers: the same sessions and the same entry
bar with a random side, same stop and exits. Reported per definition: trades, win rate, mean R with t, after costs
and at zero cost, in percent and in D, parts A and B, by year, nights held, the largest loss of a single trade (the
rows without a stop have no limit on it), and the result without the 5 largest wins.

## What this is not
A person at the screen reads structure and zones with judgement; the rules above are one mechanical reading. When
the owner gives his own reading, it is a new section with new rows. Bid bars with the cost model's spread: the real
spread inside the settlement minute can be wider (I-029, I-031). A positive row here is a reason to continue on the
later periods and in the tester, not a candidate.
