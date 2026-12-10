# PROG-3 — improve DEV-2 V2 (USDJPY), and one rule for gold and one for cocoa (O-250)

Written 2026-12-10 by the lead under the owner's delegation (O-249, O-250: "free hands ... only best results with real
edge"). Every value below is the LEAD'S, not the owner's. Frozen before any unit of the three lists is run on any candle.

## Design (stricter than DEV-2)

DEV-2 V2 was chosen on 2019-12 .. 2025-11 and is therefore in-sample there. Here every choice is made on ZONE 1 ONLY
(the discovery candles) and the chosen rule is judged ONCE on the later candles it was not chosen on:

| Track | Market, bar | Zone 1 (choice) | Zones 2+3 (judged) |
|---|---|---|---|
| DEV3-USDJPY-H1 | USDJPY 1-hour | 1999 .. 2018 | 2019-01 .. 2025-11 |
| GOLD1-XAUUSD | XAUUSD 1-hour / 4-hour | 2016-01 .. 2018-12 (the loader's history start for these bar sizes) | 2019-01 .. 2025-11 |
| COCOA1-D1 | Cocoa daily (the only bar size it is affordable on) | 2018-01 .. 2021-12 (recent track) | 2022-01 .. 2025-11 |

One list per track, one run per list under the gate's open marker of that list, script
`research/p3_exact_audit/prog3.py` (tests `research/tests/test_prog3.py`), lists made by
`research/p3_exact_audit/prog3_lists.py`. Every candle before the sealed period is loaded; nothing from 2025-12-01 on.
Only rules an Expert Advisor can run from MetaTrader's own prices.

## The candidates

Base rule of every nw_rqk candidate = DEV-2 V2 exactly: nw_rqk (bandwidth 16, rel_weight 8, start_bar 25, lag 2), buy at
the close of the candle where the narrow estimate crosses over the main one (sell: under), first stop 1.5 x ATR(14),
after a candle reaches fill + 1.0 R the stop goes to fill + 0.5 R from the next candle, closed at the close of the
opposite crossing candle. "Daily state" = read on the last CLOSED daily candle; buys only while it is up, sells only while
it is down. New engine parts: `ind_trend_state` (close above the close N daily candles earlier, or above the simple
average of the last N closes) and `ind_clock` (server-clock hour), tests `research/tests/test_ind_trend_state_clock.py`.

- DEV-3: C0 = V2 itself (control; its trades must equal P3-0278's V2, else the run stops). F1 V2 + nw_rqk daily slope
  (DEV-1's filter, bandwidth 16); F2 / F3 / F4 V2 + close above the close 120 / 60 / 20 daily candles earlier;
  F5 / F6 V2 + close above the simple average of the last 200 / 50 daily closes.
- GOLD-1: G1 V2 unchanged on XAUUSD 1-hour (buys; a pure transfer of the rule); G2 G1 + daily 120 state; G3 1-hour both
  sides + daily 120 state; G4 4-hour buys + daily 120 state; G5 4-hour both sides + daily 120 state; G6 G2 inside the
  day only: signal candles opening 01:00 .. 20:00 server time, every position closed at the close of the 22:00 candle
  (no night held: gold buys pay about 0.04 % of the price a night in today's swap table).
- COCOA-1 (daily): K1 V2 rule, buys; K2 V2 rule, both sides; K3 K2 + 120-candle state of the same daily candles;
  K4 supertrend (10, 3.0) flips, both sides, first stop 1.5 x ATR(14), then the stop follows the supertrend line,
  closed at the close of the opposite flip.
- The 120 for gold and cocoa is the lead's prior (6-month time-series momentum is the lookback most cited for futures
  trend effects); the lead also saw, before writing this, that on USDJPY zone-1 V2 trades the 120-day split was the
  strongest of six trend splits (a scratch look at zone-1 trades only, not reported as a result).
- Every candidate carries its PLAN 6 P4 neighbours in the same list (sim/proof.enumerate_neighbours, +-15 %, whole numbers
  by at least 1, one value at a time; the clock hours are session definitions and are not moved).
- Units: DEV3 115 (7 + 108 neighbours), GOLD1 112 (6 + 106), COCOA1 62 (4 + 58); all 289 count in N.
- List SHA-256 (made by `prog3_lists.py`; compressed copies in `research/p3_exact/lists/`):
  DEV3-USDJPY-H1 73ccc42856be68589aa1024c01097aaa2047793b1f14102e21fb19d15480a398;
  GOLD1-XAUUSD 0add62e069fc1d069442c6edd28a8043ff23b2f657c23ae553a4afacbdaaae89;
  COCOA1-D1 0bc3cfbabc1e2500340e146f67e64294e95a2d5342ed6723ef22a237457bf0f7.

## Choice (zone 1 only, once)

Among the candidates with at least 60 zone-1 trades (daily: 30; `zones.min_trades`) and a zone-1 mean net R above 0, the
best zone-1 weekly score (ties: list order). DEV-3: the score must also be above V2's own zone-1 score. Net R = R after
commission minus the financing estimate. No eligible candidate = the track ends with "no choice".

## Judged once (zones 2+3 and the 36-month validation window 2022-12-01 .. 2025-11-30)

| Line | Pass |
|---|---|
| E1 benchmark (PLAN 5) | zones 2+3 mean R after commission above 1,000 random-entry sets of `luck.benchmark_frame` (same direction mix, stop, stop move, holding times from the rule's own signal exits, costs; financing out on both sides): p = (1 + sets at least as good) / 1001 <= 0.05/3 (three tracks) |
| E2 | zones 2+3 net mean R > 0 and weekly score >= 2.0 |
| P1 | T1..T9 on the validation window (account at 0.5 % risk, T8 on the stress run, T9 >= 200 trades) |
| P2 | at least 4 of the 6 half-years of the validation window net profitable |
| P4 | every neighbour of the chosen candidate on the validation window net profitable with profit factor >= 1.15 |
| P5 | block bootstrap of the daily net returns of the validation window: p <= 0.05/3 (seed 20261211) |

- "Beats random entries" = E1 and E2. "Proven on validation" = E1, E2, P1, P2, P4 and P5 (PLAN 6; P3 does not apply to one
  market; P6 red team and P7 Strategy Tester come after).
- DEV-3: the chosen filter REPLACES V2 only if it beats random entries and, on the validation window, both its profit
  factor and its return / max drawdown are at least V2's. Otherwise V2 stays as it is.
- A track whose chosen rule does not beat random entries offers nothing for the sealed period.
- Every candidate's numbers on every zone are reported, chosen or not.

## Known limits (stated before any result)

- Cocoa: zone 1 has about 1,000 daily candles; the rehearsal counted 19 crossings up for K1, 38 signals both ways for K2,
  16 for K3 and 32 for K4, so K1 and K3 cannot reach 30 zone-1 trades. Zones 2+3 hold about 1,000 daily candles, so no
  cocoa rule here can reach T9's 200 trades: COCOA-1 cannot be "proven on validation"; at most it can beat random entries.
- Gold: zone 1 is three years. G4 had 45 buy signals in zone 1 (below 60) and cannot be chosen.
- Financing is today's swap table applied to the past (gold and cocoa buys pay, sells receive a little).
- Zone 1 of USDJPY was read before (DEV-1, DEV-2, the red team); the zone-1 choice is free of zones 2 and 3 but not of
  earlier looks at zone 1.
- The validation window lies inside zones 2+3 and inside the window DEV-2 V2 was chosen on (C0's numbers there are
  in-sample for V2).
