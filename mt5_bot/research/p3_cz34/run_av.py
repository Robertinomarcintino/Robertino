# -*- coding: utf-8 -*-
"""Programme addendum 13, study 3av: the owner's trailing stop measured apart from the entry. 3 entries x 5 exits x the 3u cells of one timeframe (H1, H4).

    python research/p3_cz34/run_av.py --tf H1|H4 [--nproc 2] [--limit N --out DIR (smoke)] [--no-registry]

One logged run per timeframe. Pass 0 (workers): bar times of every instrument that passes the 3u preparation, for the cell boundaries. Pass 1 (workers, one per instrument): all
15 definitions at real and at zero cost, 20 random draws, compact trade tables to the scratch folder. Phase 2 (main): per cell statistics and survivor rule, pooled tables, part 1,
reproduction check against 3u. Raw trade caches are deleted at the end. Smoke runs (--limit) REQUIRE --out; nothing of a smoke run may be read or acted on."""
import argparse
import hashlib
import os
import pickle
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_cz34_numba")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_cz34 import av_runner as AR  # noqa: E402
from research.p3_cz34 import av_strategy as AVS  # noqa: E402
from research.p3_cz34 import av_tables as AT  # noqa: E402
from research.p3_cz34 import units as UN  # noqa: E402
from research.p3_portfolio import universe as U  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_structures import data as D  # noqa: E402

ADDENDUM = MT5 / "library" / "00_phase3_programme_addendum13.md"
ADDENDUM_SHA = "b9c6f2aeb02fa88575366284d314ddabdf9ee4e1a47dd7c7b5ad7659ace6d488"
PROGRAMME_FILE = MT5 / "library" / "00_phase3_programme.md"
REQUIRED_LOADER = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
SCRIPT = "research/p3_cz34/run_av.py"
REG_PATH = MT5 / "reports" / "registry_stage3av.csv.gz"
PROGRESS = HERE / "PROGRESS_3av.txt"
SCRATCH = Path("/tmp/claude-0/-home-user/d20c07a9-a7b0-516a-8c59-730b82d3dd32/scratchpad/s3av")
FAMILY = "s3av_trail_apart"
PROFILE_TABLE = HERE / "tables" / "profile_table.csv"


def check_start():
    assert hashlib.sha256(ADDENDUM.read_bytes()).hexdigest() == ADDENDUM_SHA, "addendum 13 changed: no run may start"
    loader = H.loader_rules_version()
    assert loader == REQUIRED_LOADER, "loader rules are %r, required %r" % (loader, REQUIRED_LOADER)
    return loader


def progress(msg):
    with open(PROGRESS, "a") as fh:
        fh.write("%s %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), msg))


# ------------------------------------------------------------------------------------------ workers
def times_worker(task):
    """Bar times of one instrument if it passes the same checks as ``units.prep`` before the features (pass 0)."""
    tf, row = task["tf"], task["row"]
    st, _ = C.cost_tables()
    specs = D.specs_all()
    try:
        u = V.prep_unit(row, tf, st)
        spec = specs.get(u.symbol)
        if spec is None:
            raise KeyError("no symbol specification in symbols_static.tsv")
        U._engine_ready(u, spec, tf, {})
        return {"times": u.t.copy(), "symbol": u.symbol}
    except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"error": "%s: %s" % (type(e).__name__, str(e)[:200]), "row": row}


def inst_worker(task):
    tf, row = task["tf"], task["row"]
    st, _ = C.cost_tables()
    specs = D.specs_all()
    conv = {}
    try:
        cz = UN.prep(row, tf, st, specs, conv)
    except Exception as e:      # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, str(e)[:200]), "row": row}
    pt = pd.read_csv(PROFILE_TABLE).set_index("symbol")
    assert pt.loc[cz.unit.symbol, "profile"] == cz.profile, "profile of %s differs from the table written before 3u" % cz.unit.symbol
    trades, info, det, meta = AR.run_instrument(cz, tf, conv, task["boundary"], n_draws=task.get("n_draws", AVS.N_DRAWS))
    path = Path(task["scratch"]) / ("%03d_%03d.pkl" % (task["cell_i"], task["inst_i"]))
    with open(path, "wb") as fh:
        pickle.dump({"trades": trades, "det": det}, fh, protocol=4)
    u = cz.unit
    ginfo = {"symbol": u.symbol, "group": cz.group, "profile": cz.profile, "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]), **meta,
             "n_part_A": meta["n_part"].get("A", 0), "n_part_B": meta["n_part"].get("B", 0), "long_part_A": meta["l_part"].get("A", 0), "long_part_B": meta["l_part"].get("B", 0)}
    ginfo.pop("n_part"), ginfo.pop("l_part")
    return {"path": str(path), "info": info, "ginfo": ginfo, "row": row}


# ------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", required=True, choices=["H1", "H4"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--n-draws", type=int, default=AVS.N_DRAWS)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    assert a.nproc <= 2, "at most two processes"
    smoke = bool(a.limit) or a.n_draws != AVS.N_DRAWS
    if smoke and not a.out:
        ap.error("smoke runs (--limit / --n-draws) need --out pointing at a scratch folder")
    loader = check_start()
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    tf = a.tf
    dh = dl.data_hash(C.REPO, C.EXPORT)
    cells = V.cell_rows(tf)
    errors, tasks = [], []
    for ci, c in enumerate(cells):
        errors += list(c.get("dropped", []))
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": tf, "cell_i": ci, "inst_i": ii, "row": {**r, "group": c["group"]}})
    # pass 0: boundaries from the instruments that survive the preparation
    res0 = C.pool_map(times_worker, tasks, nproc=a.nproc)
    times = {ci: [] for ci in range(len(cells))}
    ok_tasks = []
    for tk, r in zip(tasks, res0):
        if "error" in r:
            errors.append({"tf": tf, "track": cells[tk["cell_i"]]["track"], "group": cells[tk["cell_i"]]["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
        else:
            times[tk["cell_i"]].append(r["times"])
            ok_tasks.append(tk)
    bounds, kept_cells = {}, []
    for ci, c in enumerate(cells):
        if len(times[ci]) < (C.MIN_GROUP if not smoke else 1):
            errors.append({"tf": tf, "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(times[ci]), C.MIN_GROUP)})
            continue
        bounds[ci] = H.cell_boundary(c["track"], times[ci])
        kept_cells.append(ci)
    ok_tasks = [t for t in ok_tasks if t["cell_i"] in bounds]
    del times, res0
    progress("%s pass 0 done: %d cells kept, %d instruments" % (tf, len(kept_cells), len(ok_tasks)))
    # run id (after the cheap checks; a crash from here on burns the ID)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = "S3av-trail-apart-" + tf
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = loader
    run["addendum13_sha256"] = ADDENDUM_SHA
    run["programme_file_sha256_at_start"] = hashlib.sha256(PROGRAMME_FILE.read_bytes()).hexdigest()
    run["readings_sha256"] = hashlib.sha256((HERE / "readings_3av.txt").read_bytes()).hexdigest()
    run["n_draws"] = a.n_draws
    run["seed"] = AVS.SEED
    rid = run.run_id
    date = time.strftime("%Y-%m-%d", time.gmtime())
    progress("%s run %s started (smoke=%s)" % (tf, rid, smoke))
    scratch = SCRATCH / ("run_" + rid)
    scratch.mkdir(parents=True, exist_ok=False)
    for t in ok_tasks:
        t.update(boundary=int(bounds[t["cell_i"]][0]), scratch=str(scratch), n_draws=a.n_draws)
    res = C.pool_map(inst_worker, ok_tasks, nproc=a.nproc)
    per_cell = {ci: [] for ci in kept_cells}
    for tk, r in zip(ok_tasks, res):
        if "error" in r:
            errors.append({"tf": tf, "track": cells[tk["cell_i"]]["track"], "group": cells[tk["cell_i"]]["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
        else:
            per_cell[tk["cell_i"]].append(r)
    progress("%s run %s phase 1 done: %d instruments, %.0fs" % (tf, rid, sum(len(v) for v in per_cell.values()), time.time() - t0))
    all_ok = [r for v in per_cell.values() for r in v]
    date_range = "%s .. %s (discovery, %s bars; long track to 2018-12-31)" % (dl.epoch_text(min(r["ginfo"]["t_first"] for r in all_ok), True), dl.epoch_text(max(r["ginfo"]["t_last"] for r in all_ok), True), tf)
    footer = runlog.figure_footer(rid, dh, date_range) + " | " + loader + " | cost model cm-mt5-0.1"
    outputs = []

    def table(df, name):
        p = tabs / ("av_%s_%s" % (rid, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    # ------------------------------------------------------------------ phase 2
    frames, dets, per_draw, cell_rows_, inst_rows, info_rows = [], [], [], [], [], []
    inst_off = 0
    cname = {}
    for ci in kept_cells:
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        cname[ci] = cell
        bnd, share, how = bounds[ci]
        cell_rows_.append({"tf": tf, "track": c["track"], "group": c["group"], "cell": cell, "n_instruments": len(per_cell[ci]), "boundary_epoch": int(bnd), "boundary_date": str(pd.Timestamp(int(bnd), unit="s").date()),
                           "boundary_rule": how, "share_bars_before_fixed_date": share, "instruments": ",".join(r["ginfo"]["symbol"] for r in per_cell[ci])})
        for k, r in enumerate(per_cell[ci]):
            with open(r["path"], "rb") as fh:
                z = pickle.load(fh)
            for nm, lst in (("trades", frames), ("det", dets)):
                df = z[nm]
                if len(df):
                    df = df.copy()
                    df["cell_i"] = np.int8(ci)
                    df["inst"] = np.int32(inst_off + k)
                    df["part"] = (df["t_entry"].to_numpy() >= bnd).astype(np.int8)
                    lst.append(df)
            inst_rows.append({"cell": cell, **r["ginfo"]})
            inf = r["info"].copy()
            inf.insert(0, "cell", cell)
            info_rows.append(inf)
        inst_off += len(per_cell[ci])
    ALL = pd.concat(frames, ignore_index=True)
    DET = pd.concat(dets, ignore_index=True)
    del frames, dets
    progress("%s run %s trades loaded: %d rows" % (tf, rid, len(ALL)))
    for ci in kept_cells:
        c = cells[ci]
        cell = cname[ci]
        bnd = bounds[ci][0]
        Tc = ALL[ALL["cell_i"] == ci]
        gz = Tc.groupby(["entry", "exit", "draw", "zero"], sort=True).indices
        for e in (1, 2, 3):
            for x in range(1, 6):
                for d in (range(AVS.N_DRAWS if a.n_draws == AVS.N_DRAWS else a.n_draws) if e == 2 else [-1]):
                    gc = Tc.iloc[gz[(e, x, d, False)]] if (e, x, d, False) in gz else Tc.iloc[0:0]
                    g0 = Tc.iloc[gz[(e, x, d, True)]] if (e, x, d, True) in gz else Tc.iloc[0:0]
                    s = AT.definition_stats(gc, g0, bnd)
                    en, ex = AR.CODE_ENTRY[e], AR.CODE_EXIT[x]
                    per_draw.append({"tf": tf, "track": c["track"], "group": c["group"], "cell": cell, "setup": en, "filter": "-", "exit": ex,
                                     "variant_id": AT.variant_id(en, ex, tf, c["track"], c["group"]), "draw": d, **s})
    PD = pd.DataFrame(per_draw)
    wide = AT.build_wide(PD)
    wide["definition"] = wide["setup"].map(AT.ENTRY_NAMES) + " | " + wide["exit"].map(AT.EXIT_NAMES)
    assert wide["variant_id"].is_unique
    n_expected = 3 * 5 * len(kept_cells)
    assert len(wide) == n_expected, (len(wide), n_expected)
    counts = stats.counts_table(wide)
    posc = AT.positive_counts(wide)
    passers = wide[wide["pass_A"]]
    bench = AT.benchmark(wide, PD) if len(passers) else pd.DataFrame()
    progress("%s run %s phase 2 stats: %d definitions x cells, %d part-A passers, %d survivors" % (tf, rid, len(wide), len(passers), int(wide["survivor"].sum())))
    # pooled tables
    pt = AT.pooled_table(ALL, tf)
    exits_tab, entries_tab = AT.exits_on_same_entries(pt), AT.entries_under_same_exit(pt)
    contrib = AT.trail_contribution(ALL, tf)
    vs_rand = AT.trail_vs_random(ALL, tf)
    d1 = DET[(DET["entry"] == 1) & (DET["exit"] == AR.EXIT_CODE["T1"]) & (~DET["zero"])]
    p1_stage, p1_mfe, p1_reach = AT.part1_tables(d1, ALL, tf)
    # reproduction against the 3u runs
    rep = reproduction(wide, tf)
    # declines
    inf = pd.concat(info_rows, ignore_index=True)
    inf["entry"] = inf["entry"].map(AR.CODE_ENTRY)
    inf["exit"] = inf["exit"].map(AR.CODE_EXIT)
    decl = inf[~inf["zero"]].groupby(["entry", "exit"], as_index=False)[["orders_unit1", "filled", "decl_min_lot", "decl_beyond_stop", "decl_hour"]].sum()
    decl["note"] = "E2: sum over %d draws" % a.n_draws
    # ------------------------------------------------------------------ write
    table(wide, "definitions.csv.gz")
    table(PD, "definitions_per_draw.csv.gz")
    table(counts, "counts.csv")
    table(posc, "counts_positive_after_cost_and_zero_cost.csv")
    table(passers, "partA_passers.csv")
    table(bench, "benchmark_partA_passers.csv")
    table(pt, "pooled_by_definition.csv")
    table(exits_tab, "summary_exits_on_the_same_entries.csv")
    table(entries_tab, "summary_entries_under_the_same_exit.csv")
    table(contrib, "trail_contribution.csv")
    table(vs_rand, "trail_vs_random_entries.csv")
    table(p1_stage, "part1_by_final_stage.csv")
    table(p1_mfe, "part1_largest_favourable_move.csv")
    table(p1_reach, "part1_trades_that_reached_1_2_3R.csv")
    table(rep, "reproduction_vs_3u.csv")
    table(decl, "declines.csv")
    table(pd.DataFrame(cell_rows_), "cells.csv")
    table(pd.DataFrame(inst_rows), "instruments.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # registry
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    regdf = []
    for r in wide.itertuples():
        regdf.append({"variant_id": r.variant_id, "run_id": rid, "date": date, "phase": "3", "family": FAMILY,
                      "rules_hash": hashlib.sha256(AT.rules_text(r.setup, r.exit, tf, ADDENDUM_SHA, loader).encode()).hexdigest(), "instrument_group": r.cell, "timeframe": tf,
                      "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(round(r.n_all)) if r.n_all == r.n_all else 0,
                      "win_rate": f(r.win_rate_all), "profit_factor": f(r.pf_all), "reward_risk": f(r.reward_risk_all), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                      "score": "", "passes_gates": str(bool(r.survivor))})
    regdf = pd.DataFrame(regdf, columns=R3.REG_COLS)
    reg_path = None
    if not a.no_registry and not smoke:
        reg_path = REG_PATH
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(regdf["variant_id"]), "variant ids exist already"
            regdf = pd.concat([old, regdf.astype(str).replace("nan", "")], ignore_index=True)
        else:
            regdf = regdf.astype(str).replace("nan", "")
        regdf.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    shutil.rmtree(scratch, ignore_errors=True)
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "tf": tf, "loader_rules": loader, "n_definitions_x_cells": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(wide["survivor"].sum()), "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, "raw_trade_cache_deleted": True,
             "reproduction_E1T1_E1T3_all_match": bool(rep["match"].all()) if len(rep) else None,
             "random_benchmark": "run for %d part-A passers" % len(passers) if len(passers) else "not needed: no part-A passer"}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    progress("%s run %s finished: definitions=%d partA_passers=%d survivors=%d reproduction_match=%s wall=%.0fs" % (tf, rid, len(wide), len(passers), int(wide["survivor"].sum()), notes["reproduction_E1T1_E1T3_all_match"], wall))
    print("RESULT %s tf=%s definitions_x_cells=%d partA_passers=%d survivors=%d reproduction_match=%s wall=%.0fs" % (rid, tf, len(wide), len(passers), int(wide["survivor"].sum()), notes["reproduction_E1T1_E1T3_all_match"], wall))
    return rid


def reproduction(wide, tf):
    """E1 x T1 against 3u '3 LIVE no adds' (exit NOADD) and E1 x T3 against '6 ENTRY' per cell: n and mean R of parts A and B (3u tables store 6 significant digits)."""
    src = pd.read_csv(HERE / "tables" / ("cz34_%s_definitions.csv.gz" % tf.lower()), comment="#")
    rows = []
    for ex, mode, name in (("T1", "NOADD", "3 LIVE no adds"), ("T3", "ENTRY", "6 ENTRY")):
        mine = wide[(wide["setup"] == "E1") & (wide["exit"] == ex)].set_index("cell")
        old = src[src["exit"] == mode].set_index("cell")
        for cell in mine.index:
            if cell not in old.index:
                rows.append({"tf": tf, "cell": cell, "definition": "E1 x %s vs %s" % (ex, name), "match": False, "note": "cell not in 3u table"})
                continue
            r = {"tf": tf, "cell": cell, "definition": "E1 x %s vs 3u %s" % (ex, name)}
            ok = True
            for p in ("A", "B"):
                r["n_%s" % p], r["n_%s_3u" % p] = int(mine.loc[cell, "n_%s" % p]), int(old.loc[cell, "n_%s" % p])
                r["mean_r_%s" % p], r["mean_r_%s_3u" % p] = mine.loc[cell, "mean_r_%s" % p], old.loc[cell, "mean_r_%s" % p]
                r["diff_mean_r_%s" % p] = r["mean_r_%s" % p] - r["mean_r_%s_3u" % p]
                ok &= (r["n_%s" % p] == r["n_%s_3u" % p]) and abs(r["diff_mean_r_%s" % p]) < 2e-6
            r["match"], r["note"] = bool(ok), ""
            rows.append(r)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
