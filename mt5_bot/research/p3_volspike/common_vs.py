# -*- coding: utf-8 -*-
"""Shared pieces of the s3an run scripts: frozen hashes; the three cells and their boundaries are those of s3am (research/p3_openclose, cells_am.txt, common_am.boundaries), unchanged."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_openclose import common_am as CA

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = CA.PROGRAMME
ADDENDUM5 = MT5 / "library" / "00_phase3_programme_addendum5.md"
PROGRAMME_SHA = CA.PROGRAMME_SHA
ADDENDUM5_SHA = "0fa37f1a5050cf9aaf37b766a05eaae0530f213fb6eec61b2220f73d8fe4c482"
LOADER_RULES = CA.LOADER_RULES
CELLS = CA.CELLS
build_cells = CA.build_cells
boundaries = CA.boundaries


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_frozen() -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM5)
    assert a == PROGRAMME_SHA, "programme hash %s" % a
    assert b == ADDENDUM5_SHA, "addendum 5 hash %s" % b
    return {"programme_sha256": a, "addendum5_sha256": b, "list_file": CELLS.name, "list_file_sha256": sha(CELLS)}
