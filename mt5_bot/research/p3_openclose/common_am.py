# -*- coding: utf-8 -*-
"""Shared pieces of the s3am run scripts: frozen hashes, cell list, boundaries."""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM4 = MT5 / "library" / "00_phase3_programme_addendum4.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM4_SHA = "0a6f2e9d2c805375156cdaaa7aa074241fc49f19782de164343b9a4e5de3a32a"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
CELLS = HERE / "cells_am.txt"
SOFTS = ("Cocoa", "Coffee", "Cotton", "LDSugar", "Sugar")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_frozen() -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM4)
    assert a == PROGRAMME_SHA, "programme hash %s" % a
    assert b == ADDENDUM4_SHA, "addendum 4 hash %s" % b
    return {"programme_sha256": a, "addendum4_sha256": b, "list_file": CELLS.name, "list_file_sha256": sha(CELLS)}


def build_cells() -> list:
    cells = {}
    for line in CELLS.read_text().splitlines():
        tf, track, group, sym, fn = line.split("\t")
        cells.setdefault((tf, track, group), {"tf": tf, "track": track, "group": group, "rows": []})["rows"].append({"symbol": sym, "file_name": fn})
    return list(cells.values())


def boundaries(cells: list, nproc: int = 2, limit: int = 0) -> dict:
    """Part boundary per cell: commodity+metal cell: the rule of the harness for the cell ('recent' track, as in s3x) from the times of its listed instruments; soft cell: the same epoch (the boundary of the
    commodity+metal list); index cell: the harness rule for the long track from the times of its instruments."""
    from research.p3_atlas import common as C
    from research.p3_search import harness as H
    from research.p3_sessions import libses as LS
    out = {}
    for c in cells:
        if c["group"] == "soft":
            continue
        rows = c["rows"][:limit] if limit else c["rows"]
        res = C.pool_map(LS.times_worker, [{"tf": c["tf"], "row": r} for r in rows], nproc=nproc)
        tl = [r["t"] for r in res if "t" in r]
        trk = "recent" if c["track"] == "mixed" else c["track"]
        out[c["group"]] = H.cell_boundary(trk, tl)
    for c in cells:
        if c["group"] == "soft":
            out["soft"] = (out["commodity_metal"][0], out["commodity_metal"][1], "fixed epoch of the commodity+metal list")
    return out
