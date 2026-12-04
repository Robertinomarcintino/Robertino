# -*- coding: utf-8 -*-
"""s3ar part 1 (COUNTED). One logged run.   python research/p3_macross/run_part1.py [--nproc 3] [--n-sets 500] [--out DIR] [--limit N] [--cells tf:track:group,...] [--no-registry]

216 definitions (18 length sets x 4 variations x 3 exits) per cell on the cells of cell_list.txt, real costs and zero cost (parts A and B), the survivor rule of s3c, the random benchmark of
every part-A passer (500 sets), the always-long comparison of every definition on the index cells, D-074 variants of the part-A passers, financing three ways. Cell by cell (raw trades under the
run folder's raw/ are deleted after each cell); tables of the whole run are written at the end."""
import argparse
import hashlib
import os
import shutil
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_macross_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_macross import common_ma as CM  # noqa: E402
from research.p3_macross import libma, ma  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import randbench, stats  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3ar.csv.gz"
NDEF = len(ma.definitions())


def free_gb(path) -> float:
    st = os.statvfs(str(path))
    return st.f_bavail * st.f_frsize / 1e9


def chunks(lst, n):
    return [lst[i:i + n] for i in range(0, len(lst), n)]


def process_cell(ci, c, a, raw_root, run_dir, nproc, smoke, log):
    """All phases of one cell; returns a dict of lists/frames (rows are the cell's part of the run's tables)."""
    tf, track, group = c["tf"], c["track"], c["group"]
    cell = "%s:%s" % (track, group)
    errors = [dict(e) for e in c.get("dropped", [])]
    rows_c = c["rows"][:a.limit] if a.limit else c["rows"]
    min_n = 1 if smoke else C.MIN_GROUP
    allk = list(range(NDEF))
    t1 = time.time()
    if free_gb(run_dir) < 4.0:
        raise RuntimeError("less than 4 GB free on /: stop and report")
    tasks = [{"tf": tf, "track": track, "group": group, "row": r, "inst_idx": ii, "raw": str(raw_root), "didx": allk} for ii, r in enumerate(rows_c)]
    res1 = C.pool_map(libma.inst_worker, tasks, nproc=nproc)
    names, infos, funnel = [], [], np.zeros((NDEF, 2 + libma.NST), np.int64)
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        if r.get("name") is None:
            continue
        names.append(r["name"])
        infos.append(r["info"])
        funnel += r["funnel"]
    if len(names) < min_n:
        if names:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left" % len(names)})
        else:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": "(cell)", "error": "cell dropped (D-034): 0 instruments left, minimum %d" % C.MIN_GROUP})
        shutil.rmtree(libma.cell_dir(raw_root, tf, track, group), ignore_errors=True)
        return {"dropped": True, "errors": errors, "cell": cell, "tf": tf, "track": track, "group": group}
    names.sort()
    # keep name <-> info order consistent
    infos.sort(key=lambda x: x["inst_idx"])
    symbols = [n_.split("_", 1)[1] for n_ in names]
    cr = libma.CellRaw(raw_root, tf, track, group, names, "net")
    bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, cr.times())
    bnd = int(bnd)
    kinds = {s[0]: s[1] for s in ma.LENGTH_SETS}
    log("  %s phase 1 done: %d instruments, %.0fs" % (cell, len(names), time.time() - t1))
    # ---- phase 2
    t2 = time.time()
    base = {"tf": tf, "track": track, "group": group, "raw": str(raw_root), "names": names, "boundary": bnd, "kinds": kinds, "symbols": symbols}
    res2 = C.pool_map(libma.cell_stats_worker, [{**base, "defs": ch} for ch in chunks(allk, 12)], nproc=nproc)
    for r in res2:
        if "error" in r:
            raise RuntimeError("stats worker: %s" % r["error"])
    rows = [x for r in res2 for x in r["rows"]]
    rows0 = [x for r in res2 for x in r["rows0"]]
    ext = [x for r in res2 for x in r["ext"]]
    years = pd.concat([r["years"] for r in res2 if len(r["years"])], ignore_index=True) if any(len(r["years"]) for r in res2) else pd.DataFrame()
    reg = [x for r in res2 for x in r["reg"]]
    results = pd.DataFrame(rows)
    wide = stats.wide_table(results)
    wide = wide.merge(results[["variant_id", "d"]].drop_duplicates("variant_id"), on="variant_id", how="left")
    log("  %s phase 2 done: %d definitions, %.0fs" % (cell, len(wide), time.time() - t2))
    # ---- phase 3: random benchmark of part-A passers, always-long comparison on index cells, detail of passers
    t3 = time.time()
    passers = wide[wide["pass_A"]]
    if a.force_pass:                      # smoke only: exercise the passer paths (benchmark, detail, D-074) on the three best part-A means
        passers = wide.nlargest(3, "mean_r_A")
    items = [{"def_id": int(r.d), "variant_id": r.variant_id, "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in passers.itertuples(index=False)]
    bnc = {"tf": tf, "track": track, "group": group, "raw": str(raw_root), "names": names, "boundary": bnd, "cell_id": ci, "n_sets": a.n_sets}
    tasks3 = [{**bnc, "passers": it} for it in chunks(items, 3)]
    brows = []
    for r in (C.pool_map(libma.bench_worker, tasks3, nproc=nproc) if tasks3 else []):
        if "error" in r:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": "(benchmark)", "error": r["error"]})
            continue
        brows += r["rows"]
    arows = []
    if group == "index":
        allitems = [{"def_id": int(r.d), "variant_id": r.variant_id, "obs": None} for r in wide.itertuples(index=False)]
        for r in C.pool_map(libma.bench_worker, [{**bnc, "passers": it, "long_only": True} for it in chunks(allitems, 4)], nproc=nproc):
            if "error" in r:
                errors.append({"tf": tf, "track": track, "group": group, "symbol": "(always-long)", "error": r["error"]})
                continue
            arows += r["rows"]
    detail = pd.DataFrame()
    if len(passers):
        dd = [r["byinst"] for r in C.pool_map(libma.cell_stats_worker, [{**base, "defs": [int(x) for x in ch], "ext": False, "by_instrument": True} for ch in chunks(list(passers["d"]), 6)], nproc=nproc)]
        dd = [x for x in dd if len(x)]
        detail = pd.concat(dd, ignore_index=True) if dd else pd.DataFrame()
    log("  %s phase 3 done: %d part-A passers, %.0fs" % (cell, len(passers), time.time() - t3))
    # ---- D-074 variants of the part-A passers (counted)
    x1_rows, x1_reg = [], []
    if len(passers):
        rawx = Path(raw_root) / "x1"
        dx = [int(x) for x in passers["d"]]
        tx = [{"tf": tf, "track": track, "group": group, "row": r, "inst_idx": ii, "raw": str(rawx), "didx": dx, "passes": ("net",), "d074": 1} for ii, r in enumerate(rows_c)]
        # the same instruments, in the same order and numbering as phase 1 (instruments that failed there fail here too and are skipped)
        okn = {n_.split("_", 1)[1]: n_ for n_ in names}
        keep = [t_ for t_ in tx if libma.safe(t_["row"]["symbol"]) in okn]
        res_x = C.pool_map(libma.inst_worker, keep, nproc=nproc)
        namesx = sorted(r["name"] for r in res_x if r.get("name"))
        assert namesx == names, "D-074 run loaded different instruments"
        bx = {**base, "raw": str(rawx), "zero": False, "ext": False, "suffix": "-X1"}
        for r in C.pool_map(libma.cell_stats_worker, [{**bx, "defs": ch} for ch in chunks(dx, 12)], nproc=nproc):
            x1_rows += r["rows"]
            x1_reg += r["reg"]
        shutil.rmtree(rawx, ignore_errors=True)
    shutil.rmtree(libma.cell_dir(raw_root, tf, track, group), ignore_errors=True)
    info = pd.DataFrame(infos)
    cinfo = {"tf": tf, "track": track, "group": group, "cell": cell, "n_instruments": len(names), "boundary_epoch": bnd, "boundary_rule": how, "share_bars_before_fixed_date": share,
             "t_first": int(info["t_first"].min()), "t_last": int(info["t_last"].max())}
    return {"dropped": False, "errors": errors, "cell": cell, "tf": tf, "track": track, "group": group, "results": results, "results0": pd.DataFrame(rows0), "ext": ext, "years": years, "reg": reg,
            "bench": brows, "always_long": arows, "detail": detail, "x1_results": pd.DataFrame(x1_rows), "x1_reg": x1_reg, "info": info, "cinfo": cinfo, "funnel": funnel,
            "wall": time.time() - t1}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=3)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--cells", default="", help="smoke only: comma list tf:track:group")
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--force-pass", action="store_true", help="smoke only: treat the three best part-A means of each cell as passers")
    a = ap.parse_args(argv)
    if a.force_pass and not (a.limit or a.cells):
        ap.error("--force-pass is for smoke runs only")
    smoke = bool(a.limit) or bool(a.cells)
    if smoke and not a.out:
        ap.error("smoke runs (--limit / --cells) need --out pointing at a scratch folder")
    hashes = CM.assert_frozen()
    dh = CM.assert_loader()
    cells = CM.build_cells()
    list_sha = CM.assert_cell_list(cells)
    only = set(x for x in a.cells.split(",") if x)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    run = runlog.new_run("P3", script=CM.SCRIPT1, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3ar-part1"
    run["source"] = "real"
    run["counted"] = True
    run["loader_rules"] = H.loader_rules_version()
    run["cost_model"] = CM.COST_MODEL
    run["cell_list_sha256"] = list_sha
    run["n_definitions_per_cell"] = NDEF
    run.update(hashes)
    runlog._write(run)
    logp = run.dir / "progress.log"

    def log(msg):
        print(msg, flush=True)
        with open(logp, "a") as f:
            f.write(msg + "\n")
    raw_root = run.dir / "raw"
    raw_root.mkdir(exist_ok=True)
    log("run %s started; cells %d; free %.1f GB" % (run.run_id, len(cells), free_gb(run.dir)))
    got = []
    for ci, c in enumerate(cells):
        if only and CM.cell_label(c) not in only:
            continue
        r = process_cell(ci, c, a, raw_root, run.dir, a.nproc, smoke, log)
        got.append((ci, r))
        log("cell %s done (%s) %.0fs, free %.1f GB" % (CM.cell_label(c), "dropped" if r["dropped"] else "ok", r.get("wall", 0), free_gb(run.dir)))
    shutil.rmtree(raw_root, ignore_errors=True)
    okc = [r for _, r in got if not r["dropped"]]
    errors = [e for _, r in got for e in r["errors"]]
    results = pd.concat([r["results"] for r in okc], ignore_index=True)
    results0 = pd.concat([r["results0"] for r in okc], ignore_index=True)
    wide = stats.wide_table(results)
    wide0 = stats.wide_table(results0)
    zc = wide0[["variant_id", "n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B",
                "mean_r_long_B", "n_short_B", "mean_r_short_B"]].rename(columns=lambda c_: c_ if c_ == "variant_id" else c_ + "_zero")
    wide = wide.merge(zc, on="variant_id", how="left")
    meta = results[["variant_id", "d", "length_kind"]].drop_duplicates("variant_id")
    wide = wide.merge(meta, on="variant_id", how="left")
    # D-074
    x1 = pd.concat([r["x1_results"] for r in okc if len(r["x1_results"])], ignore_index=True) if any(len(r["x1_results"]) for r in okc) else pd.DataFrame()
    wide["variant_x1_run"] = False
    wide["pass_A_x1"] = False
    if len(x1):
        wx = stats.wide_table(x1)
        wx["base_variant_id"] = wx["variant_id"].str[:-3]
        px = wx.set_index("base_variant_id")
        wide["variant_x1_run"] = wide["variant_id"].isin(px.index)
        wide["pass_A_x1"] = wide["variant_id"].map(px["pass_A"]).fillna(False).astype(bool)
        for col in ("n_A", "mean_r_A", "t_weekly_A", "n_B", "mean_r_B", "t_weekly_B"):
            wide[col + "_x1"] = wide["variant_id"].map(px[col])
    wide["pass_A_d074"] = wide["pass_A"] & (wide["pass_A_x1"] | ~wide["variant_x1_run"])
    wide["survivor_d074"] = wide["pass_A_d074"] & wide["pass_B"]
    counts = stats.counts_table(wide)
    date_range = ("%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31; M15 history rule; D-046)" %
                  (dl.epoch_text(int(min(r["cinfo"]["t_first"] for r in okc)), True), dl.epoch_text(int(max(r["cinfo"]["t_last"] for r in okc)), True)))
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version() + " | cell list sha256 " + list_sha
    outputs = []

    def table(df, name):
        p = tabs / ("ma_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    cells_df = pd.DataFrame([r["cinfo"] for r in okc])
    cells_df["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in cells_df["boundary_epoch"]]
    bench = pd.DataFrame([x for r in okc for x in r["bench"]])
    passers = wide[wide["pass_A"]]
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "mean_r_long_A",
            "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor", "variant_x1_run", "pass_A_x1", "pass_A_d074", "survivor_d074"]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    table(results, "results.csv.gz")
    table(results0, "results_zero_cost.csv.gz")
    table(wide, "definitions.csv.gz")
    table(counts, "counts.csv")
    table(pb, "partA_passers_benchmark.csv")
    table(wide[wide["survivor"]], "survivors.csv")
    table(pd.DataFrame([x for r in okc for x in r["always_long"]]), "always_long_index_cells.csv.gz")
    table(pd.DataFrame([x for r in okc for x in r["ext"]]), "ext_financing_holding.csv.gz")
    table(pd.concat([r["years"] for r in okc if len(r["years"])], ignore_index=True), "by_year.csv.gz")
    table(pd.concat([r["detail"] for r in okc if len(r["detail"])], ignore_index=True) if any(len(r["detail"]) for r in okc) else pd.DataFrame(), "partA_passers_by_instrument.csv.gz")
    table(x1 if len(x1) else pd.DataFrame(), "d074_variants_results.csv.gz")
    table(cells_df, "cells.csv")
    table(pd.concat([r["info"] for r in okc], ignore_index=True), "instruments.csv")
    fr = []
    for r in okc:
        f = pd.DataFrame(r["funnel"], columns=["signals", "signals_run"] + ["n_" + (n_ or "status%d" % q) for q, n_ in enumerate(ma.STATUS_NAMES)])
        f["d"] = np.arange(NDEF)
        f["cell"] = r["cell"]
        f["tf"] = r["tf"]
        fr.append(f)
    table(pd.concat(fr, ignore_index=True), "signal_funnel.csv.gz")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    reg_all = [x for r in okc for x in r["reg"]]
    x1_reg = [x for r in okc for x in r["x1_reg"]]
    date = time.strftime("%Y-%m-%d", time.gmtime())
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    reg = []
    for r in reg_all + x1_reg:
        dd = ma.definitions()[int(r["d"])]
        text = ma.rules_text(dd) + (" | D-074 variant: entry on the first bar after a break moved one bar later, time exit on the last bar before a break one bar earlier, XC exit on the first bar after a break one bar later" if r["variant_id"].endswith("-X1") else "")
        reg.append({"variant_id": r["variant_id"], "run_id": run.run_id, "date": date, "phase": "3", "family": CM.FAMILY, "rules_hash": hashlib.sha256(text.encode()).hexdigest(),
                    "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": CM.COST_MODEL,
                    "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "", "ann_return_pct": "",
                    "profitable_months_pct": "", "score": "", "passes_gates": ""})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    assert reg["variant_id"].is_unique
    assert len(reg) == len(wide) + len(x1_reg)
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3ar.csv.gz"
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    n_def = int(len(wide))
    assert n_def == NDEF * len(okc), (n_def, NDEF, len(okc))
    notes = {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "n_cells_run": len(okc), "n_definitions_x_cells_counted": n_def, "n_d074_variants_counted": int(len(x1_reg)),
             "n_partA_passers": int(len(passers)), "n_partA_passers_d074": int(wide["pass_A_d074"].sum()), "n_survivors": int(wide["survivor"].sum()), "n_survivors_d074": int(wide["survivor_d074"].sum()),
             "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "n_unit_errors": len(errors), "registry": str(reg_path) if reg_path else None, "cell_list_sha256": list_sha, **hashes}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    print("RESULT %s definitions_x_cells=%d d074_variants=%d partA_passers=%d survivors=%d wall=%.0fs" % (run.run_id, n_def, len(x1_reg), len(passers), int(wide["survivor"].sum()), time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
