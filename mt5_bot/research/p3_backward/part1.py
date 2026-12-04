# -*- coding: utf-8 -*-
"""s3aa part 1 (descriptive, part A only, not counted). Works on part-A arrays only (the part-B arrays stay behind the guard)."""
from __future__ import annotations

from itertools import combinations
from math import erfc, sqrt

import numpy as np
import pandas as pd

from research.p3_search import mining as M

MIN_WEEKS = 10
P2, P3 = erfc(2.0 / sqrt(2.0)), erfc(3.0 / sqrt(2.0))       # two-sided normal tail beyond t 2 and t 3
LABS = {"UP": 1, "DOWN": 2}


def fifth_edges(x: np.ndarray) -> np.ndarray:
    """Limits of the fifths of one instrument from part A: unique values of the 20/40/60/80 % quantiles (a discrete feature gets fewer bins)."""
    return np.unique(np.quantile(x[np.isfinite(x)], [0.2, 0.4, 0.6, 0.8]))


def bins_per_instrument(X: np.ndarray, inst: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Fifth number (0..4, or fewer distinct bins) per row, limits per instrument from the rows given (part A, valid)."""
    out = np.full(X.shape, -1, np.int8)
    for ii in np.unique(inst):
        m = (inst == ii) & valid
        if not m.any():
            continue
        for j in range(X.shape[1]):
            e = fifth_edges(X[m, j].astype(np.float64))
            out[m, j] = np.searchsorted(e, X[m, j], side="right")
    return out


def wk_t(week_codes: np.ndarray, dev: np.ndarray) -> tuple:
    """(t of the weekly sums of dev, number of weeks). Same statistic as the stage-1 weekly t (one-sample t over the weeks that have rows)."""
    if len(dev) == 0:
        return np.nan, 0
    t, W, _ = M.weekly_t_events(week_codes, dev, MIN_WEEKS)
    return t, W


def single_effects(names, bins, lab, week, valid, base) -> pd.DataFrame:
    rows = []
    v = valid
    for j, nm in enumerate(names):
        b = bins[:, j]
        for k in np.unique(b[v]):
            m = v & (b == k)
            for sname, code in LABS.items():
                y = (lab[m] == code).astype(float)
                t, W = wk_t(week[m], y - base[sname])
                rows.append({"feature": nm, "bin": int(k), "side": sname, "n": int(m.sum()), "rate": float(y.mean()), "base": base[sname], "diff": float(y.mean() - base[sname]),
                             "t_weekly": t, "n_weeks": W})
    return pd.DataFrame(rows)


def chance_counts(t: np.ndarray) -> dict:
    t = np.asarray(t, float)
    t = t[np.isfinite(t)]
    n = len(t)
    return {"n_cells": n, "beyond_t2": int((np.abs(t) > 2).sum()), "beyond_t3": int((np.abs(t) > 3).sum()), "expected_t2": n * P2, "expected_t3": n * P3}


def pair_effects(names, bins, lab, week, valid, base, top: list) -> pd.DataFrame:
    rows = []
    v = valid
    idx = {n: j for j, n in enumerate(names)}
    for f1, f2 in combinations(top, 2):
        b1, b2 = bins[:, idx[f1]], bins[:, idx[f2]]
        code = b1.astype(np.int16) * 16 + b2
        for c in np.unique(code[v]):
            m = v & (code == c)
            for sname, lc in LABS.items():
                y = (lab[m] == lc).astype(float)
                t, W = wk_t(week[m], y - base[sname])
                rows.append({"f1": f1, "f2": f2, "bin1": int(c // 16), "bin2": int(c % 16), "side": sname, "n": int(m.sum()), "rate": float(y.mean()), "base": base[sname],
                             "diff": float(y.mean() - base[sname]), "t_weekly": t, "n_weeks": W})
    return pd.DataFrame(rows)


def before_moves(X_by_inst: list, lab_by_inst: list, valid_by_inst: list, names) -> pd.DataFrame:
    """Mean of every feature over the 20 bars ending at the decision bar, grouped by the label of the decision bar (UP, DOWN, NONE), part A only.
    z: features standardised per instrument with part-A mean and sd of the valid rows (so units are comparable); raw: the mean in feature units."""
    acc = {k: [np.zeros(len(names)), 0, np.zeros(len(names))] for k in ("UP", "DOWN", "NONE")}
    for X, lab, val in zip(X_by_inst, lab_by_inst, valid_by_inst):
        if val.sum() < 50:
            continue
        mu, sd = np.nanmean(X[val], axis=0), np.nanstd(X[val], axis=0)
        Z = (X - mu) / np.where(sd > 0, sd, np.nan)
        rz = pd.DataFrame(Z).rolling(20, min_periods=20).mean().to_numpy()
        rr = pd.DataFrame(X.astype(np.float64)).rolling(20, min_periods=20).mean().to_numpy()
        ok = val & np.isfinite(rz).all(axis=1)
        for k, code in (("UP", 1), ("DOWN", 2), ("NONE", 0)):
            m = ok & (lab == code)
            acc[k][0] += rz[m].sum(axis=0)
            acc[k][2] += rr[m].sum(axis=0)
            acc[k][1] += int(m.sum())
    out = pd.DataFrame({"feature": names})
    for k in ("UP", "DOWN", "NONE"):
        n = acc[k][1]
        out["z_mean_" + k] = acc[k][0] / n if n else np.nan
        out["raw_mean_" + k] = acc[k][2] / n if n else np.nan
        out["n_" + k] = n
    out["z_UP_minus_NONE"] = out["z_mean_UP"] - out["z_mean_NONE"]
    out["z_DOWN_minus_NONE"] = out["z_mean_DOWN"] - out["z_mean_NONE"]
    return out


def run_part1(names, X, lab, t, inst, valid, week, X_by_inst, lab_by_inst, valid_by_inst) -> dict:
    """All arrays are part A. valid rows only enter the counts."""
    v = valid
    base = {k: float((lab[v] == c).mean()) for k, c in LABS.items()}
    base_rows = [{"scope": "pooled", "n": int(v.sum()), "UP": base["UP"], "DOWN": base["DOWN"], "NONE": float((lab[v] == 0).mean())}]
    for ii in np.unique(inst[v]):
        m = v & (inst == ii)
        base_rows.append({"scope": "inst%d" % ii, "n": int(m.sum()), "UP": float((lab[m] == 1).mean()), "DOWN": float((lab[m] == 2).mean()), "NONE": float((lab[m] == 0).mean())})
    bins = bins_per_instrument(X, inst, v)
    single = single_effects(names, bins, lab, week, v, base)
    cc = chance_counts(single["t_weekly"].to_numpy())
    eff = single.assign(abs_t=single["t_weekly"].abs()).groupby("feature")["abs_t"].max().sort_values(ascending=False)
    top = list(eff.index[:10])
    pairs = pair_effects(names, bins, lab, week, v, base, top)
    pc = chance_counts(pairs["t_weekly"].to_numpy())
    bm = before_moves(X_by_inst, lab_by_inst, valid_by_inst, names)
    strongest = single.assign(abs_t=single["t_weekly"].abs()).sort_values("abs_t", ascending=False).head(5)
    return {"base": pd.DataFrame(base_rows), "single": single, "single_counts": cc, "top10": top, "pairs": pairs, "pair_counts": pc, "before": bm, "strongest": strongest,
            "base_rates": base}


def per_instrument_counts(names, X, lab, t, inst, valid, syms) -> pd.DataFrame:
    """Per instrument (part A only): base rates and the number of its own fifth cells beyond t 2 / t 3 (limits and base rate of the instrument itself)."""
    rows = []
    week = M.week_index(t)
    for ii in np.unique(inst[valid]):
        m = valid & (inst == ii)
        if m.sum() < 200:
            rows.append({"symbol": syms[int(ii)], "n": int(m.sum())})
            continue
        base = {k: float((lab[m] == c).mean()) for k, c in LABS.items()}
        Xi = X[m]
        bins = bins_per_instrument(Xi, np.zeros(len(Xi), np.int16), np.ones(len(Xi), bool))
        s = single_effects(names, bins, lab[m], week[m], np.ones(int(m.sum()), bool), base)
        cc = chance_counts(s["t_weekly"].to_numpy())
        rows.append({"symbol": syms[int(ii)], "n": int(m.sum()), "UP": base["UP"], "DOWN": base["DOWN"], **cc})
    return pd.DataFrame(rows)
