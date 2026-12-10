# DEV-1 — one strategy on one market: USDJPY, 1-hour candles, buys only

Written 2026-12-10 by the lead under the owner's delegation O-249 ("you have completly free hands to develop one strategy with
edge proven on only one instrument. you can use anything you can to be able to achieve this goal."), after O-247 ("try to
develop only one functional strategy and on only one commodity or ticker.") and O-248. Every value below is the lead's.
Frozen before any DEV-1 trade is read; a change after the run is a new logged variant (DEV-2), never an edit of this text.

## Why this market and this rule

- USDJPY buys earn the overnight interest difference instead of paying it (FOCUS-1, P3-0267: financing -0.015 to -0.028 R
  per trade, i.e. earned); low cost; the longest 1-hour history in the data (from 1999).
- Base rule = RECENT-1 unit `Sfb0305349014|USDJPY|H1`, the best of the 30 RECENT-1 finalists on 2023-12 .. 2025-11
  (P3-0271: 222 trades, +0.391 R, weekly score 2.11; it failed the score bar 2.94, T1 win rate 32 %, T6 58 % profitable
  months and T7 best month 29 %). Because that window was seen, the development numbers below are NOT a clean test.

## The six variants (list `DEV1-USDJPY-H1`, made by `research/p3_exact_audit/dev1_lists.py`)

Every variant: USDJPY, 1-hour candles, buys only, one trade at a time, entry AT THE CLOSE of the signal candle; signal = the
narrow kernel estimate crosses over the main one (`nw_rqk`, bandwidth 16); the long is closed at the next open after the
narrow estimate crosses under; first stop 1.5 x ATR(14) below the fill.

| Variant | Filter | Exit |
|---|---|---|
| V1 | none (exactly the RECENT-1 unit) | as tested: stop, crossing under |
| V2 | none | plus a profit target at 2 R |
| V3 | none | stop moved to the fill price from the bar after a bar reached fill + 1 R |
| V4 | buy signals only while the DAILY kernel estimate (bandwidth 16, closed daily bars) rises | as V1 |
| V5 | as V4 | as V2 |
| V6 | as V4 | as V3 |

- List `DEV1-USDJPY-H1`: 6 units, SHA-256 e071e43c5f50c864d7dd47c12017af3bf10e1464e1d2d411de475d977293cb82
  (compressed copy `research/p3_exact/lists/units_DEV1-USDJPY-H1.json.gz`). 6 new variants in N.
- One run, all bars of the exact period (1999 to 2025-11-30; nothing of the sealed period):
  `run_level --units <list> --sha256 e071e43c5f50c864d7dd47c12017af3bf10e1464e1d2d411de475d977293cb82 --period exact --addendum-id DEV1-USDJPY-H1 --include-financing --stress-trades --n-sets 1 --luck-share 0.01 --workers 1`.

## The choice (script `research/p3_exact_audit/dev1_select.py`, once, on the run above)

- Development window: fills from 2019-12-01 to 2025-11-30. Net R = r_after_commission minus financing_r (missing as 0).
- Check first: V1's trades in the window must equal those of RECENT-1 (P3-0269); any difference stops DEV-1.
- A variant passes when, in the window: at least 450 trades (75 a year, so that 60 can be expected in the sealed year);
  net mean R above 0; T1 to T7 of PLAN 3.1 (`sim/score.gates`, period "confirmation") on the closed-trade daily equity at
  0.5 % risk per trade; and T8: its stress trades (worse fills, swap x 1.5 on the paying side) have net profit above 0 and
  profit factor at least 1.15.
- Chosen: the passing variant with the highest weekly score (t of the weekly net R sums); ties to the lower variant number.
- Described beside it, not a gate: every variant per calendar year 1999 to 2025 and its totals 1999 to 2018.

## What follows

- A variant is chosen: its Expert Advisor is written and checked against the engine's trades; then the owner's Mac runs it in
  the MT5 Strategy Tester on the sealed period (2025-12-01 to the last full month), judged by T1 to T9 of PLAN 3.1, sealed
  column (at least 60 trades), and P2 sealed (at least 3 of 4 quarters net profitable). Only that result can call the edge
  proven. Then the demo.
- None passes: reported in full; nothing goes to the sealed period; a next attempt is a new frozen text (DEV-2).

## Known limits (stated before the results)

- The lead has seen USDJPY's 2019 to 2025 results of the base rule (RECENT-1) and of the earlier lists; the development
  window shows whether a variant fits these years, not whether its edge is real. The sealed period and the demo decide.
- Financing uses today's swap table for past nights. The equity is closed-trade, not marked to market.
