# -*- coding: utf-8 -*-
"""Search stage 2 (programme v1.5 s3b) on DISCOVERY data: M1 weekend-gap fade, M2 turn of the month, M3 pooled
boosted-tree models, M4 yardsticks. One logged run per mechanism (run IDs P3-NNNN).

    python research/p3_search2/run_stage2.py [--mech M1,M2,M3,M4] [--out DIR] [--runs-root DIR] [--limit N]
                                             [--nproc N] [--registry PATH | --no-registry]

Definitions are fixed in the module docstrings (m1_gapfade.py ... m4_yardsticks.py) and in programme s3b; nothing is
tuned after results. Smoke runs use --out / --runs-root / --no-registry pointing at the scratch folder.
"""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_atlas import registry_rows  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_search2 import bbrerun as BB  # noqa: E402
from research.p3_search2 import m1_gapfade as M1  # noqa: E402
from research.p3_search2 import m2_turnofmonth as M2  # noqa: E402
from research.p3_search2 import m3_pooled_ml as M3  # noqa: E402
from research.p3_search2 import m4_yardsticks as M4  # noqa: E402
from research.p3_search2 import figs  # noqa: E402

REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe",
            "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate", "profit_factor",
            "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]
REGISTRY = MT5 / "reports" / "registry_stage2.csv"
COMMON_TEXT = "D-034 unit loading, D-035 spread test, effective spread + published commission, no financing, cm-mt5-0.1"
FAMILIES = {"M1": "s2_m1_gapfade", "M2": "s2_m2_turnofmonth", "M3": "s2_m3_pooled_ml", "M4": "s2_m4_yardstick"}


class Ctx:
    def __init__(self, mech, a, dh):
        self.mech, self.a, self.dh = mech, a, dh
        self.t0 = time.time()
        self.out = Path(a.out)
        self.tables, self.figures = self.out / "tables", self.out / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figures.mkdir(parents=True, exist_ok=True)
        self.run = runlog.new_run("P3", script="research/p3_search2/run_stage2.py", args=sys.argv[1:],
                                  data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
        self.run["study"] = "S2-" + mech
        self.outputs = []
        self.date_range = "pending"
        self.date = time.strftime("%Y-%m-%d", time.gmtime())

    @property
    def run_id(self):
        return self.run.run_id

    @property
    def footer(self):
        return runlog.figure_footer(self.run_id, self.dh, self.date_range)

    def table(self, df, name):
        p = self.tables / name
        C.write_table(df, p, self.footer)
        self.outputs.append(str(p))
        return p

    def finish(self, extra, errors):
        runlog.finish_run(self.run, self.outputs, "ok" if not errors else "ok_with_skips",
                          notes={"wall_seconds": round(time.time() - self.t0, 1), "n_unit_errors": len(errors),
                                 "date_range": self.date_range, **extra})


def reg_row(ctx, vid, text, group, tf, direction, n, win=np.nan, pf=np.nan, rr=np.nan):
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""      # noqa: E731
    return {"variant_id": vid, "run_id": ctx.run_id, "date": ctx.date, "phase": "3", "family": FAMILIES[ctx.mech],
            "rules_hash": hashlib.sha256((text + " | " + COMMON_TEXT).encode()).hexdigest(),
            "instrument_group": group, "timeframe": tf, "direction": direction, "period": "discovery",
            "data_hash": ctx.dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(n),
            "win_rate": f(win), "profit_factor": f(pf), "reward_risk": f(rr)}


def errors_df(errors):
    return pd.DataFrame(errors, columns=["tf", "track", "group", "symbol", "error"])


def collect(tasks, raw, errors):
    ok = []
    for tk, r in zip(tasks, raw):
        if "error" in r:
            c = tk["cell"]
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": r["error"]})
        else:
            errors.extend(r.get("errors", []))
            if r.get("info") is not None or r.get("metas"):
                ok.append(r)
    return ok


def tasks_for(cells, a, extra=None, ids=None):
    """One task per cell. ``cell_id`` is a seed key of the random sets: the position in the unfiltered cell list (``ids``,
    {(tf, track, group): position}), so that a --cells run draws the same sets as the full run."""
    out = []
    for i, c in enumerate(cells):
        if ids is not None:
            i = ids[(c["tf"], c["track"], c["group"])]
        t = {"cell": c, "cell_id": i, "limit": a.limit}
        t.update(extra or {})
        out.append(t)
    return out


# ------------------------------------------------------------------------------------------
def run_m1(a, dh):
    want = {("H1", "long", "fx_major_minor"), ("H1", "long", "fx_cross")}
    cells = [c for c in V.cell_rows("H1") if (c["tf"], c["track"], c["group"]) in want]
    cells.sort(key=lambda c: c["group"])
    ids = {(c["tf"], c["track"], c["group"]): i for i, c in enumerate(cells)}
    cells = V.select_cells(cells, a.only)
    if not cells:
        return None, []
    ctx = Ctx("M1", a, dh)
    tasks = tasks_for(cells, a, ids=ids)
    errors = []
    raw = C.pool_map(M1.worker, tasks, nproc=a.nproc)
    res = collect(tasks, raw, errors)
    info = pd.DataFrame([r["info"] for r in res])
    ctx.date_range = "%s .. %s (discovery, long track)" % (dl.epoch_text(info["t_first"].min(), True),
                                                           dl.epoch_text(info["t_last"].max(), True))
    rows = pd.DataFrame([x for r in res for x in r["rows"]])
    counts = pd.DataFrame([x for r in res for x in r["counts"]])
    series = pd.concat([s for r in res for s in r["series"]], ignore_index=True) if any(r["series"] for r in res) else pd.DataFrame()
    info["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in info["boundary_epoch"]]
    ctx.table(rows, "m1_results.csv")
    ctx.table(counts, "m1_signal_counts.csv")
    ctx.table(info, "m1_cells.csv")
    ctx.table(errors_df(errors), "m1_skipped_units.csv")
    if len(series):
        series = series.sort_values(["group", "t_entry"]).reset_index(drop=True)
        series["cum_r"] = series.groupby("group")["r"].cumsum()
        series["date"] = pd.to_datetime(series["t_entry"].to_numpy(np.int64), unit="s")
        ctx.table(series[["tf", "track", "group", "date", "symbol", "gap", "r", "cum_r"]], "m1_cum_r_g0.5_T32.csv")
    regs = []
    for (tr, grp, g, e), d in rows.groupby(["track", "group", "g", "exit"]):
        s = d[(d["part"] == "all") & (d["gap_dir"] == "both")].iloc[0]
        text = ("M1 | H1 weekend-gap fade | break > 30 h; gap=(open[j+1]-close[j-1])/ATR20[j-1]; |gap|>%g; against the gap at "
                "open[j+1] (or first passing hour of j+2..j+4); stop 2A; exit %s" % (g, {"T8": "time 8 bars", "T32": "time 32 bars",
                 "TGT": "limit at close[j-1], time 32 bars"}[e]))
        regs.append(reg_row(ctx, "S2-M1-H1-%s:%s|g%g|%s" % (tr, grp, g, e), text, "%s:%s" % (tr, grp), "H1", "both",
                            s["n"], s["win_rate"], s["pf"]))
    figs.m1_figures(rows, series, ctx)
    ctx.finish({"mechanism": "M1", "seed": M1.SEED, "n_sets": M1.N_SETS, "n_definitions": len(regs),
                "boundary": info[["group", "boundary_date", "boundary_rule"]].to_dict("records")}, errors)
    print("M1 done %s: %d definitions, %.0fs" % (ctx.run_id, len(regs), time.time() - ctx.t0), flush=True)
    return ctx, regs


def run_m2(a, dh):
    s1 = V.stage1_cell_set()
    absent = [c for c in M2.CELLS if ("D1", c[0], c[1]) not in s1]
    present = [c for c in M2.CELLS if c not in absent]
    cells = [c for c in V.cell_rows("D1") if (c["track"], c["group"]) in present]
    order = {c: i for i, c in enumerate(M2.CELLS)}
    cells.sort(key=lambda c: order[(c["track"], c["group"])])
    ids = {(c["tf"], c["track"], c["group"]): i for i, c in enumerate(cells)}
    cells = V.select_cells(cells, a.only)
    if not cells:
        return None, []
    ctx = Ctx("M2", a, dh)
    tasks = tasks_for(cells, a, ids=ids)
    errors = []
    raw = C.pool_map(M2.worker, tasks, nproc=a.nproc)
    res = collect(tasks, raw, errors)
    info = pd.DataFrame([r["info"] for r in res])
    ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
        dl.epoch_text(info["t_first"].min(), True), dl.epoch_text(info["t_last"].max(), True))
    rows = pd.DataFrame([x for r in res for x in r["rows"]])
    years = pd.DataFrame([x for r in res for x in r["years"]])
    series = pd.concat([s for r in res for s in r["series"]], ignore_index=True)
    info["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in info["boundary_epoch"]]
    ctx.table(rows, "m2_results.csv")
    ctx.table(years, "m2_by_year.csv")
    ctx.table(info, "m2_cells.csv")
    ctx.table(pd.DataFrame([{"track": t, "group": g, "reason": "cell absent from the stage-1 cell list"} for t, g in absent],
                           columns=["track", "group", "reason"]), "m2_skipped_cells.csv")
    ctx.table(errors_df(errors), "m2_skipped_units.csv")
    series = series.sort_values(["track", "group", "side", "t_entry"]).reset_index(drop=True)
    series["cum_r"] = series.groupby(["track", "group", "side"])["r"].cumsum()
    series["date"] = pd.to_datetime(series["t_entry"].to_numpy(np.int64), unit="s")
    ctx.table(series[["tf", "track", "group", "side", "date", "symbol", "r", "cum_r"]], "m2_cum_r.csv")
    regs = []
    for (tr, grp, side), d in rows.groupby(["track", "group", "side"]):
        s = d[d["part"] == "all"].iloc[0]
        text = ("M2 | D1 turn of the month | %s | stop 2A (A at the bar before entry)" % (
            "long: open of first bar of the month, exit close of third bar" if side == "long" else
            "short: open of third-last weekday bar, exit close of last weekday bar (or last bar of month)"))
        regs.append(reg_row(ctx, "S2-M2-D1-%s:%s|%s" % (tr, grp, side), text, "%s:%s" % (tr, grp), "D1", side,
                            s["n"], s["win_rate"], s["pf"]))
    figs.m2_figures(rows, series, ctx)
    ctx.finish({"mechanism": "M2", "seed": M2.SEED, "n_sets": M2.N_SETS, "n_definitions": len(regs),
                "cells_skipped_absent_from_stage1": [list(c) for c in absent]}, errors)
    print("M2 done %s: %d definitions, %.0fs" % (ctx.run_id, len(regs), time.time() - ctx.t0), flush=True)
    return ctx, regs


def run_m3(a, dh):
    cells = [c for tf in ("H4", "D1") for c in V.cell_rows(tf)]
    if a.only:
        # M3 fits one model per track and timeframe on all its cells: a cell filter selects the pools (tf, track) that
        # contain a named cell and runs each of those pools whole
        pools = {(c["tf"], c["track"]) for c in V.select_cells(cells, a.only)}
        cells = [c for c in cells if (c["tf"], c["track"]) in pools]
        if not cells:
            return None, []
    ctx = Ctx("M3", a, dh)
    rawdir = ctx.run.dir / "raw"
    rawdir.mkdir(exist_ok=True)
    tasks = tasks_for(cells, a, {"rawdir": str(rawdir)})
    errors = []
    for tk, r in zip(tasks, C.pool_map(M3.cache_cell, tasks, nproc=a.nproc)):
        tk["res"] = r
    ok = []
    for tk in tasks:
        r = tk["res"]
        c = tk["cell"]
        if "error" in r:
            errors.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "symbol": "(cell)", "error": r["error"]})
        else:
            errors.extend(r.get("errors", []))
            if r.get("metas"):
                ok.append(r["info"] | {"metas": r["metas"]})
    info = pd.DataFrame([{k: v for k, v in i.items() if k != "metas"} for i in ok])
    ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
        dl.epoch_text(info["t_first"].min(), True), dl.epoch_text(info["t_last"].max(), True))
    out_rows, regs = [], []
    for track in ("long", "recent"):
        for tf in ("H4", "D1"):
            cs = [i for i in ok if i["track"] == track and i["tf"] == tf]
            if not cs:
                continue
            for side in ("long", "short"):
                rr = M3.fit_and_judge(track, tf, cs, side, M3.SEED)
                out_rows += rr
                r0 = rr[0]
                text = ("M3 | pooled HistGradientBoostingRegressor depth3 lr0.05 iter300 leaf200 | track %s %s | target T32 R of %s "
                        "entry | group as categorical input | top 10%% and 2%% by part-A thresholds | purge 64 bars | "
                        "cells %s" % (track, tf, side, ",".join(sorted(c["group"] for c in cs))))
                regs.append(reg_row(ctx, "S2-M3-ML-%s-T32-%s-%s" % (side, tf, track), text, "%s:pooled" % track, tf, side,
                                    r0["events_A_train"]))
                print("  M3 %s %s %s fitted (%.0fs)" % (track, tf, side, r0["wall_s"]), flush=True)
    res = pd.DataFrame(out_rows)
    info["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in info["boundary_epoch"]]
    ctx.table(res, "m3_results.csv")
    ctx.table(info, "m3_cells.csv")
    ctx.table(errors_df(errors), "m3_skipped_units.csv")
    ctx.finish({"mechanism": "M3", "seed": M3.SEED, "n_definitions": len(regs)}, errors)
    print("M3 done %s: %d definitions, %.0fs" % (ctx.run_id, len(regs), time.time() - ctx.t0), flush=True)
    return ctx, regs


def run_m4(a, dh):
    cells = V.select_cells([c for tf in ("H1", "H4", "D1") for c in V.cell_rows(tf)], a.only)
    if not cells:
        return None, []
    ctx = Ctx("M4", a, dh)
    w = {"H1": 12, "H4": 3, "D1": 1}
    cells.sort(key=lambda c: -len(c["rows"]) * w[c["tf"]])
    tasks = tasks_for(cells, a)
    errors = []
    raw = C.pool_map(M4.worker, tasks, nproc=a.nproc)
    res = collect(tasks, raw, errors)
    info = pd.DataFrame([r["info"] for r in res])
    ctx.date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
        dl.epoch_text(info["t_first"].min(), True), dl.epoch_text(info["t_last"].max(), True))
    df = pd.DataFrame([x for r in res for x in r["rows"]]).sort_values(["tf", "track", "group", "yardstick", "leg"])
    parts = pd.DataFrame([x for r in res for x in r["parts"]]).sort_values(["tf", "track", "group", "yardstick", "leg", "part"])
    info["boundary_date"] = [str(pd.Timestamp(int(b), unit="s").date()) for b in info["boundary_epoch"]]
    s1 = V.stage1_cell_set()
    if a.only:
        s1 = {c for c in s1 if c in a.only}
    mine = set(zip(info["tf"], info["track"], info["group"]))
    chk = pd.DataFrame([{"tf": t, "track": tr, "group": g, "in_stage1": (t, tr, g) in s1, "in_this_run": (t, tr, g) in mine}
                        for (t, tr, g) in sorted(s1 | mine) if ((t, tr, g) in s1) != ((t, tr, g) in mine)],
                       columns=["tf", "track", "group", "in_stage1", "in_this_run"])
    ctx.table(df.reset_index(drop=True), "m4_yardsticks.csv")
    ctx.table(parts.reset_index(drop=True), "m4_parts.csv")
    ctx.table(info, "m4_cells.csv")
    ctx.table(chk, "m4_cell_list_check.csv")
    ctx.table(errors_df(errors), "m4_skipped_units.csv")
    regs = []
    for r in df[df["leg"] == "both"].itertuples(index=False):
        text = "M4 | %s | %s" % (r.yardstick, M4.Y.definition_text(r.yardstick).split(" | cost model")[0])
        regs.append(reg_row(ctx, "S2-%s-%s-%s:%s" % (r.yardstick, r.tf, r.track, r.group), text, "%s:%s" % (r.track, r.group),
                            r.tf, "both", r.n_trades, r.win_rate, r.profit_factor, r.reward_risk))
    ctx.finish({"mechanism": "M4", "seed": M4.SEED, "n_sets": M4.N_RES, "n_definitions": len(regs)}, errors)
    print("M4 done %s: %d definitions, %.0fs" % (ctx.run_id, len(regs), time.time() - ctx.t0), flush=True)
    return ctx, regs


RUNNERS = {"M1": run_m1, "M2": run_m2, "M3": run_m3, "M4": run_m4}


def write_registry(path, new_rows, mechs):
    """Replace the rows of the families of ``mechs`` in the stage-2 registry, keep the others."""
    new = pd.DataFrame(new_rows, columns=REG_COLS)
    if Path(path).exists():
        old = pd.read_csv(path, dtype=str, keep_default_na=False)
        old = old[~old["family"].isin([FAMILIES[m] for m in mechs])]
        new = pd.concat([old, new.astype(str).replace("nan", "")], ignore_index=True)
    assert new["variant_id"].is_unique
    new.to_csv(path, index=False, lineterminator="\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mech", default="M1,M2,M3,M4")
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell")
    ap.add_argument("--nproc", type=int, default=C.NPROC)
    ap.add_argument("--registry", default=str(REGISTRY))
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--cells", default="", help="comma list tf|track|group: run only these cells (M3: the pools that contain them)")
    ap.add_argument("--bb", action="store_true", help="broken-bar rerun (s3l): BB- ids appended to the registry, summary rows S2-BB-<mech>")
    a = ap.parse_args(argv)
    a.only = V.parse_cells(a.cells)
    dh = dl.data_hash(C.REPO, C.EXPORT)
    mechs = [m.strip() for m in a.mech.split(",") if m.strip()]
    all_regs, summary, sums = [], [], []
    for m in mechs:
        ctx, regs = RUNNERS[m](a, dh)
        if ctx is None:
            print("RESULT %s no selected cell, mechanism not run" % m)
            continue
        all_regs += regs
        summary.append((m, ctx.run_id, len(regs)))
        if a.bb and not a.no_registry:
            sums.append(BB.summary_row("S2-BB-%s:%s" % (m, ctx.run_id), ctx.run_id, ctx.date, FAMILIES[m],
                                       "S2 broken-bar rerun %s | %s" % (m, COMMON_TEXT), dh, len(regs)))
    if not a.no_registry:
        if a.bb:
            BB.append_stage_registry(a.registry, pd.DataFrame(all_regs, columns=REG_COLS))
            registry_rows.append(sums)
        else:
            write_registry(a.registry, all_regs, mechs)
    for m, rid, n in summary:
        print("RESULT %s %s definitions=%d" % (m, rid, n))
    return summary


if __name__ == "__main__":
    main()
