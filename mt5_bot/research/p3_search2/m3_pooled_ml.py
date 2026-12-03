# -*- coding: utf-8 -*-
"""M3 one boosted-tree model per track x timeframe (H4, D1) x direction, trained on part-A T32 events of all cells of
that track and timeframe pooled (programme v1.5 s3b). Settings of stage 1c: HistGradientBoostingRegressor(max_depth=3,
learning_rate=0.05, max_iter=300, min_samples_leaf=200, early_stopping=False, random_state=SEED). Features: the causal
ranks of stage 1 (all of ``mining.ALL_FEATURES``) plus the group as an integer-coded categorical input. Each cell keeps its
own A/B boundary (stage 1: ``cell_boundary``); the 64 bars before each boundary are dropped from training (stage-1c purge).
Judged once on part B: top 10% / 2% by thresholds from part-A predictions (pooled over the cells of the model)."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_search import harness as H
from research.p3_search import mining as M
from research.p3_search import stages as S1
from research.p3_search2 import conv as V
from sim.outcomes import STANDARD_EXITS, simulate_outcomes

SEED = 20261205
TOPQ = S1.TOPQ
PURGE = S1.ML_PURGE_BARS


def cache_cell(task: dict) -> dict:
    """Per instrument: features, D-035 T32 outcomes -> npz in ``rawdir``."""
    cell, rawdir = task["cell"], Path(task["rawdir"])
    units, errors, bnd, how, share = V.prep_cell(cell, task.get("limit", 0))
    if not units:
        return {"errors": errors, "metas": [], "cell": cell["tf"] + "|" + cell["track"] + "|" + cell["group"]}
    metas = []
    for u in units:
        os_ = simulate_outcomes(u.o, u.h, u.l, u.c, u.A, u.sp, STANDARD_EXITS["T32"], u.comm, None, u.t, u.symbol)
        X = H.build_X(u.frame, u.tf)
        d = {"t": u.t, "X": X, "r_long": os_.long.r, "bh_long": os_.long.bars_held,
             "r_short": os_.short.r, "bh_short": os_.short.bars_held}
        path = rawdir / ("%s_%s_%s_%s.npz" % (u.tf, cell["track"], cell["group"], u.symbol.replace("/", "_")))
        np.savez(path, **d)
        metas.append({"symbol": u.symbol, "path": str(path), "n": len(u.t), "t0": int(u.t[0]), "t1": int(u.t[-1])})
    info = {"tf": cell["tf"], "track": cell["track"], "group": cell["group"], "n_instruments": len(units),
            "boundary_epoch": bnd, "boundary_rule": how, "share_bars_before_fixed_date": share,
            "n_bars": int(sum(len(u.t) for u in units)), "t_first": int(min(u.t[0] for u in units)),
            "t_last": int(max(u.t[-1] for u in units)), "n_spread_only": int(sum(not u.known_comm for u in units))}
    return {"errors": errors, "metas": metas, "info": info}


def assemble(cells: list, side: str):
    """cells: [{'group', 'boundary_epoch', 'metas'}] of one track and timeframe. Returns X (with the group code as last
    column), y, week, instrument id, part (0 A, 1 B), group code per row and the list of group names."""
    rank_a = M.ALL_FEATURES.index("A")
    groups = sorted(c["group"] for c in cells)
    Xs, ys, wk, iid, part, gcode = [], [], [], [], [], []
    k = 0
    for c in cells:
        gc = groups.index(c["group"])
        bnd = int(c["boundary_epoch"])
        for m in c["metas"]:
            with np.load(m["path"]) as z:
                t, X = z["t"], z["X"]
                r, bh = z["r_" + side], z["bh_" + side].astype(np.float64)
            n = len(t)
            vA, vB = M.split_valid(t, r, bh, bnd)
            ib = int(np.searchsorted(t, bnd, side="left"))
            purge = np.arange(n) >= ib - PURGE
            has = np.isfinite(X[:, rank_a])
            use_a, use_b = vA & ~purge & has, vB & has
            sel = use_a | use_b
            Xs.append(X[sel])
            ys.append(r[sel])
            wk.append(M.week_index(np.append(t[1:], t[-1]))[sel])
            iid.append(np.full(int(sel.sum()), k, np.int32))
            part.append(np.where(use_b[sel], 1, 0).astype(np.int8))
            gcode.append(np.full(int(sel.sum()), gc, np.int32))
            k += 1
    X = np.concatenate(Xs)
    g = np.concatenate(gcode)
    X = np.column_stack((X, g.astype(np.float32)))
    return X, np.concatenate(ys), np.concatenate(wk), np.concatenate(iid), np.concatenate(part), g, groups, k


def sel_stats(mask, y, wk, iid, n_inst) -> dict:
    return S1._sel_stats(mask, y, wk, iid, n_inst)


def fit_and_judge(track: str, tf: str, cells: list, side: str, seed: int = SEED) -> list:
    from sklearn.ensemble import HistGradientBoostingRegressor
    t0 = time.time()
    X, y, wk, iid, part, g, groups, n_inst = assemble(cells, side)
    a, b = part == 0, part == 1
    # sklearn fails on a column with no finite value in the training rows; such a column carries no information and is
    # dropped (decision: only all-NaN columns, counted in the result rows)
    keepc = np.isfinite(X[a]).any(axis=0)
    keepc[-1] = True
    n_drop = int((~keepc).sum())
    X = X[:, keepc]
    ncat = X.shape[1] - 1
    model = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=200,
                                          early_stopping=False, random_state=seed, categorical_features=[ncat])
    model.fit(X[a], y[a])
    pa, pb = model.predict(X[a]), model.predict(X[b])
    yb, wb, ib, gb = y[b], wk[b], iid[b], g[b]
    ya, wa, ia, ga = y[a], wk[a], iid[a], g[a]
    corr_b = float(np.corrcoef(pb, yb)[0, 1]) if len(yb) > 2 and pb.std() > 0 else np.nan
    rows = []
    base_all = sel_stats(np.ones(len(yb), bool), yb, wb, ib, n_inst)
    for nm, q in TOPQ:
        thr = float(np.quantile(pa, q))
        sel_b, sel_a = pb >= thr, pa >= thr
        for gi in [-1] + list(range(len(groups))):
            mg_b = np.ones(len(yb), bool) if gi < 0 else gb == gi
            mg_a = np.ones(len(ya), bool) if gi < 0 else ga == gi
            s = sel_stats(sel_b & mg_b, yb, wb, ib, n_inst)
            base = sel_stats(mg_b, yb, wb, ib, n_inst)
            sa = sel_stats(sel_a & mg_a, ya, wa, ia, n_inst)
            rows.append({"track": track, "tf": tf, "side": side, "selection": nm, "quantile": q,
                         "group": "ALL" if gi < 0 else groups[gi], "threshold_from_A": thr,
                         "n_B_selected": s["n"], "share_of_group_B_selected": s["n"] / max(int(mg_b.sum()), 1),
                         "mean_r_B": s["mean_r"], "t_B": s["t"], "weeks_B": s["weeks"], "share_pos_B": s["share_pos"],
                         "base_n_B": base["n"], "base_mean_r_B": base["mean_r"], "base_t_B": base["t"],
                         "base_share_pos_B": base["share_pos"], "excess_r_B": s["mean_r"] - base["mean_r"],
                         "n_A_selected_insample": sa["n"], "mean_r_A_insample": sa["mean_r"],
                         "events_A_train": int(a.sum()), "events_B": int(b.sum()), "n_groups": len(groups), "n_features_dropped_allnan_in_A": n_drop,
                         "corr_pred_outcome_B": corr_b, "seed": seed, "wall_s": round(time.time() - t0, 1)})
    return rows
