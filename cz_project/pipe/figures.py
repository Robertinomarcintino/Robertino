"""Figures from run outputs (matplotlib only).  Every figure carries a footer: run id, data-hash prefixes,
date range, cost model version."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import costs, data


def footer_text(run_id, date_range="", hashes=None):
    hashes = hashes or {s: data.archive_hashes(s) for s in data.STEMS}
    h = " ".join(f"{s}:{v[0][:8]}" for s, v in hashes.items() if v)
    return f"run {run_id} | data {h} | {date_range} | cost model {costs.COST_MODEL_VERSION}"


def _finish(fig, path, foot):
    fig.text(0.01, 0.005, foot, fontsize=6, color="0.35", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _dt(ts):
    return pd.to_datetime(np.asarray(ts, np.int64), unit="ns")


def pareto_scatter(cand: pd.DataFrame, path, foot):
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    d = cand.dropna(subset=["w_pf", "w_max_dd_r"])
    sc = ax.scatter(d.w_max_dd_r, d.w_pf.clip(upper=5), c=d.w_win_rate, cmap="viridis", s=22, alpha=.8)
    f = d[d.get("pareto_front", False) == True] if "pareto_front" in d else d.iloc[0:0]
    ax.scatter(f.w_max_dd_r, f.w_pf.clip(upper=5), facecolors="none", edgecolors="red", s=70, label="Pareto front")
    ax.set_xlabel("max drawdown (R)"); ax.set_ylabel("profit factor"); ax.legend(loc="best", fontsize=7)
    fig.colorbar(sc, label="win rate"); ax.set_title("Candidates: PF vs max DD")
    _finish(fig, path, foot)


def equity_curve(trades: pd.DataFrame, path, foot, shading=(), rcol="r0", title="Equity (cumulative R)"):
    """trades: exit_ts, rcol.  shading: [(label, ts0, ts1)] windows."""
    t = trades.sort_values("exit_ts")
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(_dt(t.exit_ts), t[rcol].cumsum().to_numpy(), lw=1)
    for i, (lab, a, b) in enumerate(shading):
        ax.axvspan(_dt([a])[0], _dt([b])[0], color=f"C{i + 1}", alpha=.12, label=lab)
    ax.set_ylabel("cumulative R"); ax.set_title(title); ax.legend(fontsize=7)
    _finish(fig, path, foot)


def portfolio_equity_dd(trades: pd.DataFrame, path, foot, rcol="r0"):
    t = trades.sort_values("exit_ts")
    c = t[rcol].cumsum().to_numpy()
    dd = c - np.maximum.accumulate(np.r_[0.0, c])[1:]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7, 5), sharex=True, gridspec_kw=dict(height_ratios=[2, 1]))
    x = _dt(t.exit_ts)
    a1.plot(x, c, lw=1); a1.set_ylabel("cumulative R"); a1.set_title("Portfolio equity and drawdown")
    a2.fill_between(x, dd, 0, color="C3", alpha=.5); a2.set_ylabel("drawdown (R)")
    _finish(fig, path, foot)


def monthly_heatmap(trades: pd.DataFrame, path, foot, rcol="r0"):
    d = pd.DataFrame({"t": _dt(trades.exit_ts), "r": trades[rcol].to_numpy()})
    p = d.groupby([d.t.dt.year, d.t.dt.month]).r.sum().unstack(fill_value=0.0).reindex(columns=range(1, 13), fill_value=0.0)
    fig, ax = plt.subplots(figsize=(7, 0.5 + 0.4 * len(p)))
    v = max(abs(p.to_numpy()).max(), 1e-9)
    im = ax.imshow(p.to_numpy(), cmap="RdBu", vmin=-v, vmax=v, aspect="auto")
    ax.set_xticks(range(12)); ax.set_xticklabels(range(1, 13)); ax.set_yticks(range(len(p))); ax.set_yticklabels(p.index)
    fig.colorbar(im, label="net R"); ax.set_title("Monthly net R")
    _finish(fig, path, foot)


def r_histogram(trades: pd.DataFrame, path, foot, rcol="r0"):
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.hist(trades[rcol].clip(-5, 10), bins=60, color="C0"); ax.axvline(0, color="k", lw=.6)
    ax.set_xlabel("R multiple (clipped to [-5, 10])"); ax.set_ylabel("trades"); ax.set_title("R-multiple distribution")
    _finish(fig, path, foot)


def cost_sensitivity(cand_row: pd.Series, path, foot):
    labels = ["base", "+1 tick", "+2 ticks", "0.1 ATR", "spread x2", "spread x3"]
    vals = [cand_row.w_net_r, cand_row.w_net_r_p1, cand_row.w_net_r_p2, cand_row.w_net_r_atr,
            cand_row.w_net_r_sp2, cand_row.w_net_r_sp3]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(labels, vals, color=["C0" if v > 0 else "C3" for v in vals]); ax.axhline(0, color="k", lw=.6)
    ax.set_ylabel("net R"); ax.set_title(f"Cost sensitivity: {cand_row.cand_id}", fontsize=8)
    plt.setp(ax.get_xticklabels(), rotation=20)
    _finish(fig, path, foot)


def grade_breakdown(cand_row: pd.Series, path, foot):
    g = ["C", "B", "A", "A+"]
    n = [cand_row[f"w_n_grade{i}"] for i in (1, 2, 3, 4)]
    r = [cand_row[f"w_net_r_grade{i}"] for i in (1, 2, 3, 4)]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.5))
    a1.bar(g, n); a1.set_title("trades by grade"); a2.bar(g, r, color=["C0" if v > 0 else "C3" for v in r])
    a2.axhline(0, color="k", lw=.6); a2.set_title("net R by grade")
    _finish(fig, path, foot)


def plateau_heatmap(grid: pd.DataFrame, path, foot):
    g = grid[grid.kind == "grid"]
    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    if len(g):
        p1, p2 = g.p1.iloc[0], g.p2.iloc[0]
        m = np.full((3, 3), np.nan)
        for _, r in g.iterrows():
            m[int(r.d1) + 1, int(r.d2) + 1] = r.net_r
        v = np.nanmax(np.abs(m)) or 1.0
        im = ax.imshow(m, cmap="RdBu", vmin=-v, vmax=v); fig.colorbar(im, label="net R")
        ax.set_xlabel(p2); ax.set_ylabel(p1); ax.set_xticks(range(3)); ax.set_yticks(range(3))
        ax.set_xticklabels(["-1", "0", "+1"]); ax.set_yticklabels(["-1", "0", "+1"])
    ax.set_title("Plateau: 2-D neighbourhood")
    _finish(fig, path, foot)


def search_pressure(trials: pd.DataFrame, path, foot):
    t = trials.sort_values(["study", "trial"])
    fig, ax = plt.subplots(figsize=(6.5, 4))
    t = t.reset_index(drop=True)
    n = np.arange(1, len(t) + 1)
    ax.plot(n, t.score.cummax().to_numpy(), lw=1.2)
    ax.set_xlabel("cumulative trials (N)"); ax.set_ylabel("best train score so far")
    ax.set_title("Search pressure")
    _finish(fig, path, foot)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="stage-3 run dir (candidates.parquet)")
    ap.add_argument("--trials", default="runs/S2-0001/trials.parquet")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    run = Path(a.run)
    out = Path(a.out or run / "figures")
    meta = json.loads((run / "run_meta.json").read_text())
    foot = footer_text(meta["run_id"], f"window {meta['window']}", meta.get("data_hashes"))
    c = pd.read_parquet(run / "candidates.parquet")
    pareto_scatter(c, out / "pareto.png", foot)
    best = c.sort_values("w_net_r", ascending=False).iloc[0]
    cost_sensitivity(best, out / "cost_sensitivity.png", foot)
    grade_breakdown(best, out / "grades.png", foot)
    if Path(a.trials).exists():
        search_pressure(pd.read_parquet(a.trials), out / "search_pressure.png", foot)
    for g in (run / "plateau").glob("*__plateau_grid.parquet") if (run / "plateau").exists() else []:
        plateau_heatmap(pd.read_parquet(g), out / (g.stem + ".png"), foot)
    print("figures written to", out)


if __name__ == "__main__":
    main()
