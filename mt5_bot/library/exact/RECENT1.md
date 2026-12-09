# RECENT-1 — a strategy that works in the recent six years

Written 2026-12-09, before any RECENT-1 list has run. Every number of RECENT-1 comes from the runs and the script named
here, and nothing below is changed after a result; a change is a new, logged variant.

## The owner's decisions (O-240 and his answers O-241, 2026-12-09)

- Only the recent years count: "i want strategy which works now not on 1999 ... focus on last 6 years".
- The six years are 2019-12-01 to 2025-11-30. The candles from 2025-12-01 on stay on his computer (sealed period).
- They are used as: choose on 2019-12-01 to 2023-11-30 (TUNE window, four years); check the chosen ones once on
  2023-12-01 to 2025-11-30 (CHECK window, two years); then the best on the sealed period on his computer; then the demo.
- Only a strategy WITH an edge counts. The best 3 are always shown with their full numbers, also when none passes.
- All markets in the data, as offered to him: forex, stock indices, metals and other commodities, crypto (group A).
  Shares, ETFs and exotic forex are not in it. 15-minute, 1-hour and 4-hour candles. Buys and sells.

## The lead's values (MINE, not the owner's; listed for his check)

Candidate setups
- Each indicator of the library alone (level "alone"), with the settings grid (main length x 0.5 / 1 / 2, main
  multiplier x 2/3 / 1 / 1.5) and both exit sets (base: stop 1.5 x ATR(14) and the opposite mark, the indicator's own
  levels where it has them; struct: exit beyond the last swing of 5 or 50 candles, with or without the opposite mark).
- Buys and sells as SEPARATE units (`--sides long` and `--sides short`), so a strategy trades one side only.
- Fill at the close of the signal candle. Spread, commission, slippage and financing (swap) in the net R.
- Lists (script `research/p3_exact_audit/recent1_lists.py`, make_level units unchanged, history tracks long and recent):
  every affordable chart is listed, also the ones without a qualifying year before 2019 (that rule of make_level judges
  history before 2019, which RECENT-1 does not use).

| List | Bar size | Units | Charts | SHA-256 of the list |
|---|---|---|---|---|
| RC01-A-H4 | 4-hour | 170,604 | 63 | 00edff01f8a42fe5900efeb693a090187ff4d745ed7a48243b5c5d96c641484d |
| RC02-A-H1 | 1-hour | 124,568 | 46 | 5a89c6343acf31c84064ed0e9a3c78162ea550dec5a8b678892c10c2b0d461ac |
| RC03-A-M15 | 15-minute | 123,096 | 46 | f1a1a7add335117da7cd8de9fff09a91a4e249673f7ad51727fc4d4a4557a005 |

Together 418,268 units; all are counted in N.

Runs (one run per list, through the gate: `gate.py open-exact` with this text; the period "exact" ends 2025-11-30)
- `run_level --period exact --addendum-id <list> --include-financing --n-sets 1 --luck-share 0.01 --workers 4` and
  `--from` (candles before that date are not loaded, so the indicators warm up on real candles before the TUNE window):
  4-hour 2016-12-01, 1-hour 2018-12-01, 15-minute 2019-06-01. Trades with a fill before 2019-12-01 are not used.
- The random comparison is the smallest the runner takes (description only).

Choice on the TUNE window only (script `research/p3_exact_audit/recent1_select.py`, command `select`)
- Net R of a trade = r_after_commission minus financing_r (a missing financing counted as 0). A trade belongs to the
  window of its fill time. Tune years: Dec 2019 to Nov 2020, Dec 2020 to Nov 2021, Dec 2021 to Nov 2022, Dec 2022 to
  Nov 2023.
- A unit is eligible when it has at least 240 trades in the TUNE window (60 a year, so that the 60 trades of the sealed
  year can be expected) and a net mean R above 0 in EACH of the four tune years.
- Per market (over its bar sizes and both sides): the eligible unit with the highest weekly score (t of the weekly net
  R sums) of its TUNE trades; ties go to the lower unit id.
- Finalists: the 30 markets with the highest such score (ties: lower unit id), one strategy each.

The check on the CHECK window (once, same script, after the choice is fixed)
- Per finalist, its CHECK trades at standard sizing (0.5 % of equity risked per trade, one trade at a time), net of all
  costs: at least 120 trades; net mean R above 0; weekly score at least 2.94 (one-sided 5 % shared by the 30
  finalists, 0.05 / 30); and T1 to T7 of PLAN 3.1 (`sim/score.gates`, period "confirmation"; T9 not used) on the
  closed-trade daily equity (a trade's result counts from the end of its exit day; open trades are not marked, so the
  drawdown can be a little smaller than a marked-to-market one).
- T8 (PLAN 5 stress: worse fills by half the median spread, swap x 1.5 on the paying side): stage 2. The finalists are
  put in their own list per bar size (units unchanged), opened through the gate with a short text naming this one,
  and run with the same `--from` and `--include-financing` plus `--stress-trades`. Their normal trades must equal
  those of stage 1 (any difference stops RECENT-1 and is reported). T8 = the stress trades of the CHECK window have a
  net profit above 0 and a profit factor of at least 1.15.
- A finalist that meets every line has "an edge in the check".

What comes out
- The best 3: the finalists with an edge in the check, by their CHECK weekly score. If fewer than 3 have one, the list
  is filled with the next finalists by CHECK weekly score, each marked "did not pass" with the lines it failed.
- The best one with an edge goes to the owner's computer: the Expert Advisor of that strategy in the MT5 Strategy
  Tester on the sealed period (2025-12-01 to the last full month), judged by T1 to T9 of PLAN 3.1, sealed column (at
  least 60 trades), and P2 sealed (at least 3 of 4 quarters net profitable); then the demo.
- If no finalist has an edge in the check, nothing is called proven, the result is reported in full, and no candle of
  the sealed period is used.

## Known limits (stated before the results)

- The lead has seen results of 2019 to 2025 before (the default-settings lists EX01 to EX09 by zone); no choice in
  RECENT-1 uses them, but the CHECK window is not a period the lead has never looked at.
- 418,268 candidate units and one choice per market: the best TUNE scores are inflated by selection. Only the CHECK
  window, the sealed period and the demo can show whether a choice is real.
- Financing uses today's swap table for past nights. The CHECK equity is closed-trade, not marked to market.
- One market's strategy is judged alone; the owner's one EA trades one strategy on one market and bar size.
