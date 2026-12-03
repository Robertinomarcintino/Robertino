# -*- coding: utf-8 -*-
"""Tables of the location-map run (programme v1.22 s3q), part A only. Statistics follow stage 3: weekly-sum t of the R of the entry weeks (>= 10 weeks),
share of cells = share of the cells with >= 50 trades in the class whose mean R is positive. The selection rule of s3q is applied mechanically in
``selection``; nothing here chooses anything else."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_location import features as F
from research.p3_location import lib as L
from research.p3_search import mining as M

MIN_CELL_TRADES = 50
SEL_MIN_TRADES = 300
SEL_T = 2.0
SEL_CELL_SHARE = 0.60
SEL_MIN_TFS = 2
SEL_TOP = 5
TFS = ("H1", "H4", "D1")


def label(setname: tuple, code: int) -> str:
    if len(setname) == 1:
        return F.CLASS_NAMES[setname[0]][code]
    a, b = divmod(int(code), 3)
    return "%s&%s" % (F.CLASS_NAMES[setname[0]][a], F.CLASS_NAMES[setname[1]][b])


def set_name(setname: tuple) -> str:
    return "x".join(setname)


def codes_of(df: pd.DataFrame, setname: tuple) -> np.ndarray:
    if len(setname) == 1:
        return df["c_" + setname[0]].to_numpy(np.int64)
    return F.pair_code(df["c_" + setname[0]].to_numpy(), df["c_" + setname[1]].to_numpy(), 3)


def load_trades(raw_dirs: dict, pas: str, boundaries: dict) -> pd.DataFrame:
    """raw_dirs: {(tf, track, group): (dir, [instrument names])}. Every trade is checked against its cell's boundary (the part-B guard)."""
    frames = []
    for (tf, track, group), (d, names) in raw_dirs.items():
        for nm in names:
            with np.load(d / ("%s.trades_%s.npz" % (nm, pas))) as z:
                x = {k: z[k] for k in L.TRADE_COLS}
            if len(x["r"]):
                L.assert_part_a(x["t_entry"], boundaries[(tf, track, group)], "trades of %s" % nm)
                df = pd.DataFrame(x)
                df["tf"], df["cell"] = tf, "%s:%s" % (track, group)
                df["inst"] = nm
                frames.append(df)
    if not frames:
        return pd.DataFrame(columns=L.TRADE_COLS + ["tf", "cell", "inst"])
    return pd.concat(frames, ignore_index=True)


def class_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Per base x timeframe x feature set x class (pooled over the cells): n, win rate, mean R, t of weekly sums."""
    rows = []
    for bi, base in enumerate(L.BASES):
        db = df[df["base"] == bi]
        for tf in TFS:
            d = db[db["tf"] == tf]
            for st in L.SETS:
                code = codes_of(d, st)
                for cd in np.unique(code[code >= 0]):
                    m = code == cd
                    r = d["r"].to_numpy()[m]
                    t, w, mean = M.weekly_t_events(M.week_index(d["t_entry"].to_numpy()[m]), r)
                    rows.append({"base": base, "tf": tf, "set": set_name(st), "class": label(st, cd), "n": int(m.sum()), "win_rate": float((r > 0).mean()),
                                 "mean_r": mean, "t_weekly": t, "n_weeks": w})
    return pd.DataFrame(rows)


def cell_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for bi, base in enumerate(L.BASES):
        db = df[df["base"] == bi]
        for st in L.SETS:
            code = codes_of(db, st)
            d = db.assign(_c=code)
            d = d[d["_c"] >= 0]
            if not len(d):
                continue
            g = d.groupby(["tf", "cell", "_c"])["r"].agg(["size", "mean"]).reset_index()
            for r in g.itertuples(index=False):
                rows.append({"base": base, "tf": r.tf, "cell": r.cell, "set": set_name(st), "class": label(st, r._2), "n": int(r.size), "mean_r": float(r.mean)})
    return pd.DataFrame(rows)


def merge_net_zero(zero: pd.DataFrame, net: pd.DataFrame) -> pd.DataFrame:
    key = ["base", "tf", "set", "class"]
    z = zero.rename(columns={"n": "n_zero", "win_rate": "win_zero", "mean_r": "mean_r_zero", "t_weekly": "t_weekly_zero", "n_weeks": "n_weeks_zero"})
    n = net.rename(columns={"n": "n_net", "win_rate": "win_net", "mean_r": "mean_r_net", "t_weekly": "t_weekly_net", "n_weeks": "n_weeks_net"})
    return z.merge(n, on=key, how="outer")


def positive_cell_share(cells: pd.DataFrame) -> pd.DataFrame:
    c = cells[cells["n"] >= MIN_CELL_TRADES]
    g = c.groupby(["base", "tf", "set", "class"]).agg(cells_ge50=("mean_r", "size"), cells_positive=("mean_r", lambda x: int((x > 0).sum()))).reset_index()
    g["share_cells_positive"] = g["cells_positive"] / g["cells_ge50"]
    return g


def selection(zero: pd.DataFrame, zero_cells: pd.DataFrame) -> tuple:
    """The s3q rule, mechanically, on the zero-cost part-A numbers. A class (or pair) of a base qualifies if in >= 2 of the 3 timeframes its mean R > 0 with
    weekly t >= 2 and n >= 300, and in >= 60% of ALL its cells (all timeframes) with >= 50 trades the mean R is positive. Ranking among the qualifiers of a
    base: mean of the weekly t over the timeframes where it passes (decision M-8); the top 5 are kept. Returns (qualifying table, summary of what was looked at)."""
    ok = zero[(zero["mean_r"] > 0) & (zero["t_weekly"] >= SEL_T) & (zero["n"] >= SEL_MIN_TRADES)]
    tfp = ok.groupby(["base", "set", "class"]).agg(n_tfs=("tf", "nunique"), tfs=("tf", lambda x: "/".join(sorted(x))), mean_t=("t_weekly", "mean"),
                                                   min_n=("n", "min")).reset_index()
    tfp = tfp[tfp["n_tfs"] >= SEL_MIN_TFS]
    share = positive_cell_share(zero_cells).groupby(["base", "set", "class"]).agg(cells_ge50=("cells_ge50", "sum"), cells_positive=("cells_positive", "sum")).reset_index()
    share["share_cells_positive"] = share["cells_positive"] / share["cells_ge50"]
    q = tfp.merge(share, on=["base", "set", "class"], how="left")
    q = q[q["share_cells_positive"] >= SEL_CELL_SHARE]
    rows = []
    for base, d in q.groupby("base", sort=False):
        d = d.sort_values("mean_t", ascending=False).head(SEL_TOP)
        for r in d.itertuples(index=False):
            figs = zero[(zero["base"] == base) & (zero["set"] == r.set) & (zero["class"] == r._2)].set_index("tf")
            rows.append({"base": base, "set": r.set, "class": r._2, "timeframes_passing": r.tfs, "mean_t_passing": r.mean_t, "cells_ge50": int(r.cells_ge50),
                         "cells_positive": int(r.cells_positive), "share_cells_positive": r.share_cells_positive,
                         **{"%s_%s" % (k, tf): (figs.loc[tf, k] if tf in figs.index else np.nan) for tf in TFS for k in ("n", "mean_r", "t_weekly")}})
    n_single = sum(len(F.CLASS_NAMES[f]) for f in F.FEATURES)
    n_pair = sum(len(F.CLASS_NAMES[a]) * len(F.CLASS_NAMES[b]) for a, b in F.PAIRS)
    summ = pd.DataFrame([{"bases": len(L.BASES), "single_classes_per_base": n_single, "pairs_per_base": n_pair,
                          "classes_and_pairs_per_base": n_single + n_pair, "classes_and_pairs_looked_at": (n_single + n_pair) * len(L.BASES),
                          "base_class_combinations_with_trades": int(len(zero.groupby(["base", "set", "class"]))),
                          "qualifying_rows": len(rows)}])
    cols = ["base", "set", "class", "timeframes_passing", "mean_t_passing", "cells_ge50", "cells_positive", "share_cells_positive"] + \
           ["%s_%s" % (k, tf) for tf in TFS for k in ("n", "mean_r", "t_weekly")]
    return pd.DataFrame(rows, columns=cols), summ


def control_table(sums: dict) -> pd.DataFrame:
    """sums: {tf: {'long': (n, s, q), 'short': (n, s, q)}} accumulated arrays [set, code]. Mean move over the next 32 bars in A, class by class, for the
    long reading and the short reading (signed so that favourable = positive), with a bar-level standard error (overlapping windows: the t is optimistic)."""
    rows = []
    for tf, d in sums.items():
        for si, st in enumerate(L.SETS):
            ncode = len(F.CLASS_NAMES[st[0]]) if len(st) == 1 else 9
            for cd in range(ncode if len(st) == 1 else 15):
                if len(st) == 2 and (cd % 3 >= len(F.CLASS_NAMES[st[1]]) or cd // 3 >= len(F.CLASS_NAMES[st[0]])):
                    continue
                row = {"tf": tf, "set": set_name(st), "class": label(st, cd)}
                for side in ("long", "short"):
                    n, s, q = (a[si, cd] for a in d[side])
                    mean = s / n if n else np.nan
                    sd = np.sqrt(max(q / n - mean * mean, 0)) if n else np.nan
                    row.update({"bars_%s" % side: int(n), "mean_move_A_%s" % side: mean, "t_bar_%s" % side: mean / (sd / np.sqrt(n)) if n and sd > 0 else np.nan})
                rows.append(row)
    return pd.DataFrame(rows)


def load_events(raw_dirs: dict, boundaries: dict) -> pd.DataFrame:
    frames = []
    for (tf, track, group), (d, names) in raw_dirs.items():
        for nm in names:
            with np.load(d / (nm + ".events.npz")) as z:
                x = {k: z[k] for k in z.files}
            if len(x["t"]):
                L.assert_part_a(x["t"], boundaries[(tf, track, group)], "events of %s" % nm)
                df = pd.DataFrame(x)
                df["tf"] = tf
                frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def event_rates(ev: pd.DataFrame) -> pd.DataFrame:
    """S15 descriptive rates by class (the s3p descriptive part, part A): extreme holds 3 bars, holds 32 bars, mean reached before the extreme breaks."""
    rows = []
    if not len(ev):
        return pd.DataFrame(rows)
    for grp, gname in ((True, "X"), (False, "comparison")):
        e = ev[ev["group"] == grp]
        for tf in list(TFS) + ["ALL"]:
            d = e if tf == "ALL" else e[e["tf"] == tf]
            for st in L.SETS:
                code = codes_of(d, st)
                for cd in np.unique(code[code >= 0]):
                    m = code == cd
                    rows.append({"candles": gname, "tf": tf, "set": set_name(st), "class": label(st, cd), "events": int(m.sum()),
                                 "holds_3": float(d["hold3"].to_numpy()[m].mean()), "holds_32": float(d["hold32"].to_numpy()[m].mean()),
                                 "mean_first": float(d["mean_first"].to_numpy()[m].mean())})
    return pd.DataFrame(rows)
