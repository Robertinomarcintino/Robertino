# -*- coding: utf-8 -*-
"""Runner of one level of the exact-indicator track (PLAN 11.6): a frozen unit list -> one row per unit and zone, the classified units' full statistics, the luck expectation.

    python -m research.p3_exact.run_level --units LIST.json --sha256 HEX [--period discovery] [--run-id ID | --run-prefix P3] [--n-sets 500] [--include-financing] [--smoke DIR]

* The list's SHA-256 (of the file's bytes) must equal --sha256, else nothing runs.
* Data only through data.prepare (the earlier tracks' loaders, discovery period); another period raises PeriodNotAvailable per unit (logged, the unit is skipped) unless a ``unit_loader`` is passed to
  ``run_level()`` by the lead's extended loader. The runner never touches the locks.
* Writes under runs/<run_id>/ (run record run.json with run ID, data hash, cost model version, code hashes, list hash; tables/*.csv with the run footer). It writes NO registry row and no log line:
  that is the lead's. ``--smoke DIR`` writes everything under DIR/runs and registers nothing (as research/p3_videoset_c).
* Every unit that fails (bad data, missing key) is written to tables/unit_errors.csv and the run goes on (rule 7).
"""
from __future__ import annotations

import argparse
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

from . import data as DATA  # noqa: E402
from . import engine as E  # noqa: E402
from . import luck as LK  # noqa: E402
from . import stats as ST  # noqa: E402
from . import units as U  # noqa: E402
from . import zones as Z  # noqa: E402

SCRIPT = "research/p3_exact/run_level.py"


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
              smoke: bool = False, unit_loader=None, argv=None, log=print) -> dict:
    """The whole level. out_root: runs root (default runlog.default_runs_root(); in smoke mode DIR/runs). unit_loader(symbol, tf, period) -> ChartData (default data.prepare). Returns a summary dict."""
    t_start = time.time()
    units, header, list_sha = U.load_unit_list(list_path, sha256)                  # refuses a wrong hash before anything else
    loader = unit_loader or DATA.prepare
    dh = DATA.data_hash()
    root = Path(out_root) if out_root is not None else runlog.default_runs_root()
    if run_id and not smoke:
        run = PL0.new_fixed_run(run_id, SCRIPT, list(argv or sys.argv[1:]), dh, runs_root=root)
    else:
        run = runlog.new_run(run_prefix, script=SCRIPT, args=list(argv or sys.argv[1:]), data_hash=dh, export_name=DATA.C.EXPORT, runs_root=str(root))
    run["study"] = "exact-indicator track (PLAN section 11)"
    run["source"] = "real"
    run["smoke"] = bool(smoke)
    run["period"] = period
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

    say("run %s started (smoke=%s), %d units, list %s" % (run.run_id, smoke, len(units), list_sha[:16]))
    charts, indcache = {}, {}
    zone_rows, summary, errors, full_rows, year_rows, luck_rows = [], [], [], [], [], []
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
    n_class = int(sum(1 for s in summary if s["classified"]))
    exp = LK.expected_by_luck(luck_results)
    notes = {"n_units_listed": len(units), "n_units_run": len(summary), "n_units_error": len(errors), "n_classified": n_class, "expected_by_luck": exp, "n_sets": int(n_sets),
             "date_range": date_range, "wall_seconds": round(time.time() - t_start, 1), "smoke": bool(smoke), "data_hash_full": dh, "cost_model": dl.COST_MODEL, "unit_list_sha256": list_sha}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_unit_errors", notes=notes)
    say("done: %d units run, %d classified, expected by luck %.3f, %d errors (%.0fs)" % (len(summary), n_class, exp, len(errors), time.time() - t_start))
    return {"run_id": run.run_id, "run_dir": str(run.dir), **notes}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--units", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--period", default="discovery")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--run-prefix", default="P3")
    ap.add_argument("--n-sets", type=int, default=LK.N_SETS)
    ap.add_argument("--include-financing", action="store_true")
    ap.add_argument("--smoke", default=None, help="scratch root: runs go to DIR/runs, nothing is registered")
    a = ap.parse_args(argv)
    smoke = a.smoke is not None
    out_root = (Path(a.smoke) / "runs") if smoke else None
    res = run_level(a.units, a.sha256, out_root, period=a.period, run_id=a.run_id, run_prefix=a.run_prefix, n_sets=a.n_sets, include_financing=a.include_financing, smoke=smoke, argv=argv)
    print("RESULT %s units=%d classified=%d expected_by_luck=%.3f" % (res["run_id"], res["n_units_run"], res["n_classified"], res["expected_by_luck"]))
    return res


if __name__ == "__main__":
    main()
