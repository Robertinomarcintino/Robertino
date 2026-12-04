# -*- coding: utf-8 -*-
"""Part-1 tables of s3ae (descriptive, part A only)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_sloped import sloped as SL

LEVELS = (["tf", "group", "class"], ["tf", "class"], ["class"])


def _each(df, fn, years=None):
    out = []
    for keys in LEVELS:
        for k, g in df.groupby(keys, sort=True):
            k = k if isinstance(k, tuple) else (k,)
            row = dict(zip(keys, k))
            for c in ("tf", "group"):
                row.setdefault(c, "ALL")
            row.update(fn(g, row))
            out.append(row)
    return pd.DataFrame(out)


def counts_endings(structs: pd.DataFrame, inst: pd.DataFrame) -> pd.DataFrame:
    def years_of(row):
        m = np.ones(len(inst), bool)
        if row["tf"] != "ALL":
            m &= inst["tf"].to_numpy() == row["tf"]
        if row["group"] != "ALL":
            m &= inst["group"].to_numpy() == row["group"]
        return float(inst["years"][m].sum()), int(m.sum())

    def fn(g, row):
        y, ni = years_of(row)
        n = len(g)
        d = {"n_structures": n, "n_instruments": ni, "instrument_years": y, "structures_per_instrument_year": n / y if y > 0 else np.nan,
             "median_S_bars": float(g["S"].median()), "median_W1_A": float(g["W1_A"].median())}
        for nm in SL.END_NAMES.values():
            d["share_" + nm] = float((g["end_reason"] == nm).mean())
        d["mean_touches_lower"] = float(g["n_touch_lower"].mean())
        d["mean_touches_upper"] = float(g["n_touch_upper"].mean())
        return d
    return _each(structs, fn)


def measured_move(structs: pd.DataFrame) -> pd.DataFrame:
    br = structs[structs["end_reason"].isin(["break_up", "break_down"])]

    def fn(g, row):
        res = g[g["mm"] != "unresolved"]
        n = len(res)
        d = {"n_breaks": len(g), "n_resolved": n, "n_unresolved": int(len(g) - n)}
        for nm in ("reached", "back_inside", "time"):
            d["share_" + nm] = float((res["mm"] == nm).mean()) if n else np.nan
        d["mean_move_A"] = float(res["mm_A"].mean()) if n else np.nan
        c = res.dropna(subset=["ctrl_lit"])
        d["n_with_control"] = int(len(c))
        d["control_share_reached"] = float(c["ctrl_lit"].mean()) if len(c) else np.nan
        d["control_share_reached_alt_close_back_0A"] = float(c["ctrl_alt"].mean()) if len(c) else np.nan
        d["median_n_control_events"] = float(c["n_ctrl"].median()) if len(c) else np.nan
        d["diff_vs_control"] = d["share_reached"] - d["control_share_reached"] if len(c) else np.nan
        d["diff_vs_control_alt"] = d["share_reached"] - d["control_share_reached_alt_close_back_0A"] if len(c) else np.nan
        # share reached restricted to the structures that have a control (same set)
        d["share_reached_same_set"] = float((c["mm"] == "reached").mean()) if len(c) else np.nan
        return d
    return _each(br, fn)


def break_direction(structs: pd.DataFrame) -> pd.DataFrame:
    br = structs[structs["end_reason"].isin(["break_up", "break_down"])]

    def fn(g, row):
        up = int((g["end_reason"] == "break_up").sum())
        dn = len(g) - up
        fol = SL.FOLKLORE.get(row["class"], "")
        d = {"n_breaks": len(g), "n_up": up, "n_down": dn, "share_up": up / len(g) if len(g) else np.nan, "folklore": fol}
        if fol:
            d["share_in_folklore_direction"] = (up if fol == "up" else dn) / len(g) if len(g) else np.nan
        else:
            d["share_in_folklore_direction"] = np.nan
        return d
    return _each(br, fn)


def touches(tdf: pd.DataFrame) -> pd.DataFrame:
    def fn(g, row):
        r = g[g["resolved"]]
        n = len(r)
        return {"n_touches": len(g), "n_resolved": n, "share_reach_middle": float(r["reach_mid"].mean()) if n else np.nan, "share_reach_opposite": float(r["reach_opp"].mean()) if n else np.nan,
                "share_failed_first": float(r["failed"].mean()) if n else np.nan,
                "share_lower_touch": float((g["side"] > 0).mean())}
    return _each(tdf, fn)


def year_counts(structs: pd.DataFrame) -> pd.DataFrame:
    return structs.groupby(["tf", "class", "year"]).size().rename("n_structures").reset_index()
