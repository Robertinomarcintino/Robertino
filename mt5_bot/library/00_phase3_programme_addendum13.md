# Phase 3 programme, addendum 13: §3av the owner's trailing stop measured apart from the entry (O-059)

Frozen before anything in it is built or run. Programme v1.33 and addenda 1-12 unchanged. Discovery data only (main
loader, rules v5), cost model cm-mt5-0.1, parts A / B and cells exactly as §3u. Survivor rule §3c unchanged.

## Why
Owner, O-059: his strategy CZ-3.4 "lost because the entries was not good but trailing in winning trades were working
thats huge difference. I want that logic for trailing"; "analyse data and find out what works and what not but not by
random combinatiions and without structurilized logic".

## The logic of this section
The result of a trade = what the entry gives + what the exit keeps of it - cost. §3u measured only the sum. Here each
part is measured alone: the same exits on three kinds of entry, and the same entries with five kinds of exit.

## What is known before the run (§3u, runs P3-0115..0123, as written, with adds)
Trades that end in stage 5 of his trail: 8-10% of trades, mean +4.3 to +4.7 R. Trades that end in stage 2 (break-even
spring): 30-35% of trades, mean -0.26 to -0.30 R. Stage 1 (first stop): about 45%, -1.04 R. His entries with a plain
2 R target instead of the trail: about the same total as his trail without adds. These definitions are written after
those results; the entries E1 are in-sample.

## Definitions
Timeframes: H1 and H4. Cells: the §3u cells of these timeframes (H1 3, H4 10).

Entry (3):
- E1 his CZ-3.4 entry signals exactly as in §3u (all grades), one position, no adds.
- E2 random entries: per instrument and part the same number of entries and the same long share as E1, on bars drawn
  at random (fixed seed, 20 draws; the mean over the draws is the result, the spread over the draws is reported).
- E3 plain breakout: a completed bar closes above the highest high of the 20 bars before it (long) / below the lowest
  low (short); no new entry while a position is open.
First stop for all three: the stop his code computes at that bar (his swing / zone stop with his buffer). If his code
gives no stop at a bar (E2, E3), 1.5 x ATR14 - the LEAD'S value.

Exit (5):
- T1 his 5-stage structural trailing stop exactly as written.
- T2 his trail with stage 2 (the break-even spring) switched off - the LEAD'S variant, to measure that stage alone.
- T3 plain target at 2 R, no trail (the §3u definition "ENTRY").
- T4 trailing stop: highest close since entry - 3.0 x ATR14 (mirror for shorts), never loosened - the LEAD'S value.
- T5 time exit after 20 completed bars - the LEAD'S value.
All with his first stop in force until the exit rule replaces it.

Counted definitions: 3 entries x 5 exits x 13 cells = 195.

## Part 1, description (not counted), E1 with T1
Per timeframe and part: share of trades and mean R by the stage in which the trade ended; largest favourable move of
each trade in R and the share of it that the trail kept; for trades that reached +1 R, +2 R, +3 R: what T1, T3 and T4
each returned on average.

## Reported
Per definition, parts A and B: n, mean R after costs and at zero cost, win rate, weekly t, mean winner, mean loser,
mean bars held. Two summary tables: exits compared on the same entries (rows E1-E3), and entries compared under the
same exit (columns T1-T5). The contribution of the trail = T1 minus T3 / T4 / T5 on the same entries, and T1 on E1 and
E3 minus T1 on random entries E2. Random-side benchmark only for a definition that passes part A. Negatives in full.
