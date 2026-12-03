# -*- coding: utf-8 -*-
"""Toy signal generator and synthetic bars for tests and the smoke mode. NOT market data and NOT a setup: random signals
with the columns of the fixed signal interface (``research.p3_setups.signals.build``). Synthetic bars exist only in
tests / ``--smoke toy`` and never enter a result table of a real run."""
from __future__ import annotations

import numpy as np
import pandas as pd

SETUPS = ["T1", "T2", "T3", "T4"]
COLUMNS = ["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "cancel_level", "cancel_side",
           "natural_target", "A", "trend_ok", "session_ok", "uses_entry_open", "setup"]


def applicable(setup: str, tf: str, group: str) -> bool:
    return setup in SETUPS and not (setup == "T3" and tf != "H1")


def atr20(h, l, c, n_min: int = 20):
    """Plain Wilder ATR(20) on arrays (toy use; the runner uses sim.features.atr_wilder)."""
    pc = np.concatenate(([c[0]], c[:-1]))
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    out = np.full(len(h), np.nan)
    if len(h) >= n_min:
        a = tr[:n_min].mean()
        out[n_min - 1] = a
        for i in range(n_min, len(h)):
            a = (a * (n_min - 1) + tr[i]) / n_min
            out[i] = a
    return out


def build(bars, tf: str, setup: str, rate: float = 0.03, seed: int = 0) -> pd.DataFrame:
    """Random signals. T1: market. T2: limit entries with a cancel level. T3: market with a natural target.
    ``rate`` = probability of a signal per bar. T4 PLANTS AN EDGE BY LOOKING AT THE FUTURE (side = sign of the next 5-bar move):
    it exists only to exercise the survivor / benchmark machinery on synthetic data and must never be used on real data."""
    rng = np.random.default_rng([seed, SETUPS.index(setup), len(bars)])
    o = np.asarray(bars["open"], float)
    h = np.asarray(bars["high"], float)
    l = np.asarray(bars["low"], float)
    c = np.asarray(bars["close"], float)
    A = atr20(h, l, c)
    n = len(c)
    idx = np.nonzero((rng.random(n) < rate) & np.isfinite(A) & (np.arange(n) < n - 1))[0]
    m = len(idx)
    side = np.where(rng.random(m) < 0.5, 1, -1)
    if setup == "T4":
        j2 = np.minimum(idx + 6, n - 1)
        side = np.where(c[j2] >= c[np.minimum(idx + 1, n - 1)], 1, -1)
    a = A[idx]
    stop_dist = a * rng.uniform(0.2, 4.4, m)               # some inside the 0.5 A floor, some beyond the 4 A skip
    ref = c[idx]
    lim_off = a * rng.uniform(-0.2, 1.2, m)                # limit below (long) / above (short) the close; some marketable
    if setup == "T4":
        stop_dist = np.full(m, 2.0) * a
    if setup == "T2":
        entry = ref - side * lim_off
        stop = entry - side * stop_dist
        expire = rng.integers(1, 25, m).astype(float)
        cl = entry - side * a * rng.uniform(0.2, 2.0, m)
        df = pd.DataFrame({"entry_type": "limit", "entry_price": entry, "stop_price": stop, "expire_bars": expire,
                           "cancel_level": cl, "cancel_side": -side.astype(float)})
    else:
        stop = ref - side * stop_dist
        nt = np.full(m, np.nan)
        if setup == "T3":
            nt = ref + side * a * rng.uniform(-0.3, 3.0, m)
        df = pd.DataFrame({"entry_type": "market", "entry_price": np.nan, "stop_price": stop, "expire_bars": np.nan,
                           "cancel_level": np.nan, "cancel_side": np.nan, "natural_target": nt})
    if "natural_target" not in df:
        df["natural_target"] = np.nan
    df.insert(0, "side", side)
    df.insert(0, "i_sig", idx.astype(np.int64))
    df["A"] = a
    df["trend_ok"] = rng.random(m) < 0.5
    df["session_ok"] = rng.random(m) < 0.6
    df["uses_entry_open"] = False
    df["setup"] = setup
    return df[COLUMNS].reset_index(drop=True)


def synthetic_bars(n: int, seed: int = 0, step: int = 3600, t0: int = 4 * 86400, vol: float = 0.004, p0: float = 100.0,
                   weekend_every: int = 0) -> pd.DataFrame:
    """Random-walk OHLC (BID) with positive prices, for tests only. ``weekend_every`` > 0 inserts a 2-day hole."""
    rng = np.random.default_rng(seed)
    c = p0 * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.concatenate(([p0], c[:-1])) * (1 + rng.normal(0, vol / 8, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 2, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 2, n)))
    t = t0 + step * np.arange(n, dtype=np.int64)
    if weekend_every:
        t = t + 2 * 86400 * (np.arange(n) // weekend_every)
    return pd.DataFrame({"time": t, "open": o, "high": hi, "low": lo, "close": c, "tick_volume": 100})
