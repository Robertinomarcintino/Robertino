# -*- coding: utf-8 -*-
"""Builds the markdown tables of findings.md from the stage-2 result tables (no number is typed by hand)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TAB = HERE / "tables"


def rd(name):
    return pd.read_csv(TAB / name, comment="#")


def header(name):
    return open(TAB / name, encoding="utf-8").readline().strip().lstrip("# ")


def f(x, nd=3, sign=False):
    if x is None or not np.isfinite(x):
        return "n/a"
    return (("{:+.%df}" if sign else "{:.%df}") % nd).format(x)


def pc(x):
    return "n/a" if not np.isfinite(x) else "%.0f" % x


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------------------------------
def m1_main() -> pd.DataFrame:
    r = rd("m1_results.csv")
    r = r[r["gap_dir"] == "both"]
    rows = []
    for (grp, g, e), d in r.groupby(["group", "g", "exit"], sort=False):
        a, b, al = (d[d["part"] == p].iloc[0] for p in ("A", "B", "all"))
        rows.append({"cell": grp, "g": g, "exit": e,
                     "n A": int(a.n), "mean R A": f(a.mean_r, 3, True), "PF A": f(a.pf, 2), "win A": f(a.win_rate, 2),
                     "t A": f(a.t_sums, 2), "inst+ A": f(a.share_inst_pos, 2), "pctile A": pc(a.pct_mean_r),
                     "n B": int(b.n), "mean R B": f(b.mean_r, 3, True), "PF B": f(b.pf, 2), "win B": f(b.win_rate, 2),
                     "t B": f(b.t_sums, 2), "inst+ B": f(b.share_inst_pos, 2), "pctile B": pc(b.pct_mean_r),
                     "mean R all": f(al.mean_r, 3, True), "t all": f(al.t_sums, 2), "pctile all": pc(al.pct_mean_r)})
    return pd.DataFrame(rows)


def m1_split() -> pd.DataFrame:
    r = rd("m1_results.csv")
    r = r[(r["g"] == 0.5) & (r["exit"] == "T32")]
    rows = []
    for grp in sorted(r["group"].unique()):
        for gd in ("up", "down", "both"):
            for p in ("A", "B", "all"):
                x = r[(r["group"] == grp) & (r["gap_dir"] == gd) & (r["part"] == p)].iloc[0]
                rows.append({"cell": grp, "gap": gd, "trade": {"up": "short", "down": "long", "both": "both"}[gd], "part": p,
                             "n": int(x.n), "mean R": f(x.mean_r, 3, True), "PF": f(x.pf, 2), "win": f(x.win_rate, 2),
                             "weekend t": f(x.t_sums, 2), "weekends": int(x.n_keys), "inst+": f(x.share_inst_pos, 2),
                             "random mean R": f(x.rand_mean_r, 3, True), "pctile mean R": pc(x.pct_mean_r),
                             "pctile t": pc(x.pct_t)})
    return pd.DataFrame(rows)


def m1_signals() -> pd.DataFrame:
    c = rd("m1_signal_counts.csv")
    return c.rename(columns={"n_breaks": "breaks >30 h", "n_signals": "signals |gap|>g", "n_moved": "entry moved", "n_dropped": "dropped",
                             "n_traded": "traded"})[["group", "g", "breaks >30 h", "signals |gap|>g", "entry moved", "dropped", "traded"]]


def m2_main() -> pd.DataFrame:
    r = rd("m2_results.csv")
    rows = []
    for (tr, grp, side), d in r.groupby(["track", "group", "side"], sort=False):
        a, b, al = (d[d["part"] == p].iloc[0] for p in ("A", "B", "all"))
        rows.append({"cell": "%s %s%s" % (tr, grp, " (placebo)" if bool(a.placebo) else ""), "side": side,
                     "n A": int(a.n), "mean R A": f(a.mean_r, 3, True), "PF A": f(a.pf, 2), "win A": f(a.win_rate, 2),
                     "t A": f(a.t_sums, 2), "months A": int(a.n_keys), "inst+ A": f(a.share_inst_pos, 2), "pctile A": pc(a.pct_mean_r),
                     "n B": int(b.n), "mean R B": f(b.mean_r, 3, True), "PF B": f(b.pf, 2), "win B": f(b.win_rate, 2),
                     "t B": f(b.t_sums, 2), "months B": int(b.n_keys), "inst+ B": f(b.share_inst_pos, 2), "pctile B": pc(b.pct_mean_r),
                     "mean R all": f(al.mean_r, 3, True), "t all": f(al.t_sums, 2), "pctile all": pc(al.pct_mean_r),
                     "pctile t all": pc(al.pct_t)})
    return pd.DataFrame(rows)


def m3_main() -> pd.DataFrame:
    m = rd("m3_results.csv")
    a = m[m["group"] == "ALL"]
    rows = []
    for r in a.itertuples(index=False):
        rows.append({"track": r.track, "tf": r.tf, "side": r.side, "selection": r.selection, "A events (train)": int(r.events_A_train),
                     "B events": int(r.events_B), "B selected": int(r.n_B_selected), "mean R B": f(r.mean_r_B, 3, True),
                     "weekly t B": f(r.t_B, 2), "inst+ B": f(r.share_pos_B, 2), "B base mean R": f(r.base_mean_r_B, 3, True),
                     "excess": f(r.excess_r_B, 3, True), "mean R A (in sample)": f(r.mean_r_A_insample, 2, True)})
    return pd.DataFrame(rows)


def m3_groups(selection="top10") -> pd.DataFrame:
    m = rd("m3_results.csv")
    a = m[(m["group"] != "ALL") & (m["selection"] == selection)]
    rows = []
    for r in a.itertuples(index=False):
        rows.append({"track": r.track, "tf": r.tf, "side": r.side, "group": r.group, "B selected": int(r.n_B_selected),
                     "mean R B": f(r.mean_r_B, 3, True), "weekly t B": f(r.t_B, 2), "inst+ B": f(r.share_pos_B, 2),
                     "group base mean R B": f(r.base_mean_r_B, 3, True), "group base t B": f(r.base_t_B, 2)})
    return pd.DataFrame(rows)


def m4_headline():
    y = rd("m4_yardsticks.csv")
    p = rd("m4_parts.csv")
    b = y[y["leg"] == "both"].copy()
    pa = p[(p["leg"] == "both")].pivot_table(index=["yardstick", "tf", "track", "group"], columns="part",
                                             values=["mean_r", "n", "t_sums", "share_inst_pos"], aggfunc="first")
    pa.columns = ["%s_%s" % (a, c) for a, c in pa.columns]
    pa = pa.reset_index()
    z = b.merge(pa, on=["yardstick", "tf", "track", "group"])
    z["pos_both_parts"] = (z["mean_r_A"] > 0) & (z["mean_r_B"] > 0)
    z["above95_y0"] = z["percentile_vs_y0"] >= 95
    return z
