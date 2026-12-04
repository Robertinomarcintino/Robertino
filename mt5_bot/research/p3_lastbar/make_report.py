# -*- coding: utf-8 -*-
"""Reading tables of the two logged runs (no new compute on bars): python research/p3_lastbar/make_report.py P1_RUN P2_RUN."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

T = Path(__file__).resolve().parent / "tables"
p1, p2 = sys.argv[1], sys.argv[2]
rd = lambda n: pd.read_csv(T / n, comment="#")                       # noqa: E731
pd.set_option("display.width", 260, "display.max_columns", 50, "display.max_rows", 600, "display.float_format", lambda x: "%.4f" % x)
d = rd("lb_%s_definitions.csv.gz" % p2)
d["unit"] = d["cell"].str.split(":").str[1]
d["cls"] = d["filter"]
ex = rd("lb_%s_extras_by_cell.csv.gz" % p2)
ex = ex[ex["part"].isin(["A", "B"]) & (ex["side"] == "both")]
def wm(g, col):
    m = np.isfinite(g[col]) & (g["n"] > 0)
    return (g[col][m] * g["n"][m]).sum() / g["n"][m].sum() if m.any() else np.nan
ec = ex.groupby(["cell", "setup", "filter", "exit"]).apply(lambda g: pd.Series({"cost_R": wm(g, "mean_cost_R"), "share_over_rollover": wm(g, "share_open_at_rollover")}), include_groups=False).reset_index()
d = d.merge(ec, on=["cell", "setup", "filter", "exit"], how="left")
ct = d[d["cls"] == "ANY"][["unit", "setup", "exit", "mean_r_A", "mean_r_B", "mean_r_A_zero", "mean_r_B_zero"]].rename(columns={c: "any_" + c for c in ("mean_r_A", "mean_r_B", "mean_r_A_zero", "mean_r_B_zero")})
d = d.merge(ct, on=["unit", "setup", "exit"], how="left")
d["above_ANY_net_both"] = (d["mean_r_A"] > d["any_mean_r_A"]) & (d["mean_r_B"] > d["any_mean_r_B"]) & (d["cls"] != "ANY")
d["above_ANY_zero_both"] = (d["mean_r_A_zero"] > d["any_mean_r_A_zero"]) & (d["mean_r_B_zero"] > d["any_mean_r_B_zero"]) & (d["cls"] != "ANY")
d["o"] = d["cls"].map({"ANY": 0, "RV15": 1, "RV2": 2, "RV3": 3})
d = d.sort_values(["unit", "exit", "setup", "o"])
cols = ["unit", "setup", "exit", "cls", "n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero", "cost_R", "share_over_rollover", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B",
        "n_long_A", "n_short_A", "n_long_B", "n_short_B", "above_ANY_net_both", "above_ANY_zero_both", "pass_A", "pass_B"]
d[cols].to_csv(T / ("lb_report_%s_part2_by_definition.csv" % p2), index=False)
if len(sys.argv) > 3:
    for u, g in d.groupby("unit"):
        print("\n--", u)
        print(g[["setup", "exit", "cls", "n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero", "cost_R", "share_over_rollover", "above_ANY_net_both", "above_ANY_zero_both"]].to_string(index=False))
    print("\n== long/short ==")
    print(d[["unit", "setup", "exit", "cls", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B", "n_short_B", "mean_r_short_B"]].to_string(index=False))
