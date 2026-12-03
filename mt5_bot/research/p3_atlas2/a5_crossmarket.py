# -*- coding: utf-8 -*-
"""A5 Cross-market (discovery only; description, no trading rule, costs not included; nothing counts toward N).

(1) Lead-lag on H1, long track, fixed pairs. For series x, y aligned by an inner join on time (no filling;
    the k-bar windows are counted in joined bars, so a window can span a period in which one market was
    closed), log close returns. Lagged correlation  corr( r_x(t-k..t), r_y(t..t+k) ),  k in (1, 4, 24), both
    directions, every bar t (windows overlap), on the first and the second half of the common period
    (midpoint in time of the joined series). Bar: same sign in both halves and |corr| >= 0.03 in both.
    Control for chance (not a signal): the same statistic with the target returns shifted by 52 weeks of
    joined bars (8,736 positions), which destroys the pairing and keeps everything else.
(2) Relative strength persistence inside groups with >= 8 instruments (D1 and H4). Rebalance every L bars on
    the group calendar (times at which at least max(8, half of the instruments active that year) have a bar). Score = L-bar change of close / A at the
    rebalance bar; next = next L-bar change of close / the same A. Only instruments with a bar at t-L, t,
    t+L exactly take part. Top third minus bottom third (k = n // 3 names each), at least 8 participants.
(3) Dispersion: median pairwise same-day correlation of D1 log returns by calendar year and group
    (pairs with at least 60 common returns in the year).
"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas2 import common2 as C2  # noqa: E402
from research.p3_atlas2.a8_gaps import hourly_year_bar_mask  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

KS = (1, 4, 24)
BAR_CORR = 0.03
SHIFT = 168 * 52
MIN_HALF = 500
L_SET = {"D1": (5, 20, 60), "H4": (6, 30, 120)}
MIN_NAMES = 8
MIN_PAIR_OBS = 60


# ------------------------------------------------------------------------------------------
# pure helpers (tested)
# ------------------------------------------------------------------------------------------
def align_inner(tx, cx, ty, cy):
    """Inner join on time: (t, log close x, log close y), no filling."""
    t, ix, iy = np.intersect1d(np.asarray(tx, np.int64), np.asarray(ty, np.int64), assume_unique=True, return_indices=True)
    return t, np.log(np.asarray(cx, np.float64)[ix]), np.log(np.asarray(cy, np.float64)[iy])


def back_fwd(lx, k):
    """(back, fwd): back[t] = lx[t] - lx[t-k] (NaN for t < k); fwd[t] = lx[t+k] - lx[t] (NaN for t > n-1-k)."""
    n = len(lx)
    back = np.full(n, np.nan)
    fwd = np.full(n, np.nan)
    back[k:] = lx[k:] - lx[:-k]
    fwd[:n - k] = lx[k:] - lx[:-k]
    return back, fwd


def lagged_corr(a, b, mask=None):
    """Pearson correlation over positions where both are finite (and `mask`); (corr, n)."""
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    m = np.isfinite(a) & np.isfinite(b)
    if mask is not None:
        m &= mask
    n = int(m.sum())
    if n < 3 or a[m].std() == 0 or b[m].std() == 0:
        return float("nan"), n
    return float(np.corrcoef(a[m], b[m])[0, 1]), n


def meets_bar(c1, c2, thr=BAR_CORR) -> bool:
    return bool(np.isfinite(c1) and np.isfinite(c2) and np.sign(c1) == np.sign(c2) and abs(c1) >= thr and abs(c2) >= thr)


def lead_lag_row(t, lx, ly, k, shift=SHIFT):
    """Both directions for one k on joined series. Returns dict direction -> stats."""
    half = C.half_index(t)
    bx, fx = back_fwd(lx, k)
    by, fy = back_fwd(ly, k)
    out = {}
    for name, back, fwd in (("x_leads_y", bx, fy), ("y_leads_x", by, fx)):
        r = {}
        for tag, m in (("all", None), ("h1", half == 0), ("h2", half == 1)):
            r["corr_" + tag], r["n_" + tag] = lagged_corr(back, fwd, m)
        ctrl = np.roll(fwd, shift)
        for tag, m in (("h1", half == 0), ("h2", half == 1)):
            r["control_corr_" + tag], _ = lagged_corr(back, ctrl, m)
        r["same_time_corr_all"], _ = lagged_corr(bx, by)       # context: r_x(t-k..t) with r_y(t-k..t)
        out[name] = r
    return out


def rank_spread(C_, A_, L: int, min_names: int = MIN_NAMES):
    """Rebalance every L axis steps (rows j = L, 2L, ...; j + L must exist). C_, A_: axis x instrument
    matrices (NaN = no bar). Returns (rows j, spread, n participants) for the rebalances with enough
    participants; spread = mean next-L change in A of the top third minus the bottom third by past L-bar
    change in A."""
    nrow = C_.shape[0]
    js, sp, npart = [], [], []
    for j in range(L, nrow - L, L):
        a = A_[j]
        past = (C_[j] - C_[j - L]) / a
        nxt = (C_[j + L] - C_[j]) / a
        ok = np.isfinite(past) & np.isfinite(nxt) & (a > 0)
        n = int(ok.sum())
        if n < min_names:
            continue
        k = n // 3
        order = np.argsort(past[ok], kind="stable")
        nv = nxt[ok][order]
        js.append(j)
        sp.append(float(nv[-k:].mean() - nv[:k].mean()))
        npart.append(n)
    return np.array(js, int), np.array(sp, float), np.array(npart, int)


def spread_summary(times, spread) -> dict:
    """Mean spread, t statistic over rebalance dates, share of positive periods, first / second half."""
    spread = np.asarray(spread, np.float64)
    n = len(spread)

    def st(x):
        m = len(x)
        if m < 3:
            return float(x.mean()) if m else np.nan, np.nan
        sd = x.std(ddof=1)
        return float(x.mean()), float(x.mean() / (sd / np.sqrt(m))) if sd > 0 else np.nan

    out = {"n_rebalances": n}
    out["mean_spread_A"], out["t_stat"] = st(spread)
    out["share_positive"] = float((spread > 0).mean()) if n else np.nan
    if n:
        times = np.asarray(times, np.int64)
        h = (times >= times.min() + (times.max() - times.min()) / 2.0)
        for tag, m in (("h1", ~h), ("h2", h)):
            out["n_" + tag] = int(m.sum())
            out["mean_" + tag], out["t_" + tag] = st(spread[m])
    return out


def median_pairwise_corr(R: pd.DataFrame, min_periods: int = MIN_PAIR_OBS) -> dict:
    """Median, quartiles and count of pairwise correlations between the columns of R (NaN = no bar)."""
    keep = [c for c in R.columns if R[c].notna().sum() >= min_periods]
    if len(keep) < 2:
        return {"n_instruments": len(keep), "n_pairs": 0, "median_corr": np.nan, "q25": np.nan, "q75": np.nan,
                "median_abs_corr": np.nan}
    cm = R[keep].corr(min_periods=min_periods).to_numpy()
    v = cm[np.triu_indices(len(keep), 1)]
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n_instruments": len(keep), "n_pairs": 0, "median_corr": np.nan, "q25": np.nan, "q75": np.nan,
                "median_abs_corr": np.nan}
    return {"n_instruments": len(keep), "n_pairs": len(v), "median_corr": float(np.median(v)),
            "q25": float(np.quantile(v, .25)), "q75": float(np.quantile(v, .75)),
            "median_abs_corr": float(np.median(np.abs(v)))}


# ------------------------------------------------------------------------------------------
# pairs
# ------------------------------------------------------------------------------------------
def pair_list(index_syms, fx_syms):
    """[(x, y, type)] unordered fixed pairs, no duplicates."""
    out = []
    idx = sorted(index_syms)
    out += [(a, b, "index_index") for a, b in itertools.combinations(idx, 2)]
    out += [("XAUUSD", y, "xau_vs_eurusd_usdjpy_us500") for y in ("EURUSD", "USDJPY", "US500")]
    out += [(p, "EURUSD", "fx_pair_vs_eurusd") for p in sorted(fx_syms) if p != "EURUSD"]
    out += [(a, y, "audusd_nzdusd_vs_xau_us500") for a in ("AUDUSD", "NZDUSD") for y in ("XAUUSD", "US500")]
    seen, res = set(), []
    for x, y, ty in out:
        key = frozenset((x, y))
        if key not in seen:
            seen.add(key)
            res.append((x, y, ty))
    return res


def load_worker(task):
    tf, tr, grp, row = task
    u = C2.load_unit_d31(row["file_name"], tf)
    t = u["time"].to_numpy(np.int64)
    c = u["close"].to_numpy(np.float64)
    return {"meta": C.unit_meta(row, tf, tr, grp, u), "t": t, "c": c, "A": atr_wilder(u),
            "hbar": hourly_year_bar_mask(t) if tf == "H1" else np.ones(len(t), bool)}


# ------------------------------------------------------------------------------------------
def run(ctx, tasks_override=None):
    g = C.universe_table()
    # ---- (1) lead-lag data: H1, long track, affordable
    h1 = C.select_universe(g, "H1")
    idx_syms = h1[h1["group"] == "index"]["symbol"].tolist()
    fx_syms = h1[h1["group"] == "fx_major_minor"]["symbol"].tolist()
    pairs = pair_list(idx_syms, fx_syms)
    need = sorted({s for p in pairs for s in p[:2]})
    rows = {r["symbol"]: r for r in h1.to_dict("records")}
    ll_tasks = [("H1", rows[s]["track"], rows[s]["group"], rows[s]) for s in need if s in rows]
    if C.LIMIT:
        ll_tasks = ll_tasks[:C.LIMIT * 4]
    ll_res = C.collect(C.pool_map(load_worker, ll_tasks), ll_tasks, ctx)
    data = {o["meta"]["symbol"]: o for o in ll_res}
    # ---- (2),(3) group data
    d1_tasks = C2.group_tasks("D1", 5)
    h4_tasks = C2.group_tasks("H4", MIN_NAMES)
    if tasks_override:
        d1_tasks, h4_tasks = tasks_override
    grp_res = C.collect(C.pool_map(load_worker, d1_tasks + h4_tasks), d1_tasks + h4_tasks, ctx)
    allm = [o["meta"] for o in ll_res + grp_res if o["meta"]["n_bars"]]
    ctx.set_range(min(m["t_first"] for m in allm), max(m["t_last"] for m in allm))
    _leadlag(ctx, pairs, data)
    _group_studies(ctx, grp_res)
    C.write_errors(ctx)
    return ctx.finish({"n_pairs": len(pairs), "n_instruments_leadlag": len(data)})


def _leadlag(ctx, pairs, data):
    prow, untested = [], []
    for variant in ("as_defined", "hourly_years"):
        for x, y, ty in pairs:
            if x not in data or y not in data:
                untested.append((variant, x, y, "no data"))
                continue
            sx, sy = data[x], data[y]
            if variant == "hourly_years":
                kx, ky = sx["hbar"], sy["hbar"]
                tx, cx, ty_, cy = sx["t"][kx], sx["c"][kx], sy["t"][ky], sy["c"][ky]
            else:
                tx, cx, ty_, cy = sx["t"], sx["c"], sy["t"], sy["c"]
            t, lx, ly = align_inner(tx, cx, ty_, cy)
            if len(t) < 4 * MIN_HALF:
                untested.append((variant, x, y, "joined series too short (%d bars)" % len(t)))
                continue
            for k in KS:
                res = lead_lag_row(t, lx, ly, k)
                for dname, r in res.items():
                    lead, lag = (x, y) if dname == "x_leads_y" else (y, x)
                    tested = (r["n_h1"] >= MIN_HALF and r["n_h2"] >= MIN_HALF and np.isfinite(r["corr_h1"]) and np.isfinite(r["corr_h2"]))
                    prow.append({"variant": variant, "pair_type": ty, "leader": lead, "follower": lag, "k_bars": k,
                                 "n_joined_bars": len(t), "first_joined": int(t[0]), "last_joined": int(t[-1]),
                                 "tested": bool(tested), **r,
                                 "meets_bar": bool(tested and meets_bar(r["corr_h1"], r["corr_h2"])),
                                 "control_meets_bar": bool(tested and meets_bar(r["control_corr_h1"], r["control_corr_h2"]))})
    df = pd.DataFrame(prow)
    ctx.table(df, "a5_leadlag_pairs.csv")
    ctx.table(df[df["meets_bar"]].sort_values(["variant", "corr_all"], key=lambda s: s.abs() if s.name == "corr_all" else s),
              "a5_leadlag_flags.csv")
    srows = []
    for variant in ("as_defined", "hourly_years"):
        d = df[(df["variant"] == variant) & df["tested"]]
        for key, dd in [(("all", 0), d)] + [((ty, 0), d[d["pair_type"] == ty]) for ty in sorted(d["pair_type"].unique())] \
                + [(("all", k), d[d["k_bars"] == k]) for k in KS]:
            srows.append({"variant": variant, "pair_type": key[0], "k_bars": key[1] or "all", "n_tested": len(dd),
                          "n_meets_bar": int(dd["meets_bar"].sum()),
                          "n_control_meets_bar": int(dd["control_meets_bar"].sum()),
                          "n_same_sign_both_halves": int((np.sign(dd["corr_h1"]) == np.sign(dd["corr_h2"])).sum()),
                          "median_abs_corr_all": float(dd["corr_all"].abs().median()) if len(dd) else np.nan,
                          "max_abs_corr_all": float(dd["corr_all"].abs().max()) if len(dd) else np.nan})
    ctx.table(pd.DataFrame(srows), "a5_leadlag_summary.csv")
    ctx.table(pd.DataFrame(untested, columns=["variant", "x", "y", "reason"]), "a5_leadlag_untested_pairs.csv")


def _group_panels(res):
    by = {}
    for o in res:
        m = o["meta"]
        by.setdefault((m["tf"], m["track"], m["group"]), []).append(o)
    return by


def _matrices(os_):
    """Group calendar = times at which at least max(MIN_NAMES, half of the instruments that have any bar in
    that calendar year) have a bar; close and A matrices on it (NaN = no bar). This keeps sparse extra bars
    (a few instruments on odd hours or half-days) out of the rebalance count."""
    allt = np.concatenate([o["t"] for o in os_])
    u, cnt = np.unique(allt, return_counts=True)
    uy = pd.to_datetime(u, unit="s").year.to_numpy()
    active = {}
    for o in os_:
        for y in np.unique(pd.to_datetime(o["t"], unit="s").year):
            active[y] = active.get(y, 0) + 1
    need = np.array([max(MIN_NAMES, int(np.ceil(0.5 * active[y]))) for y in uy])
    axis = u[cnt >= need]
    Cm = np.full((len(axis), len(os_)), np.nan)
    Am = np.full((len(axis), len(os_)), np.nan)
    for i, o in enumerate(os_):
        pos = np.searchsorted(axis, o["t"])
        okp = pos < len(axis)
        pos2 = pos[okp]
        hit = axis[pos2] == o["t"][okp]
        rows = pos2[hit]
        Cm[rows, i] = o["c"][okp][hit]
        Am[rows, i] = o["A"][okp][hit]
    return axis, Cm, Am


def _group_studies(ctx, res):
    by = _group_panels(res)
    rs_rows, disp_rows = [], []
    for (tf, tr, grp), os_ in sorted(by.items()):
        if tf in L_SET and len(os_) >= MIN_NAMES:
            axis, Cm, Am = _matrices(os_)
            for L in L_SET[tf]:
                js, sp, npart = rank_spread(Cm, Am, L)
                s = spread_summary(axis[js], sp) if len(js) else {"n_rebalances": 0}
                rs_rows.append({"tf": tf, "track": tr, "group": grp, "L_bars": L, "n_instruments": len(os_),
                                "mean_participants": float(npart.mean()) if len(npart) else np.nan, **s})
        if tf == "D1" and len(os_) >= C.MIN_GROUP:
            ser = {}
            for o in os_:
                if np.all(o["c"] > 0) and len(o["c"]) > 1:
                    ser[o["meta"]["symbol"]] = pd.Series(np.diff(np.log(o["c"])), index=o["t"][1:])
            R = pd.concat(ser, axis=1)
            yrs = pd.to_datetime(R.index, unit="s").year
            for y in np.unique(yrs):
                d = median_pairwise_corr(R[yrs == y])
                if d["n_pairs"]:
                    disp_rows.append({"tf": tf, "track": tr, "group": grp, "year": int(y), **d})
    ctx.table(pd.DataFrame(rs_rows), "a5_relative_strength.csv")
    ctx.table(pd.DataFrame(disp_rows), "a5_dispersion_by_year.csv")
    _figures(ctx, pd.DataFrame(rs_rows), pd.DataFrame(disp_rows))


def _figures(ctx, rs, disp):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.8), sharey=False)
    for ax, tf in zip(axs, ("D1", "H4")):
        d = rs[rs["tf"] == tf]
        cells = d[["track", "group"]].drop_duplicates().to_records(index=False).tolist()
        Ls = L_SET[tf]
        w = 0.8 / len(Ls)
        for i, L in enumerate(Ls):
            vals, errs = [], []
            for tr, g in cells:
                r = d[(d["track"] == tr) & (d["group"] == g) & (d["L_bars"] == L)]
                m = float(r["mean_spread_A"].iloc[0])
                tt = float(r["t_stat"].iloc[0])
                vals.append(m)
                errs.append(abs(m / tt) * 2 if np.isfinite(tt) and tt != 0 else 0)
            ax.bar(np.arange(len(cells)) + (i - (len(Ls) - 1) / 2) * w, vals, w, yerr=errs, capsize=2, label="L = %d bars" % L)
        ax.axhline(0, color="k", lw=0.6)
        ax.set_xticks(np.arange(len(cells)))
        ax.set_xticklabels(["%s\n%s" % (g, tr) for tr, g in cells], fontsize=6, rotation=40, ha="right")
        ax.set_ylabel("mean (top third - bottom third) next-L return, A (bars = +/- 2 s.e.)", fontsize=7)
        ax.set_title("A5 relative strength persistence, %s (costs not included)" % tf, fontsize=9)
        ax.grid(alpha=0.3, axis="y")
        ax.legend(fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "a5_relative_strength_spread.png")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for (tr, g), d in disp.groupby(["track", "group"]):
        if tr == "long" and g in ("fx_major_minor", "fx_cross", "index", "commodity", "share_us", "etf_us"):
            ax.plot(d["year"], d["median_corr"], lw=1.2, label="%s" % g)
    ax.set_ylabel("median pairwise correlation of daily returns", fontsize=8)
    ax.set_title("A5 dispersion: long-track groups, D1, by calendar year", fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=3)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    ctx.figure(fig, "a5_dispersion_by_year.png")
    plt.close(fig)


def main():
    ctx = C2.Ctx2("A5", "research/p3_atlas2/a5_crossmarket.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
