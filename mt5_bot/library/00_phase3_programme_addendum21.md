# Phase 3 programme, addendum 21: §3bb cocoa, entry at the settlement spike, second version: held over night until before the next spike (O-213 to O-221)

Frozen before the run. Programme v1.33 (SHA-256 `38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca`) and addenda 1-20 unchanged. The pass rule of one
period is that of PLAN v1.5 section 11 (SHA-256 `748fd22952e72dc2598ea06675e11cc7ab47001b65b263bc046d2d097b173b64`), unchanged. One list, one run (run log D-138): the
1-minute cocoa bars from 2022-01-01 on are read by this run only, with the open marker of this addendum, and the marker is spent by it. Cost model cm-mt5-0.1, financing
for every night held. Unit: cocoa alone, 1-minute candles alone (the owner names both).

## Why
The owner corrected the lead's first reading of his technique (§3ba, addendum 20, held within the session). His words:
- O-213: "On 1m candles, as you see I enter the trade on 16:49 approx when there is a spike and i entered in direction of the colour of the candle."
- O-214: "possible with fixed stop loss around 2.2%".
- O-215, on how he decides the exit: "as on pictures provided, or trailing stop after break even or structural change."
- O-216: "cocoa was done on 1m candles not 4h or 1D or anything else".
- O-217, on the lead's reading "the trade stays open overnight and ends during the next day, before the next spike": "exactly."; on the size of the stop: "better to have
  some space for moves"; on what a structural change is: "BOS CHOCH?"; on what makes a candle the spike: "volume, candle standing out from others as on picture nd always
  simmilar time 16:49 approx."
- O-219, O-220, O-221: "run", "test", "I'm waiting for results".

## Stated before the run
1. Period 1 (2017-07-14 to 2021-12-31) has been studied six times before this section (§3ap, §3as, §3at, §3au, §3ba and their descriptions); everything on it is in-sample.
   Logged there (P3-0202, description): the colour of the busiest window candle was followed to the next session's close in 51.2% of 562 sessions (to 2019) and 48.9% of
   480 (2020 to 2021). No definition of the earlier sections passed.
2. The 1-minute cocoa bars from 2022-01-01 on have not been read by any logged run of this project. This run reads them once.
3. Fault of §3ba corrected here (run log I-061): §3ba took the busiest candle of the window as the spike, which is known only when the window has ended. Here the spike is
   the first window candle whose volume reaches the size named, known at its own close.
4. The owner's four pictures (11 to 20 November 2026, inside the sealed period) are read as his definition only (run log D-155, I-060). No size and no outcome from them
   is used for any value of the lead's; those sessions are left out of any later sealed judgement of this technique.
5. The owner was asked before the run whether the two recent periods should count on their own for this technique. He gave no yes (O-218). The plan is therefore not
   loosened: a definition passes only if it passes in periods 1, 2 and 3. The two recent periods are reported beside it as description.
6. Rehearsal on the bars before 2022 (counts only, no result seen): 1,113 sessions of at least 300 candles; G2 gives 1,019 trades (507 buys, 512 sells), G4 gives 719 (369 buys,
   350 sells); with swings of 5 candles nearly every trade ends at the structure exit (1,017 of 1,019 for G2). That is the lead's short reading of a structural change, next
   to the long one of 50 candles; both stay as defined. The second build gave the same 55,616 trades as the engine, field by field.
7. Inside the run every trade of all three periods is computed a second time by the independently written second build and compared; the bars from 2022 on cannot be read
   again for a later check.

## Definitions
The full text, item by item, is `research/p3_settle/readings_3bb.txt` (SHA-256 in the table below); it is part of this addendum. In short, with whose value each is:

| Part | Value | Whose |
|---|---|---|
| Market and candles | cocoa, 1-minute bid candles | owner's |
| Window | candles opening 18:44 to 18:54 server time (his 16:49 in winter); one hour later in a session whose first candle opens 12:30 to 13:29 | lead's |
| Spike candle P | the FIRST window candle whose tick volume is at least g times the median of the 60 candles before it; g = 2 (G2) and g = 4 (G4) | owner's "volume, standing out"; sizes lead's |
| Direction | colour of P: close above open buy, below sell, equal no trade | owner's |
| Entry | at the close of P (a buy pays the cost model's spread on top) | owner's rule O-201 applied by the lead |
| Stop | 2.2% of the entry price, in every definition; 1 R = that distance | owner's |
| Time exit | close of the last candle of the next session that opens before that session's window | owner's "ends during the next day, before the next spike"; the exact candle lead's |
| Exit, one per definition | E0 none; TG10 / TG15 / TG20 target at 1.0 / 1.5 / 2.0 times the stop; TR05 / TR10 trailing stop 0.5 / 1.0 times the stop behind the best price, taking over once it has reached the entry price; X5 / X50 a close beyond the last confirmed 1-minute swing (5 / 50 candles each side) against the trade | the three kinds owner's; every size lead's |
| Inside one candle | protective level before target; structure exit at the close | lead's |

## What is run

| | |
|---|---|
| Definitions counted toward N | **16** (2 spike sizes x 8 exits) |
| Mirrors (against the colour), reported, not counted | 16 |
| Rows in the list | 32 (the 16 counted and the 16 mirrors) |
| Addendum id of the marker | `S3BB-COCOA-M1` |
| List | `research/p3_settle/lists/defs_s3bb-cocoa-1.json`, SHA-256 `4473e106af32dc016048b71da146285867fec9144a0a5eada1ebe9c0260c142d` |
| Readings | `research/p3_settle/readings_3bb.txt`, SHA-256 `a23a0406aef13184f1ac92fb9d20a7d972cd312709cc0c30f75f8add685aff46` |
| Code | `research/p3_settle/bb_lib.py`, `run_bb.py`, second build `verify_independent_bb.py`, at commit `7ac770e201cf579ad7e882d272807a9e751d9c81` (the only later change is the constant `ADDENDUM_SHA256` in `bb_lib.py`, set to this file's SHA-256) |
| Data | the owner's 1-minute cocoa bars, 2017-07-14 to 2025-11-30; nothing from 2025-12-01 on is loaded |
| Periods by the date of P | 1 = to 2021-12-31; 2 = 2022-01-01 to 2022-11-30; 3 = 2022-12-01 to 2025-11-30 |
| Pass rule of one period | mean R after costs above 0, at least 60 trades, weekly t at least 2 |
| Periods that must pass | **1, 2 and 3** (the plan, unchanged) |
| Random comparison | 1,000 sets per definition: the same sessions and exits with the sides reordered at random inside each period; counted share of sets that pass, product over the periods that must pass, sum over the 16 definitions = number expected by luck |

## Reported, whatever the result
Per definition and period: trades, buys, sells, winners, mean R after costs and at zero cost, weekly t, exits by reason, holding time, nights held; the same per calendar
year; the mirrors; the number that passed beside the number expected by luck, for the plan's rule and, as description only, for periods 2 and 3 alone. Every stored trade
is checked again afterwards by the lead (entry candle, fill, levels, exit) before the result is told to the owner.

## What this is not
The values marked lead's are not the owner's: a result is reported as his rule with the lead's values for the spike size, the entry, the target, the trailing distance and
the swing length. A person at the screen reads volume and structure with judgement; the rules above are one mechanical reading. Bid candles with the cost model's spread:
the real spread inside the settlement minute can be wider (I-029, I-031). A positive recent period is a reason to go on to the owner's sealed data and the tester, not a
pass and not a candidate.
