# -*- coding: utf-8 -*-
"""Writes findings.md of stage 3i from the logged tables (tables/*). Every number comes from those tables."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

T = HERE / "tables"
rd = lambda n: pd.read_csv(T / n, comment="#")          # noqa: E731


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


def setup_table(cmp_, sel, part="all", filt="none"):
    d = cmp_[sel & (cmp_["part"] == part) & (cmp_["filter"] == filt)]
    g = d.groupby(["setup", "kind"], as_index=False)[["n", "n_win", "sum_win", "n_loss", "sum_loss", "sum_r"]].sum()
    rows = []
    for s in sorted(g["setup"].unique(), key=order):
        r = {"setup": s}
        for kind, tag in (("original_net", "orig"), ("original_zero", "orig0"), ("mirror_net", "mir"), ("mirror_zero", "mir0")):
            x = g[(g["setup"] == s) & (g["kind"] == kind)]
            if not len(x) or x["n"].iloc[0] == 0:
                r.update({tag + "_n": 0})
                continue
            x = x.iloc[0]
            r[tag + "_n"] = int(x["n"])
            r[tag + "_win%"] = 100.0 * x["n_win"] / x["n"]
            if tag.startswith("mir"):
                r[tag + "_avgWin"] = x["sum_win"] / x["n_win"] if x["n_win"] else np.nan
                r[tag + "_avgLoss"] = x["sum_loss"] / x["n_loss"] if x["n_loss"] else np.nan
            r[tag + "_meanR"] = x["sum_r"] / x["n"]
        rows.append(r)
    cols = ["setup", "orig_n", "orig_win%", "orig_meanR", "orig0_n", "orig0_win%", "orig0_meanR", "mir_n", "mir_win%", "mir_avgWin", "mir_avgLoss", "mir_meanR",
            "mir0_n", "mir0_win%", "mir0_avgWin", "mir0_avgLoss", "mir0_meanR"]
    df = pd.DataFrame(rows)
    return df.reindex(columns=cols)


def total_row(cmp_, sel, part="all", filt="none"):
    d = cmp_[sel & (cmp_["part"] == part) & (cmp_["filter"] == filt)]
    g = d.groupby("kind")[["n", "n_win", "sum_win", "n_loss", "sum_loss", "sum_r"]].sum()
    r = {}
    for kind, tag in (("original_net", "orig"), ("original_zero", "orig0"), ("mirror_net", "mir"), ("mirror_zero", "mir0")):
        x = g.loc[kind]
        r[tag + "_n"] = int(x["n"])
        r[tag + "_win%"] = 100.0 * x["n_win"] / x["n"]
        if tag.startswith("mir"):
            r[tag + "_avgWin"] = x["sum_win"] / x["n_win"]
            r[tag + "_avgLoss"] = x["sum_loss"] / x["n_loss"]
        r[tag + "_meanR"] = x["sum_r"] / x["n"]
    return {"setup": "ALL", **r}


TAIL = """## Numbered decisions (the programme text left these open; most literal reading, nothing tuned after results)

1. **Mirror levels.** From the original's nominal fill Fo and its distance D = max(raw stop distance, 0.5 A): original stop = Fo -+ D, original target = Fo +- 2 D; mirror stop = original target,
   mirror target = original stop. Fo for a market entry is the original's own fill (ask open for a long original, bid open for a short one), for limit and stop entries the order price. The levels
   are fixed prices and do not move with the mirror's own fill.
2. **Bid and ask.** The mirror fills and exits on its own side: mirror short at the bid (open), stop when the ask high (high + spread) reaches the stop, target when the ask low reaches the target,
   time exit at close + spread; mirror long at the ask (open + spread), stop when the bid low reaches the stop, target when the bid high reaches the target, time exit at the bid close. The mirror
   therefore starts the spread away from the level its stop and target were computed from (original ask fill against mirror bid fill and the reverse).
3. **R on the mirror's own risk** = P&L / (distance from the mirror's own fill to its stop), net of the commission divided by the same distance. This is the original's 2 R distance plus or minus the spread. If a gap
   fills the mirror beyond its stop the nominal 2 D is the divisor (counted in the kernel as `wrong`, rare).
4. **The original's cap and floor decide which signals exist.** The cap (raw distance more than 4 A, tested at signal time for pending orders and at the open for market entries) and the floor (0.5 A) are applied exactly
   as for the original. The original's D-035 hour test applies to the mirror's market entry and to its pending-order fills. The original does not have to fill for the mirror to exist: a mirror order is its own order.
5. **Pending orders.** Original limit -> mirror stop entry at the same price on the opposite side; original stop entry -> mirror limit at the same price; both keep the original's expiry and cancel level. A mirror stop entry
   follows the stage-3f stop rules (a bar that opens beyond the price fills at the open) and a mirror limit the limit rules. In the fill bar of a pending mirror order the target does not count (the stop does), as for the original.
6. **Standing orders (I9, I10, I13).** Each bar's pair of stop orders becomes a pair of limit orders (sell limit at the original buy-stop price, buy limit at the original sell-stop price), one-cancels-other. If both mirror limits
   would fill in the same bar, the first row (the mirror of the original long) fills. Distance for I9 and I10 is the original's fixed 2 A.
7. **Exit.** Stop, target, at most 64 bars from the mirror's own entry bar (the E1 limit); stop before target in one bar. A gap through the target fills the target at the target price (as for every target in this programme);
   a gap through the stop fills at the open.
8. **Definitions** = setup x filter (none, the original's trend filter, on H1 also trend + session), one exit. The trend filter is the original's: the mirror is traded when the ORIGINAL signal passes it, so the mirror trades against the trend.
   S7, S8, S10 follow the cell rules of section 3c. 1555 definition x cell are counted toward N.
9. **Original comparison.** The "original" columns are the original E1 definitions of the same setup and filter, simulated again in this run on the same bars, signals, costs and one-position rule (stage-3f kernel, identical to the stage-3 kernel on market and limit entries);
   zero cost = spread 0 and commission 0 in a second simulation of the same run (not counted, no registry rows). The tables below pool the discovery data (parts A and B together) by summing trades; part-A and part-B results of every
   definition are in `tables/definitions.csv.gz` and `tables/compare_original_mirror.csv.gz`.
10. **Random benchmark** (only for part-A passers): random entries at random bars with the real side mix, the mirror's own stop and target distances in A (drawn together from the real trades), 64 bars, same costs.
11. **Registry.** `reports/registry_stage3i.csv.gz`: one row per definition x cell. One summary row `MIRROR-S3I:RUNID` with n_trades = the definition count, appended in one write at the end of the run.
"""


def main():
    hdr = open(T / "counts.csv").readline().lstrip("# ").strip()
    run_id = hdr.split()[1]
    wide, counts, surv, pb = rd("definitions.csv.gz"), rd("counts.csv"), rd("survivors.csv"), rd("partA_passers_benchmark.csv")
    cmp_, skipped, summ = rd("compare_original_mirror.csv.gz"), rd("skipped_units.csv"), rd("setup_summary.csv")
    cells = rd("cells.csv")
    a = counts[counts["scope"] == "all"].iloc[0]
    L = []
    w = L.append
    w("# Stage 3i: mirror trades, the opposite of every setup (programme v1.12 section 3i)\n")
    w("Run `%s`. Every number comes from the tables in `tables/` of this run (footer: %s). Discovery data only (parts A and B); nothing of test or vault is touched.\n" % (run_id, hdr))
    w("## Short answer\n")
    w("* **%d definition x cell tested, %d passed part A, %d survivors** (chance would give about %.2f passers in A and %.4f survivors)." % (
        a["tested"], a["passed_A"], a["survivors"], a["expected_passed_A_by_chance"], a["expected_survivors_by_chance"]))
    tot = total_row(cmp_, np.ones(len(cmp_), bool))
    w("* All setups, all cells, filter none, parts A and B together: original E1 wins %.1f%% with mean R %.4f net (%.4f at zero cost); the mirror wins %.1f%% with mean R %.4f net (%.4f at zero cost), "
      "average win %.3f R, average loss %.3f R (own risk)." % (tot["orig_win%"], tot["orig_meanR"], tot["orig0_meanR"], tot["mir_win%"], tot["mir_meanR"], tot["mir0_meanR"], tot["mir_avgWin"], tot["mir_avgLoss"]))
    w("")
    w("## Counts\n")
    w(md(counts[counts["scope"].isin(["all", "tf=H1", "tf=H4", "tf=D1"])][["scope", "tested", "passed_A", "survivors", "expected_passed_A_by_chance", "expected_survivors_by_chance", "defs_with_no_trade"]]))
    w("### Survivors\n")
    w(md(surv[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B"]]) if len(surv) else "No survivors.\n")
    w("### Part-A passers against the random benchmark\n")
    w(md(pb) if len(pb) else "No definition passed part A.\n")
    best = wide[wide["n_A"].fillna(0) >= np.where(wide["tf"] == "D1", 60, 200)].sort_values("t_weekly_A", ascending=False).head(10)
    w("### The ten highest part-A t-values among definitions with enough trades (for the record, not selected)\n")
    w(md(best[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "pass_A", "pass_B"]]))
    w("### Pooled mean R of the mirror definitions by filter and timeframe (trade-weighted over cells and setups; net)\n")
    rows = []
    for (tf, f), d in wide.groupby(["tf", "filter"], sort=True):
        nA, nB = d["n_A"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        rows.append({"tf": tf, "filter": f, "defs": len(d), "n_A": int(nA.sum()), "mean_R_A": (nA * d["mean_r_A"].fillna(0)).sum() / nA.sum(), "n_B": int(nB.sum()),
                     "mean_R_B": (nB * d["mean_r_B"].fillna(0)).sum() / nB.sum(), "defs_mean_R_positive_in_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()),
                     "passed_A": int(d["pass_A"].sum())})
    w(md(pd.DataFrame(rows)))
    w("## Original against mirror, per setup (filter none; parts A and B together)\n")
    w("Columns: `orig_*` = original E1 net of costs, `orig0_*` = original at zero cost; `mir_*` = mirror net, `mir0_*` = mirror at zero cost; `n` trades, `win%` win rate, "
      "`avgWin` / `avgLoss` average winning / losing trade in R of its own risk, `meanR` mean R. Pooled by summing trades over the cells of the group.\n")
    fx = cmp_["group"].str.startswith("fx_")
    groups = [("H1 forex (fx_cross and fx_major_minor)", (cmp_["tf"] == "H1") & fx), ("H1 all cells", cmp_["tf"] == "H1"), ("H4 all cells", cmp_["tf"] == "H4"),
              ("D1 all cells", cmp_["tf"] == "D1"), ("all timeframes and cells", pd.Series(True, index=cmp_.index))]
    for label, sel in groups:
        w("### %s\n" % label)
        t = setup_table(cmp_, sel)
        t = pd.concat([t, pd.DataFrame([total_row(cmp_, sel)])], ignore_index=True)
        w(md(t))
    w("### H1 forex with the original's trend filter (mirror traded against the trend)\n")
    sel = (cmp_["tf"] == "H1") & fx
    t = setup_table(cmp_, sel, filt="trend")
    w(md(pd.concat([t, pd.DataFrame([total_row(cmp_, sel, filt="trend")])], ignore_index=True)))
    w("### Part A and part B separately, all cells, filter none (mean R net, trade-weighted)\n")
    rows = []
    for part in ("A", "B"):
        for kind in ("original_net", "mirror_net", "original_zero", "mirror_zero"):
            d = cmp_[(cmp_["part"] == part) & (cmp_["filter"] == "none") & (cmp_["kind"] == kind)]
            rows.append({"part": part, "kind": kind, "n": int(d["n"].sum()), "win%": 100 * d["n_win"].sum() / d["n"].sum(), "mean_R": d["sum_r"].sum() / d["n"].sum()})
    w(md(pd.DataFrame(rows)))
    w("## Skipped and dropped units\n")
    w("%d entries (24-hour share copies excluded by D-034, instruments without a qualifying year, cells dropped); full list `tables/skipped_units.csv`. Cells used: %d, instruments: %d.\n" % (
        len(skipped), len(cells), int(cells["n_instruments"].sum())))
    w("## Figures\n")
    w("`figures/mean_r_by_setup.png` (footer: run ID, data hash, date range, cost model).\n")
    w(TAIL.replace("RUNID", run_id))
    (HERE / "findings.md").write_text("\n".join(L))
    print("written findings.md")


if __name__ == "__main__":
    main()
