# Phase 3 programme, addendum 17: §3az the videos' strategies as they are stated, part 1 (O-133)

Frozen before anything in it is built or run. Programme and addenda 1-16 unchanged. Discovery data only (main loader,
rules v5), cost model cm-mt5-0.1, cells and A / B boundaries as the programme defines them. Survivor rule §3c unchanged.

## Why
Owner, O-133: "each video replesent multiple strategies and as they are in the videos we need to try their edge and
try combinations of them on different timeframes and tickers so we can actually prove its edge".
Part 1 holds the strategies whose rules can be written without third-party indicator code (I-044: the code of the
indicators named in the videos is still being collected). Part 2 (the indicator strategies) and part 3 (combinations)
get their own addenda before they run. Sources: `research_notes/edge_first/videos/card_register.md` (entries V06-A,
V13-A, V13-B, V13-C, V01-E, V01-D, V01-B) and the notes files of those videos.

What the owner has not given and the lead filled in (O-133, all the LEAD'S until he confirms): the order of the
strategies; the bar sizes 15 minutes, 1 hour, 4 hours, 1 day; the tickers (the video's own markets first, then the
project's cells of indices, forex, commodities and metals, crypto; share and fund cells are left out); every value
marked LEAD'S below. Until he confirms, results are reported as tests of this written reading.

## Common parts
§3c common parts apply unless a definition says otherwise: A = ATR(20) at the signal bar; one position or pending order
per instrument and definition; bars are bid prices; long fill = price + spread of the entry bar's hour, short fill at
the bid; costs = spread by hour and published commission; no financing in screening; a stop is checked in the entry
bar as well; a bar that opens beyond the stop exits at its open, otherwise at the stop price; stop before any other
exit when both fall in one bar. A stop-entry order (§3f) fills when the ask reaches the price, at the open if the bar
opens beyond it. The §3c floor of 0.5 A and cap of 4 A on the stop distance do NOT apply here (the videos state their
own stop distances). No filter rows (the definitions carry their own filter where the video has one).

## Definitions

### V1. Twenty-bar breakout, long only (register V06-A; video: "He turned $400 into $200M ...")
Video: buy when price exceeds the highest price of the last 20 days; stop 2 ATR below the entry, ATR over the last 20
days; exit at the lowest low of the last 10 days, whichever stop is hit first; no target, no short, no adding.
Written reading: while flat, a buy stop each bar at the highest high of the previous 20 bars (which price forms the
extreme and the order type are not given by the video: high and stop order are the LEAD'S, the same as family I9).
Initial stop 2 A below the fill, A of the bar before the fill. From the next bar the stop is the higher of the initial
stop and the lowest low of the previous 10 bars. At most 256 bars (the harness limit of I9; the video has none; trades
ended by it are counted and reported). Long only.
Difference from the project's I9 with exit EC (P3-0037): long side only; no opposite pending order.

### V2. Twenty-bar close breakout with the 200-EMA filter (register V13-A; video: "Top 10 Most Accurate Indicators ...", its number 1)
Video: Donchian channel of 20 bars; a close above the top is a long signal, below the bottom a short signal; entry at
the next bar's open; stop 1.5 ATR; open until the opposite signal; version with the filter "in the direction of the
200 EMA".
Written reading: long signal = the bar closes above the highest high of the previous 20 bars (the signal bar is not
part of the channel: LEAD'S) and above the EMA200 of closes (LEAD'S reading of "direction of the 200 EMA"). Short =
mirror. Entry at the next open. Stop 1.5 A from the fill (ATR length not given by the video: A = ATR(20) is the
LEAD'S). Exit at the open after a bar closes beyond the opposite end of the channel (below the lowest low of the
previous 20 bars for a long), whether or not the filter would allow the opposite trade (LEAD'S); a new position in
the other direction is opened at that same open only if its own signal passes the filter. At most 1,024 bars
(counted and reported).

### V3. EMA 9 / 21 cross with the 200-EMA filter (register V13-B; the same video's number 3)
Video: buy when the 9 EMA crosses above the 21 EMA, sell when below; the same wrapper as V2.
Written reading: long signal = EMA9 of closes above EMA21 at this close and not above at the previous close, and the
close above EMA200. Short = mirror. Entry at the next open. Stop 1.5 A from the fill. Exit at the open after the
opposite cross, with or without the filter (LEAD'S, as V2). At most 1,024 bars.

### V4. Close in the bottom fifth of the bar's range (register V01-E; video: "Four AIs compete ...", the dip-buying strategy)
Video: on daily bars, buy when the day closes in the bottom fifth of its range; exit when the next day closes in the
upper half of its range, otherwise after the next day (two days at the latest); a stop "below", size not given;
S&P 500 and Nikkei.
Written reading: signal = range > 0 and (close - low) / (high - low) <= 0.20. Long at the next open (entry price not
given by the video: LEAD'S). Exit at the close of the entry bar if that bar closes in the upper half of its own range
((close - low) / (high - low) >= 0.50), otherwise at the close of the following bar. Stop = the signal bar's low
minus 1 A (size not given by the video: LEAD'S, the same as the project's dip family I3). Long only. The video's
reversed rule for gold has no rule in the video and is not tested.

### V5. Three averages, thirds of the account (register V01-D; the same video's trend strategy). One market, no stop.
Video: Nasdaq, daily; one third of the account invested for each of the 50, 150 and 200-day averages the price is
above; no stop, no short.
Written reading: NAS100, D1. At each close the target share is (number of the simple averages of 50, 150 and 200
closes that the close is above) / 3 (type of average not given: simple is the LEAD'S). A change of the share is
executed at the next open. Reported in percent of the account, not in R: return a year, largest drawdown, their
ratio, the same for always fully invested, the number of changes, costs (spread and commission on every change) and,
separately, the financing of the long position by nights x today's swap table as it is (the second of the
financing treatments of §3z; overstated where the price has since risen, I-027). It has no stop, so it
cannot become a candidate at the gate whatever it shows; it is counted and reported in full.

### V6. EUR/USD short in the London morning (register V01-B; the same video's forex strategy, third trade)
Video: every weekday sell EUR/USD at 9:00 London time, close at 1 p.m. London time, stop 1% of the entry price
(one caption says 1:00 a.m.; the later words and the enlarged stills give 9:00, I-043).
Written reading: EURUSD, H1. Sell at the open of the bar that starts at 9:00 London, buy back at the open of the bar
that starts at 13:00 London, Monday to Friday; stop 1% above the fill, checked on the bars' highs plus the spread.
London time is turned into bar time with the measured clock of addendum 16 (the three undecidable weeks skipped).
Reported in basis points as §3aw. NOT BLIND: the hour-by-hour table of P3-0192 has been seen (mean H1 return before
costs for the bars opening at London hours 9, 10, 11, 12, part A / part B: +0.40 / -0.63, -0.11 / -0.34,
-2.43 / -0.87, -0.09 / -0.97 bp). The run puts the video's own rule on record with its stop and costs; it adds no
independent evidence on the discovery data. One market: it cannot become a candidate at the gate as the plan stands.

## Rows

### A. As stated (the video's own markets and bar sizes), runs P3-0193 (A1 to A8) and P3-0195 (A9, A10)
| Row | Definition | Bars | Instruments (as far as held in the discovery period) |
|---|---|---|---|
| A1 | V1 | D1 | US500, NAS100, XAUUSD, XAGUSD, BTCUSD (the video's five) |
| A2, A3, A4 | V2 | D1, H4, H1 | BTCUSD, ETHUSD, XAUUSD, EURUSD, USDJPY, US500, NAS100 (the video's eight without Solana, which has no bar in the discovery period); an instrument without usable bars of a size under the loader's rules is left out of that row and named |
| A5, A6, A7 | V3 | D1, H4, H1 | as A2 to A4 |
| A8 | V4 | D1 | US500, JPN225 |
| A9 | V5 | D1 | NAS100 |
| A10 | V6 | H1 | EURUSD |
The parts A / B of a row with instruments from different tracks: each instrument is cut at the A / B boundary of its
own D1 / H4 / H1 cell of the programme (for an instrument in no cell of that bar size: the boundary of its class's
cell). Results are given per instrument and pooled.

### B. Other bar sizes and tickers, run P3-0194
V1, V2, V3 and V4 on each of these 20 cells of the programme (cell list of §3ar, `research/p3_macross/cell_list.txt`):
D1: long commodity, recent commodity, recent crypto, long fx_cross, long fx_major_minor, long index.
H4: long commodity, recent commodity, long crypto, recent crypto, long fx_cross, long fx_major_minor, long index.
H1: long fx_cross, long fx_major_minor, long index, mixed commodity_metal.
M15: long fx_cross, long fx_major_minor, long index.
= 80 rows. (V4 on other bar sizes reads "bar" for "day".)

### C. Controls (not counted, no registry rows)
For every V2 and V3 row: the same stop, the same filter and the same exit timing with random entries (the video's
"coin flip": the video says random entries with the 200-EMA filter alone reach a profit factor of about 1.3). 100
sets per row, entries on any bar where the filter allows that side, the same number of trades and the same side mix
per instrument, exit after the definition's own holding times drawn with replacement from its trades, same stop.
Reported: mean R and profit factor of the definition next to the median and the 5% to 95% range of the sets.

## Judging
Per row, on trades: parts A and B, trades, mean R after costs, profit factor, win rate, t of weekly sums, share of
instruments positive, long and short separately, by year; for D1 rows also the nights held per trade, the financing
estimate by nights x today's swap table as it is (the second of the financing treatments of §3z, I-027) and the
mean R after it. Survivor rule §3c unchanged (part A mean R > 0, t >= 3, at least 200
trades (60 on D1), positive in at least 60% of instruments; part B mean R > 0, t >= 2, at least 60 trades (30 on D1),
60% of instruments). Every part-A passer of block B gets the §3c random benchmark (500 sets) and the count expected
by chance is reported. What would prove a definition wrong, written now: its as-stated row is not positive after
costs in both parts.
A survivor is a candidate for one confirmation run through the gate (hard stop, at least 5 instruments); it is not a
result on unseen data. Nothing here opens confirmation, validation or sealed data.

## Reported next to the results
The video's own claim for each definition, with its period, marked as the video's claim (for example V1: 2016 to 2026,
five markets, 346 trades, 27.3% a year, largest drawdown 37.6%; V2: daily, 430 trades, profit factor 2.11 against
1.46 for random entries). The project's periods end in 2018 (2021 for recent-track instruments), so a difference from
the video's figures is not by itself a contradiction of the video.

## Counting
Block A: 10 rows. Block B: 80 rows. N + 90. Controls are not counted. Run IDs: P3-0193 (rows A1 to A8), P3-0194
(block B), P3-0195 (rows A9 and A10); controls inside P3-0193 and P3-0194. Registry: one row per counted row in
`reports/registry_stage3az.csv.gz` (rows A1 to A8 and block B) and `reports/registry_stage3az_b.csv.gz` (rows A9 and
A10); summary rows in `reports/registry.csv`.
