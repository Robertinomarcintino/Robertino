# DEV-2 — USDJPY, 1-hour candles, buys only: lock a small profit once the trade has gone well

Written 2026-12-10 by the lead under the owner's delegation O-249 ("you have completly free hands to develop one strategy with
edge proven on only one instrument. you can use anything you can to be able to achieve this goal."). Every value below is the
lead's. Frozen before any DEV-2 trade is read; a change after the run is a new logged variant (DEV-3), never an edit of this text.

## Why

- DEV-1 (P3-0277, D-184): the base rule (V1) met every line on 2019-12 .. 2025-11 except T1: it wins only 33 % of its trades
  (the wins are large, 3.3 times the losses). Moving the stop to the fill after +1 R (DEV-1 V3) did not help: 192 of its 650
  trades went to +1 R and then came back to the fill, closing at about 0 R (mean -0.031 R after costs), which counts as a loss.
- DEV-2 keeps everything of DEV-1 V3 and changes one thing: after the trigger the stop goes a little ABOVE the fill
  (fill + lock x R), so a trade that went well and comes back closes with a small profit instead of nothing. Large wins are
  untouched: the stop does not follow the price, and the crossing-under exit still closes the trade.
- The engine change (optional `lock_r` on the break-even stop; absent or 0 = the old behaviour, unit ids unchanged) is tested
  by `research/tests/test_p3_exact_lock.py` on hand-made bars; every earlier engine test passes unchanged.

## The units (list `DEV2-USDJPY-H1`, made by `research/p3_exact_audit/dev2_lists.py`)

Every unit: USDJPY, 1-hour candles, buys only, one trade at a time, entry AT THE CLOSE of the signal candle; signal = the
narrow kernel estimate crosses over the main one (`nw_rqk`, bandwidth 16); the long is closed AT THE CLOSE of the candle
where the narrow estimate crosses under (DEV1.md wrongly says "next open"; the engine has always closed at that close);
first stop 1.5 x ATR(14) below the fill; no target. When a candle's high reaches
fill + trigger x R (R = the first stop distance), from the NEXT candle the stop is fill + lock x R.

| Unit | Trigger | Lock | Role |
|---|---|---|---|
| C0 | 1.0 R | 0 (the fill) | control = DEV-1 V3, same unit id `S0a93266e99a2`; not choosable |
| V1 | 1.0 R | 0.25 R | candidate |
| V2 | 1.0 R | 0.5 R | candidate |
| V3 | 1.5 R | 0.5 R | candidate |

- List `DEV2-USDJPY-H1`: 4 units, SHA-256 f421e3294c745b92ef64a475460b43f6f23ec0dd93f1456606e9ab6e5bbbef2d
  (compressed copy `research/p3_exact/lists/units_DEV2-USDJPY-H1.json.gz`). 3 new variants in N (C0 was counted in DEV-1).
- One run, all bars of the exact period (1999 to 2025-11-30; nothing of the sealed period):
  `run_level --units <list> --sha256 f421e3294c745b92ef64a475460b43f6f23ec0dd93f1456606e9ab6e5bbbef2d --period exact --addendum-id DEV2-USDJPY-H1 --include-financing --stress-trades --n-sets 1 --luck-share 0.01 --workers 1`.

## The choice (script `research/p3_exact_audit/dev2_select.py`, once, on the run above)

- Check first: C0's trades (normal and stress, all bars) must equal DEV-1 V3's in P3-0276; any difference stops DEV-2.
- Pass rule and choice exactly as DEV-1 (`dev1_select.evaluate`, unchanged): development window = fills from 2019-12-01 to
  2025-11-30; net R = r_after_commission minus financing_r; at least 450 trades; net mean R above 0; T1 to T7 of PLAN 3.1
  (`sim/score.gates`, period "confirmation") on the closed-trade daily equity at 0.5 % risk per trade; T8 = stress trades
  with net profit above 0 and profit factor at least 1.15.
- Chosen: the passing candidate (V1 to V3) with the highest weekly score; ties to the lower number. C0 is never chosen.
- Described beside it, not a gate: every unit per calendar year 1999 to 2025 and its totals 1999 to 2018.

## What follows

- A candidate is chosen: its Expert Advisor is written and checked against the engine's trades; then the owner's Mac runs it
  in the MT5 Strategy Tester on the sealed period (2025-12-01 to the last full month), judged by T1 to T9 of PLAN 3.1, sealed
  column (at least 60 trades), and P2 sealed (at least 3 of 4 quarters net profitable). Only that result can call the edge
  proven. Then the demo.
- None passes: reported in full; nothing goes to the sealed period; a next attempt is a new frozen text (DEV-3).

## Known limits (stated before the results)

- This rule was shaped after seeing DEV-1's development-window trades (the 192 trades that came back to the fill). A pass on
  the development window shows the change fits these years; it does not prove the edge. The sealed period and the demo decide.
- Financing uses today's swap table for past nights. The equity is closed-trade, not marked to market.
