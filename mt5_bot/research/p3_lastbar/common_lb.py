# -*- coding: utf-8 -*-
"""Shared pieces of the s3ap run scripts: frozen hashes; cells and boundaries of s3am (unchanged) plus cocoa alone (boundary of the commodity+metal cell)."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_openclose import common_am as CA

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = CA.PROGRAMME
ADDENDUM7 = MT5 / "library" / "00_phase3_programme_addendum7.md"
PROGRAMME_SHA = CA.PROGRAMME_SHA
ADDENDUM7_SHA = "523631745203a420eaeb9afaf88fbe74c3894328f283a7f46aee58855fcceefa"
LOADER_RULES = CA.LOADER_RULES
CELLS = CA.CELLS


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_frozen() -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM7)
    assert a == PROGRAMME_SHA, "programme hash %s" % a
    assert b == ADDENDUM7_SHA, "addendum 7 hash %s" % b
    return {"programme_sha256": a, "addendum7_sha256": b, "list_file": CELLS.name, "list_file_sha256": sha(CELLS)}


def build_cells() -> list:
    cells = CA.build_cells()
    cells.append({"tf": "M15", "track": "mixed", "group": "cocoa", "rows": [{"symbol": "Cocoa", "file_name": "Cocoa"}]})
    return cells


def boundaries(cells: list, nproc: int = 2, limit: int = 0) -> dict:
    three = [c for c in cells if c["group"] != "cocoa"]
    out = CA.boundaries(three, nproc, limit)
    b = out["commodity_metal"]
    out["cocoa"] = (b[0], b[1], "boundary of the commodity+metal cell (addendum 7)")
    return out
