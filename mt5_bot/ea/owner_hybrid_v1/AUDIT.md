# Reading of the owner's Expert Advisor `Robertino_Hybrid_v1.mq5` against his setup (O-054)

The code is the owner's. It is kept outside this repository, unchanged (846 lines, SHA-256 begins `bf3cdf354bbc6660`).
Nothing in it was edited. Not compiled and not run here (no MetaTrader in this environment). Everything below is from
reading the code, the MQL5 documentation (www.mql5.com, read 2026-12-04) and the broker properties in the owner's export
(`mt5bot_export/small/symbols_static.tsv`, `sessions.tsv`). Log: D-091, I-033, I-034.

## 1. What the code does with the account and the computer
- Reads one file, `regime_state.csv`. Writes no file. No internet access, no DLL, no other program.
- Sends orders: buy limit, sell limit, change of stop, close of position, deletion of pending order.
- **No check for demo or real account.** On a real account it trades real money.
- The risk governor acts on **every** position of the account: manual trades, other robots, every symbol.

## 2. Where the code does what the setup says
VIX ratio above 0.95; D1 close against EMA50; the H1 bar of server hour 16; volume above the median of 20; close in the
top / bottom 35%; trigger 0.05 x ATR14(D1) beyond the bar; limit at high - 0.15 x ATR14(H1); stop 1.5 x ATR14(H4);
chandelier 10 closes / 2.5 x ATR on H4. Gold: real-yield and COT limits; close beyond the 20-bar H4 high/low (shifts
2..21); volume above 1.20 x median of 20; limit at 38.2% of the bar; stop 1.75 x ATR14(H4); chandelier on D1.
Risk 0.50% per idea, add 0.25%, cap 2.00% for the robot's own trades; spread limit 2.0% of ATR14(D1); completed bars.

## 3. Where the code differs from the setup
| # | Setup | Code |
|---|---|---|
| 1 | Trigger "within the next 2 H1 bars" | watches 3 H1 bars (17:00-20:00 server) |
| 2 | Time exit "10 trading days (240 hours)" / "15 trading days (360 hours)" | 240 / 360 clock hours, weekends included (10 / 15 calendar days), checked only when a new H4 bar (US30) or D1 bar (gold) starts |
| 3 | Heat cap "4.00% account-wide" | not in the code; only the 2.00% cap of the robot's own trades |
| 4 | Add only "on a fresh 10-bar H4 structure break" | no such test; the add is placed on the next normal entry signal |
| 5 | Add only if the position is ">= +1.5R" and the stop ">= +0.25R" | R is estimated from the ATR of the moment, not from the stop the trade started with |
| 6 | Limit "expiring in 3 H1 bars" / "4 H4 bars" | 3 / 16 clock hours from the moment the order is sent |
| 7 | "Only 07:00-18:00 UTC" | in the Strategy Tester the clock the code calls UTC is the server clock (see 4.1) |

## 4. What will distort a test or the live behaviour
1. **Tester clock.** MQL5 documentation: "During testing in the strategy tester, TimeGMT() is always equal to
   TimeTradeServer() simulated server time." The server is 2 h (US winter) or 3 h (US summer) ahead of UTC. In the
   tester the window 07-18 is therefore server time: the US30 trigger is watched only 17:00-18:00 instead of
   17:00-20:00, and gold is also evaluated at 08:00 server, which the live robot never does. Setting the two inputs
   `InpBusyStartHourUTC = 9` and `InpBusyEndHourUTC = 20` **in the tester only** gives the same entry moments as live in
   both halves of the year (US30 watch 17:00-20:00; gold at 12:00 and 16:00 server), except the single first tick at
   20:00 server in US summer.
2. **Gold signals are checked only at the first tick of a new H4 bar** and only if the guards pass at that moment. With
   the break guard (first / last H4 bar of the day) and the 07-18 UTC window, live this leaves the bars closing at 12:00
   and 16:00 server: 2 of 6 per day. A breakout bar closing at any other time is never traded.
3. **Smallest position.** US30: 0.1 lot = 0.10 USD per index point. Gold: 0.01 lot = 1 USD per 1 USD move. If the
   smallest lot risks more than 0.50% of equity the code skips the trade and writes nothing to the log. With 10,000 USD
   that is a US30 stop of 500 points or more, a gold stop of 50 USD or more.
4. **Without `regime_state.csv` nothing is traded** (unless the tester bypass input is on). A day without a row = no trade.
5. **Speed.** A 1-second timer and a full re-read of the CSV every 5 simulated minutes: a test over many years may be slow.
6. **Order filling.** The code never sets the filling type. US30 and gold allow only "immediate or cancel" at this
   broker; the documentation says pending orders should use "return". Whether the tester / broker refuses the limit
   orders (error 10030) will show in the Journal of the first run. Expiry type "specified" is allowed for both symbols.
7. **One chart only.** In the tester the robot runs on one symbol and reacts only to that symbol's ticks. US30 as the
   test symbol covers both (gold is read as a second symbol).
8. **Restart.** The US30 watch and the day-start equity are kept in memory only. On start the code evaluates the last
   completed gold H4 bar at once, even if it closed up to 4 hours earlier.

## 5. Risk governor (cannot be tested in the Strategy Tester: there are no manual trades there)
- "Adding to a loser": closes any newer position on a symbol whenever an older one on that symbol is negative, even by
  the spread, whatever the direction (a hedge is closed too) and whoever opened it.
- 0.50% cap per ticket: on a manual trade larger than that, the stop is moved at once to the distance that loses 0.50%
  of equity (can be a few points), or the trade is closed if price is already beyond it.
- Daily breaker: closes everything once. After that, for the rest of the UTC day, the governor does nothing: a manual
  trade opened later that day is neither closed nor given a stop. A close that fails (market closed) is not repeated.
  After a restart of the robot the day starts again from the equity of that moment.
- It would also act on the positions of any other robot on the same account.

## 6. Expected compile warnings (not errors)
Signed / unsigned comparison of position times; `Commission()` of a position may be flagged as obsolete;
`#property strict` is ignored by MQL5.
