#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase-1 deliverable: what is affordable to trade where (PLAN section 5, cost model cm-mt5-0.1).

    python build_cost_map.py --repo /home/user/robertino-mt5-data --export mt5bot_export_quicktest \
        [--commission commission.csv]

Spread statistics (points, no prices) may cover any period. Bar ranges use DEVELOPMENT-period bars only
(through research.common.dataloader). Until the commission is measured (open issue I-002) the cost ratio
is SPREAD ONLY. commission.csv (symbol, round_trip_commission_points) can be supplied to rebuild the map.
"""
import argparse
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p1_data_inventory.check_export import md_table  # noqa: E402

THRESHOLD = 0.15                   # PLAN s.5: round-trip cost > 15% of median bar range
TF_ORDER = ["M15", "M30", "H1", "H4", "D1"]
NATIVE = ["M15", "H1", "D1"]
RESAMPLED = {"M30": ("M15", 1800), "H4": ("H1", 14400)}
MIN_TICKS = 30                     # buckets below this are not eligible for best/worst windows
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]    # exporter: weekday 0 = Monday
TICK_COLS = ["n_ticks", "n_days", "spread_min", "p25", "median", "p75", "p90", "p99", "max",
             "mean_tickweighted", "mean_timeweighted", "point", "digits"]


def resample_bars(df, seconds):
    """Resample real bars to a coarser timeframe, aligned on the raw server-time axis
    (bucket start = time - time % seconds). First open, max high, min low, last close, summed volumes.
    Buckets keep whatever sub-bars exist (partial buckets at session edges are not dropped)."""
    key = df["time"].values - df["time"].values % seconds
    g = df.assign(bucket=key).groupby("bucket", sort=True)
    out = pd.DataFrame({"time": g["time"].first().index.values, "open": g["open"].first().values,
                        "high": g["high"].max().values, "low": g["low"].min().values,
                        "close": g["close"].last().values, "tick_volume": g["tick_volume"].sum().values})
    return out


def weighted_median(values, weights):
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    m = ~(np.isnan(v) | np.isnan(w)) & (w > 0)
    if not m.any():
        return float("nan")
    v, w = v[m], w[m]
    o = np.argsort(v, kind="stable")
    v, w = v[o], w[o]
    c = np.cumsum(w)
    i = int(np.searchsorted(c, 0.5 * c[-1], side="left"))
    return float(v[i])


def window_extremes(g):
    """Best and worst 4-hour window of the week (non-wrapping, all four hourly buckets present with
    n_ticks >= MIN_TICKS), by the mean of the four bucket medians."""
    d = g.set_index(g["weekday"].astype(int) * 24 + g["hour"].astype(int)).sort_index()
    best = worst = None
    for s in d.index:
        idx = [s + k for k in range(4)]
        if not all(i in d.index and d.at[i, "n_ticks"] >= MIN_TICKS for i in idx):
            continue
        v = float(np.mean([d.at[i, "median"] for i in idx]))
        if best is None or v < best[0]:
            best = (v, s)
        if worst is None or v > worst[0]:
            worst = (v, s)
    f = lambda t: (t[0], "%s %02d:00 +4h" % (WEEKDAYS[t[1] // 24], t[1] % 24)) if t else (np.nan, "")  # noqa: E731
    return f(best), f(worst)


def read_commission(path):
    if path is None or not Path(path).is_file():
        return {}
    c = pd.read_csv(path, dtype={"symbol": str})
    need = {"symbol", "round_trip_commission_points"}
    if not need.issubset(c.columns):
        raise ValueError("commission.csv needs columns %s" % sorted(need))
    return dict(zip(c["symbol"], pd.to_numeric(c["round_trip_commission_points"], errors="coerce")))


def spread_tables(repo, export_name):
    small = dl.small_dir(repo, export_name)
    tick = dl.numeric(dl.read_small(repo, export_name, "spread_by_hour_ticks.tsv"),
                      ["weekday", "hour"] + TICK_COLS)
    m1p = small / "spread_by_year_hour_m1.tsv"
    m1 = dl.numeric(dl.read_small(repo, export_name, "spread_by_year_hour_m1.tsv"),
                    ["year", "hour", "n_bars", "spread_min", "spread_median", "spread_mean", "spread_p90",
                     "spread_max"]) if m1p.is_file() else pd.DataFrame()
    return tick, m1


def symbol_spread_summary(tick, m1):
    rows = []
    for sym, g in tick.groupby("symbol"):
        w = g["n_days"]                                   # time proxy: observed hour-buckets (days x 1 h)
        mean_tw = float(np.nansum(g["mean_timeweighted"] * w) / w[g["mean_timeweighted"].notna()].sum()) \
            if g["mean_timeweighted"].notna().any() else np.nan
        mean_tick = float(np.sum(g["mean_tickweighted"] * g["n_ticks"]) / g["n_ticks"].sum())
        (bv, bw), (wv, ww) = window_extremes(g)
        r = {"symbol": sym, "n_ticks": int(g["n_ticks"].sum()), "n_buckets": len(g),
             "spread_mean_timeweighted": mean_tw, "spread_mean_tickweighted": mean_tick,
             "spread_median": weighted_median(g["median"], w),
             "spread_median_tickweighted": weighted_median(g["median"], g["n_ticks"]),
             "best_4h_median": bv, "best_4h_window": bw, "worst_4h_median": wv, "worst_4h_window": ww,
             "point": g["point"].iloc[0], "digits": g["digits"].iloc[0]}
        if len(m1):
            mm = m1[m1["symbol"] == sym]
            if len(mm):
                dev = mm[mm["year"] <= 2022]
                rec = mm[mm["year"] >= 2023]
                r["m1_spread_median_to_2022"] = weighted_median(dev["spread_median"], dev["n_bars"]) if len(dev) else np.nan
                r["m1_spread_median_2023_on"] = weighted_median(rec["spread_median"], rec["n_bars"]) if len(rec) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def m1_by_year(m1):
    if not len(m1):
        return pd.DataFrame(columns=["symbol", "year", "n_bars", "spread_median", "spread_mean"])
    out = []
    for (sym, yr), g in m1.groupby(["symbol", "year"]):
        out.append({"symbol": sym, "year": int(yr), "n_bars": int(g["n_bars"].sum()),
                    "spread_median": weighted_median(g["spread_median"], g["n_bars"]),
                    "spread_mean": float(np.sum(g["spread_mean"] * g["n_bars"]) / g["n_bars"].sum())})
    return pd.DataFrame(out)


def range_table(repo, export_name, units, issues):
    """Median development-period bar range in points per symbol and timeframe (M15, H1, D1 native;
    M30 from M15 and H4 from H1 by resampling real bars)."""
    rows = []
    for r in units.itertuples():
        if r.tf not in NATIVE or r.status != "done" or not (r.n_presealed > 0) or not r.path:
            continue
        try:
            df = dl.load_bars(repo, export_name, r.tf, r.file_name, period="development")
        except Exception as e:
            issues.append("bars %s %s could not be loaded: %s" % (r.symbol, r.tf, str(e)[:120]))
            continue
        pt = df.attrs["point"]
        todo = [(r.tf, df)]
        for dst, (src, sec) in RESAMPLED.items():
            if src == r.tf and len(df):
                todo.append((dst, resample_bars(df, sec)))
        for tf, d in todo:
            rng = np.round(((d["high"] - d["low"]) / pt).values, 6)    # removes float noise only
            rows.append({"symbol": r.symbol, "tf": tf, "n_bars_dev": int(len(d)),
                         "median_range_points": float(np.median(rng)) if len(d) else np.nan})
    return pd.DataFrame(rows)


def build(repo, export_name, run, commission_path=None, out_dir=None, top_n=30):
    out = Path(out_dir) if out_dir else run.dir
    out.mkdir(parents=True, exist_ok=True)
    issues = []
    st = dl.read_small(repo, export_name, "symbols_static.tsv")
    inv = dl.list_units(repo, export_name)
    tick, m1 = spread_tables(repo, export_name)
    if not len(m1):
        issues.append("spread_by_year_hour_m1.tsv missing or empty: no long-run M1 spread by year")
    comm = read_commission(commission_path)
    summ = symbol_spread_summary(tick, m1)
    rng = range_table(repo, export_name, inv, issues)
    info = st[["name", "tier", "top_group"]].rename(columns={"name": "symbol"})
    symbols = sorted(set(rng["symbol"]) | set(summ["symbol"]))
    base = pd.DataFrame({"symbol": symbols}).merge(info, on="symbol", how="left")
    tfs = [t for t in TF_ORDER if t in set(rng["tf"])] or NATIVE
    rows = []
    for tf in tfs:
        d = base.merge(summ[["symbol", "spread_median"]], on="symbol", how="left") \
                .merge(rng[rng["tf"] == tf][["symbol", "n_bars_dev", "median_range_points"]], on="symbol", how="left")
        d["tf"] = tf
        rows.append(d)
    cm = pd.concat(rows, ignore_index=True)
    cm["commission_points"] = cm["symbol"].map(comm) if comm else np.nan
    cm["cost_points"] = cm["spread_median"] + cm["commission_points"].fillna(0.0)
    cm["cost_ratio"] = np.where(cm["median_range_points"] > 0, cm["cost_points"] / cm["median_range_points"], np.nan)
    has_c = cm["commission_points"].notna()
    cm["ratio_basis"] = np.where(has_c, "spread+commission", "spread_only")
    cm["not_affordable"] = np.where(cm["cost_ratio"].isna(), "no_data",
                                    np.where(cm["cost_ratio"] > THRESHOLD, "yes", "no"))
    cm = cm.merge(summ[["symbol", "spread_mean_timeweighted", "spread_median_tickweighted", "best_4h_median",
                        "best_4h_window", "worst_4h_median", "worst_4h_window"]
                       + [c for c in ("m1_spread_median_to_2022", "m1_spread_median_2023_on") if c in summ.columns]],
                  on="symbol", how="left")
    cm = cm.rename(columns={"spread_median": "median_spread_points"})
    cm["tf"] = pd.Categorical(cm["tf"], TF_ORDER, ordered=True)
    cm = cm.sort_values(["symbol", "tf"]).reset_index(drop=True)
    cm["tf"] = cm["tf"].astype(str)
    cm.to_csv(out / "cost_map.csv", index=False)

    cbh = tick.copy()
    cbh["weekday_name"] = cbh["weekday"].astype(int).map(dict(enumerate(WEEKDAYS)))
    cbh = cbh.merge(info, on="symbol", how="left")
    cbh.to_csv(out / "cost_by_hour.csv", index=False)
    summ.to_csv(out / "cost_spread_summary.csv", index=False)
    m1y = m1_by_year(m1)
    m1y.to_csv(out / "cost_m1_spread_by_year.csv", index=False)

    # ---- figures -------------------------------------------------------------------------------
    dev_range = dl.date_range_text(inv, upto=dl.VALIDATION_FROM)
    footer = runlog.figure_footer(run.run_id, dl.data_hash(repo, export_name),
                                  "bars: " + dev_range + " (development); spreads: all ticks exported")
    figs = []
    core = set(info[info["tier"] == "core"]["symbol"])
    liq = tick[tick["symbol"].isin(core)].groupby("symbol")["n_ticks"].sum().sort_values(ascending=False).head(top_n)
    if len(liq):
        names = list(liq.index)
        nc = min(5, len(names))
        nr = int(np.ceil(len(names) / nc))
        fh = 2.3 * nr + 2.2
        fig, axes = plt.subplots(nr, nc, figsize=(3.3 * nc + 1.2, fh), squeeze=False)
        im = None
        for ax in axes.ravel():
            ax.axis("off")
        for k, sym in enumerate(names):
            ax = axes.ravel()[k]
            ax.axis("on")
            g = tick[tick["symbol"] == sym]
            mat = np.full((7, 24), np.nan)
            for r in g.itertuples():
                mat[int(r.weekday), int(r.hour)] = r.median
            ov = float(summ.loc[summ["symbol"] == sym, "spread_median"].iloc[0])
            with np.errstate(all="ignore"):
                rel = np.log2(np.where(mat > 0, mat, np.nan) / ov) if ov > 0 else mat * np.nan
            im = ax.imshow(rel, aspect="auto", cmap="RdYlGn_r", vmin=-2, vmax=2)
            ax.set_title("%s (median %.1f pts)" % (sym, ov), fontsize=8)
            ax.set_yticks(range(7))
            ax.set_yticklabels(WEEKDAYS, fontsize=6)
            ax.set_xticks([0, 6, 12, 18, 23])
            ax.set_xticklabels(["0", "6", "12", "18", "23"], fontsize=6)
            if k // nc == nr - 1 or k + nc >= len(names):
                ax.set_xlabel("hour of day (server time)", fontsize=6)
        fig.suptitle("Tick spread: median per weekday x hour, relative to the symbol's overall median\n"
                     "(colour = log2 ratio, red = costlier than usual; panel title gives the overall median in "
                     "points); %d most liquid core symbols by tick count" % len(names), fontsize=10)
        cax = fig.add_axes([0.93, 0.25, 0.012, 0.5])
        fig.colorbar(im, cax=cax, label="log2(bucket median / overall median)")
        fig.subplots_adjust(left=0.06, right=0.91, top=1 - 1.3 / fh, bottom=0.8 / fh, hspace=0.6, wspace=0.25)
        fig.text(0.01, 0.005, footer, fontsize=6)
        fig.savefig(out / "fig_spread_heatmap.png", dpi=130)
        plt.close(fig)
        figs.append("fig_spread_heatmap.png")
    h1 = cm[(cm["tf"] == "H1") & cm["cost_ratio"].notna()].sort_values("cost_ratio")
    if len(h1):
        sel = h1 if len(h1) <= 60 else pd.concat([h1.head(30), h1.tail(30)])
        fig, ax = plt.subplots(figsize=(8, 0.22 * len(sel) + 2.2))
        colors = ["#b03030" if v == "yes" else "#2a6f97" for v in sel["not_affordable"]]
        ax.barh(range(len(sel)), sel["cost_ratio"], color=colors)
        ax.set_yticks(range(len(sel)))
        ax.set_yticklabels(sel["symbol"], fontsize=6)
        ax.axvline(THRESHOLD, color="k", ls="--", lw=1)
        ax.set_xlabel("cost ratio = median tick spread (points) / median H1 bar range (points) [%s], "
                      "dashed line = %.2f (PLAN s.5)" % (
                          "spread only, commission not yet measured" if (sel["ratio_basis"] == "spread_only").all()
                          else "spread + commission", THRESHOLD), fontsize=7)
        ax.set_title("Cost ratio at H1, ranked (red = not affordable)%s" % (
            "; showing the 30 lowest and 30 highest of %d" % len(h1) if len(h1) > 60 else ""), fontsize=9)
        fig.text(0.01, 0.005, footer, fontsize=6)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        fig.savefig(out / "fig_cost_ratio_h1.png", dpi=130)
        plt.close(fig)
        figs.append("fig_cost_ratio_h1.png")

    # ---- summary md -----------------------------------------------------------------------------
    spread_only = bool((cm["ratio_basis"] == "spread_only").all())
    L = []
    if spread_only:
        L += ["**SPREAD ONLY: commission is not yet measured (open issue I-002), so `commission_points` is empty and "
              "every cost ratio is `spread_only`. The affordable counts below are an upper bound.** Rebuild with "
              "`--commission commission.csv` (symbol, round_trip_commission_points) once measured.", ""]
    else:
        L += ["Cost ratio uses spread plus the round-trip commission from commission.csv for the symbols listed "
              "there; other symbols are `spread_only`.", ""]
    L += ["# Cost map summary - %s" % export_name, "", "- run ID: %s" % run.run_id,
          "- data hash: %s" % dl.data_hash(repo, export_name),
          "- date range: bars %s (development only); spreads: all exported ticks (spread statistics carry no prices)" % dev_range,
          "- cost model: %s; not_affordable when cost ratio > %.2f (PLAN s.5)" % (dl.COST_MODEL, THRESHOLD), "",
          "Definitions: spread = tick spread in points (ask - bid) / point; per-symbol median = weighted median "
          "of the 168 weekday-hour bucket medians weighted by observed days (time proxy; the exporter keeps "
          "quantiles per bucket, not overall); bar range = median (high - low) / point over development bars; "
          "M30 from M15 and H4 from H1 by resampling real bars aligned on the raw time axis.", ""]
    cnt = cm.groupby(["top_group", "tf", "not_affordable"]).size().unstack(fill_value=0)
    for c in ("no", "yes", "no_data"):
        if c not in cnt.columns:
            cnt[c] = 0
    cnt = cnt.rename(columns={"no": "affordable", "yes": "not_affordable"}).reset_index()
    cnt["tf"] = pd.Categorical(cnt["tf"], TF_ORDER, ordered=True)
    cnt = cnt.sort_values(["top_group", "tf"])
    L += ["## Symbols by top_group and timeframe", "", md_table(cnt[["top_group", "tf", "affordable", "not_affordable",
                                                                 "no_data"]]), ""]
    tot = cm.groupby("tf", observed=True)["not_affordable"].value_counts().unstack(fill_value=0).reset_index()
    tot = tot.rename(columns={"no": "affordable", "yes": "not_affordable"})
    L += ["## All symbols", "", md_table(tot), ""]
    if "m1_spread_median_to_2022" in cm.columns:
        s2 = summ.dropna(subset=["m1_spread_median_to_2022", "m1_spread_median_2023_on"]) \
            if "m1_spread_median_2023_on" in summ.columns else summ.iloc[0:0]
        if len(s2):
            s2 = s2.assign(ratio=s2["m1_spread_median_2023_on"] / s2["m1_spread_median_to_2022"])
            L += ["## Spread change, M1-bar spread (median, points): up to 2022 vs 2023 onward", "",
                  md_table(s2[["symbol", "m1_spread_median_to_2022", "m1_spread_median_2023_on", "ratio"]], "%.2f"), ""]
    if issues:
        L += ["## Open issues", ""] + ["- " + i for i in issues] + [""]
    L += ["---", footer, ""]
    (out / "cost_map_summary.md").write_text("\n".join(L), encoding="utf-8")
    outputs = ["cost_map.csv", "cost_by_hour.csv", "cost_spread_summary.csv", "cost_m1_spread_by_year.csv",
               "cost_map_summary.md"] + figs
    return {"outputs": outputs, "issues": issues, "cm": cm, "spread_only": spread_only, "footer": footer,
            "counts": cnt}


def run_cost_map(repo, export_name, runs_root=None, study_dir=None, commission_path=None):
    run = runlog.new_run("P1", script="research/p1_data_inventory/build_cost_map.py",
                         args=["--repo", str(repo), "--export", export_name, "--commission", str(commission_path)],
                         data_hash=dl.data_hash(repo, export_name), export_name=export_name, runs_root=runs_root)
    try:
        res = build(repo, export_name, run, commission_path)
    except Exception as e:
        runlog.finish_run(run, [], status="crashed", notes="%s: %s" % (type(e).__name__, e))
        raise
    runlog.finish_run(run, res["outputs"], notes={"issues": res["issues"], "spread_only": res["spread_only"]})
    if study_dir:
        for f in res["outputs"]:
            sub = "figures" if f.endswith(".png") else "tables"
            d = Path(study_dir) / sub
            d.mkdir(parents=True, exist_ok=True)
            shutil.copy2(run.dir / f, d / f)
    return run, res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=dl.DEFAULT_REPO)
    ap.add_argument("--export", default="mt5bot_export_quicktest")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--study-dir", default=str(HERE))
    ap.add_argument("--commission", default=str(HERE / "commission.csv"))
    a = ap.parse_args(argv)
    run, res = run_cost_map(a.repo, a.export, a.runs_root, a.study_dir, a.commission)
    print("cost map run %s (%s): %s" % (run.run_id, "spread only" if res["spread_only"] else "with commission", run.dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
