# -*- coding: utf-8 -*-
"""POST-RUN DIAGNOSTIC of run P3-0049 (not part of the run's output list, not counted, no registry row).

A variant trade whose 64-bar window runs past the end of the data is kept by the run when it exits (target, stop) before the data ends and dropped when it is
still open at the end. For wide-stop and no-stop variants that keeps the quick winners of the last 64 bars of an instrument and drops the rest. This script
re-evaluates the SAME logged trades (raw files of the run) on the population "whole 64-bar window inside the data" (the population of part 1), for the base E1 row
and every variant, with the same statistics code (research.p3_setups.sim.stats) and the same survivor rule. Output: tables/diag_cw_*.csv.

    python research/p3_stopaudit/diag_complete_window.py --run P3-0049
"""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_stopaudit")

import argparse  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import runlog  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_setups.sim.pipeline import TRADE_KEYS, cell_dir  # noqa: E402
from research.p3_stopaudit import pipeline as P  # noqa: E402

KEYS = ["d", "side", "i_entry", "t_entry", "t_exit", "r", "stop_a", "floor", "reason"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    root = MT5 / "runs" / a.run
    cells = pd.read_csv(HERE / "tables" / "cells.csv", comment="#")
    hdr = open(HERE / "tables" / "counts.csv").readline().lstrip("# ").strip()
    footer = hdr + " | POST-RUN DIAGNOSTIC (complete 64-bar windows only), not counted"
    rows, pooled = [], []
    for c in cells.itertuples(index=False):
        d = cell_dir(str(root / "raw"), c.tf, c.track, c.group)
        files = sorted(p.name[:-len(".trades.npz")] for p in d.glob("*.trades.npz"))
        parts = {k: [] for k in KEYS + ["inst", "cw"]}
        for ii, nm in enumerate(files):
            with np.load(d / (nm + ".unit.npz")) as z:
                nb = len(z["t"])
            with np.load(d / (nm + ".trades.npz")) as z:
                for k in KEYS:
                    parts[k].append(z[k])
                parts["inst"].append(np.full(len(z["d"]), ii, np.int32))
                parts["cw"].append(z["i_entry"].astype(np.int64) + P.WINDOW - 1 <= nb - 1)
        a_ = {k: np.concatenate(v) for k, v in parts.items()}
        order = np.argsort(a_["d"], kind="stable")
        a_ = {k: v[order] for k, v in a_.items()}
        defs = P.definitions(c.tf, c.group)
        bnd = int(c.boundary_epoch)
        for k, (setup, filt, ex) in enumerate(defs):
            lo, hi = np.searchsorted(a_["d"], [k, k + 1])
            sl = slice(lo, hi)
            cw = a_["cw"][sl]
            sub = {"t_entry": a_["t_entry"][sl][cw], "t_exit": a_["t_exit"][sl][cw], "r": a_["r"][sl][cw], "side": a_["side"][sl][cw], "inst": a_["inst"][sl][cw],
                   "stop_a": a_["stop_a"][sl][cw], "floor": a_["floor"][sl][cw]}
            head = {"tf": c.tf, "track": c.track, "group": c.group, "cell": c.cell, "setup": setup, "filter": filt, "exit": ex,
                    "variant_id": P.variant_id(setup, filt, ex, c.tf, c.track, c.group)}
            for r in stats.definition_rows(sub, bnd):
                rows.append({**head, **r})
            r_all, t_all = a_["r"][sl], a_["t_entry"][sl]
            for part, pm_all in (("A", t_all < bnd), ("B", t_all >= bnd)):
                m_cw = pm_all & cw
                m_inc = pm_all & ~cw
                pooled.append({"tf": c.tf, "filter": filt, "exit": ex, "part": part, "n_kept": int(pm_all.sum()), "sum_r_kept": float(r_all[pm_all].sum()),
                               "n_complete": int(m_cw.sum()), "sum_r_complete": float(r_all[m_cw].sum()), "n_incomplete_window": int(m_inc.sum()),
                               "sum_r_incomplete_window": float(r_all[m_inc].sum())})
        print("cell", c.tf, c.cell, flush=True)
    wide = stats.wide_table(pd.DataFrame(rows))
    var = wide[wide["exit"] != "E1"]
    counts = []
    for scope, dd in [("all variants", var)] + [("variant=" + v, var[var["exit"] == v]) for v in P.VARS[1:]] + [("E1 reference (not counted)", wide[wide["exit"] == "E1"])]:
        ea, es = stats.chance(len(dd))
        counts.append({"scope": scope, "tested": len(dd), "passed_A": int(dd["pass_A"].sum()), "survivors": int(dd["survivor"].sum()),
                       "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es})
    out = HERE / "tables"
    R3.write_table(pd.DataFrame(counts), out / "diag_cw_counts.csv", footer)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "pass_B", "survivor"]
    R3.write_table(var[var["pass_A"]][keep], out / "diag_cw_partA_passers.csv", footer)
    pg = pd.DataFrame(pooled).groupby(["tf", "filter", "exit", "part"], as_index=False).sum(numeric_only=True)
    R3.write_table(pg, out / "diag_cw_pooled.csv", footer)
    print("done")


if __name__ == "__main__":
    main()
