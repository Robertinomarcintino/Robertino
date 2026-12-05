# ITRE-v5 — readings of the owner's rulebook

Source: the owner's file `itre_v5_master_architecture_rulebook.md` (O-067), 205 lines,
SHA-256 `6c95acf487cf5f0f4b9d37c30338b9f1ece814decd12acae94832a36527894ba`.
The rulebook is the definition. It is kept outside this public repository until the owner says where it may go.
Every number and rule in it is used exactly as written and is an input of the bot with his value as default.

This file lists only the places where the rulebook is silent, has two possible readings, or needs something
the Strategy Tester does not offer. Each item is **mine, not the owner's**, until he confirms it (D-089).
Q1–Q5 were answered in O-068 (see the table).

## Asked of the owner — answered in O-068

| # | Place | His answer | What is built (the lead's decision by his word, D-096) |
|---|---|---|---|
| Q1 | Killzone-2 box | "best logical decision" | The session before killzone 2: from the start of killzone 1 to the minute before killzone 2 (gold 09:00–14:29, Japan 02:00–16:29). Reason: the rulebook's own table calls killzone 1 "London sweeping Asia" and killzone 2 "NY sweeping London". `InpKZ2BoxMode`. |
| Q2 | "FVG OR Multi-Bar Impulse" | "look for multi bar impulse and use best logic" | Impulse = 3 M1 bars in a row that each close in the trade direction and beyond the bar before, with the joint body (open of the oldest to close of the newest) at least 0.55 of the joint range. 3 is the FVG's own bar count, 0.55 the rulebook's displacement ratio; no new number. The limit price of case B keeps the rulebook's formula. `InpAllowMultiBarImpulse`, `InpImpulseBars`. |
| Q3 | Stagnation exit | "Idk what you mean by that" | Tested at every M5 close from minute 40 on while stage 1 is not done (the lead's reading; explained to him again). `InpStagnationOnce`. |
| Q4 | Throttle recovery | "use the best logic" | Risk is 0.25% while equity is at or below peak − 5%, 0.50% otherwise: the rulebook's condition read at every tick, no added number. |
| Q5 | Test setup | "change the date for unseen part as well" | Window as the rulebook has it; the project's unseen period follows his 70/30 split (unseen from 2025.06.11). Deposit 100,000 and delay 50 ms are the lead's. See `TEST_PROTOCOL.md`. |

All of these are the lead's choices made on the owner's word, fixed before any run.

## Readings that follow the text as literally as possible (mine)

Step 0
- M1. 0.1 and 0.2 name no symbol or magic, 0.3 and 0.5 do. So equity, peak equity, daily realised result and the loss
  streak are read on the whole account; the end-of-day close and the single-exposure rule on this symbol and magic.
  "Flatten all positions" at the 8.5% lock is therefore the whole account. Switch `InpSupervisorScope` (account / this bot).
- M2. Peak equity = highest account equity seen since the bot first started, persisted. The permanent lock is persisted
  and is released only by an input set by hand.
- M3. Day-start balance = balance at the first tick of the server day. One "loss" = one position fully closed today whose
  net result (all its deals, commission and swap included) is below zero.
- M4. Step 0 gates everything downstream: no arming and no order outside a killzone, Monday before 10:00, Friday after
  17:30, in a news window, above the spread limits, or while a position or pending order of this bot exists. Bounds
  inclusive to the minute. A limit order already resting at the end of a killzone stays until its own 8-minute expiry.
- M5. News shield: live = the terminal's calendar. The Strategy Tester has no calendar, so the tester reads a file made
  from the same calendar by a script on the owner's terminal (high importance; USD for gold; JPY and USD for Japan).
  Without the file the bot refuses to start in the tester. Events without an exact time are ignored.
- M6. Spread limits are tested when the trap is armed and again when the order is sent.

Step 1
- M7. Evaluated at every newly closed M5 bar (the text allows M15 or M5).

Step 2
- M8. Box in M15 bars: the M15 bars that lie fully inside the box (gold: bars 01:15 … 08:45; Japan: 19:00 … 23:45 of the
  previous calendar day and 01:00 … 01:45; on a Monday the previous calendar day has no bars, so the box is
  Monday 01:00 … 01:45 only, which matters only for Japan's killzone 2 on Mondays).
- M9. "Not already closed through": every completed M15 bar after the box (pool A) or newer than k (pool B) that closed
  before the older of the two sweep bars opened. Pool A is void if one closed below it; pool B needs Close > Low[k].
- M10. "Nearest valid pool below recent price": recent price = close of the last completed M5 bar; the highest valid
  level below it is the pool. Only that one pool is tested for the sweep.
- M11. Opposing target = highest high (lowest low) of M15 bars 1…24 at the moment of arming, fixed for the trade.

Step 3
- M12. ATR(M15,14) of the last completed bar is read at arming and that value is used for depth, invalidation, stretch,
  stop and clamp. The runner trail uses the value current at each M5 close.
- M13. The two invalidation tests are made on closed bars (M1 low, M5 close). They also cancel a resting limit order of
  that trap.
- M14. No cool-down: a new M5 bar may arm again (same or another pool) whenever the bot is idle and all gates hold.
  While armed, later M5 bars do not re-arm or extend the 15 minutes.

Step 4
- M15. Only M1 bars that close after the arming moment are tested. idxLow = shift of the lowest low among M1 bars 1…10
  (most recent on a tie). All three bullets of 4.2 are required.
- M16. Shorts mirror: Stretch = sweep extreme − Bid; FVG short = High[1] < Low[3]; sell limit = Low[3] − 0.5 × (Low[3] − High[1]).
- M17. Case C, a refused order, an unfilled limit: the trap is disarmed.

Step 5
- M18. Planned entry = Ask (long market), Bid (short market) or the limit price. After the fill, R is measured from the
  real open price to the initial stop.
- M19. Size: his formula; below the minimum lot the minimum lot is used as written (the excess risk is logged).
- M20. Partial closes: 40% of the initial volume rounded down to the volume step; if that is below the minimum volume
  nothing is closed at that stage (logged) and the stop move of stage 1 still happens.
- M21. Stage 2 only after stage 1. If price jumps over both levels both are done in order.
- M22. Runner trail: latched once stage 1 is done and +2.0 R was reached. M5 fractal = the same 5-bar form as the M15
  fractal, latest confirmed one. "Tighter" = the candidate that locks more profit; used only if beyond the break-even
  stop and beyond the current stop by more than 2 points.
- M23. A stop change that the server refuses (for example market closed) is sent again on later ticks; it is never dropped.

Not from the rulebook (project rules)
- M24. The bot refuses a real account unless `InpAllowRealAccount` is set by hand. It writes no account identity.
- M25. Every gate counts how often it passed and blocked; the totals are printed at the end of a run.

## Broker facts checked against the rulebook's table (owner's own export, logged)

| Item | Rulebook | His account |
|---|---|---|
| XAUUSD digits / point | 2 digits | 2 / 0.01 |
| XAUUSD spread in the killzone hours | max 0.28 | median 0.05–0.13, 90th percentile 0.10–0.27 by year 2019–2025 (M1 bars) |
| JPN225 exists | preset B | yes: "Japan 225 Index", point 0.1, minimum lot 0.1, contract 100, profit in JPY |
| JPN225 spread in the killzone hours | max 8.5 | 7.0 or 8.0 points in most years; 90th percentile 13.6 in hours 16–18 of 2023 |
| Filling / expiry | query from server | both symbols: IOC only, timed expiry allowed, stops level 0 |
| Trading session | — | XAUUSD 01:01–23:59, JPN225 01:00–23:59 (Friday to 23:55) |

Not checkable here: how often the M15 ATR floors (2.20 and 85.0) are met. M15, M5 and M1 history is on the owner's Mac only.
The gate counters of the first run will show it.

## Further gaps found while coding

`QUESTIONS_itre_v5.txt` lists 23 more places (items 1–23), each mine until confirmed. None changes a number of the rulebook.

## Lead's review of the code (C-ITRE-1)

Read in full before the first compile. Four changes:
1. Calendar reads (bot and export script) took the number of events from the function's return value, which is only
   true/false; one event per request would have been used. The number is now taken from the array that comes back.
2. Live news shield: four days without a single calendar value now counts as "calendar not loaded" (entries blocked).
3. The 15 armed minutes: exactly the M1 bars that close within them are tested (before, the last one depended on the
   second at which the first tick of a minute arrived).
4. A market order that the server accepted but whose position is not yet visible no longer drops the trap's pool and
   target before the position appears.
