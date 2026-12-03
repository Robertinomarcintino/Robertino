# -*- coding: utf-8 -*-
"""Broken-bar rerun of search stage 2 (programme s3l): published runs vs rerun for the three cells. Reads tables only; writes
tables/bb_compare_stage2.csv (one row per mechanism and cell), tables/bb_changes_stage2.csv and findings_bb.md.

Stage 2 (3b) defines no part-A pass rule and no survivor rule for its mechanisms. The columns below are descriptive flags fixed here,
before the rerun tables were read, and a change in any of them is listed:
  M2 (definition = cell x side): pos_A = mean R in A > 0; pos_AB = mean R > 0 in A and in B; t2_AB = monthly-sum t >= 2 in A and in B
     (missing t counts as not met).
  M4 (definition = yardstick x cell): pos_A / pos_AB as M2 on the 'both' leg of m4_parts; beats_y0 = percentile against the
     random-entry reference >= 95; below_y0 = <= 5.
  M3 (definition = track x timeframe x side x selection x group; the model is fitted on the whole pool of the track and timeframe):
     rule_B = the stage-1 part-B rule as quoted in the stage-2 findings: mean R > 0, weekly t >= 2, share of instruments positive >= 0.6.
Counts in the summary: tested = definitions, passed_A = pos_A (M3: n/a), survivors = flag of the strictest kind (M2 t2_AB, M4 beats_y0 and
pos_AB, M3 rule_B).
    python research/p3_search2/bb_compare_stage2.py --rerun-dir research/p3_search2/bb
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_search2 import bbrerun as BB  # noqa: E402

CELLS = BB.CELLS_BB


def rd(d, name):
    p = Path(d) / "tables" / name
    return BB.read_table(p), BB.run_of(p), p


def wmean(x, w):
    d = pd.DataFrame({"x": x, "w": w}).dropna()
    d = d[d["w"] > 0]
    return float((d["x"] * d["w"]).sum() / d["w"].sum()) if len(d) else np.nan


def m2_units(df):
    a = df[df["part"] == "A"].set_index(["tf", "track", "group", "side"])
    b = df[df["part"] == "B"].set_index(["tf", "track", "group", "side"])
    u = a[["n", "mean_r", "t_sums", "pct_mean_r"]].join(b[["n", "mean_r", "t_sums", "pct_mean_r"]], lsuffix="_A", rsuffix="_B").reset_index()
    u["pos_A"] = u["mean_r_A"] > 0
    u["pos_AB"] = (u["mean_r_A"] > 0) & (u["mean_r_B"] > 0)
    u["t2_AB"] = (u["t_sums_A"] >= 2) & (u["t_sums_B"] >= 2)
    u["unit"] = u["side"]
    return u


def m4_units(yd, parts):
    pa = parts[(parts["leg"] == "both")]
    a = pa[pa["part"] == "A"].set_index(["yardstick", "tf", "track", "group"])
    b = pa[pa["part"] == "B"].set_index(["yardstick", "tf", "track", "group"])
    u = a[["n", "mean_r"]].join(b[["n", "mean_r"]], lsuffix="_A", rsuffix="_B")
    u = u.join(yd[yd["leg"] == "both"].set_index(["yardstick", "tf", "track", "group"])[["n_trades", "mean_r", "percentile_vs_y0"]].rename(
        columns={"mean_r": "mean_r_all"})).reset_index()
    u["pos_A"] = u["mean_r_A"] > 0
    u["pos_AB"] = (u["mean_r_A"] > 0) & (u["mean_r_B"] > 0)
    u["beats_y0"] = u["percentile_vs_y0"] >= 95
    u["below_y0"] = u["percentile_vs_y0"] <= 5
    u["unit"] = u["yardstick"]
    return u


def m3_units(df):
    u = df.copy()
    u["rule_B"] = (u["mean_r_B"] > 0) & (u["t_B"] >= 2) & (u["share_pos_B"] >= 0.6)
    u["unit"] = u["side"] + "/" + u["selection"] + "/" + u["group"]
    return u


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun-dir", default=str(HERE / "bb"))
    ap.add_argument("--pub-dir", default=str(HERE))
    a = ap.parse_args(argv)
    ck = ["tf", "track", "group"]
    out_s, out_c, runs = [], [], {}
    # ---------------- M2
    (p2, rp, _), (n2, rn, nf2) = rd(a.pub_dir, "m2_results.csv"), rd(a.rerun_dir, "m2_results.csv")
    runs["M2"] = (rp, rn)
    up, un = m2_units(p2), m2_units(n2)
    # ---------------- M4
    (p4, r4p, _), (n4, r4n, nf4) = rd(a.pub_dir, "m4_yardsticks.csv"), rd(a.rerun_dir, "m4_yardsticks.csv")
    pp4, pn4 = rd(a.pub_dir, "m4_parts.csv")[0], rd(a.rerun_dir, "m4_parts.csv")[0]
    runs["M4"] = (r4p, r4n)
    u4p, u4n = m4_units(p4, pp4), m4_units(n4, pn4)
    # ---------------- M3
    (p3, r3p, _), (n3, r3n, nf3) = rd(a.pub_dir, "m3_results.csv"), rd(a.rerun_dir, "m3_results.csv")
    runs["M3"] = (r3p, r3n)
    u3p, u3n = m3_units(p3), m3_units(n3)

    def cell_of(u, cell):
        return u[(u.tf == cell[0]) & (u.track == cell[1]) & (u.group == cell[2])]

    def add(mech, cell, unit_key, up_, un_, flags, a_stat, b_stat, flag_cols, label):
        sp, sn = cell_of(up_, cell), cell_of(un_, cell)
        row = {"stage": "stage2", "mechanism": mech, "scope": label, "tf": cell[0], "track": cell[1], "group": cell[2],
               "published_run": runs[mech][0], "rerun": runs[mech][1]}
        for lab, s in (("published", sp), ("rerun", sn)):
            row[lab + "_tested"] = int(len(s))
            for k, c in flag_cols.items():
                row[lab + "_" + k] = int(s[c].sum()) if c else np.nan
            row[lab + "_pooled_mean_r_A"] = wmean(s[a_stat[0]], s[a_stat[1]]) if a_stat else np.nan
            row[lab + "_pooled_mean_r_B"] = wmean(s[b_stat[0]], s[b_stat[1]]) if b_stat else np.nan
        out_s.append(row)
        m = sp.merge(sn, on=unit_key, how="outer", suffixes=("_pub", "_new"), indicator="merge_side")
        for r in m.to_dict("records"):
            side = r["merge_side"]
            chg = side != "both" or any(bool(r.get(f + "_pub")) != bool(r.get(f + "_new")) for f in flags)
            if not chg:
                continue
            o = {"stage": "stage2", "mechanism": mech, "tf": cell[0], "track": cell[1], "group": cell[2], "published_run": runs[mech][0],
                 "rerun": runs[mech][1], "presence": {"both": "both", "left_only": "published only", "right_only": "rerun only"}[side]}
            for k in unit_key:
                o[k] = r[k]
            for f in flags:
                o["published_" + f], o["rerun_" + f] = r.get(f + "_pub"), r.get(f + "_new")
            for s_ in stat_cols[mech]:
                o["published_" + s_], o["rerun_" + s_] = r.get(s_ + "_pub"), r.get(s_ + "_new")
            out_c.append(o)

    stat_cols = {"M2": ["n_A", "mean_r_A", "t_sums_A", "n_B", "mean_r_B", "t_sums_B"],
                 "M4": ["n_A", "mean_r_A", "n_B", "mean_r_B", "n_trades", "mean_r_all", "percentile_vs_y0"],
                 "M3": ["n_B_selected", "mean_r_B", "t_B", "share_pos_B", "base_mean_r_B", "excess_r_B"]}
    for cell in CELLS:
        if cell[0] == "D1":
            add("M2", cell, ["side"], up, un, ["pos_A", "pos_AB", "t2_AB"], ("mean_r_A", "n_A"), ("mean_r_B", "n_B"),
                {"pos_A": "pos_A", "pos_AB": "pos_AB", "t2_AB": "t2_AB"}, "cell")
        add("M4", cell, ["yardstick"], u4p, u4n, ["pos_A", "pos_AB", "beats_y0", "below_y0"], ("mean_r_A", "n_A"), ("mean_r_B", "n_B"),
            {"pos_A": "pos_A", "pos_AB": "pos_AB", "beats_y0": "beats_y0", "below_y0": "below_y0"}, "cell")
        # M3: the cell's own group rows, then the pool's ALL rows (the model is fitted on the pool)
        add("M3", cell, ["unit"], u3p.rename(columns={}), u3n, ["rule_B"], None, ("mean_r_B", "n_B_selected"),
            {"rule_B": "rule_B"}, "group rows of the pool model")
        pool = (cell[0], cell[1], "ALL")
        add("M3", pool, ["unit"], u3p, u3n, ["rule_B"], None, ("mean_r_B", "n_B_selected"), {"rule_B": "rule_B"}, "pool ALL rows (model of %s %s)" % (cell[0], cell[1]))
    summ, chg = pd.DataFrame(out_s), pd.DataFrame(out_c)
    summ["scope"] = summ["scope"].where(summ["group"] != "ALL", summ["scope"])
    foot = ("# rerun %s (M2), %s (M3), %s (M4) vs published %s, %s, %s | data %s | cost model cm-mt5-0.1 | D-046 | cells D1 long:fx_major_minor, "
            "D1 recent:share_us, H4 recent:share_us (M3: the pools D1 long, D1 recent, H4 recent) | pooled mean R = observation-weighted, net of costs; "
            "M3 rows are part B only (A is in sample)") % (runs["M2"][1], runs["M3"][1], runs["M4"][1], runs["M2"][0], runs["M3"][0],
                                                          runs["M4"][0], BB.footer_line(nf2).split("|")[1].split()[1])
    BB.write_csv_with_footer(summ, HERE / "tables" / "bb_compare_stage2.csv", foot)
    BB.write_csv_with_footer(chg, HERE / "tables" / "bb_changes_stage2.csv", foot)
    # ---- findings_bb.md (every number from the tables above and the runs' own tables)
    sm = summ.copy()
    sm["cell"] = sm["tf"] + " " + sm["track"] + ":" + sm["group"]
    flagcols = {"M2": ["tested", "pos_A", "pos_AB", "t2_AB", "pooled_mean_r_A", "pooled_mean_r_B"],
                "M4": ["tested", "pos_A", "pos_AB", "beats_y0", "below_y0", "pooled_mean_r_A", "pooled_mean_r_B"],
                "M3": ["tested", "rule_B", "pooled_mean_r_B"]}
    md = ["# Search stage 2 (programme 3b), broken-bar rerun (3l, D-046)", "",
          "Rerun runs: M2 %s, M3 %s, M4 %s; published: M2 %s, M3 %s, M4 %s. M1 (H1 cells only) has no cell among the three and was not rerun "
          "(the runner reported 'no selected cell')." % (runs["M2"][1], runs["M3"][1], runs["M4"][1], runs["M2"][0], runs["M3"][0], runs["M4"][0]), "",
          "Footers of the rerun tables: " + " / ".join(BB.footer_line(x).replace("# ", "", 1) for x in (nf2, nf3, nf4)), "",
          "Command: `run_stage2.py --cells <three cells> --out research/p3_search2/bb --bb`; the cell filter is a pure selection (seed keys of the "
          "random sets are the positions in the unfiltered cell list, M3 is run on the whole pool of each track and timeframe that contains a "
          "named cell, because its model is fitted across the pool: pools D1 long, D1 recent, H4 recent; M3 for H4 long is not rerun). "
          "Stage 2 defines no part-A pass rule or survivor rule; the flags below are descriptive and were fixed in `bb_compare_stage2.py` before "
          "the rerun tables were read (see its docstring). Pooled mean R = observation-weighted mean of the definitions' mean R, net of costs "
          "(M3: part B of the selected events only; the in-sample part A of M3 is not comparable and is not pooled).", ""]
    for mech, title in (("M2", "M2 turn of the month (D1 cells only)"), ("M4", "M4 yardsticks Y1-Y4"), ("M3", "M3 pooled boosted-tree models")):
        x = sm[sm["mechanism"] == mech]
        md += ["## " + title, "", BB.md_table(x, ["cell", "scope"] + ["published_" + c for c in flagcols[mech]] + ["rerun_" + c for c in flagcols[mech]]), ""]
    md += ["## Definitions whose flags changed", "",
           "%d definition(s): full statistics of both runs in `tables/bb_changes_stage2.csv`." % len(chg), ""]
    if len(chg):
        keep = [c for c in chg.columns if c in ("mechanism", "tf", "track", "group", "unit", "presence", "published_rule_B", "rerun_rule_B",
                                                "published_n_B_selected", "rerun_n_B_selected", "published_mean_r_B", "rerun_mean_r_B",
                                                "published_t_B", "rerun_t_B", "published_share_pos_B", "rerun_share_pos_B")]
        md += [BB.md_table(chg, keep), ""]
    pa, pn = u3p[(u3p.tf == "D1") & (u3p.track == "long") & (u3p.group == "ALL")], u3n[(u3n.tf == "D1") & (u3n.track == "long") & (u3n.group == "ALL")]
    mm = pa.merge(pn, on=["side", "selection"], suffixes=("_pub", "_new"))
    md += ["## M3, D1 long pool (all groups together), part B", "",
           BB.md_table(mm, ["side", "selection", "n_B_selected_pub", "n_B_selected_new", "mean_r_B_pub", "mean_r_B_new", "t_B_pub", "t_B_new",
                            "share_pos_B_pub", "share_pos_B_new", "rule_B_pub", "rule_B_new"]), "",
           "Rule B = mean R above 0, weekly t of 2 or more, 60% of instruments positive. Neither run meets it at pool level; the rerun's long top-2% "
           "selection is closer (t and share of instruments positive in the table) than the published run's best."]
    (HERE / "findings_bb.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(summ.T.to_string())
    print("changes:", len(chg))
    return summ, chg, runs, foot, (nf2, nf3, nf4)


if __name__ == "__main__":
    main()
