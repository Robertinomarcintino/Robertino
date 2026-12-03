# -*- coding: utf-8 -*-
"""Writes findings.md of stage 3j from the logged tables (tables/*). Every number comes from those tables."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

T = HERE / "tables"
rd = lambda n: pd.read_csv(T / n, comment="#")          # noqa: E731
VARS = ["E1", "P1.5", "P2", "P3", "R2", "R3", "N0"]


def md(df, fmt="%.4g"):
    if not len(df):
        return "(none)\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join((fmt % v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else ("" if isinstance(v, (float, np.floating)) else str(v))
                                     for v in r) + " |")
    return "\n".join(out) + "\n"


def order(s):
    return (s[0] != "S", int(s[1:]))


# ------------------------------------------------------------------------------------------------ part 1
def p1_pick(p1, level, part="all", filt="none", **kw):
    d = p1[(p1["level"] == level) & (p1["part"] == part) & (p1["filter"] == filt)]
    for k, v in kw.items():
        d = d[d[k] == v]
    return d


def p1_compact(d, keycols):
    """setups (real) against random: stopped, then right, with the 95% band; depth shares of those; quartiles of MFE / MAE (units of the original stop)."""
    rows = []
    for x in d.to_dict("records"):
        row = {k: x[k] for k in keycols}
        row.update({"n_complete": int(x["n_complete"]), "n_stopped": int(x["n_stopped"]), "n_right": int(x["n_right"]),
                    "stopped%": 100 * x["share_stopped_real"], "right%_real": 100 * x["share_right_real"], "right%_rand": 100 * x["share_right_rand_mean"],
                    "rand_lo": 100 * x["share_right_rand_lo"], "rand_hi": 100 * x["share_right_rand_hi"],
                    "diff_pp": 100 * x["share_right_diff"], "outside": "yes" if x["share_right_outside_band"] else "no"})
        rows.append(row)
    return pd.DataFrame(rows)


def p1_depth(d, keycols):
    rows = []
    for x in d.to_dict("records"):
        row = {k: x[k] for k in keycols}
        row["n_right"] = int(x["n_right"])
        for dp in ("1.25", "1.5", "2", "3"):
            row["<=%s real%%" % dp] = 100 * x["depth_le_%s_real" % dp]
            row["<=%s rand%%" % dp] = 100 * x["depth_le_%s_rand_mean" % dp]
        rows.append(row)
    return pd.DataFrame(rows)


def p1_mfe(d, keycols):
    rows = []
    for x in d.to_dict("records"):
        row = {k: x[k] for k in keycols}
        row["n_complete"] = int(x["n_complete"])
        for m in ("mfe", "mae"):
            row["%s real q25/50/75" % m] = "%.2f / %.2f / %.2f" % (x[m + "_q25_real"], x[m + "_q50_real"], x[m + "_q75_real"])
            row["%s rand q25/50/75" % m] = "%.2f / %.2f / %.2f" % (x[m + "_q25_rand_mean"], x[m + "_q50_rand_mean"], x[m + "_q75_rand_mean"])
        rows.append(row)
    return pd.DataFrame(rows)


def sort_setup(df, extra=()):
    return df.sort_values(list(extra) + ["setup"], key=lambda s: [order(x) if x[0] in "SI" and x[1:].isdigit() else x for x in s] if s.name == "setup" else s)


# ------------------------------------------------------------------------------------------------ part 2
def pooled_variants(cmp_, sel, part, filt="none"):
    d = cmp_[sel & (cmp_["part"] == part) & (cmp_["filter"] == filt)]
    g = d.groupby(["exit", "kind"], as_index=False)[["n", "n_win", "sum_win", "n_loss", "sum_loss", "sum_r"]].sum()
    mn = d[d["kind"] == "net"].groupby("exit")["min_r"].min()
    mnz = d[d["kind"] == "zero"].groupby("exit")["min_r"].min()
    rows = []
    for v in VARS:
        net = g[(g["exit"] == v) & (g["kind"] == "net")]
        zer = g[(g["exit"] == v) & (g["kind"] == "zero")]
        if not len(net) or net["n"].iloc[0] == 0:
            continue
        net, zer = net.iloc[0], zer.iloc[0]
        rows.append({"variant": v, "n": int(net["n"]), "win%": 100 * net["n_win"] / net["n"], "avgWin": net["sum_win"] / net["n_win"] if net["n_win"] else np.nan,
                     "avgLoss": net["sum_loss"] / net["n_loss"] if net["n_loss"] else np.nan, "meanR_net": net["sum_r"] / net["n"],
                     "n_zero": int(zer["n"]), "win%_zero": 100 * zer["n_win"] / zer["n"] if zer["n"] else np.nan, "meanR_zero": zer["sum_r"] / zer["n"] if zer["n"] else np.nan,
                     "worst_R_net": mn.get(v, np.nan), "worst_R_zero": mnz.get(v, np.nan)})
    return pd.DataFrame(rows)


def per_setup_variant(cmp_, sel, kind, part="all", filt="none"):
    d = cmp_[sel & (cmp_["part"] == part) & (cmp_["filter"] == filt) & (cmp_["kind"] == kind)]
    g = d.groupby(["setup", "exit"], as_index=False)[["n", "sum_r"]].sum()
    g["m"] = g["sum_r"] / g["n"].where(g["n"] > 0)
    w = g.pivot(index="setup", columns="exit", values="m").reindex(columns=VARS)
    n = g[g["exit"] == "E1"].set_index("setup")["n"]
    w.insert(0, "n_E1", n.reindex(w.index).fillna(0).astype(int))
    w = w.reset_index()
    return w.sort_values("setup", key=lambda s: [order(x) for x in s]).reset_index(drop=True)


TAIL = """## Numbered decisions (the programme text left these open; most conservative reading, nothing tuned after results)

1. **Same entries.** Every variant (and the part-1 audit) runs on exactly the base E1 trades: the entry bar and the fill price are those of the base simulation of the same definition, the original stop distance D is the
   base distance after the 0.5 A floor (the cap, 4 A, decided which signals exist). The one-position rule is applied by the BASE trade only; a variant that holds longer than the base trade may still be open when the
   next base entry occurs (two positions of the same definition at once). The programme says "every variant trades exactly the same entries", so no entry is dropped or moved. How often this happens is in
   `tables/overlap_with_next_entry.csv` (and in this file); it affects the tradeability of the wider variants, not the mean R per trade.
2. **Target mode.** P1.5, P2, P3 and N0: target price = fill + side x 2 D (the base target, from the fill). R2 and R3: fill + side x 2 x (k D) (2 R of the wider stop). Stop = fill - side x k D (k = 1.5, 2, 3, 2, 3);
   N0 has no stop. D is measured from the actual fill (same as the base).
3. **R on the variant's own risk** = P&L / (k D); N0: D (the original stop distance). Net R subtracts the same commission (in price) divided by the same risk. A gap that fills a wider stop beyond its price is
   an exit at the open (as the base).
4. **Fill-bar rules kept (section 3c).** In the fill bar of a limit or stop-entry order the stop counts when touched (the open-gap stop test is skipped in the fill bar of a stop entry) and the target does not; stop
   before target inside one bar; bid bars, the short side pays the spread on the ask; time exit at the close of the 64th bar from the entry bar (short: close + spread).
5. **Incomplete variants.** A variant trade whose position is still open at the end of the data is dropped (as the base: status `incomplete_at_data_end`), counted in `tables/signal_funnel.csv.gz`. **This rule selects winners at the data end (see \"Data-end selection\"); it is the weakest decision of this run and was left unchanged after seeing results.**
6. **Part 1 population.** Only trades whose own 64-bar window (entry bar .. entry bar + 63) lies inside the data. "Stopped" = the base exit is the stop or a gap through it. "Then right" = the original target price is reached
   in a bar AFTER the stop-out bar (a bar that holds both stop and target counts as stopped only, stop before target) and inside the window; the fill bar of a pending entry cannot reach the target (as the base).
7. **Depth** = deepest adverse point from the fill, bars entry .. target bar inclusive, in units of D (high + spread against shorts), as a share of the stopped-then-right trades with depth <= 1.25 / 1.5 / 2 / 3.
8. **Largest favourable / adverse move (c)** = over the whole window (also after the base exit), in units of D, from the fill; in the fill bar of a pending entry the favourable move is counted from that bar's close only
   (its high may come before the fill), the adverse move from its full range. Medians and quartiles are those of the trades with a complete window, pooled over the stated cells.
9. **Random entries (part 1).** 20 sets, seed 20261218 (numpy `default_rng([seed, set, cell, instrument])`, plain numpy, no random-benchmark kernel): one random market entry per real trade, same instrument, same side,
   the real trade's own stop distance in units of A (floor already in), a bar drawn uniformly from the eligible bars of the same part (A or B by entry time against the cell boundary: entry bar >= 1, D-035 hour test passed, A known
   at the signal bar, whole 64-bar window inside the data), target at 2 D, no one-position rule, same costs. The real trades' own stop distances stand in for the "same stop distances in A" (they are the realised pool).
   The 95% interval is the 2.5th to 97.5th percentile of the 20 set values (a band for one set of the real size, not a confidence interval of the mean); `outside` says whether the real value lies outside it.
10. **Classes.** "Class" = the instrument group of a cell (track:group). Tables per setup x timeframe x class x part are in `tables/part1_levels.csv.gz` (level `cell`), per setup x timeframe in level `tf_setup`, per setup in `setup`,
    per timeframe in `tf`, all in `all`. Every level exists for each filter; this file shows filter none (the other filters share the same trades).
11. **Part 2 counting.** P1.5, P2, P3, R2, R3, N0 x definition x cell all count toward N (6 x the 1555 definitions of section 3i, minus none); the base E1 row is the reference of the already counted stage-3 / 3f definitions and is not
    counted again. The survivor rule and the chance rates are those of section 3c (A: mean R > 0, weekly t >= 3, >= 200 trades (60 on D1), >= 60% of instruments positive; B: t >= 2, >= 60 (30), 60%; chance 0.00135, then x 0.023).
    N0 is counted and analysed but cannot become a candidate (`PLAN.md` section 2).
12. **Random benchmark of part-A passers (section 3c).** Run, 500 sets, seed as section 3c, in a fresh process with a private `NUMBA_CACHE_DIR`: market entries at random bars, side mix of the real trades,
    the definition's own realised stop and target distances in A (the variant's own risk and its target, drawn together), 64 bars, same costs; exit = the stage-3f natural-target exit with the variant's own stop.
    N0 passers are listed but not benchmarked (no stop; not representable in that kernel; N0 cannot become a candidate).
13. **Zero cost** = spread 0 and commission 0 in a second simulation of everything (base entries too, because the one-position rule and fills change), inside this run, not counted, no registry rows.
14. **Registry.** `reports/registry_stage3j.csv.gz`: one row per variant x definition x cell. One summary row `STOPAUDIT-S3J:RUNID`, n_trades = the number of registered rows, appended in one write at the end of the run.
15. **Loader state.** Run P3-0049 overlapped the change of the data loader (broken-bar rule D-046, programme v1.15 section 3a) and is superseded. This run (P3-0050) uses the loader with D-046 on for every unit (asserted
    in the runner, `broken_bar_rule: "D-046"` in `run.json`), a fresh raw cache and nothing from P3-0049. The registry rows and summary row of P3-0049 were removed so that N is not counted twice.
    The counts of P3-0049 are shown only in the comparison table.
16. **Survivor details.** Per-instrument and per-year sums of R are taken from the same logged trade files of this run (net R of the variant's own risk; per-year also at zero cost).
"""


def main():
    hdr = open(T / "counts.csv").readline().lstrip("# ").strip()
    run_id = hdr.split()[1]
    wide, counts, surv, pas = rd("definitions.csv.gz"), rd("counts.csv"), rd("survivors.csv"), rd("partA_passers_benchmark.csv")
    pdet, pinst, pyear, touched = rd("partA_passers_details.csv"), rd("survivor_by_instrument.csv"), rd("survivor_by_year.csv"), rd("d046_touched_units.csv")
    old = pd.read_csv(HERE / "superseded_P3-0049" / "tables" / "counts.csv", comment="#")
    cmp_, skipped, cells = rd("compare_variants.csv.gz"), rd("skipped_units.csv"), rd("cells.csv")
    p1, ov, p1s = rd("part1_levels.csv.gz"), rd("overlap_with_next_entry.csv"), rd("part1_sets.csv")
    L = []
    w = L.append
    w("# Stage 3j: stop audit, stopped out and then right? (programme v1.13 section 3j)\n")
    w("Run `%s`. Every number comes from the tables in `tables/` of this run (footer: %s). Discovery data only (parts A and B); nothing of test or vault is touched.\n" % (run_id, hdr))
    a = counts[counts["scope"] == "all variants"].iloc[0]
    w("## Short answer\n")
    w("* **Part 2: %d variant x definition x cell tested, %d passed part A, %d survivors** (chance: about %.2f passers in A, %.4f survivors)." % (
        a["tested"], a["passed_A"], a["survivors"], a["expected_passed_A_by_chance"], a["expected_survivors_by_chance"]))
    P = p1_pick(p1, "all", "all")
    r = P.iloc[0]
    w("* **Part 1** (all setups, filter none, parts A and B): %.1f%% of base trades are stopped; %.2f%% of the stopped ones later reach the original target within their window; random entries with the same sides and stop "
      "distances: %.2f%% (95%% band %.2f%% to %.2f%%)." % (100 * r["share_stopped_real"], 100 * r["share_right_real"], 100 * r["share_right_rand_mean"], 100 * r["share_right_rand_lo"],
                                                          100 * r["share_right_rand_hi"]))
    pv = pooled_variants(cmp_, pd.Series(True, index=cmp_.index), "all").set_index("variant")
    w("* **Part 2** (all setups, filter none, parts A and B): mean R net by variant: " + ", ".join("%s %.4f" % (v, pv.loc[v, "meanR_net"]) for v in VARS) +
      "; at zero cost: " + ", ".join("%s %.4f" % (v, pv.loc[v, "meanR_zero"]) for v in VARS) + ".")
    dd_ = p1_pick(p1, "setup", "all")
    w("* Per setup, the real share stopped-then-right minus the random mean ranges from %.2f to %.2f percentage points (setups above / below the random band: %d / %d of %d); pooled over all setups it is %.2f points." % (
        100 * dd_["share_right_diff"].min(), 100 * dd_["share_right_diff"].max(), int((dd_["share_right_real"] > dd_["share_right_rand_hi"]).sum()),
        int((dd_["share_right_real"] < dd_["share_right_rand_lo"]).sum()), len(dd_), 100 * r["share_right_diff"]))
    dg = rd("diag_cw_counts.csv")
    g_ = dg[dg["scope"] == "all variants"].iloc[0]
    w("* **Data-end selection (found after the first run; section below): on the population with a complete 64-bar window the same logged trades give %d part-A passers and %d survivors "
      "(the run's own rule, decision 5, gives %d and %d).**" % (g_["passed_A"], g_["survivors"], a["passed_A"], a["survivors"]))
    if len(surv):
        w("* Survivors of this run: " + "; ".join("`%s`" % v for v in surv["variant_id"]) + " (details below; all sit in cell recent:share_us on D1, one of the cells touched by rule D-046).")
    w("")
    w("## Counts (part 2)\n")
    w(md(counts[["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"]]))
    w("### Survivors\n")
    w(md(surv[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]) if len(surv) else "No survivors.\n")
    w("### Part-A passers: part A and part B statistics (net and at zero cost) and the section 3c random benchmark\n")
    w("`pct_*` = percentile of the real value among 500 random sets (market entries at random bars, side mix of the real trades, the definition's own stop and target distances in A, 64 bars). "
      "N0 passers are not benchmarked (no stop: not representable in the benchmark kernel, cannot become a candidate; decision 12). `win%`, `avgWin`, `avgLoss` net, R of own risk.\n")
    dt = pdet.copy()
    pa = dt[dt["part"] == "A"].set_index("variant_id")
    pbb = dt[dt["part"] == "B"].set_index("variant_id")
    rows = []
    for x in pas.to_dict("records"):
        v = x["variant_id"]
        rows.append({"variant": v, "survivor": "yes" if x["survivor"] else "no",
                     "A n": int(pa.loc[v, "n"]), "A meanR net": pa.loc[v, "mean_r_net"], "A meanR zero": pa.loc[v, "mean_r_zero"], "A t": x["t_weekly_A"], "A inst+": x["share_inst_pos_A"],
                     "A win%": 100 * pa.loc[v, "win_rate"], "A avgWin": pa.loc[v, "avg_win"], "A avgLoss": pa.loc[v, "avg_loss"],
                     "B n": int(pbb.loc[v, "n"]), "B meanR net": pbb.loc[v, "mean_r_net"], "B meanR zero": pbb.loc[v, "mean_r_zero"], "B t": x["t_weekly_B"], "B inst+": x["share_inst_pos_B"],
                     "B win%": 100 * pbb.loc[v, "win_rate"], "B avgWin": pbb.loc[v, "avg_win"], "B avgLoss": pbb.loc[v, "avg_loss"],
                     "pct mean A": x.get("pct_mean_A", np.nan), "pct t A": x.get("pct_t_A", np.nan), "pct mean B": x.get("pct_mean_B", np.nan)})
    w(md(pd.DataFrame(rows)))
    w("### Survivors in detail\n")
    if len(surv):
        for v in surv["variant_id"]:
            cellname = wide[wide["variant_id"] == v]["cell"].iloc[0]
            tf_ = wide[wide["variant_id"] == v]["tf"].iloc[0]
            tc = touched[(touched["tf"] == tf_)]
            hit = ", ".join("%s %s (%d bars lost)" % (x["symbol"], x["tf"], x["broken_bars_lost"]) for x in tc.to_dict("records") if cellname.endswith(x["group"]) and cellname.startswith(x["track"]))
            w("#### `%s`\n" % v)
            w("Cell `%s`; the D-046 rule removed bars in this cell for: %s.\n" % (cellname, hit if hit else "no instrument"))
            ii = pinst[pinst["variant_id"] == v].pivot_table(index="instrument", columns="part", values=["n", "sum_r_net"], aggfunc="sum", fill_value=0)
            ii.columns = ["%s %s" % (a_, b_) for a_, b_ in ii.columns]
            ii = ii.reset_index()
            ii["sum_r_net total"] = ii["sum_r_net A"] + ii["sum_r_net B"]
            ii = ii.sort_values("sum_r_net total", ascending=False)
            w("Per instrument (sum of R net, parts A / B; %d instruments, %d with a positive total, largest five and smallest five shown; full list `tables/survivor_by_instrument.csv`):\n" % (
                len(ii), int((ii["sum_r_net total"] > 0).sum())))
            w(md(pd.concat([ii.head(5), ii.tail(5)]).drop_duplicates()))
            w("Share of the total sum of R net from the best instrument: %.1f%%; from the best three: %.1f%%.\n" % (
                100 * ii["sum_r_net total"].max() / ii["sum_r_net total"].sum(), 100 * ii["sum_r_net total"].head(3).sum() / ii["sum_r_net total"].sum()))
            yy = pyear[pyear["variant_id"] == v].drop(columns=["variant_id"])
            w("Per calendar year of entry (sum of R net and at zero cost):\n")
            w(md(yy))
            tot_ = yy["sum_r_net"].sum()
            w("Entries in 2020 and 2021 carry %.1f%% of the total sum of R net (all years: %.1f R).\n" % (100 * yy[yy["year"] >= 2020]["sum_r_net"].sum() / tot_, tot_))
    else:
        w("No survivors.\n")
    w("### Comparison with the superseded run P3-0049 (counts only; P3-0049 overlapped the change of the loader, rule D-046, and is superseded, its numbers are not to be quoted)\n")
    cmpc = counts[counts["scope"].str.startswith("variant=") & ~counts["scope"].str.contains(" tf=")].merge(
        old[old["scope"].str.startswith("variant=") & ~old["scope"].str.contains(" tf=")], on="scope", suffixes=("_P3-0050", "_P3-0049"))
    cmpc = pd.concat([counts[counts["scope"] == "all variants"].merge(old[old["scope"] == "all variants"], on="scope", suffixes=("_P3-0050", "_P3-0049")), cmpc], ignore_index=True)
    w(md(cmpc[["scope", "tested_P3-0050", "tested_P3-0049", "passed_A_P3-0050", "passed_A_P3-0049", "survivors_P3-0050", "survivors_P3-0049"]]))
    w("Cells where D-046 removed bars in this run (units listed in `tables/d046_touched_units.csv`): " + "; ".join("%s %s %s (%d bars lost)" % (x["tf"], x["symbol"], x["group"], x["broken_bars_lost"]) for x in touched.to_dict("records")) + ".\n")
    # ------------------------------------------------------------------ part 1
    w("## Part 1: after the stop (descriptive, not counted)\n")
    w("Base trades = the E1 definitions of section 3i (S1-S13, I1-I16; filters none / trend, on H1 also trend + session). `stopped%` = share of base trades with a complete window that ended at the stop; "
      "`right%` = share of those that reach the original target price afterwards inside the window (decision 6); `rand` = random entries (20 sets) with the same instrument, side and stop distances; `rand_lo/hi` = 2.5th / 97.5th percentile "
      "of the 20 sets; `outside` = the real value is outside that band; `diff_pp` = real minus random mean in percentage points.\n")
    w("Note on the band: it only reflects the variation between the 20 random sets, not the sampling error of the real trades, so with millions of trades tiny differences fall outside it; "
      "read the size of `diff_pp`, not only `outside`.\n")
    w("### Pooled over all setups, filter none, by timeframe and part\n")
    t = pd.concat([p1_pick(p1, "all", pt) for pt in ("A", "B", "all")] + [p1_pick(p1, "tf", pt) for pt in ("A", "B", "all")], ignore_index=True)
    t["tf"] = t["tf"].fillna("all")
    t = t.sort_values(["tf", "part"], key=lambda s: s.map({"A": 0, "B": 1, "all": 2}).fillna(s) if s.name == "part" else s)
    w(md(p1_compact(t, ["tf", "part"])))
    w("### Depth before the target, pooled over all setups, filter none (share of the stopped-then-right trades within 1.25 / 1.5 / 2 / 3 stop distances)\n")
    w(md(p1_depth(t, ["tf", "part"])))
    w("### Largest favourable (mfe) and adverse (mae) move in the 64 bars, units of the original stop distance, all setups pooled, filter none\n")
    w(md(p1_mfe(t, ["tf", "part"])))
    w("### Per setup, all timeframes and cells pooled, filter none, parts A and B\n")
    d = p1_pick(p1, "setup", "all")
    d = d.sort_values("setup", key=lambda s: [order(x) for x in s])
    w(md(p1_compact(d, ["setup"])))
    n_out = int(d["share_right_outside_band"].sum())
    n_hi = int(((d["share_right_real"] > d["share_right_rand_hi"])).sum())
    n_lo = int(((d["share_right_real"] < d["share_right_rand_lo"])).sum())
    w("Of %d setups, the real share is above the random band for %d, below it for %d, inside it for %d.\n" % (len(d), n_hi, n_lo, len(d) - n_out))
    w("### Depth shares per setup (filter none, pooled)\n")
    w(md(p1_depth(d, ["setup"])))
    w("### Mfe / mae quartiles per setup (filter none, pooled)\n")
    w(md(p1_mfe(d, ["setup"])))
    for tf in ("H1", "H4", "D1"):
        w("### Per setup, %s, all cells pooled, filter none, parts A and B\n" % tf)
        d = p1_pick(p1, "tf_setup", "all", tf=tf)
        d = d.sort_values("setup", key=lambda s: [order(x) for x in s])
        w(md(p1_compact(d, ["setup"])))
        n_hi = int(((d["share_right_real"] > d["share_right_rand_hi"])).sum())
        n_lo = int(((d["share_right_real"] < d["share_right_rand_lo"])).sum())
        w("Of %d setups: above the random band %d, below %d, inside %d.\n" % (len(d), n_hi, n_lo, len(d) - n_hi - n_lo))
    w("### Parts A and B separately per setup and timeframe (counts of setups outside the band)\n")
    rows = []
    for tf in ("H1", "H4", "D1"):
        for pt in ("A", "B"):
            d = p1_pick(p1, "tf_setup", pt, tf=tf)
            rows.append({"tf": tf, "part": pt, "setups": len(d), "above_band": int((d["share_right_real"] > d["share_right_rand_hi"]).sum()),
                         "below_band": int((d["share_right_real"] < d["share_right_rand_lo"]).sum()), "mean_diff_pp": 100 * d["share_right_diff"].mean()})
    w(md(pd.DataFrame(rows)))
    w("Per setup x timeframe x class x part: `tables/part1_levels.csv.gz` (level `cell`); all three filters: every level.\n")
    ci = p1_pick(p1, "cell", "all")
    w("Cells (class x timeframe) with a complete real and random result: %d; real share above / below the random band: %d / %d.\n" % (
        len(ci), int((ci["share_right_real"] > ci["share_right_rand_hi"]).sum()), int((ci["share_right_real"] < ci["share_right_rand_lo"]).sum())))
    # ------------------------------------------------------------------ part 2
    w("## Part 2: wider stops and no stop (counted)\n")
    w("Same entries, R on the variant's own risk (decision 3). Filter none, parts A and B together unless stated. `n_zero`, `win%_zero`, `meanR_zero` = the same variant at zero cost; `worst_R` = the single worst trade (R of its own risk).\n")
    allsel = pd.Series(True, index=cmp_.index)
    fx = cmp_["group"].str.startswith("fx_")
    for label, sel in [("all timeframes and cells", allsel), ("H1 all cells", cmp_["tf"] == "H1"), ("H1 forex (fx_cross, fx_major_minor)", (cmp_["tf"] == "H1") & fx),
                       ("H4 all cells", cmp_["tf"] == "H4"), ("D1 all cells", cmp_["tf"] == "D1")]:
        w("### %s\n" % label)
        w(md(pooled_variants(cmp_, sel, "all")))
    w("### Parts A and B separately, all timeframes and cells pooled, filter none\n")
    for part in ("A", "B"):
        t = pooled_variants(cmp_, allsel, part)
        t.insert(0, "part", part)
        w(md(t[["part", "variant", "n", "win%", "avgWin", "avgLoss", "meanR_net", "meanR_zero"]]))
    w("### With the setup's trend filter (all timeframes and cells)\n")
    w(md(pooled_variants(cmp_, allsel, "all", "trend")))
    w("### Mean R net per setup and variant (filter none, all timeframes and cells, parts A and B; `n_E1` = base trades)\n")
    w(md(per_setup_variant(cmp_, allsel, "net")))
    w("### Mean R at zero cost per setup and variant (same)\n")
    w(md(per_setup_variant(cmp_, allsel, "zero")))
    w("### H1 forex: mean R net per setup and variant (filter none)\n")
    w(md(per_setup_variant(cmp_, (cmp_["tf"] == "H1") & fx, "net")))
    w("### Variant positions still open at the next base entry (decision 1)\n")
    o = ov.groupby("variant", as_index=False)[["n_base_trades", "n_overlap_next_entry"]].sum()
    o["share%"] = 100 * o["n_overlap_next_entry"] / o["n_base_trades"]
    w(md(o.set_index("variant").reindex(VARS).reset_index()))
    w("Counts are over all filters (the three filters of a setup share trades).\n")
    w("### Pooled mean R of the variant definitions by timeframe, filter and part (trade-weighted over cells and setups; net)\n")
    rows = []
    v = wide[wide["exit"] != "E1"]
    for (tf, f, ex), d in v.groupby(["tf", "filter", "exit"], sort=True):
        nA, nB = d["n_A"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        rows.append({"tf": tf, "filter": f, "variant": ex, "defs": len(d), "n_A": int(nA.sum()), "mean_R_A": (nA * d["mean_r_A"].fillna(0)).sum() / max(nA.sum(), 1),
                     "n_B": int(nB.sum()), "mean_R_B": (nB * d["mean_r_B"].fillna(0)).sum() / max(nB.sum(), 1), "defs_mean_R_pos_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()),
                     "passed_A": int(d["pass_A"].sum())})
    w(md(pd.DataFrame(rows)))
    w("## Data-end selection (found after the first run; post-run diagnostic on this run's logged trades, not counted)\n")
    w("Decision 5 kept a variant trade that exits before the data ends and dropped one still open at the end. For wide-stop and no-stop variants that keeps the quick winners among "
      "trades entered in the last 64 bars of an instrument and drops the rest. `diag_complete_window.py` re-evaluates the SAME logged trades of this run (raw files) on the population whose "
      "whole 64-bar window lies inside the data (the population of part 1), with the same statistics code and survivor rule. Tables `tables/diag_cw_*.csv` (footer: run %s, marked post-run diagnostic). "
      "The run's own rule was NOT changed after seeing results; the lead decides whether the complete-window population becomes a new logged run.\n" % run_id)
    w(md(dg))
    pg = rd("diag_cw_pooled.csv").groupby(["exit", "part"], as_index=False).sum(numeric_only=True)
    pg["incomplete_window_share%"] = 100 * pg["n_incomplete_window"] / pg["n_kept"]
    pg["meanR_kept"] = pg["sum_r_kept"] / pg["n_kept"]
    pg["meanR_complete_window"] = pg["sum_r_complete"] / pg["n_complete"]
    pg["meanR_incomplete_window_trades"] = pg["sum_r_incomplete_window"] / pg["n_incomplete_window"].where(pg["n_incomplete_window"] > 0)
    pg["exit"] = pd.Categorical(pg["exit"], VARS)
    pg = pg.sort_values(["exit", "part"])
    w("Net, all filters, all timeframes and cells pooled (R of own risk):\n")
    w(md(pg[["exit", "part", "n_kept", "n_incomplete_window", "incomplete_window_share%", "meanR_kept", "meanR_complete_window", "meanR_incomplete_window_trades"]]))
    dp = rd("diag_cw_partA_passers.csv")
    w("Part-A passers on the complete-window population that are survivors or have a positive part B:\n")
    w(md(dp[dp["survivor"] | (dp["mean_r_B"] > 0)][["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "survivor"]]))
    w("## Skipped and dropped units\n")
    w("%d entries (24-hour share copies excluded by D-034, instruments without a qualifying year, cells dropped); full list `tables/skipped_units.csv`. Cells used: %d, instruments: %d. "
      "Part-1 random slots without an eligible bar: %d of %d trades summed over the 20 sets.\n" % (len(skipped), len(cells), int(cells["n_instruments"].sum()),
                                                                                              int(p1s[p1s["set"] > 0]["n_random_slots_without_eligible_bar"].sum()), int(p1s[p1s["set"] > 0]["n_trades"].sum())))
    w("## Figures\n")
    w("`figures/mean_r_by_variant.png`, `figures/stopped_then_right.png` (footer: run ID, data hash, date range, cost model).\n")
    w(TAIL.replace("RUNID", run_id))
    (HERE / "findings.md").write_text("\n".join(L))
    print("written findings.md")


if __name__ == "__main__":
    main()
