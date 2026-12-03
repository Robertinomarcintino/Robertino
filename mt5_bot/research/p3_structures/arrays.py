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
from research.p3_setups.signals import api as SIGAPI  # noqa: E402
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

    # --- Q5 / Q7 (programme v1.17 s3m): swings, break of structure (BOS), higher-timeframe trend; all "at the close of bar i"
    def q5(self):
        """dict of arrays of length n, element i = what is known at the CLOSE of bar i:
        ``SH`` / ``SL`` latest known swing high / low price (a swing at bar j is known at bar j+3: 7 bars, 3 each side, s3c), NaN before the first;
        ``newH`` / ``newL`` the swing high / low that becomes known at bar i (the one of bar i-3), else NaN;
        ``bos_up`` close above the latest known swing high that was not broken before (each swing breaks at most once; a newer swing replaces the older one);
        ``bos_dn`` the mirror; ``trend_up`` / ``trend_dn`` the s3c higher-timeframe trend filter (last completed higher bar only).
        The swing arrays of the signal module use bars up to j+3 for element j; here element j is read only from bar j+3 on."""
        def f():
            sh, sl, _ = SIG.swings(self.unit.frame)
            n, c = self.n, np.asarray(self.c, np.float64)
            SH, SL = np.full(n, np.nan), np.full(n, np.nan)
            newH, newL = np.full(n, np.nan), np.full(n, np.nan)
            up, dn = np.zeros(n, bool), np.zeros(n, bool)
            curH = curL = float("nan")
            usedH = usedL = True
            shl, sll, cl = sh.tolist(), sl.tolist(), c.tolist()
            for i in range(n):
                j = i - 3
                if j >= 0:
                    v = shl[j]
                    if v == v:
                        curH, usedH = v, False
                        newH[i] = v
                    v = sll[j]
                    if v == v:
                        curL, usedL = v, False
                        newL[i] = v
                ci = cl[i]
                if not usedH and ci > curH:
                    up[i], usedH = True, True
                if not usedL and ci < curL:
                    dn[i], usedL = True, True
                SH[i], SL[i] = curH, curL
            x = SIGAPI._inputs_cached(self.unit.frame, self.tf)
            return {"SH": SH, "SL": SL, "newH": newH, "newL": newL, "bos_up": up, "bos_dn": dn,
                    "trend_up": np.asarray(x.trend_long, bool).copy(), "trend_dn": np.asarray(x.trend_short, bool).copy()}
        return self.memo("q5", f)


def lists(*arrs):
    return tuple(a.tolist() for a in arrs)
