# -*- coding: utf-8 -*-
"""A8 Gaps over breaks (H1, discovery only). Descriptive; no trading rule; nothing counts toward N.

Definitions (fixed before the run):
* break = step between consecutive H1 bars longer than 1 hour. daily (> 1 h, <= 6 h), overnight (> 6 h,
  <= 30 h), weekend_holiday (> 30 h). A step of 2 h can also be a hole in the data; bars cannot tell.
* A = ATR(20) Wilder of the H1 series (engine `atr_wilder`) at the last bar before the break.
* gap = (open of first bar after the break - close of last bar before it) / A. Bars are BID prices.
* jumped stop: a hypothetical long (stop below) and short (stop above) at the last close before the break.
  The stop at d A is jumped when the open is beyond it. `share_positions` = jumped positions over 2 x breaks
  (both directions pooled); `share_breaks` = share of breaks where one of the two would be jumped (= share
  of |gap| > d); excess = |gap| - d over jumped positions.
* continuation: from the open of the first bar after the break to the close of the N-th bar (N = 8, 32),
  in A (A before the break), signed in the direction of the gap. `all` = bar count regardless of further
  breaks; `contig` = only windows with no further break inside.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas2 import common2 as C2  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

STOPS = (1.0, 1.5, 2.0, 3.0)
THRESH = (0.25, 0.5, 1.0, 2.0)
CONT_THR = (0.5, 1.0)
HORIZONS = (8, 32)
MIN_REOPEN_EVENTS = 20          # reopenings on a weekday needed before an instrument's spread ratio is used


# ------------------------------------------------------------------------------------------
# pure helpers (tested)
# ------------------------------------------------------------------------------------------
def classify_break(dt) -> np.ndarray:
    """0 daily, 1 overnight, 2 weekend_holiday for steps dt (seconds) > 3600; -1 when dt <= 3600."""
    dt = np.asarray(dt, dtype=np.int64)
    return np.where(dt <= C2.H, -1, np.where(dt <= C2.DAILY_MAX, 0, np.where(dt <= C2.OVERNIGHT_MAX, 1, 2))).astype(np.int8)


def gap_events(t, o, c, A) -> dict:
    """Breaks of one series. j = index of the first bar after each break; gap in A of the last bar before
    it; breaks without a valid A (warm-up) are dropped."""
    t = np.asarray(t, np.int64)
    dt = np.diff(t)
    j = np.nonzero(dt > C2.H)[0] + 1
    a = np.asarray(A, np.float64)[j - 1]
    ok = np.isfinite(a) & (a > 0)
    j, a = j[ok], a[ok]
    gap = (np.asarray(o, np.float64)[j] - np.asarray(c, np.float64)[j - 1]) / a
    return {"j": j, "cls": classify_break(t[j] - t[j - 1]), "gap": gap, "a": a, "dt": t[j] - t[j - 1]}


def forward_return_A(t, o, c, j, a, n_bars: int):
    """(return, contiguous) per break: (close of bar j+N-1 - open of bar j) / A, and whether the N bars
    follow each other without a further break. NaN / False where the series ends first."""
    t = np.asarray(t, np.int64)
    n = len(t)
    last = j + n_bars - 1
    valid = last <= n - 1
    ret = np.full(len(j), np.nan)
    lv = last[valid]
    ret[valid] = (np.asarray(c, np.float64)[lv] - np.asarray(o, np.float64)[j[valid]]) / a[valid]
    cont = np.zeros(len(j), bool)
    cont[valid] = (t[lv] - t[j[valid]]) == C2.H * (n_bars - 1)
    return ret, cont


def _q(x, q):
    return float(np.quantile(x, q)) if len(x) else np.nan


def gap_stats(gap, years: float = np.nan) -> dict:
    """Distribution of |gap| (A) and the jumped-stop table for a set of gaps."""
    gap = np.asarray(gap, np.float64)
    gap = gap[np.isfinite(gap)]
    n = len(gap)
    a = np.abs(gap)
    out = {"n_breaks": n, "breaks_per_year": n / years if years and years > 0 else np.nan,
           "median_abs": _q(a, .5), "p75_abs": _q(a, .75), "p90_abs": _q(a, .9), "p99_abs": _q(a, .99),
           "max_abs": float(a.max()) if n else np.nan, "mean_signed": float(gap.mean()) if n else np.nan}
    for x in THRESH:
        out["share_gt_%g" % x] = float((a > x).mean()) if n else np.nan
    for d in STOPS:
        exc = np.concatenate([(-gap - d)[-gap > d], (gap - d)[gap > d]])      # long jumped by gap < -d, short by gap > d
        out["js%g_share_positions" % d] = len(exc) / (2.0 * n) if n else np.nan
        out["js%g_share_breaks" % d] = float((a > d).mean()) if n else np.nan
        out["js%g_excess_median" % d] = _q(exc, .5)
        out["js%g_excess_p90" % d] = _q(exc, .9)
    return out


def modal_reopen_hours(wd, hr, min_events: int = MIN_REOPEN_EVENTS) -> dict:
    """{weekday: (modal hour of the first bar after a break, events on that weekday)} for weekdays with at
    least `min_events` reopenings; ties go to the earlier hour."""
    wd, hr = np.asarray(wd, int), np.asarray(hr, int)
    out = {}
    for w in range(7):
        h = hr[wd == w]
        if len(h) >= min_events:
            cnt = np.bincount(h, minlength=24)
            out[w] = (int(np.argmax(cnt)), int(len(h)))
    return out


def hourly_year_bar_mask(t, min_share: float = 0.5) -> np.ndarray:
    """True for bars in a calendar year of which at least `min_share` of the steps between consecutive bars
    (both in that year) are exactly one hour. Some exported H1 series are hourly only in later years; before
    that they hold 4-hour or daily bars, and their steps are not market breaks. Data-validity diagnostic."""
    t = np.asarray(t, np.int64)
    yr = pd.to_datetime(t, unit="s").year.to_numpy()
    d = np.diff(t)
    same = yr[1:] == yr[:-1]
    good = []
    for y in np.unique(yr):
        m = same & (yr[1:] == y)
        good.append(y if m.sum() > 0 and (d[m] == C2.H).sum() / m.sum() >= min_share else None)
    return np.isin(yr, [g for g in good if g is not None])


def exposure_years(t, hbar):
    """(years of data, years of data in hourly calendar years): per calendar year (last bar - first bar)."""
    t = np.asarray(t, np.int64)
    yr = pd.to_datetime(t, unit="s").year.to_numpy()
    tot = hr = 0.0
    for y in np.unique(yr):
        m = yr == y
        span = (t[m][-1] - t[m][0]) / (365.25 * 86400)
        tot += span
        if hbar[m].all():
            hr += span
    return float(tot), float(hr)


def continuation_stats(signed, contig, half) -> dict:
    """Mean, median and share positive of direction-signed forward returns: all windows, contiguous
    windows only, and first / second half of each instrument's discovery period."""
    signed = np.asarray(signed, np.float64)
    ok = np.isfinite(signed)
    out = {}

    def blk(m, tag):
        v = signed[m & ok]
        out["n" + tag] = int(len(v))
        out["mean" + tag] = float(v.mean()) if len(v) else np.nan
        out["median" + tag] = float(np.median(v)) if len(v) else np.nan
        if tag == "":
            out["share_continue"] = float((v > 0).mean()) if len(v) else np.nan

    blk(np.ones(len(signed), bool), "")
    blk(np.asarray(contig, bool), "_contig")
    blk(np.asarray(half) == 0, "_h1")
    blk(np.asarray(half) == 1, "_h2")
    return out


# ------------------------------------------------------------------------------------------
# worker
# ------------------------------------------------------------------------------------------
def a8_tasks():
    """All affordable-on-H1 units of tracks long and recent (no minimum group size: descriptive, the
    number of instruments is reported with every group)."""
    g = C.universe_table()
    g = g[g["track"].isin(["long", "recent"]) & (g["group"] != "duplicate_contract")]
    g = g[pd.to_numeric(g["affordable_H1"], errors="coerce") == 1]
    out = []
    for (tr, grp), d in g.groupby(["track", "group"], sort=True):
        d = d.sort_values("symbol")
        if C.LIMIT:
            d = d.head(C.LIMIT)
        for r in d.to_dict("records"):
            out.append(("H1", tr, grp, r))
    return out


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], "H1")
    t = u["time"].to_numpy(np.int64)
    o, c = u["open"].to_numpy(np.float64), u["close"].to_numpy(np.float64)
    A = atr_wilder(u)
    ev = gap_events(t, o, c, A)
    j, a = ev["j"], ev["a"]
    half = C.half_index(t)[j]
    sgn = np.sign(ev["gap"])
    fw = {}
    for N in HORIZONS:
        r, cont = forward_return_A(t, o, c, j, a, N)
        fw[N] = (r * sgn, cont)
    wd, hr = C.weekday_of(t[j]), (t[j] // 3600) % 24
    hbar = hourly_year_bar_mask(t)
    years, years_h = exposure_years(t, hbar)
    return {"meta": C.unit_meta(row, tf, tr, grp, u), "years": years, "years_hourly": years_h,
            "hy": hbar[j], "n_years_not_hourly": int(len(np.unique(pd.to_datetime(t[~hbar], unit="s").year))),
            "cls": ev["cls"], "gap": ev["gap"], "half": half.astype(np.int8), "wd": wd.astype(np.int8),
            "hr": hr.astype(np.int8), "fw8": fw[8][0], "ct8": fw[8][1], "fw32": fw[32][0], "ct32": fw[32][1]}


# ------------------------------------------------------------------------------------------
# aggregation
# ------------------------------------------------------------------------------------------
VARIANTS = ("as_defined", "hourly_years")


def _mask(o, ci, variant):
    m = np.ones(len(o["gap"]), bool) if ci is None else (o["cls"] == ci)
    if variant == "hourly_years":
        m = m & o["hy"]
    return m


def _years(o, variant):
    return o["years_hourly"] if variant == "hourly_years" else o["years"]


CLASSES = [(None, "all")] + list(enumerate(C2.CLASS_NAMES))


def run(ctx, tasks=None):
    tasks = tasks or a8_tasks()
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    irows, grows, jrows, crows, erows, drows = [], [], [], [], [], []
    by_g = {}
    for o in res:
        by_g.setdefault((o["meta"]["track"], o["meta"]["group"]), []).append(o)
        drows.append({"symbol": o["meta"]["symbol"], "track": o["meta"]["track"], "group": o["meta"]["group"],
                      "n_bars": o["meta"]["n_bars"], "years_all": round(o["years"], 3),
                      "years_hourly": round(o["years_hourly"], 3), "calendar_years_not_hourly": o["n_years_not_hourly"]})
    for variant in VARIANTS:
        for o in res:
            m = o["meta"]
            for ci, cn in CLASSES:
                sel = _mask(o, ci, variant)
                irows.append({"variant": variant, "symbol": m["symbol"], "track": m["track"], "group": m["group"],
                              "class": cn, "years": round(_years(o, variant), 3), **gap_stats(o["gap"][sel], _years(o, variant))})
        for (tr, grp), os_ in sorted(by_g.items()):
            for ci, cn in CLASSES:
                sels = [_mask(o, ci, variant) for o in os_]
                pooled = np.concatenate([o["gap"][s] for o, s in zip(os_, sels)])
                yrs = sum(_years(o, variant) for o in os_)
                st = gap_stats(pooled, yrs)       # breaks_per_year here = pooled per instrument-year
                rate = [s.sum() / _years(o, variant) for o, s in zip(os_, sels) if _years(o, variant) > 0]
                st["breaks_per_year_median_instrument"] = float(np.median(rate)) if rate else np.nan
                grows.append({"variant": variant, "track": tr, "group": grp, "class": cn, "n_instruments": len(os_),
                              "instrument_years": round(yrs, 1), **st})
                for d in STOPS:
                    jrows.append({"variant": variant, "track": tr, "group": grp, "class": cn, "n_instruments": len(os_),
                                  "stop_A": d, "n_breaks": st["n_breaks"],
                                  "share_positions_jumped": st["js%g_share_positions" % d],
                                  "share_breaks_with_a_jump": st["js%g_share_breaks" % d],
                                  "excess_median_A": st["js%g_excess_median" % d],
                                  "excess_p90_A": st["js%g_excess_p90" % d]})
            for ci, cn in enumerate(C2.CLASS_NAMES):
                pooled = np.abs(np.concatenate([o["gap"][_mask(o, ci, variant)] for o in os_]))
                for x in np.round(np.arange(0.0, 4.01, 0.1), 2):
                    erows.append({"variant": variant, "track": tr, "group": grp, "class": cn, "x_A": x,
                                  "share_abs_gap_gt_x": float((pooled > x).mean()) if len(pooled) else np.nan,
                                  "n_breaks": len(pooled)})
            for ci, cn in CLASSES:
                for thr in CONT_THR:
                    for N in HORIZONS:
                        sig, ct, hf, n_above = [], [], [], 0
                        for o in os_:
                            s = _mask(o, ci, variant) & (np.abs(o["gap"]) > thr)
                            n_above += int(s.sum())
                            sig.append(o["fw%d" % N][s])
                            ct.append(o["ct%d" % N][s])
                            hf.append(o["half"][s])
                        sig, ct, hf = (np.concatenate(v) for v in (sig, ct, hf))
                        crows.append({"variant": variant, "track": tr, "group": grp, "class": cn, "gap_gt_A": thr,
                                      "horizon_bars": N, "n_gaps_above": n_above,
                                      **continuation_stats(sig, ct, hf)})
    ctx.table(pd.DataFrame(irows), "a8_instrument.csv")
    ctx.table(pd.DataFrame(grows), "a8_group.csv")
    ctx.table(pd.DataFrame(jrows), "a8_jumped_stop.csv")
    ctx.table(pd.DataFrame(crows), "a8_continuation.csv")
    ctx.table(pd.DataFrame(erows), "a8_exceedance.csv")
    ctx.table(pd.DataFrame(drows), "a8_data_density.csv")
    spread_rows = _spread_tables(ctx, res)
    C.write_errors(ctx)
    gd, jd, ed = (pd.DataFrame(x) for x in (grows, jrows, erows))
    _figures(ctx, gd, jd[jd["variant"] == "as_defined"], ed[ed["variant"] == "as_defined"])
    return ctx.finish({"spread_table_note": "tick spread table: last ~40 days of ticks (about 10 days for shares)",
                       "n_spread_instrument_rows": spread_rows})


def _spread_tables(ctx, res):
    st = C.cost_tables()[0]
    irows, missing = [], []
    for o in res:
        m = o["meta"]
        sym = m["symbol"]
        if sym not in st.tables:
            missing.append(sym)
            continue
        modal = modal_reopen_hours(o["wd"], o["hr"])
        allh = st.overall[sym]
        for w, (h, nev) in modal.items():
            s1 = st.tables[sym][w, h]
            w2, h2 = (w, h + 1) if h < 23 else ((w + 1) % 7, 0)
            s2 = st.tables[sym][w2, h2]
            irows.append({"symbol": sym, "track": m["track"], "group": m["group"], "weekday": w, "modal_reopen_hour": h,
                          "n_reopen_events": nev, "spread_first_hour_points": s1, "spread_second_hour_points": s2,
                          "all_hours_median_points": allh,
                          "ratio_first_hour": s1 / allh if np.isfinite(s1) and allh > 0 else np.nan,
                          "ratio_second_hour": s2 / allh if np.isfinite(s2) and allh > 0 else np.nan})
    ins = pd.DataFrame(irows)
    ctx.table(ins, "a8_spread_instrument.csv")
    grows = []
    for (tr, grp, w), d in ins.groupby(["track", "group", "weekday"]):
        r1 = d["ratio_first_hour"].dropna()
        r2 = d["ratio_second_hour"].dropna()
        grows.append({"track": tr, "group": grp, "weekday": int(w), "n_instruments": len(r1),
                      "median_modal_hour": float(d["modal_reopen_hour"].median()),
                      "median_ratio_first_hour": float(r1.median()) if len(r1) else np.nan,
                      "q25_ratio_first_hour": float(r1.quantile(.25)) if len(r1) else np.nan,
                      "q75_ratio_first_hour": float(r1.quantile(.75)) if len(r1) else np.nan,
                      "median_ratio_second_hour": float(r2.median()) if len(r2) else np.nan})
    ctx.table(pd.DataFrame(grows), "a8_spread_group.csv")
    if missing:
        ctx.errors.extend({"tf": "H1", "track": "", "group": "", "symbol": s, "error": "no row in spread table (spread step skipped)"}
                          for s in missing)
    return len(ins)


# ------------------------------------------------------------------------------------------
def _figures(ctx, grp, jmp, exc):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    groups = [("long", "fx_major_minor"), ("long", "fx_cross"), ("long", "index")]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    for ax, cn in zip(axs, C2.CLASS_NAMES):
        for (tr, g) in groups:
            d = exc[(exc["track"] == tr) & (exc["group"] == g) & (exc["class"] == cn)]
            if len(d):
                ax.plot(d["x_A"], d["share_abs_gap_gt_x"].clip(lower=1e-7), lw=1.4,
                        label="%s (n=%d)" % (g, int(d["n_breaks"].iloc[0])))
        ax.set_yscale("log")
        ax.set_ylim(1e-5, 1.2)
        ax.set_title(cn.replace("_", " "), fontsize=9)
        ax.set_xlabel("|gap| in A (ATR 20 before the break)", fontsize=8)
        ax.grid(alpha=0.3, which="both")
        ax.legend(fontsize=7)
    axs[0].set_ylabel("share of breaks with |gap| above x", fontsize=8)
    fig.suptitle("A8 size of the gap over breaks by class, FX and index groups (long track, H1, discovery)", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    ctx.figure(fig, "a8_gap_size_by_class.png")
    plt.close(fig)
    show = [("long", "fx_major_minor"), ("long", "fx_cross"), ("long", "index"), ("long", "commodity"),
            ("long", "etf_us"), ("long", "share_us"), ("recent", "share_us")]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.4), sharey=True)
    w = 0.2
    for ax, cn in zip(axs, C2.CLASS_NAMES):
        for i, d_ in enumerate((1.0, 1.5, 2.0, 3.0)):
            vals = []
            for tr, g in show:
                x = jmp[(jmp["track"] == tr) & (jmp["group"] == g) & (jmp["class"] == cn) & (jmp["stop_A"] == d_)]
                vals.append(float(x["share_positions_jumped"].iloc[0]) if len(x) else np.nan)
            ax.bar(np.arange(len(show)) + (i - 1.5) * w, np.clip(vals, 1e-7, None), w, label="stop %g A" % d_)
        ax.set_yscale("log")
        ax.set_xticks(np.arange(len(show)))
        ax.set_xticklabels(["%s\n%s" % (g, tr) for tr, g in show], fontsize=6, rotation=40, ha="right")
        ax.set_title(cn.replace("_", " "), fontsize=9)
        ax.grid(alpha=0.3, which="both", axis="y")
    axs[0].set_ylabel("share of hypothetical positions with the stop jumped", fontsize=8)
    axs[0].legend(fontsize=7)
    fig.suptitle("A8 jumped stops (long and short pooled; bars below 1e-7 are zero)", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    ctx.figure(fig, "a8_jumped_stop_shares.png")
    plt.close(fig)


def main():
    ctx = C2.Ctx2("A8", "research/p3_atlas2/a8_gaps.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
