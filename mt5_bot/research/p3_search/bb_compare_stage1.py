# -*- coding: utf-8 -*-
"""Broken-bar rerun of search stage 1 (programme s3l): published run vs rerun for the three cells. Reads the two runs'
tables only; writes tables/bb_compare_stage1.csv (one row per cell) and tables/bb_changes_stage1.csv (definitions whose
part-A pass or survivor status differs, both sets of statistics).

    python research/p3_search/bb_compare_stage1.py --rerun-dir research/p3_search/bb
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from research.p3_atlas import common as C  # noqa: E402
from research.p3_search2 import bbrerun as BB  # noqa: E402

KEY = ["tf", "track", "group", "feature", "bin", "direction", "exit"]
STATS = ["n_A", "mean_r_A", "t_A", "share_pos_A", "n_B", "mean_r_B", "t_B", "share_pos_B", "excess_r_A", "excess_r_B"]


def _unused_run_of(path):
    with open(path, "rb") as f:
        head = f.read(4)
    import gzip
    op = gzip.open if head[:2] == b"\x1f\x8b" else open
    with op(path, "rt", encoding="utf-8") as f:
        m = re.match(r"# run (P3-\d+) \| data (\w+) \| (.*?) \| cost model (\S+) \| (\S+)", f.readline())
    return m.group(1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun-dir", default=str(HERE / "bb"))
    ap.add_argument("--pub-dir", default=str(HERE))
    a = ap.parse_args(argv)
    pdir, ndir = Path(a.pub_dir) / "tables", Path(a.rerun_dir) / "tables"
    pub = BB.read_table(pdir / "s1a_results.csv.gz")
    new = BB.read_table(ndir / "s1a_results.csv.gz")
    pub_run, new_run = BB.run_of(pdir / "s1a_results.csv.gz"), BB.run_of(ndir / "s1a_results.csv.gz")
    summ, chg = BB.compare(pub, new, ["tf", "track", "group"], KEY, "n_A", "mean_r_A", "n_B", "mean_r_B", "pass_A", "survivor",
                           STATS, pub_run, new_run, "stage1")
    # stage 1c: the boosted-tree models of the cell (top 10% of the part-A prediction, judged on B)
    mp, mn = BB.read_table(pdir / "s1c_results.csv"), BB.read_table(ndir / "s1c_results.csv")
    for i, r in summ.iterrows():
        for lab, m in (("published", mp), ("rerun", mn)):
            d = m[(m.tf == r.tf) & (m.track == r.track) & (m.group == r.group)]
            summ.loc[i, lab + "_ml_defs"] = int(len(d[["side"]].drop_duplicates()))
            for side in ("long", "short"):
                x = d[(d["side"] == side) & (d["selection"] == "top10")]
                summ.loc[i, "%s_ml_top10_%s_mean_r_B" % (lab, side)] = float(x["mean_r_B"].iloc[0]) if len(x) else np.nan
                summ.loc[i, "%s_ml_top10_%s_t_B" % (lab, side)] = float(x["t_B"].iloc[0]) if len(x) else np.nan
    # stage 1b: trade-level check of the part-A passers (counts)
    bp, bn = BB.read_table(pdir / "s1b_partA_passers_trades.csv"), BB.read_table(ndir / "s1b_partA_passers_trades.csv")
    for i, r in summ.iterrows():
        for lab, b in (("published", bp), ("rerun", bn)):
            d = b[(b.tf == r.tf) & (b.track == r.track) & (b.group == r.group)]
            summ.loc[i, lab + "_1b_checked"] = int(len(d))
            summ.loc[i, lab + "_1b_trade_mean_r_B_pooled"] = BB.pooled_mean(d, "trades_B", "trade_mean_r_B")
    tables = Path(a.rerun_dir).parent / "tables"
    tables.mkdir(exist_ok=True)
    foot = "# rerun %s vs published %s | cells D1 long:fx_major_minor, D1 recent:share_us, H4 recent:share_us | D-046 | pooled mean R = event-weighted over all definitions of the cell (net of costs, cm-mt5-0.1) | %s\n" % (
        new_run, pub_run, pd.Timestamp.now().strftime("%Y-%m-%d"))
    for df, name in ((summ, "bb_compare_stage1.csv"), (chg, "bb_changes_stage1.csv")):
        with open(tables / name, "w", encoding="utf-8", newline="\n") as f:
            f.write(foot)
            df.to_csv(f, index=False, lineterminator="\n", float_format="%.6g")
    # ---- findings_bb.md
    fl = Path(a.rerun_dir) / "tables" / "s1a_results.csv.gz"
    sv_p = BB.read_table(pdir / "s1a_survivors.csv")
    sv_n = BB.read_table(ndir / "s1a_survivors.csv")
    d1 = sv_p[sv_p["tf"] == "D1"]
    in3 = d1[[(r.tf, r.track, r.group) in BB.CELLS_BB for r in d1.itertuples()]]
    bycell = d1.groupby(["track", "group"]).size().reset_index(name="published_survivors_D1")
    cols = ["tf", "track", "group", "published_tested", "rerun_tested", "published_passed_A", "rerun_passed_A", "published_survivors",
            "rerun_survivors", "published_pooled_mean_r_A", "rerun_pooled_mean_r_A", "published_pooled_mean_r_B", "rerun_pooled_mean_r_B",
            "published_events_A", "rerun_events_A", "published_events_B", "rerun_events_B"]
    md = ["# Search stage 1 (programme 3a), broken-bar rerun (3l, D-046): rerun %s against published %s" % (new_run, pub_run), "",
          "Footer of the rerun tables: " + BB.footer_line(fl).replace("# ", "", 1), "",
          "Command: `run_stage1.py --cells <three cells> --out research/p3_search/bb --nproc 2 --bb` (a pure cell selection; every unit loaded "
          "through `harness.load_unit` is asserted to carry the D-046 attribute; same seeds, definitions, bins, exits, boundaries and costs; a test "
          "in `research/tests/test_p3_bb_rerun.py` checks that a small run with and without the filter gives identical tables for the cell). "
          "Pooled mean R = event-weighted mean of the definitions' mean R in the cell, net of costs, part A (events up to the A/B boundary) and part B.", "",
          "## Per cell (stage 1a, definitions of the single-condition scan; 1c models and 1b trade check below)", "", BB.md_table(summ, cols), "",
          "Machine learning (1c, top 10% of the part-A prediction, part B):", "",
          BB.md_table(summ, ["tf", "track", "group", "published_ml_defs", "rerun_ml_defs", "published_ml_top10_long_mean_r_B", "rerun_ml_top10_long_mean_r_B",
                             "published_ml_top10_long_t_B", "rerun_ml_top10_long_t_B", "published_ml_top10_short_mean_r_B", "rerun_ml_top10_short_mean_r_B",
                             "published_ml_top10_short_t_B", "rerun_ml_top10_short_t_B"]), "",
          "Trade-level check (1b) of the part-A passers:", "",
          BB.md_table(summ, ["tf", "track", "group", "published_1b_checked", "rerun_1b_checked", "published_1b_trade_mean_r_B_pooled",
                             "rerun_1b_trade_mean_r_B_pooled"]), "",
          "## Survivors", "",
          "Stage 1 published %d survivors on D1 (all in %s). Survivors by cell on D1: %s. **In the three cells: %d** (published) and %d (rerun, over all cells of the rerun: %d)." % (
              len(d1), pub_run, "; ".join("%s:%s %d" % (r.track, r.group, r.published_survivors_D1) for r in bycell.itertuples()),
              len(in3), int(summ["rerun_survivors"].sum()), len(sv_n)),
          "The D1 `long:share_us` cell (20 survivors) is a different cell from D1 `recent:share_us`.", "",
          "## Definitions whose pass / survivor status changed", "",
          "%d definition(s) (full statistics in `tables/bb_changes_stage1.csv`)." % len(chg), ""]
    if len(chg):
        md += [BB.md_table(chg, ["tf", "track", "group", "feature", "bin", "direction", "exit", "presence", "published_pass_A", "rerun_pass_A",
                                 "published_survivor", "rerun_survivor", "published_n_A", "rerun_n_A", "published_mean_r_A", "rerun_mean_r_A",
                                 "published_t_A", "rerun_t_A", "published_share_pos_A", "rerun_share_pos_A", "published_n_B", "rerun_n_B",
                                 "published_mean_r_B", "rerun_mean_r_B", "published_t_B", "rerun_t_B"]), ""]
    (HERE / "findings_bb.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(summ.T.to_string())
    print("changes:", len(chg))


if __name__ == "__main__":
    main()
