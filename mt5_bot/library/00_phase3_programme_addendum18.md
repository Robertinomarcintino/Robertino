# Phase 3 programme, addendum 18: §3az the videos' strategies as they are stated, part 2a (O-133, O-135)

Frozen before anything in it is built or run. Programme and addenda 1-17 unchanged. Discovery data only (main loader,
rules v5), cost model cm-mt5-0.1, cells and A / B boundaries as the programme defines them. Survivor rule §3c unchanged.
Common parts, judging and reporting are those of addendum 17 word for word unless a line below says otherwise.

## Why
Owner, O-133: "each video replesent multiple strategies and as they are in the videos we need to try their edge and
try combinations of them on different timeframes and tickers so we can actually prove its edge". O-135 ("ok") took the
lead's five fill-ins: order (complete rules first, then the strategies that need indicator code, then combinations);
bar sizes 15 minutes, 1 hour, 4 hours, 1 day; tickers (the video's own markets first, then the project's cells);
a combination is two at a time; a value a video leaves out is the published default of the indicator.
Part 2a holds two things: (1) the first indicator strategy whose code has been read and whose rule is complete on the
bars held (AlphaTrend with the 200-EMA filter); (2) the five rows of part 1 that have to be run again without the
instruments the plan excludes (D-119). Everything marked LEAD'S below is the lead's reading where the video is silent.

## Rule of the plan applied to every row of this addendum (D-119, I-046)
PLAN.md: "An instrument is marked 'not affordable' on a timeframe, and excluded there, when its round-trip cost (median
spread plus commission) exceeds 15% of the median bar range of that timeframe over the development period."
An instrument that carries this mark on a bar size (the programme's own flag, the column
`affordable_flag_of_programme` of the P3-0193 tables is its source) is left out of every row on that bar size and is
named in the run's table of left-out instruments. This holds for single named markets as well as for cells.
The rows of addendum 17 that were run with BTCUSD on D1 and ETHUSD on H1 stand as logged and stay counted.

## Definition

### V7. AlphaTrend signal with the 200-EMA filter (register V13-D; video: "Top 10 Most Accurate Indicators ...", its number 2)
Video: the line trails price by 1 ATR, may rise only while the money flow index is above 50 and fall only while it is
below 50; signal when the line crosses its value two candles back; signal at the candle close, entry at the next open;
stop 1.5 ATR; open until the opposite signal; direction filter 200 EMA; tick volume for forex and gold; costs included.
Indicator: the open publication AlphaTrend (author handle KivancOzbilgic, script id
PUB;a6b9fdb570244e3db61b0e74ddbba94f, version 3.0), read in full on 2026-12-06 (D-120), all inputs at their published
defaults: multiplier 1, common period 14, "no volume data" switch off. In words:
1. Range = simple average of the true range over 14 bars.
2. Money flow index of the typical price (high + low + close) / 3 over 14 bars, with the bars' tick volume (the
   video names tick volume; the bars hold it). Test = index at or above 50. A window with no money flow at all on
   either side gives "test false", as the publication's code evaluates it (LEAD'S reading of that edge case).
3. Test true: line = low minus 1 x range, but never below the line of the previous bar. Test false: line = high
   plus 1 x range, but never above the line of the previous bar. Before the first bar the previous line is 0, as in
   the publication.
4. Cross up = the line is above its own value two bars back and was not above it on the previous bar (the previous
   bar's line against the line three bars back). Cross down = mirror.
5. Signals as the publication labels them: a BUY is a cross up for which a cross down has occurred since the previous
   cross up; a SELL is the mirror. (So BUY and SELL alternate, and the first cross of each side carries no label.
   Using the labelled signals and not every cross is the LEAD'S reading of "signal".)
Written reading of the strategy: long signal = a BUY at this close and the close above the EMA200 of closes; short =
a SELL and the close below it (LEAD'S reading of "direction of the 200 EMA", the same as V2 and V3). Entry at the next
open. Stop 1.5 A from the fill (ATR length not given by the video: A = ATR(20) is the LEAD'S, as V2 and V3). Exit at
the open after the opposite labelled signal, whether or not the filter would allow the opposite trade (LEAD'S, as
V2); a new position in the other direction is opened at that same open only if its own signal passes the filter. At
most 1,024 bars (counted and reported). The first 250 bars of an instrument give no signal (LEAD'S: the line and the
EMA200 need history). The indicator uses each bar's own high, low, close and tick volume only; nothing from a bar
that has not closed, no other bar size.

## Rows

### D. Rows of part 1 again, without the instruments the plan excludes (run P3-0197)
Definitions V1, V2, V3 exactly as addendum 17 writes them. New counted variants; the rows of P3-0193 are not replaced.
| Row | Definition | Bars | Instruments |
|---|---|---|---|
| A1p | V1 | D1 | US500, NAS100, XAUUSD, XAGUSD (the video's five without BTCUSD) |
| A2p | V2 | D1 | ETHUSD, XAUUSD, EURUSD, USDJPY, US500, NAS100 (row A2 without BTCUSD) |
| A5p | V3 | D1 | as A2p |
| A4p | V2 | H1 | row A4 as it ran in P3-0193 (US500 already left out there by the loader's rules) without ETHUSD |
| A7p | V3 | H1 | as A4p |

### E. V7 as stated: the video's markets, its bar sizes (run P3-0197)
| Row | Definition | Bars | Instruments (as far as held in the discovery period and not excluded by the plan's rule) |
|---|---|---|---|
| E1, E2, E3 | V7 | D1, H4, H1 | BTCUSD, ETHUSD, XAUUSD, EURUSD, USDJPY, US500, NAS100 (the video's eight without Solana, which has no bar in the discovery period); an instrument without usable bars of a size under the loader's rules, or excluded by the plan's rule on that size, is left out of that row and named |
Parts A / B per instrument as in block A of addendum 17.

### F. V7 on other bar sizes and tickers (run P3-0198)
V7 on each of the 17 cells of the cell list of §3ar that exist under the loader's rules (the 17 of P3-0194; the three
H4 cells that addendum 17 listed by mistake are not listed here):
D1: long commodity, recent commodity, recent crypto, long fx_cross, long fx_major_minor, long index.
H4: recent commodity, long fx_cross, long fx_major_minor, long index.
H1: long fx_cross, long fx_major_minor, long index, mixed commodity_metal.
M15: long fx_cross, long fx_major_minor, long index.
= 17 rows. If the run finds that this list does not match the cells of P3-0194 one for one, it stops before any
result is computed and reports it; the cells of P3-0194 are the ones meant.

### G. Controls (run P3-0199, not counted, no registry rows)
For every V7 row (E1 to E3 and block F): the control of block C of addendum 17 with the correction of D-117 (a drawn
holding time of 0 bars is taken as 1 bar): the same stop, the same filter and the same exit timing with random
entries, 100 sets per row. Reported as in P3-0196. Not a pass criterion.

## Not in this addendum, and why
- The four Nasdaq setups of the video "Best TradingView Strategy? 3 Free Trend Indicators Combined" (register V12-A to
  V12-E): their signals come from 2-, 4- and 5-minute bars and their trades from 1-minute bars, which are not held
  (15 minutes is the smallest bar held); their hours are New York hours, and the clock of the index bars has not been
  measured the way addendum 16 measured the euro's; setup 2 also needs the Chandelier Exit publication the video
  names, which has not been found. They get their own addendum once those three points are settled. No run of them on
  other bar sizes is made or reported as the video's rule until then.
- The strategies of the other indicators (OTT, Hull Suite, the kernel line, Ultimate RSI, Zero-Lag levels, Voss, the
  AI indicators): their code has not been read yet (D-120).
- Combinations (part 3): own addendum, list fixed before its run.

## Judging
As addendum 17. Survivor rule §3c unchanged (part A mean R > 0, t >= 3, at least 200 trades (60 on D1), positive in
at least 60% of instruments; part B mean R > 0, t >= 2, at least 60 trades (30 on D1), 60% of instruments). Every
part-A passer of block F gets the §3c random benchmark (500 sets) and the count expected by chance is reported. For
D1 rows also the nights held and the financing estimate (second treatment of §3z, I-027). What would prove V7 wrong,
written now: its as-stated daily row E1 is not positive after costs in both parts.
A survivor is a candidate for one confirmation run through the gate (hard stop, at least 5 instruments); it is not a
result on unseen data. Nothing here opens confirmation, validation or sealed data.

## Reported next to the results
The video's own claim for V7, marked as the video's claim: daily, 460 trades, win rate 34%, profit factor 2.03
against 1.44 for random entries, halves 2.11 and 1.93; 4-hour 1.47; only USDJPY lost. The project's periods end in
2018 (2021 for recent-track instruments), so a difference is not by itself a contradiction of the video.
For rows A1p to A7p: the logged row of P3-0193 next to the new one.

## Counting
Block D: 5 rows. Block E: 3 rows. Block F: 17 rows. N + 25. Controls are not counted. Run IDs: P3-0197 (blocks D and
E), P3-0198 (block F), P3-0199 (controls). Registry: one row per counted row in `reports/registry_stage3az_c.csv.gz`
(family `s3az_videos_part2a`); summary rows in `reports/registry.csv`.
