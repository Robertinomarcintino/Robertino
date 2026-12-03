# -*- coding: utf-8 -*-
"""Part 1 of s3t, the gap map (descriptive, PART A ONLY, not counted). Each instrument is cut at its cell's A/B boundary right after loading; nothing of part B
is computed. Per-gap records are kept per instrument and aggregated in ``tables``."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_gaps import gaps as G
from research.p3_gaps import lib as L
from research.p3_search import harness as H

HOR = G.HORIZONS


def assert_part_a(t, boundary: int, what: str = "series") -> None:
    t = np.asarray(t, np.int64)
    if len(t) and int(t.max()) >= int(boundary):
        raise AssertionError("part-B bar in %s: time %d >= boundary %d" % (what, int(t.max()), int(boundary)))


def cut_frame(b: pd.DataFrame, boundary: int) -> pd.DataFrame:
    return b[b["time"] < boundary].reset_index(drop=True)


def times_worker(task: dict) -> dict:
    b = H.load_unit(task["row"]["file_name"], task["tf"])
    return {"t": b["time"].to_numpy(np.int64).copy()}


def d1_gap_records(b: pd.DataFrame, symbol: str, elig: pd.DataFrame, boundary: int) -> tuple:
    """Gap records of one D1 instrument, part A only. Returns (records DataFrame, instrument-year table)."""
    b = cut_frame(b, boundary)
    assert_part_a(b["time"], boundary, "D1 series of %s" % symbol)
    t = b["time"].to_numpy(np.int64)
    o, h, l, c = (b[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    ok, ytab = G.eligible_mask(t, symbol, elig)
    A14 = G.atr14(h, l, c)
    e50, e200 = G.emas(c)
    ga = G.gap_arrays(o, h, l, c, A14, e50, e200)
    fill, half = G.fill_offsets(o, h, l, c, ga["dir"], ga["c_prev"])
    n = len(c)
    # ordinary bars for the control: eligible, |g| < 0.1 A, A defined
    ordm = ok & (ga["dir"] == 0) & np.isfinite(ga["r"]) & (ga["A_prev"] > 0) & (np.arange(n) >= 7)
    exc = G.excursions(o, h, l, np.where(ga["A_prev"] > 0, ga["A_prev"], np.nan), ordm)
    gm = (ga["dir"] != 0) & ok & (np.arange(n) >= 7) & (fill != -2)
    idx = np.nonzero(gm)[0]
    absr = np.abs(np.where(np.isfinite(ga["r"]), ga["r"], 0.0))
    ctl = G.control_shares(exc, ga["dir"], absr, idx)
    sgn = ga["dir"][idx].astype(float)
    move = sgn * (c[idx] - o[idx]) / ga["A_prev"][idx]
    rec = pd.DataFrame({"t": t[idx], "year": pd.to_datetime(t[idx], unit="s").year, "dir": ga["dir"][idx], "band": ga["band"][idx], "loc": ga["loc"][idx],
                        "rel": ga["rel"][idx], "runin": ga["runin"][idx], "fill": fill[idx], "half": half[idx], "move_A": move})
    for q, k in enumerate(HOR):
        rec["ctl%d" % k] = ctl[:, q]
    return rec, ytab


def h1_gap_records(u_t, u_o, u_h, u_l, u_c, d1: pd.DataFrame, symbol: str, tick: float, boundary: int) -> tuple:
    """Gap records of one H1 instrument after breaks of more than 6 hours, part A only; fill offsets in H1 bars from the break bar; largest adverse move
    (in the gap direction, from the open, over the bars BEFORE the fill bar) in units of the gap and of A."""
    n = int(np.searchsorted(u_t, boundary, side="left"))
    t, o, h, l, c = u_t[:n], u_o[:n], u_h[:n], u_l[:n], u_c[:n]
    assert_part_a(t, boundary, "H1 series of %s" % symbol)
    d1 = cut_frame(d1, boundary)
    assert_part_a(d1["time"], boundary, "D1 series of %s" % symbol)

    class _U:                                                         # minimal unit for h1_events
        pass
    u = _U()
    u.t, u.o, u.h, u.l, u.c = t, o, h, l, c
    ev, same, yrs = L.h1_events(u, d1, tick)
    if not len(ev):
        return pd.DataFrame(), pd.DataFrame(columns=["year", "bars", "share_open_eq_prev_close", "used"])
    ys = np.unique(yrs)
    ytab = pd.DataFrame({"year": ys, "bars": [int((yrs == y).sum()) for y in ys], "share_open_eq_prev_close": [float(same[yrs == y].mean()) for y in ys]})
    ytab["used"] = ytab["share_open_eq_prev_close"] < G.ELIG_MAX_SHARE
    good = set(ytab.loc[ytab["used"], "year"])
    e = ev[ev["year"].isin(good)].reset_index(drop=True)
    j0 = e["j0"].to_numpy(np.int64)
    keep = j0 + G.MAXK <= n
    e, j0 = e[keep].reset_index(drop=True), j0[keep]
    direction = e["dir"].to_numpy(np.int64)
    # ordinary breaks (|g| < 0.1 A) for the control, same instrument
    oo = ev[(ev["dir"] == 0) & ev["year"].isin(good) & np.isfinite(ev["r"]) & ((ev["j0"] + G.MAXK) <= n)]
    oj = oo["j0"].to_numpy(np.int64)
    oa = oo["A"].to_numpy(float)
    ii = oj[:, None] + np.arange(G.MAXK)[None, :]
    cum_dn = (o[oj][:, None] - np.minimum.accumulate(l[ii], axis=1)) / oa[:, None]
    cum_up = (np.maximum.accumulate(h[ii], axis=1) - o[oj][:, None]) / oa[:, None]
    ar = np.arange(G.MAXK)[None, :]
    ii = j0[:, None] + ar
    lv = e["cprev"].to_numpy()[:, None]
    d = direction[:, None]
    mid = (o[j0][:, None] + lv) / 2.0
    hit = np.where(d > 0, l[ii] <= lv, h[ii] >= lv)
    hith = np.where(d > 0, l[ii] <= mid, h[ii] >= mid)
    fill = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
    half = np.where(hith.any(axis=1), hith.argmax(axis=1), -1)
    # adverse move: beyond the open in the gap direction (a fade's wrong side), bars before the fill bar (all 20 bars if not filled)
    adv_bar = np.where(d > 0, h[ii] - o[j0][:, None], o[j0][:, None] - l[ii])
    adv_cum = np.maximum.accumulate(np.maximum(adv_bar, 0.0), axis=1)
    stop_at = np.where(fill >= 0, fill - 1, G.MAXK - 1)
    adv = np.where(stop_at >= 0, adv_cum[np.arange(len(e)), np.maximum(stop_at, 0)], 0.0)
    gsize = np.abs(o[j0] - e["cprev"].to_numpy())
    A = e["A"].to_numpy(float)
    absr = gsize / A
    rec = pd.DataFrame({"t": t[j0], "year": e["year"].to_numpy(), "dir": e["dir"].to_numpy(), "band": e["band"].to_numpy(), "loc": e["loc"].to_numpy(),
                        "rel": e["rel"].to_numpy(), "runin": e["runin"].to_numpy(), "fill": fill, "half": half,
                        "move_A": e["dir"].to_numpy() * (c[L.day_end_index(t)[j0]] - o[j0]) / np.where(A > 0, A, np.nan), "adv_gap": adv / gsize, "adv_A": adv / A})
    for q, k in enumerate(HOR):
        ctl = np.full(len(e), np.nan)
        for dd, cum in ((1, cum_dn), (-1, cum_up)):
            m = direction == dd
            arr = np.sort(cum[:, k - 1])
            if len(arr) and m.any():
                ctl[m] = 1.0 - np.searchsorted(arr, absr[m] - 1e-9, side="left") / len(arr)
        rec["ctl%d" % k] = ctl
    return rec, ytab


# ------------------------------------------------------------------------------------------ aggregation
def _cum_share(fill: np.ndarray, k: int) -> np.ndarray:
    return (fill >= 0) & (fill <= k - 1)


def summarise(rec: pd.DataFrame, keys: list) -> pd.DataFrame:
    """One row per group of ``keys``: gaps, shares filled by horizon (full and half), never within 20, mean / median of the signed gap-day move, control shares."""
    r = rec.copy()
    for k in HOR:
        r["f%d" % k] = _cum_share(r["fill"].to_numpy(), k)
        r["h%d" % k] = _cum_share(r["half"].to_numpy(), k)
    r["never20"] = r["fill"] < 0
    agg = {"gaps": ("t", "size"), "mean_move_A": ("move_A", "mean"), "median_move_A": ("move_A", "median"), "never_within_20": ("never20", "mean")}
    for k in HOR:
        agg["fill_%d" % k] = ("f%d" % k, "mean")
        agg["half_%d" % k] = ("h%d" % k, "mean")
        agg["control_%d" % k] = ("ctl%d" % k, "mean")
    if "adv_gap" in r.columns:
        agg["median_adverse_gap"] = ("adv_gap", "median")
        agg["median_adverse_A"] = ("adv_A", "median")
        agg["mean_adverse_A"] = ("adv_A", "mean")
    g = r.groupby(keys, observed=True).agg(**agg).reset_index()
    g["thin_lt100"] = g["gaps"] < 100
    return g


def label_codes(rec: pd.DataFrame) -> pd.DataFrame:
    r = rec.copy()
    r["direction"] = np.where(r["dir"] > 0, "up", "down")
    r["band"] = r["band"].map(dict(enumerate(G.BANDS)))
    r["location"] = r["loc"].map(dict(enumerate(G.LOCS)))
    r["trend_rel"] = r["rel"].map(dict(enumerate(G.RELS)))
    r["run_in"] = r["runin"].map(dict(enumerate(G.RUNINS)))
    return r
