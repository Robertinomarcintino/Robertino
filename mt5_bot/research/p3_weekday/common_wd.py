# -*- coding: utf-8 -*-
"""Frozen hashes of s3ao; cells and boundaries are those of s3am (research/p3_openclose, unchanged)."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_openclose import common_am as CA

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
ADDENDUM6 = MT5 / "library" / "00_phase3_programme_addendum6.md"
ADDENDUM6_SHA = "227cc47b7d1af4833bf00d6f1439f3aad28064f6fdb316d600d55a73178df9a2"
PROGRAMME_SHA, ADDENDUM4_SHA, LOADER_RULES = CA.PROGRAMME_SHA, CA.ADDENDUM4_SHA, CA.LOADER_RULES
CELLS, build_cells, boundaries = CA.CELLS, CA.build_cells, CA.boundaries


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_frozen() -> dict:
    h = CA.assert_frozen()                                     # programme and addendum 4
    a6 = sha(ADDENDUM6)
    assert a6 == ADDENDUM6_SHA, "addendum 6 hash %s" % a6
    return {**h, "addendum6_sha256": a6}
