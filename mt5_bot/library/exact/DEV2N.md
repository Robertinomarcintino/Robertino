# DEV-2N — is DEV-2 V2 a lucky peak? Its 16 parameter neighbours (PLAN 6, P4)

Written 2026-12-10 by the lead under the owner's delegation O-249. Every value below is the lead's, except the P4 line,
which is PLAN 6 as it stands. Frozen before any DEV-2N trade is read; a change after the run is a new logged text.

## Why

DEV-2 V2 (P3-0279, D-186) passes T1 to T8 on 2019-12 .. 2025-11 but was shaped on those years, and the sealed period can be
opened only once for the whole project. Before asking the owner for it, the checks that need no sealed data come first.
PLAN 6 P4 asks that every parameter moved one step down and one step up still makes money: if V2 sits on a narrow peak,
its neighbours fail and the sealed run would most likely be wasted.

## The units (list `DEV2N-USDJPY-H1`, made by `research/p3_exact_audit/dev2n_lists.py`)

C0 = DEV-2 V2 itself (unit `S8034a3e66d49|USDJPY|H1`), a control. The 16 neighbours change ONE value of V2 each, by
`sim/proof.enumerate_neighbours` (PLAN 6 P4 default step 15 %; whole numbers move by round(|value x 0.15|), at least 1):

| Value of V2 | Down | Up |
|---|---|---|
| kernel bandwidth 16 | 13.6 | 18.4 |
| kernel relative weight 8 | 6.8 | 9.2 |
| kernel start bar 25 (window 27 candles) | 21 | 29 |
| kernel lag 2 (second estimate bandwidth 14) | 1 | 3 |
| ATR length 14 | 12 | 16 |
| first stop 1.5 x ATR | 1.275 | 1.725 |
| trigger 1.0 R | 0.85 | 1.15 |
| lock 0.5 R | 0.425 | 0.575 |

- List `DEV2N-USDJPY-H1`: 17 units, SHA-256 8c95e67b503fa5dcd3920c38fc653d9f9ff523a93cf6794df62854ee8200db4f
  (compressed copy `research/p3_exact/lists/units_DEV2N-USDJPY-H1.json.gz`). 16 new variants in N.
- One run, all bars of the exact period (1999 to 2025-11-30; nothing of the sealed period):
  `run_level --units <list> --sha256 8c95e67b503fa5dcd3920c38fc653d9f9ff523a93cf6794df62854ee8200db4f --period exact --addendum-id DEV2N-USDJPY-H1 --include-financing --stress-trades --n-sets 1 --luck-share 0.01 --workers 1`.

## The verdict (script `research/p3_exact_audit/dev2n_select.py`, once, on the run above)

- Check first: C0's trades (normal and stress, all bars) must equal DEV-2 V2's in P3-0278; any difference stops DEV-2N.
- P4 passes when each of the 16 neighbours, on the development window (fills 2019-12-01 to 2025-11-30, net R with
  financing, closed-trade daily equity at 0.5 % risk), has total net profit above 0 and profit factor at least 1.15
  (`sim/proof.parameter_neighbours`, expected 16).
- Described beside it, not a gate: every neighbour's T1 to T8, its numbers on the PLAN validation window (2022-12-01 to
  2025-11-30) and on 1999 to 2018; PLAN 6 P5 for V2 on the development window (circular block bootstrap of the weekday
  daily returns, 10-day blocks, 10,000 resamples, seed 20261210), labelled IN-SAMPLE because V2 was chosen there.

## What follows

- P4 passes: V2 stays the candidate; next a red-team review (PLAN 6 P6: look-ahead, leakage, selection bias, costs) and the
  Expert Advisor check; then the owner is asked for the one sealed run.
- P4 fails: V2 is reported as a narrow peak; it does not go to the sealed period; a next attempt is a new frozen text.

## Known limits (stated before the results)

- The neighbours are judged on the same years on which V2 was shaped; passing shows V2 is not a single lucky setting on these
  years, not that the edge is real. The sealed period and the demo decide.
