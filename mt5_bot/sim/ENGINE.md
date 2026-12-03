# Discovery engine (sim/features, outcomes, screen, costs, runners)

Status: first build, tested on synthetic fixtures and engine invariants only. No strategy was evaluated on real data.
Cost model `cm-mt5-0.1`. **Commission is not yet measured** (`costs.COMMISSION_MEASURED = False`; treated as 0). Every
summary carries `commission_notice` and `cost_model`.

## Modules
| file | role |
|---|---|
| `costs.py` | `SpreadTable.from_tsv` (7x24 median spread in points per symbol, last row per key wins, gaps filled with the n_days-weighted median of bucket medians), `spread_price`, `stress_slip_price` (50% of that hour's median spread, at least 1 point, per fill), `commission_price` (optional table, default 0) |
| `features.py` | 61 causal features (`FEATURES`, `compute_features`), `DISCOVERY_END = 1546300800`, `clip_discovery`, `trim_sparse_history`, `load_discovery_bars` (the only real-bar reader: clips to the unit's track end first, 2019-01-01 long / 2022-01-01 recent, then trims), `atr_wilder` |
| `outcomes.py` | `ExitRule`, `STANDARD_EXITS`, `simulate_outcomes` (arrays), `outcomes_for_bars` (DataFrame + cost table); result per bar and direction: `r`, `bars_held`, `exit_reason`, `mae_r`, `mfe_r`, `gap` |
| `screen.py` | `trades_from_mask`, `summarise`, `random_benchmark`, `screen_definition`, `screen_group`, `portfolio_episodes`, `portfolio_equity` |
| `runners.py` | `find_runners` -> `RunnerLabels` (LOOK-AHEAD targets for the atlas; never a feature; test enforces that `features` never imports it) |

## Price conventions (bars are BID; times are raw server time)
- Signal at the close of bar i, entry at the OPEN of bar j = i+1. A(i) = ATR(20) Wilder at the signal bar; stop distance D = `stop_atr` x A(i) is the R unit.
- Long: enters at open + spread[j], exits at bid. Stop hit when low <= stop. Short: enters at bid open, exits at ask = bid + spread[exit bar]. Stop hit when high + spread >= stop.
- Stop level = actual entry fill -/+ D. Gap through a stop (open already beyond it) fills at that bar's open. Stop wins over target / time in the same bar.
- Target fills at the target price (favourable gaps are not credited). Time exit at the CLOSE of the `time_bars`-th bar (entry bar = bar 1). Entries with i + time_bars > n-1 are NaN.
- Chandelier trail: highest high (short: lowest ask-low) since entry minus `trail_atr` x A(i) (A fixed at the signal bar), updated at each close, effective next bar, never loosened. Breakeven: after a bar reaches entry +/- `be_r` R the stop moves to the entry fill from the next bar. Trail first, then breakeven, higher stop wins.
- `r` = net result / D, after spread (entry side for long, exit side for short), optional stress slippage on every fill, and commission. `mae_r`, `mfe_r` >= 0, same conventions; the exit bar counts for MAE, and for MFE unless the exit is a stop.
- Exit codes: 1 stop, 2 target, 3 time, 4 trail stop, 5 breakeven stop.
- One-at-a-time (`trades_from_mask`): a trade from signal i occupies bars i+1 .. i+bars_held; the next signal may be on bar i + bars_held. A bar where both masks fire is ignored.

## Standard exits (`STANDARD_EXITS`)
`T8`, `T32`, `T128`: stop 2 A, time exit after 8 / 32 / 128 bars. `CH3`: stop 2 A, chandelier 3 A, max 256 bars. `TG2R`: stop 2 A, target 2 R, max 64 bars.

## Features (warm-up in bars, H1 figures; all float32, NaN during warm-up)
`A`(20) | `ret1_A ret4_A ret16_A ret64_A`(20,20,20,64) `tr_A`(20) `rv_ratio_20_120`(121) `A_pct120`(139) `A_pct500`(519) |
`bb_width_pct120`(139) `bb_z`(20) `er10`(11) `er40`(41) `adx14`(28) `plus_di14 minus_di14`(14) |
for N in 20/55/250: `dist_hhN_A dist_llN_A range_posN since_hhN since_llN`(N) |
`ema20/50/200_slope_A`(25/55/205) `ema_agree`(205) `consec_up consec_dn`(2) |
`body_share upper_wick_share lower_wick_share`(1) `inside_bar outside_bar`(2) `gap_A`(20) |
`vol_ratio20`(21) `vol_ratio_how60`(3361 on H1; needs >= 20 prior same-hour-of-week occurrences, uses up to 60) |
`hour weekday how`(0) | `pd_high_dist_A pd_low_dist_A pd_close_dist_A`(one day of bars) |
`htf{4,24}_{ret4_A, ema20_slope_A, close_vs_ema20_A, er10, adx14}` (last COMPLETED higher bar; 48-720 bars).
`features.warmup_bars(name, step)` rescales the day / week based ones for other timeframes. EMA values converge only after about 3x their span.

## Approximations and limits
- Screening only. `portfolio_equity` books realised R at the exit date at 0.5% of current realised equity, no marked-to-market, no portfolio risk cap, no swap. **The event-driven simulator of phase 2 is the authority.**
- Spread is the tick-statistics median by weekday and hour (quick-test table has few days per bucket); commission 0; no swap; the export `spread` column is not used.
- Order of events inside a bar is unknown; conservative choices above (stop first, trail/breakeven from next bar). Time exit at a bar close is optimistic by up to one bar of slippage versus a real next-open fill.
- Daily features use calendar days of raw server time; the previous-day group is the last existing group before the current bar's group.
- `numba` is not installed; nothing depends on it.

## Adding a feature
Write a function of the `Ctx` object (arrays `o h l c v t`, cached `A`, `ret_A`, `ema`, ...) returning a float array of length n that uses bars <= i only, and register it in `features.py`: `_add("name", warmup_bars, "description", fn)` (or `@register`). The generic tests in `tests/test_features.py` pick it up automatically from `FEATURES`: truncation/leakage comparison at several cut points, warm-up honesty (first valid index <= registered warm-up, no NaN afterwards), dtype and index alignment. A feature that fails must be fixed, not exempted. Never import `runners` from `features`.

## Discovery-only rule
Real bars must enter through `features.load_discovery_bars(path, symbol=None, tracks_csv=None)` (or be passed through `clip_discovery(bars, end)`). PLAN v1.2: the end epoch depends on the unit's track in `reports/universe_tracks.csv` and comes from `dataloader.period_bounds`: long 1546300800 (2019-01-01, also the default `DISCOVERY_END`), recent 1640995200 (2022-01-01). A unit of track none, or missing from the table, raises ValueError naming it. The loader clips first, then trims, then asserts no bar at or after the end survives. Bars past the track's end never reach features or outcomes.

## Modelling choices (fixed 2026-12-02, before any strategy run)
1. **Feature dtype:** every feature is float32, including flags, counts and calendar fields, because NaN cannot be held in int8.
2. **ATR:** A is the Wilder recursion (`ewm`, alpha 1/20) seeded with the first bar's true range, so the first valid bar is index 19. A is float64 for outcomes (`atr_wilder`) and float32 in the feature table.
3. **Zero-denominator features:** a flat bar gives 0 for `body_share` and the wick shares; zero movement gives 0 for `er`; zero std gives `bb_z` 0; a flat range gives `range_pos` 0.5. Bars with a zero denominator are therefore not NaN.
4. **Bollinger and volatility:** Bollinger width is `4*std/SMA20` with pandas ddof=1; `rv_ratio_20_120` uses the std of log returns; percentile rank is `rank(pct=True)` over a window that includes the current bar.
5. **EMA slope:** the slope is `(EMA_i - EMA_{i-5}) / 5 / A`, a 5-bar average per bar, to cut noise. `ema_agree` is the sum of the three slope signs (-3 to +3). EMAs start from bar 0 with `min_periods` equal to the span.
6. **Extreme windows:** HH/LL windows include the current bar. `since_*` is bars since the most recent bar holding the extreme (0 means the current bar).
7. **Volume ratios:** the 20-bar and same-hour-of-week means exclude the current bar. The hour-of-week mean needs at least 20 prior occurrences and uses up to 60, so its warm-up is 3,361 bars on H1.
8. **Higher timeframe:** "Last completed" means the group before the current bar's own group, not the group that has just finished. Weekend gaps are handled by taking the previous existing group. Higher-timeframe features are `ret4_A`, `ema20_slope_A`, `close_vs_ema20_A`, `er10` and `adx14`, each in the higher bar's own ATR(20) units.
9. **Previous day:** previous-day features use calendar days of raw server time and the previous existing day.
10. **Bar step:** step is inferred as the most common positive time difference (metadata only) and can be passed explicitly. Warm-up figures are for H1. `features.warmup_bars(name, step)` rescales the day-based and week-based ones.
11. **Short history trim:** `trim_sparse_history` returns the input unchanged if no year reaches 1,000 bars. D1 or coarser input is detected by step >= 86400.
12. **Loader order:** `load_discovery_bars` clips to discovery first, then trims, and finally asserts no bar is at or after the cut. I made it the only real-bar reader.
13. **Stop level:** the stop sits at the actual entry fill minus or plus D, so a long stopped at its level loses exactly 1R and a short likewise; spread shows up as the entry cost for longs and the exit cost for shorts.
14. **Trail distance:** the trail and breakeven use A at the signal bar, fixed for the whole trade.
15. **Trail and breakeven order:** trail and breakeven are evaluated at the bar close and take effect from the next bar. A bar's own extreme never stops it through the level it just created. Trail is applied before breakeven, and the higher stop wins.
16. **Time exit:** the time exit is at the close of the `time_bars`-th bar, with the entry bar counted as bar 1. `bars_held` equals the number of bars including the exit bar, and the exit bar index is `i + bars_held`.
17. **Target fill:** the target fills at the target price, with no credit for favourable gaps.
18. **NaN rule:** an outcome is NaN if `i + time_bars > n-1`, even when a stop would have fired earlier, or if A is missing.
19. **MAE and MFE:** both are reported as non-negative magnitudes. The exit bar counts fully for MAE. For MFE the exit bar counts except when the exit is a stop (order inside the bar unknown), so the stop bar's favourable move is ignored.
20. **Stress slippage:** it applies to every fill including stop fills, using `max(0.5 * median spread of that hour, 1 point)` per fill.
21. **Commission:** commission is a scalar in price units per round trip, subtracted as `commission / D`, with 0 as the default.
22. **Extra output:** I added a `gap` flag (stop filled at a gap open) to the outcome arrays.
23. **Spread table:** the weighted median for empty buckets uses `n_days` weights and the lower-median convention. `SpreadTable` also keeps each symbol's point from the TSV, so `point` is optional in `spread_price`.
24. **Outcome without a spread table:** `outcomes_for_bars` with no spread table means zero spread (frictionless). This is flagged in `meta["spread_costs"]`.
25. **Both masks true:** a bar where both masks fire is ignored (count in `trades.attrs["n_both_masks_ignored"]`). Signals with NaN outcome are dropped.
26. **One-at-a-time rule:** a trade from signal i blocks signals on bars i+1 to i+bars_held-1. The next signal is allowed on bar i + bars_held, because it enters at the open of the following bar. Trade `exit_time` is the open time of the exit bar.
27. **Summary statistics:** win means net R > 0. Profit factor is `inf` with no losers. `top5_share` is the sum of the best `ceil(5%)` trades divided by total R (NaN if the total is 0), and it can exceed 1. By-year uses the entry year. The halves split the period (first to last entry, or a given period) at its midpoint in time, not by trade count.
28. **Random benchmark draw:** it draws K eligible bars (K at least twice the target trade count, doubled until enough), each with a random direction at the observed mix, applies the one-at-a-time walk, then keeps exactly `n_long` and `n_short` of the resulting trades at random. Infeasible requests give NaN for that resample, counted in `short_draws`.
29. **Benchmark percentile:** it is the percent of resample means below the observed value, with ties counting half. Group benchmarks pool as the trade-weighted mean of the per-symbol means at the same resample index, each symbol with its own seed offset.
30. **Equity:** `portfolio_equity` books trades in exit-time order at `risk_fraction` of current realised equity, floored at 0. It returns daily end-of-day equity, forward-filled, tz-naive, from the first to the last exit date, without the starting equity. `portfolio_episodes` gives the matching episode table in the `metrics.py` schema.
31. **Runner algorithm:** it is a zigzag whose reversal threshold is `max_setback_atr * A[start]`. The setback is tested against the prior bars' extreme before the current bar's high is added. Legs alternate up and down, and the next leg starts at the previous leg's extreme. `length_bars` is `end_idx - start_idx`, and I also return `extreme_idx`. `max_pullback_atr` is measured inside the move from the second bar after the start. A leg still open at the end of the data is returned with `censored=True`.
32. **Registry layout:** the registry maps name to `(fn(ctx), warm-up int, description)`, where `ctx` caches the shared arrays. Warm-ups are stated for H1 and checked by tests as "first valid index <= registered warm-up".
