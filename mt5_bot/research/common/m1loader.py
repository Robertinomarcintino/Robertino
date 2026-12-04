# -*- coding: utf-8 -*-
"""Loader for the 1-minute bars of the M1 short list (mt5bot_export_m1, Mt5BotExport 1.2.0, bid prices).

Separate from dataloader.py on purpose (its rules string and constants are asserted by earlier runs); it
reuses its constants, tracks, period bounds and marker check, so the periods mean exactly the same:
  discovery     long track  time < 1546300800 (2019-01-01)   recent track  time < 1640995200 (2022-01-01)
  confirmation  needs gate.py's marker (same _check_marker); never without candidate_id
  structure     all pre-sealed rows, only `time` returned
  development / validation  same as dataloader.load_bars (validation needs its marker)
Bars at or after SEALED_FROM (1764547200) are refused whatever the period: a file holding one raises.
Reading, reassembly of parts and format checks are export/m1files.py (load_m1, validate=True).
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.common import dataloader as dl

MT5_ROOT = dl.MT5_ROOT
if str(MT5_ROOT / "export") not in sys.path:
    sys.path.insert(0, str(MT5_ROOT / "export"))
import m1files  # noqa: E402

M1_EXPORT_NAME = "mt5bot_export_m1"
SEALED_FROM = dl.SEALED_FROM
PERIODS = dl.PERIODS
BREAK_MINUTES = 45

M1_RULES = (
    "m1-rules-1: M1 bid bars from mt5bot_export_m1/local/bars/M1 (m1files.load_m1, parts joined in order); "
    "format checks of m1files.validate_m1 (non-empty, every bar time on a whole minute, no negative spread or "
    "tick volume) and barsbin (time strictly increasing, so no duplicate or out-of-order bar can exist); "
    "any sealed bar (time >= 1764547200) raises; periods and tracks exactly as dataloader.load_bars "
    "(discovery per track, locked periods need the gate marker); "
    "no bar is dropped, repaired, filled or resampled; zero tick volume bars are kept; the `spread` field is returned as stored "
    "(a placeholder in old years, see research/p1_m1/tables/spread_field_by_year.tsv)."
)


def m1_dir(repo=dl.DEFAULT_REPO):
    return Path(m1files.m1_dir(Path(repo) / M1_EXPORT_NAME))


def load_m1_bars(symbol, period="discovery", repo=dl.DEFAULT_REPO, candidate_id=None, marker_dir=None,
                 tracks_csv=None):
    """M1 bars of one symbol restricted to `period` as a DataFrame (time, dt, open, high, low, close,
    tick_volume, spread, real_volume); attrs carry period, point, digits, files. `symbol` is the file stem
    (= symbol for the 15 short list instruments). Refuses locked periods without an open gate marker, a symbol
    on track 'none' for discovery/confirmation, and any file that holds a sealed bar."""
    if period not in PERIODS:
        raise ValueError("period must be one of %s" % (PERIODS,))
    if period in dl._LOCKED:
        dl._check_marker(candidate_id, marker_dir, period)
    bounds = None
    if period in ("discovery", "confirmation"):
        bounds = dl.period_bounds(dl.track_of(symbol, tracks_csv), period, name=symbol)
    raw = m1files.load_m1(Path(repo) / M1_EXPORT_NAME, symbol, sealed_from=SEALED_FROM, validate=True)
    t = raw["time"]
    if int(np.count_nonzero(t >= SEALED_FROM)):       # belt and braces; validate_m1 already raised
        raise ValueError("%s: sealed bars present" % symbol)
    files = [Path(p).name for p in raw["meta"]["files"]]
    if period == "structure":
        df = pd.DataFrame({"time": t})
        df.attrs.update(period=period, n=int(len(t)), files=files)
        return df
    if bounds is not None:
        lo, hi = bounds
        m = (t < hi) if lo is None else ((t >= lo) & (t < hi))
    elif period == "development":
        m = t < dl.VALIDATION_FROM
    else:
        m = (t >= dl.VALIDATION_FROM) & (t < SEALED_FROM)
    df = pd.DataFrame({"time": t[m]})
    df["dt"] = pd.to_datetime(df["time"], unit="s")
    for k in ("open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        df[k] = raw[k][m]
    df.attrs.update(period=period, point=raw["meta"]["point"], digits=raw["meta"]["digits"], files=files,
                    tf="M1", file_name=symbol)
    return df


def m1_data_hash(repo=dl.DEFAULT_REPO):
    """SHA-256 (hex) over the lines '<file name>\\t<sha256 of the file as stored>\\n' of every file below
    local/bars/M1 of the M1 upload, sorted by file name."""
    d = m1_dir(repo)
    files = sorted(p for p in d.iterdir() if p.is_file())
    if not files:
        raise FileNotFoundError("no M1 files in %s" % d)
    h = hashlib.sha256()
    for p in files:
        fh = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                fh.update(b)
        h.update(("%s\t%s\n" % (p.name, fh.hexdigest())).encode("utf-8"))
    return h.hexdigest()


def sessions(times, break_minutes=BREAK_MINUTES):
    """Split increasing epoch `times` into sessions: a new session starts at a bar whose distance from the
    previous bar is >= break_minutes minutes. Returns (session_index, first, last): session_index[i] is the
    0-based session of bar i; first[k], last[k] are the array indices of the first and last bar of session k.
    Weekends and holidays are just long gaps. Empty input gives three empty arrays."""
    t = np.asarray(times, dtype=np.int64)
    if len(t) == 0:
        e = np.zeros(0, dtype=np.int64)
        return e, e.copy(), e.copy()
    if len(t) > 1 and bool(np.any(np.diff(t) <= 0)):
        raise ValueError("times must be strictly increasing")
    start = np.concatenate([[True], np.diff(t) >= int(break_minutes) * 60])
    sid = np.cumsum(start) - 1
    first = np.flatnonzero(start)
    last = np.concatenate([first[1:] - 1, [len(t) - 1]])
    return sid.astype(np.int64), first.astype(np.int64), last.astype(np.int64)
