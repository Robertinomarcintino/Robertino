# -*- coding: utf-8 -*-
"""Study 3av: counts over both runs (H1 and H4 = 195 counted definitions). python av_combine.py RUN_H1 RUN_H4"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.p3_cz34 import av_tables as AT  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402


def main(r1, r2):
    tabs = HERE / "tables"
    parts, foot = [], []
    for r in (r1, r2):
        p = tabs / ("av_%s_definitions.csv.gz" % r)
        foot.append(p.open("rb").readline() if False else "")
        parts.append(pd.read_csv(p, comment="#"))
    w = pd.concat(parts, ignore_index=True)
    assert len(w) == 195 and w["variant_id"].is_unique, len(w)
    counts = stats.counts_table(w)
    posc = AT.positive_counts(w)
    w["tf_entry"] = w["tf"] + " " + w["setup"]
    sub = []
    for (tf, s), d in w.groupby(["tf", "setup"]):
        sub.append({"tf": tf, "entry": s, "definitions": len(d), "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                    "pos_A": int((d["mean_r_A"] > 0).sum()), "pos_B": int((d["mean_r_B"] > 0).sum()), "pos_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()),
                    "pos_A_zero": int((d["mean_r_A_zero"] > 0).sum()), "pos_B_zero": int((d["mean_r_B_zero"] > 0).sum()), "pos_A_and_B_zero": int(((d["mean_r_A_zero"] > 0) & (d["mean_r_B_zero"] > 0)).sum())})
    footer = "runs %s + %s (study 3av, H1 and H4) | counts over all 195 counted definitions | cost model cm-mt5-0.1" % (r1, r2)
    for df, nm in ((counts, "counts_all_195.csv"), (posc, "counts_positive_all_195.csv"), (pd.DataFrame(sub), "counts_by_tf_and_entry_195.csv")):
        R3.write_table(df, tabs / ("av_%s+%s_%s" % (r1, r2, nm)), footer)
    print(counts.to_string())
    print(posc.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
