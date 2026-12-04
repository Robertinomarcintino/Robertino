# -*- coding: utf-8 -*-
"""s3ad (programme addendum 1): the two rule survivors of run P3-0050 on the loader rules now in force. One logged run; the module's own code (pipeline.py, kernel.py, stats) is not changed.

    python research/p3_stopaudit/run_s3ad.py [--out DIR --runs-root DIR (smoke)] [--limit N] [--nproc 2] [--no-registry]

The two definitions (survivors of P3-0050, table survivors.csv): I3-none-P3-D1-recent:share_us and I3-none-N0-D1-recent:share_us (setup I3, filter none, stop variants P3 and N0, D1, cell recent:share_us).
They are run in their own cell (every instrument of the harness cell D1 recent:share_us under loader rules v5), once. The base E1 definition and the other variants are computed by the module's
kernel as part of the same call and are NOT reported or counted, except E1 as an uncounted reference. Reported: parts A and B now (the survivor rule of s3c), the random benchmark of P3
(500 sets, the section 3c benchmark of the module; run whether or not P3 passes part A: decided before the run), by instrument and by year. N0 has no stop and cannot be benchmarked (decision 12 of P3-0050)."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/numba_cache_stopaudit")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_segments import common_seg as CS  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_stopaudit import pipeline  # noqa: E402
from research.p3_stopaudit import run_stage3j as J  # noqa: E402

SCRIPT = "research/p3_stopaudit/run_s3ad.py"
REG_PATH = MT5 / "reports" / "registry_stage3ad.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3ad_stopaudit_v5"
SETUP, FILT, VARIANTS = "I3", "none", ("P3", "N0")
BEFORE = {"P3": {"n_A": 926, "mean_r_A": 0.191456, "t_weekly_A": 3.11181, "share_inst_pos_A": 0.77686, "n_B": 681, "mean_r_B": 0.129165, "t_weekly_B": 2.04299, "share_inst_pos_B": 0.603687,
                 "pct_mean_A": 100.0, "pct_t_A": 69.2, "pct_mean_B": 76.4, "pct_t_B": 26.0},
          "N0": {"n_A": 926, "mean_r_A": 0.722746, "t_weekly_A": 3.01159, "share_inst_pos_A": 0.768595, "n_B": 588, "mean_r_B": 1.35289, "t_weekly_B": 7.06252, "share_inst_pos_B": 0.900498}}


def summary_row(cols: dict) -> bytes:
    header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
    vals = [str(cols.get(k, "")) for k in header]
    assert not any("," in v or "\n" in v for v in vals) and len(vals) == 21
    return (",".join(vals) + "\n").encode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-bench-sets", type=int, default=500)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not (a.out and a.runs_root):
        ap.error("smoke runs need --out and --runs-root")
    assert smoke or H.loader_rules_version() == CS.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    hashes = CS.assert_programme(smoke)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3ad-stopaudit-v5"
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    run["loader_rules"] = H.loader_rules_version()
    run.update({k: v for k, v in hashes.items() if k != "universe_sha256"})
    date = time.strftime("%Y-%m-%d", time.gmtime())
    outputs, errors = [], []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / ("ad_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    cell = [c for c in V.cell_rows("D1") if c["group"] == "share_us" and c["track"] == "recent"]
    assert len(cell) == 1, "cell D1 recent:share_us not found"
    c = cell[0]
    errors.extend(c.get("dropped", []))
    # the module's instrument worker loops over every filter of the timeframe, so the base list holds I3 with each of its filters; only (I3, none) is reported and counted
    bdefs = [(s_, f_) for s_, f_ in pipeline.base_definitions("D1", "share_us") if s_ == SETUP]
    assert (SETUP, FILT) in bdefs, "I3-none is not a definition of the cell"
    defs = [(s_, f_, v) for s_, f_ in bdefs for v in pipeline.VARS]                  # definition index = base index * NV + variant index
    rows_in = c["rows"][:a.limit] if a.limit else c["rows"]
    tasks = [{"tf": "D1", "track": "recent", "group": "share_us", "row": r, "inst_idx": ii, "raw": str(raw), "bdefs": bdefs, "cell_i": 0} for ii, r in enumerate(rows_in)]
    res1 = C.pool_map(pipeline.inst_worker, tasks, nproc=a.nproc)
    names, infos = [], []
    for tk, r in zip(tasks, res1):
        if "error" in r:
            errors.append({"tf": "D1", "track": "recent", "group": "share_us", "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        errors.extend(r["errors"])
        names.append(r["name"])
        infos.append(r["info"])
    info_df = pd.DataFrame(infos)
    n_ok = len(names)
    assert n_ok >= (1 if smoke else C.MIN_GROUP), "cell dropped: %d instruments left" % n_ok
    assert set(info_df["broken_bar_rule"]) == {"D-046"}
    date_range = "%s .. %s (discovery; recent track to 2021-12-31; D-046)" % (dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))
    print("phase 1 done: %d instruments, E1 mismatches %d" % (n_ok, int(info_df["e1_mismatch"].sum())), flush=True)
    r2 = C.pool_map(pipeline.cell_stats_worker, [{"tf": "D1", "track": "recent", "group": "share_us", "raw": str(raw), "names": names, "defs": defs}], nproc=1)[0]
    assert "error" not in r2, r2.get("error")
    results = pd.DataFrame(r2["rows"])
    wide = stats.wide_table(results)
    cinfo = r2["info"]
    sel = wide[(wide["setup"] == SETUP) & (wide["filter"] == FILT) & wide["exit"].isin(VARIANTS + ("E1",))].copy()
    counted = sel[sel["exit"].isin(VARIANTS)].copy()
    ea, es = stats.chance(len(counted))
    counts = pd.DataFrame([{"tested": len(counted), "passed_A": int(counted["pass_A"].sum()), "survivors": int(counted["survivor"].sum()), "expected_passed_A_by_chance": ea,
                            "expected_survivors_by_chance": es}])
    # random benchmark of P3 and details of both (decided before the run)
    bnd = int(cinfo["boundary_epoch"])
    didx = {x: k for k, x in enumerate(defs)}
    items = [{"def_id": didx[(SETUP, FILT, v)], "exit": v, "variant_id": pipeline.variant_id(SETUP, FILT, v, "D1", "recent", "share_us"), "survivor": True,
              "obs": {"mean_A": float(sel[sel["exit"] == v]["mean_r_A"].iloc[0]), "t_A": float(sel[sel["exit"] == v]["t_weekly_A"].iloc[0]),
                      "mean_B": float(sel[sel["exit"] == v]["mean_r_B"].iloc[0]), "t_B": float(sel[sel["exit"] == v]["t_weekly_B"].iloc[0])}} for v in VARIANTS + ("E1",)]
    det = pipeline.detail_worker({"tf": "D1", "track": "recent", "group": "share_us", "raw": str(raw), "names": names, "boundary": bnd, "items": items})
    bi = [x for x in items if x["exit"] == "P3"]
    bres = pipeline.bench_worker({"tf": "D1", "track": "recent", "group": "share_us", "raw": str(raw), "names": names, "boundary": bnd, "cell_id": 0, "n_sets": a.n_bench_sets,
                                  "passers": [{"def_id": x["def_id"], "variant_id": x["variant_id"], "obs": x["obs"]} for x in bi]})
    bench = pd.DataFrame(bres["rows"])
    keep = ["variant_id", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B", "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A",
            "mean_r_long_B", "mean_r_short_B", "pass_A", "pass_B", "survivor"]
    now = sel[keep].merge(bench, on="variant_id", how="left")
    before = pd.DataFrame([{"exit": k, **v} for k, v in BEFORE.items()])
    table(now, "now.csv")
    table(before, "before_P3-0050.csv")
    table(counts, "counts.csv")
    table(pd.DataFrame(det["stats"]), "details.csv")
    table(pd.DataFrame(det["inst"]), "by_instrument.csv")
    table(pd.DataFrame(det["year"]), "by_year.csv")
    table(pd.DataFrame(r2["funnel"]), "signal_funnel.csv")
    table(pd.DataFrame([cinfo]), "cell.csv")
    table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    table(pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"]), "skipped_units.csv")
    ctx = SimpleNamespace(run_id=run.run_id, date=date, dh=dh)
    reg = J.registry_rows(ctx, [x for x in r2["reg"] if x["setup"] == SETUP and x["filter"] == FILT and x["exit"] in VARIANTS])
    reg["variant_id"] = reg["variant_id"] + "-v5"
    reg["family"] = FAMILY
    assert len(reg) == 2 and reg["variant_id"].is_unique
    reg_path = None
    if not a.no_registry:
        reg_path = REG_PATH if not smoke else out / "registry_stage3ad.csv.gz"
        assert not reg_path.exists(), "%s exists already" % reg_path
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    n_surv = int(counted["survivor"].sum())
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "n_instruments": n_ok,
                                                                                  "n_definitions_counted": len(counted), "n_partA_passers": int(counted["pass_A"].sum()), "n_survivors": n_surv,
                                                                                  "registry": str(reg_path) if reg_path else None, "loader_rules": H.loader_rules_version(),
                                                                                  "e1_mismatch": int(info_df["e1_mismatch"].sum()), **hashes})
    if not smoke and not a.no_registry:
        cols = {"variant_id": "STOPAUDIT-S3AD:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(), "instrument_group": "recent:share_us", "timeframe": "D1", "direction": "both",
                "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": "2"}
        with open(SUMMARY, "ab") as fh:
            fh.write(summary_row(cols))
    print("RESULT %s tested=%d passed_A=%d survivors=%d instruments=%d wall=%.0fs" % (run.run_id, len(counted), int(counted["pass_A"].sum()), n_surv, n_ok, time.time() - t0))
    return run.run_id


if __name__ == "__main__":
    main()
