# -*- coding: utf-8 -*-
"""Workers of the stage-3f runner (same structure as research/p3_setups/sim/pipeline.py, whose raw-file reader is reused):
phase 1 per instrument (bars via the stage-1 loader, D-034 / D-035; signals of every family; every definition on the stage-3f kernel;
compact trades under raw/), phase 2 per cell (statistics, anatomy), phase 3 per cell and chunk of part-A passers (random benchmark)."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_search import harness as H
from research.p3_search2 import conv as V
from research.p3_setups.sim import core, stats
from research.p3_setups.sim.pipeline import CellRaw, TRADE_KEYS, cell_dir, def_arrays, safe, stats_pf  # noqa: F401

from . import defs, kernel as K, randbench, signals as S

STATUS_N = len(K.STATUS_NAMES)
REASONS = ["stop", "target", "time", "breakeven_stop", "trail_stop", "gap_stop"]


def inst_worker(task: dict) -> dict:
    core.warmup()
    tf, track, group, row = task["tf"], task["track"], task["group"], task["row"]
    d = cell_dir(task["raw"], tf, track, group)
    d.mkdir(parents=True, exist_ok=True)
    name = "%03d_%s" % (task["inst_idx"], safe(row["symbol"]))
    st, _ = C.cost_tables()
    u = V.prep_unit(row, tf, st)
    if task.get("zero_cost"):                     # diagnostic only: spread = 0 and commission = 0, everything else as the main run
        u.sp = np.zeros_like(u.sp)
        u.comm = 0.0
    swh, swl = core.swing_known(u.h, u.l)
    np.savez(d / (name + ".unit.npz"), t=u.t, o=u.o, h=u.h, l=u.l, c=u.c, A=u.A, sp=u.sp, ok=u.ok, swh=swh, swl=swl,
             comm=np.float64(u.comm), known_comm=np.bool_(u.known_comm))
    deflist = task["defs"]
    didx = {x: k for k, x in enumerate(deflist)}
    funnel = np.zeros((len(deflist), 2 + STATUS_N), np.int64)
    cols = {k: [] for k in TRADE_KEYS}
    errors = []
    sim_s, sig_proc, n_runs = 0.0, 0, 0
    setups = list(dict.fromkeys(s for s, _, _ in deflist))
    for setup in setups:
        try:
            sig = S.build(u.frame, tf, setup)
            if len(sig):
                K.signal_arrays(sig)
            ecl = ech = None
            if setup in S.EC_K:
                ecl, ech = K.channel(u.l, u.h, S.EC_K[setup])
        except Exception as e:                        # noqa: BLE001 - recorded, family skipped on this instrument (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": row["symbol"],
                           "error": "signals %s: %s: %s" % (setup, type(e).__name__, e)})
            continue
        for filt in core.filters_for(tf):
            sf = core.apply_filter(sig, filt, tf)
            sa = K.signal_arrays(sf)
            for ex in defs.exits_of(setup):
                k = didx[(setup, filt, ex)]
                t0 = time.perf_counter()
                res = K.run_arrays(u.o, u.h, u.l, u.c, u.sp, u.ok, swh, swl, sa, K.EXITS[ex], ecl, ech)
                sim_s += time.perf_counter() - t0
                sig_proc += len(sf)
                n_runs += 1
                funnel[k, 0], funnel[k, 1] = len(sig), len(sf)
                funnel[k, 2:] = np.bincount(res.status, minlength=STATUS_N)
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
    return {"errors": errors, "info": {"tf": tf, "track": track, "group": group, "symbol": row["symbol"], "inst_idx": task["inst_idx"],
                                       "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
                                       "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm),
                                       "n_trades": int(len(out["r"])), "sim_seconds": sim_s, "signals_processed": int(sig_proc),
                                       "definition_runs": int(n_runs)},
            "name": name}


def anatomy_rows(a: dict, bnd: int, head: dict) -> list:
    """Per definition x part (A, B, all): trade count, wins / losses and their sums of R, long / short counts, exit-reason counts."""
    rows = []
    pm = {"A": a["t_entry"] < bnd, "B": a["t_entry"] >= bnd, "all": np.ones(len(a["t_entry"]), bool)}
    for part, m in pm.items():
        r = a["r"][m]
        rs = a["reason"][m]
        row = {**head, "part": part, "n": int(m.sum()), "n_long": int((a["side"][m] > 0).sum()), "n_short": int((a["side"][m] < 0).sum()),
               "n_win": int((r > 0).sum()), "sum_win": float(r[r > 0].sum()), "n_loss": int((r < 0).sum()),
               "sum_loss": float(r[r < 0].sum()), "sum_r": float(r.sum()), "n_floor": int(a["floor"][m].sum()),
               "mean_bars": float(a["bars"][m].mean()) if m.any() else np.nan}
        cnt = np.bincount(rs.astype(np.int64), minlength=len(core.REASON_NAMES)) if len(rs) else np.zeros(len(core.REASON_NAMES), np.int64)
        for q, nm in enumerate(REASONS, start=1):
            row["n_" + nm] = int(cnt[q])
        rows.append(row)
    return rows


def cell_stats_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    deflist = task["defs"]
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, anat = [], [], [], []
    for k, (setup, filt, ex) in enumerate(deflist):
        a = def_arrays(allt, k)
        vid = defs.variant_id(setup, filt, ex, tf, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": setup, "filter": filt, "exit": ex, "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(K.STATUS_NAMES)}})
        anat += anatomy_rows(a, bnd, head)
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "anat": anat,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_worker(task: dict) -> dict:
    tf, track, group = task["tf"], task["track"], task["group"]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["passers"]:
        k = p["def_id"]
        a = def_arrays(allt, k)
        ex = K.EXITS[p["exit"]]
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, ex, ec_k=S.EC_K.get(p["setup"]), n_sets=task["n_sets"],
                                     seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
