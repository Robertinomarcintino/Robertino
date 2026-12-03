# Stage 3 signal side (programme v1.6 section 3c)

Signals only. No trade outcome, no performance statistic. The simulator in `../sim/` consumes `build()`.

```python
from research.p3_setups import signals
df = signals.build(bars, tf, setup)       # tf in H1/H4/D1, setup in signals.SETUPS ("S1".."S13")
signals.applicable(setup, tf, group)      # S7, S8: H1 only; S10: H1 and index / etf_us / share_* / commodity
signals.swings(bars)                      # (swing_high_price, swing_low_price, known_at_index)
```

`bars`: one instrument, columns as `research.p3_search.harness.load_unit` returns them
(`p3_atlas.common.PRICE_COLS`): `time` (epoch s, server time), `open`, `high`, `low`, `close`, `tick_volume`.
Time-ordered, already trimmed to the valid history (D-034). `build` raises `ValueError` for S7/S8/S10 on H4/D1.

Output columns, one row per signal, sorted by `i_sig` (long before short on the same bar):
`i_sig, side, entry_type, entry_price, stop_price, expire_bars, cancel_level, cancel_side, natural_target, A,
trend_ok, session_ok, uses_entry_open, setup`. Meaning exactly as in the interface brief. `stop_price` is the
structural stop only (no 0.5 A floor, no 4 A cap, no spread). `A` = ATR(20) Wilder of the engine
(`sim.features.atr_wilder`), NaN for the first 19 bars (no signal is produced while A or an EMA is NaN).

## How it is built
* Every kernel (numba, `_kernels.py`) is written for the LONG side. The short side runs the same kernel on the mirrored
  series (o,h,l,c -> -o,-l,-h,-c; ATR unchanged; EMAs exactly negated; trend flags swapped), so long and short are
  exact mirror images. Prices are negated back.
* Look-ahead: row i_sig uses bars <= i_sig only (tested by prefix invariance). Exceptions: `session_ok` reads the open
  time of bar i_sig+1 (as specified; for the last bar t+step is assumed) and S10 reads open[i_sig+1] (below).
  Prefix constant K: 0 for every setup except S10 (K = 1); `session_ok` is exact for i_sig < n-1.
* `trend_ok`: engine features `htf24_close_vs_ema20_A > 0` and `htf24_ema20_slope_A > 0` (long), both `< 0` (short);
  last COMPLETED higher bar only (bars 24 times longer: H1 = server day, H4 = 4-day buckets, D1 = 24-day buckets, all
  aligned to the epoch as in the engine); "rising" is the engine's 5-higher-bar slope. NaN gives False.
* `session_ok`: 9 <= hour(open of bar i_sig+1, server time) <= 18 on H1; True on other timeframes.
* Speed: 13 setups on 124,024 real H1 bars (EURUSD): 0.8 s (after the numba cache is warm; first call compiles).

## Rules as implemented (long side; short is the mirror)
A = ATR(20) at the signal bar throughout. EMA = pandas `ewm(span, adjust=False, min_periods=span)` of the close.
Swing high at j: high[j] >= every high of bars j-3..j+3 (ties count); swing low likewise; known at bar j+3.

* **S1** Break bar b: close[b] >= EMA50[b] + 0.25 A, close[b-1] < EMA50[b-1], and at least 8 of closes b-10..b-1 below
  their own EMA50. For r in b+1..b+12 in order: if low[r] <= EMA50[r] + 0.1 A and close[r] > EMA50[r] -> signal at r
  (first such bar only); else if close[r] < EMA50[r] - 0.25 A the break is void. Market. Stop = min(low[b..r]) - 0.25 A.
* **S2** Bar i: low[i] >= high[i-2] + 0.3 A and close[i-1] - open[i-1] >= 1 A. Limit buy at low[i], 24 bars,
  cancel_level = high[i-2] (cancel_side -1, a close below it). Stop = high[i-2] - 0.25 A.
* **S3** Latest swing high known at bar i; "first close above": close[i] > it and no earlier close since it became
  known (the break is consumed even if the other conditions fail). close[i] - min(low[i-4..i]) >= 2 A. Block = last bar
  with close < open among i-5..i-1 (none: no signal). Limit buy at high[block], 48 bars, cancel_level = low[block]
  (cancel_side -1). Stop = low[block] - 0.25 A.
* **S4** Candidate level = most recent swing low with age i - j >= 10 that no bar has traded below since it formed
  (no low < level in j+1..i-1). Signal if low[i] < level and close[i] > level. Market. Stop = low[i] - 0.25 A.
* **S5** Level = low of the previous existing server day (day = time // 86400; D1: previous Monday-based server week).
  Signal if no earlier bar of the current day/week traded below it, low[i] < level, close[i] > level. Stop = low[i] - 0.25 A.
* **S6** Gap bar i as S2 but body of bar i-1 >= 0.75 A; there is an S4 or S5 sweep bar s in max(i-8, last signal+1)..i-1
  (the most recent one is used). Limit buy at low[i], 24 bars, cancel_level = high[i-2] (-1). Stop = low[s] - 0.25 A.
  One signal per sweep (sweeps up to the signalling bar are consumed). Dropped if the stop is not below the limit price.
* **S7** (H1) Server-day VWAP of typical price (H+L+C)/3 weighted by tick volume, volume-weighted standard deviation
  (population) of the typical price, cumulative from the first bar of the day, including bar i. From the 6th bar of the
  day: close < VWAP - 2 sd and VWAP - close >= 0.5 A. Market. Stop = low - 1 A. natural_target = VWAP at bar i.
* **S8** (H1) Same VWAP. At least 6 earlier bars in the day, every earlier close of the day above its own running VWAP,
  low[i] <= VWAP[i] and close[i] > VWAP[i], and no earlier signal that day. Market. Stop = low - 0.5 A.
* **S9** range >= 2 A; tick volume >= 2 x mean of the 20 PRECEDING bars; low[i] <= every low of bars i-19..i;
  close[i-11] - close[i-1] >= 3 A; close >= (high+low)/2. Market. Stop = low - 0.25 A.
* **S10** (H1) Break = time[k]-time[k-1] > 6 h. Bar k is the first bar after it and time[k+1]-time[k] <= 6 h.
  Signal if open[k+1] <= close[k-1] - 1 A[k]. i_sig = k; entry at open[k+1]; stop = open[k+1] - 1.5 A[k];
  natural_target = close[k-1]; `uses_entry_open` = True. LIMITATION: the row is not known at the close of bar k: it needs
  open[k+1] (the entry price itself), so the simulator must treat it as an order placed at that open. Nothing beyond that
  open is used. Exact for i_sig <= n-2.
* **S11** Swing points (highs and lows pooled) with j in [i-250, i-4] (known by bar i-1; needs i >= 250). Below
  P = close[i-1], from the highest such point downward, build clusters greedily (a point joins while all members stay
  within 0.25 A of the mean); the first cluster with >= 3 points gives the level (its mean). Signal if
  level - 0.5 A <= low[i] <= level + 0.1 A, close[i] > level, close[i] >= (high+low)/2. Market.
  Stop = min(level - 0.75 A, low[i] - 0.25 A).
* **S12** Level as S11 but nearest ABOVE close[b-1] (clusters built upward), at bar b. Break: close[b] > level + 0.5 A
  and closes b-10..b-1 all < level. Within b+1..b+12 the first bar r with low[r] <= level + 0.1 A and close[r] > level
  (level fixed at b; the spec names no cancel rule). Market. Stop = low[r] - 0.25 A (A at r).
* **S13** EMA20 > EMA50, htf trend up (trend_ok), low > EMA20 on each of the 5 bars i-5..i-1, low[i] <= EMA20[i],
  close[i] > EMA20[i] and close[i] > open[i]. Market. Stop = low - 0.5 A. All rows have trend_ok True.

## Open details decided (most literal reading; nothing tuned on outcomes)
1. Swing ties: equal highs/lows inside the 7-bar window all count as swings (>=, <=); a flat double top gives two points.
2. `swings()`: arrays of length n; known_at_index[j] = j + 3 for every j; prices NaN for j < 3 and j > n-4.
3. "At least" is >=, "more than"/"below"/"above" are strict, throughout.
4. S1: "crosses" additionally requires the previous close below its EMA50; a void break (close > 0.25 A below the EMA) is
   checked on bars b+1..r-1; the stop's "since the break" includes the break bar and the retest bar; the first retest
   ends the scan; when two breaks give the same retest bar the earlier break is used.
5. S3: swing known at bar i (j <= i-3); "first close above" is consumed by the first close above, whether or not the 2 A
   and block conditions then hold; "lowest low of the last 5 bars" includes the signal bar; "the 5 bars before" is
   i-5..i-1; the limit price may lie above the current price (the simulator decides the fill).
6. S4: "unbroken" = no bar has traded below the level (a wick counts, not only a close), so a level is used up by its
   first sweep; "latest" = the most recent swing low that is both >= 10 bars old and unbroken.
7. S5: "previous day" = previous existing server day (closed days skipped); same "unbroken" rule applied to the current
   day (week on D1); the 10-bar age does not apply; on H1 and H4 both use the server day; weeks start on Monday.
8. S6: the gap triple may include the sweep bar or precede it; gap bar i in s+1..s+8; most recent sweep; one signal per
   sweep; rows with stop >= limit price are dropped.
9. S7: VWAP price = (H+L+C)/3; sd = volume-weighted population sd; "that distance" = VWAP - close (not the distance
   beyond the band); days with zero tick volume so far give no signal; "6th bar" = 6 bars so far including bar i.
10. S8: "at least 6 bars" = 6 earlier bars (the 7th bar of the day at the earliest); each earlier close is compared with
    the VWAP of its own bar; "first bar that touches" = once per day.
11. S9: "its 20-bar mean" = the 20 bars before (as the engine's vol_ratio20), "20-bar low" includes the bar itself with
    ties allowed, the "fall of 3 A in 10 bars" is measured close to close over the 10 bars BEFORE the bar
    (close[i-11] to close[i-1]), upper half includes the midpoint.
12. S10: break = consecutive-bar gap > 6 h; the second bar must belong to the same session (gap to the first <= 6 h);
    A taken at bar k (= i_sig); stop measured from open[k+1]; only 1 A "at least" below.
13. S11/S12: swing points = highs and lows pooled; window j in [i-250, i-4]; full window required (no signal before bar
    250); reference price = close[i-1] (the bar before); only points on the correct side of it are clustered; greedy
    clustering from the point nearest the price outward (first cluster with >= 3 points is "the nearest level");
    tolerance uses A at the signal bar; S12 "10 closes below it" = the 10 closes immediately before the break bar;
    S12 has no void rule (none in the spec).
14. S13: the htf trend is part of the setup (rows exist only when it agrees), the 5 bars are the 5 immediately before.
15. Forward-scanning setups (S1, S12) emit at most one row per signal bar and side.
16. The same bar can carry a long and a short row (different sides are independent); the runner handles one position per
    definition.
17. `session_ok` for the last bar assumes the next open at time + one bar step.

## Tests (`research/tests/test_p3_setups_signals.py`)
Prefix invariance (13 setups x H1 x 2 seeds, D1; optional real instrument), hand-built firing fixtures with exact
prices and near misses for every setup, long/short mirror symmetry (exact negation and around a constant), column and
dtype contract, trend/session filters against the engine, speed.

## Descriptive counts
`python -m research.p3_setups.signals.run_counts` writes `../tables/signal_counts.csv` (counts only).
