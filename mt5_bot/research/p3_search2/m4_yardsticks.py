# -*- coding: utf-8 -*-
"""M4 yardsticks Y1-Y4 as in batch 1 (research/p3_atlas/y_yardsticks.py: same masks, same exits, 1,000 random sets, seed
20261203) with stage-1 unit loading (D-034) and D-035 spreads, on the stage-1 cell list. The batch-1 table layout is
kept; the part split is added: trades by ENTRY time against the cell boundary (A before, B at or after)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_atlas import common as C
from research.p3_atlas import y_yardsticks as Y
from research.p3_search import mining as M
from research.p3_search2 import conv as V
from sim import screen
from sim.outcomes import ExitRule, simulate_outcomes

SEED = Y.SEED
N_RES = Y.N_RES
LEGS = ("both", "long", "short")


def unit_items(u: V.Unit):
    A = u.A
    ocs = {}
    for tb in (32, 8):
        os_ = simulate_outcomes(u.o, u.h, u.l, u.c, A, u.sp, ExitRule(2.0, tb, name="Y%d" % tb), u.comm, None, u.t, u.symbol)
        if u.tf == "H1":
            skip = np.zeros(len(u.t), bool)
            skip[:-1] = ~u.ok[1:]
            for oc in (os_.long, os_.short):
                oc.r[skip] = np.nan
                oc.bars_held[skip] = np.nan
        ocs[tb] = os_
    return ocs, Y.masks(u.frame, C.STEP[u.tf])


def part_row(y, tf, tr, g, leg, part, trades: pd.DataFrame) -> dict:
    s = V.trade_stats(trades["r"].to_numpy(), M.week_index(trades["entry_time"].to_numpy(np.int64)),
                      trades["symbol"].to_numpy()) if len(trades) else V.trade_stats([], [], [])
    return {"yardstick": y, "tf": tf, "track": tr, "group": g, "leg": leg, "part": part, **s}


def worker(task: dict) -> dict:
    cell = task["cell"]
    tf, tr, g = cell["tf"], cell["track"], cell["group"]
    units, errors, bnd, how, share = V.prep_cell(cell, task.get("limit", 0))
    if not units:
        return {"errors": errors, "rows": [], "parts": [], "info": None}
    data = {u.symbol: (u,) + unit_items(u) for u in units}
    rows, parts = [], []
    for y, (_d, tb) in Y.DEFS.items():
        both, lng, sht = {}, {}, {}
        for sym, (u, ocs, mk) in data.items():
            ml, ms = mk[y]
            oc = ocs[tb]
            both[sym], lng[sym], sht[sym] = (oc, ml, ms), (oc, ml, None), (oc, None, ms)
        for leg, items in (("both", both), ("long", lng), ("short", sht)):
            gr = screen.screen_group(items, n_resamples=N_RES, seed=SEED)
            rows.append(Y._row(y, tr, g, tf, leg, gr, len(items)))
            tr_ = gr.trades
            et = tr_["entry_time"].to_numpy(np.int64) if len(tr_) else np.zeros(0, np.int64)
            parts.append(part_row(y, tf, tr, g, leg, "A", tr_[et < bnd]))
            parts.append(part_row(y, tf, tr, g, leg, "B", tr_[et >= bnd]))
    info = {"tf": tf, "track": tr, "group": g, "n_instruments": len(units), "boundary_epoch": bnd, "boundary_rule": how,
            "share_bars_before_fixed_date": share, "n_entry_fail_bars": int(sum(u.n_fail for u in units)),
            "n_spread_only": int(sum(not u.known_comm for u in units)),
            "t_first": int(min(u.t[0] for u in units)), "t_last": int(max(u.t[-1] for u in units))}
    return {"errors": errors, "rows": rows, "parts": parts, "info": info}
