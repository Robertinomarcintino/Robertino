# -*- coding: utf-8 -*-
"""Tests of the broken-bar rerun wrapper (research/p3_bb): the cell filter is a pure selection, the D-046 attribute is asserted."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_bb")

import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_bb import run_bb as B  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402


def test_cell_filter_is_a_pure_selection():
    for tf in ("D1", "H4", "H1"):
        full = B._orig_cell_rows(tf)
        sel = B.cell_rows_filtered(tf)
        want = [c for c in full if (c["tf"], c["track"], c["group"]) in B.CELLS]
        assert [(c["tf"], c["track"], c["group"]) for c in sel] == [(c["tf"], c["track"], c["group"]) for c in want]
        for a, b in zip(sel, want):
            assert a["rows"] == b["rows"] and a["dropped"] == b["dropped"]
    assert len(B.cell_rows_filtered("D1")) == 2 and len(B.cell_rows_filtered("H4")) == 1 and len(B.cell_rows_filtered("H1")) == 0


def test_load_unit_assertion_rejects_a_frame_without_the_d046_attribute(monkeypatch):
    df = pd.DataFrame({"time": [1]})
    monkeypatch.setattr(B, "_orig_load_unit", lambda *a, **k: df)
    with pytest.raises(AssertionError):
        B.load_unit_checked("x", "D1")
    df.attrs["broken_bar_rule"] = "off"
    with pytest.raises(AssertionError):
        B.load_unit_checked("x", "D1")
    df.attrs["broken_bar_rule"] = "D-046"
    assert B.load_unit_checked("x", "D1") is df


def test_runner_result_identical_with_and_without_the_filter_on_a_small_case(tmp_path):
    """Stage 3f smoke (2 instruments per cell, D1): the rows of the three cells are identical whether or not the cell filter is installed."""
    from research.p3_indicators import run_stage3f as R
    outs = {}
    for tag, flt in (("with", True), ("without", False)):
        B.install(flt)
        try:
            R.main(["--tf", "D1", "--limit", "2", "--out", str(tmp_path / tag), "--nproc", "1", "--n-sets", "3"])
        finally:
            B.install(False)
        d = pd.read_csv(tmp_path / tag / "tables" / "i_definitions.csv.gz", comment="#")
        outs[tag] = d[[(t, c) in B.CELL_NAMES for t, c in zip(d["tf"], d["cell"])]].sort_values("variant_id").reset_index(drop=True)
    assert len(outs["with"]) > 0
    pd.testing.assert_frame_equal(outs["with"], outs["without"])
