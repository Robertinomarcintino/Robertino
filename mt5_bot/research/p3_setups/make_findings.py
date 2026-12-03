# -*- coding: utf-8 -*-
"""Writes findings.md from the stage-3 tables of ONE run. Every number is read from the logged tables (run ID, data hash and date
range are taken from their footer line); nothing is typed in by hand.

    python research/p3_setups/make_findings.py [--out DIR]
"""
import argparse
import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MAX_DETAIL = 30
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_setups.sim import defs  # noqa: E402


def _read(out: Path, name: str):
    p = out / "tables" / name
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        head = f.readline().strip().lstrip("# ")
    return pd.read_csv(p, comment="#"), head


def f3(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.3f" % x


def f2(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.2f" % x


def pc(x):
    return "n/a" if x is None or not np.isfinite(x) else "%.0f%%" % (100 * x)


def md(df: pd.DataFrame, cols=None, fmt=None) -> str:
    cols = cols or list(df.columns)
    fmt = fmt or {}
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df[cols].itertuples(index=False):
        lines.append("| " + " | ".join((fmt[c](v) if c in fmt else str(v)) for c, v in zip(cols, r)) + " |")
    return "\n".join(lines)


def sname(s):
    return "%s (%s)" % (s, defs.SETUP_NAMES.get(s, s))


def short(vid: str) -> str:
    return vid


def setup_paragraph(s, d, summ):
    r = summ[summ["setup"] == s].iloc[0]
    n = len(d)
    txt = ["**%s.** %d definitions (setup x filter x exit x cell) over %d cells on %s. " % (sname(s), n, r["cells"], r["timeframes"].replace(",", ", "))]
    if r["n_trades_A"] + r["n_trades_B"] == 0:
        txt.append("No definition produced a single trade, so nothing can be said about this setup (see the signal funnel table).")
        return "".join(txt)
    txt.append("It produced %d trades in part A and %d in part B; pooled over all its definitions the mean R after costs is %s in part A and %s in part B. "
               % (r["n_trades_A"], r["n_trades_B"], f3(r["pooled_mean_r_A"]), f3(r["pooled_mean_r_B"])))
    txt.append("%d of the %d definitions have at least the part-A minimum of trades; %d of all definitions have a positive mean R in both parts, "
               "%d passed part A of the survivor rule and %d survived both. " % (
                   r["defs_with_enough_A_trades"], n, r["defs_mean_r_positive_in_A_and_B"], r["passed_A"], r["survivors"]))
    if np.isfinite(r["best_mean_r_A"]):
        txt.append("Best definition by part-A mean R among those with enough trades: %s, part A n=%d mean R %s t %s, part B n=%d mean R %s t %s. "
                   "Worst: %s, part A n=%d mean R %s t %s, part B n=%d mean R %s t %s. " % (
                       r["best_variant_id"], r["best_n_A"], f3(r["best_mean_r_A"]), f2(r["best_t_weekly_A"]), r["best_n_B"], f3(r["best_mean_r_B"]),
                       f2(r["best_t_weekly_B"]), r["worst_variant_id"], r["worst_n_A"], f3(r["worst_mean_r_A"]), f2(r["worst_t_weekly_A"]),
                       r["worst_n_B"], f3(r["worst_mean_r_B"]), f2(r["worst_t_weekly_B"])))
    else:
        txt.append("No definition has enough part-A trades to be ranked. ")
    return "".join(txt).strip()


def build(out: Path) -> str:
    wide, head = _read(out, "s3_definitions.csv.gz")
    counts, _ = _read(out, "s3_counts.csv")
    summ, _ = _read(out, "s3_setup_summary.csv")
    bench, _ = _read(out, "s3_partA_passers_benchmark.csv")
    cells, _ = _read(out, "s3_cells.csv")
    skipped, _ = _read(out, "s3_skipped_units.csv")
    funnel, _ = _read(out, "s3_signal_funnel.csv.gz")
    surv = wide[wide["survivor"].astype(bool)]
    parts = head.split(" | ")
    run_id = parts[0].replace("run ", "")
    L = []
    L.append("# Search stage 3: price-action setups, findings\n")
    L.append("Run %s. Footer of every table and figure: `%s`.\n" % (run_id, head))
    L.append("Discovery data only (programme v1.6 s3c). Costs: the effective spread of the entry hour (D-035 test, D-034 history start), published "
             "round-trip commission, no financing. A definition is a setup x filter x exit in one stage-1 cell; every one counts toward N, "
             "including those that produced no trade. Parts A and B are the stage-1 inner split by entry time; passing part B is not confirmation.\n")
    # ---- counts
    L.append("## 1. Counts\n")
    c = counts[counts["scope"].isin(["all"]) | counts["scope"].str.startswith("tf=") & ~counts["scope"].str.contains("setup")]
    L.append(md(c, ["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"],
                {"expected_passed_A_by_chance": f2, "expected_survivors_by_chance": lambda v: "%.4f" % v}))
    L.append("\n`tested` = definitions x cells (N for this stage). Expected by chance = tested x 0.00135 for part A, then x 0.023 for part B. "
             "These expectations treat definitions as independent; they are not (the same setup with three exits, or the same trades with and "
             "without a filter, share most of their trades), so the effective number of independent tests is smaller and the real chance count "
             "differs. By setup:\n")
    cs = counts[counts["scope"].str.fullmatch(r"setup=[A-Za-z0-9]+")]
    L.append(md(cs, ["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance"],
                {"expected_passed_A_by_chance": f2, "expected_survivors_by_chance": lambda v: "%.4f" % v}))
    L.append("")
    # ---- per setup
    L.append("## 2. Setup by setup\n")
    for s in summ["setup"]:
        L.append(setup_paragraph(s, wide[wide["setup"] == s], summ))
        L.append("")
    # ---- survivors
    L.append("## 3. Survivors\n")
    if len(surv) == 0:
        L.append("No definition survived the rule (part A: mean R > 0, weekly t >= 3, at least 200 trades (60 on D1), at least 60%% of "
                 "instruments positive; part B: mean R > 0, weekly t >= 2, at least 60 trades (30 on D1), 60%% of instruments). "
                 "%d definitions passed part A.\n" % int(wide["pass_A"].sum()))
    else:
        L.append("%d definition(s) survived. A survivor is not a candidate: it must still be re-run in the event simulator with financing, "
                 "and its reasons and the yardstick comparison are still to be written.\n" % len(surv))
        sb = surv.merge(bench[["variant_id", "n_sets", "pct_mean_A", "pct_t_A", "pct_mean_B", "pct_t_B", "rand_mean_p95_A", "rand_mean_p95_B"]], on="variant_id", how="left") \
            if len(bench) else surv
        sb = sb.sort_values("t_weekly_B", ascending=False)
        if len(sb) > MAX_DETAIL:
            L.append("Detail is given for the %d with the highest part-B weekly t; the others are in `tables/s3_survivors.csv`.\n" % MAX_DETAIL)
            sb = sb.head(MAX_DETAIL)
        for r in sb.itertuples(index=False):
            L.append("**%s**" % r.variant_id)
            L.append("- Part A: n %d, mean R %s, win rate %s, profit factor %s, weekly t %s, instruments positive %s of %d; long %s / short %s mean R; "
                     "mean stop distance %s A, floor applied in %s of trades." % (
                         r.n_A, f3(r.mean_r_A), pc(r.win_rate_A), f2(r.pf_A), f2(r.t_weekly_A), pc(r.share_inst_pos_A), r.n_inst_A,
                         f3(r.mean_r_long_A), f3(r.mean_r_short_A), f2(r.mean_stop_A_A), pc(r.floor_share_A)))
            L.append("- Part B: n %d, mean R %s, win rate %s, profit factor %s, weekly t %s, instruments positive %s of %d; long %s / short %s mean R." % (
                r.n_B, f3(r.mean_r_B), pc(r.win_rate_B), f2(r.pf_B), f2(r.t_weekly_B), pc(r.share_inst_pos_B), r.n_inst_B,
                f3(r.mean_r_long_B), f3(r.mean_r_short_B)))
            if hasattr(r, "pct_mean_A"):
                L.append("- Against %d random-entry sets with the same exit and stop distances: percentile of mean R %s (A) / %s (B), of weekly t %s (A) / %s (B)." % (
                    r.n_sets, f2(r.pct_mean_A), f2(r.pct_mean_B), f2(r.pct_t_A), f2(r.pct_t_B)))
            L.append("")
    # ---- partA passers
    L.append("### Part-A passers and what happened in part B\n")
    if len(bench) == 0:
        L.append("No definition passed part A.\n")
    else:
        b = bench.copy()
        b["B"] = np.where(b["survivor"].astype(bool), "survived", np.where(b["mean_r_B"] <= 0, "mean R <= 0", "t or share too low"))
        L.append(md(b, ["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "B", "pct_mean_A", "pct_mean_B", "pct_t_A", "pct_t_B"],
                    {"mean_r_A": f3, "mean_r_B": f3, "t_weekly_A": f2, "t_weekly_B": f2, "pct_mean_A": f2, "pct_mean_B": f2, "pct_t_A": f2, "pct_t_B": f2}))
        L.append("")
    # ---- not found
    L.append("## 4. What was NOT found\n")
    nf = []
    no_pass = [s for s in summ["setup"] if int(summ[summ["setup"] == s]["passed_A"].iloc[0]) == 0]
    if no_pass:
        nf.append("No definition of %s passed part A." % ", ".join(sname(s) for s in no_pass))
    for tf, d in wide.groupby("tf"):
        if int(d["survivor"].sum()) == 0:
            nf.append("No survivor on %s (%d definitions x cells tested, %d passed part A)." % (tf, len(d), int(d["pass_A"].sum())))
    pos = wide[(wide["mean_r_A"] > 0) & (wide["mean_r_B"] > 0)]
    nf.append("%d of %d definitions x cells have a positive mean R in both parts; %d of those have a weekly t of at least 2 in both parts "
              "and %d have a weekly t of at least 3 in part A and 2 in part B whatever their trade count and share of instruments." % (
                  len(pos), len(wide), int(((pos["t_weekly_A"] >= 2) & (pos["t_weekly_B"] >= 2)).sum()),
                  int(((pos["t_weekly_A"] >= 3) & (pos["t_weekly_B"] >= 2)).sum())))
    nt = wide[wide["n_all"].fillna(0) == 0]
    if len(nt):
        nf.append("%d definitions x cells produced no trade at all (see the signal funnel); they count toward N." % len(nt))
    if len(bench):
        fail_rand = bench[(bench["pct_mean_A"] < 95) | (bench["pct_t_A"] < 95)]
        nf.append("Of %d part-A passers, %d sit below the 95th percentile of the random-entry sets in part A on mean R or on weekly t." % (len(bench), len(fail_rand)))
    nf.append("Not tested here: lower timeframes (M15, M5: not uploaded), financing, real volume, any discretionary reading of the concepts, "
              "other parameter values of the fixed readings (each would be a new logged variant).")
    for x in nf:
        L.append("- " + x)
    L.append("")
    # ---- limits
    L.append("## 5. Limits\n")
    for x in [
        "No financing (swap) is charged in this stage; anything that survives must be re-run in the event simulator with financing before it is believed.",
        "Volume in the VWAP and exhaustion readings is tick volume (number of price changes), not real traded volume, which does not exist for these markets.",
        "Each concept has exactly one mechanical reading (programme s3c). A failure of a reading does not show that the concept never works; "
        "a success shows only that this reading worked on discovery data.",
        "Bars carry no intrabar order. When a stop and a target (or a stop and a limit fill) are touched in the same bar the stop is taken first "
        "(a limit order that fills in a bar can be stopped in the same bar; its target only counts from the next bar). On H1 this is a "
        "conservative guess, and on H4 and D1 it matters more.",
        "The spread is the median of the hour (from the tick table of the last days of data) applied to the whole history, plus the D-035 test; "
        "old years had wider real spreads, so costs are understated early on.",
        "Parts A and B are halves of discovery, not independent data: part B is a second look at the same period of history. "
        "Trades are split by entry time and are not purged, so a part-A trade can close after the boundary.",
        "The t-statistic uses weekly sums of R; trades of different instruments in the same week are treated as one cluster, but "
        "cross-instrument dependence beyond the week is not modelled. The expected-by-chance counts assume independent definitions, which these are not.",
        "Skipped signals are not counted as losses: those whose entry hour fails the spread test, whose stop is more than 4 A away, limit orders "
        "never filled, and signals blocked by an open position. Their counts per definition are in the signal funnel table.",
        "A trade that has not exited when the data end is dropped.",
    ]:
        L.append("- " + x)
    L.append("")
    if len(skipped):
        L.append("Skipped instruments, cells and steps are listed in `tables/s3_skipped_units.csv` (%d entries)." % len(skipped))
    return "\n".join(L) + "\n"


def write(out: Path) -> Path:
    out = Path(out)
    p = out / "findings.md"
    p.write_text(build(out), encoding="utf-8")
    return p


DIAG_SCOPES = [("H1", "forex"), ("H4", "forex"), ("D1", "shares")]
DIAG_MARK = "## Why the setups lose (diagnostics, run "


def _wavg(d, col, w):
    w = d[w].fillna(0)
    return float((d[col].fillna(0) * w).sum() / w.sum()) if w.sum() > 0 else float("nan")


def diag_section(out: Path, run_id: str, source: str, n_sets: int, seed: int) -> str:
    t = Path(out) / "tables"
    d1 = pd.read_csv(t / "d1_costs_by_setup_tf.csv", comment="#")
    d2 = pd.read_csv(t / "d2_timing_by_definition.csv", comment="#")
    d3 = pd.read_csv(t / "d3_anatomy.csv", comment="#")
    L = ["## Why the setups lose (diagnostics, run %s)" % run_id, "",
         "Diagnostic run %s on the cached data of %s. It defines no variant, changes no rule and adds nothing to the registry or to N. "
         "Scopes: H1 forex, H4 forex and D1 shares, all filters and exits of the %s definitions pooled by trade count (table 1, 3) or the filter-none "
         "definitions of the nine named cells (table 2). Zero cost means spread 0 and commission 0 with the same signals, stops, floors, exits and "
         "one-position rule; zero spread changes which limit orders fill and which stops are hit, so the trade set differs and the cost per trade is a "
         "difference of two means over different trade sets. Details: `tables/d1_costs_by_definition.csv.gz`, `d1_costs_by_setup_tf.csv`, "
         "`d2_timing_by_definition.csv`, `d2_timing_by_setup.csv`, `d3_anatomy.csv`." % (run_id, source, source), ""]
    for tf, fam in DIAG_SCOPES:
        sc = "%s %s" % (tf, fam)
        L += ["### %s" % sc, ""]
        d = d1[(d1["tf"] == tf) & (d1["group"] == "FAMILY") & (d1["family"] == fam) & (d1["part"] == "all")]
        a = d1[(d1["tf"] == tf) & (d1["group"] == "FAMILY") & (d1["family"] == fam) & (d1["part"] == "A")].set_index("setup")
        t1 = d[["setup", "n_net", "mean_r_zero_cost", "cost_r_per_trade", "mean_r_net"]].copy()
        t1["mean_stop_A"] = t1["setup"].map(a["mean_stop_A_net"])
        t1 = t1.rename(columns={"mean_r_zero_cost": "gross mean R", "cost_r_per_trade": "cost per trade (R)", "mean_r_net": "net mean R",
                                "n_net": "net trades", "mean_stop_A": "mean stop (A, part A)"})
        L += ["**Table 1: gross mean R, cost per trade in R, net mean R (all parts)**", "",
              md(t1, fmt={"gross mean R": f3, "cost per trade (R)": f3, "net mean R": f3, "mean stop (A, part A)": f2}), ""]
        if len(t1):
            neg = int((t1["gross mean R"] < 0).sum())
            L += ["At zero cost %d of %d setups still have a negative pooled mean R; the cost per trade ranges from %s to %s R. "
                  "The net figures are the %s results." % (neg, len(t1), f3(t1["cost per trade (R)"].min()), f3(t1["cost per trade (R)"].max()), source), ""]
        e = d2[(d2["tf"] == tf) & (d2["family"] == fam)]
        if len(e):
            g = e.groupby("setup").agg(defs=("variant_id", "size"), meanA=("mean_r_A", "mean"), randA=("rand_mean_mean_A", "mean"),
                                       meanB=("mean_r_B", "mean"), randB=("rand_mean_mean_B", "mean"),
                                       up=("above95_both", "sum"), dn=("below5_both", "sum")).reset_index()
            g = g.rename(columns={"defs": "definitions", "meanA": "mean R A", "randA": "random mean A", "meanB": "mean R B", "randB": "random mean B",
                                  "up": "above 95th both", "dn": "below 5th both"})
            L += ["**Table 2: comparison with random entries using the same stops (%d random sets per definition, seed %d, net of costs)**" % (n_sets, seed), "",
                  md(g, fmt={"mean R A": f3, "random mean A": f3, "mean R B": f3, "random mean B": f3}), ""]
            L += ["Of %d definitions, %d lie above the random 95th percentile in both parts and %d below the 5th in both. "
                  "Percentile cut-offs are strict (above 95, below 5)." % (g["definitions"].sum(), g["above 95th both"].sum(), g["below 5th both"].sum()), ""]
        x = d3[(d3["tf"] == tf) & (d3["family"] == fam)]
        dd = x[x["scope"] == "definitions, all cells"]
        rd = x[x["scope"] == "random sets, D2 cells"]
        dc = x[x["scope"] == "definitions, D2 cells"]
        rows = []
        for st in sorted(dd["setup"].unique()):
            q = dd[dd["setup"] == st]
            nw = q["n_trades"] * q["win_rate"]
            nl = q["n_trades"] * (1 - q["win_rate"])
            r = rd[rd["setup"] == st]
            c = dc[dc["setup"] == st]
            row = {"setup": st, "trades": int(q["n_trades"].sum()), "win rate": _wavg(q, "win_rate", "n_trades"),
                   "mean R winners": float((q["mean_r_winners"].fillna(0) * nw).sum() / nw.sum()) if nw.sum() else float("nan"),
                   "mean R losers": float((q["mean_r_losers"].fillna(0) * nl).sum() / nl.sum()) if nl.sum() else float("nan"),
                   "0.5 A floor share": _wavg(q, "floor_share", "n_trades"),
                   "win rate (D2 cells)": _wavg(c, "win_rate", "n_trades"), "random win rate": _wavg(r, "win_rate", "n_trades"),
                   "stop share": _wavg(q, "share_stop", "n_trades"), "target share": _wavg(q, "share_target", "n_trades"),
                   "time share": _wavg(q, "share_time", "n_trades")}
            rows.append(row)
        t3 = pd.DataFrame(rows)
        if len(t3):
            L += ["**Table 3: win rate and average win / loss (filter none, exits E1-E3, all cells of the scope; exit shares of the same trades)**", "",
                  md(t3, fmt={k: (pc if ("rate" in k or "share" in k) else f3) for k in t3.columns if k not in ("setup", "trades")}), ""]
            L += ["Win rate and average win and loss are in R per trade, net of costs; the random win rate is the pooled random sets of the D2 cells, "
                  "compared with the definitions' win rate in the same cells.", ""]
    L += ["These are descriptions of the %s results; no rule or parameter is changed by them." % source, ""]
    return "\n".join(L)


def append_diag(out: Path, run_id: str, source: str, n_sets: int, seed: int) -> Path:
    out = Path(out)
    p = out / "findings.md"
    txt = p.read_text(encoding="utf-8")
    i = txt.find(DIAG_MARK)
    if i >= 0:
        txt = txt[:i].rstrip("\n") + "\n"
    p.write_text(txt.rstrip("\n") + "\n\n" + diag_section(out, run_id, source, n_sets, seed), encoding="utf-8")
    return p


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args(argv)
    print(write(Path(a.out)))


if __name__ == "__main__":
    main()
