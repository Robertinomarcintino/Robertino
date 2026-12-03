# -*- coding: utf-8 -*-
"""A2 What comes before (first cut): state of the market at bar s-1 for each runner start s.

DESCRIPTION, NOT A SIGNAL TEST. Runner labels are built from future bars; a feature that "separates"
them here has not been shown to be usable at the time. Per instrument: mean of the feature at s-1 versus
the mean over all bars (finite values only), standardised difference (mean_start - mean_all) / sd_all,
and the rank AUC of the feature for the label "a runner starts within the next 3 bars" (bar t is
positive if a start s lies in t+1..t+3). Group: instrument values pooled (means, weighted by number of
starts / bars; std. difference weighted by starts) and the MEDIAN AUC across instruments.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_atlas import common as C  # noqa: E402
from sim.features import atr_wilder, compute_features  # noqa: E402
from sim.runners import find_runners  # noqa: E402

FEATURES = ["A_pct120", "A_pct500", "bb_width_pct120", "er10", "er40", "adx14", "range_pos20", "range_pos55",
            "range_pos250", "ema_agree", "rv_ratio_20_120", "vol_ratio20", "since_hh55", "since_ll55",
            "htf4_er10", "htf4_adx14", "htf24_er10", "htf24_adx14", "how"]
DIRECTIONAL = ("range_pos20", "range_pos55", "range_pos250", "ema_agree")
HORIZON = 3
MIN_POS = 20


def worker(task):
    tf, tr, grp, row = task
    u = C.load_unit(row["file_name"], tf)
    A = atr_wilder(u)
    rl = find_runners(u, A, min_move_atr=6.0, max_setback_atr=2.0)
    tab = rl.table[~rl.table["censored"]]
    tab = tab[tab["start_idx"] >= 1]
    names = [f for f in FEATURES if not (f == "how" and tf == "D1")]
    fe = compute_features(u, names, step=C.STEP[tf])
    n = len(u)
    labs = {}
    for d, lab in (("all", 0), ("up", 1), ("down", -1)):
        s = tab["start_idx"].to_numpy() if d == "all" else tab.loc[tab["direction"] == lab, "start_idx"].to_numpy()
        pos = np.zeros(n, bool)
        for k in range(1, HORIZON + 1):
            idx = s - k
            pos[idx[idx >= 0]] = True
        labs[d] = (s, pos)
    rows = []
    for f in names:
        x = fe[f].to_numpy(np.float64)
        ok = np.isfinite(x)
        if ok.sum() < 200:
            continue
        mu, sd = float(x[ok].mean()), float(x[ok].std(ddof=1))
        rk = rankdata(x[ok])
        for d in (("all", "up", "down") if f in DIRECTIONAL else ("all",)):
            s, pos = labs[d]
            xs = x[s - 1]
            xs = xs[np.isfinite(xs)]
            npos = int(pos[ok].sum())
            a = C.auc_from_ranks(rk, pos[ok]) if npos >= MIN_POS else np.nan
            rows.append({"symbol": row["symbol"], "feature": f, "direction": d, "n_starts": len(xs),
                         "n_bars": int(ok.sum()), "n_pos_bars": npos,
                         "mean_start": float(xs.mean()) if len(xs) else np.nan, "mean_all": mu, "sd_all": sd,
                         "std_diff": (float(xs.mean()) - mu) / sd if len(xs) and sd > 0 else np.nan,
                         "auc": a})
    return {"meta": C.unit_meta(row, tf, tr, grp, u), "rows": rows}


def aggregate(res) -> tuple:
    inst, grp = [], []
    keyed = {}
    for o in res:
        m = o["meta"]
        for r in o["rows"]:
            inst.append({"tf": m["tf"], "track": m["track"], "group": m["group"], **r})
    df = pd.DataFrame(inst)
    for (tf, tr, g, f, d), x in df.groupby(["tf", "track", "group", "feature", "direction"], sort=True):
        w = x["n_starts"].to_numpy(float)
        nb = x["n_bars"].to_numpy(float)
        a = x["auc"].to_numpy(float)
        am = a[np.isfinite(a)]
        med = float(np.median(am)) if len(am) else np.nan
        ad, sg = C.auc_directional(med)
        sd_ = x["std_diff"].to_numpy(float)
        ok = np.isfinite(sd_) & (w > 0)
        grp.append({"tf": tf, "track": tr, "group": g, "feature": f, "direction": d, "n_instruments": len(x),
                    "n_starts": int(w.sum()),
                    "mean_start": float((x["mean_start"] * w).sum() / w.sum()) if w.sum() else np.nan,
                    "mean_all": float((x["mean_all"] * nb).sum() / nb.sum()),
                    "std_diff": float((sd_[ok] * w[ok]).sum() / w[ok].sum()) if ok.any() else np.nan,
                    "auc_median": med, "auc_dir": ad, "auc_sign": sg,
                    "auc_q25": float(np.quantile(am, .25)) if len(am) else np.nan,
                    "auc_q75": float(np.quantile(am, .75)) if len(am) else np.nan,
                    "n_instr_auc": len(am),
                    "share_instr_same_side": float(((am > 0.5) == (med > 0.5)).mean()) if len(am) else np.nan})
    return df, pd.DataFrame(grp)


def run(ctx: C.Ctx, tasks=None):
    tasks = tasks or C.all_tasks()
    tasks = sorted(tasks, key=lambda x: {"H1": 0, "H4": 1, "D1": 2}[x[0]])
    res = C.collect(C.pool_map(worker, tasks), tasks, ctx)
    ctx.set_range(*C.range_of(res))
    inst, grp = aggregate(res)
    ctx.table(grp, "a2_group.csv")
    ctx.table(inst, "a2_instrument.csv")
    C.write_errors(ctx)
    return ctx.finish()


def main():
    ctx = C.Ctx("A2", "research/p3_atlas/a2_before.py")
    print(run(ctx))


if __name__ == "__main__":
    main()
