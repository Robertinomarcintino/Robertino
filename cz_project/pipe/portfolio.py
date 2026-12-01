"""Universe portfolio (PREREG 9): one shared curve in R.  Trades are admitted in entry-time order (ties:
symbol, then unit); an open unit counts 1R of risk; a trade is skipped when 6 units are already open
(max concurrent open risk 6R-equivalent) or its instrument already has 3 open units.  A pyramid unit
(unit > 1) whose position's first unit was skipped is skipped too.  Skipped trades are counted.
Admission depends only on timing, so every cost variant reuses the same admitted set."""
from __future__ import annotations

import heapq

import numpy as np
import pandas as pd

from . import metrics

MAX_OPEN_R = 6
MAX_UNITS_PER_INSTRUMENT = 3


def admit(symbol, entry_ts, exit_ts, unit, max_open=MAX_OPEN_R, max_units=MAX_UNITS_PER_INSTRUMENT):
    """-> boolean admitted mask (original order).  symbol: array of str."""
    n = len(entry_ts)
    ok = np.zeros(n, bool)
    if n == 0:
        return ok
    _, code = np.unique(np.asarray(symbol).astype(str), return_inverse=True)   # sorted alphabetically
    order = np.lexsort((exit_ts, unit, code, entry_ts))
    heap, cnt, total = [], {}, 0
    skipped_pos = {}
    for i in order:
        t = entry_ts[i]
        while heap and heap[0][0] <= t:
            _, c = heapq.heappop(heap)
            cnt[c] -= 1
            total -= 1
        c = code[i]
        if unit[i] > 1 and skipped_pos.get(c, False):
            continue
        if unit[i] <= 1:
            skipped_pos[c] = False
        if total >= max_open or cnt.get(c, 0) >= max_units:
            if unit[i] <= 1:
                skipped_pos[c] = True
            continue
        ok[i] = True
        cnt[c] = cnt.get(c, 0) + 1
        total += 1
        heapq.heappush(heap, (exit_ts[i], c))
    return ok


def run(df: pd.DataFrame, w0: int, w1: int, rcol="r0", max_open=MAX_OPEN_R, max_units=MAX_UNITS_PER_INSTRUMENT,
        mask=None):
    """df needs symbol, entry_ts, exit_ts, unit, and the R column.  -> (metrics dict, admitted mask)"""
    if mask is None:
        mask = admit(df["symbol"].to_numpy(), df["entry_ts"].to_numpy(), df["exit_ts"].to_numpy(),
                     df["unit"].to_numpy(), max_open, max_units)
    a = df[mask]
    m = metrics.compute(a["exit_ts"].to_numpy(), a[rcol].to_numpy(), w0, w1)
    m["trades"] = int(mask.sum())
    m["skipped_cap"] = int((~mask).sum())
    m["net_r_over_dd"] = m["net_r"] / m["max_dd_r"] if m["max_dd_r"] and m["max_dd_r"] > 0 else float("nan")
    return m, mask
