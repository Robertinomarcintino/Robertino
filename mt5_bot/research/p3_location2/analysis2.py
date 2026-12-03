# -*- coding: utf-8 -*-
"""Tables of location map 2 (programme s3v), part A only. Same statistics and selection rule as p3_location.analysis (s3q), single classes only, with the
timeframe requirement read as "2 of the timeframes on which the feature exists" (both when it exists on two, impossible for H1-only features, which are
reported separately as single-timeframe results; decision V-4)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_location import analysis as A1
from research.p3_location2 import features2 as F2
from research.p3_location2 import lib2 as L2
from research.p3_search import mining as M

TFS = A1.TFS
MIN_CELL_TRADES, SEL_MIN_TRADES, SEL_T, SEL_CELL_SHARE, SEL_TOP = A1.MIN_CELL_TRADES, A1.SEL_MIN_TRADES, A1.SEL_T, A1.SEL_CELL_SHARE, A1.SEL_TOP
FLAG_A = {"H1": 0.1, "H4": 0.2, "D1": 0.3}      # H1 and D1 from the brief; the H4 value is mine (between them), labelled in the tables


def need_tfs(feat: str) -> int:
    """Timeframes in which a class must pass: 2 of those where the feature exists (both when two); 2 for a single-timeframe feature = never met."""
    return 2


def label(feat: str, code: int) -> str:
    return F2.CLASS_NAMES[feat][int(code)]


def load_trades(raw_dirs: dict, pas: str, boundaries: dict) -> pd.DataFrame:
    frames = []
    for (tf, track, group), (d, names) in raw_dirs.items():
        for nm in names:
            with np.load(d / ("%s.trades_%s.npz" % (nm, pas))) as z:
                x = {k: z[k] for k in L2.TRADE_COLS}
            if len(x["r"]):
                L2.assert_part_a(x["t_entry"], boundaries[(tf, track, group)], "trades of %s" % nm)
                df = pd.DataFrame(x)
                df["tf"], df["cell"], df["inst"] = tf, "%s:%s" % (track, group), nm
                frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=L2.TRADE_COLS + ["tf", "cell", "inst"])


def class_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for bi, base in enumerate(L2.BASES):
        db = df[df["base"] == bi]
        for tf in TFS:
            d = db[db["tf"] == tf]
            r_all, t_all = d["r"].to_numpy(), d["t_entry"].to_numpy()
            for f in F2.FEATS:
                if tf not in F2.FEAT_TFS[f]:
                    continue
                code = d["c_" + f].to_numpy(np.int64)
                for cd in range(len(F2.CLASS_NAMES[f])):
                    m = code == cd
                    if not m.any():
                        continue
                    r = r_all[m]
                    t, w, mean = M.weekly_t_events(M.week_index(t_all[m]), r)
                    rows.append({"base": base, "tf": tf, "set": f, "class": label(f, cd), "n": int(m.sum()), "win_rate": float((r > 0).mean()),
                                 "mean_r": mean, "t_weekly": t, "n_weeks": w})
    return pd.DataFrame(rows)


def cell_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for bi, base in enumerate(L2.BASES):
        db = df[df["base"] == bi]
        for f in F2.FEATS:
            d = db.assign(_c=db["c_" + f].to_numpy(np.int64))
            d = d[(d["_c"] >= 0) & d["tf"].isin(F2.FEAT_TFS[f])]
            if not len(d):
                continue
            g = d.groupby(["tf", "cell", "_c"])["r"].agg(["size", "mean"]).reset_index()
            for r in g.itertuples(index=False):
                rows.append({"base": base, "tf": r.tf, "cell": r.cell, "set": f, "class": label(f, r._2), "n": int(r.size), "mean_r": float(r.mean)})
    return pd.DataFrame(rows)


merge_net_zero = A1.merge_net_zero
positive_cell_share = A1.positive_cell_share


def selection(zero: pd.DataFrame, zero_cells: pd.DataFrame) -> tuple:
    """s3q rule, mechanically, on zero-cost part-A numbers. A class of a base qualifies if in >= 2 of the timeframes where its feature exists (both if it exists on
    two) the mean R > 0 with weekly t >= 2 and n >= 300, and in >= 60% of its cells with >= 50 trades (all timeframes) the mean R is positive. H1-only features
    cannot qualify (decision V-4). Ranking within a base: mean weekly t over the passing timeframes; top 5 kept."""
    ok = zero[(zero["mean_r"] > 0) & (zero["t_weekly"] >= SEL_T) & (zero["n"] >= SEL_MIN_TRADES)]
    tfp = ok.groupby(["base", "set", "class"]).agg(n_tfs=("tf", "nunique"), tfs=("tf", lambda x: "/".join(sorted(x))), mean_t=("t_weekly", "mean"),
                                                   min_n=("n", "min")).reset_index()
    tfp["need"] = [min(2, len(F2.FEAT_TFS[s])) if len(F2.FEAT_TFS[s]) > 1 else 99 for s in tfp["set"]]
    tfp = tfp[tfp["n_tfs"] >= tfp["need"]]
    share = positive_cell_share(zero_cells).groupby(["base", "set", "class"]).agg(cells_ge50=("cells_ge50", "sum"), cells_positive=("cells_positive", "sum")).reset_index()
    share["share_cells_positive"] = share["cells_positive"] / share["cells_ge50"]
    q = tfp.merge(share, on=["base", "set", "class"], how="left")
    q = q[q["share_cells_positive"] >= SEL_CELL_SHARE]
    rows = []
    for base, d in q.groupby("base", sort=False):
        for r in d.sort_values("mean_t", ascending=False).head(SEL_TOP).itertuples(index=False):
            figs = zero[(zero["base"] == base) & (zero["set"] == r.set) & (zero["class"] == r._2)].set_index("tf")
            rows.append({"base": base, "set": r.set, "class": r._2, "timeframes_passing": r.tfs, "mean_t_passing": r.mean_t, "cells_ge50": int(r.cells_ge50),
                         "cells_positive": int(r.cells_positive), "share_cells_positive": r.share_cells_positive,
                         **{"%s_%s" % (k, tf): (figs.loc[tf, k] if tf in figs.index else np.nan) for tf in TFS for k in ("n", "mean_r", "t_weekly")}})
    cols = ["base", "set", "class", "timeframes_passing", "mean_t_passing", "cells_ge50", "cells_positive", "share_cells_positive"] + \
           ["%s_%s" % (k, tf) for tf in TFS for k in ("n", "mean_r", "t_weekly")]
    n_cls = sum(len(F2.CLASS_NAMES[f]) for f in F2.FEATS)
    n_cls_tf = sum(len(F2.CLASS_NAMES[f]) * len(F2.FEAT_TFS[f]) for f in F2.FEATS)
    looked = zero[zero["n"] >= SEL_MIN_TRADES]                       # one-timeframe results with >= 300 trades
    p_chance = 0.0228                                               # one-sided P(t >= 2) under the null, normal approximation
    summ = pd.DataFrame([{"bases": len(L2.BASES), "single_classes_per_base": n_cls, "classes_looked_at": n_cls * len(L2.BASES),
                          "base_class_timeframe_cells_possible": n_cls_tf * len(L2.BASES), "with_trades": int(len(zero)),
                          "with_n_ge_300": int(len(looked)), "with_n_ge_300_mean_pos_t_ge_2": int(((looked["mean_r"] > 0) & (looked["t_weekly"] >= SEL_T)).sum()),
                          "expected_by_chance_t_ge_2_one_sided": float(len(looked) * p_chance), "qualifying_rows": len(rows)}])
    return pd.DataFrame(rows, columns=cols), summ


def control_table(sums: dict) -> pd.DataFrame:
    """sums: {tf: {'long': (n, s, q), 'short': ...}} arrays [feature, code]. Mean move over the next 32 bars in A by class; ``diff`` = class mean minus the
    mean over all available bars of the same feature (the baseline drift of that bar population), flag if |diff| > FLAG_A of the timeframe."""
    rows = []
    for tf, d in sums.items():
        for si, f in enumerate(F2.FEATS):
            if tf not in F2.FEAT_TFS[f]:
                continue
            base = {}
            for side in ("long", "short"):
                n, s, _ = (a[si] for a in d[side])
                base[side] = s.sum() / n.sum() if n.sum() else np.nan
            for cd in range(len(F2.CLASS_NAMES[f])):
                row = {"tf": tf, "set": f, "class": label(f, cd)}
                for side in ("long", "short"):
                    n, s, q = (a[si, cd] for a in d[side])
                    mean = s / n if n else np.nan
                    sd = np.sqrt(max(q / n - mean * mean, 0)) if n else np.nan
                    row.update({"bars_%s" % side: int(n), "mean_move_A_%s" % side: mean, "baseline_%s" % side: base[side], "diff_%s" % side: mean - base[side],
                                "t_bar_%s" % side: mean / (sd / np.sqrt(n)) if n and sd > 0 else np.nan,
                                "flag_%s" % side: bool(n and abs(mean - base[side]) > FLAG_A[tf])})
                rows.append(row)
    return pd.DataFrame(rows)
