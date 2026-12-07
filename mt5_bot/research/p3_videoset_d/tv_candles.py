# -*- coding: utf-8 -*-
"""Candles of the chart platform itself, kept OUTSIDE the repository, for equality tests of the rebuilt indicators (lead, 2026-12-07, D-136).

A file `<FEED>_<SYMBOL>_<TF>.cut.json` in CANDLE_DIR holds the platform's own bars of one chart, already cut before the sealed period (seal_cut.SEALED_START).
`load()` checks the file against the hash recorded in MANIFEST below, refuses any bar of the sealed period, and returns the usual bars dictionary
(`t` seconds UTC of the bar's opening, `o h l c v` as float64). Nothing here changes a value. These candles are inputs of equality tests only: no strategy
is designed, chosen, tuned or judged on them.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .seal_cut import assert_unsealed

CANDLE_DIR = Path("/home/user/ext_cache/tv_candles")
# key -> (file name, sha256 of the file, number of bars, first bar time, last bar time)
MANIFEST = {
    ("PEPPERSTONE:EURUSD", "1D"): ("PEPPERSTONE_EURUSD_1D.cut.json", "a15d8287b997662ef30fe2881474249e8e153fe7282fc85f16a238eef0ebf6f4", 6715, 915400800, 1764280800),
}


def available() -> list:
    return [k for k, v in MANIFEST.items() if (CANDLE_DIR / v[0]).is_file()]


def load(symbol: str, tf: str) -> dict:
    name, sha, n, t_first, t_last = MANIFEST[(symbol, tf)]
    raw = (CANDLE_DIR / name).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != sha:
        raise ValueError("candle file %s does not match its recorded hash (%s)" % (name, got))
    b = json.loads(raw)["bars"]
    t = np.asarray(b["t"], dtype=np.int64)
    assert_unsealed(t)
    if len(t) != n or int(t[0]) != t_first or int(t[-1]) != t_last or not bool(np.all(np.diff(t) > 0)):
        raise ValueError("candle file %s does not match its recorded shape" % name)
    out = {"t": t}
    for k in "ohlcv":
        out[k] = np.asarray(b[k], dtype=np.float64)
    return out
