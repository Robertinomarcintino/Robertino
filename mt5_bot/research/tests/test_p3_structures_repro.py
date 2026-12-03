"""Scratch reproduction of published position-structure runs (programme s3g / s3l): one Q1 and one Q2 definition x cell are run again
through the module's own worker on real discovery data, into a temporary folder (NOT a logged run, nothing written to runs/ or reports/),
and every account figure must equal the published table row. Skipped when the published tables or the data are not on disk.
Slow (about a minute); the cell is the smallest H1 cell, 'long:fx_cross' (D-046 has no broken bar in any H1 cell)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_structures_numba")

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

TABLES = Path(__file__).resolve().parents[1] / "p3_structures" / "tables"
SKIP_COLS = {"seconds", "peak_rss_gb"}


def _published(part, vid):
    p = TABLES / ("s3g_%s_account.csv" % part)
    if not p.exists():
        pytest.skip("published table missing")
    a = pd.read_csv(p, comment="#")
    r = a[a["variant_id"] == vid]
    assert len(r) == 1, vid
    return r.iloc[0]


def _rerun(part, definition, tmp_path):
    from research.p3_structures import data as D
    from research.p3_structures import run_stage3g as R
    cells = [c for c in D.stage1_cells(("H1",)) if c["group"] == "fx_cross" and c["track"] == "long"]
    assert len(cells) == 1
    task = {"cell": cells[0], "part": part, "limit": 0, "raw": str(tmp_path / "raw"), "start": 10_000.0, "suffix": "", "only": {definition}}
    out = R.cell_worker(task)
    assert out["failed"] == [] and len(out["account"]) == 1
    return out["account"][0]


@pytest.mark.parametrize("part,definition", [("Q1", "Q1-TA-d1-R1"), ("Q2", "Q2-B1-g0.5")])
def test_scratch_rerun_of_a_published_definition_reproduces_the_account_figures_exactly(part, definition, tmp_path):
    vid = "%s-H1:long:fx_cross" % definition
    pub = _published(part, vid)
    got = _rerun(part, definition, tmp_path)
    assert got["variant_id"] == vid
    n = 0
    for k, v in got.items():
        if k in SKIP_COLS or k not in pub.index:
            continue
        pv = pub[k]
        if isinstance(v, str) or isinstance(pv, str):
            assert str(v) == str(pv), k
        elif pd.isna(pv):
            assert v != v, k
        else:
            assert "%.6g" % v == "%.6g" % float(pv), (k, v, pv)       # the tables were written with float_format %.6g
        n += 1
    assert n >= 25
