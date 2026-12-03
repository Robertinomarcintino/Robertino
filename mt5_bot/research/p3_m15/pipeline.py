# -*- coding: utf-8 -*-
"""Phase 2 and 3 workers of the M15 runs: the stage-3f workers with the M15 definition tables (per-cell statistics, benchmark)."""
from __future__ import annotations

import numpy as np

from research.p3_atlas import common as C  # noqa: F401
from research.p3_indicators import kernel as K, randbench, signals as SI
from research.p3_indicators.pipeline import anatomy_rows
from research.p3_search import harness as H
from research.p3_setups.sim import stats
from research.p3_setups.sim.pipeline import CellRaw, def_arrays, stats_pf

from . import lib, orb

PARTS = {"lib": {"variant_id": lib.variant_id, "status": K.STATUS_NAMES}, "orb": {"variant_id": orb.variant_id, "status": orb.STATUS_NAMES}}


def cell_stats_worker(task: dict) -> dict:
    tf, track, group, part = "M15", task["track"], task["group"], task["part"]
    P = PARTS[part]
    cr = CellRaw(task["raw"], tf, track, group, task["names"])
    bnd, share, how = H.cell_boundary(track, cr.times())
    allt = cr.trades_all()
    cell = "%s:%s" % (track, group)
    rows, reg, funnel_rows, anat = [], [], [], []
    for k, (setup, filt, ex) in enumerate(task["defs"]):
        a = def_arrays(allt, k)
        vid = P["variant_id"](setup, filt, ex, track, group)
        head = {"tf": tf, "track": track, "group": group, "cell": cell, "setup": setup, "filter": filt, "exit": ex, "variant_id": vid}
        for r in stats.definition_rows(a, bnd):
            rows.append({**head, **r})
        rr = a["r"]
        reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan,
                    "profit_factor": stats_pf(rr), "reward_risk": stats.reward_risk(rr)})
        f = allt["funnel"][k]
        funnel_rows.append({**head, "signals_before_filter": int(f[0]), "signals_after_filter": int(f[1]),
                            **{"n_" + nm: int(f[2 + q]) for q, nm in enumerate(P["status"])}})
        anat += anatomy_rows(a, bnd, head)
    return {"rows": rows, "reg": reg, "funnel": funnel_rows, "anat": anat,
            "info": {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(task["names"]),
                     "boundary_epoch": int(bnd), "boundary_rule": how, "share_bars_before_fixed_date": share,
                     "t_first": int(min(t[0] for t in cr.times())), "t_last": int(max(t[-1] for t in cr.times()))}}


def bench_worker(task: dict) -> dict:
    """Random benchmark of part-A passers (500 sets): the stage-3f routine. ED passers use ``bench_worker_ed``."""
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
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, K.EXITS[p["exit"]], ec_k=SI.EC_K.get(p["setup"]),
                                     n_sets=task["n_sets"], seed_key=(task["cell_id"], k))
        row = randbench.percentile_row(p["obs"], rb)
        row["variant_id"] = p["variant_id"]
        row["seed"] = int(randbench.SEED)
        rows.append(row)
    return {"rows": rows}
