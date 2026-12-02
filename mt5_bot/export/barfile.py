# -*- coding: utf-8 -*-
"""Lossless bar file writer / reader (numpy only).

One .npz file holds one segment (presealed or sealed) of one symbol/timeframe:

    time          int64   raw epoch seconds exactly as returned by the terminal (broker server time)
    open/high/low/close   integer points (np.rint(price/point)), int32 if it fits else int64,
                          OR float64 when the integer round trip could not be verified
    tick_volume   int64
    spread        int32   points
    real_volume   int64
    meta          0-d string array holding JSON (symbol, timeframe, point, digits, encoding, n,
                  segment, sealed_from, export_time, script_version, format_version)

Prices are decoded as np.round(ints * point, digits) (float64).
"""
import hashlib
import json
import os
import time

import numpy as np

FORMAT_VERSION = 1
PRICE_COLS = ("open", "high", "low", "close")
_INT32_MAX = 2 ** 31 - 1


def sha256_file(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _get(rates, name, dtype, default=0):
    """Column from a structured array or dict; zeros if the column does not exist."""
    try:
        col = rates[name]
    except (KeyError, ValueError, IndexError):
        n = len(rates["time"])
        return np.full(n, default, dtype=dtype)
    return np.asarray(col).astype(dtype, copy=False)


def _verify(ints, orig, point, digits):
    with np.errstate(all="ignore"):
        back = ints.astype(np.float64) * point
        if not np.array_equal(np.round(back, digits), np.round(orig, digits)):
            return False
        if not bool(np.all(np.abs(back - orig) <= point * 1e-6 + 1e-12)):
            return False
    return True


def encode_prices(cols, point, digits):
    """cols: dict name -> float64 array. Returns (encoding, {name: array}).

    encoding is "int_points" when every column round-trips, else "float64" (raw values kept).
    """
    raw = {k: np.asarray(cols[k], dtype=np.float64) for k in PRICE_COLS}
    try:
        ok_point = point is not None and np.isfinite(point) and float(point) > 0
    except (TypeError, ValueError):
        ok_point = False
    if not ok_point:
        return "float64", raw
    point = float(point)
    digits = int(digits)
    out = {}
    for k in PRICE_COLS:
        a = raw[k]
        if a.size == 0:
            out[k] = np.zeros(0, dtype=np.int32)
            continue
        if not bool(np.all(np.isfinite(a))):
            return "float64", raw
        q = np.rint(a / point)
        if float(np.max(np.abs(q))) >= 2.0 ** 62:
            return "float64", raw
        ints = q.astype(np.int64)
        if not _verify(ints, a, point, digits):
            return "float64", raw
        if int(ints.max()) <= _INT32_MAX and int(ints.min()) >= -_INT32_MAX:
            ints = ints.astype(np.int32)
        out[k] = ints
    return "int_points", out


def save_bars(path, rates, symbol, timeframe, point, digits, segment, sealed_from,
              script_version, export_time=None):
    """Write one bar file atomically. `rates` = structured array (or dict of columns).

    Returns dict(encoding, bytes, sha256, n).
    """
    n = int(len(rates["time"]))
    cols = {k: _get(rates, k, np.float64) for k in PRICE_COLS}
    encoding, prices = encode_prices(cols, point, digits)
    arrays = {
        "time": np.asarray(rates["time"]).astype(np.int64, copy=False),
        "open": prices["open"], "high": prices["high"],
        "low": prices["low"], "close": prices["close"],
        "tick_volume": _get(rates, "tick_volume", np.int64),
        "spread": _get(rates, "spread", np.int32),
        "real_volume": _get(rates, "real_volume", np.int64),
    }
    meta = {
        "symbol": symbol, "timeframe": timeframe, "point": float(point), "digits": int(digits),
        "encoding": encoding, "n": n, "segment": segment, "sealed_from": int(sealed_from),
        "export_time": export_time or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "script_version": script_version, "format_version": FORMAT_VERSION,
    }
    arrays["meta"] = np.array(json.dumps(meta, sort_keys=True))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        np.savez_compressed(f, **arrays)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)
    return {"encoding": encoding, "bytes": os.path.getsize(path),
            "sha256": sha256_file(path), "n": n}


def load_bars(path):
    """Read a bar file. Returns dict with numpy arrays time, open, high, low, close (float64),
    tick_volume, spread, real_volume and 'meta' (dict)."""
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"].item()))
        point = float(meta["point"])
        digits = int(meta["digits"])
        out = {"time": z["time"].astype(np.int64)}
        for k in PRICE_COLS:
            a = z[k]
            if meta["encoding"] == "int_points":
                out[k] = np.round(a.astype(np.float64) * point, digits)
            else:
                out[k] = a.astype(np.float64)
        out["tick_volume"] = z["tick_volume"].astype(np.int64)
        out["spread"] = z["spread"].astype(np.int32)
        out["real_volume"] = z["real_volume"].astype(np.int64)
    out["meta"] = meta
    return out
