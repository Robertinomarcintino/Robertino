# Discovery engine (sim/features, outcomes, screen, costs, runners)

Status: first build, tested on synthetic fixtures and engine invariants only. No strategy was evaluated on real data.
Cost model `cm-mt5-0.1`. **Commission is not yet measured** (`costs.COMMISSION_MEASURED = False`; treated as 0). Every
summary carries `commission_notice` and `cost_model`.

## Modules
| file | role |
|---|---|
| `costs.py` | `SpreadTable.from_tsv` (7x24 median spread in points per symbol, last row per key wins, gaps filled with the n_days-weighted median of bucket medians), `spread_price`, `stress_slip_price` (50% of that hour's median spread, at least 1 point, per fill), `commission_price` (optional table, default 0) |
| `features.py` | 61 causal features (`FEATURES`, `compute_features`), `DISCOVERY_END = 1546300800`, `clip_discovery`, `trim_sparse_history`, `load_discovery_bars` (the only real-bar reader: clips to < 2019-01-01 first, then trims), `atr_wilder` |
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
Real bars must enter through `features.load_discovery_bars` (or be passed through `clip_discovery`). Bars with time >= 1546300800 never reach features or outcomes.
