"""Broken-bar reruns (programme s3l): the cell filter is a pure selection, the seed keys do not depend on it, the
registry helper appends without touching earlier rows, and the D-046 assertion is in the loaders."""
import gzip
import os
import sys
from argparse import Namespace
from pathlib import Path

import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_search2 import bbrerun as BB  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_search2 import run_stage2 as R2  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402


def test_parse_and_select_cells_are_pure():
    cells = [{"tf": "D1", "track": "long", "group": "a", "rows": [1]}, {"tf": "D1", "track": "recent", "group": "b", "rows": [2]},
             {"tf": "H4", "track": "recent", "group": "b", "rows": [3]}]
    assert V.parse_cells("") is None and V.parse_cells(None) is None
    only = V.parse_cells("D1|recent|b, H4|recent|b")
    assert only == {("D1", "recent", "b"), ("H4", "recent", "b")}
    sel = V.select_cells(cells, only)
    assert sel == cells[1:] and all(x is y for x, y in zip(sel, cells[1:]))      # same objects, original order
    assert V.select_cells(cells, None) is cells
    assert V.select_cells(cells, set(zip(*[[c[k] for c in cells] for k in ("tf", "track", "group")]))) == cells
    with pytest.raises(ValueError):
        V.parse_cells("D1|long")


def test_stage2_seed_key_is_position_in_unfiltered_list():
    cells = [{"tf": "D1", "track": "long", "group": g, "rows": []} for g in "abcd"]
    ids = {(c["tf"], c["track"], c["group"]): i for i, c in enumerate(cells)}
    a = Namespace(limit=0)
    full = R2.tasks_for(cells, a, ids=ids)
    part = R2.tasks_for(V.select_cells(cells, {("D1", "long", "c")}), a, ids=ids)
    assert [t["cell_id"] for t in full] == [0, 1, 2, 3] and [t["cell_id"] for t in part] == [2]
    assert R2.tasks_for(cells, a) == full                       # no ids: as before


def test_registry_append_keeps_old_rows_and_prefixes(tmp_path):
    cols = ["variant_id", "run_id", "n_trades"]
    p = tmp_path / "reg.csv.gz"
    pd.DataFrame([["x1", "P3-0001", "5"]], columns=cols).to_csv(p, index=False, compression="gzip")
    new = pd.DataFrame([["x1", "P3-0099", 7]], columns=cols)
    assert BB.append_stage_registry(p, new) == 1
    d = pd.read_csv(p, dtype=str)
    assert list(d["variant_id"]) == ["x1", "BB-x1"] and list(d["run_id"]) == ["P3-0001", "P3-0099"]
    with pytest.raises(AssertionError):
        BB.append_stage_registry(p, new)                        # same ids again


def test_stage3_cell_filter_gives_identical_cell_result(tmp_path):
    """Toy source, D1 (two cells): the result of one cell with --cells (and the cell order of the full run for the seed key)
    equals its result in the full run, including the random benchmark of the part-A passers."""
    full = tmp_path / "full"
    R3.main(["--tf", "D1", "--smoke-toy", "--out", str(full), "--runs-root", str(tmp_path / "r1"), "--no-registry",
             "--n-sets", "20", "--nproc", "1"])
    part = tmp_path / "part"
    R3.main(["--tf", "D1", "--smoke-toy", "--out", str(part), "--runs-root", str(tmp_path / "r2"), "--no-registry",
             "--n-sets", "20", "--nproc", "1", "--cells", "D1|recent|toy_c",
             "--cell-order", str(full / "tables" / "s3_cells.csv")])
    wf = pd.read_csv(full / "tables" / "s3_definitions.csv.gz", comment="#")
    wp = pd.read_csv(part / "tables" / "s3_definitions.csv.gz", comment="#")
    assert set(wp["cell"]) == {"recent:toy_c"} and len(wp) > 0
    wf = wf[wf["cell"] == "recent:toy_c"].sort_values("variant_id").reset_index(drop=True)
    wp = wp.sort_values("variant_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(wf, wp, check_dtype=False)
    bf = pd.read_csv(full / "tables" / "s3_partA_passers_benchmark.csv", comment="#")
    bp = pd.read_csv(part / "tables" / "s3_partA_passers_benchmark.csv", comment="#")
    bf = bf[bf["cell"] == "recent:toy_c"].sort_values("variant_id").reset_index(drop=True)
    pd.testing.assert_frame_equal(bf, bp.sort_values("variant_id").reset_index(drop=True), check_dtype=False)


def test_stage1_cell_filter_gives_identical_cell_result(tmp_path):
    """Real discovery data through the loader (skipped when the export is absent): a small stage-1 run (D1, 6 instruments per
    cell, no machine learning) with and without ``--cells`` gives the same tables for the selected cell, trade-level
    check included (same seeds), and ``--bb`` makes no difference to the results."""
    from research.p3_atlas import common as C
    from research.p3_search import run_stage1 as R1
    try:
        g = C.universe_table()
    except Exception as e:      # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    cells = [(tr, grp) for tr, grp, _ in C.active_groups(g, "D1")]
    if len(cells) < 2:
        pytest.skip("fewer than two D1 cells")
    tr, grp = cells[1]
    sel = "D1|%s|%s" % (tr, grp)
    common = ["--tfs", "D1", "--limit", "6", "--no-ml", "--no-registry", "--nproc", "1"]
    R1.main(common + ["--out", str(tmp_path / "full"), "--runs-root", str(tmp_path / "r1")])
    R1.main(common + ["--out", str(tmp_path / "part"), "--runs-root", str(tmp_path / "r2"), "--cells", sel, "--bb"])

    def load(d, name):
        x = pd.read_csv(d / "tables" / name, comment="#")
        return x[(x["track"] == tr) & (x["group"] == grp)].sort_values(list(x.columns[:12])).reset_index(drop=True)

    for name in ("s1a_results.csv.gz", "s1b_partA_passers_trades.csv", "s1a_baseline_unconditional.csv", "s1_cells.csv"):
        f, p = load(tmp_path / "full", name), load(tmp_path / "part", name)
        assert len(f) > 0 or name == "s1b_partA_passers_trades.csv"
        drop = [c for c in f.columns if c.startswith("sec_")]
        pd.testing.assert_frame_equal(f.drop(columns=drop), p.drop(columns=drop), check_dtype=False)
    allp = pd.read_csv(tmp_path / "part" / "tables" / "s1a_results.csv.gz", comment="#")
    assert set(zip(allp["track"], allp["group"])) == {(tr, grp)}
