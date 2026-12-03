# -*- coding: utf-8 -*-
"""findings.md of the context run (programme v1.18 s3n): every number is read from the run's tables (ctx_*.csv) and carries the run footer."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_context import lib  # noqa: E402

BASE_NAMES = lib.NAMES
KNAME = {"K1": "higher-timeframe trend with the trade", "K2": "tick volume >= 1.5 x 20-bar mean", "K3": "liquidity taken first (S4 sweep in previous 10 bars)",
         "K4": "signal bar opens 07:00-17:59 UTC", "K5": "room >= 2 R to the nearest opposing level", "K6": "A >= its 100-bar median"}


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


GRADE_COLS = ["subset", "n_A", "win_A", "mean_r_A", "mean_r_A_zero_cost", "n_B", "win_B", "mean_r_B", "mean_r_B_zero_cost"]
GRADE_HEADS = ["grade", "trades A", "win A", "mean R A net", "mean R A zero cost", "trades B", "win B", "mean R B net", "mean R B zero cost"]


def monotone(v):
    v = [x for x in v if np.isfinite(x)]
    return len(v) == 4 and all(v[i] <= v[i + 1] for i in range(3))


def write(out_dir=HERE, run_id=None):
    out_dir = Path(out_dir)
    tabs = out_dir / "tables"
    foot = footer_of(tabs / "ctx_by_grade.csv")
    g = rd(tabs, "ctx_by_grade.csv")
    c = rd(tabs, "ctx_by_condition.csv")
    cnt = rd(tabs, "ctx_counts.csv")
    freq = rd(tabs, "ctx_grade_frequency.csv")
    pb = rd(tabs, "ctx_partA_passers_benchmark.csv")
    sv = rd(tabs, "ctx_survivors.csv")
    wide = pd.read_csv(tabs / "ctx_definitions.csv.gz", comment="#")
    cells = rd(tabs, "ctx_cells.csv")
    import re
    rid = re.match(r"run (P3-\d+)", foot).group(1)
    L = ["# Context setups and grades (programme v1.18 s3n, owner instruction O-022)", "",
         "Footer of the tables: " + foot, "",
         "Run %s. Cells: %d (%s). Counted definitions x cells (N of this run): see Counts. Reported but not counted: every base ungraded and every base "
         "with each single condition true / false (same signals filtered differently, same pass). Pooled values are trade-weighted over the cells "
         "in the scope (and, for exit ALL, over E1, E2, E3, which overlap on the same signals); `zero cost` = the same signals and rules with "
         "spread and commission set to 0 (a pass inside the run, not counted)." % (
             rid, len(cells), ", ".join("%s %d" % (tf, n) for tf, n in cells.groupby("tf").size().items())), "",
         "## Counts and chance", "", md(cnt[cnt["scope"].isin(["all"] + [s for s in cnt["scope"] if s.startswith("tf=") and " " not in s] +
                                                           [s for s in cnt["scope"] if s.startswith("setup=")])],
                                        ["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance",
                                         "defs_with_no_trade"], 2), ""]
    # ---------------- grade tables
    L += ["## Does more context mean a better trade? Grades C (g <= 2), B (g = 3), A (g = 4), A+ (g >= 5)", "",
          "Pooled over all cells, timeframes and the three exits (the per-timeframe and per-exit tables are in `tables/ctx_by_grade.csv`). "
          "`ungraded` = every signal of the base, same one-position rule (descriptive; counted only for S14).", ""]
    summ = []
    for b in lib.BASES:
        d = g[(g["base"] == b) & (g["tf"] == "ALL") & (g["exit"] == "ALL")].copy()
        d["subset"] = d["subset"].replace({"ALL": "ungraded"})
        L += ["### %s %s" % (b, BASE_NAMES[b]), "", md(d, GRADE_COLS, 3, GRADE_HEADS), ""]
        dd = d.set_index("subset")
        summ.append({"base": b,
                     "A: mean R net rises C<=B<=A<=A+": monotone([dd.loc[x, "mean_r_A"] if x in dd.index else np.nan for x in lib.GRADES]),
                     "B: mean R net rises C<=B<=A<=A+": monotone([dd.loc[x, "mean_r_B"] if x in dd.index else np.nan for x in lib.GRADES]),
                     "A+ better than C in A": bool(dd.loc["A+", "mean_r_A"] > dd.loc["C", "mean_r_A"]) if "A+" in dd.index else False,
                     "A+ better than C in B": bool(dd.loc["A+", "mean_r_B"] > dd.loc["C", "mean_r_B"]) if "A+" in dd.index else False,
                     "A+ trades A": int(dd.loc["A+", "n_A"]) if "A+" in dd.index else 0, "A+ trades B": int(dd.loc["A+", "n_B"]) if "A+" in dd.index else 0})
    L += ["### Summary: is the sequence ordered?", "", md(pd.DataFrame(summ), list(summ[0].keys())), ""]
    L += ["### Per timeframe (all exits pooled)", ""]
    for b in lib.BASES:
        for tf in [t for t in ("H1", "H4", "D1", "M15") if t in set(g["tf"])]:
            d = g[(g["base"] == b) & (g["tf"] == tf) & (g["exit"] == "ALL")].copy()
            if not len(d):
                continue
            d["subset"] = d["subset"].replace({"ALL": "ungraded"})
            L += ["**%s %s**" % (b, tf), "", md(d, GRADE_COLS, 3, GRADE_HEADS), ""]
    # ---------------- single conditions
    L += ["## Single conditions, true against false", "",
          "One row per base, timeframe and condition (all exits pooled). T = condition true, F = false; mean R net, and at zero cost in brackets. "
          "Subsets are filters of the base's signals before the one-position rule.", ""]
    for b in lib.BASES:
        rows = []
        for tf in [t for t in ("ALL", "H1", "H4", "D1", "M15") if t in set(c["tf"])]:
            for k in lib.X.KS:
                t_ = c[(c["base"] == b) & (c["tf"] == tf) & (c["exit"] == "ALL") & (c["subset"] == k + "T")]
                f_ = c[(c["base"] == b) & (c["tf"] == tf) & (c["exit"] == "ALL") & (c["subset"] == k + "F")]
                if not len(t_) or not len(f_):
                    continue
                t_, f_ = t_.iloc[0], f_.iloc[0]
                rows.append({"tf": tf, "cond": k, "nA_T": int(t_.n_A), "nA_F": int(f_.n_A),
                             "A_T": "%s (%s)" % (fmt(t_.mean_r_A), fmt(t_.mean_r_A_zero_cost)), "A_F": "%s (%s)" % (fmt(f_.mean_r_A), fmt(f_.mean_r_A_zero_cost)),
                             "nB_T": int(t_.n_B), "nB_F": int(f_.n_B),
                             "B_T": "%s (%s)" % (fmt(t_.mean_r_B), fmt(t_.mean_r_B_zero_cost)), "B_F": "%s (%s)" % (fmt(f_.mean_r_B), fmt(f_.mean_r_B_zero_cost))})
        L += ["### %s %s" % (b, BASE_NAMES[b]), "", md(pd.DataFrame(rows), ["tf", "cond", "nA_T", "nA_F", "A_T", "A_F", "nB_T", "nB_F", "B_T", "B_F"],
                                                      heads=["tf", "cond", "trades A (T)", "trades A (F)", "mean R A, T", "mean R A, F", "trades B (T)",
                                                             "trades B (F)", "mean R B, T", "mean R B, F"]), ""]
    L += ["Conditions: " + "; ".join("%s = %s" % (k, v) for k, v in KNAME.items()) + ".", ""]
    # ---------------- S14 ungraded
    s14 = wide[(wide["setup"] == "S14") & (wide["filter"] == "ALL")].copy()
    s14["pos_AB"] = (s14["mean_r_A"] > 0) & (s14["mean_r_B"] > 0)
    rows = []
    for tf in ["ALL"] + sorted(s14["tf"].unique()):
        for ex in ["ALL"] + list(lib.EXITS):
            d = s14 if tf == "ALL" else s14[s14["tf"] == tf]
            d = d if ex == "ALL" else d[d["exit"] == ex]
            nA, nB = d["n_A"].fillna(0), d["n_B"].fillna(0)
            wm = lambda col, w: float((d[col].fillna(0) * w).sum() / w.sum()) if w.sum() else np.nan      # noqa: E731
            rows.append({"tf": tf, "exit": ex, "cells": len(d) // (1 if ex != "ALL" else 3), "trades_A": int(nA.sum()), "mean_A": wm("mean_r_A", nA),
                         "mean_A_zero": wm("mean_r_A_zero", d["n_A_zero"].fillna(0)), "trades_B": int(nB.sum()), "mean_B": wm("mean_r_B", nB),
                         "mean_B_zero": wm("mean_r_B_zero", d["n_B_zero"].fillna(0)), "defs_pos_A_and_B": int(d["pos_AB"].sum()),
                         "defs_pass_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum())})
    L += ["## S14 ungraded (counted: 3 definitions per cell)", "", md(pd.DataFrame(rows), list(rows[0].keys()),
                                                                     heads=["tf", "exit", "cells", "trades A", "mean R A net", "mean R A zero cost", "trades B",
                                                                            "mean R B net", "mean R B zero cost", "defs positive in A and B", "passed A", "survivors"]), "",
          "One row per cell and exit in `tables/ctx_definitions.csv.gz` (setup S14, filter ALL).", ""]
    # ---------------- frequency
    fr = freq.copy()
    L += ["## How often each grade occurs (share of the base's signals; before the one-position rule)", "",
          md(fr[fr["tf"] == "ALL"], ["base", "signals", "share_C", "share_B", "share_A", "share_A+"] + ["share_%s_true" % k for k in lib.X.KS],
             3, ["base", "signals", "C", "B", "A", "A+"] + ["%s true" % k for k in lib.X.KS]), "", "Per timeframe:", "",
          md(fr[fr["tf"] != "ALL"], ["base", "tf", "signals", "share_C", "share_B", "share_A", "share_A+"] + ["share_%s_true" % k for k in lib.X.KS],
             3, ["base", "tf", "signals", "C", "B", "A", "A+"] + ["%s true" % k for k in lib.X.KS]), "",
          "K4 is false on every D1 bar by construction (a D1 bar opens at 00:00 server time = 21:00 or 22:00 UTC); a D1 trade can reach g = 5 only "
          "through K1, K2, K3, K5 and K6.", ""]
    # ---------------- passers and survivors
    L += ["## Part-A passers (counted definitions) and survivors", "",
          "Part-A passers: %d; survivors: %d. Chance expectation for N = %d: %.2f passers, %.3f survivors (see Counts)." % (
              len(pb), len(sv), int(cnt.loc[cnt["scope"] == "all", "tested"].iloc[0]),
              float(cnt.loc[cnt["scope"] == "all", "expected_passed_A_by_chance"].iloc[0]), float(cnt.loc[cnt["scope"] == "all", "expected_survivors_by_chance"].iloc[0])), ""]
    if len(pb):
        cols = ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "mean_r_A_zero", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B",
                "mean_r_B_zero", "pass_B", "survivor"]
        bc = [x for x in ("pct_mean_A", "pct_t_A", "rand_mean_p95_A", "pct_mean_B", "pct_t_B") if x in pb.columns]
        L += [md(pb, cols + bc, 3), ""]
        L += ["Benchmark columns: `pct_mean_A`, `pct_t_A` = percentile of the observed part-A mean R and weekly t among the 500 random-entry sets with the "
              "definition's own stop distances and exit (B likewise); `rand_mean_p95_A` = 95th percentile of the random sets' part-A mean R.", ""]
    else:
        L += ["No definition passed part A (negative result, in full: the table of all counted definitions is `tables/ctx_definitions.csv.gz`).", ""]
    if len(sv):
        yr = rd(tabs, "ctx_survivors_by_year.csv")
        ins = rd(tabs, "ctx_survivors_by_instrument.csv")
        L += ["### Survivors: sums of R per year and per instrument", ""]
        for v in sv["variant_id"]:
            y = yr[yr["variant_id"] == v]
            i_ = ins[ins["variant_id"] == v].sort_values("sum_r", ascending=False)
            L += ["**%s**" % v, "", "Per year (trades / sum R): " + "; ".join("%d: %d / %.1f" % (r.year, r.trades, r.sum_r) for r in y.itertuples()), "",
                  "Per instrument (trades / sum R), best first: " + "; ".join("%s: %d / %.1f" % (r.instrument, r.trades, r.sum_r) for r in i_.itertuples()), ""]
    # ---------------- decisions
    L += ["## Decisions (numbered; the programme text is not changed)", "", DECISIONS, ""]
    p = out_dir / "findings.md"
    p.write_text("\n".join(L) + "\n", encoding="utf-8")
    return p


DECISIONS = """C-1. One-position rule per grade. Every subset (each grade, each single-condition side, the ungraded base) is a FILTER of the base's signal list that is
applied BEFORE the stage-3 one-position rule, as the stage-3 filters are, and the same for every subset. Each grade is therefore its own strategy that holds one position
at a time; the grades partition the base's signals (tested, and checked on real data in the funnel table), not the trades of the ungraded run: a grade can take a signal
that the ungraded run skipped because it was busy.
C-2. K1 on S13: the stage-3 S13 only exists in the direction of the higher-timeframe trend, so K1 is true for every S13 signal on H1, H4 and D1. On M15 the library's own
S13 condition (24-bar-bucket trend of M15 bars, as run in s3k) is kept and K1 is the H1 trend of s3k.
C-3. K2 "its 20-bar mean": the mean of the 20 bars BEFORE the signal bar (the library's reading of S9 and of the engine's vol_ratio20); a zero mean is false.
C-4. K3 "a swing low at least 10 bars old": the S4 sweep definition (latest unbroken swing low at least 10 bars old, wick below, close back above) is used as the
sweep; "within the previous 10 bars" = bars i-10 .. i-1, the signal bar itself is not counted (so a bare S4 signal is not graded for its own sweep).
C-5. K4 on D1 is false by construction (see the frequency section). On H4 the bar's open time is used.
C-6. K5: levels are the previous existing server day's high / low (day = time // 86400 on every timeframe, also on D1) and the latest swing high / low known at the signal bar
(7-bar swing, known 3 bars later). A level counts only when it lies strictly beyond the signal close; with no such level nothing is in the way and K5 is true. R is the
signal's stop distance from the close with the simulator's floor 0.5 A.
C-7. K6: median of A over the 100 bars ending at the signal bar (including it); fewer than 100 finite values: false.
C-8. S14 details: "within 1.5 A" and all A-multiples use A at the signal bar; the closes counted for 'price with the lines' are bars i-20..i-1 compared with the EMA50 of their
own bar; 'lower half' includes the midpoint; one signal per bar and side; the structural stop is high + 0.25 A, the floor and the 4 A skip are the simulator's. Long = exact mirror.
C-9. M15: the library is called with the label "H1" and trend_ok is replaced by the H1 trend of s3k, as in the M15 runs; D-046 and the M15 history start rule are asserted
for every unit; M15 cells are those of s3k with at least 5 instruments.
C-10. Zero-cost pass: the same signals and rules with spread = 0 and commission = 0 (everything else unchanged, including the D-035 entry-hour test); its trade sets can
differ slightly from the net run (a stop distance measured from a fill without spread), so zero-cost means use their own trade counts as weights. Not counted.
C-11. Random benchmark: the stage-3 routine (500 sets, market entries at random eligible bars with the definition's own stop distances and exit), run for the part-A passers
among the counted definitions only. Survivor rule and chance expectation as s3c (D1 thresholds only on D1, none on M15)."""


if __name__ == "__main__":
    print(write(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
