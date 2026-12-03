# -*- coding: utf-8 -*-
"""Tables of the context run that are built from the per-definition table (net and zero-cost columns): by grade, by single condition,
grade frequency, survivor breakdowns. Pooled values are TRADE-WEIGHTED over the cells (and exits) in the scope; they are descriptive
(overlapping exits on the same signals are pooled when the exit scope is ALL) and never used to choose anything."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_context import lib

PARTS = ("A", "B")


def _wmean(x, w):
    x, w = np.asarray(x, float), np.asarray(w, float)
    m = np.isfinite(x) & np.isfinite(w) & (w > 0)
    return float((x[m] * w[m]).sum() / w[m].sum()) if m.any() else np.nan


def pool(d: pd.DataFrame) -> dict:
    out = {"n_definitions": int(len(d))}
    for p in PARTS:
        n = d["n_%s" % p].fillna(0)
        out["n_%s" % p] = int(n.sum())
        out["win_%s" % p] = _wmean(d["win_rate_%s" % p], n)
        out["mean_r_%s" % p] = _wmean(d["mean_r_%s" % p], n)
        out["mean_r_%s_zero_cost" % p] = _wmean(d["mean_r_%s_zero" % p], d["n_%s_zero" % p].fillna(0))
    return out


def scoped(wide: pd.DataFrame, subs, by_base=True) -> pd.DataFrame:
    """Rows for every base x scope (tf ALL / H1 / H4 / D1 / M15) x exit (ALL / E1 / E2 / E3) x subset in ``subs``."""
    rows = []
    for b in lib.BASES:
        wb = wide[wide["setup"] == b]
        for tf in ["ALL"] + sorted(wide["tf"].unique()):
            wt = wb if tf == "ALL" else wb[wb["tf"] == tf]
            for ex in ["ALL"] + list(lib.EXITS):
                we = wt if ex == "ALL" else wt[wt["exit"] == ex]
                for s in subs:
                    d = we[we["filter"] == s]
                    if len(d):
                        rows.append({"base": b, "tf": tf, "exit": ex, "subset": s, **pool(d)})
    return pd.DataFrame(rows)


def by_grade(wide):
    return scoped(wide, list(lib.GRADES) + ["ALL"])


def by_condition(wide):
    return scoped(wide, ["ALL"] + ["%s%s" % (k, x) for k in lib.X.KS for x in "TF"])


def grade_frequency(funnel: pd.DataFrame) -> pd.DataFrame:
    """Signals per base, timeframe and subset (counted once: exit E1 rows; the signals do not depend on the exit)."""
    f = funnel[funnel["exit"] == "E1"]
    rows = []
    for b in lib.BASES:
        for tf in ["ALL"] + sorted(f["tf"].unique()):
            d = f[(f["setup"] == b) & ((f["tf"] == tf) | (tf == "ALL"))]
            tot = int(d[d["filter"] == "ALL"]["signals_after_filter"].sum())
            row = {"base": b, "tf": tf, "signals": tot}
            for s in lib.GRADES:
                n = int(d[d["filter"] == s]["signals_after_filter"].sum())
                row["n_" + s] = n
                row["share_" + s] = n / tot if tot else np.nan
            for k in lib.X.KS:
                n = int(d[d["filter"] == k + "T"]["signals_after_filter"].sum())
                row["share_%s_true" % k] = n / tot if tot else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def survivor_breakdown(survivors: pd.DataFrame, cells: list, raw, CellRaw, def_arrays) -> tuple:
    """Per-year and per-instrument sums of R of the survivors (net). cells: [(c, names, defs)]."""
    yr, ins = [], []
    by_cell = {(c["tf"], "%s:%s" % (c["track"], c["group"])): (names, defs_) for c, names, defs_ in cells}
    for r in survivors.itertuples(index=False):
        names, defs_ = by_cell[(r.tf, r.cell)]
        cr = CellRaw(raw, r.tf, r.cell.split(":")[0], r.cell.split(":")[1], names)
        allt = cr.trades_all()
        k = defs_.index((r.setup, r.filter, r.exit))
        a = def_arrays(allt, k)
        y = pd.to_datetime(a["t_entry"], unit="s").year
        g = pd.DataFrame({"year": y, "r": a["r"]}).groupby("year")["r"].agg(["count", "sum", "mean"]).reset_index()
        for x in g.itertuples(index=False):
            yr.append({"variant_id": r.variant_id, "year": int(x.year), "trades": int(x.count), "sum_r": float(x.sum), "mean_r": float(x.mean)})
        g = pd.DataFrame({"inst": a["inst"], "r": a["r"]}).groupby("inst")["r"].agg(["count", "sum", "mean"]).reset_index()
        for x in g.itertuples(index=False):
            ins.append({"variant_id": r.variant_id, "instrument": names[int(x.inst)].split("_", 1)[1], "trades": int(x.count),
                        "sum_r": float(x.sum), "mean_r": float(x.mean)})
    return pd.DataFrame(yr), pd.DataFrame(ins)
