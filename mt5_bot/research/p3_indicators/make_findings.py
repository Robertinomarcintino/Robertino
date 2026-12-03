# -*- coding: utf-8 -*-
"""Writes findings.md from the stage-3f tables of ONE main run and its zero-cost diagnostic run. Every number is read from the logged
tables (run IDs, data hash and date range are taken from their footer lines); nothing is typed in by hand.

    python research/p3_indicators/make_findings.py --out DIR [--zero-run P3-NNNN]
"""
import argparse
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_indicators import defs, signals as S  # noqa: E402


def _read(out: Path, name: str):
    p = out / "tables" / name
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        head = f.readline().strip().lstrip("# ")
    return pd.read_csv(p, comment="#"), head


def f3(x):
    return "n/a" if x is None or not np.isfinite(x) else "%+.3f" % x


def f2(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.2f" % x


def pc(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.1f%%" % (100 * x)


def md(df: pd.DataFrame, cols=None, fmt=None) -> str:
    cols = cols or list(df.columns)
    fmt = fmt or {}
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        lines.append("| " + " | ".join((fmt[c](v) if c in fmt else str(v)) for c, v in zip(cols, r)) + " |")
    return "\n".join(lines)


def pooled(w: pd.DataFrame, keys, tag=""):
    """Trade-weighted pooled mean R per key for parts A and B (weights = number of trades of each definition x cell)."""
    rows = []
    for k, d in w.groupby(keys, sort=False):
        r = {keys if isinstance(keys, str) else "key": k}
        for p in ("A", "B"):
            n, m = d["n_" + p].fillna(0).to_numpy(), d["mean_r_" + p].fillna(0).to_numpy()
            r["n_%s%s" % (p, tag)] = int(n.sum())
            r["mean_%s%s" % (p, tag)] = float((n * m).sum() / n.sum()) if n.sum() else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


DECISIONS = """
1. **I1 is a per-bar condition.** RSI(14) above 30 on the bar and at least one RSI value below 30 among the 10 bars before it. The text says "closes above 30 after at least one close below 30", not "the first close"; so it can fire on several consecutive bars after one dip (the one-position rule then thins it out). Stop: lowest low of the last 10 bars including the signal bar.
2. **RSI (Wilder).** Average gain and average loss are exponential means with alpha = 1/N, seeded by the first change (the convention of the engine's ATR); first value at bar N. Average loss 0 with some gain gives 100; no change at all gives 50.
3. **Consecutive swing lows (I2, I6, I14, I15)** are consecutive entries in the sequence of swing lows of the stage-3 library (7-bar window, ties count, so two equal lows next to each other are two swing lows). Distances are in bars between the swing bars. A at the signal bar is used for every threshold written in A.
4. **I2 / I6 readings.** The oscillator is read at the bars of the two swing lows. "Lower in price by at least 0.1 A" and "at least 3 points higher" are >=; "below 35" and "negative" are strict; "higher" histogram is strict. Signal bar = the bar at which the second swing becomes known (j2 + 3).
5. **I4.** Previous bar MACD <= signal, this bar MACD > signal, and on this bar both are below zero. The signal line is the EMA9 of the MACD starting at its first value (bar 25).
6. **I5.** MACD above zero and the 10 closes immediately before all strictly below zero (so it is always the first close above zero).
7. **Bollinger.** The standard deviation is the population one (divisor 20). I7: an episode starts with the first close below the lower band (bar b); the signal is the first later close above the lower band (strictly) at bar i with i - b <= 5, measured from the first close outside, as the stop wording ("lowest low since the first close outside") implies; an episode that has not returned by b + 5 lapses and a new one can start at the next close below the band. Stop: lowest low of bars b..i. EN target: SMA20 of the signal bar.
8. **I8.** Band width = upper - lower = 4 standard deviations; ratio = width / |SMA20|. A squeeze bar k: its ratio is <= every ratio of bars k-119..k (ties count). The condition "at some bar among the previous 5" means k in i-5..i-1. It fires on every bar that closes above the upper band while that holds. Stop: SMA20 of the signal bar - 0.25 A.
9. **I9 / I10 orders.** At the close of every bar (while flat) a buy stop at the highest high of the bars i-N+1..i is placed for bar i+1 only (N = 20 / 55); it is re-placed every bar. The mirror image (sell stop at the lowest low) is placed at the same time, so the two form a one-cancels-other pair. If both triggers are touched in one bar, the trigger nearer to that bar's open fills first (a trigger already passed by the open takes priority; a tie goes to the long). "A of the bar before the fill" = A of the bar at whose close the order was placed. The stop is 2 A from the ACTUAL fill (a gapped fill is therefore 2 A below the gapped price). "No skip rule" = no Turtle volatility filter; the stage-3 cap of 4 A applies and never binds at 2 A. The trend filter keeps only the order on the side of the trend.
10. **EC.** At the close of each bar, from the close of the entry bar, the stop is raised (lowered for shorts) to the lowest low (highest high) of the previous k bars (k = 10 for I9, 20 for I10; the bars may include bars before the entry), if that is better than the current stop; effective from the next bar; no offset; at most 256 bars. E3 for I9 / I10 is the stage-3 swing trail with the 2 A initial stop.
11. **Stop entries (general).** Fills need the D-035 hour test of the fill bar (as limit orders). The open of the bar that fills a stop entry is not tested against the protective stop (the order was not live then); the protective stop counts in that bar when the bar's low (long) or high + spread (short) touches it, at the stop price; the target does not count in the fill bar. The 4 A skip rule is decided at signal time from trigger to stop. The 0.5 A floor works from the actual fill.
12. **I11.** Previous bar a down bar (close < open), this bar an up bar (close > open); "covers" = open <= previous close and close >= previous open; body = close - open >= 0.75 A; the lower of the two lows must be <= the lowest low of the last 10 bars including the signal bar (ties count). Stop: that lower low - 0.25 A.
13. **I12.** Range >= 1 A; lower wick = min(open, close) - low >= 2/3 of the range; low <= the lowest low of the last 10 bars including the bar.
14. **I13.** "Wholly inside" = high <= mother high and low >= mother low (touching counts). The mother range >= 1 A with A of the inside bar. Orders live for bars i+1..i+3. A mother wider than 4 A is skipped on both sides. A pair that does not fill frees the instrument at the close of bar i+3.
15. **I14 / I15 neckline and timing.** Neckline = highest high of the bars strictly between the swing bars (I15: the higher of the two such maxima). "First close above the neckline within 20 bars of the last swing becoming known" = the first close above it among bars kn..kn+20 (kn = the bar at which the last swing is known); a close above it before kn does not count. The pattern is used up by that first close, whether or not its A-based tests then hold. All A-based tests (0.25 A, 2 A, 0.5 A, 1 A) use A at that signal bar. I14 target = neckline + (neckline - lower low); I15 target = neckline + (neckline - middle low); EM.
16. **I16.** Pole = the 8 bars ending at p; the first lowest low must come before the last highest high; rise >= 4 A tested at the signal bar. Flag = the bars after the pole, 4 to 15 of them; the flag range (highest high - lowest low of the flag bars) <= 40% of the pole range; every flag low strictly above the pole midpoint; the signal is the first close above the highest high of the flag bars so far; a breakout after fewer than 4 flag bars ends that structure; a flag that breaks the range or midpoint limit ends it. Every 8-bar window is a candidate pole (overlapping poles allowed); the earliest qualifying pole decides the stop on a bar.
17. **Filters.** trend_ok and session_ok as in stage 3 (higher-timeframe features of the engine; session = hour of the open of the bar after the signal bar). For orders that rest for several bars (I13) the session test is not repeated at the fill.
18. **Exits.** As §3f: E1, E2, E3 for I1 to I8 and I11 to I16; plus EN (32 bars) for I3, I7; plus EM (64 bars) for I14, I15; I9 and I10 only EC and E3. A target already behind the fill gives no trade.
19. **All families run on all timeframes and all cells.** None of I1 to I16 is limited to H1. Opening-range breakout is not run (needs M15).
20. **Benchmark.** Random entries are market entries at random bars with the definition's own stop distances (in A) and the same exit (EC with the family's k); done for part-A passers only, as in stage 3.
"""


def build(out: Path, zero_run=None) -> str:
    wide, head = _read(out, "i_definitions.csv.gz")
    counts, _ = _read(out, "i_counts.csv")
    summ, _ = _read(out, "i_family_summary.csv")
    bench, _ = _read(out, "i_partA_passers_benchmark.csv")
    cells, _ = _read(out, "i_cells.csv")
    skipped, _ = _read(out, "i_skipped_units.csv")
    funnel, _ = _read(out, "i_signal_funnel.csv.gz")
    anat, _ = _read(out, "i_anatomy.csv.gz")
    surv = wide[wide["survivor"].astype(bool)]
    parts = head.split(" | ")
    run_id = parts[0].replace("run ", "")
    L = []
    L.append("# Search stage 3f: indicator and pattern families I1 to I16, findings\n")
    L.append("Main run %s. Footer of every table and figure: `%s`.\n" % (run_id, head))
    zero = None
    if zero_run:
        zwide, zhead = _read(out, "z_definitions.csv.gz")
        zanat, _ = _read(out, "z_anatomy.csv.gz")
        zsk, _ = _read(out, "z_skipped_units.csv")
        assert zhead.startswith("run %s " % zero_run), "z_ tables do not belong to %s" % zero_run
        zero = (zwide, zanat, zhead)
        L.append("Zero-cost diagnostic run %s (spread 0 and commission 0, everything else identical; separate logged run, no new variant, nothing "
                 "added to N). Footer: `%s`.\n" % (zero_run, zhead))
    L.append("Discovery data only (programme v1.9 s3f, common parts of s3c). Costs: effective spread of the entry hour (D-035 test, D-034 history "
             "start) and published round-trip commission, no financing. A definition is a family x filter x exit in one stage-1 cell; every one "
             "counts toward N, including those that produced no trade. Parts A and B are the stage-1 inner split by entry time; passing part B "
             "is not confirmation. Opening-range breakout is not part of this run (needs M15 bars).\n")
    # ---- counts
    L.append("## 1. Counts\n")
    c = counts[(counts["scope"] == "all") | (counts["scope"].str.startswith("tf=") & ~counts["scope"].str.contains("setup"))]
    L.append(md(c, ["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"],
                {"expected_passed_A_by_chance": f2, "expected_survivors_by_chance": lambda v: "%.4f" % v}))
    L.append("\n`tested` = definitions x cells. Expected by chance = tested x 0.00135 for part A, then x 0.023 for part B. These expectations treat "
             "definitions as independent; they are not (the same family with three exits, or with and without a filter, shares most trades), so "
             "the real chance count differs.\n")
    cs = counts[counts["scope"].str.fullmatch(r"setup=I[0-9]+")].copy()
    cs["family"] = cs["scope"].str.replace("setup=", "")
    cs["order"] = cs["family"].str[1:].astype(int)
    L.append(md(cs.sort_values("order"), ["family", "tested", "passed_A", "survivors", "defs_with_no_trade"]))
    L.append("")
    # ---- family table
    w = wide.copy()
    pn = pooled(w, "setup").rename(columns={"key": "setup"})
    pn.columns = ["setup", "n_A", "mean_A", "n_B", "mean_B"]
    tab = pn.copy()
    tab["name"] = tab["setup"].map(defs.SETUP_NAMES)
    if zero:
        pz = pooled(zero[0], "setup").rename(columns={"key": "setup"})
        pz.columns = ["setup", "nz_A", "zmean_A", "nz_B", "zmean_B"]
        tab = tab.merge(pz, on="setup")
        tab["cost_A"] = tab["zmean_A"] - tab["mean_A"]
        tab["cost_B"] = tab["zmean_B"] - tab["mean_B"]
    tab["order"] = tab["setup"].str[1:].astype(int)
    tab = tab.sort_values("order")
    L.append("## 2. Pooled mean R per trade by family\n")
    L.append("Trade-weighted over all definitions (filters, exits) and all cells; R after costs. Net = main run. " + (
        "Zero cost = diagnostic run. Cost per trade in R = zero-cost mean minus net mean (the trade sets differ slightly because zero spread "
        "changes which stop orders fill and which stops are hit, so this is not a per-trade difference on identical trades).\n" if zero else "\n"))
    cols = ["setup", "name", "n_A", "mean_A", "n_B", "mean_B"]
    fmt = {"mean_A": f3, "mean_B": f3}
    if zero:
        cols += ["zmean_A", "zmean_B", "cost_A", "cost_B"]
        fmt.update({"zmean_A": f3, "zmean_B": f3, "cost_A": f3, "cost_B": f3})
    L.append(md(tab, cols, fmt))
    L.append("\nColumns: `mean_A` / `mean_B` net, part A / part B; `zmean_*` zero cost; `cost_*` cost per trade in R.\n")
    grp = w.assign(group=w["setup"].map(S.GROUP))
    pg = pooled(grp, "group").rename(columns={"key": "group"})
    pg.columns = ["group", "n_A", "mean_A", "n_B", "mean_B"]
    if zero:
        zg = pooled(zero[0].assign(group=zero[0]["setup"].map(S.GROUP)), "group").rename(columns={"key": "group"})
        zg.columns = ["group", "nz_A", "zmean_A", "nz_B", "zmean_B"]
        pg = pg.merge(zg, on="group")
        pg["cost_A"] = pg["zmean_A"] - pg["mean_A"]
        pg["cost_B"] = pg["zmean_B"] - pg["mean_B"]
    L.append("By group of families:\n")
    L.append(md(pg, [c_ for c_ in pg.columns if c_ not in ("nz_A", "nz_B")], {c_: f3 for c_ in pg.columns if "mean" in c_ or "cost" in c_}))
    ptf = pooled(w, "tf").rename(columns={"key": "tf"})
    ptf.columns = ["tf", "n_A", "mean_A", "n_B", "mean_B"]
    if zero:
        zt = pooled(zero[0], "tf").rename(columns={"key": "tf"})
        zt.columns = ["tf", "nz_A", "zmean_A", "nz_B", "zmean_B"]
        ptf = ptf.merge(zt, on="tf")
        ptf["cost_A"] = ptf["zmean_A"] - ptf["mean_A"]
        ptf["cost_B"] = ptf["zmean_B"] - ptf["mean_B"]
    L.append("\nBy timeframe (all families):\n")
    L.append(md(ptf, [c_ for c_ in ptf.columns if c_ not in ("nz_A", "nz_B")], {c_: f3 for c_ in ptf.columns if "mean" in c_ or "cost" in c_}))
    L.append("")
    # ---- anatomy
    L.append("## 3. Win rate, average win and average loss (net, R)\n")
    def an(a):
        g = a[a["part"].isin(["A", "B"])].groupby(["setup", "part"], sort=False)[["n", "n_win", "sum_win", "n_loss", "sum_loss", "sum_r", "n_long", "n_short"]].sum().reset_index()
        g["win_rate"] = g["n_win"] / g["n"].where(g["n"] > 0)
        g["avg_win"] = g["sum_win"] / g["n_win"].where(g["n_win"] > 0)
        g["avg_loss"] = g["sum_loss"] / g["n_loss"].where(g["n_loss"] > 0)
        return g
    g = an(anat)
    rows = []
    for s in tab["setup"]:
        r = {"setup": s}
        for p in ("A", "B"):
            x = g[(g["setup"] == s) & (g["part"] == p)]
            x = x.iloc[0] if len(x) else None
            r["win%%_%s" % p] = x["win_rate"] if x is not None else np.nan
            r["avg_win_%s" % p] = x["avg_win"] if x is not None else np.nan
            r["avg_loss_%s" % p] = x["avg_loss"] if x is not None else np.nan
        rows.append(r)
    rt = pd.DataFrame(rows)
    L.append(md(rt, list(rt.columns), {c_: (pc if c_.startswith("win") else f3) for c_ in rt.columns if c_ != "setup"}))
    if zero:
        gz = an(zero[1])
        rows = []
        for s in tab["setup"]:
            r = {"setup": s}
            for p in ("A", "B"):
                x = gz[(gz["setup"] == s) & (gz["part"] == p)]
                x = x.iloc[0] if len(x) else None
                r["win%%_%s" % p] = x["win_rate"] if x is not None else np.nan
                r["avg_win_%s" % p] = x["avg_win"] if x is not None else np.nan
                r["avg_loss_%s" % p] = x["avg_loss"] if x is not None else np.nan
            rows.append(r)
        rz = pd.DataFrame(rows)
        L.append("\nZero cost (diagnostic run):\n")
        L.append(md(rz, list(rz.columns), {c_: (pc if c_.startswith("win") else f3) for c_ in rz.columns if c_ != "setup"}))
    L.append("\nAll trades of all definitions and cells of the family, parts A and B separately; wins and losses are trades with R above / below zero.\n")
    # ---- families detail
    L.append("## 4. Family by family\n")
    for s in tab["setup"]:
        r = summ[summ["setup"] == s].iloc[0]
        d = wide[wide["setup"] == s]
        t = tab[tab["setup"] == s].iloc[0]
        txt = ["**%s %s.** %d definitions over %d cells. " % (s, defs.SETUP_NAMES[s], len(d), r["cells"])]
        if r["n_trades_A"] + r["n_trades_B"] == 0:
            txt.append("No trade at all.")
        else:
            txt.append("%d trades in part A, %d in part B; pooled mean R net %s / %s. %d definitions have enough part-A trades; %d of all definitions are "
                       "positive in both parts; %d passed part A, %d survived. " % (r["n_trades_A"], r["n_trades_B"], f3(t["mean_A"]), f3(t["mean_B"]),
                                                                                    r["defs_with_enough_A_trades"], r["defs_mean_r_positive_in_A_and_B"],
                                                                                    r["passed_A"], r["survivors"]))
            if np.isfinite(r["best_mean_r_A"]):
                txt.append("Best by part-A mean R among those with enough trades: %s, A n=%d mean %s t %s, B n=%d mean %s t %s. Worst: %s, A n=%d mean %s t %s, B n=%d mean %s t %s." % (
                    r["best_variant_id"], r["best_n_A"], f3(r["best_mean_r_A"]), f2(r["best_t_weekly_A"]), r["best_n_B"], f3(r["best_mean_r_B"]), f2(r["best_t_weekly_B"]),
                    r["worst_variant_id"], r["worst_n_A"], f3(r["worst_mean_r_A"]), f2(r["worst_t_weekly_A"]), r["worst_n_B"], f3(r["worst_mean_r_B"]), f2(r["worst_t_weekly_B"])))
        L.append("".join(txt) + "\n")
    # ---- funnel
    L.append("## 5. What happened to the signals (filter none, first exit of each family; counts over all cells)\n")
    fn = funnel[funnel["filter"] == "none"].copy()
    first = {s: defs.exits_of(s)[0] for s in S.SETUPS}
    fn = fn[[e == first[s] for s, e in zip(fn["setup"], fn["exit"])]]
    stc = [c_ for c_ in fn.columns if c_.startswith("n_")]
    ft = fn.groupby("setup", sort=False)[["signals_before_filter"] + stc].sum().reset_index()
    ft["order"] = ft["setup"].str[1:].astype(int)
    ft = ft.sort_values("order")
    keepc = ["setup", "signals_before_filter", "n_taken", "n_blocked_one_position", "n_stop_beyond_4A", "n_limit_not_filled",
             "n_cancelled_other_side_of_pair", "n_entry_hour_fails_spread_test", "n_incomplete_at_data_end", "n_natural_target_behind_entry"]
    L.append(md(ft, keepc))
    L.append("\n`limit_not_filled` also counts stop orders that never filled. `cancelled_other_side_of_pair` = the other side of an OCO pair after one side filled.\n")
    # ---- survivors / benchmark
    L.append("## 6. Survivors and position against the random benchmark\n")
    pas = int(wide["pass_A"].sum())
    if len(surv) == 0:
        L.append("No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60%% of instruments positive; part B: mean R > 0, "
                 "weekly t >= 2, at least 60 trades (30 on D1), 60%% of instruments positive). %d definitions passed part A. " % pas)
    else:
        L.append("%d definitions survived (list below). %d passed part A. " % (len(surv), pas))
    if pas == 0:
        L.append("Because no definition passed part A, none was benchmarked against the 500 random sets; there is no position to report. "
                 "Per-family comparisons with random entries were not part of this run.\n")
    else:
        L.append("Every part-A passer is compared with 500 sets of random entries (percentile of its mean R and weekly t among the random sets):\n")
        L.append(md(bench, ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "pct_mean_A", "pct_t_A", "n_B", "mean_r_B", "t_weekly_B", "pct_mean_B", "pass_B", "survivor"],
                    {"mean_r_A": f3, "mean_r_B": f3, "t_weekly_A": f2, "t_weekly_B": f2, "pct_mean_A": f2, "pct_t_A": f2, "pct_mean_B": f2}))
        L.append("")
    if len(surv):
        L.append("\nSurvivors (exact definitions):\n")
        for r in surv.itertuples():
            L.append("- `%s`: family %s (%s), filter %s, exit %s (%s), timeframe %s, cell %s; part A n=%d mean R %s t %s; part B n=%d mean R %s t %s." % (
                r.variant_id, r.setup, defs.SETUP_NAMES[r.setup], r.filter, r.exit, defs.EXIT_TEXT[r.exit], r.tf, r.cell, r.n_A, f3(r.mean_r_A),
                f2(r.t_weekly_A), r.n_B, f3(r.mean_r_B), f2(r.t_weekly_B)))
            L.append("  Rule: %s." % defs.FAMILY_TEXT[r.setup])
        L.append("\nA survivor is next re-run in the event simulator with financing (programme s3c) before anything else.\n")
    # ---- skipped
    L.append("## 7. Skipped units (every one)\n")
    L.append("%d entries (cell drops under D-034, 24-hour copies of shares, instruments without history or spread statistics, errors):\n" % len(skipped))
    L.append(md(skipped, list(skipped.columns)) if len(skipped) else "None.")
    L.append("")
    if zero:
        L.append("\nZero-cost run skipped units: %d entries (same rules; the list should be identical to the main run's)." % len(zsk))
        same = bool(skipped.fillna("").astype(str).sort_values(list(skipped.columns)).reset_index(drop=True).equals(
            zsk.fillna("").astype(str).sort_values(list(zsk.columns)).reset_index(drop=True))) if len(skipped) == len(zsk) else False
        L.append("Identical to the main run's list: %s.\n" % ("yes" if same else "no"))
    L.append("## 8. Decisions where the programme text leaves something open (numbered; applied everywhere)\n")
    L.append(DECISIONS.strip() + "\n")
    L.append("## 9. Verification\n")
    L.append("See `research/tests/test_p3_indicators.py` (signals against independent loop references on random and regime-switching bars, "
             "hand-built fixtures, prefix invariance, stop-entry / OCO / EC / EM kernel tests, identity with the stage-3 kernel on market and limit "
             "signals, mirror symmetry, benchmark, and the event-simulator cross-check). Counts of the last cross-check are in the report of the "
             "run's hand-over, taken from the test output.\n")
    return "\n".join(L)


def write(out: Path, zero_run=None):
    p = out / "findings.md"
    p.write_text(build(out, zero_run), encoding="utf-8")
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--zero-run", default=None)
    a = ap.parse_args()
    print(write(Path(a.out), a.zero_run))
