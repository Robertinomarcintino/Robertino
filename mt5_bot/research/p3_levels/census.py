# -*- coding: utf-8 -*-
"""Cell worker of the level census: loads the unit bars through the stage-1 loader (harness.load_unit,
D-034 rules), computes every level family, runs events and outcomes, and accumulates weekly sums.
Part 1 = main census (programme 3d); part 2 = zones and volume (3d, v1.8)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_levels import events as E  # noqa: E402
from research.p3_levels import levels as Lv  # noqa: E402

WEEKS = 2720                        # ISO-week slots from 1970-01-01 (Mon-start) to the end of 2021
ASSET_CLASS = {"fx_major_minor": "fx", "fx_cross": "fx", "fx_exotic": "fx", "index": "index",
               "commodity": "commodity", "crypto": "crypto"}


def asset_class(group):
    return ASSET_CLASS.get(group, "shares_etf")


def week_index(t):
    return (np.asarray(t, dtype=np.int64) // 86400 + 3) // 7


def unit_arrays(P):
    """(trend, week slot, half) per bar. half 1 = second half of the unit's history by calendar time."""
    wk = week_index(P.t)
    assert wk.max() < WEEKS, "week slot overflow"
    mid = (int(P.t[0]) + int(P.t[-1])) / 2.0
    half = (P.t >= mid).astype(np.int64)
    return Lv.trend_series(P), wk.astype(np.int64), half


def accumulators(part, T):
    if part == 1:
        return {"w": np.zeros((T, 2, 2, 2, WEEKS, 12)), "t": np.zeros((T, 2, 2, 3, 2, 12))}
    return {"zw": np.zeros((3, T, 2, 2, 2, WEEKS, 12)), "zt": np.zeros((3, T, 2, 2, 3, 2, 12)),
            "vw": np.zeros((T, 2, len(E.SPLITS), 2, 2, WEEKS, E.P2_LEN)),
            "hist": np.zeros((T, 2, 2, E.OVS_BINS))}


def process_unit(P, names, acc, part, counts):
    trend, wk, half = unit_arrays(P)
    vr = E.volume_ratio(P.v) if part == 2 else None
    for _, fam in Lv.FAMILIES:
        for tname, series in fam(P).items():
            ti = names.index(tname)
            for L in series:
                if part == 1:
                    ne = E.census_series(P, L, trend, wk, half, acc["w"][ti], acc["t"][ti])
                else:
                    for zi, w in enumerate(E.ZONE_WIDTHS):
                        E.census_series_zone(P, L, trend, wk, half, acc["zw"][zi][ti], acc["zt"][zi][ti], w)
                    ne = E.census_series_p2(P, L, vr, wk, half, acc["vw"][ti], acc["hist"][ti])
                counts[ti, 0] += ne[0]
                counts[ti, 1] += ne[1]


def cell_units(tf, track, group, limit=0):
    """Instrument rows of a stage-1 cell (same selection and D-034 exclusions as stage 1)."""
    from research.p3_atlas import common as C
    g = C.universe_table()
    for tr, grp, d in C.active_groups(g, tf):
        if tr == track and grp == group:
            rows = d.to_dict("records")
            syms = {r["symbol"] for r in rows}
            rows = [r for r in rows if not (r["symbol"].endswith("-24") and r["symbol"][:-3] in syms)]
            return rows[:limit] if limit else rows
    return []


def run_cell(task):
    from research.p3_search import harness as H
    t0 = time.time()
    tf, track, group, part = task["tf"], task["track"], task["group"], task["part"]
    names = Lv.all_type_names()
    acc = accumulators(part, len(names))
    counts = np.zeros((len(names), 2))
    used, skipped = [], []
    tmin, tmax, nbars = None, None, 0
    for r in cell_units(tf, track, group, task.get("limit", 0)):
        try:
            u = H.load_unit(r["file_name"], tf)
            if len(u) < 50:
                raise ValueError("fewer than 50 bars")
        except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
            skipped.append({"symbol": r["symbol"], "error": "%s: %s" % (type(e).__name__, e)})
            continue
        P = Lv.Prep.from_frame(u, tf)
        process_unit(P, names, acc, part, counts)
        used.append(r["symbol"])
        nbars += P.n
        tmin = int(P.t[0]) if tmin is None else min(tmin, int(P.t[0]))
        tmax = int(P.t[-1]) if tmax is None else max(tmax, int(P.t[-1]))
    out = Path(task["workdir"])
    out.mkdir(parents=True, exist_ok=True)
    stem = "%s_%s_%s_p%d" % (tf, track, group, part)
    np.savez_compressed(out / (stem + ".npz"), counts=counts, **acc)
    info = {"tf": tf, "track": track, "group": group, "part": part, "n_instruments": len(used),
            "instruments": used, "skipped": skipped, "n_bars": nbars, "t_min": tmin, "t_max": tmax,
            "seconds": round(time.time() - t0, 1)}
    (out / (stem + ".json")).write_text(json.dumps(info, indent=1), encoding="utf-8")
    return info
