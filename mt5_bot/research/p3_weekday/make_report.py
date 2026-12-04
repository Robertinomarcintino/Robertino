# -*- coding: utf-8 -*-
"""Reading tables of the logged run (no new compute on bars): python research/p3_weekday/make_report.py RUN [show]."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

T = Path(__file__).resolve().parent / "tables"
run = sys.argv[1]
rd = lambda n: pd.read_csv(T / n, comment="#")                       # noqa: E731
pd.set_option("display.width", 260, "display.max_columns", 60, "display.max_rows", 700, "display.float_format", lambda x: "%.4f" % x)
d = rd("wd_%s_definitions.csv.gz" % run)
d["cell_n"] = d["cell"].str.split(":").str[1]
d["wd"] = d["setup"].str.split("@").str[1]
d["rule"] = d["setup"].str.split("@").str[0]
d["part"] = np.where(d["rule"] == "SESS", "part2", "part1")
d["base"] = d["rule"] + "|" + d["filter"] + "|" + d["exit"]
WD = ["MON", "TUE", "WED", "THU", "FRI"]
rows, summ = [], []
for (cell, part, base), g in d.groupby(["cell_n", "part", "base"]):
    g = g.set_index("wd").reindex(WD)
    row = {"cell": cell, "part": part, "base": base}
    for p in ("A", "B"):
        for z, suf in (("net", ""), ("zero", "_zero")):
            for w in WD:
                row["%s_%s_%s" % (z, p, w)] = g.loc[w, "mean_r_%s%s" % (p, suf)]
        for w in WD:
            row["n_%s_%s" % (p, w)] = g.loc[w, "n_%s" % p]
    rows.append(row)
    for z, suf in (("net", ""), ("zero", "_zero")):
        a = np.array([g.loc[w, "mean_r_A%s" % suf] for w in WD], float)
        b = np.array([g.loc[w, "mean_r_B%s" % suf] for w in WD], float)
        if np.isfinite(a).all() and np.isfinite(b).all():
            bi = int(np.argmax(a))
            above = b[bi] > np.delete(b, bi).mean()
            rho = spearmanr(a, b).statistic if len(set(a)) > 1 and len(set(b)) > 1 else np.nan
            summ.append({"cell": cell, "part": part, "base": base, "cost": z, "best_A": WD[bi], "best_A_above_mean_of_other4_in_B": bool(above), "rho": rho})
W = pd.DataFrame(rows)
W.to_csv(T / ("wd_report_%s_mean_r_by_weekday.csv" % run), index=False)
S = pd.DataFrame(summ)
S.to_csv(T / ("wd_report_%s_best_weekday_and_rank_correlation_by_base.csv" % run), index=False)
agg = S.groupby(["cell", "part", "cost"]).agg(n_base=("base", "size"), n_best_A_above_in_B=("best_A_above_mean_of_other4_in_B", "sum"), mean_rho=("rho", "mean")).reset_index()
agg["share_best_A_above_in_B"] = agg["n_best_A_above_in_B"] / agg["n_base"]
agg.to_csv(T / ("wd_report_%s_persistence_summary.csv" % run), index=False)
print("== persistence (expected 0.5 for share; 0 for mean rho if weekdays carry nothing) ==")
print(agg.to_string(index=False))
# pooled weekday means over base definitions (part 1): mean of mean_r per weekday, A and B, per cell
for part in ("part1", "part2"):
    print("\n== %s: mean over base definitions of the weekday mean R, net / zero ==" % part)
    out = []
    for cell, g in W[W.part == part].groupby("cell"):
        for z in ("net", "zero"):
            for p in ("A", "B"):
                out.append({"cell": cell, "cost": z, "part": p, **{w: g["%s_%s_%s" % (z, p, w)].mean() for w in WD}})
    print(pd.DataFrame(out).to_string(index=False))
if len(sys.argv) > 2:
    print(W[W.part == "part2"][["cell", "base"] + ["net_A_" + w for w in WD] + ["net_B_" + w for w in WD]].to_string(index=False))
    print(W[W.part == "part2"][["cell", "base"] + ["zero_A_" + w for w in WD] + ["zero_B_" + w for w in WD]].to_string(index=False))
    print(W[W.part == "part2"][["cell", "base"] + ["n_A_" + w for w in WD] + ["n_B_" + w for w in WD]].to_string(index=False))
# moves
m = rd("wd_%s_part2_session_moves_by_weekday.csv" % run)
nm = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
m["wd"] = m["weekday"].map(dict(enumerate(nm)))
def mv(g):
    g = g.groupby(["wd", "part"], as_index=False)[["n", "sum_D", "n_up"]].sum()
    g["mean_D"] = g["sum_D"] / g["n"]; g["share_up"] = g["n_up"] / g["n"]
    return g
print("\n== part 2 plain session move (open of last bar - open of second bar) in D, long side ==")
for cell, g in m.groupby("cell"):
    x = mv(g)
    print("--", cell); print(x.pivot(index="wd", columns="part", values=["n", "mean_D", "share_up"]).reindex(nm).to_string())
print("-- soft instruments")
for sym, g in m[m.cell == "soft"].groupby("symbol"):
    x = mv(g)
    print(sym); print(x.pivot(index="wd", columns="part", values=["n", "mean_D", "share_up"]).reindex(nm).to_string())
used = rd("wd_%s_used_sessions_by_weekday_by_instrument.csv" % run)
print("\nused sessions by weekday, all instruments listed once per cell:"); print(used[["mon", "tue", "wed", "thu", "fri", "sat", "sun"]].sum().to_string())
