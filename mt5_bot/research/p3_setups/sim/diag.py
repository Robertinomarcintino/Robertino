# -*- coding: utf-8 -*-
"""Diagnostics of stage 3 (separate logged run; defines no variant, changes no rule, adds nothing to the registry or N).
D2 timing value and D3 anatomy workers; D1 reuses the stage-3 workers with spread = 0 and commission = 0."""
from __future__ import annotations

import numpy as np

from . import core, randbench, stats
from .pipeline import CellRaw, def_arrays

REASONS = ["stop", "target", "time", "breakeven_stop", "trail_stop", "gap_stop"]       # reason codes 1..6


def anat_from_r(r, reason, floor, stop_a=None) -> dict:
    r = np.asarray(r, float)
    n = len(r)
    w, l = r > 0, r < 0
    cnt = np.bincount(np.asarray(reason, np.int64), minlength=7)[1:7] if n else np.zeros(6)
    return {"n": int(n), "n_win": int(w.sum()), "sum_win": float(r[w].sum()), "n_loss": int(l.sum()), "sum_loss": float(r[l].sum()),
            "n_floor": int(np.sum(floor)), "sum_r": float(r.sum()), **{"n_" + k: int(c) for k, c in zip(REASONS, cnt)}}


def agg_to_anat(agg) -> dict:
    return {"n": int(agg[0]), "n_win": int(agg[1]), "sum_win": float(agg[2]), "n_loss": int(agg[3]), "sum_loss": float(agg[4]),
            "n_floor": int(agg[5]), **{"n_" + k: int(agg[6 + q]) for q, k in enumerate(REASONS)}}


def anatomy_worker(task: dict) -> dict:
    """Anatomy of the trades of every filter-none definition with exits E1-E3 in one cell (stage-3 run raw cache)."""
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"])
    allt = cr.trades_all()
    rows = []
    for k, (setup, filt, ex) in enumerate(task["defs"]):
        if filt != "none" or ex == "EN":
            continue
        a = def_arrays(allt, k)
        rows.append({"tf": task["tf"], "track": task["track"], "group": task["group"], "cell": "%s:%s" % (task["track"], task["group"]),
                     "setup": setup, "exit": ex, **anat_from_r(a["r"], a["reason"], a["floor"])})
    return {"rows": rows}


def timing_worker(task: dict) -> dict:
    """Random benchmark (parts A and B) for chosen filter-none definitions of one cell, on the stage-3 cache (real costs)."""
    cr = CellRaw(task["raw"], task["tf"], task["track"], task["group"], task["names"])
    units = cr.units()
    allt = cr.trades_all()
    bnd = int(task["boundary"])
    rows = []
    for p in task["items"]:
        a = def_arrays(allt, p["def_id"])
        ex = core.EXITS[p["exit"]]
        if len(a["r"]) == 0:
            rows.append({"variant_id": p["variant_id"], "note": "no trades"})
            continue
        real = []
        for ii in range(len(units)):
            m = a["inst"] == ii
            tA = a["t_entry"][m] < bnd
            sd = a["side"][m]
            real.append({"nlA": int(((sd > 0) & tA).sum()), "nsA": int(((sd < 0) & tA).sum()),
                         "nlB": int(((sd > 0) & ~tA).sum()), "nsB": int(((sd < 0) & ~tA).sum())})
        rb = randbench.run_benchmark(units, real, a["stop_a"], a["tgt_a"], bnd, ex, n_sets=task["n_sets"], seed_key=(task["cell_id"], p["def_id"]))
        row = randbench.percentile_row(p["obs"], rb)
        row.update({"variant_id": p["variant_id"], "seed": int(randbench.SEED), "note": ""})
        row.update({"rand_" + k: v for k, v in agg_to_anat(rb["agg"]).items()})
        rows.append(row)
    return {"rows": rows}
