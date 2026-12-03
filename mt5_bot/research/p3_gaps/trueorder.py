# -*- coding: utf-8 -*-
"""What H1 says about the true order on D1 bars where the FADE target and the stop were both reachable (descriptive, part A only, not counted, no spread).
D1 geometry as in the rule: entry at the D1 open, FADE target = previous close, stop 1 A beyond the open. The H1 bars of the same server day are walked in order."""
from __future__ import annotations

import numpy as np
import pandas as pd

from research.p3_gaps import gaps as G
from research.p3_gaps import gapmap as GM


def true_order(d1: pd.DataFrame, h1_t, h1_o, h1_h, h1_l, symbol: str, elig: pd.DataFrame, boundary: int) -> pd.DataFrame:
    d1 = GM.cut_frame(d1, boundary)
    n1 = int(np.searchsorted(h1_t, boundary, side="left"))
    t1, h1h, h1l = h1_t[:n1], h1_h[:n1], h1_l[:n1]
    GM.assert_part_a(t1, boundary, "H1 series of %s" % symbol)
    t = d1["time"].to_numpy(np.int64)
    o, h, l, c = (d1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    ok, _ = G.eligible_mask(t, symbol, elig)
    A = G.atr14(h, l, c)
    e50, e200 = G.emas(c)
    ga = G.gap_arrays(o, h, l, c, A, e50, e200)
    rows = []
    for j in np.nonzero((ga["dir"] != 0) & (ga["band"] >= 1) & ok & (np.arange(len(c)) >= 7))[0]:
        gd, a, cp = int(ga["dir"][j]), float(ga["A_prev"][j]), float(ga["c_prev"][j])
        side = -gd                                                    # FADE
        stop = o[j] - side * a
        tgt = cp
        hit_s = (l[j] <= stop) if side > 0 else (h[j] >= stop)
        hit_t = (h[j] >= tgt) if side > 0 else (l[j] <= tgt)
        if not (hit_s and hit_t):
            continue
        lo, hi = np.searchsorted(t1, t[j], side="left"), np.searchsorted(t1, t[j] + 86400, side="left")
        first = "no H1 data"
        if hi - lo >= 4:
            first = "neither"
            for q in range(lo, hi):
                ts = (h1l[q] <= stop) if side > 0 else (h1h[q] >= stop)
                tt = (h1h[q] >= tgt) if side > 0 else (h1l[q] <= tgt)
                if ts and tt:
                    first = "same H1 bar"
                    break
                if tt:
                    first = "target first"
                    break
                if ts:
                    first = "stop first"
                    break
        rows.append({"symbol": symbol, "t": int(t[j]), "band": int(ga["band"][j]), "first": first})
    return pd.DataFrame(rows, columns=["symbol", "t", "band", "first"])
