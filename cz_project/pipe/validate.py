"""Stage 3: forwarded configs of every study evaluated on a window (default validation).  Never reads vault /
test / holdout (those go through gate.py).  Every function takes the window as an argument; `train` is allowed
as a development stand-in.

Usage: python -m pipe.validate --window validation --forward runs/S2-0001/forward_configs.json \
          --out runs/S3-0001 --n-total <N> [--jobs 4] [--only study ...]
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from sim import fastsim as fs

from . import configs as cfgmod
from . import costs, data, evalcore, metrics, optimize, portfolio, run_stage, stats, windows

BH_Q = 0.10
GATES = ["g_trades", "g_train", "g_val", "g_cost", "g_monthly", "g_dd", "g_stab", "g_multiple", "g_cross"]
WF_FOLDS = 5


def cand_id(study, name):
    return name if name.startswith(study) else f"{study}#{name}"


def vec_of(params):
    return cfgmod.dict_to_vec(params)


# ----------------------------------------------------------------------------- neighbour check (15.4)
def peers_of(symbol, cells: pd.DataFrame, k=20):
    """cells: one row per instrument of the study's universe config (symbol, region, asset_class, cost_class, dv).
    US: same asset-class folder, nearest k by |log median dollar volume|; fx / crypto: sharing a currency;
    other classes: same folder."""
    me = cells[cells.symbol == symbol]
    if me.empty:
        return cells.iloc[0:0]
    me = me.iloc[0]
    others = cells[cells.symbol != symbol]
    if me.region == "us":
        o = others[others.asset_class == me.asset_class].copy()
        if np.isfinite(me.dv):
            o["d"] = (np.log10(o.dv.clip(lower=1).fillna(1)) - math.log10(max(me.dv, 1))).abs()
            return o.sort_values(["d", "symbol"]).head(k)
        return o.sort_values("symbol").head(k)
    if me.cost_class in ("fx", "crypto"):
        s = me.symbol.lower().split(".")[0]
        ccy = {s[:3], s[3:6]} if len(s) >= 6 else {s}
        keep = [bool(ccy & ({x.lower().split(".")[0][:3], x.lower().split(".")[0][3:6]}
                            if len(x.split(".")[0]) >= 6 else {x.lower()})) for x in others.symbol]
        return others[keep]
    return others[others.asset_class == me.asset_class]


def neighbour_check(symbol, cells: pd.DataFrame, share_needed=0.60):
    """-> (share of peers net positive, n peers, pass).  cells needs net_r per instrument for the SAME config."""
    p = peers_of(symbol, cells)
    if len(p) == 0:
        return float("nan"), 0, False
    sh = float((p.net_r > 0).mean())
    return sh, int(len(p)), sh >= share_needed


# ----------------------------------------------------------------------------- one config on one universe
def walk_forward(adm: pd.DataFrame):
    """5 rolling folds over the loaded span (train+validation): in-sample 60%, out 20% of each fold window;
    consecutive folds step by the out length.  Position = fraction of each series' [warm-up end, window end).
    Config is fixed (no refit): returns the net R (base cost) of each fold's out-of-sample part."""
    W = 1.0 / (1.0 + 0.2 * (WF_FOLDS - 1))
    s = 0.2 * W
    nets = []
    for k in range(WF_FOLDS):
        a, b = k * s + 0.6 * W, k * s + 0.8 * W
        nets.append(float(adm.loc[(adm.pos >= a) & (adm.pos < b), "r0"].sum()))
    return nets


def eval_config(uni, st, name, trial, vec, window):
    df = uni.trades(vec)
    m = uni.meta
    w0, w1 = int(m.w0.min()), int(m.w1.max())
    tw0 = int(min(r["t_warm"] for r in st["rows"]))
    tw1 = int(max(r["t_train_end"] for r in st["rows"]))
    cid = cand_id(st["key"], name)
    row = dict(cand_id=cid, study=st["key"], pair=st["pair"], universe=st["universe"], config=name,
               trial=-1 if trial is None else trial, is_ref=trial is None, window=window,
               n_series=st["n_series"], n_series_loaded=len(m), n_load_failed=uni.n_load_failed,
               n_failed_runs=uni.n_failed_runs)
    W = df[df.in_win] if len(df) else df
    T = df[df.in_train] if len(df) else df
    pw, mw = portfolio.run(W, w0, w1) if len(W) else (metrics._empty() | dict(trades=0, skipped_cap=0, net_r_over_dd=np.nan), np.zeros(0, bool))
    pt, _ = portfolio.run(T, tw0, tw1) if len(T) else (metrics._empty() | dict(trades=0, skipped_cap=0, net_r_over_dd=np.nan), None)
    for k in ("trades", "net_r", "pf", "nw_p", "win_rate", "max_dd_r"):
        row["t_" + k] = pt[k]
    for k, v in pw.items():
        row["w_" + k] = v
    a = W[mw] if len(W) else W
    for col, nm in (("r1", "p1"), ("r2", "p2"), ("ratr", "atr"), ("rsp2", "sp2"), ("rsp3", "sp3")):
        row["w_net_r_" + nm] = float(a[col].sum()) if len(a) else 0.0
    row["w_n_long"] = int((a.direction > 0).sum()) if len(a) else 0
    row["w_n_short"] = int((a.direction < 0).sum()) if len(a) else 0
    row["w_net_r_long"] = float(a.loc[a.direction > 0, "r0"].sum()) if len(a) else 0.0
    row["w_net_r_short"] = float(a.loc[a.direction < 0, "r0"].sum()) if len(a) else 0.0
    for g in (1, 2, 3, 4):
        row[f"w_n_grade{g}"] = int((a.grade == g).sum()) if len(a) else 0
        row[f"w_net_r_grade{g}"] = float(a.loc[a.grade == g, "r0"].sum()) if len(a) else 0.0
    # walk-forward over the whole loaded span (train + window)
    allt = df[df.in_train | df.in_win] if len(df) else df
    if len(allt):
        mk = portfolio.admit(allt.symbol.to_numpy(), allt.entry_ts.to_numpy(), allt.exit_ts.to_numpy(), allt.unit.to_numpy())
        nets = walk_forward(allt[mk])
    else:
        nets = [0.0] * WF_FOLDS
    row["wf_folds_positive"] = int(sum(x > 0 for x in nets))
    row["wf_fold_nets"] = json.dumps([round(x, 4) for x in nets])
    # instruments (cells, base cost, no portfolio cap)
    cells = []
    for sym, g in (W.groupby("symbol") if len(W) else []):
        r = g.r0.to_numpy()
        gw, gl = r[r > 0].sum(), -r[r < 0].sum()
        t, p = metrics.newey_west_p(r[np.argsort(g.exit_ts.to_numpy(), kind="stable")])
        cells.append(dict(cand_id=cid, study=st["key"], pair=st["pair"], universe=st["universe"], config=name,
                          symbol=sym, n=len(r), net_r=float(r.sum()), pf=float(gw / gl) if gl > 0 else (np.inf if gw > 0 else np.nan),
                          win_rate=float((r > 0).mean()), nw_t=t, nw_p=p, n_ge30=len(r) >= 30))
    cdf = pd.DataFrame(cells)
    if len(cdf):
        cdf = cdf.merge(m[["symbol", "region", "asset_class", "cost_class", "dv"]], on="symbol", how="left")
    n30 = cdf[cdf.n_ge30] if len(cdf) else cdf
    row["n_inst_trading"] = len(cdf)
    row["n_inst_ge30"] = len(n30)
    row["inst_share_positive"] = float((n30.net_r > 0).mean()) if len(n30) else float("nan")
    if len(cdf):
        best = cdf.sort_values(["net_r", "symbol"], ascending=[False, True]).iloc[0].symbol
        rest = W[W.symbol != best]
        pr_, _ = portfolio.run(rest, w0, w1) if len(rest) else ({"net_r": 0.0}, None)
        row["best_instrument"] = best
        row["w_net_r_best_removed"] = float(pr_["net_r"])
        allm = m.assign(net_r=m.symbol.map(cdf.set_index("symbol").net_r).fillna(0.0))
        row["single_instrument"] = len(n30) < 5
        sh, npeer, ok = neighbour_check(best, allm)
        row["neighbour_share_best"], row["neighbour_n_peers"], row["neighbour_pass"] = sh, npeer, ok
    else:
        row.update(best_instrument="", w_net_r_best_removed=0.0, single_instrument=True,
                   neighbour_share_best=np.nan, neighbour_n_peers=0, neighbour_pass=False)
    row["g_cross"] = bool(len(n30) >= 5 and row["inst_share_positive"] >= 0.60 and row["w_net_r_best_removed"] > 0)
    return row, cdf


def add_gates(row):
    g = {}
    g["g_trades"] = row["t_trades"] >= 300 and row["w_trades"] >= 100
    g["g_train"] = row["t_net_r"] > 0 and row["t_pf"] >= 1.15
    g["g_val"] = row["w_net_r"] > 0 and row["w_pf"] >= 1.20
    g["g_cost"] = row["w_net_r_p1"] > 0
    g["g_monthly"] = row["w_pos_month_share"] >= 0.55 and row["w_best_month_share"] <= 0.30
    g["g_dd"] = row["w_max_dd_r"] <= 20 and row["w_net_r_over_dd"] >= 2.0
    g["g_stab"] = row["w_r2"] >= 0.80 and row["wf_folds_positive"] >= 4
    return {k: bool(v) for k, v in g.items()}


# ----------------------------------------------------------------------------- front and score (section 10)
PARETO = [("w_net_r", 1), ("w_pf", 1), ("w_win_rate", 1), ("w_payoff", 1), ("w_max_dd_r", -1), ("w_r2", 1)]


def pareto_mask(df):
    X = np.column_stack([s * df[c].fillna(-np.inf).replace(np.inf, 1e12).to_numpy(float) for c, s in PARETO])
    n = len(X)
    nd = np.ones(n, bool)
    for i in range(n):
        for j in range(n):
            if i != j and (X[j] >= X[i]).all() and (X[j] > X[i]).any():
                nd[i] = False
                break
    return nd


def section10_score(front):
    n = len(front)

    def pct(v):
        if n == 1:
            return np.ones(1)
        return (rankdata(v, method="average") - 1) / (n - 1)
    return (0.25 * pct(front.w_net_r.to_numpy()) + 0.20 * pct(front.w_pf.to_numpy())
            + 0.20 * pct(-front.w_max_dd_r.to_numpy()) + 0.15 * pct(front.w_r2.fillna(0).to_numpy())
            + 0.10 * pct(front.w_win_rate.to_numpy()) + 0.10 * pct(front.w_payoff.fillna(0).to_numpy()))


def finalize(cand: pd.DataFrame, cells: pd.DataFrame, n_total: int):
    cand = cand.copy()
    # DSR per study
    cand["dsr"] = np.nan
    cand["sharpe_var_used"] = np.nan
    for study, g in cand.groupby("study"):
        T = g.w_n_days.max()
        V = stats.sharpe_variance(g.w_sharpe_daily.to_numpy(), T)
        for i in g.index:
            cand.loc[i, "sharpe_var_used"] = V
            cand.loc[i, "dsr"] = stats.deflated_sharpe(g.w_sharpe_daily[i], g.w_n_days[i], g.w_skew_daily[i],
                                                       g.w_kurt_daily[i], n_total, V)
    # BH: instrument cells across ALL cells of the run; portfolio p-values across candidates
    rej, adj = stats.benjamini_hochberg(cells.nw_p.to_numpy() if len(cells) else [], BH_Q)
    if len(cells):
        cells = cells.assign(bh_q=adj, bh_reject=rej)
        cand["n_cells_bh"] = cand.cand_id.map(cells.groupby("cand_id").bh_reject.sum()).fillna(0).astype(int)
    else:
        cand["n_cells_bh"] = 0
    prej, padj = stats.benjamini_hochberg(cand.w_nw_p.to_numpy(), BH_Q)
    cand["bh_p_portfolio"], cand["bh_pass_portfolio"] = padj, prej
    cand["g_multiple"] = (cand.dsr >= 0.95) & cand.bh_pass_portfolio
    cand["hard_pass"] = cand[GATES].all(axis=1)
    cand["plateau_status"] = "pending (plateau.py)"
    cand["red_team_status"] = "pending"
    cand["pareto_front"] = False
    cand["score_s10"] = np.nan
    hp = cand[cand.hard_pass]
    if len(hp):
        pm = pareto_mask(hp)
        fr = hp[pm]
        cand.loc[fr.index, "pareto_front"] = True
        cand.loc[fr.index, "score_s10"] = section10_score(fr)
    return cand, cells


# ----------------------------------------------------------------------------- driver
def run_window(forward_doc, splits_path, window, n_total, jobs=1, only=None, log=print, universe_hook=None):
    studies = {s["key"]: s for s in optimize.list_studies(splits_path)}
    cand_rows, cell_frames = [], []
    for key, fdoc in forward_doc["studies"].items():
        if only and key not in only:
            continue
        st = studies[key]
        t0 = time.time()
        uni = evalcore.Universe(st["rows"], window, jobs=jobs) if universe_hook is None else universe_hook(st, window)
        try:
            for c in fdoc["configs"]:
                row, cdf = eval_config(uni, st, c["name"], c["trial"], vec_of(c["params"]), window)
                row.update(add_gates(row))
                cand_rows.append(row)
                if len(cdf):
                    cell_frames.append(cdf)
        finally:
            uni.close()
        log(f"{key}: {len(fdoc['configs'])} configs in {time.time() - t0:.0f}s")
    cand = pd.DataFrame(cand_rows)
    cells = pd.concat(cell_frames, ignore_index=True) if cell_frames else pd.DataFrame()
    return finalize(cand, cells, n_total)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", required=True)
    ap.add_argument("--forward", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-total", type=int, required=True)
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    if a.window in windows.SEALED:
        raise SystemExit(f"REFUSED: '{a.window}' is read only by gate.py")
    if a.window not in windows.OPEN:
        raise SystemExit("window must be validation (or train as a development stand-in)")
    t0 = time.time()
    doc = json.loads(Path(a.forward).read_text())
    cand, cells = run_window(doc, a.splits, a.window, a.n_total, a.jobs, a.only)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cand.to_parquet(out / "candidates.parquet", index=False)
    cells.to_parquet(out / "cells.parquet", index=False)
    meta = dict(run_id=out.name, window=a.window, n_total=a.n_total, n_candidates=len(cand), n_cells=len(cells),
                forward=a.forward, forward_sha256=cfgmod.file_sha256(a.forward),
                data_hashes={s: data.archive_hashes(s) for s in data.STEMS},
                cost_model_version=costs.COST_MODEL_VERSION, git_commit=run_stage.git_info(), jobs=a.jobs,
                wall_seconds=round(time.time() - t0, 1),
                dsr_note="V = max(var of candidate Sharpes in study, 1/(T-1)); see pipe/stats.py")
    (out / "run_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: meta[k] for k in ("n_candidates", "n_cells", "wall_seconds")}))


if __name__ == "__main__":
    main()
