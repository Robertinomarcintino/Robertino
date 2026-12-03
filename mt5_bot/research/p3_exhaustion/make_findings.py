# -*- coding: utf-8 -*-
"""findings.md of the S15 run (programme v1.21 s3p): every number is read from the run's tables (x15_*.csv) and carries the run footer. The X-decisions
(DECISIONS below) were written before the full run."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))


def rd(tabs, name):
    return pd.read_csv(tabs / name, comment="#")


def footer_of(path):
    import gzip
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return f.readline().lstrip("# ").strip()


def fmt(x, nd=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    if isinstance(x, (bool, np.bool_)):
        return "yes" if x else "no"
    if isinstance(x, (int, np.integer)):
        return "{:,}".format(int(x))
    if isinstance(x, float):
        return "%.*f" % (nd, x)
    return str(x)


def md(df, cols, nd=3, heads=None):
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        out.append("| " + " | ".join(fmt(v, nd) for v in r) + " |")
    return "\n".join(out)


SPLIT_COLS = ["value", "n_definitions", "trades_A", "win_rate_A", "avg_win_R_A", "avg_loss_R_A", "mean_r_net_A", "mean_r_zero_cost_A",
              "trades_B", "win_rate_B", "avg_win_R_B", "avg_loss_R_B", "mean_r_net_B", "mean_r_zero_cost_B", "partA_passers", "survivors"]
SPLIT_HEADS = ["", "defs x cells", "trades A", "win A", "avg win A (R)", "avg loss A (R)", "mean R A net", "mean R A zero cost",
               "trades B", "win B", "avg win B (R)", "avg loss B (R)", "mean R B net", "mean R B zero cost", "passed A", "survivors"]
LABEL = {"entry": "Entry variant (N0 next open, N1 buy stop, N2 confirmation close + next open, N3 limit after confirmation)",
         "stretch": "Stretch D2 (>= 2 A) against D3 (>= 3 A; D3 is a subset of D2)", "volume": "Volume V0 (none) against V1 (tick volume >= 2 x 20-bar mean)",
         "trend": "Filter none against higher-timeframe trend", "exit": "Exit (TM mean target, E1, E2, E3)", "timeframe": "All"}


def write(out_dir=HERE):
    out_dir = Path(out_dir)
    tabs = out_dir / "tables"
    foot = footer_of(tabs / "x15_counts.csv")
    rid = re.match(r"run (P3-\d+)", foot).group(1)
    cnt = rd(tabs, "x15_counts.csv")
    cells = rd(tabs, "x15_cells.csv")
    pb = rd(tabs, "x15_partA_passers_benchmark.csv")
    sv = rd(tabs, "x15_survivors.csv")
    desc = rd(tabs, "x15_descriptive.csv")
    L = ["# Confirmed exhaustion S15 (programme v1.21 s3p)", "", "Footer of the tables: " + foot, "",
         "Run %s. Cells: %d (%s). Each cell tests 128 definitions (stretch D2/D3 x volume V0/V1 x entry N0-N3 x filter none/trend x exit TM/E1/E2/E3), all "
         "counted (N of this run: see Counts). Pooled values are trade-weighted over the definitions x cells in the scope; definitions overlap on the "
         "same candles (other exits, filters and stretch levels), so pooled rows are descriptive and never used to choose anything. `zero cost` = the "
         "same signals and rules with spread and commission 0 (a pass inside the run, not counted). Win rate, average win and average loss are in R net "
         "of costs." % (rid, len(cells), ", ".join("%s %d" % (tf, n) for tf, n in cells.groupby("tf").size().items())), "",
         "## Counts and chance", "",
         md(cnt[cnt["scope"].isin(["all"] + [s for s in cnt["scope"] if s.startswith("tf=") and " " not in s])],
            ["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"], 2), ""]
    for key in ("entry", "stretch", "volume", "trend", "exit"):
        s = rd(tabs, "x15_split_%s.csv" % key)
        L += ["## %s" % LABEL[key], "", "All timeframes pooled:", "", md(s[s["tf"] == "ALL"], SPLIT_COLS, 3, SPLIT_HEADS), "", "Per timeframe:", ""]
        for tf in [t for t in ("H1", "H4", "D1", "M15") if t in set(s["tf"])]:
            L += ["**%s**" % tf, "", md(s[s["tf"] == tf], SPLIT_COLS, 3, SPLIT_HEADS), ""]
    s = rd(tabs, "x15_split_timeframe.csv")
    L += ["## Per timeframe (all definitions pooled)", "", md(s.assign(value=s["tf"]), SPLIT_COLS, 3, SPLIT_HEADS), ""]
    # ---------------- descriptive
    L += ["## Descriptive: X candles against comparison bars (not counted, no trades)", "",
          "X candle = D2 stretch, range >= 1.5 A, lowest low of 20 bars, close in the upper half (V0, both sides). Comparison bar = same D2 stretch and 20-bar "
          "extreme but NOT an exhaustion candle (range < 1.5 A or close in the lower half). All events with 32 bars of data after them, no one-position "
          "rule. hold3 / hold32 = no bar within 3 / 32 bars trades beyond the extreme of the candle; mean = the high (low for shorts) reaches the EMA20 of the "
          "candle within 32 bars before the extreme is broken; N2 = a confirming close within 3 bars (as N2).", ""]
    dd = desc[(desc["cell"] == "ALL")]
    cols = ["tf", "part", "candles", "n", "share_hold3", "share_hold32", "share_mean_before_break", "share_n2"]
    heads = ["tf", "part", "candles", "events", "extreme holds 3 bars", "extreme holds 32 bars", "mean reached before break", "with N2 confirmation"]
    L += [md(dd.sort_values(["tf", "part", "candles"]), cols, 3, heads), "",
          "By cell: `tables/x15_descriptive.csv` (every cell and part).", ""]
    # ---------------- passers, survivors
    L += ["## Part-A passers and survivors", "",
          "Part-A passers: %d; survivors: %d. Chance expectation for N = %d: %.2f passers, %.3f survivors (see Counts)." % (
              len(pb), len(sv), int(cnt.loc[cnt["scope"] == "all", "tested"].iloc[0]),
              float(cnt.loc[cnt["scope"] == "all", "expected_passed_A_by_chance"].iloc[0]),
              float(cnt.loc[cnt["scope"] == "all", "expected_survivors_by_chance"].iloc[0])), ""]
    if len(pb):
        cols = ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_A_zero", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
                "mean_r_B_zero", "pass_B", "survivor"]
        bc = [x for x in ("pct_mean_A", "pct_t_A", "rand_mean_p95_A", "pct_mean_B", "pct_t_B") if x in pb.columns]
        L += [md(pb, cols + bc, 3), "",
              "Benchmark columns: percentile of the observed part-A mean R and weekly t among the 500 random-entry sets with the definition's own stop "
              "distances and exit (B likewise); `rand_mean_p95_A` = 95th percentile of the random sets' part-A mean R.", ""]
    else:
        L += ["No definition passed part A (negative result, in full: all definitions are in `tables/x15_definitions.csv.gz`).", ""]
    if len(sv):
        yr = rd(tabs, "x15_survivors_by_year.csv")
        ins = rd(tabs, "x15_survivors_by_instrument.csv")
        L += ["### Survivors: sums of R per year and per instrument", ""]
        for v in sv["variant_id"]:
            y = yr[yr["variant_id"] == v]
            i_ = ins[ins["variant_id"] == v].sort_values("sum_r", ascending=False)
            L += ["**%s**" % v, "", "Per year (trades / sum R): " + "; ".join("%d: %d / %.1f" % (r.year, r.trades, r.sum_r) for r in y.itertuples()), "",
                  "Per instrument (trades / sum R), best first: " + "; ".join("%s: %d / %.1f" % (r.instrument, r.trades, r.sum_r) for r in i_.itertuples()), ""]
    L += ["## Decisions (numbered; the programme text is not changed)", "", DECISIONS, ""]
    p = out_dir / "findings.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return p


DECISIONS = """X-1. Fill before cancel inside the bar that first trades below the low of X. N1: the programme says "cancelled by an EARLIER bar trading below the low of X", so the
order is still alive in that bar and fills if the bar reaches the order price (the stop of the position, low of X - 0.25 A, then counts in the same bar). N3: a limit at
the high of X is crossed before price can reach the low of X (or the bar opens through it), so the limit fills first in that bar and the stop then counts; the order is gone
for every later bar. Encoded as expire_bars = min(3, offset of the first breaking bar) for N1 and min(6, break offset - N2 bar offset) for N3.
X-2. Bars counted from X: the candle X itself is bar 0; N1 is valid on X+1..X+3; the N2 window is X+1..X+3 (a close above high of X + 0.1 A, strictly above); the first such
bar is used; "no bar since X (included) below the low of X" = no bar X+1..k, including the confirming bar k, trades below the low of X (equal is not below); X itself cannot
break its own low. N2 enters at the open of bar k+1 (market). N3 is placed at the close of the N2 bar k and is valid on k+1..k+6 (not on bar k).
X-3. Entry reference of the 4 A skip: close of the signal bar for market entries (X for N0, k for N2), the order price for N1 (high of X + 0.1 A) and N3 (high of X); decided
when the signal exists (for N1 and N3 before any fill). The stop distance used for R, the floor 0.5 A and the cost per R is the usual one from the actual fill.
X-4. A = ATR(20) at bar X for every row (also for N2 and N3, whose signal bar is later); mean = EMA20 of the close (pandas ewm span 20, adjust false, min 20 values).
Stretch uses the low of X; D3 and V1 are narrower subsets of the same X set, so D2/V0 contain every candle; V1 uses the mean of the tick volume of the 20 bars before X
(missing or zero mean: false).
X-5. TM target = EMA20 of the last closed bar before the entry bar, i.e. ema[fill bar - 1] (for a pending order the fill bar), fixed at that price; at most 32 bars from
the entry bar; skipped when the target is less than 0.5 R beyond the entry reference, R = max(|reference - stop|, 0.5 A) (long: target - reference). A filled order whose
target is skipped opens no position and frees the fill bar. A target that the entry bar's own high reaches counts in a market-entry bar (stop first) but not in the fill bar
of a stop or limit order, as the programme requires.
X-6. One position or pending order per instrument and definition: a signal that arrives while the previous position or pending order is alive at the close of its signal bar
is dropped (status blocked), also when the previous order is a not-yet-filled N1 or N3; an order that expires or is cancelled frees the bar it ends in. Each definition is
its own simulation, so N0..N3, exits, stretch, volume and filter do not block each other.
X-7. Filter trend: the stage-3 higher-timeframe trend flag (M15: H1 trend of s3k) read at the signal bar (X for N0 and N1, the N2 bar for N2 and N3), long needs the up flag,
short the down flag.
X-8. Short side = exact mirror: the long code runs on (-open, -low, -high, -close), EMA negated, trend flags swapped, prices negated back (tested against hand-made short
prices and as trade-level mirror of the long scenes).
X-9. Fills: market buy at the next open + spread; stop entry max(order price, open + spread) (short: min(order price, open), bid bars); limit as stage 3c; costs, D-034
unit loading, D-035 spread test, D-046 and the M15 history start rule as in the context run (asserted for every unit).
X-10. Descriptive part: the mean is the EMA20 at X (fixed); "mean reached before the extreme breaks" = some bar X+1..X+32 with high >= mean (short: low <= mean) strictly before
the first bar that trades below the low of X (short: above the high of X); a bar that reaches the mean and breaks the extreme in the same bar does not count. hold3 / hold32:
no bar X+1..X+3 / X+1..X+32 trades below the low of X. Events without 32 following bars are left out. Comparison bars are D2-stretched 20-bar-low bars that are not X;
both groups and sides are pooled; parts A / B by the cell boundary of the event's bar time.
X-11. Random benchmark: the stage-3 routine for the part-A passers, with market entries at random eligible bars, each definition's own realised stop distances and, for TM,
its realised target distances as a natural target (32 bars); pending-order entries (N1, N3) are therefore compared with random market entries of the same risk geometry.
X-12. Registry: one row per definition x cell in reports/registry_stage3p.csv.gz (variant id S15-<stretch>-<volume>-<entry>-<filter>-<exit>-<tf>-<track>-<group>:<cell>, family
s3p_exhaustion), all counted; the summary row in reports/registry.csv is EXHAUSTION-S3P:<run>, its n_trades is the number of definitions x cells counted (N). The pooled
split tables use trade-weighted means over overlapping definitions and are not tests."""

if __name__ == "__main__":
    print(write(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
