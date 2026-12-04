# -*- coding: utf-8 -*-
"""Stage 2 (M2, M3, M4) rerun on cleaned data against the published runs, for the open cells. Uses the flag definitions of research/p3_search2/bb_compare_stage2.py
(descriptive, fixed there before any rerun table was read; stage 2 has no part-A pass rule or survivor rule). Writes research/p3_rerun/tables/rr_compare_s2.csv and rr_changes_s2.csv."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parent
sys.path.insert(0, str(RES.parent))
from research.p3_search2 import bb_compare_stage2 as B2  # noqa: E402
from research.p3_search2 import bbrerun as BB  # noqa: E402

OPEN = [("D1", "long", "index"), ("D1", "recent", "share_us"), ("H4", "recent", "share_us")]
PUB, NEW = RES / "p3_search2", HERE / "out" / "s2"


def main():
    runs, out_s, out_c = {}, [], []
    (p2, rp, _), (n2, rn, _) = B2.rd(PUB, "m2_results.csv"), B2.rd(NEW, "m2_results.csv")
    runs["M2"] = (rp, rn)
    up, un = B2.m2_units(p2), B2.m2_units(n2)
    (p4, a, _), (n4, b, _) = B2.rd(PUB, "m4_yardsticks.csv"), B2.rd(NEW, "m4_yardsticks.csv")
    runs["M4"] = (a, b)
    u4p, u4n = B2.m4_units(p4, B2.rd(PUB, "m4_parts.csv")[0]), B2.m4_units(n4, B2.rd(NEW, "m4_parts.csv")[0])
    (p3, a, _), (n3, b, _) = B2.rd(PUB, "m3_results.csv"), B2.rd(NEW, "m3_results.csv")
    runs["M3"] = (a, b)
    u3p, u3n = B2.m3_units(p3), B2.m3_units(n3)
    stat_cols = {"M2": ["n_A", "mean_r_A", "t_sums_A", "n_B", "mean_r_B", "t_sums_B"],
                 "M4": ["n_A", "mean_r_A", "n_B", "mean_r_B", "n_trades", "mean_r_all", "percentile_vs_y0"],
                 "M3": ["n_B_selected", "mean_r_B", "t_B", "share_pos_B", "base_mean_r_B", "excess_r_B"]}

    def cell_of(u, c):
        return u[(u.tf == c[0]) & (u.track == c[1]) & (u.group == c[2])]

    def add(mech, cell, key, up_, un_, flags, a_stat, b_stat, label):
        sp, sn = cell_of(up_, cell), cell_of(un_, cell)
        row = {"stage": "s2", "mechanism": mech, "scope": label, "tf": cell[0], "track": cell[1], "group": cell[2], "published_run": runs[mech][0], "rerun": runs[mech][1]}
        for lab, s in (("published", sp), ("rerun", sn)):
            row[lab + "_tested"] = int(len(s))
            for f in flags:
                row["%s_%s" % (lab, f)] = int(s[f].sum())
            row[lab + "_pooled_mean_r_A"] = B2.wmean(s[a_stat[0]], s[a_stat[1]]) if a_stat else np.nan
            row[lab + "_pooled_mean_r_B"] = B2.wmean(s[b_stat[0]], s[b_stat[1]]) if b_stat else np.nan
        m = sp.merge(sn, on=key, how="outer", suffixes=("_pub", "_new"), indicator="mside")
        both = m[m["mside"] == "both"]
        for col in ("mean_r_B", "mean_r_A"):
            if col + "_pub" in both:
                d = (both[col + "_new"].fillna(0) - both[col + "_pub"].fillna(0)).abs()
                row["max_abs_d_%s" % col] = float(d.max()) if len(d) else np.nan
                row["max_abs_d_%s_def" % col] = str(both.loc[d.idxmax(), key].tolist()) if len(d) else ""
        row["defs_in_one_run_only"] = int((m["mside"] != "both").sum())
        chg = 0
        for r in m.to_dict("records"):
            if r["mside"] != "both" or any(bool(r.get(f + "_pub")) != bool(r.get(f + "_new")) for f in flags):
                chg += 1
                o = {"stage": "s2", "mechanism": mech, "tf": cell[0], "track": cell[1], "group": cell[2], "presence": r["mside"]}
                for k in key:
                    o[k] = r[k]
                for f in flags:
                    o["published_" + f], o["rerun_" + f] = r.get(f + "_pub"), r.get(f + "_new")
                for s_ in stat_cols[mech]:
                    o["published_" + s_], o["rerun_" + s_] = r.get(s_ + "_pub"), r.get(s_ + "_new")
                out_c.append(o)
        row["defs_flag_changed"] = chg
        out_s.append(row)

    for cell in OPEN:
        if cell[0] == "D1":
            add("M2", cell, ["side"], up, un, ["pos_A", "pos_AB", "t2_AB"], ("mean_r_A", "n_A"), ("mean_r_B", "n_B"), "cell")
        add("M4", cell, ["yardstick"], u4p, u4n, ["pos_A", "pos_AB", "beats_y0", "below_y0"], ("mean_r_A", "n_A"), ("mean_r_B", "n_B"), "cell")
        add("M3", cell, ["unit"], u3p, u3n, ["rule_B"], None, ("mean_r_B", "n_B_selected"), "group rows of the pool model")
    for pool in [("D1", "long", "ALL"), ("D1", "recent", "ALL"), ("H4", "recent", "ALL")]:
        add("M3", pool, ["unit"], u3p, u3n, ["rule_B"], None, ("mean_r_B", "n_B_selected"), "pool ALL rows")
    (HERE / "tables").mkdir(exist_ok=True)
    s, c = pd.DataFrame(out_s), pd.DataFrame(out_c)
    s.to_csv(HERE / "tables" / "rr_compare_s2.csv", index=False, float_format="%.6g", lineterminator="\n")
    c.to_csv(HERE / "tables" / "rr_changes_s2.csv", index=False, float_format="%.6g", lineterminator="\n")
    pd.set_option("display.width", 250, "display.max_columns", 50)
    print(s.drop(columns=["published_run", "rerun"]).to_string())
    print("changes", len(c))


if __name__ == "__main__":
    main()
