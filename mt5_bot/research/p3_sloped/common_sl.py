# -*- coding: utf-8 -*-
"""Shared pieces of the s3ae run scripts: programme hashes, cell list, cells."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_atlas import common as C

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM2 = MT5 / "library" / "00_phase3_programme_addendum2.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM2_SHA = "edada2e0eed9d13abadb5be32ad3507f23b703a00abaf3090c278d7d2a49e2fa"
CELLS = HERE / "cells_list.txt"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_programme(smoke: bool = False) -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM2)
    assert smoke or a == PROGRAMME_SHA, "programme hash %s" % a
    assert smoke or b == ADDENDUM2_SHA, "addendum 2 hash %s" % b
    return {"programme_sha256": a, "addendum2_sha256": b, "cells_list_sha256": sha(CELLS)}


def build_cells() -> list:
    cells = {}
    for line in CELLS.read_text().splitlines():
        tf, track, group, sym, fn, sub, ac = line.split("\t")
        cells.setdefault((tf, track, group), {"tf": tf, "track": track, "group": group, "rows": []})["rows"].append(
            {"symbol": sym, "file_name": fn, "track": track, "group": group, "sub_class": sub, "asset_class": ac})
    return list(cells.values())


def boundary_track(c: dict) -> str:
    return "recent" if c["track"] == "mixed" else c["track"]


def dropped_rows() -> list:
    f = HERE / "dropped_list.txt"
    out = []
    for line in f.read_text().splitlines():
        if line.strip():
            tf, track, group, sym, err = line.split("\t")
            out.append({"symbol": "%s %s" % (sym, tf), "error": err})
    return out
