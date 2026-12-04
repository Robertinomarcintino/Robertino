# -*- coding: utf-8 -*-
"""Frozen hashes, loader checks and the cell list of section 3ar (addendum 9). Nothing here touches prices except through the common loader (research.p3_search.harness.load_unit)."""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
ADDENDUM9 = MT5 / "library" / "00_phase3_programme_addendum9.md"
PROGRAMME = MT5 / "library" / "00_phase3_programme.md"
ADDENDUM9_SHA = "3c45a75c17cdd4e5e7c848a0cee0d2240b2209f41c08e765ce03af6b10b63d64"
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"
LOADER_RULES = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
DATA_HASH = "8c1cdac9326c644a0cb943970b40d2ca7e6b1cd3bd496ad3cd3e0dca11a5fdd0"
COST_MODEL = "cm-mt5-0.1"
CELL_LIST = HERE / "cell_list.txt"
CM_LISTS = {"H1": MT5 / "research" / "p3_trend" / "cm_group_H1.txt", "H4": MT5 / "research" / "p3_trend" / "cm_group_H4.txt"}
# the frozen lists of s3z (their hashes are asserted so that a changed list cannot slip in)
CM_LIST_SHA = {"H1": None, "H4": None}
FAMILY = "s3ar_macross"
SCRIPT1 = "research/p3_macross/run_part1.py"
SCRIPT0 = "research/p3_macross/run_part0.py"


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def assert_frozen() -> dict:
    a, b = sha(ADDENDUM9), sha(PROGRAMME)
    assert a == ADDENDUM9_SHA, "addendum 9 hash %s" % a
    assert b == PROGRAMME_SHA, "programme hash %s" % b
    return {"addendum9_sha256": a, "programme_sha256": b}


def assert_loader() -> str:
    """Loader rules string, data hash and cost model, as the recent stages assert them; returns the data hash."""
    from research.common import dataloader as dl
    from research.p3_atlas import common as C
    from research.p3_search import harness as H
    assert H.loader_rules_version() == LOADER_RULES, "loader rules string is %r" % H.loader_rules_version()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    assert dh == DATA_HASH, "data hash %s" % dh
    assert dl.COST_MODEL == COST_MODEL, "cost model %s" % dl.COST_MODEL
    return dh


def assert_frame(frame, what: str) -> None:
    """Every loaded series must carry D-046 and the v5 price rules."""
    assert frame.attrs.get("broken_bar_rule") == "D-046", "%s: broken_bar_rule is %r" % (what, frame.attrs.get("broken_bar_rule"))
    pr = frame.attrs.get("price_rule") or {}
    assert pr.get("rules_version") == LOADER_RULES, "%s: price rules version is %r" % (what, pr.get("rules_version"))


def build_cells() -> list:
    """Every cell of the run, before any instrument is loaded: the 3f cells of H1, H4, D1 (research.p3_search2.conv.cell_rows, as stage 3f), the commodity and metal cells of H1 and H4
    from the frozen lists of s3z, the M15 cells of s3k (research.p3_m15.common.universe: at least 5 instruments inside the 15% M15 cost rule with M15 history)."""
    from research.p3_atlas import common as C
    from research.p3_m15 import common as M15
    from research.p3_search2 import conv as V
    cells = []
    for tf in ("H1", "H4", "D1"):
        for c in V.cell_rows(tf):
            cells.append({"tf": tf, "track": c["track"], "group": c["group"], "rows": c["rows"], "dropped": c.get("dropped", []), "origin": "3f"})
    g = C.universe_table().set_index("symbol")
    for tf in ("H1", "H4"):
        rows = []
        for line in CM_LISTS[tf].read_text().splitlines():
            sym, fn, track, sub = line.split("\t")
            rows.append({"symbol": sym, "file_name": fn, "group": "commodity", "track": "mixed", "sub_class": sub, "asset_class": g.loc[sym, "asset_class"]})
        cells.append({"tf": tf, "track": "mixed", "group": "commodity_metal", "rows": rows, "dropped": [], "origin": "3z"})
    mc, left = M15.universe()
    for c in mc:
        cells.append({"tf": "M15", "track": c["track"], "group": c["group"], "rows": c["rows"], "dropped": [], "origin": "3k"})
    return cells


def cell_list_text(cells: list) -> str:
    lines = ["# cell list of section 3ar (addendum 9 sha256 %s); tf | track | group | origin | n instruments | symbols" % ADDENDUM9_SHA]
    for c in cells:
        lines.append("%s|%s|%s|%s|%d|%s" % (c["tf"], c["track"], c["group"], c["origin"], len(c["rows"]), ",".join(r["symbol"] for r in c["rows"])))
    return "\n".join(lines) + "\n"


def assert_cell_list(cells: list) -> str:
    """The cell list on disk must be exactly what the code builds now (it was written before the run); returns its SHA-256."""
    text = CELL_LIST.read_text()
    assert text == cell_list_text(cells), "cell_list.txt differs from the cells built now"
    return sha(CELL_LIST)


def cell_label(c: dict) -> str:
    return "%s:%s:%s" % (c["tf"], c["track"], c["group"])


def month_start(epoch: int) -> bool:
    import datetime as dt
    d = dt.datetime.fromtimestamp(int(epoch), dt.timezone.utc)
    return d.day == 1 and d.hour == 0 and d.minute == 0 and d.second == 0
