# -*- coding: utf-8 -*-
"""Shared pieces of the s3ac run scripts: programme hashes, universe file, cells."""
from __future__ import annotations

import hashlib
from pathlib import Path

from research.p3_atlas import common as C

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum1.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM_SHA = "fea46ffc8ec68cc5cb4d2d131fbb016a82de1352047a61dd0d4e80e67eb41ef4"
UNIVERSE = HERE / "universe_H1.txt"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_programme(smoke: bool = False) -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM)
    assert smoke or a == PROGRAMME_SHA, "programme hash %s" % a
    assert smoke or b == ADDENDUM_SHA, "addendum hash %s" % b
    return {"programme_sha256": a, "addendum1_sha256": b, "universe_sha256": sha(UNIVERSE)}


def build_cells() -> list:
    """The two H1 cells from the universe file: index (track long, as the harness) and commodity_metal (track mixed)."""
    g = C.universe_table().set_index("symbol")
    cells = {}
    for line in UNIVERSE.read_text().splitlines():
        grp, sym, fn, track, sub, ac = line.split("\t")
        cells.setdefault(grp, {"tf": "H1", "track": track, "group": grp, "rows": [], "dropped": []})["rows"].append(
            {"symbol": sym, "file_name": fn, "track": track, "group": grp, "sub_class": sub, "asset_class": ac})
    return list(cells.values())


def boundary_track(c: dict) -> str:
    return "recent" if c["track"] == "mixed" else c["track"]
