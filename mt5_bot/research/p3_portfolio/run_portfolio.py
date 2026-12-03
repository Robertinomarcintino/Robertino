# -*- coding: utf-8 -*-
"""Portfolio-level effects of programme v1.19 / v1.20 s3o: one logged run per effect, counted.

    python research/p3_portfolio/run_portfolio.py --effect L1|L2|L4|L5|L3 [--balance 10000] [--only IDS.txt] [--out DIR] [--limit N] [--no-registry]

Smoke runs (--limit) REQUIRE --out and write no registry row; nothing of a smoke run may be read or acted on."""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_portfolio import core as K  # noqa: E402
from research.p3_portfolio import defs as DF  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

REG_COLS = R3.REG_COLS
REG_PATH = MT5 / "reports" / "registry_stage3o.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3o_portfolio"
SCRIPT = "research/p3_portfolio/run_portfolio.py"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--effect", required=True, choices=["L1", "L2", "L3", "L4", "L5"])
    ap.add_argument("--balance", type=float, default=10_000.0)
    ap.add_argument("--only", default=None, help="text file with definition ids (account-size variant of the ids that were declined for minimum volume)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    runs_root = a.runs_root or (str(out / "runs") if smoke else None)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=runs_root)
    run["study"] = "S3o-" + a.effect
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    outputs = []
    date = time.strftime("%Y-%m-%d", time.gmtime())
    tag = a.effect + ("" if a.balance == 10_000.0 else "-%dk" % int(a.balance / 1000))
    defs = DF.definitions(a.effect)
    if a.only:
        keep = set(Path(a.only).read_text().split())
        defs = [d for d in defs if d["id"] in keep]
        assert defs, "no definition left"
    if a.balance != 10_000.0:
        for d in defs:
            d["id"] += "-%dk" % int(a.balance / 1000)
    if a.limit:
        defs = defs[:a.limit]
    rows, peryear, perinst, errors, uinfo = [], [], [], [], {}
    cache = {}
    for d in defs:
        key = (d["universe_effect"], d["universe"])
        if key not in cache:
            cache.clear()
            cache[key] = K.get_universe(*key)
            Un = cache[key]
            uinfo[key] = {"universe": d["universe"], "n_instruments": len(Un.units), "boundary": Un.boundary, "boundary_rule": Un.boundary_rule,
                          "first": int(min(u.t[0] for u in Un.units)), "last": int(max(u.t[-1] for u in Un.units)), "symbols": ",".join(u.symbol for u in Un.units)}
        Un = cache[key]
        if d["effect"] == "L5" and len(Un.units) < 10:
            errors.append({"id": d["id"], "error": "NOT RUN (v1.20): universe has %d instruments, fewer than 10" % len(Un.units)})
            continue
        try:
            fig, res, _ = K.run_definition(Un, d, start=a.balance)
        except Exception as e:      # noqa: BLE001 - listed, not hidden (rule 7)
            errors.append({"id": d["id"], "error": "%s: %s" % (type(e).__name__, str(e)[:300])})
            continue
        rows.append({"id": d["id"], "effect": d["effect"], "universe": d["universe"], **{k: v for k, v in d.items() if k in ("k", "stop", "formation", "hold", "cond", "pred")}, **fig})
        py = AC.per_year(res.equity, a.balance)
        peryear += [{"id": d["id"], "year": int(y), "return_pct": float(v)} for y, v in py.items()]
        pi = AC.per_instrument(res, Un.boundary)
        pi.insert(0, "id", d["id"])
        perinst.append(pi)
        print(d["id"], "A t=%.2f B t=%.2f weeks=%d declined=%.2f" % (fig["A_t"], fig["B_t"], fig["A_weeks"], fig["declined_share"]), flush=True)
    wide = pd.DataFrame(rows)
    t_first = min(v["first"] for v in uinfo.values())
    t_last = max(v["last"] for v in uinfo.values())
    date_range = "%s .. %s (discovery periods of the tracks)" % (dl.epoch_text(t_first, True), dl.epoch_text(t_last, True))
    footer = runlog.figure_footer(run.run_id, dh, date_range)

    def table(df, name):
        p = tabs / ("%s_%s_%s" % (tag.lower(), run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    n = len(wide)
    ea, es_ = stats.chance(n) if n else (0.0, 0.0)
    counts = pd.DataFrame([{"effect": a.effect, "balance": a.balance, "tested": n, "passed_A": int(wide["passed_A"].sum()) if n else 0,
                            "survivors": int(wide["survivor"].sum()) if n else 0, "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es_,
                            "no_trade": int((wide["tickets"] == 0).sum()) if n else 0}])
    table(wide, "definitions.csv")
    table(counts, "counts.csv")
    table(pd.DataFrame(peryear), "per_year.csv.gz")
    table(pd.concat(perinst, ignore_index=True) if perinst else pd.DataFrame(), "per_instrument.csv.gz")
    table(pd.DataFrame(list(uinfo.values())), "universes_run.csv")
    table(pd.DataFrame(errors, columns=["id", "error"]), "errors.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in rows:
        d = next(x for x in defs if x["id"] == r["id"])
        reg.append({"variant_id": "S3O-" + r["id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256((DF.rules_text(d) + " | balance %g" % a.balance).encode()).hexdigest(),
                    "instrument_group": "%s:%s" % (d["effect"], d["universe"]), "timeframe": "M15" if d["effect"] == "L3" else "D1", "direction": "both",
                    "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["tickets"]), "win_rate": "", "profit_factor": "",
                    "reward_risk": "", "max_dd_pct": f(r["max_dd"]), "ann_return_pct": f(r["ret_per_year"]), "profitable_months_pct": "", "score": "",
                    "passes_gates": str(bool(r["survivor"]))})
    reg = pd.DataFrame(reg, columns=REG_COLS)
    reg_path = None
    if not a.no_registry and n:
        reg_path = REG_PATH if not smoke else out / "registry_stage3o.csv.gz"
        if reg_path.exists():
            old = pd.read_csv(reg_path, dtype=str, keep_default_na=False)
            assert not set(old["variant_id"]) & set(reg["variant_id"])
            allreg = pd.concat([old, reg.astype(str).replace("nan", "")], ignore_index=True)
        else:
            allreg = reg
        allreg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    wall = round(time.time() - t0, 1)
    notes = {"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "effect": a.effect, "balance": a.balance, "n_definitions": n,
             "n_partA_passers": int(counts["passed_A"].iloc[0]), "n_survivors": int(counts["survivors"].iloc[0]), "n_errors": len(errors),
             "registry": str(reg_path) if reg_path else None}
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes=notes)
    if not smoke and not a.no_registry and n:
        rules_hash = hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest()
        cols = {"variant_id": "PORTFOLIO-S3O-%s:%s" % (tag, run.run_id), "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": rules_hash, "instrument_group": "all", "timeframe": "M15" if a.effect == "L3" else "D1", "direction": "both", "period": "discovery",
                "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(n)}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        line = ",".join(cols.get(k, "") for k in header) + "\n"
        with open(SUMMARY, "ab") as fh:
            fh.write(line.encode("utf-8"))
    print("RESULT %s %s definitions=%d partA_passers=%d survivors=%d errors=%d wall=%.0fs" % (run.run_id, tag, n, counts["passed_A"].iloc[0], counts["survivors"].iloc[0], len(errors), wall))
    return run.run_id


if __name__ == "__main__":
    main()
