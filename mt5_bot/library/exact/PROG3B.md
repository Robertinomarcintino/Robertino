# PROG-3B — the PROG-3 lists with the exit fault corrected (D-193)

Written 2026-12-10 by the lead, AFTER the PROG-3 runs P3-0284 (cocoa), P3-0285 (gold) and P3-0286 (USDJPY) had been read.
Every value is the lead's (O-250 delegation). Everything in `library/exact/PROG3.md` (SHA-256
13af112f5fcb2d219a657183890d7e82b81585ecb7028f09eb6ed2f1f74dde39) holds unchanged: the candidates, the choice on zone 1,
the lines E1, E2, P1, P2, P4, P5, the DEV-3 replacement rule, the known limits. Only the lists change, as follows.

## The fault (found by the lead while reading P3-0286)

PROG3.md says every nw_rqk candidate is "closed at the close of the opposite crossing candle", and that the daily state
(or the gold time window) decides only which ENTRIES are taken. The engine takes the opposite-signal exit from the entry
events of the rule; in the PROG-3 lists the gate stood on the entry events, so it also removed the exits: a buy opened in an
up-state was not closed by a crossing under while the state stayed up (held until its stop), and G6's buys were not closed by
a crossing under inside the 01:00 .. 21:00 window. Units without a gate (C0, G1, K1, K2, K4 and their neighbours) were run
as written. The lead saw it because the filtered USDJPY candidates had far fewer trades and far larger, noisier results than
V2's own trades split by the same filter.

## The correction

Every gated nw_rqk unit gets the RAW crossings as own exits at the close (a buy closes at the close of every crossing under,
a sell at the close of every crossing over), next to the gated opposite-signal exit and, for G6, the 22:00 close. Units with no
gate keep their unit ids and are run again unchanged. New check inside the run (`prog3.py` twin check, test in
`research/tests/test_prog3.py`): every trade of F1 .. F6 must also be a trade of C0, and every trade of G2 a trade of G1 (same
signal candle, entry, exit and R); otherwise the run stops.

## Lists (made by `prog3_lists.py --track ...`; compressed copies in `research/p3_exact/lists/`)

- DEV3B-USDJPY-H1: 115 units (114 new unit ids, C0 = V2 the same), SHA-256 84ca83c5a799d2389af0483f9f92f86396db6d445b2cbd42949c472924b7688d
- GOLD1B-XAUUSD: 112 units (95 new, G1 and its 16 neighbours the same), SHA-256 294671c737235efa723f364a529c09bfe27056a2b194deee82e9e72ec8787d73
- COCOA1B-D1: 62 units (19 new: K3 and its neighbours; K1, K2, K4 and theirs the same), SHA-256 5e1b72bd5fdc5e14e1e7393323df768c3ccfa4001ec5935d52e1ad80c61658ee
- New unit ids counted in N: 228.

## What was already seen (stated so that nobody reads this run as blind)

Zone-1 and zones 2+3 numbers of every PROG-3 unit, including the faulty gated ones. For the units that do not change, the
zone-1 choice reasons are already known (no ungated gold or cocoa candidate had a zone-1 mean above 0). The corrected gated
units have not been run on any candle.
