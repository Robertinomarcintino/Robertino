# EDGE-2 — do other indicator settings, chosen by walk-forward, make the setups profitable? (discovery data only)

Frozen before the settings lists exist and before any computation of this test. Next stage of D-170 point 1 under the
owner's O-236 ("improve it exactly according to your steps and start programme for finding the edge"), after EDGE-1
(run P3-0262: none of the five market conditions useful). Every value below is the LEAD'S, not the owner's; nothing here
is a test of a rule of his.

## The lists (new simulations, discovery candles only)

- Level "alone" (each indicator on its own), the charts of group A with long history, bar sizes D1, H4 and H1, both sides,
  fill at the close of the signal candle, the standard frame (stop 1.5 x ATR(14), the opposite signal closes and reverses,
  no target), every other value as in the lists EX01 / EX02 / EX03.
- Settings: each indicator's main length parameter(s) multiplied by L in {0.5, 1, 2} and its main multiplier by M in
  {2/3, 1, 1.5}, all combinations (L = 1 and M = 1 are the published defaults). Integers are rounded to the nearest
  whole number, at least 1 (at least 2 where the indicator needs 2); where a parameter takes only whole numbers on the
  platform and M gives a fraction, the nearest whole number is used and the row says so.

| indicator | L applies to | M applies to |
|---|---|---|
| ai_neural_trend | ai_speed | atr_mult |
| ai_st_knn | atr_len | factor |
| alphatrend | period | coeff |
| chandelier | length | mult |
| cm_slingshot | slow_len and fast_len together | — |
| cm_ultima | length and length2 together | — |
| hull_suite | length | — |
| ml_adaptive_st | atr_len | factor |
| nw_rqk | bandwidth | — |
| ott | length | percent |
| pattern_scan | pivot_left and pivot_right together | — |
| pivot_st | pivot_period | factor |
| sr_logreg | pivot_len | — |
| supertrend | periods | multiplier |
| tma_overlay | len1 to len4 together | — |
| ut_bot | atr_period | key_value |
| zlma_levels | length | — |
| ict_turtle, ict_unicorn, ml_nn_engine, pro_scalper | defaults only (time windows, structure or many linked lengths) | — |

- Run with `run_level --period discovery` (zone 1 only; no marker needed) and the smallest random comparison the runner
  allows (the walk-forward below does not use it). Order D1, then H4, then H1; all three are run whatever the earlier
  ones show. Every new unit is counted in N.

## The tests (walk-forward 2001 to 2018, as WF01; fill time decides the window)

A "rule" = one indicator setup with its keys, side and frame, without its settings; a "variant" = the rule with one
(L, M). On each bar size:

1. **Tuning per rule (PLAN section 4):** in each learning window (36 months), each rule takes the variant with the
   highest weekly score over all its charts together (at least 300 trades; ties: L = 1, M = 1 first, then smaller L,
   then smaller M); in the test year, that variant's trades on all charts. All rules' tuned trades pooled over all years.
   Description beside it: the default settings (L = 1, M = 1) of the same rules in the same years.
2. **WF01 on the settings menu:** exactly `WF01-SELECT.md` (best unit per chart), the menu = all variants.
3. **WF02 on the settings menu:** exactly `WF02-RULES.md` (5 best variants over all charts), the menu = all variants.

**Each of the nine tests (three per bar size) counts as working when its pooled test-year trades have a mean R above 0
AND a weekly score of at least 2.92** (one-sided 5% split over the 29 walk-forward tests of WF01, WF02, EDGE-1 and
EDGE-2, 0.05 / 29; normal approximation).

## What follows

A test that works gives its candidates from the last learning window (2016-01-01 to 2018-12-31): for test 1 the tuned
variants of the rules, for tests 2 and 3 as in WF01 / WF02; at most 30, ranked by their learning-window score, frozen in a
separate text before any later period is read for them; then confirmation, validation, the sealed period on the owner's
computer and the demo (D-170). If none works, the result is reported in full and the staged path ends for these
indicators.
