# -*- coding: utf-8 -*-
"""Shared helpers of the P1 M1 scripts (verification, comparison, structure). Data is read from the data clone only."""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
for p in (str(MT5), str(MT5 / "export")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import m1files  # noqa: E402
from research.common import dataloader as dl  # noqa: E402

REPO = dl.DEFAULT_REPO
M1_ROOT = Path(REPO) / "mt5bot_export_m1"
TABLES = HERE / "tables"
SYMBOLS = ["Cocoa", "Coffee", "Cotton", "Sugar", "LDSugar", "XAUUSD", "XAGUSD", "SpotCrude", "SpotBrent",
           "NatGas", "US30", "US500", "NAS100", "GER40", "UK100"]


def raw_m1(symbol):
    """Decoded M1 file of one symbol, NO validation (task 1 reports the checks itself). Raises on a sealed bar
    only after the caller checked; the sealed check is done by the caller before any statistic."""
    return m1files.load_m1(str(M1_ROOT), symbol, validate=False)


def year_of(t):
    return pd.to_datetime(t, unit="s").year.values


def write_meta(name, extra=None):
    meta = {"script": name, "run_id": "p1m1-%s-%s" % (name, time.strftime("%Y%m%dT%H%M%S")),
            "data_hash": None}
    try:
        from research.common import m1loader
        meta["data_hash"] = m1loader.m1_data_hash()
    except Exception as e:  # loader written after the first script
        meta["data_hash_error"] = str(e)
    meta.update(extra or {})
    (TABLES / ("run_meta_%s.json" % name)).write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta
