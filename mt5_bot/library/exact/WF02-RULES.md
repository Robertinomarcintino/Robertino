# WF02 — does choosing the best RULE over all charts of a bar size work on later data? (discovery data only)

Frozen before any computation of it, after the result of WF01 (run P3-0260: picking the best setup per chart did not work
on any bar size). Second step of D-170 point 1, under the owner's O-235 ("apply your testing logic and run it with focus on
real edge"). Every value below is the LEAD'S, not the owner's; nothing here is a test of a rule of his. This is NOT his
per-ticker idea (O-234); it is the opposite question, written because of the WF01 result: is there a rule that keeps working
across many charts?

## Question

A rule (one indicator setup with its entry, side, stop and exit) is run on every chart of a bar size. If we pick the rules
that did best over all those charts together in the past, do they keep making money afterwards? Pooling about 40 to 53
charts gives each decision many more trades than one chart does (the power problem named in D-170).

## Data, windows, reading

As in `WF01-SELECT.md` (frozen, SHA-256 f85724a3...): the zone-1 trades (net R) of the same ten finished lists, test years
2001 to 2018, learning window = the 36 months before the test year, a trade belongs to the window of its fill time, only
zone-1 rows read, stop if a kept row has a fill after 2018-12-31. The same cached sums per (unit, year, week) as P3-0260
are used (their SHA-256 are in `research/p3_exact_audit/tables/wf01_inputs_P3-0260.csv`).

A rule = the unit id without its chart part (the rule code before the first "|"), within one bar size. Its trades in a
window = the trades of all its units on all charts of that bar size, pooled (weekly sums over all charts).

## The walk-forward

- A rule can be picked for (bar size, Y) when it has in the learning window at least 300 trades over all its charts and a
  defined weekly score (the same score as WF01 and the pass rule: one-sample t of the weekly sums of R, weeks with a trade
  only, at least 10 weeks).
- The picks: the 5 rules with the HIGHEST learning-window score (ties: lower rule code).
- Their test-year trades (all charts, fill in year Y) are pooled, equal weight per trade.
- Baseline of (bar size, Y): the average over ALL rules that could be picked of their test-year mean R (rules with no
  test-year trade left out); premium of a pick = its test-year mean R minus that baseline.

## The result and its bar (stated before any number exists)

Per bar size (D1, H4, H1), all picks of all years together, as one stream of trades: trades, mean R, weekly score;
share of rule-years whose pick made money; mean premium.

**Per bar size, the method "pick the 5 best rules over all charts" counts as working on discovery data when the pooled
test-year trades have a mean R above 0 AND a weekly score of at least 2.64** (one-sided 5% split over the six walk-forward
tests WF01 and WF02 together, 0.05 / 6; normal approximation). WF01's own bar (2.39) is not changed.

Also printed, as description only (not a second test): the same with the single best rule.

## What follows

- For a bar size where it works: the 5 rules of the last learning window (2016-01-01 to 2018-12-31) go, as one portfolio
  over all charts of that bar size, into a separate frozen text before any later period is read for them; then
  confirmation 2019-01-01 to 2022-11-30 (thresholds T1 to T8 of PLAN section 3.1 at standard sizing), validation
  2022-12-01 to 2025-11-30, the sealed period on the owner's computer, demo. The same stated limit as WF01: the lead has
  seen later-period totals of these default-setting units, so the sealed period and the demo are the clean judges.
- For a bar size where it does not work: reported as not working on discovery data.

## Counting

No new simulation; N does not grow by units. Three more tests of a selection method, logged as such (six with WF01).
