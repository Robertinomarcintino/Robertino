# -*- coding: utf-8 -*-
"""Row processing and run bookkeeping shared by run_block_a.py and run_block_b.py."""
from __future__ import annotations

import gzip
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from research.common import dataloader as dl
from research.common import runlog
from research.p3_atlas import common as C
from research.p3_setups.sim import stats
from research.p3_trend import libz as Z

from . import analysis as AN
from . import defs as D


def new_fixed_run(run_id: str, script: str, args: list, dh: str, runs_root=None, smoke: bool = False):
    """Run folder with a fixed run ID (the addendum names the IDs). Refuses to overwrite: a run is executed once. In smoke mode (scratch root) the next free ID of that root is used."""
    if smoke:
        return runlog.new_run("P3", script=script, args=args, data_hash=dh, export_name=C.EXPORT, runs_root=str(runs_root))
    root = Path(runs_root) if runs_root is not None else runlog.default_runs_root()
    root.mkdir(parents=True, exist_ok=True)
    d = root / run_id
    d.mkdir()                                  # FileExistsError if the run already exists: stop
    meta = {"run_id": run_id, "started_utc": runlog.now_utc(), "script": script, "arguments": args, "data_hash": dh, "export_name": C.EXPORT, "cost_model": D.COST_MODEL,
            "git_commit": runlog._git_commit(), "status": "running", "outputs": []}
    run = runlog.Run(meta)
    run["dir"] = str(d)
    runlog._write(run)
    return run


def write_table(df: pd.DataFrame, path: Path, footer: str) -> str:
    """CSV with the run footer as first comment line (read with pd.read_csv(comment='#')); .gz compressed."""
    path = Path(path)
    text = "# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g")
    if path.suffix == ".gz":
        with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        path.write_text(text, encoding="utf-8", newline="\n")
    return str(path)


class Log:
    def __init__(self, path: Path):
        self.path = path

    def __call__(self, msg: str):
        line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        with open(self.path, "a") as f:
            f.write(line + "\n")


def process_row(meta: dict, members: list, key1: int, do_controls: bool, do_bench: bool = False, n_ctrl: int = D.CTRL_SETS, n_bench: int = D.BENCH_SETS) -> dict:
    """One counted row.
    meta: variant_id, v, tf, track, group, cell, label (row id or cell text).
    members: [{symbol, unit, bnd, bsource}] the instruments of the row (units are research.p3_search2.conv.Unit).
    Returns a dict of table rows (lists of dicts) and the arrays ``a``."""
    v = meta["v"]
    head = {"tf": meta["tf"], "track": meta["track"], "group": meta["group"], "cell": meta["cell"], "setup": v, "filter": D.SHORT_FILTER[v], "exit": D.SHORT_EXIT[v], "variant_id": meta["variant_id"]}
    insts, funnel = [], []
    for m in members:
        spec = Z.finance_spec(m["symbol"])
        tr = AN.instrument_trades(v, m["unit"], spec)
        insts.append((m["symbol"], m["bnd"], tr))
        funnel.append(AN.funnel_row(head, tr["status_counts"], tr["n_signals"], m["symbol"]))
    a = AN.assemble(insts)
    symbols = [m["symbol"] for m in members]
    bounds = [m["bnd"] for m in members]
    res = AN.results_rows(a, head)
    wide1 = stats.wide_table(pd.DataFrame(res))
    out = {"head": head, "a": a, "results": res, "wide": wide1, "instrument": AN.instrument_rows(a, symbols, bounds, head), "year": AN.year_rows(a, head), "exit": AN.exit_rows(a, head, v),
           "fin": AN.fin_rows(a, head), "extreme": AN.extreme_rows(a, head), "funnel": funnel, "control": [], "bench": None}
    if do_controls and v in ("V2", "V3") and len(a["r"]):
        out["control"] = AN.control_rows(v, a, [m["unit"] for m in members], bounds, symbols, head, key1, n_ctrl)
    if do_bench and len(wide1) and bool(wide1["pass_A"].iloc[0]):
        w = wide1.iloc[0]
        obs = {"mean_A": float(w["mean_r_A"]), "t_A": float(w["t_weekly_A"]), "mean_B": float(w["mean_r_B"]), "t_B": float(w["t_weekly_B"])}
        out["bench"] = AN.benchmark_row(v, a, [m["unit"] for m in members], bounds, obs, head, key1, 7, n_bench)
    return out


def trade_frame(a: dict, symbols: list, head: dict) -> pd.DataFrame:
    """Trade-level table of a row (block A: small enough for the repository; block B goes to the scratch folder)."""
    n = len(a["r"])
    return pd.DataFrame({"variant_id": head["variant_id"], "symbol": [symbols[i] for i in a["inst"]], "side": a["side"], "t_entry": a["t_entry"], "t_exit": a["t_exit"], "fill": a["fill"],
                         "dist": a["dist"], "stop_a": a["stop_a"], "r": a["r"], "reason": a["reason"], "held_bars": a["held"], "nights": a["nights"], "fin_r": a["fin_r"],
                         "part": np.where(a["t_entry"] < a["bnd"], "A", "B")}) if n else pd.DataFrame()


def concat(lists):
    return pd.DataFrame([x for l in lists for x in l])
