# -*- coding: utf-8 -*-
"""Programme v1.33 s3y: impulsive run, then the retrace to its origin (fade and retest, intraday). One run over the M15 and H1 cells of the harness and the commodity and
metal cells of M15 and H1 (O-038), part 1 descriptive (part A only, not counted), part 2: 32 definitions per cell on the screening kernel.

    python -m research.p3_impulse.run_impulse [--nproc 2] [--limit N --out DIR (smoke)] [--no-registry]"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_impulse_numba")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_cz34 import run_cz34 as RC  # noqa: E402
from research.p3_impulse import descriptive as DS  # noqa: E402
from research.p3_impulse import signals as SG  # noqa: E402
from research.p3_impulse import worker as WK  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import core, stats  # noqa: E402

REQUIRED_LOADER = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
LOADER = H.loader_rules_version()
assert LOADER == REQUIRED_LOADER, "loader rules are %r, required %r: no run may start" % (LOADER, REQUIRED_LOADER)
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"          # programme v1.33
PROGRAMME_FILE = MT5 / "library" / "00_phase3_programme.md"
assert hashlib.sha256(PROGRAMME_FILE.read_bytes()).hexdigest() == PROGRAMME_SHA, "the programme is not v1.33: no run may start"
SCRIPT = "research/p3_impulse/run_impulse.py"
REG_PATH = MT5 / "reports" / "registry_stage3y.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY, TAG = "s3y_impulse", "IMPULSE-S3Y"
TFS = ("M15", "H1")
BAR_HOURS = {"M15": 0.25, "H1": 1.0}


def vid(d, tf, cell):
    return "IMP-%s-%s-%s" % (SG.def_name(d), tf, cell)


def build_cells(limit=0):
    cells = []
    for tf in TFS:
        for c in RC.cells_of(tf):
            cells.append({"tf": tf, "track": c["track"], "group": c["group"], "rows": c["rows"], "row_group": None, "dropped": c.get("dropped", [])})
        for c in RC.commodity_metal_cells(tf):
            cells.append({"tf": tf, "track": c["track"], "group": c["group"], "rows": c["rows"], "row_group": c["row_group"], "dropped": c.get("dropped", [])})
    for c in cells:
        c["cell"] = "%s:%s:%s" % (c["tf"], c["track"], c["group"])
        if limit:
            c["rows"] = c["rows"][:limit]
    return cells


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    assert a.nproc <= 2, "at most two processes"
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3y-impulse-retrace"
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = LOADER
    run["programme_sha256"] = PROGRAMME_SHA
    run["commodity_group_files"] = {tf: str(RC.GROUP_FILES[tf].relative_to(MT5)) for tf in TFS}
    run["commodity_group_files_sha256"] = {tf: hashlib.sha256(RC.GROUP_FILES[tf].read_bytes()).hexdigest() for tf in TFS}
    date = time.strftime("%Y-%m-%d", time.gmtime())
    outputs, errors = [], []
    cells = build_cells(a.limit)
    defs = SG.definitions()
    # ---- phase 0: bar times of every instrument -> one boundary per cell
    tasks0 = [{"tf": c["tf"], "ci": ci, "row": {**r, "group": c["row_group"] or c["group"]}} for ci, c in enumerate(cells) for r in c["rows"]]
    res0 = C.pool_map(WK.times_worker, tasks0, nproc=a.nproc)
    times = {ci: [] for ci in range(len(cells))}
    for tk, r in zip(tasks0, res0):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": cells[tk["ci"]]["track"], "group": cells[tk["ci"]]["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
        else:
            times[tk["ci"]].append(r["t"])
    bnd = {}
    cell_rows = []
    for ci, c in enumerate(cells):
        n_ok = len(times[ci])
        if n_ok < (1 if smoke else C.MIN_GROUP):
            if n_ok:
                errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left, minimum %d" % (n_ok, C.MIN_GROUP)})
            continue
        b, share, how = H.cell_boundary("recent" if c["track"] == "mixed" else c["track"], times[ci])
        bnd[ci] = int(b)
        cell_rows.append({"cell": c["cell"], "tf": c["tf"], "track": c["track"], "group": c["group"], "n_instruments": n_ok, "boundary_epoch": int(b),
                          "boundary_date": str(pd.Timestamp(int(b), unit="s").date()), "boundary_rule": how, "share_bars_before_fixed_date": share})
    del times
    print("phase 0 done: %d cells kept of %d, %.0fs" % (len(bnd), len(cells), time.time() - t0), flush=True)
    # ---- phase 1: per instrument
    tasks = [{"tf": c["tf"], "ci": ci, "cell": c["cell"], "group": c["group"], "boundary": bnd[ci], "row": {**r, "group": c["row_group"] or c["group"]}}
             for ci, c in enumerate(cells) if ci in bnd for r in c["rows"]]
    res = C.pool_map(WK.inst_worker, tasks, nproc=a.nproc)
    per_cell = {ci: [] for ci in bnd}
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"tf": tk["tf"], "track": cells[tk["ci"]]["track"], "group": cells[tk["ci"]]["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
        else:
            per_cell[tk["ci"]].append(r)
    all_ok = [r for v in per_cell.values() for r in v]
    date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (dl.epoch_text(min(r["info"]["t_first"] for r in all_ok), True), dl.epoch_text(max(r["info"]["t_last"] for r in all_ok), True))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + LOADER + " | cost model cm-mt5-0.1"
    print("phase 1 done: %d instruments, %.0fs" % (len(all_ok), time.time() - t0), flush=True)

    def table(df, name):
        p = tabs / ("impulse_" + name)
        R3.write_table(df, p, footer)
        outputs.append(str(p))

    # ---- phase 2: statistics per cell and definition
    rows, rows0, reg, trades_all, funnel_rows, inst_rows, count_rows, p1 = [], [], [], [], [], [], [], []
    for ci in sorted(per_cell):
        c, rs = cells[ci], per_cell[ci]
        if len(rs) < (1 if smoke else C.MIN_GROUP):
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped after the run: %d instruments" % len(rs)})
            continue
        b = bnd[ci]
        for k, r in enumerate(rs):
            inst_rows.append(r["info"])
            for x in r["counts"]:
                count_rows.append({"cell": c["cell"], "tf": c["tf"], "symbol": r["info"]["symbol"], "years": r["info"]["years"], **x})
            for di, d in enumerate(defs):
                funnel_rows.append({"cell": c["cell"], "tf": c["tf"], "symbol": r["info"]["symbol"], "definition": SG.def_name(d), "events_in_scope": int(r["funnel"][di, 0]),
                                    "signals": int(r["funnel"][di, 1]), **{core.STATUS_NAMES[q]: int(r["funnel"][di, 2 + q]) for q in range(len(core.STATUS_NAMES))}})
            if len(r["part1"]):
                p1.append(r["part1"])
        for zero, sink, key in ((False, rows, "real"), (True, rows0, "zero")):
            cols = {kk: np.concatenate([r[key][kk] if len(r[key][kk]) else np.zeros(0, r[key][kk].dtype if hasattr(r[key][kk], "dtype") else float) for r in rs]) for kk in rs[0][key]}
            inst = np.concatenate([np.full(len(r[key]["d"]), k, np.int32) for k, r in enumerate(rs)])
            for di, d in enumerate(defs):
                m = cols["d"] == di
                arr = {"t_entry": cols["t_entry"][m].astype(np.int64), "t_exit": cols["t_exit"][m].astype(np.int64), "r": cols["r"][m].astype(float), "side": cols["side"][m].astype(int),
                       "inst": inst[m], "stop_a": cols["stop_a"][m].astype(float), "floor": cols["floor"][m].astype(bool)}
                head = {"tf": c["tf"], "track": c["track"], "group": c["group"], "cell": c["cell"], "setup": "IMPULSE", "filter": "all" if d[1] == "none" else "07-17", "exit": d[2],
                        "K": d[0], "kind": d[2].split("-")[0].rstrip("0123456789"), "variant_id": vid(d, c["tf"], c["cell"]), "definition": SG.def_name(d)}
                for q in stats.definition_rows(arr, b):
                    sink.append({**head, **q})
                if not zero:
                    rr = arr["r"]
                    reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": _pf(rr), "reward_risk": stats.reward_risk(rr)})
                    if len(rr):
                        bars = cols["bars"][m].astype(float)
                        day = lambda x: x // 86400          # noqa: E731
                        trades_all.append(pd.DataFrame({"cell": c["cell"], "tf": c["tf"], "d": di, "side": arr["side"], "r": rr, "t_entry": arr["t_entry"], "bars": bars,
                                                         "open_at_rollover": day(arr["t_exit"]) > day(arr["t_entry"]), "wrong_side_stop": cols["wrong"][m].astype(bool),
                                                         "floored": cols["floor"][m].astype(bool), "reason": cols["reason"][m], "etype": cols["etype"][m]}))
    wide = stats.wide_table(pd.DataFrame(rows))
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
                "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta = pd.DataFrame(rows)[["variant_id", "K", "kind", "filter", "exit", "definition"]].drop_duplicates("variant_id")
    wide = wide.merge(meta, on="variant_id", how="left", suffixes=("", "_m"))
    counts = stats.counts_table(wide)
    passers = wide[wide["pass_A"]]
    print("phase 2 done: %d definition x cell rows, %d part-A passers, %d survivors" % (len(wide), int(wide["pass_A"].sum()), int(wide["survivor"].sum())), flush=True)
    TR = pd.concat(trades_all, ignore_index=True) if trades_all else pd.DataFrame()
    table(pd.DataFrame(rows), "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(pd.DataFrame(cell_rows), "cells.csv")
    table(pd.DataFrame(inst_rows), "instruments.csv")
    table(pd.DataFrame(count_rows), "event_counts.csv")
    table(pd.DataFrame(funnel_rows), "signal_funnel.csv.gz")
    table(passers, "partA_passers.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    if len(TR):
        TR.to_csv(tabs / "impulse_trades_compact.csv.gz", index=False, float_format="%.6g", compression="gzip")
        outputs.append(str(tabs / "impulse_trades_compact.csv.gz"))
    if p1:
        P1 = pd.concat(p1, ignore_index=True)
        R3.write_table(P1, tabs / "impulse_part1_events_partA.csv.gz", footer)
        outputs.append(str(tabs / "impulse_part1_events_partA.csv.gz"))
    # ---- registry
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    surv = dict(zip(wide["variant_id"], wide["survivor"]))
    regdf = pd.DataFrame([{"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                           "rules_hash": hashlib.sha256(SG.rules_text(_d_of(r["definition"])).encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both",
                           "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]),
                           "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "", "score": "",
                           "passes_gates": str(bool(surv[r["variant_id"]]))} for r in reg], columns=R3.REG_COLS)
    assert regdf["variant_id"].is_unique and len(regdf) == len(wide)
    reg_path = None
    if not a.no_registry and not smoke:
        reg_path = REG_PATH
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(regdf["variant_id"]), "variant ids exist already"
            regdf = pd.concat([old, regdf.astype(str).replace("nan", "")], ignore_index=True)
        regdf.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "loader_rules": LOADER, "n_definitions_x_cells": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(wide["survivor"].sum()), "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None,
             "random_benchmark": "pending: part-A passers exist" if len(passers) else "not needed: no part-A passer"}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if reg_path:
        rules_hash = hashlib.sha256("".join(sorted(regdf["rules_hash"][regdf["run_id"] == run.run_id].unique())).encode()).hexdigest()
        cols = {"variant_id": "%s:%s" % (TAG, run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY, "rules_hash": rules_hash, "instrument_group": "all",
                "timeframe": "M15/H1", "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        line = ",".join(cols.get(k, "") for k in header)
        assert line.count(",") == len(header) - 1 == 20, "summary row must have 21 comma-separated fields"
        with open(SUMMARY, "ab") as fh:
            fh.write((line + "\n").encode("utf-8"))
    print("RESULT %s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, len(wide), len(passers), int(wide["survivor"].sum()), wall))
    return run.run_id


def _pf(r):
    from research.p3_search2 import conv as V
    return V.profit_factor(r) if len(r) else np.nan


_DEFS = {SG.def_name(d): d for d in SG.definitions()}


def _d_of(name):
    return _DEFS[name]


if __name__ == "__main__":
    main()
