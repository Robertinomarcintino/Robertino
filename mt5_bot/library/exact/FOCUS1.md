# FOCUS-1 — the staged path of D-170 on the side and markets with a structural reason (step 1: discovery only)

Frozen before its lists exist and before any computation of it. The owner's O-239 ("so when you finally will apply your
own steps to find structurally strong and proven edge?") asks for the lead's own steps of D-170, focused as the lead
described them: the long side of markets with a structural reason to rise, tuned settings, trend filter, volatility
filter, trading hours and exit, chosen on data up to 2018-12-31 only, then at most 30 finalists, confirmation 2019-01-01
to 2022-11-30, the best 3 on 2022-12-01 to 2025-11-30, the best 1 on the sealed period on the owner's computer, demo.
FOCUS-1 replaces EDGE-2 (`EDGE2-SETTINGS.md`), whose lists were never made and of which no number exists. Every value
below is the LEAD'S, not the owner's; nothing here is a test of a rule of his.

## Markets, side, bar sizes (chosen by their structural reason, written before any FOCUS-1 number)

- Side: BUYS ONLY (`--sides long`: a sell mark closes an open buy and opens nothing).
- Markets: stock indices (equity risk premium), gold in three currencies (long-run store of value; the weakest reason of
  the three), USDJPY (interest-rate carry received on a buy).
  - 4-hour (14 charts): AUS200, EUSTX50, FRA40, GER40, HK50, JPN225, NAS100, UK100, US2000, US30, XAUAUD, XAUEUR,
    XAUUSD, USDJPY.
  - 1-hour (12 charts): AUS200, FRA40, GER40, HK50, JPN225, NAS100, UK100, US2000, US30, XAUAUD, XAUUSD, USDJPY.
- Daily candles are left out: one market cannot give the 200 trades the validation period needs (PLAN T9).
- Stated limit: the lead has seen, in the stored results of 2019 to 2025, that buys on indices, gold and USDJPY made
  money; the choice is made on the structural reason, but confirmation and validation are not fully clean for it. The
  sealed period and the demo are the clean judges.

## The candidate setups (new simulations on discovery candles only)

- Level "alone" (one indicator), group A, long track, the bar sizes and markets above (the lists of `make_level` are cut
  to these markets by a lead script that keeps their units unchanged).
- Settings: `--settings grid` (the builder's option): each indicator's main length x 0.5 / 1 / 2 and main multiplier
  x 2/3 / 1 / 1.5, per the table of `EDGE2-SETTINGS.md` and the builder's report.
- Exits: `--frames base` (stop 1.5 x ATR(14), the sell mark closes; an indicator's own levels where it has them) and
  `--frames struct` (exit at the close beyond the last confirmed swing of 5 or 50 candles, with or without the sell mark).
- Fill at the close of the signal candle. Spread, commission, slippage AND FINANCING (swap) in the net R
  (`run_level --include-financing`; today's swap table applied to past nights, the known limit of the cost model).
- `run_level --period discovery` (no candle after 2018-12-31), the smallest random comparison the runner takes (description
  only). Every new unit is counted in N.

## Filters (values at the close of the signal candle; as in `EDGE1-CONDITIONS.md`)

- Trend of the next larger bar size (H4 -> D1, H1 -> H4; close of the last completed candle against its EMA(50)):
  ABOVE only, or no trend filter.
- Volatility (ATR(14) rank among 250 candles): LOW only, MID only, HIGH only, or no volatility filter.
- Hours (server hour of the signal candle's open): 1-hour H00-05 / H06-11 / H12-17 / H18-23 only, or no hours filter;
  4-hour one of the six candle hours only, or no hours filter.
- In step 1 a filter acts on the stored trades (a trade whose signal candle fails the filter is left out; the units hold
  one position at a time, so this is a description, not an exact simulation). Finalists are rebuilt with the filter
  inside the unit and simulated exactly before confirmation.

## Step 1: the choice per chart, judged by walk-forward (PLAN section 4)

For each chart (market and bar size) and each test year Y = 2001 to 2018 (learning window: the 36 months before Y; the
fill time decides the window):
1. Filters, per bar size: over ALL units of ALL focus charts of that bar size pooled, the filter combination (trend x
   volatility x hours) with the highest weekly score in the learning window (at least 1,000 trades) is chosen.
2. Setup, per chart: among the chart's units, on their trades that pass the chosen filters, the unit with the highest
   weekly score in the learning window, among those with at least 60 trades there and a mean R above 0 in EACH of the
   three learning years (ties: lower unit id).
3. The pick's filtered trades of year Y are its test trades.

**Step 1 counts as working for a bar size when the test trades of all its charts and years, pooled, have a mean R above
0 AND a weekly score of at least 2.84** (one-sided 5% split over the 22 walk-forward tests of WF01, WF02, EDGE-1 and
FOCUS-1, 0.05 / 22; EDGE-2 never ran). Printed beside it as description: the same with the 5 best units per chart
(equal weight per trade) and with no filter; and the random comparison of the runner.

## Finalists (only for a bar size where step 1 works)

From the last fold (learning window 2016-01-01 to 2018-12-31): each chart's pick with its filters. A chart's pick is a
finalist when its chart's walk-forward test trades of 2001 to 2018 have a mean R above 0 and the pick had at least 200
trades in that learning window (so that about 200 or more can be expected in the 3 validation years). At most 30, ranked by
the weekly score of their chart's walk-forward test trades. The finalists are rebuilt with their filters inside the unit,
simulated exactly on the discovery candles, and frozen in a separate text with a gate marker before any later candle is
read for them; then confirmation (2019-01-01 to 2022-11-30, thresholds T1 to T8 of PLAN section 3.1 at standard sizing,
one market and one bar size as the unit, section 11.1), the best 3 to validation (2022-12-01 to 2025-11-30, pass or
fail), the best 1 to the sealed period on the owner's computer, then the demo.

## Counting

The new units are counted in N. Step 1 is two tests (4-hour, 1-hour) of the selection procedure.
