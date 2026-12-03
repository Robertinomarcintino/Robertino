# -*- coding: utf-8 -*-
"""Broken-bar rerun of the setups stage (programme s3l): published run vs rerun for the three cells. Reads the two runs' tables
only; writes tables/bb_compare_stage3.csv, tables/bb_changes_stage3.csv and findings_bb.md.

    python research/p3_setups/bb_compare_stage3.py --rerun-dir research/p3_setups/bb
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_search2 import bbrerun as BB  # noqa: E402

STATS = ["n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pass_B"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun-dir", default=str(HERE / "bb"))
    ap.add_argument("--pub-dir", default=str(HERE))
    a = ap.parse_args(argv)
    pf, nf = Path(a.pub_dir) / "tables" / "s3_definitions.csv.gz", Path(a.rerun_dir) / "tables" / "s3_definitions.csv.gz"
    pub, new = BB.read_table(pf), BB.read_table(nf)
    pub_run, new_run = BB.run_of(pf), BB.run_of(nf)
    summ, chg = BB.compare(pub, new, ["tf", "track", "group"], ["variant_id"], "n_A", "mean_r_A", "n_B", "mean_r_B", "pass_A", "survivor",
                           STATS, pub_run, new_run, "stage3")
    # definitions without a trade in a part drop out of the pooled mean (NaN); counted separately
    for i, r in summ.iterrows():
        for lab, d in (("published", pub), ("rerun", new)):
            x = d[(d.tf == r.tf) & (d.track == r.track) & (d.group == r.group)]
            summ.loc[i, lab + "_defs_no_trade"] = int((x["n_all"].fillna(0) == 0).sum())
            summ.loc[i, lab + "_pass_B"] = int(x["pass_B"].sum())
    foot = BB.footer_line(nf).replace("# run %s" % new_run, "# rerun %s vs published %s" % (new_run, pub_run)) + \
        " | cells D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us | D-046 | pooled mean R = trade-weighted over all definitions of the cell (net of costs)"
    tdir = Path(a.pub_dir) / "tables"
    BB.write_csv_with_footer(summ, tdir / "bb_compare_stage3.csv", foot)
    BB.write_csv_with_footer(chg, tdir / "bb_changes_stage3.csv", foot)

    # per-definition max differences, to show what the rerun changed
    m = pub.merge(new, on="variant_id", suffixes=("_p", "_n"))
    m = m[m["cell_p"].isin(["long:fx_major_minor", "recent:share_us"])]
    same_n = int(((m["n_A_p"] == m["n_A_n"]) & (m["n_B_p"] == m["n_B_n"])).sum())
    cols = ["tf", "track", "group", "published_tested", "rerun_tested", "published_passed_A", "rerun_passed_A", "published_survivors",
            "rerun_survivors", "published_pooled_mean_r_A", "rerun_pooled_mean_r_A", "published_pooled_mean_r_B", "rerun_pooled_mean_r_B",
            "published_events_A", "rerun_events_A", "published_events_B", "rerun_events_B"]
    md = ["# Setups S1-S13 (programme 3c), broken-bar rerun (3l, D-046): rerun %s against published %s" % (new_run, pub_run), "",
          BB.footer_line(nf).replace("# ", "Footer of the rerun tables: ", 1), "",
          "Rerun = `research/p3_setups/run_stage3.py --tf H4,D1 --cells <three cells> --cell-order tables/s3_cells.csv --bb`; the cell filter is a "
          "pure selection, the cell order file fixes the random-benchmark seed key to the position in the published full run, nothing else "
          "differs. The first attempt (P3-0069) failed at the registry summary step (a name clash in the uncommitted `--bb` edit) and is marked "
          "`failed`, its registry rows removed. `events_A` and `events_B` in the table below are trade counts summed over definitions (a trade is counted once per "
          "definition it belongs to); pooled mean R is the trade-weighted mean of the definitions' mean R, net of costs (cm-mt5-0.1).", "",
          "## Per cell", "", BB.md_table(summ, cols), "",
          "Definitions with no trade at all: " + "; ".join("%s %s:%s published %d, rerun %d" % (r.tf, r.track, r.group, r.published_defs_no_trade,
                                                                                        r.rerun_defs_no_trade) for r in summ.itertuples()) + ".", "",
          "Part-B rule met (`pass_B`, only meaningful together with part A): " + "; ".join("%s %s:%s published %d, rerun %d" % (
              r.tf, r.track, r.group, r.published_pass_B, r.rerun_pass_B) for r in summ.itertuples()) + ".", "",
          "## Definitions whose status changed", ""]
    md.append("Pass / fail status (part A, survivor) changed for %d definition(s); present in only one run: %d. Full list with both sets of statistics: "
              "`tables/bb_changes_stage3.csv`." % (len(chg), int((chg["presence"] != "both").sum()) if len(chg) else 0))
    if len(chg):
        md += ["", BB.md_table(chg, [c for c in chg.columns if c in ("tf", "track", "group", "variant_id", "presence", "published_pass_A", "rerun_pass_A",
                                                                 "published_survivor", "rerun_survivor", "published_mean_r_A", "rerun_mean_r_A",
                                                                 "published_mean_r_B", "rerun_mean_r_B")])]
    md += ["", "## What the rerun changed", "",
           "Of the %d definitions of the three cells, %d have identical trade counts in A and B in both runs; the others differ through the shortened history "
           "of EURNZD, HAS.US and MSTR.US (see `reports/broken_bars_cells.csv`). Published figures of these cells are replaced by the rerun figures "
           "(programme 3l); the published run stays in the log." % (len(m), same_n), ""]
    (HERE / "findings_bb.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(summ.T.to_string())
    print("changes:", len(chg))


if __name__ == "__main__":
    main()
