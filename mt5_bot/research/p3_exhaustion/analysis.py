# -*- coding: utf-8 -*-
"""Split tables of the S15 run, built from the per-definition table plus the win/loss tallies. Pooled values are TRADE-WEIGHTED over the
definitions x cells in scope; overlapping exits and filters on the same signals are pooled, so the pooled rows are descriptive and never
used to choose anything. Survivors are judged only by the per-definition rule."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_exhaustion import lib

PARTS = ("A", "B")


def _wmean(x, w):
    x, w = np.asarray(x, float), np.asarray(w, float)
    m = np.isfinite(x) & np.isfinite(w) & (w > 0)
    return float((x[m] * w[m]).sum() / w[m].sum()) if m.any() else np.nan


def pool(d: pd.DataFrame) -> dict:
    out = {"n_definitions": int(len(d))}
    for p in PARTS:
        n = d["n_%s" % p].fillna(0)
        npos, nneg = d["n_pos_%s" % p].fillna(0).sum(), d["n_neg_%s" % p].fillna(0).sum()
        out["trades_%s" % p] = int(n.sum())
        out["win_rate_%s" % p] = float(npos / n.sum()) if n.sum() else np.nan
        out["avg_win_R_%s" % p] = float(d["sum_pos_%s" % p].fillna(0).sum() / npos) if npos else np.nan
        out["avg_loss_R_%s" % p] = float(d["sum_neg_%s" % p].fillna(0).sum() / nneg) if nneg else np.nan
        out["mean_r_net_%s" % p] = _wmean(d["mean_r_%s" % p], n)
        out["mean_r_zero_cost_%s" % p] = _wmean(d["mean_r_%s_zero" % p], d["n_%s_zero" % p].fillna(0))
    out["partA_passers"] = int(d["pass_A"].sum())
    out["survivors"] = int(d["survivor"].sum())
    return out


def split(wide: pd.DataFrame, col: str) -> pd.DataFrame:
    """Rows per timeframe scope (ALL / H1 / H4 / D1 / M15) x value of ``col``."""
    rows = []
    for tf in ["ALL"] + sorted(wide["tf"].unique()):
        wt = wide if tf == "ALL" else wide[wide["tf"] == tf]
        for v, d in wt.groupby(col, sort=True):
            rows.append({"split": col, "tf": tf, "value": v, **pool(d)})
    return pd.DataFrame(rows)


def all_splits(wide: pd.DataFrame) -> dict:
    return {"entry": split(wide, "entry"), "stretch": split(wide, "stretch"), "volume": split(wide, "vol"),
            "trend": split(wide, "trend"), "exit": split(wide, "exit"), "timeframe": split(wide.assign(all="all"), "all")}


def entry_by_cell(wide: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (tf, cell, n), d in wide.groupby(["tf", "cell", "entry"], sort=True):
        rows.append({"tf": tf, "cell": cell, "entry": n, **pool(d)})
    return pd.DataFrame(rows)


def descriptive(desc: pd.DataFrame) -> pd.DataFrame:
    """X candles vs comparison bars: counts and shares by cell and part, plus pooled by timeframe and overall."""
    d = desc.copy()
    pooled = []
    for tf in ["ALL"] + sorted(d["tf"].unique()):
        s = d if tf == "ALL" else d[d["tf"] == tf]
        g = s.groupby(["part", "candles"], sort=True)[["n", "hold3", "hold32", "mean_before_break", "n2"]].sum().reset_index()
        g.insert(0, "cell", "ALL")
        g.insert(0, "tf", tf)
        pooled.append(g)
    out = pd.concat([d[["tf", "cell", "part", "candles", "n", "hold3", "hold32", "mean_before_break", "n2"]]] + pooled, ignore_index=True)
    for k in ("hold3", "hold32", "mean_before_break", "n2"):
        out["share_" + k] = np.where(out["n"] > 0, out[k] / out["n"].where(out["n"] > 0, 1), np.nan)
    return out


def survivor_breakdown(survivors: pd.DataFrame, cells: list, raw, CellRaw, def_arrays) -> tuple:
    """Per-year and per-instrument sums of R of the survivors (net). cells: [(c, names)]."""
    yr, ins = [], []
    by_cell = {(c["tf"], "%s:%s" % (c["track"], c["group"])): names for c, names in cells}
    dl = lib.definitions()
    for r in survivors.itertuples(index=False):
        names = by_cell[(r.tf, r.cell)]
        cr = CellRaw(raw, r.tf, r.cell.split(":")[0], r.cell.split(":")[1], names)
        a = def_arrays(cr.trades_all(), dl.index((r.stretch, r.vol, r.entry, r.trend, r.exit)))
        y = pd.to_datetime(a["t_entry"], unit="s").year
        g = pd.DataFrame({"year": y, "r": a["r"]}).groupby("year")["r"].agg(["count", "sum", "mean"]).reset_index()
        for x in g.itertuples(index=False):
            yr.append({"variant_id": r.variant_id, "year": int(x.year), "trades": int(x.count), "sum_r": float(x.sum), "mean_r": float(x.mean)})
        g = pd.DataFrame({"inst": a["inst"], "r": a["r"]}).groupby("inst")["r"].agg(["count", "sum", "mean"]).reset_index()
        for x in g.itertuples(index=False):
            ins.append({"variant_id": r.variant_id, "instrument": names[int(x.inst)].split("_", 1)[1], "trades": int(x.count),
                        "sum_r": float(x.sum), "mean_r": float(x.mean)})
    return pd.DataFrame(yr), pd.DataFrame(ins)
