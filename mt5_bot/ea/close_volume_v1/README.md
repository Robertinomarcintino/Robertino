# close_volume_v1: big volume spike before the close, trade at the close, exit next day

Files: `Mt5BotCloseVolume.mq5` (Expert Advisor, version 1.3.0), `signal_ref.py` (Python reference of the decision
logic), `tests/` (static checks of the MQL5 text, tests of the reference and of the Mac commands).
Status: version 1.2.0 compiled with 0 errors on the owner's Mac and ran in the Strategy Tester. **Version 1.3.0 is not
compiled and not run yet** (no MetaTrader here); its first compile happens on the owner's Mac.

## New in 1.3.0 (trade management options and two guards)

These are the lead's proposals for a research study, **not the owner's rule**. Every option is off, or has the
1.2.0 behaviour, by default; the only change of behaviour on purpose is the risk guard (`InpMaxRiskOverrun`). With
the default inputs and `InpMaxRiskOverrun = 0` the EA decides trade for trade as 1.2.0 did.

| Setting | Default | What it does |
|---|---|---|
| InpAtrStopUsesBuffer | true | `STOP_ATR` only: true = distance plus the buffers (1.2.0); false = exactly `InpStopAtrMult` x normal day's range from the entry price |
| InpMinStopSpreads | 0 (off) | When the stop is closer than this many spreads to the entry price, do what `InpTightStopAction` says |
| InpTightStopAction | TIGHT_SKIP | `TIGHT_SKIP`: no trade, logged `skipped_stop_below_min_spreads`. `TIGHT_WIDEN`: the stop is moved out to that many spreads (the broker's stops level still applies) |
| InpBreakEvenAtrFrac | 0 (off) | Break-even trigger: a completed M1 bar closes at least this fraction of the normal day's range (known at the entry) in profit |
| InpBreakEvenR | 0 (off) | Break-even trigger: a completed M1 bar closes at least this many times the real stop distance in profit. With both set, the first reached counts |
| InpBreakEvenLockPoints | 0 | The new stop is the entry price plus this many points of profit |
| InpTakeProfitAtrFrac | 0 (off) | Target = this fraction of the normal day's range from the entry price, sent with the order; with `InpTakeProfitR` also set, the nearer target is used |
| InpMaxRiskOverrun | 2.0 | **Guard, changes behaviour.** No trade (`skipped_risk_above_limit`) when the smallest allowed volume risks more than this many times the target risk (`InpRiskPercent` of the balance) at the real stop. 0 = off (1.2.0). Only with risk-percent sizing, not with `InpFixedLots`. Allowed values: 0 or at least 1 |

* **Stops with `ENTRY_AT_SESSION_END`.** `STOP_ATR`, `STOP_POINTS`, `STOP_BEHIND_SESSION` (and `STOP_BEHIND_SPIKE_CANDLE`,
  `STOP_BEHIND_WINDOW`) work with `ENTRY_AT_SESSION_END`. The 1.2.0 `OnInit` never refused them; it refuses only the
  pairs spike rule / entry timing, direction rule / entry timing and `STOP_BEHIND_LAST_SWING` without
  `ENTRY_AT_SESSION_END` (checked by a static test; no run has shown it).
* **Break-even.** Looked at once per new M1 bar, on the bar that has just been completed (its close, not its high).
  When armed, one `TRADE_ACTION_SLTP` request moves the stop to the entry price (fill price) plus the lock, only if
  that tightens the stop and the new stop is on the right side of the current bid / ask and at least the broker's
  stops level away; otherwise it is tried again at the next bar. Once per position. The target is kept. The trigger
  stays armed (a later bar does not have to close in profit again). The request goes through the same single
  guarded send function as every other request (`EASend`, the only `OrderSend` in the file). The freeze level is not
  checked. After a restart on demo the EA does not manage break-even for the position it recovers.
* **Margin check (guard b).** 1.2.0 already did this: `OrderCalcMargin` for the planned volume against
  `ACCOUNT_MARGIN_FREE` before any order is sent; if the margin is not enough the session is skipped without sending
  (`skipped_insufficient_margin`). Unchanged.
* **What `risk_above_target_count` counted in 1.2.0.** The counter went up every time `TryEnter` computed a volume
  below the symbol minimum (`want < SYMBOL_VOLUME_MIN`) with risk-percent sizing, and it did so BEFORE the margin check
  and before the order was sent. So it counted evaluations, not positions: entries later skipped for
  `skipped_insufficient_margin`, and entries repeated on the next tick after a failed order (up to 3), were counted
  too, and positions opened with a volume at or above the minimum were not. That is why it can exceed the number of
  positions. It also does not say by how much the risk was above the target. 1.3.0 keeps that counter as it was and
  adds `risk_above_target_opened` (positions opened at the minimum volume although it risks more than the target),
  `skipped_risk_above_limit`, `skipped_stop_below_min_spreads`, `stops_widened`, `breakeven_stops_set`,
  `stop_modifications_sent` and `stop_modifications_failed` to `run_info.tsv`.
* **Python reference.** `signal_ref.py` has `trade_path` (stop, target, both break-even triggers, the gap fill),
  `min_stop_distance`, `target_distance`, `risk_guard_skips` and the `atr_uses_buffer` switch of `stop_price`.
  The path rules: a bar opening at or beyond the stop fills at the open; the break-even stop applies from the open of
  the bar after the arming bar; inside one bar the stop comes before the target.

## The owner's rule (version 1.2.0 default)

In his words: "around 16:50 you can see spike all the time. then there is volume fade till end of the session and
then next trading session mostly the trade goes as was big buys or sells session before (not always and therefore
we can have stop loss above previous session last swing high + some buffer". Entry: "is on close the session,
after spike so we know which direction big buyers or sellers stepped in".

16:50 is UTC on his chart. On the broker's server clock the cocoa spike is at 18:48 to 18:49, about 100 minutes
before the close at 20:30, and one hour later in a few weeks of the year. So the EA finds the spike from the
**volume**, not from a clock time. The default mode is the frozen definition of section 3as in
`library/00_phase3_programme_addendum10.md`, so that Strategy Tester trades can be compared one by one with the
research code.

Values that are **not** his words (the owner can change them in the settings):

| Value | Default | Setting |
|---|---|---|
| Search window for the spike | 150 to 20 minutes before the close | `InpSpikeSearchFromMin`, `InpSpikeSearchToMin` |
| Cluster around the spike | 1 minute each side | `InpClusterMinutes` |
| Entry | 2 minutes before the close | `InpLastEntryMinutes` |
| Swing | 5 candles each side | `InpSwingBars` |
| Buffer behind the swing | 0.05 of a normal day's range (14-day average) | `InpStopBufferAtrFrac` |
| Exit | 5 minutes before the next close | `InpExitMinutesBeforeClose` |
| Risk | 0.5 percent of the balance | `InpRiskPercent` |

## What changed

* 1.0.0 entered at the next session's open (wrong). 1.1.0 entered before the close but had no spike definition
  from the owner, so it offered named choices. 1.2.0 adds the frozen research rule as the **new default** and keeps
  every 1.1.0 option working (`ENTRY_NEXT_OPEN` is still the 1.0.0 behaviour).
* New enum values: `SPIKE_PEAK_BEFORE_CLOSE`, `DIR_SPIKE_CLUSTER`, `DIR_SPIKE_CANDLE`, `DIR_SPIKE_HELD`,
  `ENTRY_AT_SESSION_END`, `STOP_BEHIND_LAST_SWING`.
* The inputs are grouped under headings: Spike, Direction, Entry, Stop, Exit next day, Size, Session times, Other.
* `InpExitMinutesAfterOpen` now defaults to 60 (for `EXIT_AFTER_NEXT_OPEN`).
* `sessions.tsv` has 10 more columns at the end; a consistency check of the session close.

## The rule, in plain words (defaults)

All bar logic uses 1-minute (M1) bars, whatever chart the EA sits on. Volume is tick volume. Times are server
times (raw epoch seconds, as in the exported bars). Only COMPLETED bars are used for a signal (never the forming
bar, never bar index 0).

1. **Session close, known in advance** (`InpCloseSource`):
   * `CLOSE_FROM_SYMBOL_SESSIONS` (default): the trade sessions of the symbol are read with
     `SymbolInfoSessionTrade` for the server day (and the day before and after, to join sessions across
     midnight). Sessions separated by less than `InpBreakMinutes` (45) are merged. The end of a merged session is
     a close. A session that ends at 24:00 and goes on at 00:00 has no close at midnight.
   * `CLOSE_LEARNED`: documented alternative for symbols whose session table is wrong: the time of day of the
     last M1 bar of the previous session plus one minute (no look-ahead, but one close per day only, and the
     first day has none).
   * `CLOSE_FIXED_HHMM`: `InpCloseTimeHHMM` ("HH:MM", server time).
   **Consistency check:** at every session start (with `CLOSE_FROM_SYMBOL_SESSIONS`) the learned close of the
   session that has just ended (last M1 bar + 1 minute) is compared with the nearest close in the symbol's session
   table. If they differ by more than 5 minutes, `sessions.tsv` shows both times and `close_check = mismatch`
   (plus a line in the journal) and the symbol sessions stay in use. If the close cannot be determined for a day,
   there is no trade that day and the reason is written to `sessions.tsv` (`skipped_close_unknown_...`).
2. **Spike bar P** (`SPIKE_PEAK_BEFORE_CLOSE`): among the completed M1 bars of the current session whose open time
   lies from `close - InpSpikeSearchFromMin` (150) to `close - InpSpikeSearchToMin` (20) minutes, both borders
   included, the bar with the highest tick volume; **the earliest if tied**. The current session is the run of
   bars after the last pause of at least `InpBreakMinutes`. `InpSpikeMinRatio` (0.0 = no condition): the
   volume of P divided by the median volume of the `InpSpikeLookbackBars` (60) bars before P (same session) must
   be at least this, else no trade (`skipped_ratio_below_min`; `skipped_ratio_unknown` when fewer than 60 bars
   exist before P). The ratio is always logged.
3. **Direction** (`InpDirectionRule`), a difference of prices; zero = no trade (`no_signal`):
   * `DIR_SPIKE_CLUSTER` (default): close of bar P+k minus open of bar P-k, k = `InpClusterMinutes` (1). The
     neighbours are the k-th existing bars after and before P (the same as minutes when no minute is missing);
     they must lie in the session and be completed, else no trade (`skipped_cluster_outside_session`);
   * `DIR_SPIKE_CANDLE`: close minus open of bar P;
   * `DIR_SPIKE_HELD`: close of the bar that opens at `close - 3 minutes` minus open of bar P-k (needs
     `InpLastEntryMinutes` of 2 or less; `skipped_held_bar_missing` when that bar does not exist).
   `InpFollow` true trades with it, false against it.
4. **Entry** (`ENTRY_AT_SESSION_END`): once per session, a market order in that direction at the first tick at or
   after `close - InpLastEntryMinutes` (2). No entry if that time has passed by more than one minute without a
   tick (`skipped_no_tick_at_session_end`), if the close is not known, or at or after the close. Buy at the ask,
   sell at the bid. One position per symbol and magic.
5. **Stop** (`STOP_BEHIND_LAST_SWING`, for a short; the long side is the mirror), sent with the order: the most
   recent swing high of the current session before the entry that lies above the entry price. A swing high is a
   completed M1 bar whose high is strictly above the highs of the `InpSwingBars` (5) bars before it and the 5 bars
   after it (all completed, all in the session). If there is none, the session's high. Plus the buffer
   `InpStopBufferPoints` + `InpStopBufferAtrFrac` (0.05) x ATR of `InpAtrDays` (14) completed D1 bars. The
   stop is rounded away from the price and widened to the broker's stops level; a short stop is hit by the ask. If
   the price is already beyond the level the trade is skipped (`skipped_stop_on_wrong_side`).
6. **Size**: `InpFixedLots` > 0 fixed, otherwise `InpRiskPercent` (0.5) of the balance at the stop. For sizing only the stop
   distance counts as at least `InpMinRiskDistanceAtrFrac` (0.10) x daily ATR; `InpMaxLots` (0 = symbol maximum)
   caps the volume. `sessions.tsv` shows both distances and the planned risk. Margin is checked; below the minimum
   volume the minimum is used ("risk above target").
7. **Exit next session** (`InpExitRule`): `EXIT_BEFORE_NEXT_CLOSE` (default) `InpExitMinutesBeforeClose` (5)
   minutes before that session's close; `EXIT_AFTER_NEXT_OPEN` `InpExitMinutesAfterOpen` (60) minutes after the
   session's first bar; `EXIT_FIXED_TIME` at `InpExitTimeHHMM`. The next session starts with the first M1 bar
   after a gap of at least `InpBreakMinutes`. Always also the stop and `InpMaxHoldSessions` (2) as the last safety.
   If the exit time cannot be determined the position is closed at the start of the next session.
8. **Safety**: `OnInit` refuses to start unless the program runs in the Strategy Tester or the account is a demo
   or contest account; the single function that sends orders checks again. There is no override input. Nothing
   that identifies the account (login, name, server) or a file path is written anywhere.
9. **Restart on demo**: an open position with this magic number and symbol is picked up; its exit time and the
   number of later sessions are recomputed from the M1 history.

### Options of 1.1.0 (still there)

* Spike: `SPIKE_MULT_OF_NORMAL`, `SPIKE_HIGHEST_OF_LOOKBACK`, `SPIKE_HIGHEST_OF_SESSION` (with `InpSpikeMult`,
  `InpBaselineBars`, `InpBaselineSameSession`, `InpSpikeLookbackBars`, `InpMinBodyFraction`, `InpWindowMinutes`).
* Direction: `DIR_SPIKE_NET`, `DIR_BIGGEST_SPIKE`, `DIR_WINDOW_MOVE` (with `InpMinSpikes`).
* Entry: `ENTRY_AFTER_FIRST_SPIKE`, `ENTRY_AT_WINDOW_END`, `ENTRY_NEXT_OPEN` (with `InpConfirmMinutes`,
  `InpEntryDelayMinutes`, `InpEntryWaitMinutes`).
* Stop: `STOP_BEHIND_SPIKE_CANDLE`, `STOP_BEHIND_WINDOW`, `STOP_BEHIND_SESSION`, `STOP_ATR`, `STOP_POINTS`.
* Combinations: the new spike rule, the new entry timing and the three new direction rules go together
  (`SPIKE_PEAK_BEFORE_CLOSE` + `ENTRY_AT_SESSION_END` + `DIR_SPIKE_CLUSTER` / `CANDLE` / `HELD`); the old spike rules,
  entry timings and direction rules go together. `STOP_BEHIND_LAST_SWING` needs `ENTRY_AT_SESSION_END`. Otherwise the
  EA stops at start with a message. With an old entry timing, set `InpDirectionRule` to an old rule (`DIR_SPIKE_NET`).
  `STOP_BEHIND_SPIKE_CANDLE` with the new rule uses the bar P; `STOP_BEHIND_WINDOW` uses the bars from the start of
  the search window to the entry.

## Inputs (defaults), in the order of the Inputs tab

| Group | Input | Default | Meaning |
|---|---|---|---|
| Spike | InpSpikeRule | SPIKE_PEAK_BEFORE_CLOSE | choice: what the spike is |
| Spike | InpSpikeSearchFromMin / InpSpikeSearchToMin | 150 / 20 | search window, minutes before the close |
| Spike | InpSpikeMinRatio | 0.0 | 0 = off; else volume of P / normal volume must be at least this |
| Spike | InpSpikeLookbackBars | 60 | normal volume = median of this many minutes before P |
| Spike | InpSpikeMult / InpBaselineBars / InpBaselineSameSession | 3.0 / 240 / true | old rule SPIKE_MULT_OF_NORMAL |
| Spike | InpMinBodyFraction | 0.0 | old rules: candle body as a fraction of its range |
| Spike | InpWindowMinutes / InpMinSpikes | 15 / 1 | old entry timings only |
| Direction | InpDirectionRule | DIR_SPIKE_CLUSTER | choice: how the direction is read |
| Direction | InpClusterMinutes | 1 | minutes (bars) before and after P |
| Direction | InpFollow | true | with the spike (true) or against it (false) |
| Direction | InpAllowLong / InpAllowShort | true / true | allow each side |
| Entry | InpEntryTiming | ENTRY_AT_SESSION_END | choice: when to enter |
| Entry | InpLastEntryMinutes | 2 | enter this many minutes before the close |
| Entry | InpTradeOnFridays | true | false: no entry at the last close before a weekend |
| Entry | InpMaxSpreadPoints | 0 | 0 = no check; else wait while the spread is above it (at most one minute) |
| Entry | InpConfirmMinutes / InpEntryDelayMinutes / InpEntryWaitMinutes | 0 / 0 / 30 | ENTRY_NEXT_OPEN only |
| Stop | InpStopRule | STOP_BEHIND_LAST_SWING | choice: where the stop goes |
| Stop | InpSwingBars | 5 | candles on each side of a swing |
| Stop | InpStopBufferAtrFrac / InpStopBufferPoints | 0.05 / 0 | buffer: fraction of the daily ATR, plus points |
| Stop | InpAtrDays | 14 | completed D1 bars for the ATR |
| Stop | InpStopAtrMult / InpStopPoints | 0.5 / 0 | STOP_ATR (placeholder) / STOP_POINTS |
| Stop | InpTakeProfitR | 0.0 | target in multiples of the stop distance (0 = none) |
| Exit next day | InpExitRule | EXIT_BEFORE_NEXT_CLOSE | choice: when to exit |
| Exit next day | InpExitMinutesBeforeClose | 5 | EXIT_BEFORE_NEXT_CLOSE |
| Exit next day | InpExitMinutesAfterOpen | 60 | EXIT_AFTER_NEXT_OPEN |
| Exit next day | InpExitTimeHHMM / InpMaxHoldSessions | "" / 2 | EXIT_FIXED_TIME; last safety exit |
| Size | InpRiskPercent / InpFixedLots | 0.5 / 0.0 | risk percent of the balance; above 0: fixed volume |
| Size | InpMinRiskDistanceAtrFrac / InpMaxLots | 0.10 / 0.0 | sizing floor; cap on the volume (0 = symbol maximum) |
| Session times | InpCloseSource | CLOSE_FROM_SYMBOL_SESSIONS | how the close is found (see 1) |
| Session times | InpCloseTimeHHMM / InpBreakMinutes | "" / 45 | CLOSE_FIXED_HHMM; pause that separates sessions |
| Other | InpMagic / InpDeviation | 20261204 / 20 | magic number; maximum deviation |

`InpSpikeMult`, `InpStopAtrMult` are placeholders of the 1.1.0 choices, not the owner's numbers. With
`STOP_ATR` the buffer is added to the distance (as in 1.1.0) unless `InpAtrStopUsesBuffer` is false (1.3.0).

## Output

Folder `Common\Files\mt5bot_closevol\<symbol>\` (UTF-8, tab separated, LF, header line first). No files are
written in optimisation passes.

* `sessions.tsv`: one row per session close (or per session start with `ENTRY_NEXT_OPEN`). The first two
  columns are epoch seconds of bars of that row (`first_bar_time`, `last_bar_time`); the Mac collect command reads
  them. Then: close_time (the close used), close_source, window_start_time (start of the search window),
  n_window_bars (bars in the search window), baseline_median (median volume before P), n_spikes,
  max_rel_volume (the ratio), spike_net_signed_volume, biggest_spike_sign, window_move_points, spike_rule,
  spike_bar_time (P), spike_volume, spike_reference (the median), direction (-1/0/+1 after InpFollow),
  entry_timing, action (`enter_long`, `enter_short`, `no_signal`, `skipped_<reason>`), d1_atr, stop_rule,
  stop_distance_points, sizing_distance_points, spread_points_at_entry, lots, planned_risk_money, entry_time,
  entry_price, stop_price, position_ticket, skip_reason. **New in 1.2.0:** spike_ratio,
  cluster_move_points (close of P+k minus open of P-k, in points), direction_rule, swing_bar_time and swing_price
  (the swing used for the stop; swing_bar_time empty and swing_price = the session extreme when none was found),
  session_high, session_low (completed bars of the session before the entry), close_symbol_time,
  close_learned_time, close_check (`ok`, `mismatch`, `n_a`). **New in 1.3.0, at the very end:** stop_in_spreads
  (stop distance divided by the spread at the entry; for a skipped trade the stop that was rejected),
  min_stop_action (`none`, `widened`, `skipped`), target_price (empty when none), breakeven_rule (`none`, or the
  settings, for example `atr0.2500+r1.0000,lock0`; empty on rows without an entry). Fields never reached are empty.
  Reasons: `close_unknown_no_session_info`, `close_unknown_no_session_end_in_day`,
  `close_unknown_nothing_learned_yet`, `no_bars_in_window`, `no_bar_before_window_end`,
  `no_tick_at_window_end`, `no_tick_at_session_end`, `no_bars_in_search_window`, `no_bars_near_close`,
  `cluster_outside_session`, `held_bar_missing`, `ratio_below_min`, `ratio_unknown`, `friday`,
  `session_start_unknown`, `baseline_too_short`, `no_m1_history`, `last_bar_missing`, `long_not_allowed`,
  `short_not_allowed`, `not_confirmed`, `spread_wait_timeout`, `entry_timeout`, `entry_window_over`,
  `position_open`, `d1_history_too_short`, `stop_reference_missing`, `stop_on_wrong_side`,
  `stop_distance_not_positive`, `cannot_size`, `margin_calc_failed`, `insufficient_margin`, `order_failed`,
  `no_entry_before_close`, `no_entry_before_next_session`, `risk_above_limit`, `stop_below_min_spreads`; `unresolved_at_end` marks a row still open when the
  test ended.
* `deals.tsv`: the deals of this EA (this symbol and magic number); same columns as the bench; deal time in
  column 4. Balance operations are not written.
* `positions.tsv` (new in 1.3.0): one row per closed position of this EA: position_ticket, entry_time, exit_time
  (epoch seconds), side (`long` / `short`), volume, entry_price, stop_at_entry, stop_at_exit, exit_price, exit_kind
  (`stop`, `break-even stop`, `target`, `time` = the EA's exit at the exit time, `safety` = the EA's last-safety close,
  `other`), breakeven_time (0 = never), max_favourable_points and max_adverse_points (largest move from the entry
  price seen on the highs / lows of completed M1 bars while the position was open; the bar in which it closed is not
  counted), net_money (profit + commission + swap + fee of the position's deals). No account identity. The Mac
  collect command copies it with the other `*.tsv` files and also holds a run back when its entry or exit time
  is from 1 December 2025 on.
* `run_info.tsv`: key / value: symbol, settings relevant to costs, counters, every input value, the EA version,
  start and end balance. No account number, name, server or file path.

`signal_ref.py` reproduces the window scan, the old spike rules, the direction rules, the entry timing, the
stop rules, the exit times and the session closes on arrays of M1 bars; `peak_signal` and `last_swing` are the
1.2.0 default mode (returning P, the ratio, the three directions, the entry bar and the stop for each stop
rule), for comparison with `sessions.tsv` and with the research code.

## Where the default mode can differ from addendum 10 (3as)

* **Entry price and a missing entry bar.** The research enters at the open of the bar at close - 2 minutes, and if
  that bar does not exist at the next existing bar before the close. The EA enters at the first TICK at or after
  close - 2 minutes and not at all if that tick is more than one minute later (the owner's rule). The
  entry is a market order: ask for a buy, bid for a sell, the first tick can differ from the open of the bar.
  Trades flagged `skipped_no_tick_at_session_end` can be compared with research entries on the bar at close - 1 minute.
* **Stop with `STOP_ATR`** adds the buffer (0.05 ATR) to the 0.5 ATR distance as in 1.1.0; the addendum has 0.5 ATR
  without buffer. The default stop (swing) and the session stop match the addendum.
* **Stop fills:** the tester fills a stop at the first tick beyond it; the research fills at the stop price or at
  the open of the bar beyond it.
* **Median for the ratio and cluster neighbours** are taken inside the current session; the addendum does not say
  what happens with fewer than 60 bars before P (the EA: ratio unknown) or when P-1 / P+1 would lie outside the
  session (the EA: no trade). Neighbours are existing bars, not clock minutes.
* **Sessions** for P and the swing are found from pauses of at least 45 minutes between M1 bars (as the research
  `m1loader.sessions`); the close comes from the symbol's session table. Research requires at least 300 bars per
  session; the EA has no such condition.
* **Exit:** the research exits at the open of the bar at L' - 5 minutes; the EA closes at the first tick at or after
  that time. If the next session is short (fewer than 300 bars) the research closes at its last bar; the EA still
  exits 5 minutes before the close from the table.
* **Costs:** the research uses its cost model; the tester uses the spread and swap of the symbol.

## Known limits

* **The session close from the symbol sessions is a schedule.** Holidays and early closes are not in it: on such
  a day the window lies where the market is already closed (no bars: `skipped_no_bars_in_window`, no trade) or the
  real close is earlier than the schedule says. Late opens are not known either. Indices with a short daily break
  (for example 15 to 60 minutes) are one session if the break is shorter than `InpBreakMinutes`, two sessions
  (two closes a day) if it is at least that long. Set `InpBreakMinutes` accordingly.
* It is not certain that `SymbolInfoSessionTrade` returns server time and that the Strategy Tester serves it
  for the custom symbol. If a run shows `close_unknown_no_session_info`, use `CLOSE_FIXED_HHMM` or `CLOSE_LEARNED`.
* `CLOSE_LEARNED` knows one close per day, taken from the last session break before; early closes and days
  with several sessions are not covered.
* Tester ticks before 2026 are generated from 1-minute bars; real ticks exist only for later dates.
* The spread stored in old 1-minute bars is partly a placeholder, so the spread set in the tester matters.
* Tick volume is the number of price changes in the minute, not traded volume.
* The first `InpAtrDays` days of a test have no ATR: with the default `InpMinRiskDistanceAtrFrac` the entry is
  skipped (`skipped_d1_history_too_short`).
* A position is held over a break: price can gap past the stop and the loss is then larger than planned.
* Sessions are detected from gaps in the M1 bars (for the next-session exit and `ENTRY_NEXT_OPEN`). A quiet
  stretch of `InpBreakMinutes` or more inside one session counts as a break.
* After a restart on demo, a session close that passed while the EA was off is not traded.
* `CLOSE_LEARNED` is the alternative for a symbol whose session table is wrong: set `InpCloseSource` to it.
* The output files of a symbol are overwritten by the next tester run; collect the results after each run.
* The EA has not been compiled or run. Nothing here has been checked against MetaTrader.

## Owner steps (Strategy Tester)

See `owner_guide/03_closevol_bot_mac.md`.
