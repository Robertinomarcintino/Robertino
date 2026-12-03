# -*- coding: utf-8 -*-
"""Q6 workers (programme v1.17 s3m): S1-S13 (stage-3 kernel) and I1-I16 (stage-3f kernel) with all their exits, filters none and trend, signals
allowed only when the signal bar opens inside a UTC window. The signal modules, kernels, costs and statistics are the published ones, called
as in ``research/p3_m15/lib.py`` (M15) and ``research/p3_indicators/pipeline.py`` / ``research/p3_setups/sim/pipeline.py`` (H1); the only
new step is ``windows.window_signals`` applied to the signal list after the trend filter, i.e. where the session filter acts."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_indicators import defs as IDEFS, kernel as K, randbench as RB, signals as SI
from research.p3_m15 import common as M, lib as M15LIB
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups import signals as SS
from research.p3_setups.sim import core, defs as SDEFS, stats
from research.p3_setups.sim.pipeline import CellRaw, TRADE_KEYS, cell_dir, def_arrays, safe, stats_pf
from research.p3_indicators.pipeline import anatomy_rows

from . import windows as W

FILTERS = ("none", "trend")                       # trend_session is not part of Q6
WINDOW_NAMES = tuple(W.WINDOWS)
STATUS_N = len(K.STATUS_NAMES)
S_SETUPS = SS.SETUPS
I_SETUPS = SI.SETUPS
NAMES = {**SDEFS.SETUP_NAMES, **SI.NAMES}


def applicable(setup: str, group: str) -> bool:
    """Same applicability as the H1 library (S7, S8 and S10 are written for H1 and run on M15 as written, as in s3k)."""
    return SS.applicable(setup, "H1", group) if setup in S_SETUPS else True


def exits_of(setup: str) -> tuple:
    return SDEFS.exits_of(setup) if setup in S_SETUPS else IDEFS.exits_of(setup)


def definitions(setups, windows=WINDOW_NAMES) -> list:
    """[(setup, filter, window, exit)]: the index is the definition id inside one cell."""
    return [(s, f, w, e) for s in setups for f in FILTERS for w in windows for e in exits_of(s)]


def variant_id(setup, filt, win, ex, tf, track, group) -> str:
    return "%s-%s-%s-%s-%s-%s:%s" % (setup, filt, win, ex, tf, track, group)


def prep_unit(row: dict, tf: str, st):
    """H1: the stage-1 / stage-3 loader path (D-034, D-046 asserted); M15: the s3k loader path (DT-006 start rule, D-046)."""
    u = V.prep_unit(row, "H1", st) if tf == "H1" else M.prep_unit_m15(row, st)
    assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s %s" % (row["symbol"], tf)
    return u


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    u = prep_unit(row, tf, st)
    if task.get("zero_cost"):                     # zero-cost pass: spread 0 and commission 0, everything else identical
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    up = dn = None
    if tf == "M15":
        up, dn = M.h1_trend_arrays(M.load_h1(row["file_name"]), u.t)
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    masks = {w: W.bar_mask(u.t, w) for w in WINDOW_NAMES}
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 3 + STATUS_N), np.int64)     # signals before filter, after trend filter, after window, status counts
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    for setup in dict.fromkeys(s for s, _, _, _ in deflist):
        try:
            mod = SS if setup in S_SETUPS else SI
            sig = mod.build(u.frame, "H1", setup)
            if tf == "M15":
                sig = M15LIB.with_h1_trend(sig, up, dn)
            ecl = ech = None
            if setup in I_SETUPS and setup in SI.EC_K:
                ecl, ech = K.channel(u.l, u.h, SI.EC_K[setup])
            if len(sig):
                K.signal_arrays(sig)
        except Exception as e:                        # noqa: BLE001 - recorded, setup skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                           "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in FILTERS:
            s_trend = core.apply_filter(sig, filt, "H1")
            for win in WINDOW_NAMES:
                sf = W.window_signals(s_trend, masks[win])
                sa = K.signal_arrays(sf)
                for ex in exits_of(setup):
                    k = didx[(setup, filt, win, ex)]
                    t0 = time.perf_counter()
                    if setup in S_SETUPS:
                        res = core.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, core.signal_arrays(sf), core.EXITS[ex])
                    else:
                        res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, K.EXITS[ex], ecl, ech)
                    sim_s += time.perf_counter() - t0
                    sig_proc += len(sf)
                    n_runs += 1
                    funnel[k, 0], funnel[k, 1], funnel[k, 2] = len(sig), len(s_trend), len(sf)
                    funnel[k, 3:] = np.bincount(res.status, minlength=STATUS_N)
                    tk = np.nonzero(res.status == core.ST_OK)[0]
                    if not len(tk):
                        continue
                    s_ = sa["side"][tk]
                    dist = res.dist[tk]
                    gross = s_ * (res.exit_px[tk] - res.fill[tk]) / dist
                    A_ = sa["A"][tk]
                    cols["d"].append(np.full(len(tk), k, np.int16))
                    cols["side"].append(s_.astype(np.int8))
                    cols["i_entry"].append(res.i_ent[tk].astype(np.int32))
                    cols["t_entry"].append(u.t[res.i_ent[tk]])
                    cols["t_exit"].append(u.t[res.i_exit[tk]])
                    cols["r"].append(gross - u.comm / dist)
                    cols["r_gross"].append(gross.astype(np.float32))
                    cols["stop_a"].append((dist / A_).astype(np.float32))
                    cols["tgt_a"].append((np.abs(res.tgt_px[tk] - res.fill[tk]) / A_).astype(np.float32))
                    cols["floor"].append(res.floored[tk])
                    cols["reason"].append(res.reason[tk].astype(np.int8))
                    cols["bars"].append((res.i_exit[tk] - res.i_ent[tk] + 1).astype(np.int16))
                    cols["etype"].append(sa["etype"][tk].astype(np.int8))
    out = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in cols.items()}
    out["d"] = out["d"].astype(np.int16)
    np.savez(d / (name + ".trades.npz"), funnel=funnel, **out)
    return {"errors": errors, "name": name,
            "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"], "n_bars": int(len(u.t)),
                     "t_first": int(u.t[0]), "t_last": int(u.t[-1]), "first_year": int(row.get("first_year", 0)),
                     "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm), "n_trades": int(len(out["r"])),
                     "sim_seconds": sim_s, "signals_processed": int(sig_proc), "definition_runs": int(n_runs),
                     "broken_bar_rule": str(u.frame.attrs.get("broken_bar_rule"))}}


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, anat = [], [], [], []
    for k, (setup, filt, win, ex) in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = variant_id(setup, filt, win, ex, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": setup, "filter": filt, "exit": ex, "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "window": win, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "window": win, "signals_before_filter": int(f[0]), "signals_after_trend": int(f[1]), "signals_after_window": int(f[2]),
                            **{"n_" + nm: int(f[3 + q]) for q, nm in enumerate(K.STATUS_NAMES)}})
        anat += [{**x, "window": win} for x in anatomy_rows(a, bnd, head)]
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "anat": anat,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def window_pools(t, ok, A, boundary, window):
    """Pools of the random entries: ``randbench.eligible_pools`` restricted to entry bars j whose SIGNAL bar j-1 opens inside the window
    (the same bar the definition's signals are tested on)."""
    pA, pB = RB.eligible_pools_unwindowed(t, ok, A, boundary)
    m = W.bar_mask(t, window)
    return pA[m[pA - 1]].astype(np.int64), pB[m[pB - 1]].astype(np.int64)


_ORIG_POOLS = RB.eligible_pools
RB.eligible_pools_unwindowed = _ORIG_POOLS


def bench_worker(task: dict) -> dict:
    """Random benchmark of part-A passers (500 sets) with the stage-3f routine; the entry pool of each random set is limited to the
    definition's window. Everything else (stop-distance pool, sides, exits, costs, seeds) as in s3k."""
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"])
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
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        RB.eligible_pools = lambda t, ok, A, boundary, _w=p["window"]: window_pools(t, ok, A, boundary, _w)
        try:
            rb = RB.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, K.EXITS[p["exit"]], ec_k=SI.EC_K.get(p["setup"]),
                                  n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        finally:
            RB.eligible_pools = _ORIG_POOLS
        row = RB.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(RB.SEED)
        rows.append(row)
    return {"rows": rows}
