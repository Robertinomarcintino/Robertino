# -*- coding: utf-8 -*-
"""Stage 3g (programme v1.9): position structures Q1 / Q2 / Q3 on DISCOVERY data. One logged run per part (run ID P3-NNNN).

    python research/p3_structures/run_stage3g.py --part Q1|Q2|Q3 [--limit N] [--out DIR] [--runs-root DIR] [--nproc N<=2]
                                                 [--registry PATH | --no-registry] [--summary-registry PATH]

One account of 10,000 USD per definition x cell, all instruments of the cell on it (event simulator, hedging, leverage 1:30,
financing on, margin check and stop-out on, episode cap 0.5% and total cap 4%). Definitions are fixed (defs.py, strategies.py);
nothing is tuned after results. Smoke runs (--limit) REQUIRE --out and write everything below it; nothing of a smoke run may be
read or acted on."""
import os

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_structures_numba")     # private cache: the shared one was seen corrupted (decision 23)
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse  # noqa: E402
import gc  # noqa: E402
import resource  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import pickle  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402
from research.p3_structures import arrays as AR  # noqa: E402
from research.p3_structures import data as D  # noqa: E402
from research.p3_structures import defs as DF  # noqa: E402
from research.p3_structures import evaluate as EV  # noqa: E402
from research.p3_structures import strategies as S  # noqa: E402
from sim import event_sim as es  # noqa: E402

REG_COLS = ["variant_id", "run_id", "date", "phase", "family", "rules_hash", "instrument_group", "timeframe",
            "direction", "period", "data_hash", "cost_model", "n_trades", "win_rate", "profit_factor",
            "reward_risk", "max_dd_pct", "ann_return_pct", "profitable_months_pct", "score", "passes_gates"]
FAMILY = "s3g_structures"
REG_DETAIL = MT5 / "reports" / "registry_stage3g.csv.gz"
REG_SUMMARY = MT5 / "reports" / "registry.csv"
GROUP_ORDER = {"fx_major_minor": 0, "index": 1, "fx_cross": 2}          # fixed order if a cell cannot finish: majors/minors, indices, crosses, rest
SKIP_ACCOUNT = {"skip_total_cap": "skipped_4pct_rule", "add_skip_total_cap": "skipped_4pct_rule",
                "skip_margin": "skipped_margin", "add_skip_margin": "skipped_margin",
                "skip_episode_cap": "skipped_episode_cap", "add_skip_episode_cap": "skipped_episode_cap",
                "skip_min_volume": "skipped_min_volume", "add_skip_min_volume": "skipped_min_volume",
                "spread_hour": "skipped_spread_hour", "no_atr": "skipped_no_atr"}


def write_table(df, path, footer):
    path = Path(path)
    text = "# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.6g")
    if path.suffix == ".gz":
        with gzip.open(path, "wt", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


# ------------------------------------------------------------------------------------------------ worker
def cell_name(c):
    return "%s:%s" % (c["track"], c["group"])


def peak_rss_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20


def cell_worker(task):
    """All definitions of the part on one cell (one account per definition). Returns plain data; episodes go to a raw file.
    Memory: definitions run one after the other, everything of a definition is released before the next one, and the address
    space of the process is capped (P3G_MEM_GB, default 5) so that a runaway definition raises MemoryError (listed as failed)
    instead of being killed by the system."""
    t0 = time.time()
    cap = float(os.environ.get("P3G_MEM_GB", "5")) * 2 ** 30
    resource.setrlimit(resource.RLIMIT_AS, (int(cap), resource.getrlimit(resource.RLIMIT_AS)[1]))
    cell, part, limit, raw = task["cell"], task["part"], task["limit"], Path(task["raw"])
    start, suffix, only = float(task.get("start", 10_000.0)), task.get("suffix", ""), task.get("only")
    cu = D.prepare_cell(cell, limit=limit)
    out = {"cell": cell_name(cell), "tf": cell["tf"], "skipped": list(cu.skipped), "boundary": cu.boundary, "rows": [], "account": [],
           "skips": [], "failed": [], "n_units": len(cu.units), "symbols": [u.symbol for u in cu.units]}
    if not cu.units:
        out["seconds"] = time.time() - t0
        return out
    out["t_first"] = int(min(u.t[0] for u in cu.units))
    out["t_last"] = int(max(u.t[-1] for u in cu.units))
    ua = {u.symbol: AR.UA(u, cell["tf"]) for u in cu.units}
    cfg = es.SimConfig(leverage=30.0, close_open_at_end=True, start_balance=start)
    eps_all = {}
    for d in DF.definitions(part):
        if only is not None and d["id"] not in only:
            continue
        t1 = time.time()
        d = d | {"id": d["id"] + suffix}
        vid = "%s-%s:%s" % (d["id"], cell["tf"], cell_name(cell))
        try:
            strat = d["make"](ua)
            res = es.simulate(strat, D.instruments(cu), conversions=cu.conversions, config=cfg)
            ept, missing = EV.episode_table(strat, res, cu.boundary)
            if missing:
                raise RuntimeError("%d engine episodes without a strategy record" % missing)
            if len(ept) and not np.isfinite(ept["r"]).all():
                raise RuntimeError("non-finite R in %d episodes" % int((~np.isfinite(ept["r"])).sum()))
        except (Exception, MemoryError) as e:          # noqa: BLE001 - the definition x cell is marked failed and never quoted (rule 7)
            out["failed"].append({"variant_id": vid, "cell": cell_name(cell), "tf": cell["tf"], "error": "%s: %s" % (type(e).__name__, str(e)[:300])})
            continue
        a = {"t_entry": ept["t_entry"].to_numpy(np.int64), "t_exit": ept["t_exit"].to_numpy(np.int64), "r": ept["r"].to_numpy(float),
             "side": ept["side"].to_numpy(np.int64), "inst": ept["symbol"].to_numpy(),
             "stop_a": (ept["planned"] / ept["equity0"]).to_numpy(float), "floor": np.zeros(len(ept), bool)}
        base = {"variant_id": vid, "tf": cell["tf"], "track": cell["track"], "group": cell["group"], "cell": cell_name(cell),
                "setup": d["structure"], "filter": d["key"], "exit": d["rest"]}
        for r in stats.definition_rows(a, cu.boundary):
            out["rows"].append(base | r)
        acc = EV.account_view(res, start)
        n = len(ept)
        acc |= {"variant_id": vid, "tf": cell["tf"], "cell": cell_name(cell), "setup": d["structure"], "filter": d["key"], "exit": d["rest"],
                "n_episodes": n, "worst_episode_pct": float(100.0 * (ept["net"] / ept["equity0"]).min()) if n else np.nan,
                "worst_episode_r": float(ept["r"].min()) if n else np.nan,
                "share_data_end": float(ept["data_end"].mean()) if n else np.nan, "n_data_end": int(ept["data_end"].sum()),
                "share_both_stopped": float(ept["both_stopped"].mean()) if n else np.nan,
                "share_both_loss": float(ept["both_loss"].mean()) if n else np.nan,
                "share_worst_exit": float(ept["worst_exit"].mean()) if n else np.nan, "n_stopout_episodes": int(ept["stopout"].sum()),
                "share_time_close": float(ept["time_close"].mean()) if n else np.nan,
                "mean_adds": float(ept["adds"].mean()) if n else np.nan,
                "floor_min_usd": float(getattr(strat, "floor_min", 0.0)), "floor_min_pct_of_balance": float(100.0 * getattr(strat, "floor_min_pct", 0.0)),
                "seconds": time.time() - t1, "peak_rss_gb": peak_rss_gb()}
        for k in ("rejected_margin", "rejected_risk_cap", "rejected_episode_cap", "rejected_total_cap", "skipped_min_volume", "declined_at_fill"):
            acc["eng_" + k] = int(res.counters.get(k, 0))
        sk = dict(strat.skips)
        for k, v in sk.items():
            out["skips"].append({"variant_id": vid, "cell": cell_name(cell), "tf": cell["tf"], "reason": k, "count": int(v)})
        agg = {}
        for k, name in SKIP_ACCOUNT.items():
            agg[name] = agg.get(name, 0) + int(sk.get(k, 0))
            agg[name + "_runs"] = agg.get(name + "_runs", 0) + int(sk.get(k + "_runs", 0))
        for name in set(SKIP_ACCOUNT.values()):
            acc[name] = agg.get(name, 0)
            acc[name + "_runs"] = agg.get(name + "_runs", 0)
        if d["structure"] in ("Q3", "Q3c"):          # (until P3-0061 this read == "Q3": the Q3c runs P3-0056 / P3-0061 wrote no 8-episode-cap columns)
            acc |= {"skipped_8_episode_cap_events": int(strat.skip_events), "skipped_8_episode_cap_runs": int(strat.skip_runs),
                    "rungs_declined_margin": int(strat.rung_decl_margin)}
        if d["structure"] == "Q7":
            acc |= {"margin_max_usd": float(strat.margin_max), "margin_max_pct_of_equity": float(100.0 * strat.margin_max_pct),
                    "split_closes": int(strat.skips.get("split_close", 0)), "legs_declined_margin": int(strat.skips.get("leg_declined_margin", 0))}
        out["account"].append(acc)
        ept.insert(0, "variant_id", vid)
        ept.insert(1, "definition", d["id"])
        eps_all[vid] = ept
        del strat, res, a
        gc.collect()
    raw.mkdir(parents=True, exist_ok=True)
    p = raw / ("episodes_%s_%s.pkl" % (cell["tf"], cell_name(cell).replace(":", "_")))
    with open(p, "wb") as f:
        pickle.dump(eps_all, f, protocol=4)
    out["episodes_file"] = str(p)
    out["seconds"] = time.time() - t0
    return out


# ------------------------------------------------------------------------------------------------ pooled tables
def family_table(eps_files, boundary_of) -> pd.DataFrame:
    """Per definition (pooled over its cells), parts A and B: episodes, win rate, average win and loss in R, mean R, profit factor."""
    pool = {}
    for p in eps_files:
        with open(p, "rb") as f:
            for vid, e in pickle.load(f).items():
                pool.setdefault(e["definition"].iloc[0] if len(e) else vid.split("-%s:" % vid.split(":")[0][-2:])[0], []).append(e)
    rows = []
    for key, lst in pool.items():
        e = pd.concat(lst, ignore_index=True)
        for part in ("A", "B"):
            r = e.loc[e["part"] == part, "r"].to_numpy(float)
            w, l = r[r > 0], r[r < 0]
            rows.append({"definition": key, "part": part, "episodes": int(len(r)), "win_rate": float((r > 0).mean()) if len(r) else np.nan,
                         "avg_win_r": float(w.mean()) if len(w) else np.nan, "avg_loss_r": float(l.mean()) if len(l) else np.nan,
                         "mean_r": float(r.mean()) if len(r) else np.nan,
                         "profit_factor": float(w.sum() / -l.sum()) if len(l) and len(w) else np.nan,
                         "share_both_stopped": float(e.loc[e["part"] == part, "both_stopped"].mean()) if len(r) else np.nan})
    return pd.DataFrame(rows)


def structure_pool(eps_files, part) -> pd.DataFrame:
    """Episode statistics of Q5 / Q7 per definition x timeframe and per definition over all cells (``evaluate.structure_table``)."""
    pool = {}
    for p in eps_files:
        with open(p, "rb") as f:
            for vid, e in pickle.load(f).items():
                if len(e):
                    pool.setdefault((e["definition"].iloc[0], vid.split(":")[0][-2:]), []).append(e)
    return EV.structure_table(pool, part)


def rules_text(part, did):
    for suffix in ("", "-100k", "-r1", "-r1-100k"):
        for d in DF.definitions(part):
            if d["id"] + suffix == did:
                return d["text"] + (" | RERUN s3l (D-046 / metals)" if "-r1" in suffix else "") + \
                    (" | ACCOUNT 100,000 USD (not a candidate for a 10,000 USD account)" if "100k" in suffix else "")
    raise KeyError(did)


def registry_rows(part, run_id, date, dh, wide, acc):
    rows = []
    a = acc.set_index("variant_id")
    for r in wide.itertuples(index=False):
        did = r.variant_id.split("-%s:" % r.tf, 1)[0]
        text = rules_text(part, did) + " | account 10000 USD, hedging, 1:30, financing on, 0.5%%/4%% caps | cell %s %s" % (r.tf, r.cell)
        f = lambda x: "%.6g" % x if x == x and np.isfinite(x) else ""          # noqa: E731
        ac = a.loc[r.variant_id] if r.variant_id in a.index else None
        rows.append({"variant_id": r.variant_id, "run_id": run_id, "date": date, "phase": "3", "family": FAMILY,
                     "rules_hash": hashlib.sha256(text.encode()).hexdigest(), "instrument_group": r.cell, "timeframe": r.tf,
                     "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": runlog.COST_MODEL,
                     "n_trades": int(r.n_all) if r.n_all == r.n_all else 0, "win_rate": f(r.win_rate_all), "profit_factor": f(r.pf_all),
                     "reward_risk": "", "max_dd_pct": f(ac["max_dd_pct"]) if ac is not None else "", "ann_return_pct": "",
                     "profitable_months_pct": "", "score": "", "passes_gates": ""})
    return pd.DataFrame(rows, columns=REG_COLS)


def select_100k(part, tables, rerun_suffix="") -> pd.DataFrame:
    """Every definition x cell of the 10,000 USD run of ``part`` with its share of first fills declined for minimum volume:
    declined runs / (declined runs + episodes started); selected when the share is at least 0.9 (programme v1.11)."""
    acc = pd.read_csv(Path(tables) / ("s3g_%s_account.csv" % part), comment="#")
    sk = pd.read_csv(Path(tables) / ("s3g_%s_skips_by_reason.csv" % part), comment="#")
    runs = sk[sk["reason"] == "skip_min_volume_runs"].groupby("variant_id")["count"].sum()
    out = acc[["variant_id", "tf", "cell", "n_episodes"]].copy()
    out["declined_min_volume_runs"] = out["variant_id"].map(runs).fillna(0).astype(int)
    tot = out["declined_min_volume_runs"] + out["n_episodes"]
    out["share_first_fills_declined"] = out["declined_min_volume_runs"] / tot.where(tot > 0)
    out["selected"] = (out["share_first_fills_declined"] >= 0.9)
    out["definition"] = [v.split("-%s:" % t, 1)[0] for v, t in zip(out["variant_id"], out["tf"])]
    if rerun_suffix:
        out["definition"] = [x[: -len(rerun_suffix)] if x.endswith(rerun_suffix) else x for x in out["definition"]]
    return out


def only_from_selection(selection) -> dict:
    """{(tf, cell): {definition id without any suffix}} of the selected rows of ``select_100k``. (P3-0060 stripped the rerun suffix a
    second time here, which turned 'Q2-B1-g0.5' into 'Q2-B1-g0', matched nothing and ran 0 of 10 selected definitions: fixed, tested.)"""
    only = {}
    for r in selection[selection["selected"]].itertuples(index=False):
        only.setdefault((r.tf, r.cell), set()).add(r.definition)
    return only


def append_summary_row(path, row):
    """One line appended in one write at the very end (the file's last line is checked to end with a newline first)."""
    path = Path(path)
    line = ",".join(str(row[c]) for c in REG_COLS) + "\n"
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(size - 1, 0))
        needs_nl = size > 0 and f.read(1) != b"\n"
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(("\n" if needs_nl else "") + line)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=("Q1", "Q2", "Q3", "Q3c", "Q5", "Q7"))
    ap.add_argument("--out", default=None, help="output folder (default research/p3_structures; REQUIRED for smoke runs)")
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke: first N instruments per cell (pipeline check only)")
    ap.add_argument("--nproc", type=int, default=2)
    ap.add_argument("--registry", default=None)
    ap.add_argument("--summary-registry", default=None)
    ap.add_argument("--no-registry", action="store_true")
    ap.add_argument("--label", default=None, help="table prefix (default the part); used for reruns so that published tables are not overwritten")
    ap.add_argument("--cells", default=None, help="only these cells, e.g. D1:recent:share_us,H4:recent:share_us (tf:track:group)")
    ap.add_argument("--only", default=None, help="only these definition ids (scratch checks)")
    ap.add_argument("--rerun-suffix", default="", help="suffix of the definition ids of a rerun, e.g. -r1 (a changed data rule is a new variant)")
    ap.add_argument("--account-100k-from", default=None, help="tables folder of the 10,000 USD run of this part: runs every definition x cell with >= 90%% of its first fills declined for minimum volume again on a 100,000 USD account (suffix -100k)")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    if a.nproc > 2:
        ap.error("at most 2 processes")
    part = a.part
    big = a.account_100k_from
    if big and part == "Q1":
        ap.error("the account-size variant exists for Q2 and Q3 only")
    start, suffix = (100_000.0, a.rerun_suffix + "-100k") if big else (10_000.0, a.rerun_suffix)
    src_tag = a.label or part
    tag = src_tag + ("_100k" if big else "")
    base_part = {"Q3c": "Q3c"}.get(part, part)
    out = Path(a.out) if a.out else HERE
    tables, figures = out / "tables", out / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    if big:
        sel0 = select_100k(src_tag, Path(big), a.rerun_suffix)
        if not sel0["selected"].any():
            print("NO 100k RUN: no definition x cell of %s reaches 90%% of first fills declined for minimum volume (largest share %.3f); no run is created, nothing is counted" % (
                src_tag, float(sel0["share_first_fills_declined"].max()) if len(sel0) else float("nan")))
            return None
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script="research/p3_structures/run_stage3g.py", args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT,
                         runs_root=runs_root)
    run["study"] = "S3G-structures-" + tag
    t0 = time.time()
    run_id = run.run_id
    raw = run.dir / "raw"
    raw.mkdir(exist_ok=True)
    date = time.strftime("%Y-%m-%d", time.gmtime())
    outputs = []
    status, notes = "failed", {"part": part}
    try:
        cells = D.stage1_cells(DF.PARTS[part])
        if a.cells:
            want = {tuple(x.split(":", 2)) for x in a.cells.split(",")}
            cells = [c for c in cells if (c["tf"], c["track"], c["group"]) in want]
            assert len(cells) == len(want), "unknown cell in --cells"
        cells.sort(key=lambda c: (GROUP_ORDER.get(c["group"], 9), c["tf"], c["track"], c["group"]))
        selection = None
        only = {}
        if big:
            selection = select_100k(src_tag, Path(big), a.rerun_suffix)
            only = only_from_selection(selection)       # definition ids WITHOUT the rerun suffix (select_100k strips it once; the worker adds it back)
            cells = [c for c in cells if (c["tf"], cell_name(c)) in only]
        tasks = [{"cell": c, "part": part, "limit": a.limit, "raw": str(raw), "start": start, "suffix": suffix,
                  "only": (only.get((c["tf"], cell_name(c))) if big else (set(a.only.split(",")) if a.only else None))} for c in cells]
        weight = {"H1": 30, "H4": 6, "D1": 1}
        order = sorted(range(len(tasks)), key=lambda k: -weight[tasks[k]["cell"]["tf"]] * len(tasks[k]["cell"]["rows"]))
        res = [None] * len(tasks)
        for k, r in zip(order, C.pool_map(cell_worker, [tasks[k] for k in order], nproc=a.nproc)):
            res[k] = r
        skipped, failed, rows, accs, skips, files, cells_info = [], [], [], [], [], [], []
        t_first, t_last = [], []
        for tk, r in zip(tasks, res):
            c = tk["cell"]
            if "error" in r:
                failed.append({"variant_id": "(whole cell)", "cell": cell_name(c), "tf": c["tf"], "error": r["error"]})
                continue
            skipped += r["skipped"]
            failed += r["failed"]
            rows += r["rows"]
            accs += r["account"]
            skips += r["skips"]
            if r.get("episodes_file"):
                files.append(r["episodes_file"])
            if "t_first" in r:
                t_first.append(r["t_first"])
                t_last.append(r["t_last"])
            cells_info.append({"tf": r["tf"], "cell": r["cell"], "n_instruments_run": r["n_units"], "boundary_epoch": r["boundary"],
                               "boundary_date": str(pd.Timestamp(int(r["boundary"]), unit="s").date()) if r["boundary"] else "",
                               "n_definitions_ok": len(r["account"]), "n_definitions_failed": len(r["failed"]), "seconds": round(r["seconds"], 1),
                               "instruments": ";".join(r["symbols"])})
        date_range = "%s .. %s (discovery; long track to 2018-12-31, recent track to 2021-12-31)" % (
            dl.epoch_text(min(t_first), True), dl.epoch_text(max(t_last), True)) if t_first else "no data"
        footer = runlog.figure_footer(run_id, dh, date_range)

        def table(df, name):
            p = tables / name
            write_table(df, p, footer)
            outputs.append(str(p))

        results = pd.DataFrame(rows)
        wide = stats.wide_table(results) if len(results) else pd.DataFrame()
        counts = stats.counts_table(wide) if len(wide) else pd.DataFrame()
        acc = pd.DataFrame(accs)
        pre = "s3g_%s_" % tag
        if selection is not None:
            table(selection, pre + "selection.csv")
        table(results, pre + "results.csv.gz")
        table(wide.merge(acc.drop(columns=["tf", "cell", "setup", "filter", "exit"]), on="variant_id", how="left") if len(wide) else wide, pre + "definitions.csv.gz")
        table(counts, pre + "counts.csv")
        table(acc, pre + "account.csv")
        table(pd.DataFrame(skips), pre + "skips_by_reason.csv")
        table(pd.DataFrame(skipped, columns=["tf", "track", "group", "symbol", "error"]), pre + "skipped_units.csv")
        table(pd.DataFrame(failed, columns=["variant_id", "cell", "tf", "error"]), pre + "failed_definitions.csv")
        table(pd.DataFrame(cells_info), pre + "cells.csv")
        fam = family_table(files, None) if files else pd.DataFrame()
        table(fam, pre + "family.csv")
        if part in ("Q5", "Q7") and files:
            table(structure_pool(files, part), pre + "structure.csv")
        surv = wide[wide["survivor"]] if len(wide) else wide
        table(surv, pre + "survivors.csv")
        from research.p3_structures import figs
        outputs += figs.make(tag, wide, acc, figures, footer)
        reg = registry_rows(part, run_id, date, dh, wide, acc) if len(wide) else pd.DataFrame(columns=REG_COLS)
        reg_path = None
        if not a.no_registry:
            reg_path = Path(a.registry) if a.registry else (REG_DETAIL if not smoke else out / "registry_stage3g.csv.gz")
            assert reg["variant_id"].is_unique
            if reg_path.exists():
                old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
                old = old[old["run_id"] != run_id]
                reg_all = pd.concat([old, reg.astype(str)], ignore_index=True)
            else:
                reg_all = reg.astype(str)
            assert reg_all["variant_id"].is_unique, "duplicate variant ids in the registry"
            reg_all.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
            outputs.append(str(reg_path))
        notes |= {"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "smoke": smoke, "n_definition_cells": int(len(wide)),
                  "n_failed_definition_cells": len(failed), "n_unit_skips": len(skipped), "n_partA_passers": int(wide["pass_A"].sum()) if len(wide) else 0,
                  "n_survivors": int(len(surv)), "nproc": a.nproc, "registry_detail": str(reg_path) if reg_path else None}
        status = "ok" if not failed else "ok_with_failed_definitions"
        runlog.finish_run(run, outputs, status, notes=notes)
        if not a.no_registry:                                       # the summary row goes in at the very end, in one write
            text = "S3G %s | %d definitions x cells | run %s" % (tag, len(wide), run_id)
            row = {c: "" for c in REG_COLS} | {"variant_id": "STRUCTURES-S3G:%s" % run_id, "run_id": run_id, "date": date, "phase": "3",
                                                "family": FAMILY, "rules_hash": hashlib.sha256("|".join(d["text"] for d in DF.definitions(part)).encode()).hexdigest(),
                                                "instrument_group": "all", "timeframe": ";".join(DF.PARTS[part]), "direction": "both",
                                                "period": "discovery", "data_hash": dh[:16], "cost_model": runlog.COST_MODEL, "n_trades": int(len(wide))}
            sp = Path(a.summary_registry) if a.summary_registry else (REG_SUMMARY if not smoke else out / "registry.csv")
            if smoke and not sp.exists():
                sp.write_text(",".join(REG_COLS) + "\n", encoding="utf-8")
            append_summary_row(sp, row)
        print("RESULT %s part=%s definitions_x_cells=%d partA_passers=%d survivors=%d failed=%d wall=%.0fs" % (
            run_id, part, len(wide), int(wide["pass_A"].sum()) if len(wide) else 0, len(surv), len(failed), time.time() - t0))
    except BaseException as e:          # noqa: BLE001 - the run is marked failed and never quoted
        runlog.finish_run(run, outputs, "failed", notes=notes | {"error": "%s: %s" % (type(e).__name__, e)})
        raise
    return run_id


if __name__ == "__main__":
    main()
