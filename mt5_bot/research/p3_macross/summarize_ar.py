# -*- coding: utf-8 -*-
"""Compact roll-ups of s3ar part 1 (run P3-0174) per timeframe and cell group, from the derived tables of that run (no new simulation).  python research/p3_macross/summarize_ar.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
T = HERE / "tables"
RID = "P3-0174"
rd = lambda f: pd.read_csv(T / f, comment="#")      # noqa: E731
F = rd("an_%s_fast_slow_by_cell.csv" % RID)


def pool(df, keys):
    out = df.groupby(keys, sort=False).apply(lambda g: pd.Series({
        "n_A": g["n_A"].sum(), "net_A": (g["mean_r_A"].fillna(0) * g["n_A"]).sum() / max(g["n_A"].sum(), 1), "n_B": g["n_B"].sum(), "net_B": (g["mean_r_B"].fillna(0) * g["n_B"]).sum() / max(g["n_B"].sum(), 1),
        "zero_A": (g["mean_r_A_zero"].fillna(0) * g["n_A_zero"]).sum() / max(g["n_A_zero"].sum(), 1), "zero_B": (g["mean_r_B_zero"].fillna(0) * g["n_B_zero"]).sum() / max(g["n_B_zero"].sum(), 1)}),
        include_groups=False).reset_index()
    return out


P = pool(F, ["tf", "group", "setup"])
P.to_csv(T / ("an_%s_fast_slow_by_tf_group.csv" % RID), index=False)
rows = []
for (tf, grp), g in P.groupby(["tf", "group"], sort=False):
    nmin = 60 if tf == "D1" else 200
    e = g[g["n_A"] >= nmin]
    if not len(e):
        continue
    for tag, col in (("net", "net_A"), ("zero", "zero_A")):
        b, w = e.loc[e[col].idxmax()], e.loc[e[col].idxmin()]
        zc = "zero_B" if tag == "zero" else "net_B"
        rows.append({"tf": tf, "group": grp, "cost": tag, "best_A_set": b["setup"], "best_A": b[col], "best_A_in_B": b[zc], "worst_A_set": w["setup"], "worst_A": w[col], "worst_A_in_B": w[zc],
                     "all_sets_A": g[col].mean(), "all_sets_B": g[zc].mean(), "best_minus_all_B": b[zc] - g[zc].mean(), "spearman_A_B": g[[col, zc]].corr(method="spearman").iloc[0, 1]})
S = pd.DataFrame(rows)
S.to_csv(T / ("an_%s_fast_slow_best_worst_by_tf_group.csv" % RID), index=False)
Q = pool(F, ["tf", "setup"])
Q.to_csv(T / ("an_%s_fast_slow_by_tf.csv" % RID), index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    print(S.round(3).to_string())
    for tf, g in Q.groupby("tf"):
        f = lambda r, c: [r["setup"]] + [round(float(r[k]), 3) for k in c]      # noqa: E731
        print(tf, "best A", f(g.loc[g.net_A.idxmax()], ["net_A", "net_B", "zero_A", "zero_B"]), "worst A", f(g.loc[g.net_A.idxmin()], ["net_A", "net_B"]),
              "best zero A", f(g.loc[g.zero_A.idxmax()], ["zero_A", "zero_B"]), "all sets", g[["net_A", "net_B", "zero_A", "zero_B"]].mean().round(3).tolist())
