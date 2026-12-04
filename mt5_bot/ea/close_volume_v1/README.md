# close_volume_v1: volume spike in the last minutes of a session, trade before the close, exit next day

Files: `Mt5BotCloseVolume.mq5` (Expert Advisor, version 1.1.0), `signal_ref.py` (Python reference of the decision
logic), `tests/` (static checks of the MQL5 text, tests of the reference and of the Mac commands).
Status: **not compiled and not run** (no MetaTrader here). The first compile happens on the owner's Mac.

## What changed from 1.0.0

Version 1.0.0 entered at the NEXT session's open. That was wrong. The owner's rule: watch the 1-minute candles
of the last 15 minutes of the session; when a volume spike appears, its candle shows which side the big buyers or
sellers stepped in; enter in that direction before the session closes, hold over the break, exit the next day.
1.1.0 does this. What a spike is, where the stop goes and when the exit happens are **not defined by the owner
yet**, so each is a named choice (an enum input). The old behaviour is still there as `ENTRY_NEXT_OPEN`.

## The rule, in plain words

All bar logic uses 1-minute (M1) bars, whatever chart the EA sits on. Volume is tick volume. Times are server
times (raw epoch seconds, as in the exported bars). Only COMPLETED bars are used for a signal (index 1 and older
when a new minute starts, never the forming bar).

1. **Session close, known in advance** (`InpCloseSource`):
   * `CLOSE_FROM_SYMBOL_SESSIONS` (default): the trade sessions of the symbol are read with
     `SymbolInfoSessionTrade` for the server day (and the day before and after, to join sessions across
     midnight). Sessions separated by less than `InpBreakMinutes` (45) are merged. The end of a merged session is
     a close. A session that ends at 24:00 and goes on at 00:00 has no close at midnight.
   * `CLOSE_LEARNED`: time of day of the last M1 bar of the previous session plus one minute (as 1.0.0 did).
   * `CLOSE_FIXED_HHMM`: `InpCloseTimeHHMM` ("HH:MM", server time).
   If the close cannot be determined for a day, there is no trade that day and the reason is written to
   `sessions.tsv` (`skipped_close_unknown_...`). If a day has several closes, each one is handled.
2. **Entry window**: from `close - InpWindowMinutes` (15) to `close - InpLastEntryMinutes` (1). Every newly
   completed M1 bar whose open time is in the window is checked.
3. **Spike** (`InpSpikeRule`, a choice):
   * `SPIKE_MULT_OF_NORMAL`: tick volume at least `InpSpikeMult` times the median tick volume of the
     `InpBaselineBars` bars before the window (`InpBaselineSameSession`: same session only).
   * `SPIKE_HIGHEST_OF_LOOKBACK`: tick volume strictly higher than each of the previous `InpSpikeLookbackBars`
     (60) bars (equal is not enough). Needs that many earlier bars.
   * `SPIKE_HIGHEST_OF_SESSION`: strictly higher than every earlier bar of the current session.
   * Optional: `InpMinBodyFraction` (0.0): the candle body must be at least that fraction of its range.
   * Direction of a spike candle: up if close > open, down if close < open. A candle with close = open has no
     direction (it is counted as a spike but cannot decide).
4. **When to enter** (`InpEntryTiming`, a choice):
   * `ENTRY_AFTER_FIRST_SPIKE`: at the first tick after the first spike candle (with a direction) has completed,
     in its direction. Only while the forming minute starts at or before `close - InpLastEntryMinutes`.
   * `ENTRY_AT_WINDOW_END`: at the first tick at or after `close - InpLastEntryMinutes`; direction by
     `InpDirectionRule` over all spike candles of the window (`DIR_SPIKE_NET`, `DIR_BIGGEST_SPIKE`,
     `DIR_WINDOW_MOVE`; at least `InpMinSpikes` spikes needed).
   * `ENTRY_NEXT_OPEN`: behaviour of 1.0.0: the signal is computed from the window before the session end and
     the entry is made in the next session (`InpConfirmMinutes`, `InpEntryDelayMinutes`, `InpEntryWaitMinutes`
     apply only here). Needs `STOP_ATR` or `STOP_POINTS`. The exit is the old one: time of day of the last bar of
     the previous session minus `InpExitMinutesBeforeClose` (or `InpExitTimeHHMM` if set). `InpExitRule` is not used.
   * `InpFollow` true trades with the spike, false against it. `InpAllowLong`, `InpAllowShort`,
     `InpMaxSpreadPoints` (0 = no check) stay. One position per symbol and magic; at most one entry per session
     close. `InpTradeOnFridays` false: no entry at the close on a Friday (the last close before a weekend).
5. **Stop** (`InpStopRule`, a choice), sent with the order; the buffers `InpStopBufferPoints` and
   `InpStopBufferAtrFrac` (x daily ATR of `InpAtrDays` completed D1 bars) add:
   * `STOP_BEHIND_SPIKE_CANDLE`: beyond the low (long) / high (short) of the deciding spike candle;
   * `STOP_BEHIND_WINDOW`: beyond the low / high of all bars of the window so far;
   * `STOP_BEHIND_SESSION`: beyond the low / high of the session so far;
   * `STOP_ATR`: `InpStopAtrMult` x daily ATR from the entry price; `STOP_POINTS`: `InpStopPoints` from the entry.
   The deciding candle: the first spike with a direction (`ENTRY_AFTER_FIRST_SPIKE`), otherwise the highest-volume
   spike with the direction of the signal. A stop is rounded away from the price and widened to the broker's
   stops level. A long stop is hit by the bid, a short stop by the ask. If the price is already beyond the
   reference level, the trade is skipped (`skipped_stop_on_wrong_side`). `InpTakeProfitR`: target in multiples
   of the real stop distance (0 = none).
6. **Size**: `InpFixedLots` > 0 fixed, otherwise `InpRiskPercent` of the balance at the stop. A stop behind a
   1-minute candle is close, and the position is held over a break where price can gap past it, so for sizing
   only the stop distance counts as at least `InpMinRiskDistanceAtrFrac` (0.10) x daily ATR. `InpMaxLots` (0 =
   symbol maximum) caps the volume. The journal and `sessions.tsv` show the planned risk and both distances.
   Margin is checked; below the minimum volume the minimum is used ("risk above target").
7. **Exit next session** (`InpExitRule`, a choice). The next session starts with the first M1 bar after a gap of
   at least `InpBreakMinutes`:
   * `EXIT_AFTER_NEXT_OPEN`: `InpExitMinutesAfterOpen` minutes after that bar (0 = first tick of the session);
   * `EXIT_BEFORE_NEXT_CLOSE`: `InpExitMinutesBeforeClose` (5) minutes before that session's close (found as in 1);
   * `EXIT_FIXED_TIME`: at `InpExitTimeHHMM` on the day of that session (not before the session start).
   Always also the stop, the optional target, and `InpMaxHoldSessions` (2) as the last safety: a position still
   open at the start of that later session is closed at once. With value 1 the position is closed at the start
   of the next session, before the exit rule can act (the EA prints a warning). If the exit time cannot be
   determined the position is closed at the start of the next session.
8. **Safety**: `OnInit` refuses to start unless the program runs in the Strategy Tester or the account is a demo
   or contest account; the single function that sends orders checks again. There is no override input. Nothing
   that identifies the account (login, name, server) or a file path is written anywhere.
9. **Restart on demo**: an open position with this magic number and symbol is picked up; its exit time and the
   number of later sessions are recomputed from the M1 history.

## Inputs (defaults; the four choices are at the top of the list)

| Input | Default | Meaning |
|---|---|---|
| InpSpikeRule | SPIKE_HIGHEST_OF_LOOKBACK | choice: what a spike is |
| InpEntryTiming | ENTRY_AFTER_FIRST_SPIKE | choice: when to enter |
| InpStopRule | STOP_BEHIND_WINDOW | choice: where the stop goes |
| InpExitRule | EXIT_BEFORE_NEXT_CLOSE | choice: when to exit next day |
| InpCloseSource | CLOSE_FROM_SYMBOL_SESSIONS | how the session close is found |
| InpCloseTimeHHMM | "" | HH:MM server time, only for CLOSE_FIXED_HHMM |
| InpBreakMinutes | 45 | break that separates two sessions |
| InpWindowMinutes | 15 | the window starts this many minutes before the close |
| InpLastEntryMinutes | 1 | the window ends this many minutes before the close |
| InpBaselineBars | 240 | SPIKE_MULT_OF_NORMAL: bars for the median volume |
| InpSpikeMult | 3.0 | SPIKE_MULT_OF_NORMAL: spike = volume >= this x median |
| InpBaselineSameSession | true | SPIKE_MULT_OF_NORMAL: baseline from the same session only |
| InpSpikeLookbackBars | 60 | SPIKE_HIGHEST_OF_LOOKBACK: number of previous bars |
| InpMinBodyFraction | 0.0 | body of a spike candle as a fraction of its range |
| InpMinSpikes | 1 | ENTRY_AT_WINDOW_END, ENTRY_NEXT_OPEN: minimum spikes |
| InpDirectionRule | DIR_SPIKE_NET | ENTRY_AT_WINDOW_END, ENTRY_NEXT_OPEN: how the direction is derived |
| InpFollow | true | with the spike (true) or against it (false) |
| InpAllowLong / InpAllowShort | true / true | allow each side |
| InpTradeOnFridays | true | false: no entry at the last close before a weekend |
| InpMaxSpreadPoints | 0 | 0 = no check; else wait while the spread is above it |
| InpConfirmMinutes / InpEntryDelayMinutes / InpEntryWaitMinutes | 0 / 0 / 30 | ENTRY_NEXT_OPEN only |
| InpStopBufferPoints | 0 | buffer in points |
| InpStopBufferAtrFrac | 0.0 | buffer as a fraction of the daily ATR |
| InpAtrDays | 14 | completed D1 bars for the ATR |
| InpStopAtrMult | 0.5 | STOP_ATR: multiple of the daily ATR (placeholder) |
| InpStopPoints | 0 | STOP_POINTS: points |
| InpTakeProfitR | 0.0 | target in multiples of the stop distance (0 = none) |
| InpExitMinutesAfterOpen | 0 | EXIT_AFTER_NEXT_OPEN |
| InpExitMinutesBeforeClose | 5 | EXIT_BEFORE_NEXT_CLOSE |
| InpExitTimeHHMM | "" | EXIT_FIXED_TIME: HH:MM server time |
| InpMaxHoldSessions | 2 | last safety exit (see 7) |
| InpFixedLots | 0.0 | above 0: fixed volume |
| InpRiskPercent | 0.5 | percent of the balance risked at the stop |
| InpMinRiskDistanceAtrFrac | 0.10 | sizing only: stop distance counted as at least this x daily ATR |
| InpMaxLots | 0.0 | 0 = symbol maximum |
| InpMagic | 20261204 | magic number |
| InpDeviation | 20 | maximum deviation in points (market execution ignores it) |

The numbers `InpSpikeMult` 3.0 and `InpStopAtrMult` 0.5 are placeholders, not the owner's numbers.
`InpBaselineSameSession` and the buffers are not in the owner's rule; they only make the choices explicit.

## Output

Folder `Common\Files\mt5bot_closevol\<symbol>\` (UTF-8, tab separated, LF, header line first). No files are
written in optimisation passes.

* `sessions.tsv`: one row per session close (or per session start with `ENTRY_NEXT_OPEN`). The first two
  columns are epoch seconds of bars of that row (`first_bar_time`, `last_bar_time`); the Mac collect command reads
  them. Then: close_time, close_source, window_start_time, n_window_bars, baseline_median, n_spikes,
  max_rel_volume, spike_net_signed_volume, biggest_spike_sign, window_move_points, spike_rule, spike_bar_time,
  spike_volume, spike_reference (median, or the highest earlier volume), direction (-1/0/+1 after InpFollow),
  entry_timing, action (`enter_long`, `enter_short`, `no_signal`, `skipped_<reason>`), d1_atr, stop_rule,
  stop_distance_points, sizing_distance_points, spread_points_at_entry, lots, planned_risk_money, entry_time,
  entry_price, stop_price, position_ticket, skip_reason. Fields never reached are empty.
  Reasons: `close_unknown_no_session_info`, `close_unknown_no_session_end_in_day`,
  `close_unknown_nothing_learned_yet`, `no_bars_in_window`, `no_bar_before_window_end`,
  `no_tick_at_window_end`, `friday`, `session_start_unknown`, `baseline_too_short`, `no_m1_history`,
  `last_bar_missing`, `long_not_allowed`, `short_not_allowed`, `not_confirmed`, `spread_wait_timeout`,
  `entry_timeout`, `entry_window_over`, `position_open`, `d1_history_too_short`, `stop_reference_missing`,
  `stop_on_wrong_side`, `stop_distance_not_positive`, `cannot_size`, `margin_calc_failed`,
  `insufficient_margin`, `order_failed`, `no_entry_before_close`, `no_entry_before_next_session`;
  `unresolved_at_end` marks a row still open when the test ended.
* `deals.tsv`: the deals of this EA (this symbol and magic number); same columns as the bench; deal time in
  column 4. Balance operations are not written.
* `run_info.tsv`: key / value: symbol, settings relevant to costs, counters, every input value, the EA version,
  start and end balance. No account number, name, server or file path.

`signal_ref.py` reproduces the window scan, the three spike rules, the direction rules, the entry timing, the
stop rules, the exit times and the session closes on arrays of M1 bars, for comparison with `sessions.tsv`.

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
* Tester ticks before about 2023 are generated from 1-minute bars; real ticks exist only for later dates.
* The spread stored in old 1-minute bars is partly a placeholder, so the spread set in the tester matters.
* Tick volume is the number of price changes in the minute, not traded volume.
* The first `InpAtrDays` days of a test have no ATR: with the default `InpMinRiskDistanceAtrFrac` the entry is
  skipped (`skipped_d1_history_too_short`).
* A position is held over a break: price can gap past the stop and the loss is then larger than planned.
* Sessions are detected from gaps in the M1 bars (for the next-session exit and `ENTRY_NEXT_OPEN`). A quiet
  stretch of `InpBreakMinutes` or more inside one session counts as a break.
* After a restart on demo, a session close that passed while the EA was off is not traded.
* The output files of a symbol are overwritten by the next tester run; collect the results after each run.
* The EA has not been compiled or run. Nothing here has been checked against MetaTrader.

## Owner steps (Strategy Tester)

See `owner_guide/03_closevol_bot_mac.md`.
