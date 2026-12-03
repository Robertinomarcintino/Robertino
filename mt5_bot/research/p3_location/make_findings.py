# -*- coding: utf-8 -*-
"""findings.md of the location-map run (programme v1.22 s3q): every number is read from the run's tables (loc_*.csv) and carries the run footer.
The M-decisions (DECISIONS) were written before the full run."""
from __future__ import annotations

import gzip
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_location import features as F  # noqa: E402
from research.p3_location import lib as L  # noqa: E402

SINGLES = list(F.FEATURES)


def rd(tabs, name):
    return pd.read_csv(tabs / name, comment="#")


def footer_of(path):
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
    if isinstance(x, (float, np.floating)):
        return "%.*f" % (nd, x)
    return str(x)


def md(df, cols, nd=3, heads=None):
    heads = heads or cols
    out = ["| " + " | ".join(heads) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        out.append("| " + " | ".join(fmt(v, nd) for v in r) + " |")
    return "\n".join(out)


def feature_table(w, base, setname):
    """One row per class; per timeframe: trades, mean R zero cost, t zero cost, mean R net."""
    d = w[(w["base"] == base) & (w["set"] == setname)]
    rows = []
    for cls in dict.fromkeys(d["class"]):
        r = {"class": cls}
        for tf in ("H1", "H4", "D1"):
            x = d[(d["class"] == cls) & (d["tf"] == tf)]
            if len(x):
                x = x.iloc[0]
                r[tf] = "%s | %s | %s | %s" % (fmt(int(x.n_zero)), fmt(x.mean_r_zero), fmt(x.t_weekly_zero, 2), fmt(x.mean_r_net))
            else:
                r[tf] = "-"
        rows.append(r)
    return pd.DataFrame(rows)


def write(out_dir=HERE):
    out_dir = Path(out_dir)
    tabs = out_dir / "tables"
    foot = footer_of(tabs / "loc_class_stats.csv")
    rid = re.match(r"run (P3-\d+)", foot).group(1)
    w = rd(tabs, "loc_class_stats.csv")
    qual = rd(tabs, "loc_selection_qualifying.csv")
    looked = rd(tabs, "loc_selection_looked_at.csv")
    ctl = rd(tabs, "loc_control_forward_move.csv")
    rates = rd(tabs, "loc_s15_event_rates.csv")
    cells = rd(tabs, "loc_cells.csv")
    inst = rd(tabs, "loc_instruments.csv")
    Lx = ["# Location map (programme v1.22 s3q): part A only, descriptive, not counted", "", "Footer of the tables: " + foot, "",
          "Run %s. Part A only: every series is cut at its cell's A/B boundary before any feature, signal or statistic; part B is not computed anywhere in "
          "this run. Cells: %d (%s); instruments: %d. No registry row was written and N does not change. Cells in a column `n | mean R zero cost | t | mean R net` "
          "are, per timeframe: trades | mean R at zero cost | weekly-sum t at zero cost | mean R net of costs (pooled over the cells of the timeframe)." % (
              rid, len(cells), ", ".join("%s %d" % (tf, n) for tf, n in cells.groupby("tf").size().items()), len(inst)), "",
          "## Selection rule of s3q applied mechanically", ""]
    lk = looked.iloc[0]
    Lx += ["Classes and pairs looked at: %d single classes + %d pairs = %d per base, %d bases = **%d** (of which %d base x class combinations have trades). "
           "Qualifying rows: **%d**." % (lk.single_classes_per_base, lk.pairs_per_base, lk.classes_and_pairs_per_base, lk.bases, lk.classes_and_pairs_looked_at,
                                         lk.base_class_combinations_with_trades, lk.qualifying_rows), ""]
    if len(qual):
        cols = ["base", "set", "class", "timeframes_passing", "mean_t_passing", "cells_ge50", "cells_positive", "share_cells_positive"] + \
               ["%s_%s" % (k, tf) for tf in ("H1", "H4", "D1") for k in ("n", "mean_r", "t_weekly")]
        Lx += [md(qual, cols, 3), ""]
    else:
        Lx += ["Nothing qualifies: the qualifying table is empty (`tables/loc_selection_qualifying.csv`). Rule: zero-cost part-A mean R > 0 with weekly t >= 2 and "
               ">= 300 trades in at least two of the three timeframes, and a positive mean in >= 60% of the cells with >= 50 trades; top 5 per base by t.", ""]
    # ----- class frequencies and control
    Lx += ["## Control: every bar of the cell, no signal (part A)", "",
           "Mean signed move over the next 32 bars in units of A, by class. `long` = close[i+32] - close[i], `short` = the negative of it, each by the class of "
           "its own reading. Bars: class frequency. The bar-level t is optimistic (32-bar windows overlap); it is a size indicator only.", ""]
    for st in ("P", "T", "L", "CF", "CP", "H"):
        d = ctl[ctl["set"] == st]
        rows = []
        for cls in dict.fromkeys(d["class"]):
            r = {"class": cls}
            for tf in ("H1", "H4", "D1"):
                x = d[(d["class"] == cls) & (d["tf"] == tf)]
                if len(x):
                    x = x.iloc[0]
                    r[tf + " bars"] = int(x.bars_long)
                    r[tf + " long"] = "%s (%s)" % (fmt(x.mean_move_A_long), fmt(x.t_bar_long, 1))
                    r[tf + " short"] = "%s (%s)" % (fmt(x.mean_move_A_short), fmt(x.t_bar_short, 1))
            rows.append(r)
        t = pd.DataFrame(rows)
        Lx += ["### %s" % st, "", md(t, list(t.columns)), ""]
    big = ctl[(ctl["bars_long"] >= 1000) & (ctl["set"].isin(SINGLES))]
    for side in ("long", "short"):
        mx = big.reindex(big["t_bar_%s" % side].abs().sort_values(ascending=False).index).head(5)
        Lx += ["Largest single-class location effects without any signal (%s reading, |t| bar-level): " % side +
               "; ".join("%s %s %s %s %s A (t %s)" % (r.tf, r.set, r._3, "", fmt(getattr(r, "mean_move_A_%s" % side)), fmt(getattr(r, "t_bar_%s" % side), 1))
                         for r in mx.itertuples()), ""]
    # ----- per base tables
    Lx += ["## Signals on the map: per base, feature and class", ""]
    for base in L.BASES:
        Lx += ["### %s" % base, ""]
        for st in SINGLES:
            t = feature_table(w, base, st)
            if len(t):
                Lx += ["**%s**" % st, "", md(t, list(t.columns), heads=["class", "H1: n / mean0 / t0 / net", "H4: n / mean0 / t0 / net", "D1: n / mean0 / t0 / net"]), ""]
    Lx += ["Pairs P x T, P x L, T x L for every base: `tables/loc_class_stats.csv` (columns `n_zero`, `mean_r_zero`, `t_weekly_zero`, `mean_r_net`, `share_cells_positive_zero`).", ""]
    # ----- S15 event rates
    Lx += ["## S15: the s3p descriptive rates by class (X candles, part A, all timeframes pooled)", "",
           "Extreme holds 3 bars / holds 32 bars / mean (EMA20 at X) reached before the extreme breaks, per class of the candle's own side. Comparison bars "
           "(same stretch and 20-bar extreme, not an exhaustion candle) in `tables/loc_s15_event_rates.csv`.", ""]
    for st in SINGLES:
        d = rates[(rates["candles"] == "X") & (rates["tf"] == "ALL") & (rates["set"] == st)]
        c = rates[(rates["candles"] == "comparison") & (rates["tf"] == "ALL") & (rates["set"] == st)].set_index("class")
        d = d.assign(cmp3=d["class"].map(c["holds_3"]), cmp32=d["class"].map(c["holds_32"]), cmpm=d["class"].map(c["mean_first"]))
        Lx += ["**%s**" % st, "", md(d, ["class", "events", "holds_3", "holds_32", "mean_first", "cmp3", "cmp32", "cmpm"], 3,
                                      ["class", "X events", "holds 3", "holds 32", "mean first", "comparison holds 3", "comparison holds 32", "comparison mean first"]), ""]
    Lx += ["## Decisions (numbered; the programme text is not changed)", "", DECISIONS, ""]
    p = out_dir / "findings.md"
    p.write_text("\n".join(Lx) + "\n", encoding="utf-8")
    return p


DECISIONS = """M-1. Part A only, enforced twice. The cell boundary is the stage-2 calendar rule (fixed date, 2013-01-01 long track / 2020-01-01 recent track, unless the share of
bars before it is outside 40-80%, then the 60% quantile month) and is computed in phase 0 from bar TIMES only. Each instrument is then cut at the boundary right after
loading (bars with time >= boundary are dropped from the signal series, the D1 series, the weekly series), and ``assert_part_a`` checks the bars, the trades, the events
and every file read back for the tables. Consequence: a trade entered in part A whose exit would come after the boundary is not completed ('incomplete at data end') and is
not in the tables; the part-A trade sets are therefore slightly smaller than the ones of s3n and s3p. Descriptive events need 32 bars after the candle inside part A.
M-2. HTF bars used by a signal bar = bars COMPLETED before its open: D1 bar end = start + 1 day, W1 bar end = start + 7 days, completed if end <= open time of the signal bar
(an H1 bar at 00:00 server time sees the D1 bar of the day before; the bar of its own day never). For H1 and H4 the D1 bars come from the instrument's own D1 file (loader,
D-046, discovery cut) cut at the boundary; for D1 signals W1 = the D1 bars of the cell resampled to server weeks (Monday 00:00 .. Sunday, week = (day + 3) // 7 as the
project's week index): open = first existing D1 open, high / low = extremes, close = last existing D1 close; a holiday week has fewer bars, nothing is filled in.
M-3. Every HTF feature (P, T, L, H) is not available (class -1, excluded from its tables) until 60 HTF bars are completed; T also needs two known swing highs and two known
swing lows. A signal with an unavailable feature is left out of that feature's tables only (it stays in the others).
M-4. P: p = (signal close - low60) / (high60 - low60) with the 60 last COMPLETED HTF bars; closes outside the range go to P1 (below) or P5 (above); edges as written (0.2 is
P2, 0.8 is P5). The short reading is the mirror: p' = 1 - p, so a short in the top of the range is P1.
M-5. T: HTF swings are 5-bar (2 each side), ties count as in s3c, known 2 HTF bars after the centre; UP = last known swing high higher than the one before AND last swing low
higher than the one before (strict), DOWN = both lower, RANGE = anything else. WITH / AGAINST relative to the signal side (a short is WITH in DOWN).
M-6. L: the five support levels are those known at the signal bar (previous HTF bar's low, the low before it, the last two known HTF swing lows, low of the 60-bar range) and
are applied to the four bars i-3..i. SWEEP: the lowest low of the four bars is below at least one level and the signal close is above THAT level. TOUCH: not SWEEP and the
lowest low of the four bars is at or above a level and at most 0.5 A above it. A bar that went below a level and closed below it (no sweep) is NONE for that level. A = ATR(20)
of the signal timeframe (the engine's A) at the signal bar.
M-7. C: fall = (highest high of the last 20 signal bars incl. the signal bar - lowest low of the last 4 incl. it) / A; C1 < 3, C2 3 <= x < 6, C3 >= 6. Pushes: signal-timeframe
swing lows of s3c (7-bar, known 3 bars later); the count is the run of strictly lower consecutive known swing lows ending at the latest known one (a single swing low, or a latest
one that is not lower than the one before, is U1); no known swing low: not available.
M-8. H: opposing levels (previous HTF bar's high, the last two known HTF swing highs, high of the 60-bar range) count only if strictly above the signal close; room = nearest
distance / A; H1 < 2, H2 2 <= x < 5, H3 >= 5 or none.
M-9. Bases: S15 (D2, V0, no filter) x entries N0, N2, N3 x exits E1, TM = 6 definitions, plus S14 ungraded, S4, S11 (exit E1, all signals, no filter) = 9 'bases'; each of the 9 is
a base in every table and in the selection rule. For S15 the map bar is the candle X for every entry. Trades are those of the logged s3p kernel (S15) and the s3c kernel (S14, S4,
S11), costs cm-mt5-0.1; zero cost = spread and commission 0 (its own trade set, a second pass of the same signals).
M-10. A trade is placed on the map with the class of its own side at the map bar (a short uses the mirror reading). Features are computed for every bar and both readings; the
trade table keeps the six classes; pairs are formed from them (P x T 15, P x L 15, T x L 9 = 39 pairs; 20 single classes; 59 per base).
M-11. Statistics: weekly-sum t as stage 1 (week of the entry bar, >= 10 weeks) pooled over all cells of a timeframe; win rate, mean R zero cost and net; 'share of cells' = share of
the cells with >= 50 trades in the class whose mean R (zero cost) is positive, over all cells of all three timeframes together for the selection rule (per timeframe in the tables is
available in the cell table).
M-12. Selection rule as written, mechanically: zero-cost part A, per base and class / pair: mean R > 0, weekly t >= 2 and n >= 300 in at least two of the three timeframes, and >= 60% of
the cells (>= 50 trades) positive; the 'highest t' ranking uses the mean of the weekly t over the timeframes in which the class passes; at most five per base.
M-13. Control: every bar of the cell in part A that has 32 bars of part A after it, by class of the bar (long reading and, separately, short reading); move = (close[i+32] -
close[i]) / A[i], the short reading takes the negative; pooled by timeframe; no one-position rule, no costs.
M-14. S15 descriptive rates are those of s3p (extreme holds 3 / 32 bars, mean reached before the extreme breaks) for the D2 / V0 candles X and for the comparison bars, class read at
the candle bar, own side; not counted. M15 is not part of s3q (timeframes H1, H4, D1)."""

if __name__ == "__main__":
    print(write(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
