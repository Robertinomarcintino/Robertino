# -*- coding: utf-8 -*-
"""s3au: frozen hashes (addendum 12 asserted next to the s3as / s3at ones) and run constants."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_settle import common_at as CA
from research.p3_settle import common_st as CS

ADDENDUM12 = CS.MT5 / "library" / "00_phase3_programme_addendum12.md"
ADDENDUM12_SHA = "0511991430818fa2bb32595687fbe33202cd3f0d67b172876f1365288107e475"
READINGS = Path(__file__).resolve().parent / "readings_3au.txt"
FAMILY = "s3au_exits"
STOPS = ("SS", "F100")
EXITS = ("X1", "X2", "X3", "X4", "X5", "X6", "X7")
BASE = "none"
HORIZONS = ("H1", "H3")
KINDS = ("with", "against")
UNITS = CS.UNITS


def assert_frozen_au() -> dict:
    a = hashlib.sha256(ADDENDUM12.read_bytes()).hexdigest()
    assert a == ADDENDUM12_SHA, "addendum 12 hash %s" % a
    h = CA.assert_frozen_at()                                 # addendum 10, 11, M1 rules string, boundary file, data hash
    h["addendum12_sha256"] = a
    h["readings_3au_sha256"] = hashlib.sha256(READINGS.read_bytes()).hexdigest()
    return h
