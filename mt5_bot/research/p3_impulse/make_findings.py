# -*- coding: utf-8 -*-
"""Tables for the s3y report from the logged tables of the run (nothing else is read). Usage: python -m research.p3_impulse.make_findings [output file]  (default: standard output)"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_impulse import signals as SGM

SG_NAMES = [SGM.def_name(d) for d in SGM.definitions()]

HERE = Path(__file__).resolve().parent
TABS = HERE / "tables"
LEVELS = (382, 500, 618, 1000)
HORIZONS = (8, 16, 32, 64)
WIN = ("00-06", "07-12", "13-18", "19-23")
BAR_H = {"M15": 0.25, "H1": 1.0}


def rd(n):
    return pd.read_csv(TABS / ("impulse_" + n), comment="#")


def md(df, fmt="%.3f"):
    if df is None or not len(df):
        return "(empty)\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if v is pd.NA:
                cells.append("")
            elif isinstance(v, (float, np.floating)):
                cells.append("" if not np.isfinite(v) else fmt % v)
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def share_table(p, by, horizons=HORIZONS, levels=LEVELS):
    rows = []
    for key, g in p.groupby(by, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        for H in horizons:
            for lv in levels:
                tag = "%d_%d" % (H, lv)
                rows.append({**dict(zip(by, key)), "H": H, "level": lv / 10.0, "events": len(g), "retrace_all": g["all_" + tag].mean(), "before_0.5A_excess": g["before_" + tag].mean(),
                             "control": g["ctrl_" + tag].mean(), "diff_all_minus_control": g["all_" + tag].mean() - g["ctrl_" + tag].mean(),
                             "median_bars": g.loc[g["bars_" + tag] > 0, "bars_" + tag].median(), "median_excess_A": g["exc_" + tag].median()})
    return pd.DataFrame(rows)


def main():
    L = []
    w = L.append
    p = pd.read_csv(TABS / "impulse_part1_events_partA.csv.gz", comment="#")
    p["window_name"] = p["window"].map(dict(enumerate(WIN)))
    p["tf"] = p["cell"].str.split(":").str[0]
    p["class"] = p["cell"].str.split(":").str[2]
    ec = rd("event_counts.csv")
    w("## Part 1 (part A only, not counted)\n")
    w("### Events per instrument-year (all history, both sides)\n")
    g = ec.groupby(["tf", "K"]).agg(instruments=("symbol", "nunique"), events=("events_all", "sum"), instrument_years=("years", lambda s: s.sum() / 2)).reset_index()
    g["events_per_instrument_year"] = g["events"] / g["instrument_years"]
    g["events_partA"] = ec.groupby(["tf", "K"])["events_partA"].sum().values
    w(md(g))
    w("### Retrace shares against the control, by timeframe and K (all part-A events)\n")
    w(md(share_table(p, ["tf", "K"], levels=LEVELS)))
    w("### Retrace shares against the control, by class of instrument (cell group), K=2 and K=3, H=32 and 64, levels 50 and 100\n")
    w(md(share_table(p, ["tf", "class", "K"], horizons=(32, 64), levels=(500, 1000))))
    for by, name in ((["window_name"], "hour window (event bar, UTC)"), (["trend"], "with / against the daily trend (EMA50 of completed daily bars)"), (["start"], "start of the run")):
        w("### Split by %s, H=32 and 64, levels 50 and 100\n" % name)
        w(md(share_table(p, ["tf", "K"] + by, horizons=(32, 64), levels=(500, 1000))))
    w("### Where the retrace rate beats the control the most (H=64, level 100, groups with at least 500 events)\n")
    cols = ["tf", "K", "class", "window_name", "trend", "start"]
    rows = []
    for key, g_ in p.groupby(cols, dropna=False):
        if len(g_) >= 500:
            rows.append({**dict(zip(cols, key)), "events": len(g_), "retrace_all": g_["all_64_1000"].mean(), "control": g_["ctrl_64_1000"].mean(), "diff": g_["all_64_1000"].mean() - g_["ctrl_64_1000"].mean(),
                         "before_0.5A_excess": g_["before_64_1000"].mean()})
    sp = pd.DataFrame(rows).sort_values("diff")
    w(md(pd.concat([sp.head(6), sp.tail(6)])))
    w("## Part 2 (counted)\n")
    cn = rd("counts.csv")
    w(md(cn, "%.4g"))
    wd = rd("definitions.csv.gz")
    wd["family"] = wd["exit"].str.replace(r"-.*", "", regex=True).str.replace("FADE0", "FADE-0").str.replace("FADE1", "FADE-1").str.replace("RET50", "RETEST-50").str.replace("RET100", "RETEST-100")
    w("### Per cell results, definitions with the highest part-A mean R as run (top 8) and the lowest (bottom 3)\n")
    cols = ["tf", "cell", "definition", "n_A", "mean_r_A", "mean_r_A_zero", "t_weekly_A", "n_B", "mean_r_B", "mean_r_B_zero", "pass_A"]
    s = wd.sort_values("mean_r_A")
    w(md(pd.concat([s.tail(8), s.head(3)])[cols]))
    w("### Pooled mean R by entry and target (trade-weighted over cells), K and filter 'all', by timeframe; parts A and B; net and zero cost\n")
    d = pd.read_csv(TABS / "impulse_trades_compact.csv.gz") if (TABS / "impulse_trades_compact.csv.gz").exists() else None

    def pooled(df, by, side=""):
        rows = []
        for key, g in df.groupby(by):
            key = key if isinstance(key, tuple) else (key,)
            r = dict(zip(by, key))
            for part in ("A", "B"):
                sfx = ("_" + side if side else "")
                n = g["n%s_%s" % (sfx, part)]
                r["n_" + part] = n.sum()
                for tag, col in (("net", "mean_r%s_%s" % (sfx, part)), ("zero", "mean_r%s_%s_zero" % (sfx, part))):
                    nn = g["n%s_%s%s" % (sfx, part, "_zero" if tag == "zero" else "")]
                    r["%s_%s" % (tag, part)] = (nn * g[col]).sum() / nn.sum() if nn.sum() > 0 else np.nan
            rows.append(r)
        return pd.DataFrame(rows)
    wd["tf_"] = wd["tf"]
    w(md(pooled(wd[wd["filter"] == "all"], ["tf", "K", "exit"])))
    w("### By filter (07-17 UTC event bar against none), pooled over entries and targets of a family\n")
    wd["fam2"] = wd["family"]
    w(md(pooled(wd, ["tf", "K", "filter", "fam2"])))
    w("### By class of instrument (cell group), pooled over K, filter, targets, by family\n")
    wd["cls"] = wd["cell"].str.split(":").str[2]
    w(md(pooled(wd, ["tf", "cls", "fam2"])))
    w("### Long and short (pooled over K, filter, targets), by family\n")
    for sd in ("long", "short"):
        t = pooled(wd, ["tf", "fam2"], sd)
        t.insert(2, "side", sd)
        w(md(t))
    if d is not None:
        d["definition"] = d["d"].map({i: x for i, x in enumerate(SG_NAMES)})
        d["hours"] = d["bars"] * d["tf"].map(BAR_H)
        g = d.groupby(["tf", "definition"]).agg(trades=("r", "size"), median_hold_hours=("hours", "median"), share_open_at_rollover=("open_at_rollover", "mean"), floored=("floored", "mean"),
                                                  wrong_side_stop=("wrong_side_stop", "mean")).reset_index()
        g["entry"] = g["definition"].str.split("|").str[2]
        g["k_filter"] = g["definition"].str.split("|").str[0] + g["definition"].str.split("|").str[1]
        c = wd.assign(cost_R=wd["mean_r_all_zero"] - wd["mean_r_all"], definition=wd["definition"]).groupby(["tf", "definition"]).apply(
            lambda x: pd.Series({"cost_per_trade_R": (x["n_all"] * x["cost_R"]).sum() / x["n_all"].sum()}), include_groups=False).reset_index()
        g = g.merge(c, on=["tf", "definition"])
        w("### Holding time, share open at the daily rollover, cost per trade in R (zero-cost mean R minus mean R as run), by entry and target (K=2, all hours; pooled over cells)\n")
        t = g[g["k_filter"] == "K2all"].drop(columns=["definition", "k_filter"])
        w(md(t[["tf", "entry", "trades", "median_hold_hours", "share_open_at_rollover", "cost_per_trade_R", "floored", "wrong_side_stop"]]))
        w("### Same, K=3, all hours\n")
        t = g[g["k_filter"] == "K3all"].drop(columns=["definition", "k_filter"])
        w(md(t[["tf", "entry", "trades", "median_hold_hours", "share_open_at_rollover", "cost_per_trade_R", "floored", "wrong_side_stop"]]))
    fn = rd("signal_funnel.csv.gz")
    f2 = fn[fn["definition"].str.startswith("K2|all|")].groupby(["tf", "definition"])[["events_in_scope", "signals", "taken", "stop_beyond_4A", "natural_target_behind_entry", "limit_not_filled", "entry_hour_fails_spread_test", "blocked_one_position"]].sum().reset_index()
    w("### Signal funnel (K=2, all hours, all cells)\n")
    w(md(f2, "%.0f"))
    return L, wd, p, d


if __name__ == "__main__":
    L, wd, p, d = main()
    print("\n".join(L))
