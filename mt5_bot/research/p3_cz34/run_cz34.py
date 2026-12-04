# -*- coding: utf-8 -*-
"""Programme v1.27 s3u: the owner's strategy CZ-3.4 exactly as written, six counted definitions on every harness cell of one timeframe.

    python research/p3_cz34/run_cz34.py --tf M15|H1|H4|D1 [--nproc 2] [--limit N --out DIR (smoke)] [--no-registry]

One logged run per timeframe. Phase 1 per instrument (worker): features, six definitions at real costs and at zero cost (same signals; the zero-cost
pass is part of the run and not counted), the ENTRY cross-check against the screening kernel. Phase 2 per cell: statistics, survivor rule (s3c).
Smoke runs (--limit) REQUIRE --out and write no registry rows; nothing of a smoke run may be read or acted on."""
import collections
import argparse
import hashlib
import os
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
from research.p3_cz34 import crosscheck as XC  # noqa: E402
from research.p3_cz34 import profiles as PF  # noqa: E402
from research.p3_cz34 import runner as RN  # noqa: E402
from research.p3_cz34 import strategy as ST  # noqa: E402
from research.p3_cz34 import units as UN  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_structures import data as D  # noqa: E402

REQUIRED_LOADER = "loader rules v5: D-034, D-035, M15, D-046, D-056, D-057, D-061"
LOADER = H.loader_rules_version()
assert LOADER == REQUIRED_LOADER, "loader rules are %r, required %r: no run may start" % (LOADER, REQUIRED_LOADER)
PROGRAMME_SHA = "38777c641970177f22804e21fac77b31da56f1010f0922ef5237f08ba2610bca"          # programme v1.33 (v1.31 for runs P3-0121 to P3-0123)
PROGRAMME_FILE = Path(__file__).resolve().parents[2] / "library" / "00_phase3_programme.md"
assert hashlib.sha256(PROGRAMME_FILE.read_bytes()).hexdigest() == PROGRAMME_SHA, "the programme is not v1.33: no run may start"
SCRIPT = "research/p3_cz34/run_cz34.py"
REG_PATH = MT5 / "reports" / "registry_stage3u.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
PROFILE_TABLE = HERE / "tables" / "profile_table.csv"
FAMILY, TAG = "s3u_cz34", "CZ34-S3U"
DEF_NAMES = {"TV": "1 TV", "LIVE": "2 LIVE", "NOADD": "3 LIVE no adds", "AA": "4 LIVE only A and A+", "APLUS": "5 LIVE only A+", "ENTRY": "6 ENTRY"}


GROUP_FILES = {"M15": MT5 / "research" / "p3_gaps" / "m15_commodity_metal_group.txt", "H1": HERE / "h1_commodity_metal_group.txt"}          # s3z part 2: lists written before the run


def commodity_metal_cells(tf):
    """One cell: every commodity and metal instrument of the list file with history on the timeframe (programme s3z); a boundary by the calendar rule on pooled trade times (track 'mixed')."""
    syms = [x.strip() for x in GROUP_FILES[tf].read_text().split() if x.strip()]
    cm = pd.read_csv(M.COST_MAP).set_index("symbol")
    rows, dropped = [], []
    for s in syms:
        try:
            b = H.load_unit(cm.loc[s, "file_name"], tf)
        except Exception as e:                                      # noqa: BLE001
            dropped.append({"tf": tf, "track": "mixed", "group": "commodity_metal", "symbol": s, "error": "no %s history: %s" % (tf, e)})
            continue
        rows.append({"symbol": s, "file_name": cm.loc[s, "file_name"], "group": "commodity", "track": "mixed", "n_bars": int(len(b))})
    return [{"tf": tf, "track": "mixed", "group": "commodity_metal", "rows": rows, "dropped": dropped, "row_group": "commodity"}]


def cells_of(tf, group=None):
    if group == "commodity_metal":
        return commodity_metal_cells(tf)
    if tf == "M15":
        return [{"tf": "M15", "track": c["track"], "group": c["group"], "rows": c["rows"], "dropped": []} for c in M.universe()[0]]
    return V.cell_rows(tf)


def vid(mode, tf, track, group):
    return "%s-%s-%s-%s-%s" % ("CZ34Z" if group == "commodity_metal" else "CZ34", mode, tf, track, group)


def rules_text(mode, tf):
    return ("S3u CZ-3.4 (owner's strategy, programme v1.27) | definition %s | %s | HTF M15->H4, H1,H4->D1, D1->W1 | 10,000 USD per instrument, A+ 0.5%% A 0.40%% B 0.30%% C 0.16%% add 0.225%% | "
            "fill at next open, spread, commission, financing | profile table %s | %s | cm-mt5-0.1" % (DEF_NAMES[mode], tf, hashlib.sha256(PROFILE_TABLE.read_bytes()).hexdigest()[:16], LOADER))


# ------------------------------------------------------------------------------------------ phase 1
def _release():
    """Give freed memory back to the system after every simulation (I-memory: glibc keeps the freed pages of the many short-lived arrays; measured 0.25 GB per M15 instrument without it)."""
    import ctypes
    import gc
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        pass


def inst_worker(task):
    tf, row = task["tf"], task["row"]
    st, _ = C.cost_tables()
    specs = D.specs_all()
    conv = {}
    try:
        cz = UN.prep(row, tf, st, specs, conv)
    except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"error": "%s: %s" % (type(e).__name__, str(e)[:200]), "row": row}
    pt = pd.read_csv(PROFILE_TABLE).set_index("symbol")
    assert pt.loc[cz.unit.symbol, "profile"] == cz.profile, "profile of %s differs from the table written before the run" % cz.unit.symbol
    f, u = cz.f, cz.unit
    eps, cnt = [], []
    for mode in ST.MODES:
        for zero in (False, True):
            ep, res, s = RN.run(cz, tf, mode, conv, zero_cost=zero)
            res_counters, res_costs, decl = dict(res.counters), dict(res.costs), dict(s.decl)
            cnt_orders = collections.defaultdict(int, s.cnt)
            del res, s
            _release()
            ep = ep.assign(mode=mode, zero=zero)
            eps.append(ep)
            c = {"symbol": u.symbol, "mode": mode, "zero": zero, "orders_unit1": cnt_orders["orders_unit1"], "orders_add": cnt_orders["orders_add"],
                 "filled_unit1": int(len(ep)), "cost_spread": res_costs["spread"], "cost_commission": res_costs["commission"], "cost_swap": res_costs["swap_cost"]}
            c.update({"engine_" + k: v for k, v in res_counters.items()})
            for (g, why), n in decl.items():
                c["decl_%s_g%d" % (why, g)] = n
            cnt.append(c)
    xc = XC.compare(cz, tf, conv)
    sig = {"symbol": u.symbol}
    for g in (1, 2, 3, 4):
        sig["long_grade%d" % g], sig["short_grade%d" % g] = int((f["gradeB"] == g).sum()), int((f["gradeS"] == g).sum())
        sig["raw_long_grade%d" % g], sig["raw_short_grade%d" % g] = int((f["rawB"] == g).sum()), int((f["rawS"] == g).sum())
    info = {"symbol": u.symbol, "group": cz.group, "profile": cz.profile, "profile_how": cz.profile_how, "n_bars": int(len(u.t)), "t_first": int(u.t[0]), "t_last": int(u.t[-1]),
            "htf_chart_bars_without_own_htf_bar_share": cz.htf_gap_share, "zones_max": int(f["n_zones"].max()), "zones_registered": int(f["n_reg"].sum()), "zones_merged": int(f["n_merge"].sum()),
            "n_entry_fail_bars": int(u.n_fail), "comm_known": bool(u.known_comm), "mintick": cz.mintick, "volume_min": cz.spec.volume_min, "bars_with_chop_lock_share": float(np.nanmean(f["chop"])),
            "tick_volume_missing_share": float((f["v"] <= 0).mean())}
    out = {"info": info, "eps": pd.concat(eps, ignore_index=True), "cnt": cnt, "xc": xc, "sig": sig, "row": row, "times": u.t.copy()}
    del cz, u, f, eps
    _release()
    return out


# ------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", required=True, choices=["M15", "H1", "H4", "D1"])
    ap.add_argument("--group", default=None, choices=[None, "commodity_metal"], help="s3z part 2: the commodity and metal cell of H1 or M15 (list file written before the run)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    assert a.nproc <= 2, "at most two processes"
    smoke = bool(a.limit)
    z = a.group == "commodity_metal"
    assert not z or a.tf in GROUP_FILES, "s3z part 2 runs on H1 and M15 only"
    reg_path0, family, tag, pre = (MT5 / "reports" / "registry_stage3z.csv.gz", "s3z_cz34_commodity_metal", "CZ34-S3Z", "cz34z_") if z else (REG_PATH, FAMILY, TAG, "cz34_")
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    assert PROFILE_TABLE.exists(), "the profile table must be written before the first run"
    t0 = time.time()
    tf = a.tf
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = ("S3z-CZ34-commodity-metal-" if z else "S3u-CZ34-") + tf
    if z:
        run["commodity_group_file"] = str(GROUP_FILES[tf].relative_to(MT5))
        run["commodity_group_file_sha256"] = hashlib.sha256(GROUP_FILES[tf].read_bytes()).hexdigest()
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = LOADER
    run["programme_sha256"] = PROGRAMME_SHA
    run["profile_table_sha256"] = hashlib.sha256(PROFILE_TABLE.read_bytes()).hexdigest()
    date = time.strftime("%Y-%m-%d", time.gmtime())
    outputs = []
    date_range = "pending"
    cells = cells_of(tf, a.group)
    errors, tasks = [], []
    for ci, c in enumerate(cells):
        for d in c.get("dropped", []):
            errors.append(d)
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            tasks.append({"tf": tf, "cell_i": ci, "inst_i": ii, "row": {**r, "group": c.get("row_group", c["group"])}})
    res = C.pool_map(inst_worker, tasks, nproc=a.nproc)
    per_cell = {ci: [] for ci in range(len(cells))}
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"tf": tf, "track": cells[tk["cell_i"]]["track"], "group": cells[tk["cell_i"]]["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
        else:
            per_cell[tk["cell_i"]].append(r)
    all_ok = [r for v in per_cell.values() for r in v]
    if all_ok:
        date_range = "%s .. %s (discovery, %s bars; long track to 2018-12-31)" % (dl.epoch_text(min(r["info"]["t_first"] for r in all_ok), True),
                                                                              dl.epoch_text(max(r["info"]["t_last"] for r in all_ok), True), tf)
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + LOADER + " | cost model cm-mt5-0.1"

    def table(df, name):
        p = tabs / ("%s%s_%s" % (pre, tf.lower(), name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    print("phase 1 done: %d instruments, %.0fs" % (len(all_ok), time.time() - t0), flush=True)
    # ------------------------------------------------------------------ phase 2 per cell
    rows, rows0, ep_all, ep0_all, reg, inst_rows, cnt_rows, xc_rows, sig_rows, cell_rows_ = [], [], [], [], [], [], [], [], [], []
    for ci, c in enumerate(cells):
        rs = per_cell[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        if len(rs) < (C.MIN_GROUP if not smoke else 1):
            errors.append({"tf": tf, "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(rs), C.MIN_GROUP)})
            continue
        bnd, share, how = H.cell_boundary("recent" if c["track"] == "mixed" else c["track"], [r["times"] for r in rs])          # mixed cells use the recent track date, as in s3x
        cell_rows_.append({"tf": tf, "track": c["track"], "group": c["group"], "cell": cell, "n_instruments": len(rs), "boundary_epoch": int(bnd),
                           "boundary_date": str(pd.Timestamp(int(bnd), unit="s").date()), "boundary_rule": how, "share_bars_before_fixed_date": share,
                           "instruments": ",".join(r["info"]["symbol"] for r in rs)})
        for k, r in enumerate(rs):
            inst_rows.append({"cell": cell, **r["info"]})
            cnt_rows += [{"cell": cell, **x} for x in r["cnt"]]
            xc_rows.append({"cell": cell, **r["xc"]})
            sig_rows.append({"cell": cell, **r["sig"]})
        eps = pd.concat([r["eps"].assign(inst=k, cell=cell) for k, r in enumerate(rs)], ignore_index=True)
        eps = eps[eps["exit_reason"] != "end"] if len(eps) else eps
        head_cols = {"tf": tf, "track": c["track"], "group": c["group"], "cell": cell, "setup": "CZ34", "filter": "-"}
        for mode in ST.MODES:
            for zero, sink in ((False, rows), (True, rows0)):
                e = eps[(eps["mode"] == mode) & (eps["zero"] == zero)] if len(eps) else eps
                arr = {"t_entry": e["t_entry"].to_numpy(np.int64) if len(e) else np.zeros(0, np.int64), "t_exit": e["t_exit"].to_numpy(np.int64) if len(e) else np.zeros(0, np.int64),
                       "r": e["r"].to_numpy(float) if len(e) else np.zeros(0), "side": e["side"].to_numpy(int) if len(e) else np.zeros(0, int),
                       "inst": e["inst"].to_numpy(int) if len(e) else np.zeros(0, int), "stop_a": e["stop_a"].to_numpy(float) if len(e) else np.zeros(0),
                       "floor": np.zeros(len(e))}
                head = {**head_cols, "exit": mode, "variant_id": vid(mode, tf, c["track"], c["group"])}
                for q in stats.definition_rows(arr, bnd):
                    sink.append({**head, **q})
                if not zero:
                    rr = arr["r"]
                    reg.append({**head, "n_trades": int(len(rr)), "win_rate": float((rr > 0).mean()) if len(rr) else np.nan, "profit_factor": V.profit_factor(rr) if len(rr) else np.nan,
                                "reward_risk": stats.reward_risk(rr)})
        ep_all.append(eps[~eps["zero"]].drop(columns=["zero"]))
        ep0_all.append(eps[eps["zero"]][["cell", "mode", "symbol", "inst", "sig_bar", "fill_bar", "t_entry", "t_exit", "r", "net", "side", "grade"]])
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(pd.DataFrame(rows0))
    zc = wide0[["variant_id", "n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all"]].rename(columns={k: k + "_zero" for k in ("n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all")})
    wide = wide.merge(zc, on="variant_id", how="left")
    wide["definition"] = wide["exit"].map(DEF_NAMES)
    counts = stats.counts_table(wide)
    print("phase 2 done: %d definition x cell rows, %d part-A passers, %d survivors" % (len(wide), int(wide["pass_A"].sum()), int(wide["survivor"].sum())), flush=True)
    passers = wide[wide["pass_A"]]
    table(results, "results.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(pd.DataFrame(cell_rows_), "cells.csv")
    table(pd.DataFrame(inst_rows), "instruments.csv")
    table(pd.DataFrame(sig_rows), "signals.csv")
    table(pd.DataFrame(cnt_rows), "counters.csv.gz")
    table(pd.DataFrame(xc_rows), "crosscheck_entry_vs_kernel.csv")
    table(pd.concat(ep_all, ignore_index=True) if ep_all else pd.DataFrame(), "episodes.csv.gz")
    table(pd.concat(ep0_all, ignore_index=True) if ep0_all else pd.DataFrame(), "episodes_zero_cost.csv.gz")
    table(passers, "partA_passers.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    # ------------------------------------------------------------------ registry
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    regdf = []
    surv = dict(zip(wide["variant_id"], wide["survivor"]))
    for r in reg:
        regdf.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": family,
                      "rules_hash": hashlib.sha256(rules_text(r["exit"], tf).encode()).hexdigest(), "instrument_group": r["cell"], "timeframe": tf, "direction": "both",
                      "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]),
                      "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "", "profitable_months_pct": "",
                      "score": "", "passes_gates": str(bool(surv[r["variant_id"]]))})
    regdf = pd.DataFrame(regdf, columns=R3.REG_COLS)
    assert regdf["variant_id"].is_unique
    reg_path = None
    if not a.no_registry and not smoke and len(regdf):
        reg_path = reg_path0
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(regdf["variant_id"]), "variant ids exist already"
            regdf = pd.concat([old, regdf.astype(str).replace("nan", "")], ignore_index=True)
        regdf.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "tf": tf, "loader_rules": LOADER, "n_definitions_x_cells": int(len(wide)), "n_partA_passers": int(len(passers)),
             "n_survivors": int(wide["survivor"].sum()), "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None,
             "profile_table_sha256": run["profile_table_sha256"], "random_benchmark": "pending: run after phase 2 for part-A passers" if len(passers) else "not needed: no part-A passer"}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if reg_path:
        rules_hash = hashlib.sha256("".join(sorted(regdf["rules_hash"][regdf["run_id"] == run.run_id].unique())).encode()).hexdigest()
        cols = {"variant_id": "%s:%s" % (tag, run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": family, "rules_hash": rules_hash, "instrument_group": "all",
                "timeframe": tf, "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(int(len(wide)))}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s tf=%s definitions_x_cells=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, tf, len(wide), len(passers), int(wide["survivor"].sum()), wall))
    return run.run_id


if __name__ == "__main__":
    main()
