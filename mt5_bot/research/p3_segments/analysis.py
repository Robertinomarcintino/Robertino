# -*- coding: utf-8 -*-
"""s3ac part 1 aggregation: per instrument x segment, per class, by day of week, by year, the selection rule and the chance counts. Pure functions on the instance table (part A only)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from research.p3_search import mining as M

MIN_YEAR_N = 20          # a calendar year counts for the 'positive in at least 60% of the part-A years' test with at least this many instances
MIN_YEARS = 3
SEL_T, SEL_SHARE, SEL_COST_MULT = 3.0, 0.60, 2.0


def wk(t_entry, x) -> tuple:
    t, w, mean = M.weekly_t_events(M.week_index(np.asarray(t_entry)), np.asarray(x, float))
    return t, w


def block(g: pd.DataFrame) -> dict:
    t_long, w = wk(g["t_entry"], g["ret_d"])
    return {"n": len(g), "mean_ret_d": float(g["ret_d"].mean()), "mean_ret_pct": float(g["ret_pct"].mean()), "t_weekly_long": t_long, "n_weeks": w,
            "share_days_positive": float((g["ret_d"] > 0).mean()), "mean_cost_long_d": float(g["cost_long_d"].mean()), "mean_cost_short_d": float(g["cost_short_d"].mean()),
            "net_long_d": float(g["ret_d"].mean() - g["cost_long_d"].mean()), "net_short_d": float(-g["ret_d"].mean() - g["cost_short_d"].mean())}


def year_share(g: pd.DataFrame, sign: int) -> tuple:
    y = g.groupby("year")["ret_d"].agg(["mean", "size"])
    y = y[y["size"] >= MIN_YEAR_N]
    if len(y) == 0:
        return np.nan, 0
    return float((sign * y["mean"] > 0).mean()), int(len(y))


def cells_table(fr: pd.DataFrame, cls: dict) -> pd.DataFrame:
    rows = []
    for (sym, seg), g in fr.groupby(["symbol", "segment"], sort=False):
        b = block(g)
        row = {"class": cls[sym], "symbol": sym, "segment": seg, **b}
        for side, sign in (("long", 1), ("short", -1)):
            ys, ny = year_share(g, sign)
            gross = sign * b["mean_ret_d"]
            cost = b["mean_cost_" + side + "_d"]
            t_side = sign * b["t_weekly_long"]
            row.update({"gross_" + side + "_d": gross, "t_" + side: t_side, "years_positive_" + side: ys, "n_years_" + side: ny,
                        "sel_cost_" + side: bool(gross > SEL_COST_MULT * cost), "sel_t_" + side: bool(np.isfinite(t_side) and t_side >= SEL_T),
                        "sel_years_" + side: bool(np.isfinite(ys) and ys >= SEL_SHARE and ny >= MIN_YEARS)})
            row["carried_" + side] = bool(row["sel_cost_" + side] and row["sel_t_" + side] and row["sel_years_" + side])
        rows.append(row)
    return pd.DataFrame(rows)


def class_table(fr: pd.DataFrame, cls: dict) -> pd.DataFrame:
    f = fr.assign(**{"class": fr["symbol"].map(cls)})
    rows = []
    for (c, seg), g in f.groupby(["class", "segment"], sort=False):
        rows.append({"class": c, "segment": seg, "instruments": g["symbol"].nunique(), **block(g)})
    return pd.DataFrame(rows)


def dow_table(fr: pd.DataFrame, cls: dict) -> pd.DataFrame:
    f = fr.assign(**{"class": fr["symbol"].map(cls)})
    return f.groupby(["class", "segment", "dow"]).agg(n=("ret_d", "size"), mean_ret_d=("ret_d", "mean"), mean_ret_pct=("ret_pct", "mean"), mean_cost_long_d=("cost_long_d", "mean")).reset_index()


def year_table(fr: pd.DataFrame, cls: dict) -> pd.DataFrame:
    f = fr.assign(**{"class": fr["symbol"].map(cls)})
    return f.groupby(["class", "segment", "year"]).agg(n=("ret_d", "size"), mean_ret_d=("ret_d", "mean"), mean_ret_pct=("ret_pct", "mean"), mean_cost_long_d=("cost_long_d", "mean")).reset_index()


def chance_counts(cells: pd.DataFrame) -> pd.DataFrame:
    """Instrument x segment cells looked at; how many have |t| >= 2 and >= 3 (two-sided, weekly t of the segment return) and how many are expected by chance (Student t, weeks - 1 degrees of freedom)."""
    rows = []
    for scope, d in [("all", cells)] + [("class=" + k, v) for k, v in cells.groupby("class")] + [("segment=" + k, v) for k, v in cells.groupby("segment")]:
        d = d[np.isfinite(d["t_weekly_long"])]
        df = np.maximum(d["n_weeks"].to_numpy() - 1, 1)
        a = np.abs(d["t_weekly_long"].to_numpy())
        rows.append({"scope": scope, "cells": len(d), "abs_t_ge_2": int((a >= 2).sum()), "abs_t_ge_3": int((a >= 3).sum()),
                     "expected_ge_2": float((2 * sps.t.sf(2.0, df)).sum()), "expected_ge_3": float((2 * sps.t.sf(3.0, df)).sum()),
                     "positive_t_ge_2": int((d["t_weekly_long"] >= 2).sum()), "negative_t_le_minus2": int((d["t_weekly_long"] <= -2).sum())})
    return pd.DataFrame(rows)
