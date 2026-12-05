# Review of the owner's uploaded file `ITRE_v5_Pepperstone.mq5` (O-069)

File: 1,241 lines, sha256 `b6ab7004ea0f6d29…`, kept outside this repository. Read in full against the owner's
rulebook (O-067). Not compiled here (no compiler). It is an Expert Advisor, not an indicator.

## Rules of the rulebook that are missing or switched off
1. News shield (Step 0.4) is switched off in the Strategy Tester (`MQL_TESTER` → no block). A backtest of this file is
   therefore not a test of the rulebook.
2. News shield live: the number of calendar values is taken from the return value of `CalendarValueHistory`, which is
   yes/no. Only the first value in the window is looked at, whatever its currency or importance.
3. Step 3 invalidation "M5 close below L_pool − 0.25 ATR" is not in the code.
4. Monday ≥ 10:00 is applied to the gold preset only.
5. "Nearest valid pool below price" is not applied: the trap arms on the first candidate in the list that fits.
6. Lot below the minimum: the trade is skipped (rulebook: clamp to the minimum). Free margin: the lot is scaled down
   to 80% of free margin (rulebook: verify).

## Defects
7. Session box in killzone 2: only M15 bars 2…43 (10 h 45 min back) are read. At 14:30 the gold box 01:05–08:59 is cut
   to 03:45–08:59, at 18:00 to 07:15–08:59. The "session low/high" is then the low/high of a remainder of the box.
8. "Not closed through" for the box looks only at the last 19 M15 bars (4 h 45 min); an earlier close through the
   level is not seen.
9. Limit orders (case B) are sent with the IOC filling type set for market orders. The MQL5 documentation asks for
   RETURN on pending orders; these orders may be refused.
10. Stage 1, stage 2, break-even and trail: the result of the close or modification is not checked; the stage flag is
    set to "done" even when the server refused. Nothing is tried again.
11. Hard drawdown lock: one attempt to close, then the bot returns at the lock check on every tick, before the
    end-of-day close. A position whose close was refused is left unmanaged (its server stop stays).
12. Gates before new-bar work: when the spread is too wide on the first tick of a new M5 or M1 bar, that bar's scan or
    trigger test is skipped for good (the new-bar flag is already used up). Tester and live then differ.
13. Daily result counts exit deals only; commission booked on entry deals is left out.
14. Position keys in the terminal's global variables are deleted only on flatten and stagnation exits; trades closed
    by stop or target leave theirs behind.
15. No refusal of a real account. Hedging mode is only a warning.
16. No line says why a signal was not traded and no gate counts are kept.

## Readings that differ from the lead's bot (neither is "wrong" by the rulebook's text)
- The trigger is tested on the M1 bar that closed at the moment of arming.
- The runner trail needs +2.0 R at the M5 close (not latched).
- Stagnation: tested at every M5 close from minute 40 (same as the lead's).
- Killzone 2 uses the same (Asian) box; no multi-bar impulse.

## Same as the rulebook
Step 1 bias; ATR floor; volume surge; depth band; reclaim; micro lower-high, structure break, body ratio and FVG;
cases A / B / C; stop formula and clamp; 4.5 R target; stage levels 1.5 R / opposing pool ≥ 2.2 R or 3.0 R;
break-even + 0.15 R; end-of-day close 22:45 / Friday 21:45; throttle and lock thresholds.
