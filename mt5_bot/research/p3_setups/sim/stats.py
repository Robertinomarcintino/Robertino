# -*- coding: utf-8 -*-
"""Statistics of stage 3: per definition x cell x part x side, the survivor rule of s3c, the counts table.

Parts by ENTRY time (boundary = first second of part B, as stage 2): A = entry before the boundary, B = at or after it.
(Trades are not purged at the boundary: a part-A trade may exit after it; ``share_exit_after_boundary`` is reported.)
t = one-sample t of the weekly sums of R (stage-1 formula, ISO week of the entry bar, >= 10 weeks), share of instruments
positive = share of the instruments with at least one trade in that part whose sum of R is positive."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V

PARTS = ("A", "B", "all")
SIDES = ("long", "short", "both")
A_T_MIN, B_T_MIN, SHARE_MIN = 3.0, 2.0, 0.60
A_N_MIN, A_N_MIN_D1, B_N_MIN, B_N_MIN_D1 = 200, 60, 60, 30
P_A, P_B = M.P_A_CHANCE, M.P_B_CHANCE
STAT_COLS = ["n", "mean_r", "median_r", "win_rate", "pf", "mean_stop_A", "floor_share", "t_weekly", "n_weeks",
             "share_inst_pos", "n_inst"]


def block(r, t_entry, inst, stop_a, floor) -> dict:
    r = np.asarray(r, float)
    n = len(r)
    if n == 0:
        return {"n": 0, **{k: np.nan for k in STAT_COLS[1:]}, "n_weeks": 0, "n_inst": 0}
    t, w, mean = M.weekly_t_events(M.week_index(t_entry), r)
    _, inv = np.unique(np.asarray(inst), return_inverse=True)
    s = np.bincount(inv, r)
    return {"n": int(n), "mean_r": float(mean), "median_r": float(np.median(r)), "win_rate": float((r > 0).mean()),
            "pf": V.profit_factor(r), "mean_stop_A": float(np.mean(stop_a)), "floor_share": float(np.mean(floor)),
            "t_weekly": float(t), "n_weeks": int(w), "share_inst_pos": float((s > 0).mean()), "n_inst": int(len(s))}


def part_masks(t_entry, boundary: int) -> dict:
    t = np.asarray(t_entry, np.int64)
    return {"A": t < boundary, "B": t >= boundary, "all": np.ones(len(t), bool)}


def side_masks(side) -> dict:
    s = np.asarray(side)
    return {"long": s > 0, "short": s < 0, "both": np.ones(len(s), bool)}


def definition_rows(a: dict, boundary: int) -> list:
    """a: arrays of one definition in one cell (t_entry, t_exit, r, side, inst, stop_a, floor). 9 rows (part x side)."""
    pm, sm = part_masks(a["t_entry"], boundary), side_masks(a["side"])
    out = []
    for p in PARTS:
        for s in SIDES:
            m = pm[p] & sm[s]
            row = {"part": p, "side": s, **block(a["r"][m], a["t_entry"][m], a["inst"][m], a["stop_a"][m], a["floor"][m])}
            if p == "A" and s == "both":
                row["share_exit_after_boundary"] = float((a["t_exit"][m] >= boundary).mean()) if m.any() else np.nan
            out.append(row)
    return out


def reward_risk(r) -> float:
    r = np.asarray(r, float)
    w, l = r[r > 0], r[r < 0]
    if len(w) == 0 or len(l) == 0:
        return np.nan
    return float(w.mean() / -l.mean())


# ------------------------------------------------------------------------------------------
# survivor rule
# ------------------------------------------------------------------------------------------
def pass_a(n, mean, t, share, tf) -> np.ndarray:
    nmin = np.where(np.asarray(tf) == "D1", A_N_MIN_D1, A_N_MIN)
    with np.errstate(invalid="ignore"):
        return np.asarray((np.asarray(mean) > 0) & (np.asarray(t) >= A_T_MIN) & (np.asarray(n) >= nmin)
                          & (np.asarray(share) >= SHARE_MIN), bool)


def pass_b(n, mean, t, share, tf) -> np.ndarray:
    nmin = np.where(np.asarray(tf) == "D1", B_N_MIN_D1, B_N_MIN)
    with np.errstate(invalid="ignore"):
        return np.asarray((np.asarray(mean) > 0) & (np.asarray(t) >= B_T_MIN) & (np.asarray(n) >= nmin)
                          & (np.asarray(share) >= SHARE_MIN), bool)


KEYS = ["tf", "track", "group", "cell", "setup", "filter", "exit", "variant_id"]


def wide_table(results: pd.DataFrame) -> pd.DataFrame:
    """One row per definition x cell: both-sides stats of A / B / all, long and short means of A and B, rule flags."""
    r = results
    base = r[(r["part"] == "A") & (r["side"] == "both")][KEYS].copy().reset_index(drop=True)
    idx = r.set_index(KEYS + ["part", "side"])
    out = base.copy()

    def pull(part, side, col, name):
        s = idx.xs((part, side), level=("part", "side"))[col]
        out[name] = s.reindex(pd.MultiIndex.from_frame(base[KEYS])).to_numpy()

    for p in PARTS:
        for col in ("n", "mean_r", "median_r", "win_rate", "pf", "mean_stop_A", "floor_share", "t_weekly", "share_inst_pos", "n_inst"):
            pull(p, "both", col, "%s_%s" % (col, p))
    for p in ("A", "B"):
        for s in ("long", "short"):
            pull(p, s, "n", "n_%s_%s" % (s, p))
            pull(p, s, "mean_r", "mean_r_%s_%s" % (s, p))
    pull("A", "both", "share_exit_after_boundary", "share_exit_after_boundary")
    out["pass_A"] = pass_a(out["n_A"], out["mean_r_A"], out["t_weekly_A"], out["share_inst_pos_A"], out["tf"])
    out["pass_B"] = pass_b(out["n_B"], out["mean_r_B"], out["t_weekly_B"], out["share_inst_pos_B"], out["tf"])
    out["survivor"] = out["pass_A"] & out["pass_B"]
    return out


def chance(n_defs: float) -> tuple:
    a = n_defs * P_A
    return a, a * P_B


def counts_table(wide: pd.DataFrame) -> pd.DataFrame:
    """tested / passed A / survivors / expected by chance, for all definitions, per timeframe, per setup and per timeframe x setup.
    ``tested`` counts every definition x cell, including those with no trade."""
    rows = []

    def add(scope, d):
        n = len(d)
        ea, es = chance(n)
        rows.append({"scope": scope, "tested": n, "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                     "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es,
                     "defs_with_no_trade": int((d["n_all"].fillna(0) == 0).sum())})

    add("all", wide)
    for tf, d in wide.groupby("tf", sort=True):
        add("tf=" + tf, d)
    for s, d in wide.groupby("setup", sort=True):
        add("setup=" + s, d)
    for (tf, s), d in wide.groupby(["tf", "setup"], sort=True):
        add("tf=%s setup=%s" % (tf, s), d)
    return pd.DataFrame(rows)


def setup_summary(wide: pd.DataFrame) -> pd.DataFrame:
    """Per setup over all cells and definitions: counts, pooled (trade-weighted) mean R of parts A and B, and best / worst
    definition by part-A mean R among definitions with enough part-A trades (>= the part-A minimum)."""
    rows = []
    for s, d in wide.groupby("setup", sort=True):
        nA, nB = d["n_A"].fillna(0).to_numpy(), d["n_B"].fillna(0).to_numpy()
        mA, mB = d["mean_r_A"].fillna(0).to_numpy(), d["mean_r_B"].fillna(0).to_numpy()
        nmin = np.where(d["tf"] == "D1", A_N_MIN_D1, A_N_MIN)
        el = d[d["n_A"].fillna(0).to_numpy() >= nmin]
        row = {"setup": s, "definitions": len(d), "cells": d["cell"].nunique(), "timeframes": ",".join(sorted(d["tf"].unique())),
               "defs_with_enough_A_trades": len(el), "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
               "n_trades_A": int(nA.sum()), "n_trades_B": int(nB.sum()),
               "pooled_mean_r_A": float((nA * mA).sum() / nA.sum()) if nA.sum() else np.nan,
               "pooled_mean_r_B": float((nB * mB).sum() / nB.sum()) if nB.sum() else np.nan,
               "defs_mean_r_positive_in_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()),
               "defs_enough_A_positive_in_A_and_B": int(((el["mean_r_A"] > 0) & (el["mean_r_B"] > 0)).sum())}
        for tag, pick in (("best", el["mean_r_A"].idxmax() if len(el) and el["mean_r_A"].notna().any() else None),
                          ("worst", el["mean_r_A"].idxmin() if len(el) and el["mean_r_A"].notna().any() else None)):
            if pick is None:
                for k in ("variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B"):
                    row["%s_%s" % (tag, k)] = np.nan if k != "variant_id" else ""
            else:
                x = d.loc[pick]
                for k in ("variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B"):
                    row["%s_%s" % (tag, k)] = x[k]
        rows.append(row)
    return pd.DataFrame(rows)
