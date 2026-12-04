# -*- coding: utf-8 -*-
"""Shared pieces of the addendum 3 run scripts: frozen hashes, lists, cells per section."""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM3 = MT5 / "library" / "00_phase3_programme_addendum3.md"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
ADDENDUM3_SHA = "bfa1481dba943f078058c70e58549205fd7539d4c4e9e3d3cef827d6cd4aca8b"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
LISTS = {"af": HERE / "cells_af.txt", "ah": HERE / "ib_instruments.txt", "ag": HERE / "gold_unit.txt"}
GOLD_BOUNDARY = 1577836800          # 2020-01-01 00:00 (part B starts), the boundary of the H1 commodity+metal list


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_frozen(sec: str, smoke: bool = False) -> dict:
    a, b = sha(PROGRAMME), sha(ADDENDUM3)
    assert a == PROGRAMME_SHA, "programme hash %s" % a              # asserted also in smoke runs
    assert b == ADDENDUM3_SHA, "addendum 3 hash %s" % b
    return {"programme_sha256": a, "addendum3_sha256": b, "list_file": LISTS[sec].name, "list_file_sha256": sha(LISTS[sec])}


def build_cells(sec: str) -> list:
    if sec == "af":
        cells = {}
        for line in LISTS["af"].read_text().splitlines():
            tf, track, group, sym, fn = line.split("\t")
            cells.setdefault((tf, track, group), {"tf": tf, "track": track, "group": group, "rows": []})["rows"].append({"symbol": sym, "file_name": fn})
        return list(cells.values())
    if sec == "ah":
        rows = []
        for line in LISTS["ah"].read_text().splitlines()[1:]:
            f = line.split("\t")
            if f[6] == "1":
                rows.append({"symbol": f[0], "file_name": f[1], "tz": f[2]})
        return [{"tf": "M15", "track": "long", "group": "index_cash_open", "rows": rows}]
    f = LISTS["ag"].read_text().split()
    return [{"tf": "H1", "track": "recent", "group": "gold_overnight", "rows": [{"symbol": f[3], "file_name": f[4]}]}]


def harness_index_rows() -> list:
    return [r for c in build_cells("af") if c["group"] == "index" for r in c["rows"]]
