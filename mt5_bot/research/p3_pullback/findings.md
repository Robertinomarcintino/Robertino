# §3ai and §3aj (addendum 3): pullback depth in a daily trend; trend-template breakout

Written by the lead from the Context module's report (the module cannot write `.md` files).
Runs P3-0138 (§3ai) and P3-0139 (§3aj); data `8c1cdac9326c644a`; discovery data only; cost
model cm-mt5-0.1; programme v1.33, addendum 3 `bfa1481d…` and loader rules v5 asserted.
§3ak was not run: the M15 data hold no US share (`reports/inventory_m15.csv`), issue I-028.

## Decisions fixed by the module before the first real run

- PB-1 The daily gate reads the last daily bar that closed before the signal bar opened. In
  §3aj the gate is evaluated at the signal bar's close on its own daily bars.
- PB-2 GM: 250-bar low and high = lowest daily low and highest daily high of the last 250
  daily bars including the current one; "at least / no more than" inclusive (close ≥ 1.25 ×
  low, ≥ 0.75 × high, RSI ≥ 50); simple means of closes, full windows needed. Shorts: close ≤
  0.75 × high, ≤ 1.25 × low, RSI ≤ 50, the other conditions reversed. GA: ADX(14) > 30 and
  +DI > −DI (shorts −DI > +DI), Wilder.
- PB-3 Pivots: 3 bars each side, ties counted (the §3ae code), known 3 bars later.
- PB-4 Leg: the latest confirmed swing low before the pivot bar of H; H − L ≥ 2 A with A at
  the confirmation of H; no high above H from L to the confirmation. A bar is a candidate
  only while no close below L and no high above H has occurred since the confirmation and
  within 47 bars of it. Legs may overlap.
- PB-5 Zones half-open on the retracement: Z1 [0.382, 0.5), Z2 [0.5, 0.618), Z3 [0.618, 0.79).
  Past 0.79 the leg gives no more signals. Lowest low since H = bars after the H pivot bar
  through the signal bar.
- PB-6 Signal bar: opens 07:00–17:59 UTC, close above open, body larger than both tails
  together. First such bar per leg and definition; gate and volume belong to the definition.
- PB-7 Stop = lowest low since H − 0.25 A (A at the signal bar). TH = H (no trade when the
  target is at or below the fill). T2 = 2 R of the actual stop distance. Time exit at the
  close of the 48th bar, the entry bar counted as 1. Shorts mirrored.
- PB-8 V1: §3ai tick volume ≥ 1.5 × the mean of the 20 bars before; §3aj strictly above.
- PB-9 §3aj: stop 2 × ATR(14) of the signal bar from the actual fill; target 3 R; exit at
  the open after a close below SMA50 (the entry bar's close counts); no maximum holding
  time; a trade open at the end of the data is not counted.
- PB-10 Trades belong to part A or B by entry time. Cost per trade in R = (spread of the
  entry bar + commission) ÷ stop distance. Financing not computed.
- PB-11 The commodity+metal cell uses the "recent" boundary (as §3z).
- PB-12 §3aj cells: every D1 harness cell of share_us, etf_us and index (5 cells; there is
  no recent index cell).
- PB-13 §3ak skipped (no M15 share data).

## Results

Counts, pooled means and per-definition rows: `tables/ai/` and `tables/aj/`
(`r_counts.csv`, `r_by_axis.csv`, `r_definitions.csv.gz`). Summary in `run_log.md`,
entry of P3-0138 and P3-0139.

## Not verified

Look-ahead tests run on synthetic series; no independent check of signals on real bars. The
random benchmark ran only in smoke runs (nothing passed part A). Financing is not computed;
§3aj trades are open at the daily rollover in 92–100% of cases.
