# Phase 3 programme, addendum 15: §3ax the "ICT Unicorn" setup exactly as the free indicator codes it (O-094, O-097, O-098, O-099)

Frozen before anything in it is built or run. Programme and addenda 1-14 unchanged. Discovery data only (main loader,
rules v5, one-minute bars as the M1 sections load them), cost model cm-mt5-0.1 as the M1 sections apply it, parts A / B
as the loader defines them for these instruments. Survivor rule §3c unchanged.

## Why
Owner: "i'll send you videos as well and you can test logic of those strategies" (O-094); "look on this unicorn ict
strategy" with two screenshots of the indicator's own table on one-minute charts of the Nasdaq index and of gold
(O-098, O-099; both from the sealed period, so they are not evidence and nothing is chosen from them except which
indicator, which two markets and which timeframe he was looking at).

## The setup as written
Rules: `research_notes/edge_first/ICT_three_setups_rules.md`, Setup 3, steps 1 to 10, read from the open source of
"ICT Unicorn | Flux Charts" (author fluxchart, version 3.0, script id PUB;cbda48fef60248c29f075c095ab23081).
- Reason the concept gives: an old order-block zone that price broke ("breaker") overlapping a fair value gap is said
  to be a level institutions return to. No checkable mechanism was found. Reason: WEAK / UNVERIFIED (C-EDGE-3).
- Arithmetic of the coded exit: target = 0.57 x the risk, so before any cost it needs more than 63.7% winners.
- What would prove it wrong (written before the run): after costs the mean result per trade, in units of the initial
  risk, is not above zero in both parts on a market; or it is not better than random entries given the same stop and
  target rule.

## Definitions (2 counted)
UN-1, all inputs at the indicator's defaults (swing length 10; order-block size cap 3.5 x ATR(10); fair-value-gap
filter "Normal" 1.5, same-type bars, no gaps; retracement not required; entry at the close of the bar after the overlap
bar; stop = lowest low / highest high of the last 100 bars minus / plus 4.75 x ATR(50); target = 0.57 x the distance
to the stop; exit checks from the bar after entry, target and stop at their levels, the stop wins when one bar touches
both; one trade at a time; no session filter, no expiry, no time stop), on:
- UN-1/NAS100, one-minute bars.
- UN-1/XAUUSD, one-minute bars.
Markets and timeframe are what the owner's two screenshots show (US Tech 100, Gold, 1 minute); the broker's symbols for
them here are NAS100 and XAUUSD. Not given by the source and fixed here by the LEAD: fixed size (the result is counted
per trade in units of the initial risk and in percent of price); costs of the broker (cm-mt5-0.1: spread of the entry
and exit bar, commission, financing for trades held over the daily break as the M1 sections charge it); a stop or
target that a bar opens beyond is filled at that bar's open (gap rule of the programme); the state runs from the first
bar of the data (the indicator itself only looks at the last 3,000 bars of a chart).
A zone is dated at the bar on which it becomes known (the breaking close), never at the candle it is drawn on.
The implementation is written from the rules file and checked against the indicator's source by reading; the source
code itself is not copied into the repository.

## Control (not counted)
Random entries: per instrument and part the same number of entries and the same long share as UN-1, on bars drawn at
random (fixed seed, 20 draws), with the same stop rule, target rule and one-trade-at-a-time rule; mean over the draws,
spread over the draws reported.

## Reported
Per market and part: trades, share of longs, win rate against the 63.7% line, mean per trade in R and in percent
before and after costs, weekly t, median and 90th percentile of holding time, share of trades held over the daily
break, result by year, the same for the random control, and the cost of one round trip in R. One line of verdict
against "what would prove it wrong".

## Counting
2 definitions, N + 2. Run IDs: P3-0191 (UN-1 and control). Nothing here opens confirmation, validation or sealed data.
The other two setups of the same video (Turtle Soup, Silver Bullet) are written down in the rules file and are not
part of this section.
