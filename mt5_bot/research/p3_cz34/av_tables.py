# -*- coding: utf-8 -*-
"""Study 3av: statistics and tables from the compact trade tables of ``av_runner`` (readings r7, r15..r18 in ``readings_3av.txt``)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from research.p3_cz34 import av_runner as AR
from research.p3_cz34 import av_strategy as AVS
from research.p3_setups.sim import stats
from research.p3_search2 import conv as V

ENTRY_NAMES = {"E1": "E1 his entries", "E2": "E2 random entries (mean of 20 draws)", "E3": "E3 plain 20-bar breakout"}
EXIT_NAMES = {"T1": "T1 his 5-stage trail", "T2": "T2 his trail, stage 2 off", "T3": "T3 target 2 R (3u ENTRY)", "T4": "T4 trail 3 ATR14 on highest close", "T5": "T5 time exit 20 bars"}
PARTS = ("A", "B")


def arr_of(g: pd.DataFrame) -> dict:
    n = len(g)
    return {"t_entry": g["t_entry"].to_numpy(np.int64), "t_exit": g["t_exit"].to_numpy(np.int64), "r": g["r"].to_numpy(float), "side": g["side"].to_numpy(int),
            "inst": g["inst"].to_numpy(int), "stop_a": g["stop_a"].to_numpy(float), "floor": np.zeros(n)}


def _blocks(g: pd.DataFrame, bnd: int) -> dict:
    """Flat statistics of one definition x cell (or pooled trades): part A / B / all, side both (+ long, short means)."""
    a = arr_of(g)
    rows = stats.definition_rows(a, bnd)
    out = {}
    r = a["r"]
    bars = g["bars"].to_numpy(float)
    pm = stats.part_masks(a["t_entry"], bnd)
    for q in rows:
        p, s = q["part"], q["side"]
        if s == "both":
            for k in ("n", "mean_r", "median_r", "win_rate", "pf", "t_weekly", "share_inst_pos", "n_inst"):
                out["%s_%s" % (k, p)] = q[k]
            m = pm[p]
            w, l = r[m & (r > 0)], r[m & (r < 0)]
            out["mean_win_%s" % p] = float(w.mean()) if len(w) else np.nan
            out["mean_loss_%s" % p] = float(l.mean()) if len(l) else np.nan
            out["mean_bars_%s" % p] = float(bars[m].mean()) if m.any() else np.nan
            if p == "A":
                out["share_exit_after_boundary"] = q.get("share_exit_after_boundary", np.nan)
        elif p in ("A", "B"):
            out["n_%s_%s" % (s, p)] = q["n"]
            out["mean_r_%s_%s" % (s, p)] = q["mean_r"]
    out["reward_risk_all"] = stats.reward_risk(r)
    return out


def definition_stats(gc: pd.DataFrame, g0: pd.DataFrame, bnd: int) -> dict:
    """Costs pass ``gc`` and zero-cost pass ``g0`` of one definition in one cell."""
    d = _blocks(gc, bnd)
    z = _blocks(g0, bnd) if len(g0) else {}
    for p in ("A", "B", "all"):
        d["n_%s_zero" % p] = z.get("n_%s" % p, 0)
        d["mean_r_%s_zero" % p] = z.get("mean_r_%s" % p, np.nan)
    return d


def apply_rule(w: pd.DataFrame) -> pd.DataFrame:
    w = w.copy()
    w["pass_A"] = stats.pass_a(w["n_A"], w["mean_r_A"], w["t_weekly_A"], w["share_inst_pos_A"], w["tf"])
    w["pass_B"] = stats.pass_b(w["n_B"], w["mean_r_B"], w["t_weekly_B"], w["share_inst_pos_B"], w["tf"])
    w["survivor"] = w["pass_A"] & w["pass_B"]
    return w


def build_wide(per_draw: pd.DataFrame) -> pd.DataFrame:
    """One row per entry x exit x cell. E1 / E3 = their single row; E2 = mean over the draws of every numeric column (r7) with spread columns. The survivor rule is applied
    to the (averaged) numbers; ``share_draws_pass_A`` shows how many single draws pass."""
    keys = ["tf", "track", "group", "cell", "setup", "filter", "exit", "variant_id"]
    pd_ = apply_rule(per_draw)
    rows = []
    for _, g in pd_.groupby(keys, sort=False):
        if len(g) == 1:
            r = g.iloc[0].to_dict()
            r.update(n_draws=1, share_draws_pass_A=np.nan, share_draws_pass_B=np.nan)
            for p in ("A", "B", "all"):
                r["sd_mean_r_%s" % p] = r["min_mean_r_%s" % p] = r["max_mean_r_%s" % p] = np.nan
            rows.append(r)
            continue
        r = {k: g[k].iloc[0] for k in keys}
        num = [c for c in g.columns if c not in keys + ["draw", "pass_A", "pass_B", "survivor"] and pd.api.types.is_numeric_dtype(g[c])]
        for c in num:
            r[c] = float(np.nanmean(g[c].to_numpy(float))) if g[c].notna().any() else np.nan
        for p in ("A", "B", "all"):
            m = g["mean_r_%s" % p].to_numpy(float)
            r["sd_mean_r_%s" % p], r["min_mean_r_%s" % p], r["max_mean_r_%s" % p] = float(np.nanstd(m, ddof=1)), float(np.nanmin(m)), float(np.nanmax(m))
        r["n_draws"] = int(len(g))
        r["share_draws_pass_A"], r["share_draws_pass_B"] = float(g["pass_A"].mean()), float(g["pass_B"].mean())
        rows.append(r)
    w = pd.DataFrame(rows)
    return apply_rule(w.drop(columns=[c for c in ("pass_A", "pass_B", "survivor") if c in w.columns]))


def positive_counts(w: pd.DataFrame) -> pd.DataFrame:
    """Definitions x cells with positive mean R after costs in A, in B, in both; the same at zero cost (r15)."""
    rows = []

    def add(scope, d):
        rows.append({"scope": scope, "definitions": len(d),
                     "pos_A": int((d["mean_r_A"] > 0).sum()), "pos_B": int((d["mean_r_B"] > 0).sum()), "pos_A_and_B": int(((d["mean_r_A"] > 0) & (d["mean_r_B"] > 0)).sum()),
                     "pos_A_zero_cost": int((d["mean_r_A_zero"] > 0).sum()), "pos_B_zero_cost": int((d["mean_r_B_zero"] > 0).sum()),
                     "pos_A_and_B_zero_cost": int(((d["mean_r_A_zero"] > 0) & (d["mean_r_B_zero"] > 0)).sum())})
    add("all", w)
    for s, d in w.groupby("setup", sort=True):
        add("entry=" + s, d)
    for s, d in w.groupby("exit", sort=True):
        add("exit=" + s, d)
    for (s, x), d in w.groupby(["setup", "exit"], sort=True):
        add("entry=%s exit=%s" % (s, x), d)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ pooled over cells
def pooled_stats(g: pd.DataFrame, part: str, g0: pd.DataFrame | None = None) -> dict:
    """Pooled over cells: trades of one part (column ``part`` 0 = A, 1 = B)."""
    m = g[g["part"] == (0 if part == "A" else 1)]
    out = {"n": int(len(m))}
    if not len(m):
        return {**out, **{k: np.nan for k in ("mean_r", "mean_r_zero", "win_rate", "t_weekly", "mean_win", "mean_loss", "mean_bars", "n_zero")}}
    r = m["r"].to_numpy(float)
    b = stats.block(r, m["t_entry"].to_numpy(np.int64), m["inst"].to_numpy(int), m["stop_a"].to_numpy(float), np.zeros(len(m)))
    w, l = r[r > 0], r[r < 0]
    out.update(mean_r=float(r.mean()), win_rate=float((r > 0).mean()), t_weekly=b["t_weekly"], mean_win=float(w.mean()) if len(w) else np.nan,
               mean_loss=float(l.mean()) if len(l) else np.nan, mean_bars=float(m["bars"].mean()), n_zero=0, mean_r_zero=np.nan)
    if g0 is not None and len(g0):
        z = g0[g0["part"] == (0 if part == "A" else 1)]
        out["n_zero"], out["mean_r_zero"] = int(len(z)), float(z["r"].mean()) if len(z) else np.nan
    return out


def pooled_table(ALL: pd.DataFrame, tf: str) -> pd.DataFrame:
    """Pooled over the cells of the timeframe, per entry x exit x part. E2: mean over the draws, with the spread over the draws of the pooled mean R."""
    rows = []
    for (e, x), g in ALL.groupby(["entry", "exit"], sort=True):
        ge, gx = AR.CODE_ENTRY[e], AR.CODE_EXIT[x]
        for part in PARTS:
            if ge == "E2":
                ds = []
                for d, gd in g[~g["zero"]].groupby("draw", sort=True):
                    z = g[g["zero"] & (g["draw"] == d)]
                    ds.append(pooled_stats(gd, part, z))
                df = pd.DataFrame(ds)
                r = {k: float(df[k].mean()) for k in df.columns}
                r.update(sd_mean_r_over_draws=float(df["mean_r"].std(ddof=1)), min_mean_r_over_draws=float(df["mean_r"].min()), max_mean_r_over_draws=float(df["mean_r"].max()), n_draws=int(len(df)))
            else:
                r = pooled_stats(g[~g["zero"]], part, g[g["zero"]])
                r.update(sd_mean_r_over_draws=np.nan, min_mean_r_over_draws=np.nan, max_mean_r_over_draws=np.nan, n_draws=1)
            rows.append({"tf": tf, "part": part, "entry": ge, "exit": gx, **r})
    return pd.DataFrame(rows)


def exits_on_same_entries(pt: pd.DataFrame) -> pd.DataFrame:
    """Rows E1-E3, columns T1-T5: pooled mean R after costs (and n, zero cost, win rate) per timeframe and part."""
    rows = []
    for (tf, part, e), g in pt.groupby(["tf", "part", "entry"], sort=True):
        g = g.set_index("exit")
        row = {"tf": tf, "part": part, "entry": e}
        for x in AVS.EXITS:
            if x in g.index:
                row["n_" + x], row["mean_r_" + x], row["mean_r_zero_" + x], row["win_rate_" + x] = g.loc[x, "n"], g.loc[x, "mean_r"], g.loc[x, "mean_r_zero"], g.loc[x, "win_rate"]
        for x in ("T1", "T2", "T4", "T5"):
            if x in g.index and "T3" in g.index:
                row["diff_" + x + "_minus_T3"] = g.loc[x, "mean_r"] - g.loc["T3", "mean_r"]
        rows.append(row)
    return pd.DataFrame(rows)


def entries_under_same_exit(pt: pd.DataFrame) -> pd.DataFrame:
    """Rows T1-T5, columns E1-E3: pooled mean R after costs (and n, zero cost); differences E1 - E2 and E3 - E2 (E2 = mean of the draws, spread given)."""
    rows = []
    for (tf, part, x), g in pt.groupby(["tf", "part", "exit"], sort=True):
        g = g.set_index("entry")
        row = {"tf": tf, "part": part, "exit": x}
        for e in AVS.ENTRIES:
            if e in g.index:
                row["n_" + e], row["mean_r_" + e], row["mean_r_zero_" + e], row["win_rate_" + e] = g.loc[e, "n"], g.loc[e, "mean_r"], g.loc[e, "mean_r_zero"], g.loc[e, "win_rate"]
        if "E2" in g.index:
            row["sd_mean_r_E2_over_draws"], row["min_mean_r_E2"], row["max_mean_r_E2"] = g.loc["E2", "sd_mean_r_over_draws"], g.loc["E2", "min_mean_r_over_draws"], g.loc["E2", "max_mean_r_over_draws"]
            for e in ("E1", "E3"):
                if e in g.index:
                    row["diff_%s_minus_E2" % e] = g.loc[e, "mean_r"] - g.loc["E2", "mean_r"]
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ the trail's contribution
def _pooled_mean(g, part):
    m = g[g["part"] == (0 if part == "A" else 1)]
    return len(m), (float(m["r"].mean()) if len(m) else np.nan)


def _matched_diff(a: pd.DataFrame, b: pd.DataFrame, part: int):
    """Mean of (a - b) over entries present in both (same instrument and signal bar), part from a."""
    m = a[a["part"] == part][["inst", "sig_bar", "r"]].merge(b[["inst", "sig_bar", "r"]], on=["inst", "sig_bar"], suffixes=("_a", "_b"))
    return len(m), (float((m["r_a"] - m["r_b"]).mean()) if len(m) else np.nan)


def trail_contribution(ALL: pd.DataFrame, tf: str) -> pd.DataFrame:
    """T1 minus T3 / T4 / T5 (and T2) on the same entries, per entry kind and part: pooled means (cost, zero cost) and the mean over entries present in both (r16).
    E2: per draw, then mean, sd, min, max over the 20 draws."""
    rows = []
    C = ALL[~ALL["zero"]]
    Z = ALL[ALL["zero"]]
    for ge in ("E1", "E2", "E3"):
        e = AR.ENTRY_CODE[ge]
        ce, ze = C[C["entry"] == e], Z[Z["entry"] == e]
        draws = sorted(ce["draw"].unique())
        for part in PARTS:
            pi = 0 if part == "A" else 1
            for other in ("T3", "T4", "T5", "T2"):
                vals = []
                for d in draws:
                    c1 = ce[(ce["draw"] == d) & (ce["exit"] == AR.EXIT_CODE["T1"])]
                    co = ce[(ce["draw"] == d) & (ce["exit"] == AR.EXIT_CODE[other])]
                    z1 = ze[(ze["draw"] == d) & (ze["exit"] == AR.EXIT_CODE["T1"])]
                    zo = ze[(ze["draw"] == d) & (ze["exit"] == AR.EXIT_CODE[other])]
                    n1, m1 = _pooled_mean(c1, part)
                    no, mo = _pooled_mean(co, part)
                    nz1, mz1 = _pooled_mean(z1, part)
                    nzo, mzo = _pooled_mean(zo, part)
                    nm, md = _matched_diff(c1, co, pi)
                    vals.append((n1, m1, no, mo, m1 - mo, mz1 - mzo, nm, md))
                v = np.array(vals, float)
                rows.append({"tf": tf, "part": part, "entry": ge, "comparison": "T1 minus " + other, "n_draws": len(draws), "n_T1": v[:, 0].mean(), "mean_r_T1": v[:, 1].mean(),
                             "n_other": v[:, 2].mean(), "mean_r_other": v[:, 3].mean(), "diff_pooled": v[:, 4].mean(), "diff_pooled_zero_cost": v[:, 5].mean(),
                             "n_matched": v[:, 6].mean(), "diff_matched_entries": v[:, 7].mean(),
                             "sd_diff_pooled_over_draws": float(v[:, 4].std(ddof=1)) if len(draws) > 1 else np.nan, "min_diff_pooled": v[:, 4].min(), "max_diff_pooled": v[:, 4].max()})
    return pd.DataFrame(rows)


def trail_vs_random(ALL: pd.DataFrame, tf: str) -> pd.DataFrame:
    """T1 on E1 and on E3 minus T1 on random entries E2 (r16): the E2 side over the 20 draws (mean, sd, min, max of the draw values and of the difference; share of draws with a value at or above the E1 / E3 value)."""
    rows = []
    C = ALL[(~ALL["zero"]) & (ALL["exit"] == AR.EXIT_CODE["T1"])]
    Z = ALL[(ALL["zero"]) & (ALL["exit"] == AR.EXIT_CODE["T1"])]
    for part in PARTS:
        e2 = [(_pooled_mean(C[(C["entry"] == 2) & (C["draw"] == d)], part)[1], _pooled_mean(Z[(Z["entry"] == 2) & (Z["draw"] == d)], part)[1]) for d in sorted(C[C["entry"] == 2]["draw"].unique())]
        e2 = np.array(e2, float)
        for ge in ("E1", "E3"):
            e = AR.ENTRY_CODE[ge]
            n, m = _pooled_mean(C[C["entry"] == e], part)
            _, mz = _pooled_mean(Z[Z["entry"] == e], part)
            diff = m - e2[:, 0]
            rows.append({"tf": tf, "part": part, "entry": ge, "n": n, "mean_r_T1": m, "mean_r_T1_zero_cost": mz, "E2_mean_r_T1_mean_of_draws": e2[:, 0].mean(), "E2_sd_over_draws": e2[:, 0].std(ddof=1),
                         "E2_min": e2[:, 0].min(), "E2_max": e2[:, 0].max(), "diff_mean": diff.mean(), "diff_min": diff.min(), "diff_max": diff.max(),
                         "diff_zero_cost_mean": float((mz - e2[:, 1]).mean()), "share_of_draws_at_or_above": float((e2[:, 0] >= m).mean()), "n_draws": len(e2)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ part 1 (not counted): E1 with T1
def part1_tables(D: pd.DataFrame, ALL: pd.DataFrame, tf: str):
    """D: detail rows of E1 x T1 (cost pass) with columns part, inst, sig_bar, r, price_r, mfe_r, stage. ALL: all trades (for T3 and T4 on the same entries)."""
    st_rows, mfe_rows, reach_rows = [], [], []
    C = ALL[(~ALL["zero"]) & (ALL["entry"] == 1)]
    t3 = C[C["exit"] == AR.EXIT_CODE["T3"]].set_index(["inst", "sig_bar"])["r"]
    t4 = C[C["exit"] == AR.EXIT_CODE["T4"]].set_index(["inst", "sig_bar"])["r"]
    for part in PARTS:
        d = D[D["part"] == (0 if part == "A" else 1)]
        n = len(d)
        for s, g in d.groupby("stage", sort=True):
            st_rows.append({"tf": tf, "part": part, "stage": s, "n": len(g), "share": len(g) / n if n else np.nan, "mean_r": float(g["r"].mean()), "win_rate": float((g["r"] > 0).mean())})
        st_rows.append({"tf": tf, "part": part, "stage": "all", "n": n, "share": 1.0, "mean_r": float(d["r"].mean()) if n else np.nan, "win_rate": float((d["r"] > 0).mean()) if n else np.nan})
        for band, lo, hi in (("all", -np.inf, np.inf), ("mfe < 1 R", -np.inf, 1), ("1 <= mfe < 2 R", 1, 2), ("2 <= mfe < 3 R", 2, 3), ("mfe >= 3 R", 3, np.inf)):
            q = d[(d["mfe_r"] >= lo) & (d["mfe_r"] < hi)]
            pos = q[q["mfe_r"] > 0]
            ratio = pos["price_r"] / pos["mfe_r"]
            mfe_rows.append({"tf": tf, "part": part, "band": band, "n": len(q), "share_of_trades": len(q) / n if n else np.nan, "mean_mfe_r": float(q["mfe_r"].mean()) if len(q) else np.nan,
                             "median_mfe_r": float(q["mfe_r"].median()) if len(q) else np.nan, "mean_price_r_kept": float(q["price_r"].mean()) if len(q) else np.nan,
                             "mean_money_r_T1": float(q["r"].mean()) if len(q) else np.nan,
                             "share_kept_pooled": float(q["price_r"].sum() / q["mfe_r"].sum()) if len(q) and q["mfe_r"].sum() != 0 else np.nan,
                             "share_kept_median_per_trade": float(ratio.median()) if len(pos) else np.nan, "n_mfe_positive": int(len(pos))})
        for lvl in (1, 2, 3):
            q = d[d["mfe_r"] >= lvl]
            k = pd.MultiIndex.from_arrays([q["inst"], q["sig_bar"]])
            a3, a4 = t3.reindex(k), t4.reindex(k)
            reach_rows.append({"tf": tf, "part": part, "level_R": lvl, "n_reached": len(q), "share_of_trades": len(q) / n if n else np.nan,
                               "mean_r_T1": float(q["r"].mean()) if len(q) else np.nan,
                               "n_T3": int(a3.notna().sum()), "mean_r_T3": float(a3.mean()) if a3.notna().any() else np.nan,
                               "mean_r_T1_on_T3_entries": float(q["r"].to_numpy()[a3.notna().to_numpy()].mean()) if a3.notna().any() else np.nan,
                               "n_T4": int(a4.notna().sum()), "mean_r_T4": float(a4.mean()) if a4.notna().any() else np.nan,
                               "mean_r_T1_on_T4_entries": float(q["r"].to_numpy()[a4.notna().to_numpy()].mean()) if a4.notna().any() else np.nan})
    return pd.DataFrame(st_rows), pd.DataFrame(mfe_rows), pd.DataFrame(reach_rows)


# ------------------------------------------------------------------------------------------ random-side benchmark (passers only)
def benchmark(wide: pd.DataFrame, per_draw: pd.DataFrame) -> pd.DataFrame:
    """For every E1 / E3 definition that passes part A: percentile of its mean R and weekly t among the 20 E2 draws of the same exit and cell (r18)."""
    rows = []
    pa = wide[(wide["pass_A"]) & (wide["setup"].isin(["E1", "E3"]))]
    for r in pa.itertuples():
        d = per_draw[(per_draw["setup"] == "E2") & (per_draw["exit"] == r.exit) & (per_draw["cell"] == r.cell)]
        rows.append({"variant_id": r.variant_id, "cell": r.cell, "exit": r.exit, "setup": r.setup, "n_draws": len(d),
                     "mean_r_A": r.mean_r_A, "pct_mean_r_A_among_draws": float((d["mean_r_A"] < r.mean_r_A).mean()) if len(d) else np.nan,
                     "t_weekly_A": r.t_weekly_A, "pct_t_A_among_draws": float((d["t_weekly_A"] < r.t_weekly_A).mean()) if len(d) else np.nan,
                     "mean_r_B": r.mean_r_B, "pct_mean_r_B_among_draws": float((d["mean_r_B"] < r.mean_r_B).mean()) if len(d) else np.nan})
    return pd.DataFrame(rows, columns=["variant_id", "cell", "exit", "setup", "n_draws", "mean_r_A", "pct_mean_r_A_among_draws", "t_weekly_A", "pct_t_A_among_draws", "mean_r_B", "pct_mean_r_B_among_draws"])


def variant_id(entry, exit_, tf, track, group, draw=None):
    v = "AV-%s-%s-%s-%s-%s" % (entry, exit_, tf, track, group)
    return v if draw is None else v + "-d%02d" % draw


def rules_text(entry, exit_, tf, addendum_sha, loader):
    ent = {"E1": "his CZ-3.4 signals (all grades), one position, no adds", "E2": "random entries, 20 draws, same count and long share as E1 x T1 per instrument and part, seed %d" % AVS.SEED,
           "E3": "close beyond the 20-bar high / low, one position"}[entry]
    ex = {"T1": "his 5-stage trail unchanged incl. opposite-signal exit", "T2": "T1 with the stop moves of stage 2 off", "T3": "target 2 R, 64 bars (3u ENTRY)",
          "T4": "trail highest close - 3 ATR14, never loosened", "T5": "time exit after 20 completed bars"}[exit_]
    return ("S3av (addendum 13 sha %s) | entry %s: %s | exit %s: %s | first stop his stop at the bar else 1.5 ATR14 | %s | cells and parts as s3u | fill at next open, spread, commission, financing | %s | cm-mt5-0.1"
            % (addendum_sha[:16], entry, ent, exit_, ex, tf, loader))
