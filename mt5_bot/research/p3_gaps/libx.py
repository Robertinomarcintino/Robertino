# -*- coding: utf-8 -*-
"""s3x part 2 (counted): 48 definitions per cell, FADE / FOLLOW x band B1-B4 x entry N1 / N2 / N5 x stop 0.5 A / 1 A, on M15 bars."""
from __future__ import annotations

import time

import numpy as np
import numba as nb
import pandas as pd

from research.p3_atlas import common as C
from research.p3_gaps import kernel_x as KX
from research.p3_gaps import m15 as M
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, stats
from research.p3_setups.sim.pipeline import TRADE_KEYS, CellRaw, cell_dir, def_arrays, safe, stats_pf

KINDS = ("FADE", "FOLLOW")
BANDS = ("B1", "B2", "B3", "B4")
ENTRIES = ("N1", "N2", "N5")
STOPS = (0.5, 1.0)
ENTRY_BAR = {"N1": 0, "N2": 1, "N5": 4}                  # entry bar = break bar + this
STATUS_N = len(core.STATUS_NAMES)


def definitions() -> list:
    return [(k, b, e, s) for k in KINDS for b in BANDS for e in ENTRIES for s in STOPS]


def variant_id(d, tf, track, group) -> str:
    return "GAPX-%s-%s-%s-S%s-%s-%s:%s" % (d[0], d[1], d[2], ("%g" % d[3]), tf, track, group)


def rules_text(d) -> str:
    kind, band, e, s = d
    return ("S3x session gaps M15 | %s | band %s | entry %s (open of bar %d after the break start, N2 / N5 only if the gap is not yet filled) | stop %g x A from the entry fill | "
            "%s | closed at the last bar before the next break | break = pause > 45 min between bars; A = ATR(14) of daily bars built from the instrument's M15 bars, "
            "completed days only | spread of the entry bar's hour (cost model), D-046, D-034, D-035, loader rules | cm-mt5-0.1" % (
                kind, band, e, ENTRY_BAR[e] + 1, s, "target = close before the break" if kind == "FADE" else "no target"))


@nb.njit(cache=True)
def not_filled(h, l, j, start, cprev, d):
    """True when no bar j .. start-1 reached close[j-1] (gap up: low <= cprev; gap down: high >= cprev)."""
    for i in range(j, start):
        if d > 0:
            if l[i] <= cprev:
                return False
        else:
            if h[i] >= cprev:
                return False
    return True


def events(t, o, h, l, c) -> pd.DataFrame:
    """One row per gap break with band B1-B4 (A valid): j, session end, dir, band, cprev, A, weekend flag."""
    b = M.break_arrays(t, o, h, l, c)
    j = b["j"]
    if not len(j):
        return pd.DataFrame()
    s_end = b["send"][np.arange(len(j)) + 1]
    m = (b["dir"] != 0) & (b["band"] >= 1) & b["valid"]
    return pd.DataFrame({"j": j[m], "send": s_end[m], "dir": b["dir"][m], "band": b["band"][m], "cprev": b["cprev"][m], "A": b["A"][m], "weekend": b["weekend"][m]})


def build_signals(d, ev, u_o, u_h, u_l, u_sp):
    """Arrays of one definition: start, fillp, side, nt, A, sd, maxb (sorted by start), plus the number of signals before the entry filters."""
    kind, band, e, stp = d
    rows = ev[ev["band"] == BANDS.index(band) + 1]
    n0 = len(rows)
    if not n0:
        return None, 0
    j = rows["j"].to_numpy(np.int64)
    se = rows["send"].to_numpy(np.int64)
    gd = rows["dir"].to_numpy(np.int64)
    cp = rows["cprev"].to_numpy(float)
    start = j + ENTRY_BAR[e]
    keep = start <= se                                              # the entry bar belongs to the same session
    if e != "N1":
        nf = np.array([not_filled(u_h, u_l, int(a), int(b), float(c_), int(dd)) for a, b, c_, dd in zip(j, start, cp, gd)], bool) if len(j) else np.zeros(0, bool)
        keep &= nf
    if not keep.any():
        return None, n0
    j, se, gd, cp, start = j[keep], se[keep], gd[keep], cp[keep], start[keep]
    A = rows["A"].to_numpy(float)[keep]
    side = -gd if kind == "FADE" else gd
    fillp = np.where(side > 0, u_o[start] + u_sp[start], u_o[start])
    nt = cp if kind == "FADE" else np.full(len(j), np.nan)
    order = np.argsort(start, kind="stable")
    sg = {"start": start, "fillp": fillp, "side": side.astype(np.int64), "nt": nt, "A": A, "sd": np.full(len(j), stp), "maxb": (se - start + 1)}
    return {k: v[order] for k, v in sg.items()}, n0


def inst_worker(task: dict) -> dict:
    core.warmup()
    track, group, row = task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], "M15", track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    try:
        u = V.prep_unit(row, "M15", st)
        ev = events(u.t, u.o, u.h, u.l, u.c)
    except Exception as e:                                          # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"errors": [{"tf": "M15", "track": track, "group": group, "symbol": row["symbol"], "error": "%s: %s" % (type(e).__name__, e)}], "name": None, "info": {}}
    if task.get("zero_cost"):
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    sim_s = 0.0
    for k, dd in enumerate(deflist):
        sg, n0 = build_signals(dd, ev, u.o, u.h, u.l, u.sp) if len(ev) else (None, 0)
        funnel[k, 0] = n0
        if sg is None:
            continue
        funnel[k, 1] = len(sg["start"])
        t0 = time.perf_counter()
        res = KX.run_x(u.o, u.h, u.l, u.c, u.sp, u.ok, sg["start"], sg["fillp"], sg["side"], sg["nt"], sg["A"], sg["sd"], sg["maxb"])
        sim_s += time.perf_counter() - t0
        funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
        tk = np.nonzero(res.status == core.ST_OK)[0]
        if not len(tk):
            continue
        s_ = sg["side"][tk]
        dist = res.dist[tk]
        gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
        ie, ix = res.i_ent[tk], res.i_exit[tk]
        Ae = sg["A"][tk]
        cols["d"].append(np.full(len(tk), k, np.int16))
        cols["side"].append(s_.astype(np.int8))
        cols["i_entry"].append(ie.astype(np.int32))
        cols["t_entry"].append(u.t[ie])
        cols["t_exit"].append(u.t[ix])
        cols["r"].append(gross - u.comm / dist)
        cols["r_gross"].append(gross.astype(np.float32))
        cols["stop_a"].append((dist / Ae).astype(np.float32))
        cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / Ae).astype(np.float32))
        cols["floor"].append(res.floored[tk])
        cols["reason"].append(res.reason[tk].astype(np.int8))
        cols["bars"].append((ix - ie + 1).astype(np.int16))
        cols["etype"].append(np.zeros(len(tk), np.int8))
    out = {kk: (np.concatenate(v) if v else np.zeros(0)) for kk, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    return {"errors": [], "name": name, "info": {"tf": "M15", "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                                                 "n_gap_events": int(len(ev)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_trades": int(len(out["r"])), "sim_seconds": sim_s}}


def cell_stats_worker(task: dict) -> dict:
    track, group = task["track"], task["group"]
    cr = CellRaw(task["raw"], "M15", track, group, task["names"])
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, trades = [], [], [], []
    for k, dd in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        if len(a["r"]):
            trades.append(pd.DataFrame({"cell": cell, "d": np.int16(k), "side": a["side"], "t_entry": a["t_entry"], "r": a["r"], "inst": a["inst"], "part_A": a["t_entry"] < bnd}))
        vid = variant_id(dd, "M15", track, group)
        head = {"tf": "M15", "track": track, "group": group, "cell": cell, "setup": "GAPX-" + dd[0], "filter": "%s-%s-S%g" % (dd[1], dd[2], dd[3]), "exit": "SB", "variant_id": vid,
                "d": k, "kind": dd[0], "band": dd[1], "entry": dd[2], "stop": dd[3]}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]), **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(core.STATUS_NAMES)}})
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "trades": pd.concat(trades, ignore_index=True) if trades else pd.DataFrame(),
            "info": {"tf": "M15", "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]), "boundary_epoch": int(bnd), "boundary_rule": how,
                     "share_bars_before_fixed_date": share, "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_worker(task: dict) -> dict:
    """Random benchmark of part-A passers: random long / short entries on the cell's instruments with the same numbers of trades, the same stop distances (and
    target distances for FADE) and a time exit after the mean number of bars of the real trades (the session-end exit has no random counterpart)."""
    from research.p3_setups.sim import randbench
    cr = CellRaw(task["raw"], "M15", task["track"], task["group"], task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays(allt, k)
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()), "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        mb = max(1, int(round(float(a["bars"].mean())))) if len(a["bars"]) else 1
        ex = core.ExitSpec("%s-SB" % p["kind"], max_bars=mb, natural=(p["kind"] == "FADE"))
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, ex, n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
