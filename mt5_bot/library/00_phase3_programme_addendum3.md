# Phase 3 programme — addendum 3

**Status: FROZEN 2026-12-04, written before anything in it is built or run.** Adds sections
to `00_phase3_programme.md` (v1.33, SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`)
without changing that file. Everything in the programme applies: discovery data only, the
common loader with its rules, the cost model, the survivor rule of §3c with the random
benchmark for anything that passes part A, counting toward N.

Source of the ideas: the shortlist of `reports/Trading setups context and arbitrage.md`
(items 1, 2, 3, 5, 6, 7, 8; item 4 was §3ae), in the order of the owner's instruction O-038
(indices, commodities and metals first; trade with the trend). Every number marked "ours" is
a free choice fixed here.

**Common to all sections.**
- A = ATR(14) of the chart timeframe at the last closed bar. D = ATR(14) of completed daily
  bars. Daily trend = state TA of §3z (close above EMA50 and EMA50 above its value ten daily
  bars earlier: up; mirror: down), from the last daily bar that closed before the chart bar
  opened.
- Times are given in UTC or in New York time (time-zone database, daylight saving included)
  and converted to server time with the conversion used in §3ac. "The bar at hh:mm" = the bar
  that opens at that time.
- A cell with fewer than 5 instruments with history is not run and not counted (as in §3ae),
  except the named units of §3ag, §3ah and §3al, which use the instruments named there.
- One position per instrument and definition. Kernel floor and skip as in every stage.
- Every section reports with its result: long and short apart, cost per trade in R, the share
  of trades open at the daily rollover, and results at zero cost.

## 3af. London sweep of the Asian range, with and against the daily trend (shortlist item 2)

M15. Cells: the M15 cells of the harness of the classes fx_major_minor, fx_cross and index,
and the M15 commodity+metal list of §3x (`research/p3_gaps/m15_commodity_metal_group.txt`).

**Range.** Per UTC day, Monday to Friday: AH and AL = highest high and lowest low of the bars
from 00:00 to 06:45 UTC (at least 20 of the 28 present); W = AH − AL; A taken at the last of
these bars. Days with W below 2 A are ignored (ours).

**Signal.** London window = the bars from 07:00 to 09:45 UTC. Upper sweep: the first bar of
the window that closes below AH when that bar or an earlier bar of the window has traded
above AH. E = the highest high of the window up to and including that bar. Sell at the next
bar's open; stop E + 0.25 A. Lower sweep: mirror (buy). Only the first signal of the day per
instrument, whichever side comes first.

**Exits.** OPP: target the opposite side of the range (AL for a short). MID: the middle of the
range. 2R. A trade whose target is not on the profit side of its entry is skipped. Everything
still open is closed at the open of the 20:00 UTC bar.

**Trend filter.** WITH: the trade is in the direction of the daily trend (upper sweep sold in
a down state, lower sweep bought in an up state). AGAINST: the opposite. ALL: every signal.

**Controls, counted.**
- PH, phantom edge: the same rules with the swept edge moved outward by 0.5 W (AH + 0.5 W for
  the upper side, AL − 0.5 W for the lower side) and the targets taken from the range shifted
  by the same amount. Three filters × three exits.
- TIME: on days with an up or a down state, enter at the open of the 08:00 UTC bar, WITH or
  AGAINST the trend; stop 0.5 W away; target 2 R; closed at the 20:00 UTC bar.

Real 9 + phantom 9 + time 2 = 20 definitions per cell. Judged by the survivor rule. Reported
beside it: each real definition against its phantom twin and WITH-2R against TIME-WITH; the
sweep is called an effect only where the real definition is above both controls in both
parts. Also: share of days with a signal; share of signals whose trade direction agrees with
the daily trend; share reaching the middle and the opposite side, real against phantom.

## 3ag. Gold overnight session, as the source gives it (shortlist item 1)

XAUUSD, H1, one unit of one instrument. Buy at the open of the first H1 bar at or after
18:00 New York time; sell at the open of the first H1 bar at or after 03:00 New York time of
the next day. Protective stop 3 D below the entry (ours; the source has none); R = that
distance. Two definitions: MON-THU (entries on New York Monday to Thursday, the source) and
SUN-THU. Part A to 2019-12-31, part B 2020-01-01 to 2021-12-31 (the boundary of the H1
commodity+metal list). Survivor rule with the instrument-share condition met by the single
instrument. Reported with it: the mean in basis points gross and net, by weekday and by year,
and whether the holding window crosses the daily rollover.

## 3ah. Index cash open: the first hour's range and which half price sits in (shortlist item 6)

M15. One unit: the index CFDs on United States cash indices (cash session 09:30 to 16:00 New
York time) and on European cash indices (09:00 to 17:30 Frankfurt time), each with its own
session. The module lists the instruments from the symbol specifications before the run and
saves the list; part boundary as the harness M15 index cell.

IB = the first four M15 bars of the cash session: IBH, IBL, middle IBM, width IBW. c = the
close of the fourth bar. UP if c > IBM, DOWN if c < IBM. NARROW if IBW is below 0.58 × the
mean IBW of the previous 20 sessions.

- IB-HALF: UP: buy at the next bar's open, target IBH, stop IBL (skipped when the entry is
  not below IBH). DOWN: mirror.
- IB-BREAK-2R and IB-BREAK-CLOSE: UP: buy stop at IBH plus one point, valid until two hours
  before the cash close; stop IBM; target 2 R, or none. DOWN: mirror.
- IB-OTHER-2R and IB-OTHER-CLOSE (control): the breakout of the side price does not sit in
  (UP: sell stop at IBL minus one point, stop IBM).
- Everything still open is closed at the open of the last M15 bar of the cash session.

IB-HALF and the two IB-BREAK on all sessions and on sessions that are not NARROW (6), the two
controls on all sessions (2): 8 definitions. Reported with it: the share of sessions in which
the side of the half breaks first (the source: 77% and 74% on one index), for all, narrow and
wide sessions, per instrument.

## 3ai. Pullback in a daily trend: does the depth of the pullback matter? (shortlist item 5)

H1. Cells: the H1 cells of the harness of the classes fx_major_minor, fx_cross and index,
and the H1 commodity+metal list of §3z.

**Daily gate**, from completed daily bars. GM, the trend template as one author coded it
(simple averages of closes): close above SMA150 and SMA200; SMA150 above SMA200; SMA200 above
its value 20 bars earlier; SMA50 above SMA150 and SMA200; close above SMA50; close at least
25% above the 250-bar low; close no more than 25% below the 250-bar high; RSI(14) at least 50.
Shorts: every condition mirrored. GA: daily ADX(14) above 30 with +DI above −DI (shorts:
−DI above +DI). G0: no gate.

**Leg.** Swing highs and lows with 3 bars on each side (as §3ae). Up-leg: the latest
confirmed swing high H and the latest confirmed swing low L before it, with H − L at least
2 A (A at the confirmation of H; ours) and no high above H since L. The leg lives from the
confirmation of H until a close below L, a high above H, or 48 bars. Down-leg: mirror.

**Zone**, the retracement of the leg measured from H: Z1 38.2% to 50%, Z2 50% to 61.8%, Z3
61.8% to 79%.

**Signal** (long): a bar that opens between 07:00 and 17:59 UTC; the lowest low since H,
this bar included, lies in the zone; the bar closes above its open and its body is larger
than its two tails together. The first such bar per leg and definition. Buy at the next open;
stop = the lowest low since H − 0.25 A. Target: TH = H, or T2 = 2 R. Closed after 48 bars at
the latest. Volume: V0 any; V1 the signal bar's tick volume at least 1.5 × the mean of the 20
bars before it. Longs after up-legs in an up gate, shorts after down-legs in a down gate; with
G0 both.

3 gates × 3 zones × 2 targets × 2 volume = 36 definitions per cell.

## 3aj. Breakout from the trend template on daily bars, long only (shortlist item 7)

D1. Cells: the D1 cells of the harness of the classes share_us, etf_us and index (long and
recent tracks where they exist). Long only. Signal: daily close above the highest high of the
20 bars before it. Buy at the next open; stop 2 × ATR(14) below the entry; target 3 R; closed
at the next open after a close below SMA50. Gate: GM of §3ai (longs), or none. Volume: the
signal bar's tick volume above 1.5 × its 20-bar mean, or any. 2 × 2 = 4 definitions per cell.

## 3ak. Opening range of US shares on unusual volume (shortlist item 3)

M15. Cells: the M15 cells of the harness of the class share_us. Cash session 09:30 to 16:00
New York time. F = the first M15 bar of the session. RV = tick volume of F ÷ the mean tick
volume of the first bar of the previous 14 sessions (all 14 needed). No trade when the body
of F is below 10% of its range. F closes above its open: buy stop at the high of F plus one
point, valid until two hours before the cash close; stop at the low of F. Mirror when F
closes below its open. No target; closed at the open of the last M15 bar of the session.

Six definitions per cell: ALL; RV at least 1.5; at least 2; at least 3; at least 5; TOP20
(each day the 20 shares with the highest RV, RV at least 1). Reported with it: the relation
of RV to the range of F and of the day (is tick volume a usable measure of activity?), and
mean R by RV class in both parts.

## 3al. Drift before scheduled Federal Reserve announcements (shortlist item 8)

H1. One unit: the index CFDs on United States cash indices. Scheduled announcement days and
times come from the Federal Reserve's published meeting calendars (a calendar, not market
data); the file is saved in the module's folder with its source address and retrieval date.
If the calendar cannot be obtained in this environment, the section is skipped and logged as
an open issue.

Buy at the open of the first H1 bar at or after 14:00 New York time on the day before a
scheduled announcement; sell at the open of the latest H1 bar that opens at least 60 minutes
before the announcement time. Protective stop 3 D (ours). One definition, counted. With fewer
than 200 trades in part A it cannot meet the survivor rule; it is run for the sign and size
of the effect only. Control, not counted: the same window on every other pair of days with
the same weekdays.
