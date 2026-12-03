# -*- coding: utf-8 -*-
"""Part 3 of the M15 work (programme v1.15 s3k): fill-bar check for I9, I10 and I13 (descriptive, not counted).

H1 rule: the stage-3f kernel on the H1 bars of the instrument (the stop counts in the whole bar that fills a stop entry).
M15-resolved: the SAME H1 signals (same orders, same A, same stops) are placed at the close of the last M15 bar of the signal hour and
run on the M15 bars with the same kernel: the order is valid for the M15 bars of the hours it is valid on H1, fills in the first M15
bar that reaches it, and the conservative rule (the protective stop counts in the bar that fills) now applies inside that one M15 bar.
After the fill the position runs on M15 bars; the trails of the exits EC and E3 are H1 quantities (channel of the previous k H1 bars,
swings of H1 bars) and are made effective at the last M15 bar of the H1 bar that completes them, as on H1. Time limits are 4 times the
H1 bar counts (entry bar counted as bar 1 on both sides, so a time exit can differ by up to three M15 bars). E2's break-even test and
the target are evaluated on M15 bars in the resolved run (information inside the hour, not part of the fill-bar rule)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K, signals as SI
from research.p3_search2 import conv as V
from research.p3_setups.sim import core

from . import common as M

SETUPS = ("I9", "I10", "I13")
EXITS = {"I9": ("EC", "E3"), "I10": ("EC", "E3"), "I13": ("E1", "E2", "E3")}
SCALE = {"E1": 4, "E2": 4, "E3": 4, "EC": 4}
TRADE_FIELDS = ("side", "t_entry", "t_exit", "fill", "exit_px", "dist", "reason", "r", "r_gross")


def map_hours(t15: np.ndarray, t1: np.ndarray, expire_h1: np.ndarray, i_sig: np.ndarray) -> tuple:
    """For H1 signal bars: (index of the last M15 bar of the signal hour, M15 expire bars, valid). Valid = the hour and the later
    hours of the order's life have M15 bars."""
    T = t1[i_sig]
    lo = np.searchsorted(t15, T)
    hi = np.searchsorted(t15, T + 3600)
    last = np.searchsorted(t15, T + 3600 * (expire_h1.astype(np.int64) + 1)) - 1
    j = hi - 1
    valid = (hi > lo) & (last > j)
    return j, (last - j), valid


def to_m15_arrays(t15: np.ndarray, t1: np.ndarray, arr1: np.ndarray) -> np.ndarray:
    """H1-bar quantity effective at the close of the H1 bar -> M15 array with the value at the last M15 bar of that hour, NaN elsewhere."""
    out = np.full(len(t15), np.nan)
    lo = np.searchsorted(t15, t1)
    hi = np.searchsorted(t15, t1 + 3600)
    has = hi > lo
    out[(hi - 1)[has]] = arr1[has]
    return out


def trades_from(res, sa, t, comm) -> dict:
    tk = np.nonzero(res.status == core.ST_OK)[0]
    dist = res.dist[tk]
    s_ = sa["side"][tk]
    gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
    return {"side": s_, "t_entry": t[res.i_ent[tk]], "t_exit": t[res.i_exit[tk]], "fill": res.fill[tk], "exit_px": res.exit_px[tk],
            "dist": dist, "reason": res.reason[tk], "r": gross - comm / dist, "r_gross": gross}


def run_both(h1: V.Unit, m15: V.Unit, setup: str, exits=None, zero_cost: bool = False, t_from: int | None = None) -> dict:
    """{exit: (trades under the H1 rule, trades under the M15-resolved rule)} for one family on one instrument. Rows: H1 signals whose
    signal hour and order life have M15 bars (same rows in both runs)."""
    exits = exits or EXITS[setup]
    h1 = V.Unit(**{**h1.__dict__}) if False else h1
    sp1, sp15, c1, c15 = h1.sp, m15.sp, h1.comm, m15.comm
    if zero_cost:
        sp1, sp15, c1, c15 = np.zeros_like(h1.sp), np.zeros_like(m15.sp), 0.0, 0.0
    sig = SI.build(h1.frame, "H1", setup)
    t0 = m15.t[0] if t_from is None else t_from
    if len(sig):
        i = sig["i_sig"].to_numpy(np.int64)
        keep = (h1.t[i] >= t0) & (h1.t[i] + 3600 * (1 + sig["expire_bars"].to_numpy(np.int64)) <= m15.t[-1])
        sig = sig[keep].reset_index(drop=True)
    i = sig["i_sig"].to_numpy(np.int64)
    j, exp15, valid = map_hours(m15.t, h1.t, sig["expire_bars"].to_numpy(np.int64), i)
    sig = sig[valid].reset_index(drop=True)
    j, exp15 = j[valid], exp15[valid]
    sa1 = K.signal_arrays(sig)
    sig15 = sig.copy()
    sig15["i_sig"] = j
    sig15["expire_bars"] = exp15.astype(np.float64)
    sa15 = K.signal_arrays(sig15)
    swh1, swl1 = core.swing_known(h1.h, h1.l)
    swh15, swl15 = to_m15_arrays(m15.t, h1.t, swh1), to_m15_arrays(m15.t, h1.t, swl1)
    ecl1 = ech1 = ecl15 = ech15 = None
    if setup in SI.EC_K:
        ecl1, ech1 = K.channel(h1.l, h1.h, SI.EC_K[setup])
        ecl15, ech15 = to_m15_arrays(m15.t, h1.t, ecl1), to_m15_arrays(m15.t, h1.t, ech1)
    out = {}
    for ex in exits:
        spec = K.EXITS[ex]
        r1 = K.run_arrays(h1.o, h1.h, h1.l, h1.c, sp1, h1.ok, swh1, swl1, sa1, spec, ecl1, ech1)
        spec15 = replace(spec, max_bars=spec.max_bars * SCALE[ex])
        r15 = K.run_arrays(m15.o, m15.h, m15.l, m15.c, sp15, m15.ok, swh15, swl15, sa15, spec15, ecl15, ech15)
        out[ex] = (trades_from(r1, sa1, h1.t, c1), trades_from(r15, sa15, m15.t, c15))
    return out


def fill_hour_stop(tr: dict) -> np.ndarray:
    """Trades stopped out in the hour that filled them (stop or gap-stop exit, exit in the entry hour)."""
    return (tr["t_exit"] // 3600 == tr["t_entry"] // 3600) & np.isin(tr["reason"], (core.RS_STOP, core.RS_GAP))


def aggregate(tr: dict, boundary: int) -> list:
    rows = []
    fs = fill_hour_stop(tr)
    for part, m in (("A", tr["t_entry"] < boundary), ("B", tr["t_entry"] >= boundary)):
        r = tr["r"][m]
        rows.append({"part": part, "n": int(m.sum()), "sum_r": float(r.sum()), "n_win": int((r > 0).sum()), "n_fill_hour_stop": int(fs[m].sum()),
                     "sum_r_fill_hour_stop": float(r[fs[m]].sum())})
    return rows


def inst_worker(task: dict) -> dict:
    core.warmup()
    st, _ = C.cost_tables()
    row = task["row"]
    m15 = M.prep_unit_m15(row, st)
    h1 = V.prep_unit(row, "H1", st)
    rows = []
    for zero in (False, True):
        for setup in SETUPS:
            res = run_both(h1, m15, setup, zero_cost=zero)
            for ex, (a, b) in res.items():
                for rule, tr in (("H1", a), ("M15", b)):
                    for pr in aggregate(tr, int(task["boundary"])):
                        rows.append({"cell": task["cell"], "symbol": row["symbol"], "setup": setup, "exit": ex, "rule": rule,
                                     "cost": "zero" if zero else "net", **pr})
    return {"rows": rows, "info": {"symbol": row["symbol"], "cell": task["cell"], "n_bars_m15": int(len(m15.t)), "n_bars_h1_used": int((h1.t >= m15.t[0]).sum())}}
