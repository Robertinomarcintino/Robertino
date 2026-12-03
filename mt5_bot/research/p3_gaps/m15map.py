# -*- coding: utf-8 -*-
"""Part 1 of s3x, the M15 gap map (descriptive, PART A ONLY, not counted). Each instrument is cut at its cell's A/B boundary right after loading."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_gaps import gapmap as GM
from research.p3_gaps import m15 as M
from research.p3_search import harness as H

COMMODITY_GROUP = "commodity_metal"


def times_worker(task: dict) -> dict:
    b = H.load_unit(task["file_name"], "M15")
    return {"t": b["time"].to_numpy(np.int64).astype(np.int32)}


def inst_worker(task: dict) -> dict:
    bnd = int(task["boundary"])
    try:
        b = H.load_unit(task["file_name"], "M15")
        b = GM.cut_frame(b, bnd)
        GM.assert_part_a(b["time"], bnd, "M15 series of %s" % task["symbol"])
        if len(b) < 2000:
            return {"error": "fewer than 2000 part-A bars"}
        t = b["time"].to_numpy(np.int64)
        rec = M.add_controls(M.break_records(t, b["open"].to_numpy(float), b["high"].to_numpy(float), b["low"].to_numpy(float), b["close"].to_numpy(float), task["symbol"]))
        if len(rec):
            GM.assert_part_a(rec["t"], bnd, "break records of %s" % task["symbol"])
    except Exception as e:                                          # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e)}
    rec["cell"] = task["cell"]
    rec["group"] = task["group"]
    rec["track"] = task["track"]
    return {"rec": rec, "n_bars": int(len(b)), "t_first": int(t[0]), "t_last": int(t[-1])}


def _flags(r: pd.DataFrame) -> pd.DataFrame:
    r = r.copy()
    ln = r["sess_len"].to_numpy()
    f = r["fill"].to_numpy()
    for nm, k in (("bars1", 1), ("bars4", 4), ("bars16", 16), ("nextbreak", None), ("sess5", None)):
        lim = np.minimum(k, ln) if k else (ln if nm == "nextbreak" else np.full(len(r), 10**9))
        r["f_" + nm] = (f >= 0) & (f < lim)
    r["never5"] = f < 0
    r["bars_to_fill"] = np.where(f >= 0, f + 1.0, np.nan)
    r["adv_gap"] = r["adv_before"] / r["gap"]
    r["adv_A"] = r["adv_before"] / r["A"]
    r["advT_gap"] = r["adv_through"] / r["gap"]
    r["advT_A"] = r["adv_through"] / r["A"]
    return r


def fill_table(rec: pd.DataFrame, keys: list, min_gaps: int = 100) -> pd.DataFrame:
    """Gaps (|r| >= 0.1, complete 5-session window), shares filled by horizon with the control, bars until the fill, adverse moves. Thin cells flagged."""
    g = rec[(rec["dir"] != 0) & rec["complete"] & (rec["fill"] > -2)]
    if not len(g):
        return pd.DataFrame()
    r = _flags(g)
    agg = {"gaps": ("t", "size")}
    for nm in M.HNAMES:
        agg["fill_" + nm] = ("f_" + nm, "mean")
        agg["control_" + nm] = ("ctl_" + nm, "mean")
    agg.update({"not_within_5_sessions": ("never5", "mean"), "median_bars_to_fill": ("bars_to_fill", "median"), "mean_bars_to_fill": ("bars_to_fill", "mean"),
                "median_adverse_gap": ("adv_gap", "median"), "median_adverse_A": ("adv_A", "median"), "mean_adverse_A": ("adv_A", "mean"),
                "median_adverse_through_fill_bar_A": ("advT_A", "median"), "mean_open_move_A": ("open_move_A", "mean")})
    out = r.groupby(keys, observed=True).agg(**agg).reset_index()
    out["thin"] = out["gaps"] < min_gaps
    return out


def per_year(rec: pd.DataFrame, keys: list) -> pd.DataFrame:
    g = rec[rec["dir"] != 0]
    return g.groupby(keys + ["year"], observed=True).size().rename("gaps").reset_index()


def opening_table(rec: pd.DataFrame, keys: list, min_gaps: int = 100) -> pd.DataFrame:
    """Mean of (close of the first bar - its open) / A after gaps down, gaps up and breaks without a gap, by band."""
    r = rec.copy()
    r["direction"] = np.where(r["dir"] > 0, "up", np.where(r["dir"] < 0, "down", "none"))
    r["band_l"] = np.where(r["dir"] == 0, "none", r["band"].map(dict(enumerate(["B0", "B1", "B2", "B3", "B4"]))))
    out = r.groupby(keys + ["direction", "band_l"], observed=True).agg(breaks=("t", "size"), mean_open_move_A=("open_move_A", "mean"),
                                                                      median_open_move_A=("open_move_A", "median"), sd=("open_move_A", "std")).reset_index()
    out["se"] = out["sd"] / np.sqrt(out["breaks"])
    out["thin"] = out["breaks"] < min_gaps
    return out.rename(columns={"band_l": "band"})


def label(rec: pd.DataFrame) -> pd.DataFrame:
    r = rec.copy()
    r["direction"] = np.where(r["dir"] > 0, "up", "down")
    r["band"] = r["band"].map(dict(enumerate(["B0", "B1", "B2", "B3", "B4"])))
    r["break_type"] = np.where(r["weekend"], "weekend", "daily")
    return r
