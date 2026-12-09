# EDGE-1 — do market conditions make the setups' trades better? (discovery data only)

Frozen before any computation of it. The owner's O-236 ("you should improve it exactly according to your steps and start
programme for finding the edge") puts D-170 point 1 into force: focus and tuning on discovery data up to 2018-12-31,
judged by walk-forward inside it, every variant counted. WF01 and WF02 (runs P3-0260, P3-0261) showed that choosing
setups by their past score alone does not carry into the next year. EDGE-1 asks the next question of the plan: do the
filters of the plan (trend on the bigger bar size, volatility, trading hours, costs) carry information that makes trades
better? Every value below is the LEAD'S, not the owner's; nothing here is a test of a rule of his.

## Data and reading

- The zone-1 trades (net R, `r_after_commission`) of the same ten finished lists as WF01 (`WF01-SELECT.md`), with their
  signal time, fill time and side. Only zone-1 rows are parsed (the same text filter as WF01); a kept row with a fill after
  2018-12-31 stops the script.
- Candles: the discovery candles (up to 2018-12-31) of each chart through `research.p3_exact.data.prepare(..., "discovery")`,
  and of the next larger bar size (H1 -> H4, H4 -> D1, D1 -> weekly candles made from the daily candles of the same chart,
  calendar week Monday to Sunday). No later candle is read.
- A trade whose signal candle is not among the discovery candles of its chart, or whose condition value is not defined
  (warm-up, no candle of the larger bar size yet), gets the value "undefined"; such trades are counted and kept out of every
  filtered set.

## The five conditions (values at the close of the signal candle; nothing after it is used)

- **C1 trend of the bigger bar size:** close of the last COMPLETED candle of the next larger bar size against its EMA(50)
  (the platform-identical EMA, `research/p3_videoset_d/pine_ta.ema`). A candle of the larger size is completed when its
  end time is at or before the close of the signal candle; for weekly candles, the last week that ended before the week of
  the signal candle. Buckets: WITH (close above the EMA and a buy, or below and a sell), AGAINST (the other way).
- **C2 long trend of the chart itself:** close of the signal candle against EMA(200) of the chart's closes. WITH / AGAINST
  as C1.
- **C3 volatility regime:** ATR(14) of the signal candle (`pine_ta.atr`) ranked among the ATR(14) of the 250 candles
  ending with it. LOW (rank share below 1/3), MID, HIGH (above 2/3).
- **C4 trading hours (1-hour and 4-hour charts only):** server hour of the OPEN of the signal candle (server time = New
  York + 7 as the project assumes; known exceptions I-038, I-039). 1-hour: H00-05, H06-11, H12-17, H18-23. 4-hour: each of
  the six candle hours its own bucket.
- **C5 cost share:** the spread at the close of the signal candle divided by 1.5 x ATR(14) of that candle (the standard
  stop distance), i.e. the spread in R. LOW (below 0.02), MID (0.02 to 0.05), HIGH (above 0.05).

## Stage A: the walk-forward of each condition (no setup is selected)

For each condition and bar size (C1, C2, C3, C5 on daily, 4-hour, 1-hour; C4 on 4-hour and 1-hour: 14 tests):
- Test years 2001 to 2018; learning window = the 36 months before (fill time decides the window), as WF01.
- In the learning window, the trades of ALL units of the bar size are pooled per bucket; the bucket with the highest
  weekly score (one-sample t of the weekly sums of R, weeks with a trade only, at least 10 weeks; the score of the pass rule)
  is chosen (ties: the bucket listed first above). A bucket needs at least 1,000 learning-window trades.
- In the test year, only the trades of ALL units in the chosen bucket are kept.
- Result per test: those test-year trades pooled over all years: trades, mean R, weekly score; also, as description, the
  mean R of all test-year trades of the bar size (no filter) and the difference.

**A condition counts as useful on a bar size when the kept test-year trades have a mean R above 0 AND a weekly score of
at least 2.80** (one-sided 5% split over the 20 walk-forward tests of WF01, WF02 and EDGE-1, 0.05 / 20; normal
approximation).

## Stage B (only for the condition and bar size pairs that are useful in stage A)

The menu of each such pair is the units of that bar size with their trades restricted to the bucket chosen in each fold
(as in stage A). On that menu, WF01 (best unit per chart) and WF02 (5 best rules over all charts) are repeated exactly as
their frozen texts say, except for the restriction, with the bar 2.80 for each of them; each counts as one more test in a
later count (the bar of stage B is not changed after stage A).

The trades in stages A and B are the stored trades of units that hold one position at a time; leaving out a trade does
not let in a trade that its open position had blocked. So the filtered sets are a description of the trades under the
condition, not an exact simulation of a filtered unit. A pair (condition, bar size, selection method) that passes stage B
is rebuilt as a filtered unit list and simulated exactly on the discovery candles (the same walk-forward repeated on the
exact trades) before a separate frozen text takes finalists to confirmation (2019-01-01 to 2022-11-30), validation
(2022-12-01 to 2025-11-30), the sealed period on the owner's computer and the demo, as D-170.

## If nothing is useful

Reported in full. The next stage of D-170 point 1 is then indicator settings (lengths changed), which needs new
simulations on discovery candles, judged by the same walk-forward.

## Counting

No new unit simulated in stages A and B: N in units does not grow. 14 tests in stage A (and 2 per pair in stage B),
logged as tests of conditions and selection methods.
