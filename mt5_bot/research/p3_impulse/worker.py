# -*- coding: utf-8 -*-
"""Per-instrument work of the s3y run: events, part 1 (part A only) and the 32 counted definitions with and without costs on the screening kernel."""
from __future__ import annotations

import ctypes
import gc

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_cz34 import features as FT
from research.p3_cz34 import units as CZU
from research.p3_impulse import descriptive as DS
from research.p3_impulse import events as EV
from research.p3_impulse import signals as SG
from research.p3_m15 import common as M
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core
from sim.costs import weekday_hour

KS = EV.KS


def release():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        pass


def prep(row, tf):
    st, _ = C.cost_tables()
    return M.prep_unit_m15(row, st) if tf == "M15" else V.prep_unit(row, tf, st)


def times_worker(task):
    u = prep(task["row"], task["tf"])
    out = {"t": u.t.copy(), "symbol": u.symbol}
    del u
    release()
    return out


def daily_trend_arrays(file_name):
    """(daily open times, completed-day close, EMA50 of daily closes) from the instrument's own D1 file, or None."""
    try:
        d = H.load_unit(file_name, "D1")
    except Exception:           # noqa: BLE001 - the daily trend of that instrument is then 'n/a' (listed in the run record)
        return None
    dt = d["time"].to_numpy(np.int64)
    dc = d["close"].to_numpy(np.float64)
    return dt, dc, FT.ema_nan(np.ascontiguousarray(dc), 50)


def event_features(t, vo, vc, i, i0, A, daily, side):
    """trend ('with' / 'against' / 'n/a') and start class ('low' / 'late' / 'other') per event, in the view of a run up."""
    n = len(i)
    trend = np.full(n, "n/a", dtype=object)
    if daily is not None and n:
        dt, dc, de = daily
        idx = np.searchsorted(dt, t[i], side="right") - 1 - 1          # last COMPLETED daily bar before the day of the event bar
        okd = idx >= 50
        sgn = float(side)
        cc = np.where(okd, dc[np.clip(idx, 0, len(dc) - 1)], np.nan) * sgn
        ee = np.where(okd, de[np.clip(idx, 0, len(de) - 1)], np.nan) * sgn
        trend = np.where(okd, np.where(cc > ee, "with", "against"), "n/a").astype(object)
    ema20 = FT.ema_nan(np.ascontiguousarray(vc), 20)
    start = np.full(n, "other", dtype=object)
    for q in range(n):
        a = i0[q]
        if a >= 1 and (vo[a] - ema20[a - 1]) > 3.0 * A[q]:
            start[q] = "late"
    return trend, start


def instrument_part1(u, t, boundary, daily, cell, group):
    """Event table (part A events only) with every retrace measure and the control share, plus counts of ALL events by K and side."""
    atr = EV.atr14(u.h, u.l, u.c)
    _, hr = weekday_hour(t)
    win = DS.hour_window(hr)
    rows, counts = [], []
    for side in (1, -1):
        vo, vh, vl, vc = EV.view(u.o, u.h, u.l, u.c, side)
        evs = {k: EV.find_events(u.o, u.h, u.l, u.c, atr, k, side) for k in KS}
        isev = np.zeros(len(t), bool)
        for k in KS:
            isev[evs[k]["i"]] = True
        elig = (~isev) & (t < boundary) & np.isfinite(atr) & (atr > 0)
        tabs = DS.control_tables(vl, vc, atr, win, elig)
        for k in KS:
            e = evs[k]
            counts.append({"K": k, "side": side, "events_all": int(len(e["i"])), "events_partA": int((t[e["i"]] < boundary).sum())})
            m = t[e["i"]] < boundary
            if not m.any():
                continue
            i, i0, A = e["i"][m], e["i0"][m], e["A"][m]
            ev = {"i": i, "A": A, "R": side * e["run_ext"][m], "O": side * e["origin"][m]}
            tab = DS.retrace_table(np.ascontiguousarray(vh), np.ascontiguousarray(vl), np.ascontiguousarray(vc), ev, tabs, win[i])
            trend, start = event_features(t, vo, vc, i, i0, A, daily, side)
            # start class needs the lows of the view: from a 20-bar low
            for q in range(len(i)):
                a = i0[q]
                if a >= 20:
                    if vl[a] <= vl[a - 20:a].min():
                        start[q] = "low"
            df = pd.DataFrame({"symbol": u.symbol, "cell": cell, "group": group, "K": k, "side": side, "window": win[i], "trend": trend, "start": start,
                               "run_bars": i - i0 + 1, "run_A": (vc[i] - vo[i0]) / A, "range_A": (ev["R"] - ev["O"]) / A})
            for kk, v in tab.items():
                df[kk] = v.astype(np.float32) if v.dtype.kind == "f" else v
            rows.append(df)
    return (pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()), counts, atr


def all_events(u, atr):
    out = {}
    for k in KS:
        parts = [EV.find_events(u.o, u.h, u.l, u.c, atr, k, s) for s in (1, -1)]
        ev = {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}
        order = np.argsort(ev["i"], kind="stable")
        out[k] = {key: v[order] for key, v in ev.items()}
    return out


def run_definitions(u, t, hour, evk, zero):
    """Trades of the 32 definitions. Returns (dict of column lists keyed by definition index, funnel array)."""
    sp = np.zeros_like(u.sp) if zero else u.sp
    comm = 0.0 if zero else u.comm
    swh, swl = core.swing_known(u.h, u.l)
    defs = SG.definitions()
    cols = {k: [] for k in ("d", "side", "i_entry", "t_entry", "t_exit", "r", "stop_a", "floor", "wrong", "reason", "bars", "etype")}
    funnel = np.zeros((len(defs), 2 + len(core.STATUS_NAMES)), np.int64)
    for di, d in enumerate(defs):
        sig, n_scope = SG.build_signals(d, evk[d[0]], u.o, u.h, u.l, u.c, hour)
        funnel[di, 0] = n_scope
        if sig is None:
            continue
        funnel[di, 1] = len(sig["i_sig"])
        res = core.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, sig, SG.exit_of(d[2]))
        funnel[di, 2:] = np.bincount(res.status, minlength=len(core.STATUS_NAMES))
        tk = np.nonzero(res.status == core.ST_OK)[0]
        if not len(tk):
            continue
        s_ = sig["side"][tk]
        dist = res.dist[tk]
        gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
        ie, ix = res.i_ent[tk], res.i_exit[tk]
        cols["d"].append(np.full(len(tk), di, np.int16))
        cols["side"].append(s_.astype(np.int8))
        cols["i_entry"].append(ie.astype(np.int32))
        cols["t_entry"].append(t[ie])
        cols["t_exit"].append(t[ix])
        cols["r"].append(gross - comm / dist)
        cols["stop_a"].append(dist / sig["A"][tk])
        cols["floor"].append(res.floored[tk])
        cols["wrong"].append(res.wrong[tk])
        cols["reason"].append(res.reason[tk].astype(np.int8))
        cols["bars"].append((ix - ie + 1).astype(np.int16))
        cols["etype"].append(sig["etype"][tk].astype(np.int8))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    return out, funnel


def inst_worker(task):
    tf, row, cell, group, boundary = task["tf"], task["row"], task["cell"], task["group"], task["boundary"]
    u = prep(row, tf)
    t = u.t
    _, hr = weekday_hour(t)
    daily = daily_trend_arrays(row["file_name"])
    p1, counts, atr = instrument_part1(u, t, boundary, daily, cell, group)
    evk = all_events(u, atr)
    real, funnel = run_definitions(u, t, hr, evk, False)
    zero, funnel0 = run_definitions(u, t, hr, evk, True)
    years = float((t[-1] - t[0]) / (365.25 * 86400))
    info = {"cell": cell, "tf": tf, "symbol": u.symbol, "n_bars": int(len(t)), "t_first": int(t[0]), "t_last": int(t[-1]), "years": years,
            "daily_trend_available": daily is not None, "comm_known": bool(u.known_comm)}
    out = {"info": info, "part1": p1, "counts": counts, "real": real, "zero": zero, "funnel": funnel, "funnel0": funnel0, "times": t.copy()}
    del u, atr, evk
    release()
    return out
