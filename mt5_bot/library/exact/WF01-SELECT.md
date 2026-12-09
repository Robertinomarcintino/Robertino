# WF01 — does choosing the best setup per chart work on later data? (discovery data only)

Frozen before any computation of it. Step 1 of D-170 (the staged path for focused and tuned setups), approved by the
owner on 2026-12-09 (O-235: "apply your testing logic and run it with focus on real edge"). Every value below is the
LEAD'S, not the owner's; nothing here is a test of a rule of his.

## Question

The owner's idea (O-234): a setup "might be profitable long run on some specific ticker and time frame compare to
others". The statistical question behind it: if, for one chart (one instrument, one bar size), we pick the setup that
did best in the past, does that pick keep making money afterwards? If yes, focusing on the best setup per chart is a
real method; if not, the "best ticker and setup" is luck.

This is answered with a walk-forward test inside the discovery period (up to 2018-12-31), the method PLAN section 4
prescribes for anything fitted in discovery. No candle of 2019 or later and no trade with a fill after 2018-12-31 is
used: the script keeps only the rows marked zone 1 while it reads each per-trade file, drops every other row unread
beyond its zone mark, and stops with an error if a kept row has a fill after 2018-12-31.

## Data (no new simulation; every unit below is already counted in N)

The zone-1 trades (net R after spread, commission and slippage, column `r_after_commission`) of the finished lists on
long-history charts:

| bar size | lists (runs) |
|---|---|
| daily (D1) | EX01 (P3-0201), EX06 buys only (P3-0219), EX07 sells only (P3-0220), PX01 pairs (P3-0229), PB01 pullback (P3-0245), XS01 structure exit (P3-0249) |
| 4-hour (H4) | EX02 (P3-0208), PX02 pairs (P3-0237) |
| 1-hour (H1) | EX03 (P3-0214), PX03 pairs (P3-0240) |

Not used: the recent-history lists (other zone dates) and the three stopped runs (P3-0238, P3-0243, P3-0255: only some
of their charts were run, so their menus would differ between charts).

The menu of a chart = every unit of these lists on that chart (instrument and bar size).

## The walk-forward

- Test years Y = 2001, 2002, ..., 2018. Learning window of Y: the 36 months before it (1 January of Y-3 up to
  31 December of Y-1). Test window: the calendar year Y. A trade belongs to the window of its fill time.
- A unit can be picked for (chart, Y) when it has in the learning window at least 60 trades (30 on daily candles) and a
  weekly score (one-sample t of the weekly sums of R, week of the entry, weeks with a trade only, at least 10 weeks; the
  same score as the pass rule) that is defined.
- The pick: the unit with the HIGHEST learning-window score on that chart (ties: the lower unit id). Every chart-year
  with at least one unit that can be picked gives one pick, whatever its score.
- Its test-year trades are recorded (all trades of the picked unit with a fill in year Y; zero trades is recorded as
  zero trades).
- Baseline of the same chart-year: the average over ALL units that could be picked of their test-year mean R (units
  with no test-year trade left out); the premium of the pick = its test-year mean R minus that baseline.

## The result and its bar (stated before any number exists)

Per bar size (D1, H4, H1), all picks together, as one stream of trades:
- trades, mean R, weekly score of the pooled test-year trades (weeks with a trade only);
- share of chart-years whose pick made money in its test year;
- mean premium of the pick over the baseline.

**Per bar size, the method "pick the best setup of the chart" counts as working on discovery data when the pooled
test-year trades have a mean R above 0 AND a weekly score of at least 2.39** (one-sided 5% split over the three bar
sizes, 0.05 / 3; normal approximation).

Also printed, as description only (not a second test): the same with the 5 best units per chart-year (equal weight per
trade).

## What follows (D-170)

- For a bar size where the method works: finalists = on each chart of that bar size, the unit with the highest score in
  the last learning window (2016-01-01 to 2018-12-31), at most 30 over all bar sizes, ranked by that score. Frozen in a
  separate text before any later period is read for them. Then confirmation (2019-01-01 to 2022-11-30, thresholds T1 to
  T8 of PLAN section 3.1 at standard sizing, one instrument and one bar size as the owner's unit, section 11.1; the
  instrument-group test P3 does not apply), at most 3 to validation (2022-12-01 to 2025-11-30), one to the sealed
  period on the owner's computer.
- Stated limit: the lead has already seen the later-period results of these default-setting units in total (sections
  of runs P3-0201 to P3-0258), so confirmation and validation are not fully clean for them; the sealed period and the
  demo are the clean judges.
- For a bar size where the method does not work: "pick the best setup of a chart" is reported as not working on
  discovery data for these setups. The next step is new variants (higher-timeframe trend filter, side, settings),
  judged by the same walk-forward before anything goes further.

## Counting

WF01 simulates nothing new: N does not grow by units. It is three tests of a selection method (one per bar size),
logged as such.
