# -*- coding: utf-8 -*-
"""Shared bookkeeping of the runs of addendum 19."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from research.common import runlog
from research.p3_videoset import pipeline as PL0

from . import defs as D

HERE = Path(__file__).resolve().parent
REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe", "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate",
            "profit_factor", "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]
CODE_FILES = ["research/p3_videoset_c/%s" % f for f in ("defs.py", "alphatrend.py", "reference.py", "wrapper.py", "pipeline.py", "runcommon.py")] + \
             ["research/p3_videoset/%s" % f for f in ("kernel.py", "signals.py", "sim.py", "analysis.py", "control.py", "data.py", "defs.py", "pipeline.py")]


def code_hashes(extra=()) -> dict:
    out = {}
    for f in list(CODE_FILES) + list(extra):
        out[f] = hashlib.sha256((D.MT5 / f).read_bytes()).hexdigest()
    return out


def start_run(run_id, script, argv, hashes, study, smoke_root=None, extra_code=()):
    dh = hashes["data_hash_full"]
    smoke = smoke_root is not None
    run = PL0.new_fixed_run(run_id, script, argv, dh, runs_root=(Path(smoke_root) / "runs") if smoke else None, smoke=smoke)
    run["study"] = study
    run["source"] = "real"
    run["counted"] = run_id != D.RUN_G
    run["loader_rules"] = D.LOADER_RULES
    run["cost_model"] = D.COST_MODEL
    run["cell_list_sha256"] = D.CELL_LIST_SHA
    run["code_file_sha256"] = code_hashes(extra_code)
    run.update(hashes)
    runlog._write(run)
    tabs = run.dir / "tables"
    tabs.mkdir(exist_ok=True)
    return run, tabs
