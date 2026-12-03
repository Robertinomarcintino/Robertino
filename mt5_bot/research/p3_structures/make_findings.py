# -*- coding: utf-8 -*-
"""Writes findings.md of stage 3g from the tables of the logged runs (nothing is computed from anywhere else).

    python research/p3_structures/make_findings.py [--tables DIR] [--out FILE]
Reads, for each part present, tables/s3g_<part>_{definitions,family,counts,account,skips_by_reason,skipped_units,failed_definitions,cells}."""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_setups.sim import stats  # noqa: E402
from research.p3_structures import defs as DF  # noqa: E402
from research.p3_structures import strategies as S  # noqa: E402

RUN_DECISIONS = [
    "Parts A and B: the stage-1 boundary of each cell (s1_cells.csv); an episode belongs to the part of its FIRST FILL. The account runs once over the whole discovery period, so the part A and part B figures are two views of the same run (an episode that opens in part A may close after the boundary; the account, drawdown and financing figures cover the whole period).",
    "Statistics per definition x cell and part: n, mean R, win rate, profit factor, weekly t of the weekly sums of R (ISO week of the first fill, at least 10 weeks) and the share of instruments with a positive sum of R, exactly as stage 3 (`research/p3_setups/sim/stats.py`). Survivor rule of s3c on episodes: part A mean R > 0, t >= 3, n >= 200 (D1: 60), share of instruments positive >= 0.60; part B mean R > 0, t >= 2, n >= 60 (D1: 30), share >= 0.60. Expected by chance: tested x 0.00135 for part A, then x 0.023 for survivors.",
    "'Tested' counts every definition x cell, also those with no episode. Definitions that failed to run (none expected) are listed in the failed table, never quoted.",
    "A skipped instrument (no specification, no conversion series, no history, 24-hour copy of a share in the same cell, cell below 5 instruments) is left out and listed in the skipped-units table; nothing is repaired. An instrument is run on an account only together with the other instruments of its cell.",
    "'Skipped by the 4% rule' = fills declined because the total open risk would exceed 4% of equity (or the 0.5% episode cap); 'skipped by margin' = fills declined because the margin check failed. Both are counted per declined bar (events) and per run of consecutive declined bars on one instrument (runs, the better proxy for episodes). A fill below the minimum volume (0.01 lot) is declined and counted separately; it is NOT rounded up to the minimum.",
    "Worst-case exit of an episode: at least one ticket was closed by its stop ('sl') or by the margin stop-out. For X0a and X0b (no stop) only the margin stop-out and the end of the data can end an episode at a loss on their own.",
    "Largest floating loss (Q3) = the lowest value of (equity - balance) seen at a bar close while at least one Q3 episode was open, in USD and as a share of the balance.",
    "Net result, maximum drawdown and time under water come from the daily marked-to-market equity of the account (start 10,000 USD, dated the day before the first snapshot); time under water = calendar days from a peak to the day equity is back at or above it (or to the last day).",
    "The numba cache of the shared research folder was seen returning wrong values of `levels._node` when several processes wrote to it (twin-series test failing only in the full suite, fixed by a private cache directory); all runs of this stage use a private cache directory (NUMBA_CACHE_DIR=/tmp/p3_structures_numba). Level arrays of other agents' runs made with the shared cache are not checked here.",
    "At most 2 worker processes; one worker handles one cell (all definitions of the part, one account each). Cells are processed biggest first; the fixed fallback order if a cell could not finish (forex majors/minors, indices, crosses, then the rest) was not needed unless the failed table says otherwise.",
    "Origin O3 (5-day volume node) is computed with the plain-python body of `levels._nodes_by_day` (`.py_func`), which gives identical values to the compiled one on real bars. Reason: the compiled `levels._node` returned wrong, run-dependent values in a process that had earlier run the stage-3 random-benchmark tests (`test_p3_setups_sim.py`: the random-benchmark and runner-end-to-end tests), which made the twin-series no-look-ahead test of Q3-O3-X0a fail in the full suite. It was not a look-ahead of the origin (the test passes alone, with a fresh cache and, after this change, in the full suite); the cause of the compiled function's state (suspected memory corruption by a numba kernel of the benchmark) was not found and should be looked at by whoever owns `p3_setups/sim/randbench.py` and `levels.py`.",
    "Memory: definitions of a cell run one after the other, everything of a definition is released before the next, each worker's address space is capped (4 GB) so that a runaway definition would be listed as failed instead of being killed. Peak resident memory per definition is in the account table (`peak_rss_gb`). The out-of-memory kill of run P3-0042 could not be reproduced (all 32 Q3 definitions on each H1 cell, alone, peaked at about 1.2 GB); P3-0042 is marked failed and never quoted.",
    "Account-size variant (programme v1.11, Q2 and Q3): the share of first fills declined for minimum volume of a definition x cell in the 10,000 USD run = declined runs of consecutive bars (`skip_min_volume_runs`) / (declined runs + episodes started). Definitions x cells with a share of at least 0.9 are run again on 100,000 USD, all else equal, named with the suffix `-100k`, counted toward N, with their own registry rows. R per episode does not depend on the account size. A `-100k` survivor is not a candidate for a 10,000 USD account. The share for every definition x cell is in the `selection` table.",
    "No random-order benchmark and no vault or test data are used in this stage; part A passers are reported with their statistics only.",
]


def read(tables, name):
    p = tables / name
    if not p.exists():
        return None, None
    with open(p, "r", encoding="utf-8") if p.suffix != ".gz" else __import__("gzip").open(p, "rt", encoding="utf-8") as f:
        footer = f.readline().strip().lstrip("# ")
    return pd.read_csv(p, comment="#"), footer


def f3(x):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else "%.3f" % x


def f2(x):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else "%.2f" % x


def i0(x):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else "%d" % round(x)


def md(df, cols, fmt):
    head = "| " + " | ".join(cols) + " |\n|" + "|".join("---" for _ in cols) + "|\n"
    rows = []
    for r in df.itertuples(index=False):
        rows.append("| " + " | ".join(fmt.get(c, str)(getattr(r, c)) if True else "" for c in cols) + " |")
    return head + "\n".join(rows) + "\n"


def definition_id(variant_id, tf):
    return variant_id.split("-%s:" % tf, 1)[0]


TAGMAP = {"Q1": ("Q1", ""), "Q2": ("Q2", ""), "Q3": ("Q3", ""), "Q2_100k": ("Q2", "-100k"), "Q3_100k": ("Q3", "-100k"),
          "Q2r": ("Q2", "-r1"), "Q2r_100k": ("Q2", "-r1-100k"), "Q3c": ("Q3c", ""), "Q3c_100k": ("Q3c", "-100k"),
          "Q5": ("Q5", ""), "Q5_100k": ("Q5", "-100k"), "Q7": ("Q7", ""), "Q7_100k": ("Q7", "-100k")}


def section(tag, tables):
    part, sfx = TAGMAP[tag]
    big = tag.endswith("_100k")
    de, foot = read(tables, "s3g_%s_definitions.csv.gz" % tag)
    if de is None:
        return "## %s\n\nNot run%s.\n" % (tag, " (no definition x cell reached the 90% rule, or not run yet)" if big else " yet"), None
    fam, _ = read(tables, "s3g_%s_family.csv" % tag)
    cnt, _ = read(tables, "s3g_%s_counts.csv" % tag)
    acc, _ = read(tables, "s3g_%s_account.csv" % tag)
    skl, _ = read(tables, "s3g_%s_skips_by_reason.csv" % tag)
    sku, _ = read(tables, "s3g_%s_skipped_units.csv" % tag)
    fail, _ = read(tables, "s3g_%s_failed_definitions.csv" % tag)
    cells, _ = read(tables, "s3g_%s_cells.csv" % tag)
    run_id = re.match(r"run (\S+)", foot).group(1)
    de["definition"] = [definition_id(v, t) for v, t in zip(de["variant_id"], de["tf"])]
    out = ["## %s: run %s\n" % (tag, run_id), "Run footer: `%s`\n" % foot]
    if big:
        out.append("**ACCOUNT OF 100,000 USD.** These are the definitions of %s that were run again in the cells where at least 90%% of the first fills were declined for minimum volume on the 10,000 USD account (programme v1.11). A `-100k` survivor is NOT a candidate for a 10,000 USD account (PLAN.md section 2). Each of them counts toward N.\n" % part)
    texts = {d["id"] + sfx: d["text"] for d in DF.definitions(part)}
    # ------------------------------------------------------------------ counts
    allrow = cnt[cnt["scope"] == "all"].iloc[0]
    out.append("### Tested, passed A, survivors, expected by chance\n")
    out.append("%d definitions x cells tested (%d definitions on %d cells); passed part A: %d; survivors (A and B): %d. By chance alone "
               "we would expect %.2f passing A and %.4f surviving. Definitions x cells with no episode at all: %d.\n" % (
                   allrow["tested"], de["definition"].nunique(), len(cells), allrow["passed_A"],
                   allrow["survivors"], allrow["expected_passed_A_by_chance"], allrow["expected_survivors_by_chance"], allrow["defs_with_no_trade"]))
    cc = cnt[cnt["scope"].str.startswith("tf=") & ~cnt["scope"].str.contains("setup")][["scope", "tested", "passed_A", "survivors",
                                                                                          "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"]]
    out.append(md(cc, list(cc.columns), {"expected_passed_A_by_chance": f2, "expected_survivors_by_chance": lambda x: "%.4f" % x}))
    g = de.groupby(["tf", "filter"]).agg(tested=("variant_id", "size"), passed_A=("pass_A", "sum"), survivors=("survivor", "sum"),
                                          no_episode=("n_all", lambda s: int((s.fillna(0) == 0).sum()))).reset_index()
    lab = {"Q1": "trigger", "Q2": "base", "Q3": "origin", "Q3c": "origin", "Q5": "base", "Q7": "trigger"}[part]
    g = g.rename(columns={"filter": lab})
    out.append("\nBy %s and timeframe:\n" % lab)
    out.append(md(g, list(g.columns), {}))
    pa = de[de["pass_A"]]
    if len(pa):
        out.append("\nPart A passers (every one, with its part B result):\n")
        t = pa[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "pass_B", "survivor"]]
        out.append(md(t, list(t.columns), {"mean_r_A": f3, "t_weekly_A": f2, "share_inst_pos_A": f2, "mean_r_B": f3, "t_weekly_B": f2, "n_A": i0, "n_B": i0}))
    else:
        out.append("\nNo definition x cell passed part A.\n")
    sv = de[de["survivor"]]
    if len(sv):
        out.append("\nSURVIVORS (exact definitions):\n")
        for r in sv.itertuples(index=False):
            out.append("- `%s`: %s. Cell %s %s. Part A: n %s, mean R %s, t %s; part B: n %s, mean R %s, t %s.\n" % (
                r.variant_id, texts[r.definition], r.tf, r.cell, i0(r.n_A), f3(r.mean_r_A), f2(r.t_weekly_A), i0(r.n_B), f3(r.mean_r_B), f2(r.t_weekly_B)))
    else:
        out.append("\nNo survivors. This is a negative result and is reported as such.\n")
    # ------------------------------------------------------------------ family table
    out.append("\n### Per definition, pooled over the cells (episodes, win rate, average win and loss in R, mean R, profit factor)\n")
    out.append("Each definition's episodes of all its cells are pooled. R = net result of the episode after spread, commission and financing divided by the planned risk (decision 8).\n\n")
    w = fam.pivot(index="definition", columns="part")
    w.columns = ["%s_%s" % (a, b) for a, b in w.columns]
    w = w.reset_index()
    order = [d["id"] + sfx for d in DF.definitions(part)]
    w["o"] = [order.index(x) if x in order else 99 for x in w["definition"]]
    w = w.sort_values("o")
    cols = ["definition", "episodes_A", "win_rate_A", "avg_win_r_A", "avg_loss_r_A", "mean_r_A", "profit_factor_A",
            "episodes_B", "win_rate_B", "avg_win_r_B", "avg_loss_r_B", "mean_r_B", "profit_factor_B"]
    fm = {c: f3 for c in cols[1:]}
    fm["episodes_A"] = i0
    fm["episodes_B"] = i0
    out.append(md(w, cols, fm))
    # ------------------------------------------------------------------ account view
    out.append("\n### Account view per definition (each cell has its own account of 10,000 USD; the table sums or takes the worst over the cells)\n")
    acc["definition"] = [definition_id(v, t) for v, t in zip(acc["variant_id"], acc["tf"])]
    gg = acc.groupby(["definition", "tf"], sort=False).agg(
        cells=("cell", "size"), episodes=("n_episodes", "sum"), net_usd_sum=("net_usd", "sum"), max_dd_pct_worst=("max_dd_pct", "max"),
        longest_underwater_days=("longest_underwater_days", "max"), worst_episode_pct=("worst_episode_pct", "min"), stop_outs=("stop_outs", "sum"),
        financing_paid_usd=("financing_paid_usd", "sum"), skipped_4pct_rule=("skipped_4pct_rule", "sum"), skipped_4pct_rule_runs=("skipped_4pct_rule_runs", "sum"),
        skipped_margin=("skipped_margin", "sum"), skipped_margin_runs=("skipped_margin_runs", "sum"),
        skipped_min_volume=("skipped_min_volume", "sum"), skipped_min_volume_runs=("skipped_min_volume_runs", "sum"),
        data_end=("n_data_end", "sum")).reset_index()
    gg["o"] = [order.index(x) if x in order else 99 for x in gg["definition"]]
    gg = gg.sort_values(["tf", "o"])
    cols = ["definition", "tf", "cells", "episodes", "net_usd_sum", "max_dd_pct_worst", "longest_underwater_days", "worst_episode_pct", "stop_outs",
            "financing_paid_usd", "skipped_4pct_rule_runs", "skipped_margin_runs", "skipped_min_volume_runs", "data_end"]
    out.append(md(gg, cols, {"episodes": i0, "net_usd_sum": f2, "max_dd_pct_worst": f2, "worst_episode_pct": f2, "financing_paid_usd": f2,
                             "longest_underwater_days": i0, "stop_outs": i0, "skipped_4pct_rule_runs": i0, "skipped_margin_runs": i0,
                             "skipped_min_volume_runs": i0, "data_end": i0, "cells": i0}))
    out.append("\n`skipped_*_runs` = runs of consecutive declined bars on one instrument (episodes that could not start or add); event counts per bar are in the account table. `data_end` = episodes still open at the end of the data, closed at the last close and flagged.\n")
    # ------------------------------------------------------------------ structure specific
    if part == "Q1":
        fx = de[de["cell"].str.contains("fx")]
        fa = acc[acc["cell"].str.contains("fx")]
        out.append("\n**Reading note.** In the forex cells equity fell so far in part A that most later first fills were declined for minimum volume, so part B rests on few episodes. From the tables: over the %d forex definitions x cells the median number of episodes is %s in part A and %s in part B; the median final equity of those accounts is %s USD (start 10,000, lowest %s) and the median number of fills declined for minimum volume is %s (runs of consecutive bars: %s). Read part B of the forex cells with that in mind.\n" % (
            len(fx), i0(fx["n_A"].median()), i0(fx["n_B"].median()), i0(fa["final_equity"].median()), i0(fa["final_equity"].min()),
            i0(fx["skipped_min_volume"].median()), i0(fx["skipped_min_volume_runs"].median())))
        a2 = acc.copy()
        a2["both"] = a2["share_both_stopped"].fillna(0) * a2["n_episodes"]
        a2["bothl"] = a2["share_both_loss"].fillna(0) * a2["n_episodes"]
        s = a2.groupby("definition", sort=False).agg(episodes=("n_episodes", "sum"), both=("both", "sum"), bothl=("bothl", "sum")).reset_index()
        s["share_both_stopped"] = s["both"] / s["episodes"].where(s["episodes"] > 0)
        s["share_both_ended_at_a_loss"] = s["bothl"] / s["episodes"].where(s["episodes"] > 0)
        out.append("\n### Q1: share of episodes in which both legs were stopped\n")
        out.append(md(s[["definition", "episodes", "share_both_stopped", "share_both_ended_at_a_loss"]],
                      ["definition", "episodes", "share_both_stopped", "share_both_ended_at_a_loss"],
                      {"episodes": i0, "share_both_stopped": f3, "share_both_ended_at_a_loss": f3}))
    if part == "Q2":
        out.append("\n### Q2: with and without adds (pooled over cells, per base and timeframe)\n")
        out.append("`g0.5` and `g1` add every 0.5 A or 1 A at 0.125% per unit (up to 4 units); `noadd0.125` and `noadd0.5` are the same base entry without adds at 0.125% and 0.5% risk.\n\n")
        fam2 = fam.copy()
        t = de.groupby(["definition", "tf"]).apply(lambda d: pd.Series({
            "episodes": d["n_all"].sum(), "mean_r_A_weighted": (d["mean_r_A"].fillna(0) * d["n_A"].fillna(0)).sum() / max(d["n_A"].fillna(0).sum(), 1),
            "mean_r_B_weighted": (d["mean_r_B"].fillna(0) * d["n_B"].fillna(0)).sum() / max(d["n_B"].fillna(0).sum(), 1),
            "n_A": d["n_A"].sum(), "n_B": d["n_B"].sum()}), include_groups=False).reset_index()
        t = t.merge(gg[["definition", "tf", "net_usd_sum", "max_dd_pct_worst", "worst_episode_pct", "financing_paid_usd"]], on=["definition", "tf"])
        t["base"] = t["definition"].str.split("-").str[1]
        t["variant"] = t["definition"].str.split("-").str[2]
        t = t.sort_values(["tf", "base", "variant"])
        cols = ["base", "tf", "variant", "n_A", "mean_r_A_weighted", "n_B", "mean_r_B_weighted", "net_usd_sum", "max_dd_pct_worst", "worst_episode_pct", "financing_paid_usd"]
        out.append(md(t, cols, {"n_A": i0, "n_B": i0, "mean_r_A_weighted": f3, "mean_r_B_weighted": f3, "net_usd_sum": f2, "max_dd_pct_worst": f2,
                                "worst_episode_pct": f2, "financing_paid_usd": f2}))
        out.append("\nMean R is episode-weighted over the cells. Mean R is measured in units of each variant's own first-unit risk, so the 0.5% no-add variant and the 0.125% variants are not directly comparable per R; compare net result and drawdown, which are in USD and percent of the account.\n")
    if part in ("Q3", "Q3c"):
        a3 = acc.copy()
        for col in ("skipped_8_episode_cap_events", "skipped_8_episode_cap_runs", "rungs_declined_margin"):
            if col not in a3.columns:
                a3[col] = np.nan                      # P3-0056 / P3-0061 (Q3c) wrote no such column: shown empty, never as 0
        a3["worst"] = a3["share_worst_exit"].fillna(0) * a3["n_episodes"]
        s = a3.groupby("definition", sort=False).agg(episodes=("n_episodes", "sum"), worst=("worst", "sum"),
                                                      stopout_episodes=("n_stopout_episodes", "sum"),
                                                      largest_floating_loss_usd=("floor_min_usd", "min"),
                                                      largest_floating_loss_pct_of_balance=("floor_min_pct_of_balance", "min"),
                                                      cap8_events=("skipped_8_episode_cap_events", lambda x: x.sum(min_count=1)), cap8_runs=("skipped_8_episode_cap_runs", lambda x: x.sum(min_count=1)),
                                                      rungs_declined_margin=("rungs_declined_margin", lambda x: x.sum(min_count=1))).reset_index()
        s["share_worst_case_exit"] = s["worst"] / s["episodes"].where(s["episodes"] > 0)
        out.append("\n### Q3: worst-case exits, largest floating loss, skipped first fills\n")
        cols = ["definition", "episodes", "share_worst_case_exit", "stopout_episodes", "largest_floating_loss_usd", "largest_floating_loss_pct_of_balance",
                "cap8_runs", "rungs_declined_margin"]
        out.append(md(s, cols, {"episodes": i0, "share_worst_case_exit": f3, "stopout_episodes": i0, "largest_floating_loss_usd": f2,
                                "largest_floating_loss_pct_of_balance": f2, "cap8_runs": i0, "rungs_declined_margin": i0}))
        s["exit"] = s["definition"].str.split("-").str[3]
        s["worst_n"] = s["share_worst_case_exit"].fillna(0) * s["episodes"]
        sx = s.groupby("exit").agg(episodes=("episodes", "sum"), worst_n=("worst_n", "sum"), largest_floating_loss_usd=("largest_floating_loss_usd", "min"),
                                   largest_floating_loss_pct_of_balance=("largest_floating_loss_pct_of_balance", "min")).reset_index()
        sx["share_worst_case_exit"] = sx["worst_n"] / sx["episodes"].where(sx["episodes"] > 0)
        out.append("\nBy exit rule (all origins and ladders pooled):\n\n" + md(sx, ["exit", "episodes", "share_worst_case_exit", "largest_floating_loss_usd", "largest_floating_loss_pct_of_balance"],
                                                                         {"episodes": i0, "share_worst_case_exit": f3, "largest_floating_loss_usd": f2, "largest_floating_loss_pct_of_balance": f2}))
        out.append("\nThe largest floating loss is the worst over the cells (each cell has its own account).\n")
        out.append("\n**X0a and X0b cannot become candidates under PLAN.md section 2** (no stop: the loss of an episode is not bounded at entry). They are reported for information only.\n")
    if part in ("Q5", "Q7"):
        st, _ = read(tables, "s3g_%s_structure.csv" % tag)
        if st is not None:
            out.append("\n" + structure_tables(part, st, gg, acc, order))
    # ------------------------------------------------------------------ skipped
    out.append("\n### Skipped and failed (every unit)\n")
    if fail is not None and len(fail):
        out.append("Failed definitions x cells (not quoted anywhere):\n\n" + md(fail, list(fail.columns), {}))
    else:
        out.append("No definition x cell failed.\n")
    if sku is not None and len(sku):
        out.append("\nInstruments and cells left out (%d):\n\n" % len(sku) + md(sku, list(sku.columns), {}))
    else:
        out.append("\nNo instrument was left out.\n")
    if skl is not None and len(skl):
        tot = skl.groupby("reason")["count"].sum().reset_index()
        out.append("\nDeclined fills by reason, summed over all definitions x cells (per declined bar; `_runs` = runs of consecutive bars):\n\n" + md(tot, list(tot.columns), {"count": i0}))
    return "\n".join(out) + "\n", run_id



def structure_tables(part, st, gg, acc, order):
    """Q5 / Q7 tables from ``s3g_<tag>_structure.csv`` (episode statistics pooled over the cells of a definition; rows tf = all) and the account table."""
    out = []
    allr = st[st["tf"] == "all"].copy()
    allr["o"] = [order.index(x) if x in order else 99 for x in allr["definition"]]
    allr = allr.sort_values("o")
    parts = allr["definition"].str.split("-")
    if part == "Q5":
        allr["base"], allr["break_even"], allr["adds"] = parts.str[1], parts.str[2].map({"be1": "on", "be0": "off"}), parts.str[3]
        out.append("### Q5: episodes, win rate, average win and loss, mean R in parts A and B (pooled over all cells and timeframes of a definition)\n")
        c = ["base", "break_even", "adds", "episodes", "win_rate", "avg_win_r", "avg_loss_r", "mean_r", "episodes_A", "mean_r_A", "episodes_B", "mean_r_B"]
        out.append(md(allr, c, {"episodes": i0, "episodes_A": i0, "episodes_B": i0, **{k: f3 for k in c if k not in ("base", "break_even", "adds", "episodes", "episodes_A", "episodes_B")}}))
        out.append("\n### Q5: episodes with adds (pooled over all cells and timeframes)\n")
        c = ["base", "break_even", "adds", "episodes_with_adds", "share_with_adds", "adds_total", "mean_r_with_adds", "mean_r_without_adds", "with_adds_lost",
             "share_with_adds_lost", "lost_gap", "lost_time_limit", "lost_data_end", "lost_costs", "lost_unsafe_size", "lost_with_declined_add", "adds_declined_total"]
        a2 = allr[allr["adds"] != "none"]
        out.append(md(a2, c, {"episodes_with_adds": i0, "adds_total": i0, "with_adds_lost": i0, "lost_gap": i0, "lost_time_limit": i0, "lost_data_end": i0, "lost_costs": i0,
                              "lost_unsafe_size": i0, "lost_with_declined_add": i0, "adds_declined_total": i0, "share_with_adds": f3, "mean_r_with_adds": f3,
                              "mean_r_without_adds": f3, "share_with_adds_lost": f3}))
        out.append("\nReasons of the lost episodes with adds (net result below zero), in this order: gap = a stop filled beyond its level; time limit = closed by the 256-bar limit; data end; costs = result before commission and financing at or above zero (spread is inside the fills); unsafe size = result before costs below zero without a gap (only with equal adds). `lost_with_declined_add` = lost episodes in which at least one add was declined (caps, minimum volume, margin, or no safe volume exists).\n")
        # one pivot of mean R per base: no adds / equal / safe, BE on / off, parts A and B
        pv = allr.pivot_table(index=["base", "break_even"], columns="adds", values=["mean_r_A", "mean_r_B", "episodes"], aggfunc="first")
        pv.columns = ["%s_%s" % (a, b) for a, b in pv.columns]
        pv = pv.reset_index()
        c = ["base", "break_even"] + ["%s_%s" % (m, a) for m in ("mean_r_A", "mean_r_B") for a in ("none", "equal", "safe")]
        out.append("\n### Q5: no adds against equal adds against safe adds (mean R per episode, parts A and B)\n")
        out.append(md(pv, c, {k: f3 for k in c[2:]}))
    else:
        allr["trigger"], allr["zone_A"], allr["max_legs"] = parts.str[1], parts.str[2].str[1:], parts.str[3].str[1:]
        out.append("### Q7: episodes, win rate, average win and loss, mean R in parts A and B (pooled over the three H1 cells)\n")
        c = ["trigger", "zone_A", "max_legs", "episodes", "win_rate", "avg_win_r", "avg_loss_r", "mean_r", "episodes_A", "mean_r_A", "episodes_B", "mean_r_B"]
        out.append(md(allr, c, {"episodes": i0, "episodes_A": i0, "episodes_B": i0, **{k: f3 for k in c if k not in ("trigger", "zone_A", "max_legs", "episodes", "episodes_A", "episodes_B")}}))
        out.append("\n### Q7: how baskets ended (share of baskets) and costs against the result before costs\n")
        c = ["trigger", "zone_A", "max_legs", "share_1_legs", "share_2_legs", "share_3_legs", "share_4_legs", "share_target", "share_hard_stop", "share_time", "share_data_end",
             "share_legs_declined", "gross_before_spread_usd", "spread_usd", "financing_usd", "commission_usd", "spread_share_of_gross", "financing_share_of_gross"]
        out.append(md(allr, c, {**{k: f3 for k in c[3:12]}, "gross_before_spread_usd": f2, "spread_usd": f2, "financing_usd": f2, "commission_usd": f2,
                                "spread_share_of_gross": f3, "financing_share_of_gross": f3}))
        out.append("\n`share_k_legs` = baskets with k legs filled (share of all baskets). `share_target` / `share_hard_stop` = baskets closed by a level with a result before commission and financing above zero / at or below zero; `share_time` = closed by the 256-bar limit. `gross_before_spread_usd` = sum over baskets of the result before commission, financing and spread; `spread_share_of_gross` and `financing_share_of_gross` are the paid amounts divided by it (empty when that sum is not positive; the USD amounts are always given).\n")
        a = acc.copy()
        a["definition"] = [definition_id(v, t) for v, t in zip(a["variant_id"], a["tf"])]
        m = a.groupby("definition", sort=False).agg(episodes=("n_episodes", "sum"), margin_max_usd=("margin_max_usd", "max"), margin_max_pct_of_equity=("margin_max_pct_of_equity", "max"),
                                                      split_closes=("split_closes", "sum"), legs_declined_margin=("legs_declined_margin", "sum")).reset_index()
        out.append("\n### Q7: largest margin used (worst over the cells), split closes and legs declined by margin\n")
        out.append(md(m, list(m.columns), {"episodes": i0, "margin_max_usd": f2, "margin_max_pct_of_equity": f2, "split_closes": i0, "legs_declined_margin": i0}))
    return "".join(out) if isinstance(out, str) else "\n".join(out)


# ------------------------------------------------------------------------------------------------ comparisons (programme v1.16 s3l)
def _defn(v, tf, sfx):
    d = definition_id(v, tf)
    return d[: -len(sfx)] if sfx and d.endswith(sfx) else d


def _load(tables, tag, sfx):
    de, foot = read(tables, "s3g_%s_definitions.csv.gz" % tag)
    if de is None:
        return None, None
    de["definition"] = [_defn(v, t, sfx) for v, t in zip(de["variant_id"], de["tf"])]
    return de, re.match(r"run (\S+)", foot).group(1)


def _wmean(d, col, w):
    ww = d[w].fillna(0)
    return float((d[col].fillna(0) * ww).sum() / ww.sum()) if ww.sum() > 0 else float("nan")


D046_CELLS = {("D1", "long:fx_major_minor"), ("D1", "recent:share_us"), ("H4", "recent:share_us")}
COMMODITY_CELLS = {("D1", "long:commodity"), ("D1", "recent:commodity"), ("H4", "recent:commodity")}


def compare_q2(tables, pub_tag, new_tag, new_sfx, title, only=D046_CELLS):
    pub, rp = _load(tables, pub_tag, "-100k" if pub_tag.endswith("100k") else "")
    new, rn = _load(tables, new_tag, new_sfx)
    if pub is None or new is None:
        return "## %s\n\nNot available.\n" % title
    cells_old = set(zip(pub["tf"], pub["cell"])) & set(only)
    out = ["## %s\n" % title, "Published: run %s. Rerun: run %s. Compared: the cells touched by the broken-bar rule D-046 (%s). The commodity cells, whose instrument lists changed because of the metals, are in their own section.\n" % (
        rp, rn, "; ".join("%s %s" % c for c in sorted(only)))]
    new_old = new[[(t, c) in cells_old for t, c in zip(new["tf"], new["cell"])]]
    pub_c = pub[[(t, c) in set(zip(new_old["tf"], new_old["cell"])) for t, c in zip(pub["tf"], pub["cell"])]]
    rows = []
    for (tf, cell), dn in new_old.groupby(["tf", "cell"], sort=False):
        dp = pub_c[(pub_c["tf"] == tf) & (pub_c["cell"] == cell)]
        rows.append({"tf": tf, "cell": cell, "tested_pub": len(dp), "tested_new": len(dn), "passed_A_pub": int(dp["pass_A"].sum()), "passed_A_new": int(dn["pass_A"].sum()),
                     "survivors_pub": int(dp["survivor"].sum()), "survivors_new": int(dn["survivor"].sum()),
                     "episodes_pub": i0(dp["n_all"].sum()), "episodes_new": i0(dn["n_all"].sum())})
    t1 = pd.DataFrame(rows)
    out.append("### Tested, passed A, survivors per cell (published against rerun)\n\n" + md(t1, list(t1.columns), {}))
    tot = {"tested": (len(pub_c), len(new_old)), "passed A": (int(pub_c["pass_A"].sum()), int(new_old["pass_A"].sum())),
           "survivors": (int(pub_c["survivor"].sum()), int(new_old["survivor"].sum()))}
    out.append("\nTotal over the compared cells (published / rerun): " + "; ".join("%s %d / %d" % (k, a, b) for k, (a, b) in tot.items()) + ".\n")
    fam = []
    for dname, dn in new_old.groupby("definition", sort=False):
        dp = pub_c[pub_c["definition"] == dname]
        fam.append({"definition": dname, "mean_r_A_pub": f3(_wmean(dp, "mean_r_A", "n_A")), "mean_r_A_new": f3(_wmean(dn, "mean_r_A", "n_A")),
                    "mean_r_B_pub": f3(_wmean(dp, "mean_r_B", "n_B")), "mean_r_B_new": f3(_wmean(dn, "mean_r_B", "n_B")),
                    "episodes_pub": i0(dp["n_all"].sum()), "episodes_new": i0(dn["n_all"].sum()),
                    "net_usd_pub": f2(dp["net_usd"].sum()), "net_usd_new": f2(dn["net_usd"].sum()),
                    "max_dd_pct_worst_pub": f2(dp["max_dd_pct"].max()), "max_dd_pct_worst_new": f2(dn["max_dd_pct"].max())})
    t2 = pd.DataFrame(fam)
    out.append("\n### Mean R (episode-weighted, parts A and B) and account results per definition over the compared cells\n\n" + md(t2, list(t2.columns), {}))
    ch = new_old.merge(pub_c[["definition", "tf", "cell", "pass_A", "pass_B", "survivor"]], on=["definition", "tf", "cell"], suffixes=("_new", "_pub"))
    chg = ch[(ch["pass_A_new"] != ch["pass_A_pub"]) | (ch["pass_B_new"] != ch["pass_B_pub"]) | (ch["survivor_new"] != ch["survivor_pub"])]
    if len(chg):
        out.append("\n### Definitions whose pass / fail status changed\n\n" + md(chg[["definition", "tf", "cell", "pass_A_pub", "pass_A_new", "pass_B_pub", "pass_B_new", "survivor_pub", "survivor_new"]],
                                                                               ["definition", "tf", "cell", "pass_A_pub", "pass_A_new", "pass_B_pub", "pass_B_new", "survivor_pub", "survivor_new"], {}))
    else:
        out.append("\n### Definitions whose pass / fail status changed\n\nNone: of the %d definitions x cells compared, no pass A, pass B or survivor flag differs between the published run and the rerun.\n" % len(ch))
    return "\n".join(out) + "\n"


def commodity_section(tables):
    """The three commodity cells of the Q2 rerun (metals now run: XAU, XAG, XPT, XPD quoted in USD and the metal crosses) against the same cells of P3-0045."""
    pub, rp = _load(tables, "Q2", "")
    new, rn = _load(tables, "Q2r", "-r1")
    acc_new, _ = read(tables, "s3g_Q2r_account.csv")
    skn, _ = read(tables, "s3g_Q2r_skipped_units.csv")
    cl, _ = read(tables, "s3g_Q2r_cells.csv")
    if pub is None or new is None:
        return "## Metals and commodities in the event simulator\n\nNot available.\n"
    out = ["## Q2 with the metals in the event simulator (new commodity cells), run %s against %s\n" % (rn, rp)]
    out.append("Instruments quoted in USD with a metal base (XAUUSD, XAGUSD, XPTUSD, XPDUSD) need no conversion series, and the metal crosses (XAUEUR, XAUAUD, XAUCHF, XAUGBP, XAUJPY, XAGEUR, XAGAUD) need only the series of their quote currency; margin is taken from the instrument's own price (programme s3l; test `test_metal_quoted_in_usd_has_the_same_margin_and_result_as_a_currency_converted_at_its_own_price`). H4 `recent:commodity` did not run in P3-0045 (fewer than 5 instruments) and runs now.\n")
    cc = cl[[(t, c) in COMMODITY_CELLS for t, c in zip(cl["tf"], cl["cell"])]][["tf", "cell", "n_instruments_run", "instruments"]]
    out.append("Instruments now run in the commodity cells:\n\n" + md(cc, list(cc.columns), {"n_instruments_run": i0}))
    rows = []
    for tf, cell in sorted(COMMODITY_CELLS):
        dn = new[(new["tf"] == tf) & (new["cell"] == cell)]
        dp = pub[(pub["tf"] == tf) & (pub["cell"] == cell)]
        rows.append({"tf": tf, "cell": cell, "tested_pub": len(dp), "tested_new": len(dn), "passed_A_pub": int(dp["pass_A"].sum()), "passed_A_new": int(dn["pass_A"].sum()),
                     "survivors_pub": int(dp["survivor"].sum()), "survivors_new": int(dn["survivor"].sum()), "episodes_pub": i0(dp["n_all"].sum()), "episodes_new": i0(dn["n_all"].sum())})
    t1 = pd.DataFrame(rows)
    out.append("\n### Tested, passed A, survivors per commodity cell (published run against rerun)\n\n" + md(t1, list(t1.columns), {}))
    nn = new[[(t, c) in COMMODITY_CELLS for t, c in zip(new["tf"], new["cell"])]]
    fam = []
    for dname, dn in nn.groupby("definition", sort=False):
        fam.append({"definition": dname, "episodes": i0(dn["n_all"].sum()), "mean_r_A": f3(_wmean(dn, "mean_r_A", "n_A")), "episodes_A": i0(dn["n_A"].sum()),
                    "mean_r_B": f3(_wmean(dn, "mean_r_B", "n_B")), "episodes_B": i0(dn["n_B"].sum()), "net_usd_sum": f2(dn["net_usd"].sum()), "max_dd_pct_worst": f2(dn["max_dd_pct"].max())})
    t2 = pd.DataFrame(fam)
    out.append("\n### Results of the rerun in the commodity cells, per definition (episode-weighted mean R, accounts summed over the three cells)\n\n" + md(t2, list(t2.columns), {}))
    if skn is not None and len(skn):
        sk = skn[~skn["error"].str.contains("D-034")]
        out.append("\n### Instruments still left out of the rerun (excluding 24-hour share copies, D-034)\n\n" + md(sk, list(sk.columns), {}))
    return "\n".join(out) + "\n"


def pool_exit(tables, tag, sfx, exits):
    de, rid = _load(tables, tag, sfx)
    fam, _ = read(tables, "s3g_%s_family.csv" % tag)
    acc, _ = read(tables, "s3g_%s_account.csv" % tag)
    if de is None:
        return []
    acc["definition"] = [_defn(v, t, sfx) for v, t in zip(acc["variant_id"], acc["tf"])]
    fam = fam.copy()
    fam["definition"] = [x[: -len(sfx)] if sfx and x.endswith(sfx) else x for x in fam["definition"]]
    rows = []
    for ex in exits:
        key = lambda d: d.split("-")[3] == ex          # noqa: E731
        d = de[[key(x) for x in de["definition"]]]
        a = acc[[key(x) for x in acc["definition"]]]
        fm = fam[[key(x) for x in fam["definition"]]]
        r = {"run": rid, "exit": ex, "definitions_x_cells": len(d), "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum())}
        for p in ("A", "B"):
            f = fm[fm["part"] == p]
            n, wr = f["episodes"], f["win_rate"].fillna(0)
            r["episodes_" + p] = n.sum()
            r["win_rate_" + p] = (n * wr).sum() / n.sum() if n.sum() else np.nan
            nw, nl = (n * wr), (n * (1 - wr))
            r["avg_win_r_" + p] = (nw * f["avg_win_r"].fillna(0)).sum() / nw.sum() if nw.sum() else np.nan
            r["avg_loss_r_" + p] = (nl * f["avg_loss_r"].fillna(0)).sum() / nl.sum() if nl.sum() else np.nan
            r["mean_r_" + p] = _wmean(d, "mean_r_" + p, "n_" + p)
        r["share_ending_at_stop"] = float((a["share_worst_exit"].fillna(0) * a["n_episodes"]).sum() / a["n_episodes"].sum()) if a["n_episodes"].sum() else np.nan
        r["net_usd_sum"] = a["net_usd"].sum()
        r["max_dd_pct_worst"] = a["max_dd_pct"].max()
        r["longest_underwater_days"] = a["longest_underwater_days"].max()
        r["worst_episode_pct"] = a["worst_episode_pct"].min()
        r["stop_outs"] = a["stop_outs"].sum()
        r["financing_paid_usd"] = a["financing_paid_usd"].sum()
        r["largest_floating_loss_usd"] = a["floor_min_usd"].min()
        r["largest_floating_loss_pct"] = a["floor_min_pct_of_balance"].min()
        rows.append(r)
    return rows


def compare_q3c(tables):
    out = ["## Q3 corrected ladder stop: X1c / X2c next to X0a, X1, X2\n"]
    for big, (pub_tag, new_tag) in (("10,000 USD", ("Q3", "Q3c")), ("100,000 USD", ("Q3_100k", "Q3c_100k"))):
        sf = "-100k" if big.startswith("100") else ""
        rows = pool_exit(tables, pub_tag, sf, ("X0a", "X1", "X2")) + pool_exit(tables, new_tag, sf, ("X1c", "X2c"))
        if not rows:
            out.append("### %s\n\nNot run.\n" % big)
            continue
        t = pd.DataFrame(rows)
        out.append("### %s account (pooled over origins, ladders and cells; the figures of X0a, X1, X2 are those of the published run in column `run`)\n" % big)
        c1 = ["run", "exit", "definitions_x_cells", "passed_A", "survivors", "episodes_A", "win_rate_A", "avg_win_r_A", "avg_loss_r_A", "mean_r_A",
              "episodes_B", "win_rate_B", "avg_win_r_B", "avg_loss_r_B", "mean_r_B"]
        c2 = ["run", "exit", "share_ending_at_stop", "net_usd_sum", "max_dd_pct_worst", "longest_underwater_days", "worst_episode_pct", "stop_outs",
              "financing_paid_usd", "largest_floating_loss_usd", "largest_floating_loss_pct"]
        fm = {c: f3 for c in c1[5:]} | {"episodes_A": i0, "episodes_B": i0, "share_ending_at_stop": f3, "net_usd_sum": f2, "max_dd_pct_worst": f2,
                                         "longest_underwater_days": i0, "worst_episode_pct": f2, "stop_outs": i0, "financing_paid_usd": f2,
                                         "largest_floating_loss_usd": f2, "largest_floating_loss_pct": f2}
        out.append(md(t, c1, fm) + "\n" + md(t, c2, fm))
    out.append("\nIn X1 and X2 the rungs follow the moving origin while the stop is fixed at the first fill, so a stopped episode can lose more than the planned 1 R (published: `Q3` section, P3-0046 lead note). In X1c and X2c the ladder is frozen at the first fill; the unit tests show the bound (loss of a stopped episode at most planned risk plus costs and gap slippage on a series without gaps). `share_ending_at_stop` = episodes with at least one ticket closed by its stop or by the margin stop-out.\n")
    return "\n".join(out) + "\n"


RUN_DECISIONS_2 = [
    "Programme v1.16 s3l, rerun of Q2 (P3-0059, 10,000 USD, suffix -r1) and its 100,000 USD step. The first 100,000 USD step (P3-0060) ran 0 of the 10 definitions the rule selected, because the rerun suffix was stripped from the ids twice; it is marked superseded (run.json), its summary row was removed from registry.csv (it had 0 definitions, no detail rows), the bug is fixed and tested and the step was run again as P3-0068 (10 definitions, rule v1.11 applied to the table of P3-0059). P3-0059 and P3-0068 are different runs (different accounts), neither duplicates the other.",
    "Metals (I-021): instruments with a metal base (XAU, XAG, XPT, XPD) get their margin from the instrument's own price (`event_sim.METAL_BASES`); for USD-quoted ones no conversion series is needed. The metal crosses (XAUEUR, XAUAUD, XAUCHF, XAUGBP, XAUJPY, XAGEUR, XAGAUD) are included too (programme: 'the Q2 units skipped for no USD pair is defined are run as written'): their profit currency still needs its own series, and the margin in ounces is valued at the cross price converted with that series. This goes one step beyond the wording 'quoted in USD' and is recorded as such. HK50 still cannot run (no HKD series in discovery).",
    "Q5 first full run P3-0072 is superseded (run.json, registry rows removed): 46 of its 458 definition x cell failed (all H4, all with adds, 'engine episodes without a strategy record'). Cause: an add order sent at a Friday close waited for the session and filled after the first unit had been stopped at the Monday open gap, which opened an episode the strategy did not record. Fix: an add is declined when no position is open (counter add_skip_stopped_out, counted in the declined adds), test test_q5_an_add_queued_while_the_position_is_stopped_at_the_next_open_gap_is_declined_not_filled_as_an_unrecorded_episode. The run was repeated unchanged as P3-0075 (504 definition x cell, 0 failed). The metal crosses are included in the metal rule.",
    "The rerun D-046 is on for every unit (asserted in `data.prepare_cell`: `df.attrs['broken_bar_rule'] == 'D-046'`, run aborts otherwise).",
    "Reruns are compared with the published figures on the same definitions and cells; the definition ids of a rerun carry the suffix -r1 (a changed data rule is a new variant) and each rerun definition counts toward N again.",
    "Q3 corrected ladder (X1c / X2c, P3-0056 at 10,000 USD, P3-0061 at 100,000 USD for the definitions with at least 90% of first fills declined for minimum volume): the whole ladder is frozen at the first fill, including the rungs that have not filled yet; the target still follows the origin each bar; planned risk unchanged (14 Ad per unit set).",
]


def build_followups(tables):
    parts = ["# Follow-ups of programme section 3l (v1.16) and structure pyramid / recovery hedge (section 3m, v1.17)\n",
             "## Numbered decisions, continued\n"]
    dec = RUN_DECISIONS_2 + S.DECISIONS_Q5Q7
    parts += ["%d. %s\n" % (35 + k, t) for k, t in enumerate(dec)]
    runs = {}
    for p in ("Q2r", "Q2r_100k", "Q3c", "Q3c_100k", "Q5", "Q5_100k", "Q7", "Q7_100k"):
        s_, rid = section(p, tables)
        parts.append(s_)
        runs[p] = rid
    parts.append(compare_q2(tables, "Q2", "Q2r", "-r1", "Q2 rerun (D-046 cells) against P3-0045"))
    parts.append(compare_q2(tables, "Q2_100k", "Q2r_100k", "-r1-100k", "Q2 rerun, 100,000 USD variant, against P3-0048"))
    parts.append(commodity_section(tables))
    parts.append(compare_q3c(tables))
    return "\n".join(parts), runs


MARKER = "# Follow-ups of programme section 3l (v1.16)"


def main(argv=None):
    """Appends the follow-up sections to findings.md (everything before the marker line is kept as it is); re-running replaces the follow-ups only."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default=str(HERE / "tables"))
    ap.add_argument("--out", default=str(HERE / "findings.md"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    old = out.read_text(encoding="utf-8")
    k = old.find(MARKER)
    base = old[:k].rstrip("\n") + "\n\n" if k >= 0 else old.rstrip("\n") + "\n\n"
    text, runs = build_followups(Path(a.tables))
    head = "Runs of the follow-up sections: " + ", ".join("%s = %s" % (p, r or "not run") for p, r in runs.items()) + ".\n\n"
    text = text.replace("\n## Numbered decisions, continued", "\n" + head + "## Numbered decisions, continued", 1)
    out.write_text(base + text, encoding="utf-8", newline="\n")
    print("written", out)
    return str(out)


if __name__ == "__main__":
    main()
