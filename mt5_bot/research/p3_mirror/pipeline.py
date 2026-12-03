# -*- coding: utf-8 -*-
"""Workers of the stage-3i runner. Phase 1 (per instrument): for every setup S1-S13 / I1-I16 and filter, the original E1 trades and the mirror trades,
net and at zero cost; compact trade files under raw/ (``.trades.npz`` = mirror net, the file the stage-3f statistics workers read; ``.mz.npz`` mirror
zero cost; ``.o.npz`` original net; ``.oz.npz`` original zero cost, all with the same definition index). Phase 2 per cell reuses the stage-3f statistics
worker; the comparison worker and the benchmark worker are here."""
from __future__ import annotations

import time

import numpy as np

from research.p3_atlas import common as C
from research.p3_indicators import kernel as K
from research.p3_indicators import randbench, signals as SI
from research.p3_indicators.pipeline import cell_stats_worker  # noqa: F401  (same raw layout, reused as it is)
from research.p3_search2 import conv as V
from research.p3_setups import signals as SS
from research.p3_setups.sim import core
from research.p3_setups.sim.pipeline import CellRaw, TRADE_KEYS, cell_dir, def_arrays, safe

from . import kernel as M

STATUS_N = len(K.STATUS_NAMES)
NAMES = {**{"S1": "EMA break and retest", "S2": "Fair value gap", "S3": "Order block", "S4": "Liquidity sweep (swing)", "S5": "Liquidity sweep (previous day)",
            "S6": "Sweep then fair value gap", "S7": "VWAP reversion (H1)", "S8": "VWAP trend pullback (H1)", "S9": "Exhaustion",
            "S10": "Session gap fill (H1)", "S11": "Support bounce", "S12": "Resistance break and retest", "S13": "Trend pullback"}, **SI.NAMES}
ALL_SETUPS = list(SS.SETUPS) + list(SI.SETUPS)


def applicable(setup: str, tf: str, group: str) -> bool:
    return SS.applicable(setup, tf, group) if setup.startswith("S") else True


def definitions(tf: str, group: str) -> list:
    return [(s, f, "M1") for s in ALL_SETUPS if applicable(s, tf, group) for f in core.filters_for(tf)]


def _cols():
    return {k: [] for k in TRADE_KEYS}


def _add(cols, k, sa, tk, side, fill, exit_px, dist, gross, net, A_, tgt_px, floored, reason, i_ent, i_exit, t):
    cols["d"].append(np.full(len(tk), k, np.int16))
    cols["side"].append(side.astype(np.int8))
    cols["i_entry"].append(i_ent[tk].astype(np.int32))
    cols["t_entry"].append(t[i_ent[tk]])
    cols["t_exit"].append(t[i_exit[tk]])
    cols["r"].append(net)
    cols["r_gross"].append(gross.astype(np.float32))
    cols["stop_a"].append((dist / A_).astype(np.float32))
    cols["tgt_a"].append((np.abs(tgt_px[tk] - fill[tk]) / A_).astype(np.float32))
    cols["floor"].append(floored[tk])
    cols["reason"].append(reason[tk].astype(np.int8))
    cols["bars"].append((i_exit[tk] - i_ent[tk] + 1).astype(np.int16))
    cols["etype"].append(sa["etype"][tk].astype(np.int8))


def _finish(cols):
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    return out


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    u = V.prep_unit(row, tf, st)
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    forig = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    sets = {k: _cols() for k in ("mn", "mz", "on", "oz")}
    errors = []
    sim_s = 0.0
    zsp = np.zeros_like(u.sp)
    for setup in dict.fromkeys(s for s, _, _ in deflist):
        try:
            sig = SS.build(u.frame, tf, setup) if setup.startswith("S") else SI.build(u.frame, tf, setup)
            if len(sig):
                K.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in core.filters_for(tf):
            k = didx[(setup, filt, "M1")]
            sf = core.apply_filter(sig, filt, tf)
            sa = K.signal_arrays(sf)
            t0 = time.perf_counter()
            for zero in (False, True):
                sp = zsp if zero else u.sp
                comm = 0.0 if zero else u.comm
                mr = M.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, sa)
                orr = K.run_arrays(u.o, u.h, u.l, u.c, sp, u.ok, swh, swl, sa, K.EXITS["E1"])
                if not zero:
                    funnel[k, 0], funnel[k, 1] = len(sig), len(sf)
                    funnel[k, 2:] = np.bincount(mr.status, minlength=STATUS_N)
                    forig[k, 0], forig[k, 1] = len(sig), len(sf)
                    forig[k, 2:] = np.bincount(orr.status, minlength=STATUS_N)
                tk, gross, net = M.net_r(mr, comm)
                if len(tk):
                    _add(sets["mz" if zero else "mn"], k, sa, tk, mr.side[tk], mr.fill, mr.exit_px, mr.dist[tk], gross, net, sa["A"][tk], mr.tgt_px,
                         mr.floored, mr.reason, mr.i_ent, mr.i_exit, u.t)
                tk = np.nonzero(orr.status == core.ST_OK)[0]
                if len(tk):
                    dist = orr.dist[tk]
                    g = sa["side"][tk] * (orr.exit_px[tk] - orr.fill[tk]) / dist
                    _add(sets["oz" if zero else "on"], k, sa, tk, sa["side"][tk], orr.fill, orr.exit_px, dist, g, g - comm / dist, sa["A"][tk],
                         orr.tgt_px, orr.floored, orr.reason, orr.i_ent, orr.i_exit, u.t)
            sim_s += time.perf_counter() - t0
    fin = {k: _finish(v) for k, v in sets.items()}
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **fin["mn"])
    np.savez(d / (name + ".mz.npz"), **fin["mz"])
    np.savez(d / (name + ".o.npz"), funnel=forig, **fin["on"])
    np.savez(d / (name + ".oz.npz"), **fin["oz"])
    return {"errors": errors, "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                                       "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "n_entry_fail_bars": int(u.n_fail),
                                       "comm_known": bool(u.known_comm), "n_trades": int(len(fin["mn"]["r"])), "sim_seconds": sim_s},
            "name": name}


def _load(dir_, names, suffix):
    parts = {k: [] for k in TRADE_KEYS + ("inst",)}
    for ii, nm in enumerate(names):
        with np.load(dir_ / (nm + suffix)) as z:
            for k in TRADE_KEYS:
                parts[k].append(z[k])
            parts["inst"].append(np.full(len(z["d"]), ii, np.int32))
    return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}


def compare_worker(task: dict) -> dict:
    """Per cell, definition, kind (original / mirror x net / zero cost) and part (A / B / all): trade count, wins, sum of winning R, losses, sum of losing R,
    sum of R. R of the original is on its own risk, R of the mirror on its own risk."""
    d = cell_dir(task["raw"], task["tf"], task["track"], task["group"])
    bnd = int(task["boundary"])
    rows = []
    for kind, suf in (("original_net", ".o.npz"), ("original_zero", ".oz.npz"), ("mirror_net", ".trades.npz"), ("mirror_zero", ".mz.npz")):
        a = _load(d, task["names"], suf)
        for k, (setup, filt, _) in enumerate(task["defs"]):
            m = a["d"] == k
            r = a["r"][m].astype(np.float64)
            te = a["t_entry"][m]
            for part, pm in (("A", te < bnd), ("B", te >= bnd), ("all", np.ones(len(te), bool))):
                x = r[pm]
                w, ls = x[x > 0], x[x < 0]
                rows.append({"tf": task["tf"], "track": task["track"], "group": task["group"], "setup": setup, "filter": filt, "kind": kind, "part": part,
                             "n": int(len(x)), "n_win": int(len(w)), "sum_win": float(w.sum()), "n_loss": int(len(ls)), "sum_loss": float(ls.sum()),
                             "sum_r": float(x.sum())})
    return {"rows": rows}


def bench_worker(task: dict) -> dict:
    """Random benchmark of part-A passers with the mirror's own stop and target distances (market entries at random bars, side mix of the real
    trades, 64 bars): the stage-3f benchmark with the natural-target exit EM (target distance drawn together with the stop distance)."""
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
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
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, K.EXITS["EM"], ec_k=None, n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
