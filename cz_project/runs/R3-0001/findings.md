# R3-0001 — entry-method event study (TRAIN windows only)

Saved by the orchestrator from the analyst's hand-back (condensed; all numbers are in the T*.csv tables here;
reproduce with research/entries_r3.py and entries_r3_tables.py). Classes fx, metal pairs, crypto, index.
Main pairs 1W-1D, 1D-4H, 1D-1H (~5,000 series); 4H-15m and 1H-15m exploratory. Cost model cm-0.3.
Same stop and exit for every entry type and benchmark: stop = further of (signal-bar extreme ∓ 0.5 ATR) and
1.5 ATR from the next-bar-open fill; after +1R a 3-ATR chandelier from the highest close; max hold 120 bars.
"Net" = managed R after costs. CIs are bootstraps over series (B=300) and optimistic (series are correlated).
G1 = higher-timeframe momentum gate (PREREG 20 thresholds).

## Benchmarks (net R per trade)
| Pair | Script entries | Random bar in EMA regime | Random bar with G1 |
|---|---|---|---|
| 1W-1D | +0.130 | +0.006 | +0.057 |
| 1D-4H | −0.156 | −0.366 | −0.429 |
| 1D-1H | −0.278 | −0.332 | −0.405 |
G1 alone is not an entry: random G1 bars lose about as much as random regime bars.

## Ranking, pooled over the three main pairs (T3, T3b)
| Entry type | Events | Net R (half 1 / half 2) | PF | vs matched random bar |
|---|---|---|---|---|
| E3 squeeze breakout + G1 | 85,552 | +0.406 (+0.650 / +0.125) | 1.47 | +0.62 [0.57, 0.66] |
| E4 pullback in G1, depth > 3 ATR | 124,824 | +0.175 (+0.251 / +0.078) | 1.20 | +0.37 [0.35, 0.40] |
| E4 pullback in G1, all | 212,410 | +0.123 (+0.199 / +0.035) | 1.14 | +0.32 [0.30, 0.34] |
| E8 NR7 continuation in G1 | 92,382 | +0.098 (+0.135 / +0.066) | 1.13 | +0.30 [0.27, 0.33] |
| E2x breakout of strong HTF level + G1 | 155,261 | +0.090 | 1.11 | +0.30 |
| E3 squeeze breakout without G1 | 389,070 | −0.078 | 0.91 | +0.10 |
| E6 exhaustion dip | 34,794 | −0.192 | 0.78 | −0.007 [−0.03, +0.03] |
| E7 liquidity sweep | 245,897 | −0.174 | 0.77 | +0.007 [−0.007, +0.022] |
| E1 multi-touch level rejection (≥3 touches) | 1,928,631 | −0.258 | 0.67 | −0.076 [−0.09, −0.06] |
| E2 level breakout + retest | 1,897,546 | −0.231 | 0.72 | −0.049 [−0.06, −0.04] |
| E5 value-area rejection (time-at-price) | 72,933 | −0.279 | 0.67 | −0.10 [−0.13, −0.06] |
Touch count (2, 3, 4+), level age and pivot source make no difference for E1. E5 "retest + G1" looks positive
only through trend extension (−0.018 when within 2 ATR of EMA50). Share of series (≥20 events) net positive:
E3+G1 60%, E4 53%, NR7 49%, strong-level modules 25%.

## By pair (E3 + G1)
1W-1D +0.551 (halves +0.836 / +0.191), PF 1.61, n=65,155: fx +0.516 (long +0.53, short +0.51 — not drift),
metals +0.535, index +1.42. 1D-4H −0.022 (metals +0.364, fx −0.075). 1D-1H −0.065 (metals +0.353, index +0.548,
crypto +0.181, fx −0.217). Metals and indices on hourly pairs are long-positive / short-negative: partly drift.
E4 by pair: 1W-1D +0.212, 1D-4H +0.006, 1D-1H −0.096; metals positive on all three (+0.44 / +0.59 / +0.49).

## Confirmation stacking and the multi-timeframe stack
On 1W-1D with G1, net by number of entry types agreeing within 3 bars: 1 → +0.276 (PF 1.31), 2 → +0.351 (1.44),
3+ → +0.495 (1.78), stable in both halves. Flat or negative on the hourly pairs. The EMA50/200 + signal-timeframe
stack adds ≈0 over G1. Out-of-half logistic AUC 0.51–0.57: not usable beyond 1W-1D.

## 15-minute pairs (exploratory, ~2 months of train per series)
Every entry type is net negative (−0.5 to −0.65R): cost ≈ 0.6R per trade against a gross lift of at most +0.15R.

## Proposed entry specification (at most three types, same stop)
1. Squeeze breakout in momentum direction [strong on 1W-1D, moderate on hourly metals/index, not on hourly fx]:
   range ratio (20-bar range / 100-bar range) on bar i−1 with percent-rank over the previous 250 values ≤ 20;
   bar i closes above the highest high of bars i−20…i−1 (mirror for shorts); G1 true; no same-direction event in the last 5 bars.
2. Pullback continuation in G1 [moderate]: prior 20-bar high minus the lowest low of bars i−3…i−1 ≥ 1.0 ATR (≥ 3.0 preferred);
   that low between EMA50 − 0.25 ATR and max(EMA20, EMA50); bar i closes above the high of bar i−1 and bar i−1 did not
   close above bar i−2's high.
3. NR7 continuation in G1 [weak–moderate]: bar i−1 range ≤ the minimum of the last 7 ranges and > 0.1 ATR; G1 true;
   bar i closes above the high of bar i−1.
Caveat: net per trade in the second half of train is about a third (E3) to a sixth (E4) of the first half.

## Failed
Multi-touch S/R rejection; level breakout + retest; liquidity sweeps; %R exhaustion dips; value-area rejection;
plain G1 or trend stack as an entry; inside bars; squeeze breakout without G1.

## Limitations
In-sample on train; one exit rule; ~45 labels × 5 versions with no multiple-testing correction; pooled numbers
dominated by 1W-1D fx (~70% of E3 events); the level modules use a pivot-cluster definition, not the script's zones.
