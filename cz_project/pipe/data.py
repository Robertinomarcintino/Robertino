"""Bar-cache access.  Arrays are memory-mapped; `load_series` copies only bars strictly before `end_ts`
(binary search on the mmap), which is the physical half of the leakage guard."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

CACHE = Path(os.environ.get("CZ_CACHE", "/home/user/stooq_cache"))
STEMS = ["data-3", "data-6", "data-4", "h_us_txt", "data-5", "data"]
DAY = 86400 * 10**9
HOUR = 3600 * 10**9
MIN5 = 300 * 10**9
# native bar duration per archive stem
STEM_NS = {"data-3": DAY, "data-6": DAY, "data-4": HOUR, "h_us_txt": HOUR, "data-5": MIN5, "data": MIN5}

_mm: dict = {}
_ix: dict = {}


def _arr(stem: str, k: str):
    key = (stem, k)
    if key not in _mm:
        _mm[key] = np.load(CACHE / "bars" / stem / f"{k}.npy", mmap_mode="r")
    return _mm[key]


def load_index(stem: str) -> pd.DataFrame:
    if stem not in _ix:
        ix = pd.read_parquet(CACHE / "bars" / stem / "index.parquet").reset_index(drop=True)
        ix["row"] = np.arange(len(ix))
        _ix[stem] = ix
    return _ix[stem]


def archive_hashes(stem: str) -> list[str]:
    return sorted(load_index(stem)["archive_sha256"].unique().tolist())


def _first_ge(ts, lo: int, hi: int, x: int) -> int:
    """first position p in [lo, hi] with ts[p] >= x (hi if none) -- manual bisection, O(log n) reads."""
    while lo < hi:
        m = (lo + hi) // 2
        if int(ts[m]) >= x:
            hi = m
        else:
            lo = m + 1
    return lo


def load_series(stem: str, start: int, end: int, end_ts: int | None = None):
    """Bars [start, end) of one series; if end_ts is given only bars with ts < end_ts are copied.
    Returns (ts, o, h, l, c, v)."""
    ts = _arr(stem, "ts")
    stop = end if end_ts is None else _first_ge(ts, start, end, int(end_ts))
    out = [np.array(_arr(stem, k)[start:stop]) for k in ("ts", "o", "h", "l", "c", "v")]
    out[0] = out[0].astype(np.int64)
    if end_ts is not None and len(out[0]):
        assert int(out[0][-1]) < int(end_ts), "leakage guard: loaded a bar at/after the window end"
    return tuple(out)


def row_arrays(stem: str, row: pd.Series, end_ts: int | None = None):
    return load_series(stem, int(row["start"]), int(row["end"]), end_ts)
