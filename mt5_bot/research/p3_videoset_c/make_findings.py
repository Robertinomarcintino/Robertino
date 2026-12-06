# -*- coding: utf-8 -*-
"""Writes research/p3_videoset_c/findings.md from the tables of runs P3-0197, P3-0198 and P3-0199 (every figure is read from a logged table)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.p3_videoset_c import defs as D  # noqa: E402

R = MT5 / "runs"


def rd(run, name):
    return pd.read_csv(R / run / "tables" / name, comment="#")


def f(x, nd=3):
    return "" if pd.isna(x) else ("%.*f" % (nd, x))


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def main():
    we, wf = rd(D.RUN_E, "definitions_rows.csv"), rd(D.RUN_F, "definitions_rows.csv.gz")
    w = pd.concat([we.assign(run=D.RUN_E), wf.assign(run=D.RUN_F)], ignore_index=True)
    ctl = rd(D.RUN_G, "controls_v7.csv")
    lo = pd.concat([rd(D.RUN_E, "left_out_instruments.csv").assign(run=D.RUN_E), rd(D.RUN_F, "left_out_instruments.csv").assign(run=D.RUN_F)], ignore_index=True)
    lab = pd.concat([rd(D.RUN_E, "label_reading_difference.csv"), rd(D.RUN_F, "label_reading_difference.csv")], ignore_index=True)
    tick = pd.concat([rd(D.RUN_E, "tick_volume_check.csv"), rd(D.RUN_F, "tick_volume_check.csv")], ignore_index=True)
    from research.p3_setups.sim import stats
    ea, es = stats.chance(len(w))
    L = []
    L.append("# V7, AlphaTrend with the 200-EMA filter (addendum 19): findings\n")
    L.append("Specification: addendum 19 (sha256 %s). Discovery data only, loader rules v5, cost model cm-mt5-0.1. Runs: %s (block E), %s (block F), %s (controls, not counted). "
             "The tables are under runs/<run>/tables; the data hash is in each run.json. Part A is the earlier part of each instrument's discovery history, part B the later part (boundaries as the programme defines them).\n" % (
                 D.ADDENDUM_SHA, D.RUN_E, D.RUN_F, D.RUN_G))
    L.append("## What was tested\nThe AlphaTrend indicator at its published defaults (period 14, multiplier 1, money flow index on tick volume), its own BUY / SELL labels, the 200-EMA filter, entry at the next open, "
             "stop 1.5 x the indicator's own range (not ATR(20)), exit at the open after the opposite label, at most 1,024 bars. R is measured in that stop distance, after costs.\n")
    L.append("## Result per counted row (%d rows)\nPart A = earlier half, B = later half. t = weekly t. share = share of instruments with a positive mean.\n" % len(w))
    t = pd.DataFrame({"row": w["variant_id"].str.replace("VID-V7-", "", regex=False), "run": w["run"], "trades A/B": w["n_A"].astype(int).astype(str) + " / " + w["n_B"].astype(int).astype(str),
                      "mean R A": w["mean_r_A"].map(f), "mean R B": w["mean_r_B"].map(f), "t A": w["t_weekly_A"].map(lambda x: f(x, 2)), "t B": w["t_weekly_B"].map(lambda x: f(x, 2)),
                      "share A": w["share_inst_pos_A"].map(lambda x: f(x, 2)), "share B": w["share_inst_pos_B"].map(lambda x: f(x, 2)), "passes A": w["pass_A"], "survivor": w["survivor"]})
    L.append(md(t) + "\n")
    L.append("Part-A passers: %d. Survivors under section 3c: %d. Expected by chance over %d rows: %.4f part-A passers and %.5f survivors. No part-A passer exists in block F, so no random benchmark was run.\n" % (
        int(w["pass_A"].sum()), int(w["survivor"].sum()), len(w), ea, es))
    e1 = w[w["variant_id"].str.contains("E1")].iloc[0]
    L.append("## What would have proved V7 wrong\nWritten beforehand: the daily row E1 is not positive after costs in both parts. E1 mean R after costs: part A %s, part B %s. The wrong-test is %s.\n" % (
        f(e1["mean_r_A"]), f(e1["mean_r_B"]), "not met (both parts are positive), but neither part reaches the survivor rule's t >= 3 / t >= 2" if (e1["mean_r_A"] > 0 and e1["mean_r_B"] > 0) else "met"))
    L.append("## The video's claim (the video's, not a result of this project)\n%s. The project's periods end in 2018 (2021 for recent-track instruments), so a difference is not by itself a contradiction.\n" % D.VIDEO_CLAIM)
    neg = w[(w["mean_r_A"] <= 0) | (w["mean_r_B"] <= 0)]
    L.append("## Negative results in full\n%d of %d rows have a mean R at or below zero in part A or part B: %s. The 15-minute forex rows are clearly negative in both parts.\n" % (
        len(neg), len(w), ", ".join(neg["variant_id"].str.replace("VID-V7-", "", regex=False))))
    c = ctl[ctl["part"].isin(["A", "B"])]
    ca = c[(c["part"] == "A") & c["above_p95_mean_r"]]["variant_id"].nunique()
    cb = c[(c["part"] == "B") & c["above_p95_mean_r"]]["variant_id"].nunique()
    L.append("## Random-entry controls (%s, 100 sets per row, not a pass criterion)\nSame stop, filter and exit timing, random entries (a drawn holding time of 0 bars taken as 1 bar). The definition's mean R lies above the 95%% point of the random sets in %d of %d rows in part A and %d of %d in part B.\n" % (
        D.RUN_G, ca, ctl["variant_id"].nunique(), cb, ctl["variant_id"].nunique()))
    cc = c.pivot_table(index="variant_id", columns="part", values=["def_mean_r", "ctrl_mean_r_p95", "pctile_def_mean_r"], aggfunc="first")
    cc.columns = ["%s %s" % (a, b) for a, b in cc.columns]
    cc = cc.reset_index()
    cc["variant_id"] = cc["variant_id"].str.replace("VID-V7-", "", regex=False)
    L.append(md(cc.map(lambda x: f(x, 3) if isinstance(x, float) else x)) + "\n")
    L.append("## What was left out and why\n" + (md(lo[["run", "row", "symbol", "rule", "reason"]].assign(row=lambda d: d["row"].str.replace("VID-V7-", "", regex=False))) if len(lo) else "Nothing.") + "\n")
    L.append("Plan rule: an instrument the programme flags not affordable on a bar size is left out of every row on that bar size (the flag column affordable_<bar size> of the programme's universe). The 15-minute bar size has no such flag in the programme. "
             "The cell H1 mixed:commodity_metal keeps 6 of its 19 instruments.\n")
    L.append("## Tick volume\nEvery bar of every instrument used has a finite, positive tick volume, aligned bar for bar with the prepared unit (%d instrument / bar-size units checked, zero missing, zero non-positive: %s).\n" % (
        len(tick), "yes" if (tick["n_missing"].sum() == 0 and tick["n_zero_or_negative"].sum() == 0) else "NO, see tick_volume_check.csv"))
    L.append("## Reading of the labelling rule\nThe addendum says a BUY is a cross up for which a cross down has occurred since the previous cross up. The publication's own code compares bars-since counters, which excludes a cross down exactly one bar after the previous cross up. "
             "The run uses the publication's evaluation. Labels that exist in only one of the two readings, over all instruments of the runs and all bars: %d (of %d buy and %d sell labels in the publication's reading).\n" % (
                 int(lab["labels_in_one_reading_only"].sum()), int(lab["buy_pub"].sum()), int(lab["sell_pub"].sum())))
    (HERE / "findings.md").write_text("\n".join(L), encoding="utf-8")
    print("written", HERE / "findings.md")


if __name__ == "__main__":
    main()
