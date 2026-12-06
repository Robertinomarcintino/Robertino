# -*- coding: utf-8 -*-
"""Shared helpers for the indicator rebuilds (`ind_<short>.py`, `ref_<short>.py`) and their tests. No strategy, no result.

 * bars_from_unit / real_bars: real discovery bars through the project's own loader (`prep_checked`, which enforces the data boundary), as the `bars` dict of the compute() contract.
 * assert_nan_equal: array equality with NaN == NaN (the way a rebuild is compared to its reference port).
 * validate_meta / verify_source: structural check of META and of the source file's SHA-256 against META["source_sha256"].
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

REAL_PAIRS = [("EURUSD", "D1"), ("XAUUSD", "H4"), ("NAS100", "H1")]
KINDS = ("line", "side", "event", "zone", "value")
META_KEYS = ("name", "author", "source_file", "source_sha256", "pine_version", "defaults", "outputs")
PRIVATE_DIR = Path("/home/user/owner_private/indicators/videos")
INSTRUMENTED_DIR = PRIVATE_DIR / "instrumented"


def bars_from_unit(u, n: int | None = None) -> dict:
    """bars dict (t unix s int64; o,h,l,c,v float64) from a unit returned by research.p3_videoset_c.pipeline.prep_checked. v = tick volume of the unit's frame. n = first n bars only."""
    sl = slice(None, n)
    return {"t": np.asarray(u.t, dtype=np.int64)[sl], "o": np.asarray(u.o, dtype=np.float64)[sl], "h": np.asarray(u.h, dtype=np.float64)[sl], "l": np.asarray(u.l, dtype=np.float64)[sl],
            "c": np.asarray(u.c, dtype=np.float64)[sl], "v": u.frame["tick_volume"].to_numpy(np.float64)[sl]}


_CACHE: dict = {}


def real_bars(symbol: str, tf: str, n: int | None = None) -> dict:
    """Real discovery bars of one instrument / bar size (cached per process)."""
    if (symbol, tf) not in _CACHE:
        from research.p3_videoset_c import pipeline as P          # imported late: needs the project's data
        _CACHE[(symbol, tf)] = P.prep_checked(symbol, tf)
    return bars_from_unit(_CACHE[(symbol, tf)], n)


def nan_equal(a, b, rtol: float = 1e-12, atol: float = 1e-12) -> bool:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    return a.shape == b.shape and bool(np.isclose(a, b, rtol=rtol, atol=atol, equal_nan=True).all())


def assert_nan_equal(a, b, msg: str = "", rtol: float = 1e-12, atol: float = 1e-12):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    assert a.shape == b.shape, "%s: shape %s vs %s" % (msg, a.shape, b.shape)
    ok = np.isclose(a, b, rtol=rtol, atol=atol, equal_nan=True)
    if not ok.all():
        i = int(np.argmax(~ok))
        raise AssertionError("%s: %d of %d differ, first at bar %d: %r vs %r" % (msg, int((~ok).sum()), len(a), i, a[i], b[i]))


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_meta(meta: dict) -> list:
    """List of problems found in a META dict (empty = fine)."""
    bad = []
    for k in META_KEYS:
        if k not in meta:
            bad.append("missing key " + k)
    for k, o in (meta.get("outputs") or {}).items():
        if not isinstance(o, dict) or o.get("kind") not in KINDS:
            bad.append("output %r: kind must be one of %s" % (k, KINDS))
        elif not o.get("desc"):
            bad.append("output %r: desc missing" % k)
        if k in ("bar_index", "time", "o", "h", "l", "c", "v", "t"):
            bad.append("output key %r collides with a bar plot" % k)
        if len(k) > 40:
            bad.append("output key %r too long" % k)
    if "outputs" in meta and not meta["outputs"]:
        bad.append("no outputs")
    return bad


def verify_source(meta: dict) -> str:
    """SHA-256 of the private source file; raises if it differs from META['source_sha256']. Reads the file only to hash it."""
    h = sha256_file(meta["source_file"])
    if h != meta["source_sha256"]:
        raise AssertionError("source file hash %s differs from META source_sha256 %s" % (h, meta["source_sha256"]))
    return h
