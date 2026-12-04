# -*- coding: utf-8 -*-
"""Reading tables of the two logged runs (no new compute on bars): python research/p3_volspike/make_report.py P1_RUN P2_RUN. Writes tables/vs_report_*.csv and prints compact tables."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

T = Path(__file__).resolve().parent / "tables"
p1, p2 = sys.argv[1], sys.argv[2]
rd = lambda n: pd.read_csv(T / n, comment="#")                       # noqa: E731
pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500, "display.float_format", lambda x: "%.4f" % x)
CELL = {"long:index": "index", "mixed:commodity_metal": "comm_metal", "mixed:soft": "soft"}

# ---------------------------------------------------------------- part 2
d = rd("vs_%s_definitions.csv.gz" % p2)
d["cell_n"] = d["cell"].map(CELL)
d["trade"] = d["setup"].str.split("-").str[0]
d["window"] = d["setup"].str.split("-").str[1]
d["grp"] = d["filter"].str.split("-").str[0]
d["rule"] = d["filter"].str.split("-").str[1]
ex = rd("vs_%s_extras_by_cell.csv.gz" % p2)
ex = ex[ex["part"].isin(["A", "B"]) & (ex["side"] == "both")]
ex["w"] = ex["n"]
def wm(g, col):
    m = np.isfinite(g[col]) & (g["n"] > 0)
    return (g[col][m] * g["n"][m]).sum() / g["n"][m].sum() if m.any() else np.nan
ec = ex.groupby(["cell", "setup", "filter", "exit"]).apply(lambda g: pd.Series({"cost_R": wm(g, "mean_cost_R"), "share_over_rollover": wm(g, "share_open_at_rollover"),
                                                                                  "share_stopped": wm(g, "share_stopped"), "mean_days_held": wm(g, "mean_days_held")}), include_groups=False).reset_index()
d = d.merge(ec, on=["cell", "setup", "filter", "exit"], how="left")
cols = ["cell_n", "trade", "window", "grp", "rule", "n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero", "t_weekly_A", "t_weekly_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B",
        "n_long_A", "n_short_A", "n_long_B", "n_short_B", "cost_R", "share_over_rollover", "share_stopped", "pass_A", "pass_B"]
ct = d[d["grp"] == "CTRL"][["cell_n", "trade", "window", "rule", "n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero"]].rename(
    columns={c: "ctrl_" + c for c in ("n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero")})
full = d[cols].merge(ct, on=["cell_n", "trade", "window", "rule"], how="left")
full["above_control_net_both_parts"] = (full["mean_r_A"] > full["ctrl_mean_r_A"]) & (full["mean_r_B"] > full["ctrl_mean_r_B"]) & (full["grp"] != "CTRL")
full["above_control_zero_both_parts"] = (full["mean_r_A_zero"] > full["ctrl_mean_r_A_zero"]) & (full["mean_r_B_zero"] > full["ctrl_mean_r_B_zero"]) & (full["grp"] != "CTRL")
full["order"] = full["grp"].map({"RV2": 0, "RV3": 1, "RV5": 2, "CTRL": 3})
full = full.sort_values(["cell_n", "trade", "window", "rule", "order"]).drop(columns="order")
full.to_csv(T / ("vs_report_%s_part2_by_definition.csv" % p2), index=False)
print("== PART 2 (net R; zero = zero cost) ==")
for cell, g in full.groupby("cell_n"):
    print("\n--", cell)
    print(g[["trade", "window", "grp", "rule", "n_A", "mean_r_A", "mean_r_A_zero", "n_B", "mean_r_B", "mean_r_B_zero", "cost_R", "share_over_rollover", "above_control_net_both_parts", "above_control_zero_both_parts"]].to_string(index=False))
print("\n== long / short apart ==")
print(full[["cell_n", "trade", "window", "grp", "rule", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B", "n_short_B", "mean_r_short_B"]].to_string(index=False))

# per instrument
bi = rd("vs_%s_by_instrument_net.csv.gz" % p2)
bz = rd("vs_%s_by_instrument_zero.csv.gz" % p2)
k = ["cell", "symbol", "setup", "filter", "exit", "part"]
bi = bi[k + ["n", "mean_r"]].merge(bz[k + ["mean_r"]].rename(columns={"mean_r": "mean_r_zero"}), on=k, how="left")
bi.to_csv(T / ("vs_report_%s_part2_by_instrument.csv" % p2), index=False)
sf = bi[bi["cell"] == "mixed:soft"]
sf = sf[sf["filter"].str.startswith("RV2") | sf["filter"].str.startswith("CTRL")]
print("\n== soft cell by instrument, RV2 and control (A/B) ==")
print(sf.pivot_table(index=["symbol", "setup", "filter"], columns="part", values=["n", "mean_r", "mean_r_zero"]).to_string())

# ---------------------------------------------------------------- part 1
print("\n\n== PART 1 ==")
c = rd("vs1_%s_by_cell.csv" % p1)
c["cell"] = c["cell"]
c.to_csv(T / ("vs_report_%s_part1_by_cell.csv" % p1), index=False)
sh = c[c["rule"] == "BAR"][["cell", "basis", "window", "group", "N", "n_grp", "share_of_sessions_in_group"]]
print(sh.to_string(index=False))
print(c[["cell", "basis", "window", "group", "rule", "n_dir", "overnight_follows_spike_direction", "overnight_mean_D_in_spike_direction", "next_session_follows_spike_direction", "next_session_mean_D_in_spike_direction"]].to_string(index=False))
