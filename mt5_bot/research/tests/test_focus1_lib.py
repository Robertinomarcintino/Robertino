# -*- coding: utf-8 -*-
"""FOCUS-1: the financing rebuilt from stored trade columns equals the runner's own financing of a fresh discovery re-run
(research/p3_exact_audit/focus1_lib.py). Uses real discovery candles: marked slow-free but skipped when the data is absent."""
import gzip
from pathlib import Path

import numpy as np
import pytest

from research.p3_exact import run_level as RL
from research.p3_exact import rerun_unit as RU
from research.p3_exact_audit import focus1_lib as F

ROOT = Path(__file__).resolve().parents[2]
LISTS = ROOT / "research" / "p3_exact" / "lists"
CASES = [("units_EX02-A-H4-LONG.json.gz", "3d02e3a03c12f91f4d9580a6a3db8192dfb125994c76d1dd09479e048fe454c1", ("US30", "XAUUSD", "USDJPY")),
         ("units_EX03-A-H1-LONG.json.gz", "756ea9eadc480e6f3534929d8c9612636b41260e31c14d3278ef0073b1527c9d", ("GER40",))]


@pytest.mark.parametrize("fname,sha,instruments", CASES)
def test_financing_rebuilt_equals_runner(fname, sha, instruments, tmp_path):
    gz = LISTS / fname
    if not (ROOT / "data").exists() or not gz.exists():
        pytest.skip("no data in this checkout")
    path = tmp_path / fname[:-3]
    path.write_bytes(gzip.decompress(gz.read_bytes()))
    from research.p3_exact import units as U
    units, _, _ = U.load_unit_list(path, sha)
    picked = []
    for inst in instruments:
        picked += [u.unit_id for u in units if u.instrument == inst and u.fill_at == "signal_close"][:2]
    assert picked
    n_cmp = 0
    for uid in picked:
        unit, run, chart, df = RU.rerun(path, sha, uid)
        if len(df) == 0:
            continue
        ref = RL._financing(chart, run.trades, unit.tf)
        got = F.fin_from_trades(chart, df["t_signal"], df["t_exit"], df["side"], df["fill"], df["stop_distance"], df["exit_reason"], unit.tf)
        both = np.isfinite(ref) & np.isfinite(got)
        assert (np.isfinite(ref) == np.isfinite(got)).all()
        assert np.allclose(ref[both], got[both], rtol=1e-9, atol=1e-12)
        n_cmp += int(both.sum())
    assert n_cmp > 0
