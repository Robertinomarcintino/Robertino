# -*- coding: utf-8 -*-
"""Runner of one level of the exact-indicator track (PLAN 11.6): a frozen unit list -> one row per unit and zone, the classified units' full statistics, the luck expectation.

    python -m research.p3_exact.run_level --units LIST.json --sha256 HEX [--period discovery|exact] [--addendum-id ID] [--run-id ID | --run-prefix P3] [--n-sets 1000] [--include-financing] [--smoke DIR]

* The list's SHA-256 (of the file's bytes) must equal --sha256, else nothing runs.
* Before any unit runs: every instrument and bar size of the list is checked with research/p3_videoset_c/pipeline.affordable; one "not affordable" refuses the whole list (NotAffordable names them all).
* Data only through data.prepare (the earlier tracks' loaders). Period ``discovery``: discovery bars. Period ``exact`` (zones 1 to 3, PLAN 11.2 / D-138): needs ``--addendum-id``; the runner reads the
  gate's marker ``exact_open_<id>.json`` (written by ``python -m tester.gate open-exact``), refuses a list whose SHA-256 is not the marker's, appends the start (time, list hash, run ID) to
  ``exact_starts_<id>.jsonl`` beside the markers, runs, writes the tables, and only then writes ``exact_spent_<id>.json`` through gate.spend_exact. A crash leaves the marker open and the start recorded;
  a spent marker refuses any further run (one list, one run). There is NO command-line option for the marker folder, and ``--smoke`` cannot be combined with period ``exact``.
* Writes under runs/<run_id>/: run record run.json (run ID, data hash, cost model version, code hashes, list hash, trade file SHA-256), tables/*.csv with the run footer, one compressed per-trade file
  tables/trades_all_units.csv.gz, summary.txt (one screen). A REAL run (not --smoke) also writes one registry row per unit, ``reports/registry_p3_exact_<run_id>.csv.gz`` (columns of
  research/p3_videoset_c/runcommon.REG_COLS, rows by p3_videoset_c/pipeline.registry_row); in smoke mode the file goes to DIR next to runs/. It writes no log line (that is the lead's).
  ``--smoke DIR`` writes everything under DIR and registers nothing in the real registry (as research/p3_videoset_c).
* Every unit that fails (bad data, missing key, volume missing) is written to tables/unit_errors.csv and the run goes on (rule 7).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_videoset import pipeline as PL0  # noqa: E402
from tester import gate as G  # noqa: E402

from . import data as DATA  # noqa: E402
from . import engine as E  # noqa: E402
from . import luck as LK  # noqa: E402
from . import stats as ST  # noqa: E402
from . import units as U  # noqa: E402
from . import zones as Z  # noqa: E402

SCRIPT = "research/p3_exact/run_level.py"
REGISTRY_PREFIX = "registry_p3_exact_"
PERIOD_LABEL = "zones123:%s"


class NotAffordable(RuntimeError):
    """The list names an instrument and bar size that the programme's own affordability flag marks as not affordable (PLAN section 5)."""


class ExactRefused(RuntimeError):
    """The period 'exact' may not run with these arguments (no addendum id, wrong list, smoke on the real data, spent marker)."""


def affordable_flag(symbol: str, tf: str):
    """research/p3_videoset_c/pipeline.affordable: True / False, or None where the programme has no flag for the bar size (M15) or the symbol is not in the universe (then the unit fails on its own)."""
    from research.p3_videoset_c import pipeline as VC
    try:
        return VC.affordable(symbol, tf)
    except KeyError:
        return None


def check_affordable(units, flag=None) -> list:
    """Every (instrument, bar size) of the list, the higher timeframe included. Returns the not-affordable ones as a sorted list of (symbol, tf); raises NotAffordable naming all of them."""
    flag = flag or affordable_flag
    seen = sorted({(u.instrument, tf) for u in units for tf in ((u.tf, u.htf) if u.htf else (u.tf,))})
    bad = [(s, tf) for s, tf in seen if flag(s, tf) is False]
    if bad:
        raise NotAffordable("not affordable (PLAN section 5), the whole list is refused: " + ", ".join("%s %s" % x for x in bad))
    return bad


def _trade_frame(unit, run, chart) -> pd.DataFrame:
    """Every taken trade of one unit (base case): bar times of signal, entry and exit, side, fill, exit price, stop distance, R before and after commission, exit reason, zone."""
    from . import kernel as K
    tr = run.trades
    n = len(tr["r"])
    if n == 0:
        return pd.DataFrame()
    t = np.asarray(chart.t, np.int64)
    dist = np.asarray(tr["dist"], np.float64)
    r_after = np.asarray(tr["r"], np.float64)
    return pd.DataFrame({"unit_id": unit.unit_id, "t_signal": t[tr["sig_i"]], "t_entry": t[tr["ie"]], "t_exit": t[tr["ix"]], "side": np.asarray(tr["side"], np.int64), "fill": tr["fill"],
                         "exit_price": tr["exit_px"], "stop_distance": dist, "r_before_commission": r_after + float(chart.comm) / dist, "r_after_commission": r_after,
                         "exit_reason": [K.REASONS.get(int(x), str(int(x))) for x in tr["reason"]], "zone": np.asarray(tr["zone"], np.int64)})


def write_trade_file(frames, path: Path, footer: str) -> str:
    """One gzip CSV (footer as first comment line, deterministic bytes: no time stamp in the header). Returns its SHA-256."""
    df = pd.concat([f for f in frames if len(f)], ignore_index=True) if any(len(f) for f in frames) else pd.DataFrame(columns=["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price",
                                                                                                                           "stop_distance", "r_before_commission", "r_after_commission",
                                                                                                                           "exit_reason", "zone"])
    text = "# %s\n" % footer + df.to_csv(index=False, lineterminator="\n", float_format="%.9g")
    with open(path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            gz.write(text.encode("utf-8"))
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def registry_rows(units, summary_by_unit: dict, r_by_unit: dict, run_id: str, dh: str, date: str, period: str) -> pd.DataFrame:
    """One row per unit of the list (every unit counts in N, also one that failed: n_trades and statistics empty, passes_gates empty). Built by p3_videoset_c/pipeline.registry_row (columns
    runcommon.REG_COLS); the fields of that earlier track are replaced where they name it: family, rules_hash (the unit's), cost model, period label, passes_gates = classified (zones 1 to 3 together)."""
    from research.p3_videoset_c import pipeline as VC
    from research.p3_videoset_c import runcommon as RC
    rows = []
    for u in units:
        r = r_by_unit.get(u.unit_id)
        row = VC.registry_row({"variant_id": u.unit_id}, {"r": r if r is not None else np.zeros(0)}, run_id, dh or "no-manifest", date, u.instrument, u.tf)
        row.update({"family": "p3_exact", "rules_hash": u.rules_hash, "direction": u.exit["sides"], "period": PERIOD_LABEL % period, "cost_model": dl.COST_MODEL,
                    "passes_gates": "" if u.unit_id not in summary_by_unit else bool(summary_by_unit[u.unit_id]["classified"])})
        if r is None:
            row.update({"n_trades": "", "win_rate": "", "profit_factor": "", "reward_risk": ""})
        rows.append(row)
    df = pd.DataFrame(rows, columns=RC.REG_COLS)
    assert df["variant_id"].is_unique
    return df


def write_registry(df: pd.DataFrame, path: Path) -> str:
    """gz CSV as the newest earlier track writes it (reg_df.to_csv(..., compression='gzip')); exclusive: an existing file is never overwritten."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError("%s exists: registry rows of a run are written once" % path)
    df.to_csv(path, index=False, lineterminator="\n", compression="gzip")
    return str(path)


def summary_text(notes: dict, run_id: str, period: str, list_sha: str, trades_sha: str, registry_path) -> str:
    """The one-screen summary (fewer than 25 lines)."""
    n = notes
    lines = ["run %s   period %s   smoke %s" % (run_id, period, n["smoke"]),
             "unit list sha256 %s" % list_sha, "data hash %s | cost model %s" % ((n["data_hash_full"] or "no-manifest")[:16], n["cost_model"]), "data %s" % n["date_range"],
             "",
             "units listed      %d" % n["n_units_listed"], "units run         %d" % n["n_units_run"], "units with error  %d (tables/unit_errors.csv)" % n["n_units_error"],
             "",
             "units classified  %d" % n["n_classified"],
             "expected by luck  %.3f   (sum over units of the share of %d benchmark sets that classify)" % (n["expected_by_luck"], n["n_sets"]),
             "classified minus expected  %+.3f" % (n["n_classified"] - n["expected_by_luck"]),
             "benchmark shortfall share  mean %.4f  max %.4f   (share of benchmark sets with fewer random trades than the unit made; units with trades only)" % (
                 n["luck_shortfall_share_mean"], n["luck_shortfall_share_max"]),
             "",
             "per-trade file  tables/trades_all_units.csv.gz  sha256 %s" % trades_sha, "registry rows    %s" % (registry_path or "none"), "wall time %.0f s" % n["wall_seconds"]]
    return "\n".join(lines) + "\n"


def _financing(chart, tr, tf):
    """(fin_r array or None): nights and the financing estimate in R by the earlier tracks' function (today's swap table); NaN where not available."""
    from research.p3_trend import libz as Zl
    from research.p3_videoset import sim as SM
    if len(tr["r"]) == 0:
        return np.zeros(0)
    spec = Zl.finance_spec(chart.symbol)
    t = SM.financing({"side": tr["side"].astype(np.int64), "ie": tr["ie"], "ix": tr["ix"], "reason": tr["reason"], "fill": tr["fill"], "dist": tr["dist"]},
                     chart.t, chart.c, U.TF_SECONDS[tf], spec)
    return np.asarray(t["fin_r"], np.float64)


def _zone_rows(unit: U.Unit, run: E.UnitRun, cl: dict, fin_info: dict) -> list:
    rows = []
    for z in Z.ZONES:
        b = cl["zones"][z]
        rows.append({"unit_id": unit.unit_id, "setup_id": unit.setup_id, "instrument": unit.instrument, "tf": unit.tf, "htf": unit.htf or "", "rules_hash": unit.rules_hash, "zone": z,
                     "n_trades": b["n"], "n_long": b["n_long"], "n_short": b["n_short"], "mean_r": b["mean_r"], "t_weekly": b["t_weekly"], "n_weeks": b["n_weeks"], "min_trades": b["min_trades"],
                     "ok_mean_r_positive": b["ok_mean"], "ok_min_trades": b["ok_n"], "ok_t_weekly": b["ok_t"], "zone_ok": b["ok"], "unit_classified": cl["classified"], **fin_info})
    return rows


def _summary_row(unit: U.Unit, run: E.UnitRun, cl: dict, luckres: dict, secs: float) -> dict:
    c = run.counts
    row = {"unit_id": unit.unit_id, "setup_id": unit.setup_id, "instrument": unit.instrument, "tf": unit.tf, "htf": unit.htf or "", "rules_hash": unit.rules_hash, "n_bars": run.n_bars,
           "warmup_end_index": run.warmup_end, "classified": cl["classified"], "trades_total": int(len(run.trades["r"]))}
    row.update(c)
    row.update({"luck_p": luckres["p_luck"], "luck_n_sets": luckres["n_sets"], "luck_shortfall_share": luckres["shortfall_share"], "luck_note": luckres["reason"], "seconds": round(secs, 3)})
    return row


def run_level(list_path, sha256: str, out_root=None, *, period: str = "discovery", run_id: str = None, run_prefix: str = "P3", n_sets: int = LK.N_SETS, include_financing: bool = False,
              smoke: bool = False, unit_loader=None, argv=None, log=print, addendum_id: str = None, gate_state_dir=None, afford=None, registry_dir=None) -> dict:
    """The whole level. out_root: runs root (default runlog.default_runs_root(); in smoke mode DIR/runs). unit_loader(symbol, tf, period) -> ChartData (default: data.prepare, which gets the addendum id
    and the gate's marker folder for period exact). Returns a summary dict.
    TEST HOOKS (the command line has none of them): ``gate_state_dir`` (a temporary gate folder instead of mt5_bot/reports/gate), ``afford`` (flag function), ``registry_dir`` (default: mt5_bot/reports for a
    real run with the default out_root, else the folder that holds out_root)."""
    t_start = time.time()
    units, header, list_sha = U.load_unit_list(list_path, sha256)                  # refuses a wrong hash before anything else
    exact = period == dl.EXACT_PERIOD
    if exact:
        if smoke and unit_loader is None:
            raise ExactRefused("--smoke cannot be combined with period 'exact' on the real data folder")
        if not addendum_id:
            raise ExactRefused("period 'exact' needs --addendum-id")
        try:
            om = G.exact_open_marker(gate_state_dir, addendum_id)
        except G.GateRefusal as e:
            raise ExactRefused(str(e))
        if om["list_sha256"] != list_sha:
            raise ExactRefused("the unit list's SHA-256 %s is not the one of the exact marker for %s (%s)" % (list_sha, addendum_id, om["list_sha256"]))
    elif addendum_id:
        raise ExactRefused("--addendum-id belongs to period 'exact'")
    check_affordable(units, afford)                                                # refuses the whole list before any unit runs
    marker_dir = G.State(gate_state_dir).markers
    if unit_loader is not None:
        loader = unit_loader
    elif exact:
        loader = lambda sym, tf, per: DATA.prepare(sym, tf, per, addendum_id, marker_dir)       # noqa: E731 - the marker folder is the gate's own (tests inject a temporary one through gate_state_dir)
    else:
        loader = DATA.prepare
    dh = DATA.data_hash()
    root = Path(out_root) if out_root is not None else runlog.default_runs_root()
    if registry_dir is not None:
        reg_dir = Path(registry_dir)
    elif out_root is None and not smoke:
        reg_dir = MT5 / "reports"
    else:
        reg_dir = root.parent
    if run_id and not smoke:
        run = PL0.new_fixed_run(run_id, SCRIPT, list(argv or sys.argv[1:]), dh, runs_root=root)
    else:
        run = runlog.new_run(run_prefix, script=SCRIPT, args=list(argv or sys.argv[1:]), data_hash=dh, export_name=DATA.C.EXPORT, runs_root=str(root))
    run["study"] = "exact-indicator track (PLAN section 11)"
    run["source"] = "real"
    run["smoke"] = bool(smoke)
    run["period"] = period
    if exact:
        run["exact"] = {"addendum_id": addendum_id, "marker_list_sha256": om["list_sha256"], "marker_addendum_sha256": om.get("addendum_sha256"), "marker_n_units": om.get("n_units")}
    run["cost_model"] = dl.COST_MODEL
    run["unit_list"] = {"path": str(list_path), "sha256": list_sha, **header}
    run["settings"] = {"n_sets_luck": int(n_sets), "include_financing": bool(include_financing), "boot_resamples": ST.BOOT_RESAMPLES, "sharpe_days": ST.SHARPE_DAYS, "risk_fraction": ST.RISK_FRACTION,
                       "luck_seed_base": LK.LUCK_SEED, "period": period}
    run["code_file_sha256"] = DATA.code_hashes()
    runlog._write(run)
    tabs = run.dir / "tables"
    tabs.mkdir(exist_ok=True)

    def say(msg):
        log("%s %s" % (time.strftime("%H:%M:%S"), msg))
        with open(run.dir / "progress.log", "a") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))

    if exact:
        starts = G.record_exact_start(gate_state_dir, addendum_id, list_sha, run.run_id)      # recorded before the first unit runs: a crash leaves it behind and the marker open
        run["exact"]["starts_file"] = str(starts)
        runlog._write(run)
    say("run %s started (smoke=%s), %d units, list %s" % (run.run_id, smoke, len(units), list_sha[:16]))
    charts, indcache = {}, {}
    zone_rows, summary, errors, full_rows, year_rows, luck_rows = [], [], [], [], [], []
    trade_frames, r_by_unit = [], {}
    luck_results = []
    first_last = [None, None]
    for ui, unit in enumerate(units):
        t0 = time.time()
        try:
            ck = (unit.instrument, unit.tf)
            if ck not in charts:
                charts[ck] = loader(unit.instrument, unit.tf, period)
            chart = charts[ck]
            htf = None
            if unit.htf:
                hk = (unit.instrument, unit.htf)
                if hk not in charts:
                    charts[hk] = loader(unit.instrument, unit.htf, period)
                htf = charts[hk]
            first_last[0] = int(chart.t[0]) if first_last[0] is None else min(first_last[0], int(chart.t[0]))
            first_last[1] = int(chart.t[-1]) if first_last[1] is None else max(first_last[1], int(chart.t[-1]))
            cache = indcache.setdefault(ck + (unit.htf,), {})
            base = E.run_unit(unit, chart, htf, cache=cache)
            tr = base.trades
            fin = _financing(chart, tr, unit.tf) if include_financing else None
            r = ST.net_r(tr, fin, include_financing)
            cl = ST.classify_zones(r, tr["t_entry"], tr["zone"], unit.tf, tr["side"])
            lk = LK.benchmark_unit(chart, E.atr_of(chart, int(unit.exit["stop"].get("atr_len", 14))), base.warmup_end, tr, unit.unit_id, unit.tf, n_sets)
            luck_results.append(lk)
            fin_info = {"financing_in_net_r": bool(include_financing)}
            trade_frames.append(_trade_frame(unit, base, chart))
            r_by_unit[unit.unit_id] = np.asarray(r, np.float64)
            zone_rows += _zone_rows(unit, base, cl, fin_info)
            summary.append(_summary_row(unit, base, cl, lk, time.time() - t0))
            luck_rows.append({"unit_id": unit.unit_id, "p_luck": lk["p_luck"], "n_sets": lk["n_sets"], "seeds": ";".join(str(s) for s in lk["seeds"]), "shortfall_share": lk["shortfall_share"],
                              "seconds": round(lk["seconds"], 3), "note": lk["reason"]})
            if cl["classified"]:
                stress = E.run_unit(unit, chart, htf, stress=True, cache=cache)
                if include_financing and len(stress.trades["r"]):         # PLAN 5 stress case: swap x 1.5 on the paying side (a positive estimate is paid), received swap as it is
                    sf = _financing(chart, stress.trades, unit.tf)
                    stress.trades["r"] = stress.trades["r"] - np.where(np.isfinite(sf), np.where(sf > 0, 1.5 * sf, sf), 0.0)
                fin_all = fin if fin is not None else _financing(chart, tr, unit.tf)
                spans = ST.zone_spans(chart)
                seed = ST.seed_from_text(unit.unit_id, 1)
                for z in (1, 2, 3, 0):
                    mask = (tr["zone"] == z) if z else np.ones(len(tr["r"]), bool)
                    smask = (stress.trades["zone"] == z) if z else np.ones(len(stress.trades["r"]), bool)
                    bench = {"mean_r": lk["per_zone"][z]["mean"]} if (z and lk["n_sets"]) else None
                    fs = ST.full_stats(tr, mask, chart=chart, tf=unit.tf, seed=seed + z, fin_r=fin_all, include_financing=include_financing, stress_trades=stress.trades, stress_mask=smask,
                                       bench=bench, span=spans.get(z))
                    by_year = fs.pop("by_year_entry_r", {})
                    full_rows.append({"unit_id": unit.unit_id, "instrument": unit.instrument, "tf": unit.tf, "zone": ("all" if z == 0 else z), **fs})
                    for y, v in by_year.items():
                        year_rows.append({"unit_id": unit.unit_id, "zone": ("all" if z == 0 else z), "year": y, "sum_net_r": v})
            say("%d/%d %s: trades %d, classified %s, luck p %.4f (%.1fs)" % (ui + 1, len(units), unit.unit_id, len(tr["r"]), cl["classified"], lk["p_luck"], time.time() - t0))
        except Exception as e:                      # noqa: BLE001 - recorded, the unit is skipped, the run goes on (rule 7)
            errors.append({"unit_id": unit.unit_id, "error": "%s: %s" % (type(e).__name__, e)})
            say("%d/%d %s: ERROR %s: %s" % (ui + 1, len(units), unit.unit_id, type(e).__name__, e))
    date_range = ("%s .. %s (%s)" % (dl.epoch_text(first_last[0], True), dl.epoch_text(first_last[1], True), period)) if first_last[0] is not None else "no data loaded"
    footer = runlog.figure_footer(run.run_id, dh, date_range) + " | unit list sha256 " + list_sha
    outputs = []

    def table(rows, name):
        df = pd.DataFrame(rows)
        outputs.append(PL0.write_table(df, tabs / name, footer))

    table(zone_rows, "unit_zone_rows.csv")
    table(summary, "unit_summary.csv")
    table(full_rows, "classified_full_stats.csv")
    table(year_rows, "classified_by_year.csv")
    table(luck_rows, "luck_by_unit.csv")
    table(errors, "unit_errors.csv")
    trades_path = tabs / "trades_all_units.csv.gz"
    trades_sha = write_trade_file(trade_frames, trades_path, footer)
    outputs.append(str(trades_path))
    n_class = int(sum(1 for s in summary if s["classified"]))
    exp = LK.expected_by_luck(luck_results)
    sf = [x["shortfall_share"] for x in luck_results if x["n_sets"] and np.isfinite(x["shortfall_share"])]
    date = time.strftime("%Y-%m-%d", time.gmtime())
    reg_path = write_registry(registry_rows(units, {s_["unit_id"]: s_ for s_ in summary}, r_by_unit, run.run_id, dh, date, period), reg_dir / (REGISTRY_PREFIX + run.run_id + ".csv.gz"))
    outputs.append(reg_path)
    notes = {"n_units_listed": len(units), "n_units_run": len(summary), "n_units_error": len(errors), "n_classified": n_class, "expected_by_luck": exp, "classified_minus_expected": n_class - exp,
             "luck_shortfall_share_mean": float(np.mean(sf)) if sf else float("nan"), "luck_shortfall_share_max": float(np.max(sf)) if sf else float("nan"), "n_units_with_benchmark": len(sf),
             "n_sets": int(n_sets), "date_range": date_range, "wall_seconds": round(time.time() - t_start, 1), "smoke": bool(smoke), "data_hash_full": dh, "cost_model": dl.COST_MODEL,
             "unit_list_sha256": list_sha, "trades_file": "tables/trades_all_units.csv.gz", "trades_file_sha256": trades_sha, "registry_file": reg_path, "registry_rows": len(units)}
    text = summary_text(notes, run.run_id, period, list_sha, trades_sha, reg_path)
    (run.dir / "summary.txt").write_text(text, encoding="utf-8")
    outputs.append(str(run.dir / "summary.txt"))
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_unit_errors", notes=notes)
    if exact:
        G.spend_exact(gate_state_dir, addendum_id, run.run_id)                      # only now: all units have run and the tables are written
    say("done: %d units run, %d classified, expected by luck %.3f, %d errors (%.0fs)" % (len(summary), n_class, exp, len(errors), time.time() - t_start))
    return {"run_id": run.run_id, "run_dir": str(run.dir), **notes}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--units", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--period", default="discovery", choices=["discovery", "exact"])
    ap.add_argument("--addendum-id", default=None, help="period exact only: the addendum id of gate.py open-exact")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--run-prefix", default="P3")
    ap.add_argument("--n-sets", type=int, default=LK.N_SETS)
    ap.add_argument("--include-financing", action="store_true")
    ap.add_argument("--smoke", default=None, help="scratch root: runs go to DIR/runs, registry rows to DIR, nothing is registered for real; not with --period exact")
    a = ap.parse_args(argv)
    smoke = a.smoke is not None
    if smoke and a.period == dl.EXACT_PERIOD:
        ap.error("--smoke cannot be combined with --period exact")
    out_root = (Path(a.smoke) / "runs") if smoke else None
    res = run_level(a.units, a.sha256, out_root, period=a.period, run_id=a.run_id, run_prefix=a.run_prefix, n_sets=a.n_sets, include_financing=a.include_financing, smoke=smoke, argv=argv,
                    addendum_id=a.addendum_id)
    print("RESULT %s units=%d classified=%d expected_by_luck=%.3f" % (res["run_id"], res["n_units_run"], res["n_classified"], res["expected_by_luck"]))
    return res


if __name__ == "__main__":
    main()
