# -*- coding: utf-8 -*-
"""Base signals of section 3h (programme v1.10): all of S1-S13 (s3c) and I1-I16 (s3f), filter none, merged into ONE signal table per
instrument, plus the two counts of H1, *agree* and *levels*, both known at the signal bar (no look-ahead, see tests)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

_MT5 = str(Path(__file__).resolve().parents[2])
if _MT5 not in sys.path:
    sys.path.insert(0, _MT5)

from research.p3_indicators import signals as SI  # noqa: E402
from research.p3_levels import levels as LV  # noqa: E402
from research.p3_setups import signals as SS  # noqa: E402

SETUPS = list(SS.SETUPS) + list(SI.SETUPS)                     # setup number = position in this list, 1-based (S1..S13, I1..I16)
SNO = {s: k + 1 for k, s in enumerate(SETUPS)}
NSET = len(SETUPS)
COLS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "cancel_level", "cancel_side", "natural_target", "A",
        "trend_ok", "session_ok", "uses_entry_open", "setup", "sdist_a", "oco", "sno"]
AGREE_WINDOW = 3                  # the signal bar and the 3 bars before it
LEVEL_TOL_A = 0.25
LEVEL_CLASSES = ("1", "2", "3", "4", "5", "6", "7")     # families of s3d that count (family 8 and the arbitrary lines do not)


def merged_signals(frame: pd.DataFrame, tf: str, group: str, errors: list | None = None, exclude=()) -> pd.DataFrame:
    """All base signals of one instrument, sorted by (i_sig, setup number, side long first). Setups that are not defined for the
    cell (S7, S8, S10 rules of s3c) are absent. A setup that raises is left out and recorded in ``errors`` (rule 7)."""
    parts = []
    for s in SETUPS:
        if s in exclude:
            continue
        try:
            if s.startswith("S"):
                if not SS.applicable(s, tf, group):
                    continue
                sig = SS.build(frame, tf, s)
                sig = sig.assign(sdist_a=np.nan, oco=0)
            else:
                sig = SI.build(frame, tf, s)
        except Exception as e:                        # noqa: BLE001
            if errors is not None:
                errors.append("signals %s: %s: %s" % (s, type(e).__name__, e))
            continue
        if len(sig):
            parts.append(sig.assign(sno=SNO[s])[COLS])
    if not parts:
        return pd.DataFrame({k: [] for k in COLS})
    return order_signals(pd.concat(parts, ignore_index=True))


def order_signals(sig: pd.DataFrame) -> pd.DataFrame:
    """The one-position rule of the kernel takes signals in table order, so the order IS the rule: by signal bar, then lower setup
    number first at the same bar, then long before short; oco flags re-derived."""
    out = sig.sort_values(["i_sig", "sno", "side"], ascending=[True, True, False], kind="stable").reset_index(drop=True)
    out["side"] = out["side"].astype(np.int8)
    out["cancel_side"] = out["cancel_side"].astype(np.int8)
    out["sno"] = out["sno"].astype(np.int16)
    out["oco"] = out["oco"].astype(np.int64)
    return fix_oco(out)


def fix_oco(sig: pd.DataFrame) -> pd.DataFrame:
    """oco = 1 only for the two rows of a real pair: adjacent, same bar, same setup, opposite sides, both flagged by their family.
    (In a merged table a lone stop row must never be paired with the stop row of another setup; call again after any row removal.)"""
    out = sig.copy()
    m = len(out)
    flag = np.zeros(m, bool)
    if m > 1:
        o = out["oco"].to_numpy() == 1
        i, s, d = out["i_sig"].to_numpy(), out["sno"].to_numpy(), out["side"].to_numpy()
        pair = (i[1:] == i[:-1]) & (s[1:] == s[:-1]) & (d[1:] != d[:-1]) & o[1:] & o[:-1]
        flag[:-1] |= pair
        flag[1:] |= pair
    out["oco"] = flag.astype(np.int64)
    return out


# ------------------------------------------------------------------------------------------ agree
def agree_counts(i_sig, side, sno, n: int) -> np.ndarray:
    """agree of every signal row: the number of OTHER setups (setup numbers) with a signal in the same direction on the instrument at
    the signal bar or in the AGREE_WINDOW bars before it. Uses signals at bars <= the signal bar only."""
    i_sig, side, sno = (np.asarray(x) for x in (i_sig, side, sno))
    out = np.zeros(len(i_sig), np.int64)
    for sd in (1, -1):
        m = side == sd
        if not m.any():
            continue
        pres = np.zeros((NSET + 1, n), np.int32)
        pres[sno[m], i_sig[m]] = 1
        cum = np.cumsum(pres, axis=1)
        ii = i_sig[m]
        prev = ii - (AGREE_WINDOW + 1)
        lo = np.where(prev[None, :] >= 0, cum[:, np.maximum(prev, 0)], 0)
        w = (cum[:, ii] - lo) > 0
        out[m] = w.sum(axis=0) - 1                    # the own setup is present at the signal bar
    return out


# ------------------------------------------------------------------------------------------ levels
def level_series(P: "LV.Prep") -> dict:
    """{class '1'..'7': [arrays of length n]}: every level series of that class of s3d, as the census computes them (value at bar j
    from bars up to j-1)."""
    out = {}
    for fid, fn in LV.FAMILIES:
        if fid in LEVEL_CLASSES:
            out[fid] = [a for arrs in fn(P).values() for a in arrs]
    return out


def reference_price(sig: pd.DataFrame, close: np.ndarray) -> np.ndarray:
    """Entry price used for the level test and the features: the order price of limit and stop entries; for market entries (filled at
    the next open, unknown at the signal bar) the CLOSE of the signal bar."""
    ep = sig["entry_price"].to_numpy(np.float64)
    cl = close[sig["i_sig"].to_numpy(np.int64)]
    return np.where(sig["entry_type"].to_numpy() == "market", cl, ep)


def count_levels(series: dict, i_sig, side, ref, A, tol: float = LEVEL_TOL_A) -> np.ndarray:
    """Number of level classes with a level within tol*A of ``ref`` on the protective side or at it (long: support in [ref - tol*A, ref];
    short: resistance in [ref, ref + tol*A]). The level values are read at bar i_sig + 1 (computed from closed bars up to i_sig)."""
    i_sig = np.asarray(i_sig, np.int64)
    side = np.asarray(side)
    ref, A = np.asarray(ref, np.float64), np.asarray(A, np.float64)
    out = np.zeros(len(i_sig), np.int64)
    for arrs in series.values():
        hit = np.zeros(len(i_sig), bool)
        for a in arrs:
            n = len(a)
            j = i_sig + 1
            v = np.where(j < n, a[np.minimum(j, n - 1)], np.nan)
            with np.errstate(invalid="ignore"):
                lo = np.where(side > 0, ref - tol * A, ref)
                hi = np.where(side > 0, ref, ref + tol * A)
                hit |= (v >= lo) & (v <= hi)
        out += hit
    return out


def round_levels(P: "LV.Prep") -> tuple:
    a = LV.family_round(P)["Round"]
    return a[0], a[1]
