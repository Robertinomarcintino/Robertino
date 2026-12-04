# -*- coding: utf-8 -*-
"""Setup library per weekday (programme addendum 6 s3ao part 3, addendum 8 s3aq). Three modes, in this order (the third refuses to run without the second):

  python research/p3_weekday_setups/run_ws.py --mode compare            [--nproc 2]   # step 1: unfiltered definitions through the weekday code path, current loader rules; condition (b); NOT counted
  python research/p3_weekday_setups/run_ws.py --mode union --compare-run P3-NNNN      # step 2: union of the five weekday versions vs the unfiltered definition (a), (c), verdict; NOT counted
  python research/p3_weekday_setups/run_ws.py --mode count --union-run P3-MMMM        # step 3: COUNTED run of the section the verdict allows (3ao part 3 if the trades are identical, 3aq if (a), (b), (c) hold)

Smoke runs (--limit N instruments per cell, or --source toy) REQUIRE --out (scratch outside the repo); nothing of them may be read for results.
Raw intermediates: runs/<run id>/raw (git-ignored). Nothing of research/p3_setups is changed; its workers for statistics and benchmark are called as they are."""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/ws_nb")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import defs, pipeline, randbench, stats  # noqa: E402
from research.p3_weekday_setups import common_ws as CW  # noqa: E402
from research.p3_weekday_setups import pipeline_ws as PW  # noqa: E402
from research.p3_weekday_setups import report_ws as RW  # noqa: E402
from research.p3_weekday_setups import ws  # noqa: E402

SUMMARY = MT5 / "reports" / "registry.csv"
SECTIONS = {"3aq": dict(reg="registry_stage3aq.csv.gz", family="s3aq_weekday_setups", prefix="WDS-S3AQ", name="s3aq (addendum 8)"),
            "3ao_part3": dict(reg="registry_stage3ao_part3.csv.gz", family="s3ao3_weekday_setups", prefix="WDS-S3AO3", name="s3ao part 3 (addendum 6)")}
DECISIONS = [
    "WS-1 weekday = ((epoch_seconds // 86400) + 3) % 7 of the signal bar's open time (server time); 0 Monday .. 4 Friday; Saturday 5 and Sunday 6 belong to no weekday definition",
    "WS-2 the weekday mask is applied to the signal rows after the definition's own trend/session filter and before the one-position rule; one position per weekday definition and instrument (addendum 8)",
    "WS-3 current loader rules: loader rules string and every unit frame (D-046, price_rule.rules_version) asserted equal to v5, as research/p3_rerun/run_rr.py",
    "WS-4/D-081 (lead) weekend-signal trades of the unfiltered definition are accounted for under (a), reported with number and share per cell; (c) applies to every other difference; the word-for-word (strict) result of (c) is reported beside",
    "WS-5 trades are identified by their signal row; a union-only trade is attributed to blocking only if a position (or pending order) of the unfiltered run was open at its signal bar (measured); an unfiltered-only trade is attributed if its weekday version had status blocked",
    "WS-6 complete base definition = all five weekdays have >=1 trade in parts A and B; best weekday A = highest mean R (ties: earliest); above the others in B = strictly above the unweighted mean of the other four (secondary: trade-weighted pool)",
    "WS-7 rank correlation = Spearman, average ranks, per complete base definition, constant vectors excluded and counted; strongest/weakest weekday definitions among n_A >= 200",
    "WS-8 random benchmark = unchanged stage-3 code (random entries on any weekday with the definition's realised counts, exits, costs and stop distances); cell id = position in P3-0028 cell table, definition id = index in this run's list",
    "WS-9 zero cost = the workers' spread 0 / commission 0 option of run_stage3_diag D1 (a rerun of the same definitions at zero cost; blocking may differ)",
]


def parse(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=("compare", "union", "count"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--n-sets", type=int, default=randbench.N_SETS)
    ap.add_argument("--source", default="real", choices=("real", "toy"))
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--compare-run", default=None)
    ap.add_argument("--union-run", default=None)
    a = ap.parse_args(argv)
    a.smoke = bool(a.limit or a.source == "toy")
    if a.smoke and not a.out:
        ap.error("smoke runs (--limit / --source toy) need --out pointing at a scratch folder")
    if a.nproc > 2:
        ap.error("at most 2 processes")
    return a


def runs_root(a):
    return Path(a.out) / "runs" if a.smoke else MT5 / "runs"


def read_run(a, rid):
    p = runs_root(a) / rid / "run.json"
    return json.load(open(p))


class Ctx:
    def __init__(self, a, argv):
        self.a = a
        self.t0 = time.time()
        self.hashes = CW.frozen_hashes()
        if a.source == "real":
            CW.install_loader_check()
            self.dh = CW.data_hash()
        else:
            self.dh = "toy-synthetic-no-market-data"
        self.out = Path(a.out) if a.out else HERE
        self.tabs = self.out / "tables"
        self.tabs.mkdir(parents=True, exist_ok=True)
        self.run = runlog.new_run("P3", script="research/p3_weekday_setups/run_ws.py", args=argv, data_hash=self.dh, export_name=C.EXPORT,
                                  runs_root=str(runs_root(a)) if a.smoke else None)
        self.run["study"] = "WS-" + a.mode
        self.run["source"] = a.source
        self.run["loader_rules"] = H.loader_rules_version() if a.source == "real" else "toy"
        self.run["loader_rules_required"] = CW.LOADER_RULES
        self.run.update(self.hashes)
        self.run["data_hash_asserted"] = self.dh
        self.run["decisions"] = DECISIONS
        self.outputs, self.errors = [], []
        self.date_range = "pending"
        self.date = time.strftime("%Y-%m-%d", time.gmtime())
        self.raw = self.run.dir / "raw"
        self.raw.mkdir(exist_ok=True)

    @property
    def rid(self):
        return self.run.run_id

    def footer(self):
        return runlog.figure_footer(self.rid, self.dh, self.date_range) + " | " + self.run["loader_rules"] + " | cost model cm-mt5-0.1"

    def table(self, df, name):
        p = self.tabs / ("ws_%s_%s" % (self.rid, name))
        R3.write_table(df, p, self.footer())
        self.outputs.append(str(p))
        return p

    def finish(self, notes, status=None):
        notes = {"wall_seconds": round(time.time() - self.t0, 1), "date_range": self.date_range, "smoke": self.a.smoke, "n_unit_errors": len(self.errors), **notes}
        runlog.finish_run(self.run, self.outputs, status or ("ok" if not self.errors else "ok_with_skips"), notes=notes)


def phase1(ctx, cells, defs_of, raw, fn, extra=None, zero=False):
    a = ctx.a
    tasks, tcell = [], []
    for ci, c in enumerate(cells):
        ctx.errors.extend(c.get("dropped", []))
        for ii, r in enumerate(c["rows"][:a.limit] if a.limit else c["rows"]):
            t = {"tf": c["tf"], "track": c["track"], "group": c["group"], "row": r, "inst_idx": ii, "raw": str(raw), "source": a.source, "defs": defs_of[ci],
                 "cell_i": ci}
            if zero:
                t["zero_cost"] = True
            t.update(extra or {})
            tasks.append(t)
            tcell.append(ci)
    res = C.pool_map(fn, tasks, nproc=a.nproc)
    return tasks, tcell, res


def collect(ctx, cells, tasks, tcell, res):
    names, infos, audit, results = {}, [], [], []
    for tk, ci, r in zip(tasks, tcell, res):
        if "error" in r:
            ctx.errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        ctx.errors.extend(r["errors"])
        names.setdefault(ci, []).append(r["name"])
        infos.append(r["info"])
        audit += r.get("audit", [])
        results.append((ci, r))
    return names, pd.DataFrame(infos), pd.DataFrame(audit), results


def ok_cells_of(ctx, cells, names):
    ok = []
    for ci, c in enumerate(cells):
        n = len(names.get(ci, []))
        if n < (C.MIN_GROUP if not ctx.a.smoke else 1):
            ctx.errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)",
                               "error": "cell dropped (D-034): %d instruments left, minimum %d" % (n, C.MIN_GROUP)})
            continue
        names[ci].sort()
        ok.append(ci)
    return ok


def stats_phase(ctx, cells, ok, names, defs_of, raw):
    tasks = [{"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "raw": str(raw), "names": names[ci], "defs": defs_of[ci]} for ci in ok]
    res = C.pool_map(pipeline.cell_stats_worker, tasks, nproc=ctx.a.nproc)
    rows, reg, funnel, cinfo = [], [], [], []
    for ci, r in zip(ok, res):
        if "error" in r:
            ctx.errors.append({"tf": cells[ci]["tf"], "track": cells[ci]["track"], "group": cells[ci]["group"], "symbol": "(cell)", "error": "stats: " + r["error"]})
            continue
        rows += r["rows"]
        reg += r["reg"]
        funnel += r["funnel"]
        cinfo.append(r["info"])
    results = pd.DataFrame(rows)
    return results, stats.wide_table(results), reg, funnel, pd.DataFrame(cinfo)


def zero_merge(wide, wide0):
    cols = ["n_A", "mean_r_A", "n_B", "mean_r_B", "n_all", "mean_r_all", "n_long_A", "mean_r_long_A", "n_short_A", "mean_r_short_A", "n_long_B", "mean_r_long_B",
            "n_short_B", "mean_r_short_B"]
    z = wide0[["variant_id"] + cols].rename(columns=lambda c: c if c == "variant_id" else c + "_zero")
    return wide.merge(z, on="variant_id", how="left")


def bench_phase(ctx, cells, ok, names, defs_of, raw, wide, cinfo):
    seed_ids = CW.cell_seed_ids(cells)
    passers = wide[wide["pass_A"]]
    tasks = []
    for ci in ok:
        c = cells[ci]
        cell = "%s:%s" % (c["track"], c["group"])
        p = passers[(passers["cell"] == cell)]
        didx = {x: k for k, x in enumerate(defs_of[ci])}
        bnd = int(cinfo[cinfo["cell"] == cell]["boundary_epoch"].iloc[0])
        items = [{"def_id": didx[(r.setup, r.filter, r.exit)], "exit": r.exit, "variant_id": r.variant_id,
                  "obs": {"mean_A": r.mean_r_A, "t_A": r.t_weekly_A, "mean_B": r.mean_r_B, "t_B": r.t_weekly_B}} for r in p.itertuples(index=False)]
        for q in range(0, len(items), 4):
            tasks.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "raw": str(raw), "names": names[ci], "boundary": bnd,
                          "cell_id": seed_ids[(c["tf"], c["track"], c["group"])], "passers": items[q:q + 4], "n_sets": ctx.a.n_sets})
    res = C.pool_map(pipeline.bench_worker, tasks, nproc=ctx.a.nproc) if tasks else []
    rows = []
    for tk, r in zip(tasks, res):
        if "error" in r:
            ctx.errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": "(benchmark)", "error": r["error"]})
            continue
        rows += r["rows"]
    bench = pd.DataFrame(rows)
    keep = ["variant_id", "tf", "cell", "setup", "filter", "exit", "n_A", "mean_r_A", "t_weekly_A", "share_inst_pos_A", "n_B", "mean_r_B", "t_weekly_B",
            "share_inst_pos_B", "mean_r_long_A", "mean_r_short_A", "mean_r_long_B", "mean_r_short_B", "mean_r_A_zero", "mean_r_B_zero", "pass_B", "survivor"]
    keep = [k for k in keep if k in passers.columns]
    pb = passers[keep].merge(bench, on="variant_id", how="left") if len(bench) else passers[keep].copy()
    return pb


def set_date_range(ctx, info_df):
    from research.common import dataloader as dl
    if len(info_df):
        ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
            dl.epoch_text(int(info_df["t_first"].min()), True), dl.epoch_text(int(info_df["t_last"].max()), True))


def errors_df(errors):
    return pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"])


# ------------------------------------------------------------------------------------------------ mode compare
def mode_compare(a, argv):
    ctx = Ctx(a, argv)
    ctx.run["counted"] = False
    ctx.run["section"] = "none (comparison run, addendum 8 step 1 / condition b)"
    ctx.run["section_reason"] = "unfiltered definitions of P3-0028 rerun through the weekday code path with the current loader rules; compared bitwise with the unchanged p3_setups worker"
    cells = CW.build_cells(a.source)
    defs_of = [c["defs"] for c in cells]
    raw_ref = ctx.run.dir / "raw_ref"
    tasks, tcell, res = phase1(ctx, cells, defs_of, ctx.raw, PW.compare_worker, extra={"raw_ref": str(raw_ref)})
    names, info_df, audit, results = collect(ctx, cells, tasks, tcell, res)
    cmp_df = pd.DataFrame([{k: v for k, v in r.items() if k not in ("info", "audit", "errors", "name")} for _, r in results])
    set_date_range(ctx, info_df)
    cond_b = bool(len(cmp_df) and cmp_df["kernel_calls_identical"].all() and cmp_df["unit_files_identical"].all() and cmp_df["trade_files_identical"].all()
                  and cmp_df["errors_equal"].all() and (cmp_df["kernel_calls_ref"] > 0).all())
    ok = ok_cells_of(ctx, cells, names)
    r_net, wide, reg, funnel, cinfo = stats_phase(ctx, cells, ok, names, defs_of, ctx.raw)
    # zero cost (the same definitions, spread and commission 0)
    raw0 = ctx.run.dir / "raw0"
    t0_, tc0, res0 = phase1(ctx, cells, defs_of, raw0, PW.inst_worker_ws, zero=True)
    names0, _, _, _ = collect(ctx, cells, t0_, tc0, res0)
    for ci in names0:
        names0[ci].sort()
    r_zero, wide0, _, _, _ = stats_phase(ctx, cells, ok, names0, defs_of, raw0)
    wide = zero_merge(wide, wide0)
    pb = bench_phase(ctx, cells, ok, names, defs_of, ctx.raw, wide, cinfo)
    counts = stats.counts_table(wide)
    # comparison with the published P3-0028 trade counts (that run used the loader rules of its day)
    old = pd.read_csv(R3.DEFAULT_REGISTRY)
    old = old[old["timeframe"] == "H1"][["variant_id", "n_trades"]].rename(columns={"n_trades": "n_trades_P3-0028"})
    cmpold = wide[["variant_id", "cell", "setup", "filter", "exit", "n_all"]].rename(columns={"n_all": "n_trades_this_run"}).merge(old, on="variant_id", how="left")
    cmpold["differs"] = cmpold["n_trades_this_run"].fillna(0) != cmpold["n_trades_P3-0028"]
    old_cell = cmpold.groupby("cell").agg(definitions=("variant_id", "size"), definitions_in_P3_0028=("n_trades_P3-0028", "count"), differing=("differs", "sum"),
                                         trades_P3_0028=("n_trades_P3-0028", "sum"), trades_this_run=("n_trades_this_run", "sum")).reset_index()
    cmp_cell = cmp_df.groupby("cell").agg(instruments=("symbol", "size"), kernel_calls=("kernel_calls_ref", "sum"), all_kernel_calls_identical=("kernel_calls_identical", "all"),
                                          all_unit_files_identical=("unit_files_identical", "all"), all_trade_files_identical=("trade_files_identical", "all"),
                                          trades=("n_trades_ref", "sum")).reset_index()
    ctx.table(cmp_df, "condition_b_by_instrument.csv")
    ctx.table(cmp_cell, "condition_b_by_cell.csv")
    ctx.table(wide, "definitions.csv.gz")
    ctx.table(r_net, "results.csv.gz")
    ctx.table(counts, "counts.csv")
    ctx.table(pb, "partA_passers_benchmark.csv")
    ctx.table(wide[wide["survivor"]], "survivors.csv")
    ctx.table(cmpold, "vs_P3-0028_trade_counts_by_definition.csv.gz")
    ctx.table(old_cell, "vs_P3-0028_trade_counts_by_cell.csv")
    ctx.table(cinfo, "cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    ctx.table(pd.DataFrame(funnel), "funnel.csv.gz")
    ctx.table(errors_df(ctx.errors), "skipped_units.csv")
    ctx.run["condition_b_ok"] = cond_b
    ctx.finish({"condition_b_ok": cond_b, "condition_b_instruments": int(len(cmp_df)), "condition_b_kernel_calls": int(cmp_df["kernel_calls_ref"].sum()) if len(cmp_df) else 0,
                "n_definitions_x_cells": int(len(wide)), "n_partA_passers": int(wide["pass_A"].sum()), "n_survivors": int(wide["survivor"].sum()), "counted": False,
                "definitions_table": str(ctx.tabs / ("ws_%s_definitions.csv.gz" % ctx.rid)), "zero_cost_definitions_in_same_table": True,
                "n_sets": a.n_sets, "benchmark_seed": randbench.SEED})
    print("RESULT %s mode=compare condition_b=%s definitions=%d partA_passers=%d survivors=%d" % (ctx.rid, cond_b, len(wide), wide["pass_A"].sum(), wide["survivor"].sum()))
    return ctx.rid


# ------------------------------------------------------------------------------------------------ mode union
def verdict(rows: pd.DataFrame, part: pd.DataFrame, cond_b: bool) -> dict:
    """Addendum 8 with D-081. rows: one row per (instrument, definition) of compare_union; part: one row per (instrument, setup, filter) of the signal partition."""
    n_taken = int(rows["trades_unfiltered"].sum())
    wk = int(rows["only_unfiltered_weekend_signal"].sum())
    blocked = int(rows["only_unfiltered_weekday_blocked_in_weekday_version"].sum()) + int(rows["only_union_blocked_in_unfiltered"].sum())
    other = int(rows["only_unfiltered_other"].sum()) + int(rows["only_union_other"].sum())
    mism = int(rows["common_field_mismatches"].sum())
    chain_bad = int(rows["chain_not_found"].sum())
    identical = bool(rows["identical"].all())
    a_ok = bool(part["weekday_sets_disjoint"].all() and part["union_plus_weekend_equals_unfiltered"].all())
    c_listed = bool(other == 0 and mism == 0 and chain_bad == 0)
    c_strict = bool(c_listed and wk == 0)
    if identical:
        section, reason = "3ao_part3", "the union of the five weekday versions reproduces the unfiltered trades on every base definition and instrument"
    elif a_ok and cond_b and c_listed:
        section, reason = "3aq", "trades differ; (a), (b) and (c) hold (c under D-081: weekend-signal trades accounted for under (a))"
    else:
        section = "none"
        reason = "trades differ and condition(s) failed: " + ", ".join(n for n, ok_ in (("a", a_ok), ("b", cond_b), ("c (D-081)", c_listed)) if not ok_)
    return {"section": section, "reason": reason, "identical_everywhere": identical, "condition_a": a_ok, "condition_b": bool(cond_b), "condition_c_d081": c_listed,
            "condition_c_strict_word_for_word": c_strict, "trades_unfiltered": n_taken, "weekend_signal_trades": wk, "blocking_differences": blocked,
            "other_differences": other, "common_trade_field_mismatches": mism, "chain_not_found": chain_bad,
            "chain_position_open": int(rows["chain_position_open"].sum()), "chain_pending_order_only": int(rows["chain_pending_order_only"].sum()),
            "weekend_signals": int(part["n_weekend"].sum()), "signals_filtered": int(part["signals_filtered"].sum())}


def mode_union(a, argv):
    if not a.compare_run:
        raise SystemExit("--mode union needs --compare-run (step 1 comes first)")
    cr = read_run(a, a.compare_run)
    assert cr.get("status") in ("ok", "ok_with_skips") and cr["notes"].get("counted") is False and "condition_b_ok" in cr["notes"], "comparison run %s unusable" % a.compare_run
    ctx = Ctx(a, argv)
    for k, v in ctx.hashes.items():
        assert cr[k] == v, "comparison run was made with different %s" % k
    cond_b = bool(cr["notes"]["condition_b_ok"])
    ctx.run["counted"] = False
    ctx.run["compare_run"] = a.compare_run
    ctx.run["section"] = "none (union test, addendum 8 step 2; verdict decides the counted section)"
    ctx.run["section_reason"] = "union of five weekday versions vs unfiltered definition, real discovery data, current loader rules"
    cells = CW.build_cells(a.source)
    defs_of = [c["defs"] for c in cells]
    tasks, tcell, res = phase1(ctx, cells, defs_of, ctx.raw, PW.union_worker)
    rows, part, wkt, nin = [], [], [], 0
    for tk, r in zip(tasks, res):
        if "error" in r:
            ctx.errors.append({"tf": tk["tf"], "track": tk["track"], "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        ctx.errors.extend(r["errors"])
        rows += r["rows"]
        part += r["partition"]
        wkt += r["weekend_trades"]
        nin += 1
    rows, part, wkt = pd.DataFrame(rows), pd.DataFrame(part), pd.DataFrame(wkt)
    from research.common import dataloader as dl
    ctx.date_range = "discovery (long track to 2018-12-31); H1 cells index, fx_major_minor, fx_cross"
    v = verdict(rows, part, cond_b)
    num = ["trades_unfiltered", "trades_union", "trades_in_both", "common_field_mismatches", "only_unfiltered", "only_unfiltered_weekend_signal",
           "only_unfiltered_weekday_blocked_in_weekday_version", "only_unfiltered_other", "only_union", "only_union_blocked_in_unfiltered", "only_union_other",
           "chain_position_open", "chain_open_position_unfinished_at_data_end", "chain_pending_order_only", "chain_not_found"]
    bycell = rows.groupby("cell")[num].sum()
    bycell["definition_instrument_pairs"] = rows.groupby("cell").size()
    bycell["pairs_identical"] = rows.groupby("cell")["identical"].sum()
    bycell["other_diff_blocking"] = bycell["only_unfiltered_weekday_blocked_in_weekday_version"] + bycell["only_union_blocked_in_unfiltered"]
    bycell["share_blocking_diff_of_trades"] = bycell["other_diff_blocking"] / bycell["trades_unfiltered"]
    bycell["share_weekend_signal_trades_of_trades"] = bycell["only_unfiltered_weekend_signal"] / bycell["trades_unfiltered"]
    bycell = bycell.reset_index()
    pc = part.groupby("cell")[["signals_before_filter", "signals_filtered", "n_mon", "n_tue", "n_wed", "n_thu", "n_fri", "n_sat", "n_sun", "n_weekend"]].sum().reset_index()
    pc["all_disjoint"] = part.groupby("cell")["weekday_sets_disjoint"].all().to_numpy()
    pc["all_union_plus_weekend_equals_unfiltered"] = part.groupby("cell")["union_plus_weekend_equals_unfiltered"].all().to_numpy()
    bysetup = rows.groupby(["cell", "setup"])[["trades_unfiltered", "only_unfiltered", "only_union", "only_unfiltered_weekend_signal"]].sum().reset_index()
    ctx.table(rows, "union_by_definition_instrument.csv.gz")
    ctx.table(bycell, "union_by_cell.csv")
    ctx.table(bysetup, "union_by_cell_setup.csv")
    ctx.table(part, "signal_partition_by_instrument_setup_filter.csv.gz")
    ctx.table(pc, "signal_partition_by_cell.csv")
    ctx.table(wkt, "weekend_signal_trades_of_unfiltered_definitions.csv.gz")
    ctx.table(errors_df(ctx.errors), "skipped_units.csv")
    ctx.run["verdict"] = v
    ctx.finish({"verdict": v, "counted": False, "compare_run": a.compare_run, "instruments": nin, "definition_instrument_pairs": int(len(rows))})
    print("RESULT %s mode=union verdict=%s" % (ctx.rid, json.dumps(v)))
    return ctx.rid


# ------------------------------------------------------------------------------------------------ mode count
def rules_text(sec, setup, filt, ex):
    base, w = ws.split_setup(setup)
    return ("%s | %s %s | signal bars opening on %s (server date) | filter: %s | exit: %s %s | the P3-0028 definition otherwise unchanged: %s" %
            (sec["name"], base, defs.SETUP_NAMES.get(base, ""), ws.WD_ALL[w], defs.FILTER_TEXT[filt], ex, defs.EXIT_TEXT[ex], defs.COMMON_TEXT))


def mode_count(a, argv):
    if not a.union_run:
        raise SystemExit("--mode count needs --union-run (step 2 comes first)")
    ur = read_run(a, a.union_run)
    v = (ur.get("notes") or {}).get("verdict")
    assert ur.get("status") in ("ok", "ok_with_skips") and v, "union run %s unusable" % a.union_run
    if v["section"] not in SECTIONS:
        raise SystemExit("the verdict of union run %s is %r (%s): nothing is run" % (a.union_run, v["section"], v["reason"]))
    sec = SECTIONS[v["section"]]
    ctx = Ctx(a, argv)
    for k, val in ctx.hashes.items():
        assert ur[k] == val, "union run was made with different %s" % k
    ctx.run["counted"] = True
    ctx.run["section"] = sec["name"]
    ctx.run["section_reason"] = v["reason"]
    ctx.run["union_run"] = a.union_run
    ctx.run["compare_run"] = ur["compare_run"]
    cr = read_run(a, ur["compare_run"])
    unf = pd.read_csv(cr["notes"]["definitions_table"], comment="#")
    cells = CW.build_cells(a.source)
    base_of = [c["defs"] for c in cells]
    defs_of = [ws.weekday_defs(b) for b in base_of]
    tasks, tcell, res = phase1(ctx, cells, defs_of, ctx.raw, PW.inst_worker_ws)
    names, info_df, audit, _ = collect(ctx, cells, tasks, tcell, res)
    set_date_range(ctx, info_df)
    ok = ok_cells_of(ctx, cells, names)
    r_net, wide, reg, funnel, cinfo = stats_phase(ctx, cells, ok, names, defs_of, ctx.raw)
    raw0 = ctx.run.dir / "raw0"
    t0_, tc0, res0 = phase1(ctx, cells, defs_of, raw0, PW.inst_worker_ws, zero=True)
    names0, _, _, _ = collect(ctx, cells, t0_, tc0, res0)
    for ci in names0:
        names0[ci].sort()
    _, wide0, _, _, _ = stats_phase(ctx, cells, ok, names0, defs_of, raw0)
    wide = zero_merge(wide, wide0)
    pb = bench_phase(ctx, cells, ok, names, defs_of, ctx.raw, wide, cinfo)
    n_total = len(wide)
    # descriptive
    unf_keep = unf[unf["variant_id"].isin(unf["variant_id"])]
    byw = RW.by_weekday(wide, wide0, unf_keep)
    pers = RW.persistence(byw)
    psum = RW.persistence_summary(pers)
    cwm = RW.cell_weekday_means(wide, wide0)
    fam = RW.family_weekday(wide, unf_keep)
    famc = RW.family_weekday(wide, unf_keep, by_cell=True)
    ext = RW.extremes(wide)
    counts = RW.counts(wide)
    ctx.table(r_net, "results.csv.gz")
    ctx.table(wide, "definitions.csv.gz")
    ctx.table(counts, "counts.csv")
    ctx.table(pb, "partA_passers_benchmark.csv")
    ctx.table(wide[wide["survivor"]], "survivors.csv")
    ctx.table(byw, "mean_r_by_weekday_per_base_definition.csv.gz")
    ctx.table(pers, "persistence_per_base_definition.csv.gz")
    ctx.table(psum, "persistence_summary.csv")
    ctx.table(cwm, "mean_r_by_cell_and_weekday.csv")
    ctx.table(fam, "pooled_by_setup_family_and_weekday.csv")
    ctx.table(famc, "pooled_by_cell_setup_family_and_weekday.csv")
    ctx.table(ext, "strongest_and_weakest_weekday_definitions_partA.csv")
    ctx.table(audit, "signal_partition_audit.csv.gz")
    ctx.table(cinfo, "cells.csv")
    ctx.table(info_df.drop(columns=["sim_seconds"], errors="ignore"), "instruments.csv")
    ctx.table(pd.DataFrame(funnel), "funnel.csv.gz")
    ctx.table(errors_df(ctx.errors), "skipped_units.csv")
    # registry
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    rr = []
    for r in reg:
        text = rules_text(sec, r["setup"], r["filter"], r["exit"])
        rr.append({"variant_id": r["variant_id"], "run_id": ctx.rid, "date": ctx.date, "phase": "3", "family": sec["family"], "rules_hash": hashlib.sha256(text.encode()).hexdigest(),
                   "instrument_group": r["cell"], "timeframe": r["tf"], "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": CW.COST_MODEL,
                   "n_trades": int(r["n_trades"]), "win_rate": f(r["win_rate"]), "profit_factor": f(r["profit_factor"]), "reward_risk": f(r["reward_risk"]), "max_dd_pct": "",
                   "ann_return_pct": "", "profitable_months_pct": "", "score": "", "passes_gates": ""})
    regdf = pd.DataFrame(rr, columns=R3.REG_COLS)
    assert regdf["variant_id"].is_unique and len(regdf) == n_total, (len(regdf), n_total)
    reg_path = None
    if not a.no_registry:
        reg_path = (MT5 / "reports" / sec["reg"]) if not a.smoke else Path(a.out) / sec["reg"]
        assert not reg_path.exists(), "%s exists already" % reg_path
        regdf.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        ctx.outputs.append(str(reg_path))
    notes = {"counted": True, "section": sec["name"], "section_reason": v["reason"], "union_run": a.union_run, "compare_run": ur["compare_run"],
             "n_definitions_counted": int(n_total), "n_base_definitions": int(sum(len(b) for b in base_of)), "n_partA_passers": int(wide["pass_A"].sum()),
             "n_survivors": int(wide["survivor"].sum()), "n_sets": a.n_sets, "benchmark_seed": randbench.SEED, "registry": str(reg_path) if reg_path else None,
             "loader_rules": ctx.run["loader_rules"], **ctx.hashes}
    ctx.finish(notes)
    if not a.smoke and not a.no_registry:
        from research.p3_sessions import run_section as RS
        RS.SUMMARY = SUMMARY
        cols = {"variant_id": "%s:%s" % (sec["prefix"], ctx.rid), "run_id": ctx.rid, "date": ctx.date, "phase": "3", "family": sec["family"],
                "rules_hash": hashlib.sha256("".join(sorted(regdf["rules_hash"].unique())).encode()).hexdigest(), "instrument_group": "index/fx_major_minor/fx_cross",
                "timeframe": "H1", "direction": "both", "period": "discovery", "data_hash": ctx.dh[:16], "cost_model": CW.COST_MODEL, "n_trades": str(int(n_total))}
        with open(SUMMARY, "ab") as fh:
            fh.write(RS.summary_row(cols))
    print("RESULT %s mode=count section=%s definitions=%d partA_passers=%d survivors=%d" % (ctx.rid, v["section"], n_total, wide["pass_A"].sum(), wide["survivor"].sum()))
    return ctx.rid


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    a = parse(argv)
    return {"compare": mode_compare, "union": mode_union, "count": mode_count}[a.mode](a, argv)


if __name__ == "__main__":
    main()
