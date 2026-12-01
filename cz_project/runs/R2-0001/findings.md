# R2-0001 — runner predictors, entry benchmark, pyramiding into runners (BASE, TRAIN windows only)

Saved by the orchestrator from the analyst's hand-back (condensed; every number is in the csv tables in
this folder; reproduce with `python research/anatomy_r2.py all`). Same sample as R1: 243,180 jump-free
unit-1 trades, 6,720 series-pairs, bars cut at each series' train end (asserted). Net R uses cm-0.2.
runner3 = +3R touched before −1R within 55 bars of the entry fill, unmanaged path.

## Part 1 — script entry vs random entry (P1_real_vs_random_entries, P1b_by_stop_distance_bucket)
Random entries: 5 per real trade, seed 20261201, risk-matched to the real stop-distance mix; CI = bootstrap over series (B=400).
- runner3, real vs random bars inside the same strict bull/bear regime: 1D-1H 13.5% vs 13.6% (diff −0.001, CI [−0.003, +0.001]); 1D-4H 13.6% vs 13.2% (+0.003 [−0.001, +0.007]); 1W-1D 15.3% vs 17.7% (−0.024 [−0.028, −0.020]).
- Unmanaged close R at 21 bars, real minus regime-matched random: +0.022, +0.060, −0.055; at 55 bars +0.055, +0.102, −0.189.
- Real minus fully random bars: runner3 −0.007, −0.007, −0.022; 21-bar R −0.032, −0.045, −0.047.
- Reading: the EMA regime is the content; the pullback / rejection / %R / S-R trigger adds a small positive 21-bar effect on the hourly pairs, none on the runner rate, and is negative on 1W-1D.

## Part 2 — what predicts a runner at the signal bar (P2_*)
- Univariate AUC (1D-1H / 1D-4H / 1W-1D): EMA200 slope .554/.552/.558; EMA50−EMA200 stack .548/.562/.542; pullback depth .552/.510/.543; 50-bar signal-timeframe momentum .541/.544/.524; ATR14/ATR100 .436/.455/.466 (low is better); proximity to 55-bar extreme .443/.487/.473 (nearer is worse); S/R zone touched .459/.480/.465 (touched is worse). Weak (0.47–0.54): confirmed pivot, %R states, signal-timeframe ADX and its change, trend age, 63/126/252-bar momentum, stock-market regime, efficiency ratio.
- Halves agree in sign for 62 of 66 feature × pair rows.
- Logit on 22 features fitted on half 1, scored on half 2: AUC 0.631 / 0.598 / 0.606. Stop distance alone: 0.664 / 0.634 / 0.639. Features within stop-distance buckets: 0.586 / 0.560 / 0.563.
- Second-half top vs bottom score quintile: runner3 21.5% vs 6.7%, 19.8% vs 8.2%, 22.8% vs 8.7%; managed gross R +0.023 vs −0.062, +0.070 vs −0.058, +0.059 vs +0.051.
- Reading: runner rate is partly predictable, mostly through stop distance and trend-quality / volatility state; the payoff in gross R is small (0.09–0.13R spread on hourly pairs, none on 1W-1D). The R-based runner rate is partly a stop-distance statistic.

## Part 3 — pyramiding into runners (P3a, P3b, P3c)
- After open profit +1R: +3R before returning to entry 27.7 / 27.6 / 30.9%; after +2R: 57.6 / 57.7 / 60.2% (below the driftless benchmarks 33% and 67%; window and tie rules explain part).
- Top vs bottom EMA200-slope quintile, +3R after +1R: 31.7% vs 24.4%, 30.7% vs 22.1%, 35.7% vs 26.1% (same sign both halves). Low vs high ATR14/ATR100: 31.1% vs 23.0%, 29.4% vs 25.5%, 32.7% vs 27.3%.
- Hypothetical add at the first pullback after +1R / +2R with a 1.5 ATR stop: own R no better than the script's adds (21 bars: +0.036 / +0.046 vs +0.033 on 1D-1H; +0.140 / +0.139 vs +0.120 on 1W-1D); halves not stable.

## Part 4 — ranges vs trends (P4_*)
- Efficiency ratio AUC 0.50–0.52; mild positive link on 1D-1H only, flat or reversed elsewhere.

## Rules the data supports (all weak to moderate; thresholds are train top-quintile cut-offs)
1. Higher-timeframe momentum gate: d × (close_sig[j] − close_sig[j−50]) / ATR14_sig[j] ≥ 5.2 (1D-1H), 4.75 (1D-4H), 5.5 (1W-1D). ~20% of trades; gross +0.078 / +0.091 / +0.128 vs −0.062 / −0.055 / +0.014 for the rest. Net still negative at cm-0.2.
2. Trend-quality gate: d × (EMA200 − EMA200[20]) / ATR14 ≥ 0.98 / 0.88 / 1.06. runner3 17.0 / 16.0 / 19.4% vs 10.2 / 10.1 / 11.0% bottom quintile; gross +0.015 / +0.015 / +0.106.
3. Pyramid only if rule 2 holds and ATR14/ATR100 ≤ 0.88 at the add (continuation 31% vs 23–24%); add's own R not shown to improve.
4. Volatility contraction ATR14/ATR100 ≤ 0.88 at entry: runner enrichment without profit payoff.
5. Minimum stop distance ≥ 1.5 ATR (R1 H3) — probably explains part of rules 2 and 4.

## Not supported by the data
- The signal bar being better than a random bar in the same trend.
- Entering at S/R zones or fresh pivots (lower runner rate: 12.0% vs 16.3%; 12.8% vs 14.6%).
- Breakout-style entries near an N-bar extreme (9.2% vs 16.1% on 1D-1H).
- %R exhaustion state; ADX level or rising ADX; trend age; long-horizon entry-timeframe momentum; stock-market regime; efficiency ratio as a trend filter.
- Timing pyramids by open profit or first pullback.

## Limitations
Random-entry stops omit S/R-zone widening (handled by risk matching, not perfectly). S/R flag inferred from the grade. Part 3 uses unmanaged paths. One logit fit per pair, no CI on AUC. 1D-4H index thin (n=172). All in-sample on train.
