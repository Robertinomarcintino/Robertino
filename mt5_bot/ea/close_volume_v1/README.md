# close_volume_v1: late-session volume spike, trade the next session

Files: `Mt5BotCloseVolume.mq5` (Expert Advisor, version 1.0.0), `signal_ref.py` (Python reference of the signal part),
`tests/` (static checks of the MQL5 text, tests of the reference and of the Mac commands).
Status: **not compiled and not run** (no MetaTrader here). The first compile happens on the owner's Mac.

## The idea

Spikes in tick volume in the last minutes of a session may show big players positioning before the next
session. The EA measures the volume in the last 15 minutes of each session, compares it with the volume earlier
in the same session, and if there is a spike it trades the next session, holds until shortly before the time the
previous session ended, and closes.

## The rule, in plain words

All bar logic uses 1-minute (M1) bars, whatever chart the EA sits on. Volume is tick volume. Times are server
times (the same raw seconds as in the exported bars).

1. **New session.** On each new M1 bar, look at the previous M1 bar that exists. If the gap between the two bar
   open times is at least `InpBreakMinutes` (45), a new session starts with the new bar; the previous bar is the
   last bar of the previous session ("prev"). Weekends and holidays are covered because the rule only looks at gaps.
   The time of day of prev is remembered.
2. **Signal** (completed bars only, computed once at that moment):
   * window = M1 bars with open time greater than prev minus `InpWindowMinutes` (15) minutes, up to and including
     prev, belonging to the previous session;
   * baseline = median tick volume of the `InpBaselineBars` (240) M1 bars immediately before the window (even count:
     mean of the two middle values). If fewer than half of them exist, there is no signal;
   * spike bar = window bar with tick volume at least `InpSpikeMult` (3.0) times the baseline. At least
     `InpMinSpikes` (1) spike bars are needed;
   * direction by `InpDirectionRule`: `DIR_SPIKE_NET` (default) sign of the sum over spike bars of
     volume x sign(close - open); `DIR_BIGGEST_SPIKE` sign(close - open) of the spike bar with the highest volume
     (the earliest on ties); `DIR_WINDOW_MOVE` sign(close of the last window bar - open of the first window bar).
     Zero means no signal;
   * `InpFollow` true trades in that direction, false trades against it. `InpAllowLong` / `InpAllowShort` can
     switch a side off.
3. **Entry** in the new session, at market:
   * `InpConfirmMinutes` = 0: on the first tick of the new session (or `InpEntryDelayMinutes` minutes after the
     session's first bar opened);
   * `InpConfirmMinutes` = k > 0: wait k minutes after the first bar opened; enter only if (bid - open of the
     session's first bar) has the sign of the trade direction, else skip the session. (`InpEntryDelayMinutes` is
     then not used.)
   * `InpMaxSpreadPoints` > 0: while the spread is above it, wait; give up after `InpEntryWaitMinutes` (30)
     (counted from the earliest entry time).
   * one position per symbol and magic number. A position of this EA still open at the first tick of a new session
     is closed first (see exit), then the entry is evaluated.
4. **Stop loss.** Distance = `InpStopAtrMult` (0.5) x ATR of the last `InpAtrDays` (14) completed D1 bars, or
   `InpStopPoints` points if that is above 0. ATR = simple mean of the true range (true range computed from the D1
   bars, no indicator). The stop price is sent with the order, normalised to the tick size and rounded away from
   the entry. If the stop would be closer than the symbol's stops level, it is moved out to the minimum allowed.
   If the distance is not positive or the D1 history is too short, the trade is skipped and the reason is logged.
5. **Take profit.** `InpTakeProfitR` (0 = none) x the (effective) stop distance.
6. **Exit.** Close at market on the first tick at or after the exit time of day: the time of day of prev
   minus `InpExitMinutesBeforeClose` (5) minutes; or `InpExitTimeHHMM` ("HH:MM", server time) if set. Or earlier by
   stop or target. The exit moment is the first such time of day after the entry. `InpMaxHoldSessions` (1): a
   position still open when that many later sessions have started is closed at the first tick of that session.
7. **Size.** `InpFixedLots` > 0 uses that volume. Otherwise risk `InpRiskPercent` (0.5) percent of the account
   balance at entry: lots = risk money / loss of 1 lot from the entry price to the stop price (`OrderCalcProfit`),
   rounded down to the volume step, capped at the maximum. Below the minimum volume the minimum is used and the
   journal says "risk above target". The margin is checked with `OrderCalcMargin` against the free margin; if it is
   not enough the session is skipped and logged.
8. **Safety.** `OnInit` refuses to start unless the program runs in the Strategy Tester or the account is a demo or
   contest account; the single function that sends orders checks again. It never trades a real account.
   Optimisation in the tester is allowed.
9. **Restart on demo.** On start an open position with this magic number and symbol is picked up: the entry time
   comes from the position, the exit time of day and the number of later sessions are recomputed from the M1 history.

## Inputs (defaults)

| Input | Default | Meaning |
|---|---|---|
| InpBreakMinutes | 45 | gap between M1 bars that starts a new session |
| InpWindowMinutes | 15 | length of the signal window at the end of a session |
| InpBaselineBars | 240 | number of M1 bars before the window used for the median volume |
| InpSpikeMult | 3.0 | spike bar: tick volume at least this times the baseline |
| InpMinSpikes | 1 | minimum number of spike bars |
| InpDirectionRule | DIR_SPIKE_NET | how the direction is derived (see rule 2) |
| InpFollow | true | trade with the signal (true) or against it (false) |
| InpAllowLong / InpAllowShort | true / true | allow each side |
| InpBaselineSameSession | true | baseline bars must belong to the same session as the window (see limits) |
| InpConfirmMinutes | 0 | 0 = enter at once; k > 0 = confirmation after k minutes |
| InpEntryDelayMinutes | 0 | wait this long after the first bar (only when InpConfirmMinutes = 0) |
| InpMaxSpreadPoints | 0 | 0 = no check; else wait while the spread (points) is above it |
| InpEntryWaitMinutes | 30 | give up entering after this many minutes of waiting |
| InpStopAtrMult | 0.5 | stop distance in multiples of the D1 ATR |
| InpAtrDays | 14 | number of completed D1 bars for the ATR |
| InpStopPoints | 0 | if above 0: stop distance in points instead of ATR |
| InpTakeProfitR | 0.0 | target in multiples of the stop distance (0 = none) |
| InpExitMinutesBeforeClose | 5 | exit this many minutes before the time of day of prev |
| InpExitTimeHHMM | "" | empty = automatic; "HH:MM" overrides the exit time of day |
| InpMaxHoldSessions | 1 | later sessions after which an open position is closed |
| InpFixedLots | 0.0 | above 0: fixed volume; 0: risk based |
| InpRiskPercent | 0.5 | percent of the balance risked at the stop |
| InpMagic | 20261204 | magic number |
| InpDeviation | 20 | maximum deviation in points (market execution ignores it) |

`InpBaselineSameSession` is the only input that is not in the written specification; it makes explicit how the
baseline behaves at a session start (see "Known limits").

## Output

Folder `Common\Files\mt5bot_closevol\<symbol>\` (UTF-8, tab separated, LF, header line first). No files are written
in optimisation passes.

* `sessions.tsv`: one row per detected session: new_session_bar_time, prev_last_bar_time, gap_minutes,
  n_window_bars, baseline_median, n_spikes, max_rel_volume, spike_net_signed_volume, biggest_spike_sign,
  window_move_points, direction (-1/0/+1 after InpFollow), action (`enter_long`, `enter_short`, `no_signal`,
  `skipped_<reason>`), d1_atr, stop_distance_points, spread_points_at_entry, lots, entry_price, stop_price,
  position_ticket. Times are raw server-time epoch seconds. Fields that were never reached are empty.
  Reasons used: `no_m1_history`, `prev_bar_missing`, `long_not_allowed`, `short_not_allowed`, `not_confirmed`,
  `spread_wait_timeout`, `entry_timeout`, `position_open`, `d1_history_too_short`, `stop_distance_not_positive`,
  `cannot_size`, `margin_calc_failed`, `insufficient_margin`, `order_failed`, `no_entry_before_next_session`;
  `unresolved_at_end` marks a session still waiting when the test ended.
* `deals.tsv`: the deals of this EA (this symbol and magic number); same columns as the bench. Balance operations
  are not written.
* `run_info.tsv`: key / value: symbol, symbol and account settings relevant to costs (currency, leverage,
  margin mode, tick size and value, volume limits, stops level, swap, filling mode), counters, every input, and
  start and end balance. No account number, name, server or file path is written.

`signal_ref.py` reproduces the signal columns of `sessions.tsv` from exported M1 bars so that they can be compared.

## Known limits

* Tester ticks before about 2023 are generated from 1-minute bars; real ticks exist only for later dates. Entry and
  exit prices before that come from a modelled tick path.
* The spread stored in old 1-minute bars is partly a placeholder, so the spread set in the tester matters.
  Use a realistic fixed value or real-tick mode where it exists.
* The exit time is learned from the previous session. On a day when the previous session closed early, the exit
  time of day is early; on a day when the new session ends earlier than the previous one, the position stays open
  until the first tick of the next session (the session-count safety closes it there).
* Tick volume is the number of price changes in the minute, not traded volume.
* Sessions are detected only from gaps in the M1 bars. A quiet stretch of 45 minutes or more without any tick inside
  one real session is treated as a session break by the rule and creates a spurious session.
* The history used for the signal is limited to (window + baseline) x 8 minutes before prev. With
  `InpBaselineSameSession` true the baseline stops at the session start, so a short session gives fewer baseline
  bars, and below half of `InpBaselineBars` there is no signal. With false, the baseline may include bars of the
  session before (within that limit).
* After a restart on demo, a session that started while the EA was off is not traded (no entry is made late).
  An open position is recovered, but if the M1 history cannot be read after 5 tries the exit falls back to 24 hours
  after the entry.
* The output files of a symbol are overwritten by the next tester run; collect the results after each run.
* The EA has not been compiled or run. Nothing here has been checked against MetaTrader.

## Owner steps (Strategy Tester)

1. Double-click `6_install_closevol_ea.command` in `mt5_bot/export/mac`.
2. In MetaTrader press F4 (MetaEditor), open Experts, double-click `Mt5BotCloseVolume.mq5`, press F7. It must say 0 errors.
3. In MetaTrader open View > Strategy Tester (Ctrl+R).
4. Expert: `Mt5BotCloseVolume`. Symbol: the cocoa symbol. Period: M1.
5. Model: "Every tick based on real ticks" if the dates are in the period that has real ticks, otherwise "Every tick".
6. Dates as agreed with the lead. Deposit 10000 USD, leverage as the account.
7. Optimisation: Disabled. Visualisation off.
8. Leave the inputs at their defaults. Click Start.
9. When the test has finished, double-click `7_collect_closevol_results.command`, then commit and push in GitHub Desktop.
10. Send the lead a screenshot of the tester Results and Journal tabs.
