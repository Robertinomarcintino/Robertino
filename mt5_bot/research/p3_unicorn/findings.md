# s3ax: the ICT Unicorn setup as the free indicator codes it (UN-1, all defaults), NAS100 and XAUUSD, one-minute bars

Run P3-0191 (2 counted definitions: UN-1/NAS100, UN-1/XAUUSD; the random control is not counted). Addendum 15 (sha256 asserted in the run script). Discovery data only, through the M1 loader. Footer of every table: `run P3-0191 | data ef36f95c383a8610 | NAS100 + XAUUSD M1 1998-04-22 .. 2018-12-31 (discovery) | cost model cm-mt5-0.1 | 2026-12-05 | loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061`.

Everything below is read from `research/p3_unicorn/tables/un_P3-0191_*.csv` and `runs/P3-0191/` (run P3-0191).

## How to read it
- R = the indicator's own initial risk (entry close minus stop). The target is 0.57 R, so a trade needs more than 63.7% winners to break even before costs.
- Gross = the indicator's trades on the bid bars with exits at the level (or at the open after a gap), no cost. Net = after the cost model cm-mt5-0.1: spread (long: entry bar, short: exit bar), commission, financing for the server midnights held (today's swap table, as the M1 sections charge it).
- Parts A / B: the harness boundary rule applied to each market's own bar times (it picks the 60% quantile because only 0.2% / 0.7% of the bars are before 2013): part B starts 2018-06-01 for both markets. Part A = entries before it.
- IMPORTANT, data: the one-minute files hold coarser bars in the early years (daily bars to 2015, hourly bars in 2016 and the first months of 2017). True one-minute spacing starts 2017-06-01 (first month with 10,000+ bars). The addendum says the state runs from the first bar and no bar is dropped, so the main table is on all bars as loaded; the second table keeps only trades entered in one-minute months (same trades, same run; the control is matched per part and bar spacing). See Open points.

## Main table: all bars as loaded (as the addendum says) (run P3-0191)
| market | part | trades | long share | win rate gross (line 63.7%) | win rate net | mean R gross | mean R net | mean % gross | mean % net | weekly t (net R) | median hold h | 90th pct hold h | held over daily break | cost of one round trip in R (spread+commission) | financing R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NAS100 | A | 630 | 55.6% | 63.7% | 63.7% | +0.003 | -0.058 | -0.013 | -0.043 | -2.09 | 3.0 | 28.3 | 24.1% | 0.055 | 0.005 |
| NAS100 | B | 435 | 52.0% | 66.0% | 66.0% | +0.037 | -0.004 | +0.046 | +0.030 | -0.09 | 2.2 | 17.6 | 19.8% | 0.038 | 0.003 |
| XAUUSD | A | 644 | 53.1% | 61.3% | 61.0% | -0.037 | -0.109 | -0.014 | -0.307 | -3.41 | 2.9 | 49.2 | 28.3% | 0.035 | 0.037 |
| XAUUSD | B | 396 | 47.7% | 63.9% | 63.4% | +0.004 | -0.046 | +0.008 | -0.007 | -1.56 | 2.4 | 21.6 | 26.3% | 0.038 | 0.012 |

## Same, trades entered in one-minute months only (run P3-0191)
| market | part | trades | long share | win rate gross (line 63.7%) | win rate net | mean R gross | mean R net | mean % gross | mean % net | weekly t (net R) | median hold h | 90th pct hold h | held over daily break | cost of one round trip in R (spread+commission) | financing R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NAS100 | A | 604 | 55.1% | 63.7% | 63.7% | +0.004 | -0.057 | -0.013 | -0.031 | -2.03 | 2.9 | 21.2 | 21.0% | 0.057 | 0.004 |
| NAS100 | B | 435 | 52.0% | 66.0% | 66.0% | +0.037 | -0.004 | +0.046 | +0.030 | -0.09 | 2.2 | 17.6 | 19.8% | 0.038 | 0.003 |
| XAUUSD | A | 618 | 52.3% | 61.5% | 61.3% | -0.035 | -0.091 | -0.019 | -0.038 | -2.89 | 2.6 | 21.2 | 25.2% | 0.037 | 0.020 |
| XAUUSD | B | 396 | 47.7% | 63.9% | 63.4% | +0.004 | -0.046 | +0.008 | -0.007 | -1.56 | 2.4 | 21.6 | 26.3% | 0.038 | 0.012 |

Mean R net is after spread, commission and financing. Before financing (spread + commission only) it is: NAS100 A -0.052; NAS100 B -0.001; XAUUSD A -0.072; XAUUSD B -0.034 (run P3-0191).
The weekly t of the gross R is in the summary table (gross t: NAS100 A 0.10; NAS100 B 0.93; XAUUSD A -1.22; XAUUSD B 0.12).

## Result by year (entry year, run P3-0191)
Years before 2017 hold a handful of trades each on daily or hourly bars (n in the table); read them as such.

| market | part | year | trades | mean R gross | mean R net | win rate gross |
|---|---|---|---|---|---|---|
| NAS100 | A | 2009 | 1 | +0.570 | +0.515 | 100.0% |
| NAS100 | A | 2012 | 2 | +0.570 | +0.480 | 100.0% |
| NAS100 | A | 2014 | 1 | -1.000 | -0.988 | 0.0% |
| NAS100 | A | 2015 | 1 | -1.000 | -1.043 | 0.0% |
| NAS100 | A | 2016 | 14 | -0.103 | -0.134 | 57.1% |
| NAS100 | A | 2017 | 344 | +0.051 | -0.025 | 66.6% |
| NAS100 | A | 2018 | 267 | -0.053 | -0.095 | 60.3% |
| NAS100 | B | 2018 | 435 | +0.037 | -0.004 | 66.0% |
| XAUUSD | A | 1999 | 1 | -1.000 | -3.154 | 0.0% |
| XAUUSD | A | 2001 | 1 | +0.570 | -4.212 | 100.0% |
| XAUUSD | A | 2003 | 1 | +0.570 | -1.330 | 100.0% |
| XAUUSD | A | 2004 | 1 | -1.000 | +0.359 | 0.0% |
| XAUUSD | A | 2005 | 1 | +0.570 | +0.410 | 100.0% |
| XAUUSD | A | 2009 | 1 | +0.570 | +0.079 | 100.0% |
| XAUUSD | A | 2011 | 1 | +0.570 | +0.381 | 100.0% |
| XAUUSD | A | 2014 | 1 | -1.000 | -2.164 | 0.0% |
| XAUUSD | A | 2016 | 12 | +0.047 | -0.117 | 66.7% |
| XAUUSD | A | 2017 | 366 | -0.005 | -0.067 | 63.4% |
| XAUUSD | A | 2018 | 258 | -0.087 | -0.134 | 58.1% |
| XAUUSD | B | 2018 | 396 | +0.004 | -0.046 | 63.9% |

## Random-entry control (run P3-0191; 20 draws, fixed seed 20261221; same number of entries and same long share as UN-1 per part and bar spacing; same stop rule, target rule, one trade at a time; real costs)
| market | scope | part | UN-1 trades | UN-1 mean R net | control mean R net (mean of 20 draws) | sd over draws | lowest draw | highest draw | draws at or above UN-1 | UN-1 mean R gross | control mean R gross | UN-1 win rate gross | control win rate gross |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NAS100 | all bars as loaded | A | 630 | -0.058 | -0.075 | 0.024 | -0.128 | -0.023 | 5 of 20 | +0.003 | +0.030 | 63.7% | 65.4% |
| NAS100 | one-minute months only | A | 604 | -0.057 | -0.082 | 0.027 | -0.141 | -0.021 | 4 of 20 | +0.004 | +0.026 | 63.7% | 65.1% |
| NAS100 | all bars as loaded | B | 435 | -0.004 | -0.054 | 0.045 | -0.149 | +0.022 | 3 of 20 | +0.037 | +0.012 | 66.0% | 64.4% |
| NAS100 | one-minute months only | B | 435 | -0.004 | -0.054 | 0.045 | -0.149 | +0.022 | 3 of 20 | +0.037 | +0.012 | 66.0% | 64.4% |
| XAUUSD | all bars as loaded | A | 644 | -0.109 | -0.052 | 0.035 | -0.116 | +0.007 | 19 of 20 | -0.037 | +0.034 | 61.3% | 65.7% |
| XAUUSD | one-minute months only | A | 618 | -0.091 | -0.040 | 0.036 | -0.105 | +0.019 | 18 of 20 | -0.035 | +0.034 | 61.5% | 65.7% |
| XAUUSD | all bars as loaded | B | 396 | -0.046 | -0.056 | 0.027 | -0.121 | -0.009 | 7 of 20 | +0.004 | +0.024 | 63.9% | 65.1% |
| XAUUSD | one-minute months only | B | 396 | -0.046 | -0.056 | 0.027 | -0.121 | -0.009 | 7 of 20 | +0.004 | +0.024 | 63.9% | 65.1% |

Control: all 20 draws placed the full number of entries (table control_placement; skipped bars are drawn bars that sat inside an open trade, overlapped one, or had no defined stop).

## Verdict against the written falsifier
Falsifier: "wrong if after costs the mean per trade in R is not above zero in both parts on a market, or it is not better than random entries with the same stop and target rule".
- **NAS100: WRONG.** Mean R net: part A -0.058, part B -0.004 (not above zero in either part). Against the control mean (A -0.075, B -0.054) UN-1 is better in both parts; 5 and 3 of 20 random draws are at or above UN-1 in A and B, so it is inside the range of random entries (run P3-0191).
- **XAUUSD: WRONG.** Mean R net: part A -0.109, part B -0.046 (not above zero in either part). Against the control mean (A -0.052, B -0.056) UN-1 is not better in both parts; 19 and 7 of 20 random draws are at or above UN-1 in A and B, so it is inside the range of random entries (run P3-0191).
- The same holds on the one-minute-months-only scope (second table; run P3-0191).

## Oddities (run P3-0191)
- NAS100: stop distance (1 R) median 14.7 ATR(50) (10th to 90th percentile 9.7 to 21.9), in percent of price median 0.44%, 90th percentile 1.30%. In one-minute months 1039 trades on 408 trading days = 2.5 setups per trading day. Exits: 688 target (of which 31 at a gap open), 357 stop, 20 gap past the stop. 31 entries were not on the minute after the overlap bar (session break) and 101 trades were held over 24 hours.
  State counts: 547613 bars; swing highs made 17841, swing lows 17841; order blocks made 14875 (137 refused by the 3.5 ATR cap); breakers 14445; fair value gaps made 20179 (closed through 16941, dropped as untouched for 200 bars 3238, dropped by the cap of 20: 0); overlap pairs while waiting 1298; setups 1066; entries skipped for an undefined stop 0; trades still open at the data end 1 (not counted).
- XAUUSD: stop distance (1 R) median 14.6 ATR(50) (10th to 90th percentile 10.0 to 20.5), in percent of price median 0.30%, 90th percentile 0.65%. In one-minute months 1014 trades on 408 trading days = 2.5 setups per trading day. Exits: 648 target (of which 5 at a gap open), 388 stop, 4 gap past the stop. 28 entries were not on the minute after the overlap bar (session break) and 117 trades were held over 24 hours.
  State counts: 557419 bars; swing highs made 19011, swing lows 19012; order blocks made 15365 (230 refused by the 3.5 ATR cap); breakers 14770; fair value gaps made 15848 (closed through 13400, dropped as untouched for 200 bars 2447, dropped by the cap of 20: 0); overlap pairs while waiting 1313; setups 1041; entries skipped for an undefined stop 0; trades still open at the data end 1 (not counted).
- Random entries with this stop and target win about 65% before costs (table above), above the 63.7% line, so the geometry itself leaves a small gross edge that the costs remove; UN-1's gross win rate is below it in three of the four market/part cells and above it only in NAS100 part B.
- XAUUSD commission is "not established" in the cost inputs and is taken as 0 (spread only), as the shared helper does; the XAUUSD net numbers are therefore, if anything, too kind.
- Financing uses today's swap table for every year (as the M1 sections do). In the coarse early years it gives large costs in R for the few trades held for days (XAUUSD 2001: net R -4.2 on a gross +0.57); those are single trades.
- Independent check: a second, plain-python port of the indicator logic gave identical trades on 40,000 one-minute bars of each market: NAS100 71 trades, identical True; XAUUSD 50 trades, identical True (run P3-0191). Unit tests: `research/tests/test_p3_unicorn.py`.

## Differences between the rules file and the source (the source was implemented)
- Swing objects. The rules file says a swing high is any bar with `high[10] > highest(10)`. In the source the swing TYPE is a state (0 after such a bar, else 1 after a swing-low bar, else unchanged) and a new swing object is created only when the type FLIPS. In a falling stretch every bar passes the raw test, but only the first one makes a swing. Order blocks are therefore made only from alternating swings.
- The first swing high (or low) of the data is not made if the type never left its start value 0 (type starts at 0, so a first swing high is no flip). The source has the same start on any chart; the state here runs from the first bar of the data, as the addendum says.
- Overlap loops. The rules file says the first match is used. The source has no `break`: every matching pair overwrites the setup, so the LAST match of the loops (fair value gaps newest first, outer; bullish-order-block entries then bearish ones, inner) gives the direction. Both the numba code and the plain-python port use the last match. Of the 1298 matching pairs on NAS100, 1066 became setups (several pairs on one bar count once).
- Fair value gaps that close are deleted at once (inverse gaps are switched off in the source, so the "kept as an inverse gap" of the rules file has no effect on setups). A gap that is not closed is deleted when more than 200 bars have passed since it was last TOUCHED (price low at or below its top for a bullish gap, high at or above its bottom for a bearish one), not since it was made. The list holds the newest 20 gaps (cap never reached in this run).
- Order blocks: the zone candle search runs over the bars after the swing bar up to the bar before the breaking bar; on equal lows (highs) the OLDER candle is taken. Both lists hold 40 entries (order blocks and breakers together); only the newest 20 of each list (by position, breakers or not) are looked at for the overlap.
- Order within a bar: breakers are checked before a new order block is made, so a block cannot break on its own bar; a gap is checked for touch and closing on its own bar; the setup search comes last.
- A new waiting setup exists only from the bar AFTER the exit bar, so an overlap on the exit bar itself is not used. Entry is on the next bar of the data (array index), which after a session break is not the next minute (counts in Oddities).
- An overlap needs a strictly positive price overlap of the breaker box and the gap box (overlap threshold 0) and the creation-bar condition (gap made on this bar OR breaker made on this bar). Its time part is always positive for listed zones.
- "Same type": a bar with open equal to close counts as bullish (the source tests open > close for bearish and open <= close otherwise).
- If ATR(50) or the 100-bar extreme is undefined at the entry bar (first 99 bars of the data) the source would keep an entry with undefined levels open for ever; here that entry is skipped and counted (0 times in this run).
- Exits: the source fills at the level; the addendum's gap rule (a level that the bar opens beyond fills at the open) was added, as written there. The stop wins a double touch, as in the source.

## Open points
- DATA MIX. The "one-minute" files hold daily bars (to 2015), hourly bars (2016 to May 2017) and one-minute bars (June 2017 to December 2018) for both markets (table bars_per_year). The addendum says to run from the first bar and not to drop bars, so the main table includes entries made on daily and hourly bars (26 NAS100 and 26 XAUUSD trades, 2.4% and 2.5% of the trades). The indicator on daily bars is not the one-minute setup the owner showed. The second table removes those trades after the fact (no second run); owner or lead may decide which is the test of record. The verdict does not change.
- PARTS A / B. The rule that the harness uses for long-track cells (fixed 2013-01-01) fails its 40%-80% test on these files (0.2% and 0.7% of the bars before 2013), so the quantile rule gave 2018-06-01 for both. Part B is 7 months (NAS100 435 trades, XAUUSD 396). If the owner meant the 2013 boundary, part A would hold almost no one-minute bars. Not decided here.
- COST CONVENTION (mine, not the owner's). The trade sequence is the indicator's on the bid bars; costs are charged afterwards on each trade (long pays the entry bar's spread, short the exit bar's spread, one spread per round trip, commission, financing). The M1 settlement sections instead trigger short stops and targets on the ask side; that would change a few exits and could shift the sequence of trades. Not run (no second variant).
- R is measured on the indicator's own risk (entry close to stop), not fill to stop.
- The 3,000-bar limit of the indicator and the chart's first loaded bar cannot be reproduced; the state runs from the first bar (addendum). Zones older than the lists' caps are gone as in the source.
- Control: entries are drawn per part and bar spacing with the counts and long share of UN-1; the sides are assigned at random among the drawn bars; a drawn bar inside an open trade is skipped and another is drawn, so the control also runs one trade at a time. Seed 20261221 is mine.

## Files
`research/p3_unicorn/unicorn.py` (state machine), `verify_independent.py` (plain-python port), `costs.py`, `control.py`, `run_unicorn.py`, `make_findings.py`; tests `research/tests/test_p3_unicorn.py`; tables `research/p3_unicorn/tables/un_P3-0191_*.csv` (the per-trade file `un_P3-0191_trades.csv.gz` is ignored by git; a copy is in `runs/P3-0191/`); registry row `UNICORN-S3AX:P3-0191` in `reports/registry.csv`, detail rows in `reports/registry_stage3ax.csv.gz`.
