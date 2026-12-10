# DEV-2B — does DEV-2 V2 add anything over random buy entries? (PLAN section 5 benchmark)

Written 2026-12-10 by the lead under the owner's delegation O-249, after the red-team review of DEV-2 V2. The benchmark
is PLAN section 5 as it stands ("random entries with the same direction mix, trade frequency, stop, exit and cost rules
(1,000 real-data resamples, seed logged). An idea counts only for what it adds over that benchmark."); the pass line
below is the lead's. Frozen before the benchmark is run on 2019 to 2025.

## Why

The red team (no code error found) pointed out that V2 is the best of many USDJPY buy rules on years in which USDJPY
rose, that most buy rules made money on those years, and that the section 5 benchmark was never run for V2 there
(P3-0278 ran 1 set and V2 was outside the luck sample). If random buy entries with V2's stop, stop move and holding
times earn about as much, V2 has no timing edge: it is a way of being long USDJPY, and the sealed run would mostly
measure whether USDJPY rose in that year.

## What is run (script `research/p3_exact_audit/dev2b_bench.py`)

- List `DEV2B-USDJPY-H1`: 1 unit, DEV-2 V2 (`S8034a3e66d49|USDJPY|H1`), SHA-256
  4733c63e6fdca48a3bfe3122471c99bab01ca44c68bd5bc2dea554fc106bb63a (compressed copy
  `research/p3_exact/lists/units_DEV2B-USDJPY-H1.json.gz`). No new variant: N unchanged.
- All bars before the sealed period, under the gate's open marker `DEV2B-USDJPY-H1`; the script spends nothing itself:
  the lead spends the marker with `gate.py spend-exact` and the script's run id right after the run.
- Check first: V2's trades equal its trades in P3-0278 (signal, entry, exit times, R after commission); else stop.
- The engine's frame-exact benchmark (`research/p3_exact/luck.benchmark_frame`, the same kernel as V2): 1,000 sets of random
  buy entries at the close of random candles whose entry hour passes the same spread test, per zone as many trades as V2
  had there; V2's first stop, trigger and lock; the crossing-under exit replaced by a holding time drawn from V2's own
  crossing-under trades; one position at a time; same spread and commission. Seed from the unit id (logged).
- Compared: mean R after commission (financing left out on both sides; the benchmark has none) and the weekly score, per
  zone (1 = up to 2018, 2 = 2019-01 to 2022-11, 3 = 2022-12 to 2025-11) and for zones 2 and 3 together.

## The verdict (once)

- Zones 2 and 3 together: p = (1 + sets whose mean R is at least V2's) / (1 + 1000).
- **p at most 0.05: V2 adds over random buy entries.** Then the owner is shown everything, including the red team's
  estimate that a sealed year passes T1 to T9 and P2 only rarely even for a rule that works, and asked whether to spend
  the one sealed run.
- **p above 0.05: V2 does not add over random buy entries.** It is reported as "no evidence of a timing edge"; it does
  not go to the sealed period; the work goes on with a new frozen text.
- Per zone, the excess over the sets and V2's weekly-score rank are described beside it.

## Known limits

- V2 was chosen on zones 2 and 3; a p at most 0.05 there is still in-sample for that choice.
- The benchmark keeps V2's exit frame, so it measures the entry timing only, not the stop design.
