# -*- coding: utf-8 -*-
"""Descriptive tables of the weekday run (pure functions on the wide definition table of research/p3_setups/sim/stats.py; every number is a
function of a logged run's tables). Decisions WS-7 .. WS-9 (fixed before the first run):
 * 'complete' base definition: all five weekday definitions have >= 1 trade in part A and in part B.
 * best weekday of part A = highest mean R in part A (ties: earliest weekday). 'Above the others in part B' (primary) = its part-B mean R is
   strictly greater than the unweighted mean of the other four weekdays' part-B mean R; secondary = greater than the trade-weighted mean R of all
   part-B trades of the other four. Expected under no persistence: 50% (exact two-sided binomial p shown; base definitions share signals and
   are not independent, so the p is descriptive only).
 * rank correlation = Spearman (average ranks) over the five weekday mean R, part A vs part B, per complete base definition; constant vectors
   are undefined and excluded (counted); averaged over base definitions per cell.
 * strongest / weakest weekday definitions: by part-A mean R among those with n_A >= 200 (the part-A trade minimum of the survivor rule)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from research.p3_setups.sim import stats

from . import ws

N_MIN_A = stats.A_N_MIN


def add_keys(wide: pd.DataFrame) -> pd.DataFrame:
    w = wide.copy()
    sp = w["setup"].str.split("@", expand=True)
    w["base_setup"] = sp[0]
    w["wd"] = sp[1].map({n: k for k, n in enumerate(ws.WD)}).astype(int)
    w["weekday"] = sp[1]
    w["base_id"] = w["base_setup"] + "|" + w["filter"] + "|" + w["exit"] + "|" + w["cell"]
    return w


def by_weekday(wide: pd.DataFrame, wide0: pd.DataFrame | None = None, unf: pd.DataFrame | None = None, unf0: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per base definition: n and mean R (parts A, B; net; zero cost where given) per weekday, and the unfiltered definition beside it."""
    w = add_keys(wide)
    cols = ["n_A", "mean_r_A", "n_B", "mean_r_B"]
    out = w[["base_id", "base_setup", "filter", "exit", "cell"]].drop_duplicates("base_id").set_index("base_id")
    for name in ws.WD:
        d = w[w["weekday"] == name].set_index("base_id")
        for c in cols:
            out[c + "_" + name] = d[c]
        if wide0 is not None:
            d0 = add_keys(wide0)
            d0 = d0[d0["weekday"] == name].set_index("base_id")
            for c in cols:
                out[c + "_zero_" + name] = d0[c]
    for tag, u in (("unf", unf), ("unf_zero", unf0)):
        if u is not None:
            uu = u.copy()
            uu["base_id"] = uu["setup"] + "|" + uu["filter"] + "|" + uu["exit"] + "|" + uu["cell"]
            uu = uu.set_index("base_id")
            for c in cols:
                out["%s_%s" % (c, tag)] = uu[c]
    return out.reset_index()


def rank_corr(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return float("nan")
    ra, rb = sps.rankdata(a), sps.rankdata(b)
    return float(np.corrcoef(ra, rb)[0, 1])


def persistence(byw: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in byw.itertuples(index=False):
        d = r._asdict()
        nA = np.array([d["n_A_" + n] for n in ws.WD], float)
        nB = np.array([d["n_B_" + n] for n in ws.WD], float)
        mA = np.array([d["mean_r_A_" + n] for n in ws.WD], float)
        mB = np.array([d["mean_r_B_" + n] for n in ws.WD], float)
        complete = bool((np.nan_to_num(nA) >= 1).all() and (np.nan_to_num(nB) >= 1).all())
        row = {"base_id": d["base_id"], "cell": d["cell"], "base_setup": d["base_setup"], "complete": complete}
        if complete:
            b = int(np.argmax(mA))                      # first maximum = earliest weekday
            oth = [q for q in range(5) if q != b]
            row.update({"best_weekday_A": ws.WD[b], "mean_r_B_of_best": mB[b], "mean_r_B_others_unweighted": float(mB[oth].mean()),
                        "mean_r_B_others_pooled": float((nB[oth] * mB[oth]).sum() / nB[oth].sum()),
                        "spearman_A_B": rank_corr(mA, mB)})
            row["above_primary"] = bool(mB[b] > row["mean_r_B_others_unweighted"])
            row["above_secondary"] = bool(mB[b] > row["mean_r_B_others_pooled"])
        rows.append(row)
    return pd.DataFrame(rows)


def persistence_summary(pers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for scope, g in [("all", pers)] + [(c, d) for c, d in pers.groupby("cell")]:
        c = g[g["complete"]]
        n = len(c)
        row = {"scope": scope, "base_definitions": len(g), "complete": n}
        for tag in ("primary", "secondary"):
            k = int(c["above_" + tag].sum()) if n else 0
            row["best_A_above_others_B_%s" % tag] = k
            row["expected_by_chance_50pct_%s" % tag] = n * 0.5
            row["share_%s" % tag] = k / n if n else np.nan
            row["binomial_p_two_sided_%s" % tag] = float(sps.binomtest(k, n, 0.5).pvalue) if n else np.nan
        rho = c["spearman_A_B"].dropna() if n else pd.Series(dtype=float)
        row.update({"spearman_defined": int(len(rho)), "spearman_undefined": int(n - len(rho)), "mean_spearman_A_B": float(rho.mean()) if len(rho) else np.nan,
                    "share_spearman_positive": float((rho > 0).mean()) if len(rho) else np.nan})
        rows.append(row)
    return pd.DataFrame(rows)


def _pooled(g, mcol, ncol):
    n = g[ncol].fillna(0).to_numpy()
    m = g[mcol].fillna(0).to_numpy()
    return (n * m).sum() / n.sum() if n.sum() else np.nan


def cell_weekday_means(wide: pd.DataFrame, wide0: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per cell (and all) x weekday: mean R averaged over base definitions (unweighted; definitions with trades) and trade-weighted pooled, parts A and B."""
    w = add_keys(wide)
    if wide0 is not None and "n_A_zero" not in w.columns:
        z = add_keys(wide0)[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B"]].rename(columns=lambda c: c if c == "variant_id" else c + "_zero")
        w = w.merge(z, on="variant_id", how="left")
    rows = []
    for scope, g0 in [("all", w)] + [(c, d) for c, d in w.groupby("cell")]:
        for name in ws.WD:
            g = g0[g0["weekday"] == name]
            row = {"scope": scope, "weekday": name, "base_definitions": len(g)}
            for p in ("A", "B"):
                has = g["n_" + p].fillna(0) > 0
                row["mean_of_base_means_" + p] = float(g.loc[has, "mean_r_" + p].mean()) if has.any() else np.nan
                row["pooled_mean_r_" + p] = _pooled(g, "mean_r_" + p, "n_" + p)
                row["n_trades_" + p] = int(g["n_" + p].fillna(0).sum())
                if "n_A_zero" in w.columns:
                    row["pooled_mean_r_zero_" + p] = _pooled(g, "mean_r_%s_zero" % p, "n_%s_zero" % p)
            rows.append(row)
    return pd.DataFrame(rows)


def family_weekday(wide: pd.DataFrame, unf: pd.DataFrame | None = None, by_cell: bool = False) -> pd.DataFrame:
    """Pooled (trade-weighted) mean R per setup family and weekday, parts A and B; the unfiltered pooled value of the family beside it."""
    w = add_keys(wide)
    keys = ["cell", "base_setup"] if by_cell else ["base_setup"]
    rows = []
    for k, g in w.groupby(keys + ["weekday"], sort=True):
        k = k if isinstance(k, tuple) else (k,)
        row = dict(zip(keys + ["weekday"], k))
        for p in ("A", "B"):
            row["n_trades_" + p] = int(g["n_" + p].fillna(0).sum())
            row["pooled_mean_r_" + p] = _pooled(g, "mean_r_" + p, "n_" + p)
        rows.append(row)
    out = pd.DataFrame(rows)
    if unf is not None:
        u = unf.rename(columns={"setup": "base_setup"})
        rows = []
        for k, g in u.groupby(keys, sort=True):
            k = k if isinstance(k, tuple) else (k,)
            row = dict(zip(keys, k))
            for p in ("A", "B"):
                row["unfiltered_n_trades_" + p] = int(g["n_" + p].fillna(0).sum())
                row["unfiltered_pooled_mean_r_" + p] = _pooled(g, "mean_r_" + p, "n_" + p)
            rows.append(row)
        out = out.merge(pd.DataFrame(rows), on=keys, how="left")
    return out


def extremes(wide: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    w = add_keys(wide)
    e = w[w["n_A"].fillna(0) >= N_MIN_A].sort_values(["mean_r_A", "variant_id"], ascending=[False, True])
    cols = ["variant_id", "cell", "weekday", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "pass_A", "pass_B"]
    return pd.concat([e.head(k).assign(rank="strongest"), e.tail(k).iloc[::-1].assign(rank="weakest")])[["rank"] + cols]


def counts(wide: pd.DataFrame) -> pd.DataFrame:
    """tested / passed A / survivors / expected by luck: all, per cell, per setup family, per weekday, per cell x weekday."""
    w = add_keys(wide)
    rows = []

    def add(scope, d):
        ea, es = stats.chance(len(d))
        rows.append({"scope": scope, "tested": len(d), "passed_A": int(d["pass_A"].sum()), "survivors": int(d["survivor"].sum()),
                     "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es, "defs_with_no_trade": int((d["n_all"].fillna(0) == 0).sum())})

    add("all", w)
    for c, d in w.groupby("cell"):
        add("cell=" + c, d)
    for s, d in w.groupby("base_setup"):
        add("setup=" + s, d)
    for n in ws.WD:
        add("weekday=" + n, w[w["weekday"] == n])
    for (c, n), d in w.groupby(["cell", "weekday"]):
        add("cell=%s weekday=%s" % (c, n), d)
    return pd.DataFrame(rows)
