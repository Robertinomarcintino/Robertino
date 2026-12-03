# -*- coding: utf-8 -*-
"""Assemble findings.md of batch 2. Tables are read from tables/*.csv (never typed); the prose around them
was written after reading those tables and quotes numbers from them."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas2 import common2 as C2  # noqa: E402

R = C2.read_table
HEAD = ["fx_major_minor", "fx_cross", "index", "share_us"]


def md(df, fmt="%.3g"):
    return C2.md(df, fmt)


def gap_table(variant, groups, classes):
    g = R("a8_group.csv")
    d = g[(g.variant == variant) & g.group.isin(groups) & g["class"].isin(classes)].copy()
    d["_o"] = d["group"].map({k: i for i, k in enumerate(groups)})
    d = d.sort_values(["_o", "track", "class"])
    d["class"] = pd.Categorical(d["class"], classes, ordered=True)
    d = d.sort_values(["_o", "track", "class"])
    c = ["group", "track", "class", "n_instruments", "n_breaks", "breaks_per_year_median_instrument", "median_abs", "p75_abs",
         "p90_abs", "p99_abs", "max_abs", "share_gt_0.25", "share_gt_0.5", "share_gt_1", "share_gt_2", "mean_signed"]
    d = d[c].rename(columns={"breaks_per_year_median_instrument": "breaks/yr", "n_instruments": "n_instr", "median_abs": "median",
                             "p75_abs": "p75", "p90_abs": "p90", "p99_abs": "p99", "max_abs": "max", "share_gt_0.25": ">0.25A",
                             "share_gt_0.5": ">0.5A", "share_gt_1": ">1A", "share_gt_2": ">2A", "mean_signed": "mean signed"})
    return md(d, "%.3g")


def jump_table(variant, cells, classes):
    j = R("a8_jumped_stop.csv")
    rows = []
    for tr, g in cells:
        for cl in classes:
            d = j[(j.variant == variant) & (j.track == tr) & (j.group == g) & (j["class"] == cl)]
            if not len(d):
                continue
            r = {"group": g, "track": tr, "class": cl, "n_breaks": int(d["n_breaks"].iloc[0])}
            for s in (1.0, 1.5, 2.0, 3.0):
                x = d[d.stop_A == s].iloc[0]
                r["stop %g A" % s] = ("%.2f%% (%.2f / %.2f)" % (100 * x.share_positions_jumped, x.excess_median_A, x.excess_p90_A)
                                      if np.isfinite(x.excess_median_A) else "%.2f%% (-)" % (100 * x.share_positions_jumped))
            rows.append(r)
    return md(pd.DataFrame(rows))


def cont_table(variant, cells, classes, thr_h=((0.5, 8), (0.5, 32), (1.0, 8), (1.0, 32))):
    c = R("a8_continuation.csv")
    rows = []
    for tr, g in cells:
        for cl in classes:
            for thr, h in thr_h:
                d = c[(c.variant == variant) & (c.track == tr) & (c.group == g) & (c["class"] == cl) & (c.gap_gt_A == thr) & (c.horizon_bars == h)]
                if not len(d):
                    continue
                x = d.iloc[0]
                rows.append({"group": g, "track": tr, "class": cl, "gap >": thr, "bars": h, "n": int(x["n"]), "mean": x["mean"],
                             "median": x["median"], "share continue": x["share_continue"], "n contig": int(x["n_contig"]),
                             "mean contig": x["mean_contig"], "mean 1st half": x["mean_h1"], "n 1st": int(x["n_h1"]),
                             "mean 2nd half": x["mean_h2"], "n 2nd": int(x["n_h2"])})
    return md(pd.DataFrame(rows), "%.3f")


def spread_table():
    s = R("a8_spread_group.csv")
    s = s[s.group.isin(["fx_major_minor", "fx_cross", "index", "commodity", "share_us"]) & (s.n_instruments > 0)]
    s["cell"] = s.apply(lambda r: "%.2f (n=%d, h%d)" % (r.median_ratio_first_hour, r.n_instruments, round(r.median_modal_hour)), axis=1)
    p = s.pivot_table(index=["track", "group"], columns="weekday", values="cell", aggfunc="first").reset_index()
    p.columns = [("weekday %s" % c if isinstance(c, (int, np.integer)) else c) for c in p.columns]
    return md(p.fillna(""))


def a5_tables():
    s = R("a5_leadlag_summary.csv")
    s["k_bars"] = s["k_bars"].astype(str)
    summ = md(s.rename(columns={"n_meets_bar": "meets bar", "n_control_meets_bar": "control meets bar",
                                "n_same_sign_both_halves": "same sign both halves", "median_abs_corr_all": "median |corr|",
                                "max_abs_corr_all": "max |corr|"}), "%.3g")
    f = R("a5_leadlag_flags.csv")
    f = f[f.variant == "as_defined"].copy()
    f = f.reindex(f["corr_all"].abs().sort_values(ascending=False).index).head(14)
    top = md(f[["pair_type", "leader", "follower", "k_bars", "n_joined_bars", "corr_all", "corr_h1", "corr_h2", "same_time_corr_all",
                "control_corr_h1", "control_corr_h2"]], "%.3f")
    u = R("a5_leadlag_untested_pairs.csv")
    unt = u
    return summ, top, unt


def rs_table():
    r = R("a5_relative_strength.csv")
    r = r.rename(columns={"L_bars": "L", "n_instruments": "n_instr", "mean_participants": "avg names", "n_rebalances": "n reb.",
                          "mean_spread_A": "mean spread A", "t_stat": "t", "share_positive": "share >0", "mean_h1": "1st half",
                          "t_h1": "t 1st", "mean_h2": "2nd half", "t_h2": "t 2nd"})
    c = ["tf", "track", "group", "L", "n_instr", "avg names", "n reb.", "mean spread A", "t", "share >0", "1st half", "t 1st", "2nd half", "t 2nd"]
    return md(r[c], "%.3g")


def disp_table():
    x = R("a5_dispersion_by_year.csv")
    d = x[x.n_instruments >= 5]
    a = d.groupby(["track", "group"]).agg(years=("year", "count"), first=("year", "min"), last=("year", "max"),
                                          n_instr_last=("n_instruments", "last"), median_corr=("median_corr", "median"),
                                          median_abs_corr=("median_abs_corr", "median"), lowest_year=("median_corr", "min"),
                                          highest_year=("median_corr", "max")).reset_index()
    return md(a, "%.3g")


def main():
    idx = R("run_index.csv")
    a8, a5 = idx[idx.study == "A8"].iloc[0], idx[idx.study == "A5"].iloc[0]
    gt = lambda *a, **k: gap_table(*a, **k)
    summ, top, unt = a5_tables()
    txt = open(Path(__file__).with_name("findings_source.txt"), encoding="utf-8").read()
    rep = {
        "A8_RUN": a8.run_id, "A5_RUN": a5.run_id,
        "A8_WALL": "%.1f" % a8.wall_seconds, "A5_WALL": "%.1f" % a5.wall_seconds,
        "TOTAL_WALL": "%.1f" % idx[idx.study == "TOTAL"].iloc[0].wall_seconds,
        "GAP_AS_DEFINED": gt("as_defined", HEAD, ["all", "daily", "overnight", "weekend_holiday"]),
        "GAP_HOURLY": gt("hourly_years", ["index", "share_us"], ["all", "overnight", "weekend_holiday"]),
        "GAP_OTHER": gt("as_defined", ["commodity", "etf_us", "crypto", "share_europe_other"], ["all", "overnight", "weekend_holiday"]),
        "JUMP_AS_DEFINED": jump_table("as_defined", [("long", "fx_major_minor"), ("long", "fx_cross"), ("long", "index"),
                                                     ("long", "share_us"), ("recent", "share_us")],
                                      ["all", "daily", "overnight", "weekend_holiday"]),
        "JUMP_HOURLY": jump_table("hourly_years", [("long", "index"), ("long", "share_us")], ["all", "overnight", "weekend_holiday"]),
        "CONT_ALL": cont_table("as_defined", [("long", "fx_major_minor"), ("long", "fx_cross"), ("long", "index"),
                                              ("long", "share_us"), ("recent", "share_us")], ["all"]),
        "CONT_CLASS": cont_table("as_defined", [("long", "fx_major_minor"), ("long", "index")],
                                 ["daily", "overnight", "weekend_holiday"], thr_h=((0.5, 8), (0.5, 32))),
        "SPREAD": spread_table(),
        "A5_SUMMARY": summ, "A5_TOP": top,
        "A5_UNTESTED": md(unt[["variant", "x", "y", "reason"]]),
        "RS": rs_table(), "DISP": disp_table(),
    }
    for k, v in rep.items():
        txt = txt.replace("{{%s}}" % k, v)
    (Path(__file__).parent / "findings.md").write_text(txt, encoding="utf-8")
    print("written", len(txt))


if __name__ == "__main__":
    main()
