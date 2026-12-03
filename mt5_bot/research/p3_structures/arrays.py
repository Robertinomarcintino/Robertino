# -*- coding: utf-8 -*-
"""Per-instrument arrays for the structures. Everything here is causal: element ``i`` of an "at close" array uses bars <= i;
element ``j`` of a level array (``O``, ``Ad``) is the value at the CLOSE OF BAR j-1 (the convention of research/p3_levels).
Nothing here reads a result."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_levels import levels as L  # noqa: E402
from research.p3_setups import signals as SIG  # noqa: E402
from sim.features import atr_wilder  # noqa: E402

ORIGINS = ("O1", "O2", "O3", "O4")
ORIGIN_TEXT = {"O1": "EMA200 of H1", "O2": "VWAP of the week (tick volume)", "O3": "5-day volume node (s3d family 7)",
               "O4": "SMA20 of server days"}


def rolling_max(x, n):
    return pd.Series(x).rolling(n, min_periods=n).max().to_numpy()


def rolling_min(x, n):
    return pd.Series(x).rolling(n, min_periods=n).min().to_numpy()


class UA:
    """Arrays of one unit (numpy) plus lazily built per-structure arrays."""

    def __init__(self, unit, tf):
        self.unit, self.tf = unit, tf
        self.name = unit.symbol
        self.n = len(unit.t)
        self.t, self.o, self.h, self.l, self.c = unit.t, unit.o, unit.h, unit.l, unit.c
        self.sp = unit.sp
        self.ok = np.asarray(unit.ok, bool)
        self.A = np.asarray(unit.A, np.float64)
        self._m = {}

    def memo(self, key, fn):
        if key not in self._m:
            self._m[key] = fn()
        return self._m[key]

    # --- Q1
    def hour(self):
        return self.memo("hour", lambda: ((self.t // 3600) % 24).astype(np.int64))

    def tc(self):
        """TC condition at the close of bar i: high-low range of the last 12 bars (i-11..i) <= 1.5 A_i."""
        def f():
            rng = rolling_max(self.h, 12) - rolling_min(self.l, 12)
            with np.errstate(invalid="ignore"):
                return np.isfinite(rng) & np.isfinite(self.A) & (rng <= 1.5 * self.A)
        return self.memo("tc", f)

    # --- Q2
    def hh(self, n):
        return self.memo(("hh", n), lambda: rolling_max(self.h, n))

    def ll(self, n):
        return self.memo(("ll", n), lambda: rolling_min(self.l, n))

    def s13(self):
        """{i_sig: (side, structural stop, A at the signal bar)} of S13 (trend pullback, no filter), first row of a bar."""
        def f():
            sg = SIG.build(self.unit.frame, self.tf, "S13")
            out = {}
            for r in sg.itertuples(index=False):
                out.setdefault(int(r.i_sig), (int(r.side), float(r.stop_price), float(r.A)))
            return out
        return self.memo("s13", f)

    # --- Q3
    def q3(self):
        """dict: O1..O4 (origin at the previous bar's close), Ad (daily ATR(20) at the previous completed day)."""
        def f():
            P = L.Prep.from_frame(self.unit.frame, self.tf)
            out = {}
            out["O1"] = L.shift1(L.ema(P.c, 200))
            out["O2"] = np.asarray(L.family_vwap(P)["VWAP_week"][0], np.float64)
            Dn = P.daily()          # volume node: the plain-python body of levels._nodes_by_day (identical values, checked on real bars); the compiled
            # copy was seen returning wrong values in a process that had run other tests (see findings, decision 23)
            n5 = L._nodes_by_day.py_func(P.tp, P.v, Dn["first"].astype(np.int64), Dn["datr"], L.NODE_BIN_ATR)[1]
            out["O3"] = np.asarray(n5[Dn["gid"]], np.float64)
            H24 = P.htf(24)
            out["O4"] = H24.map(L.sma(H24.c, 20))
            D = P.daily()
            out["Ad"] = L.prev_group(D["gid"], D["datr"], 1)
            return out
        return self.memo("q3", f)


def lists(*arrs):
    return tuple(a.tolist() for a in arrs)
