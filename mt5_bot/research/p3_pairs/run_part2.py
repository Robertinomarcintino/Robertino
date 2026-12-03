# -*- coding: utf-8 -*-
"""s3r part 2, counted: n (60, 120) x group (metals, energy, indices, all).   python research/p3_pairs/run_part2.py [--out DIR] [--no-registry]"""
import argparse
import hashlib
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_portfolio_numba")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))
from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_pairs import accounts as ACC  # noqa: E402
from research.p3_pairs import pairs_def as P  # noqa: E402
from research.p3_portfolio import account as AC  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_setups.sim import stats  # noqa: E402

SCRIPT = "research/p3_pairs/run_part2.py"
REG_PATH = MT5 / "reports" / "registry_stage3r.csv.gz"
SUMMARY = MT5 / "reports" / "registry.csv"
FAMILY = "s3r_named_pairs"


def rules(g, n):
    return ("S3r named pairs (programme v1.22) | group %s | spread ln P1 - ln P2 on common days, z from the previous %d values | open when |z| crosses 2 from inside (not before z has been inside 1), "
            "close at the zero crossing, |z| >= 4 or after 60 bars | notional so that z 2 -> 4 loses 0.5%% of equity | two legs, equal notional | D1 | D-046 D-051 | 10,000 USD | cm-mt5-0.1" % (g, n))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--runs-root", default=None)
    ap.add_argument("--no-registry", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    smoke = a.out is not None
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name=C.EXPORT, runs_root=a.runs_root)
    run["study"] = "S3r-part2"
    run["source"] = "real"
    run["broken_bar_rule"] = "D-046"
    date = time.strftime("%Y-%m-%d", time.gmtime())
    units, specs, conv, left, track_of, d051 = P.build_units()
    ok, out_pairs = P.usable_pairs(units)
    usable, lefts = [], list(out_pairs)
    for g, a_, b_ in ok:
        nd = len(P.common_days(units[a_], units[b_])[2])
        if nd < 200:
            lefts.append({"group": g, "pair": "%s-%s" % (a_, b_), "reason": "%d common days after D-046/D-051 (fewer than 200): no usable history" % nd})
        else:
            usable.append((g, a_, b_))
    rows, perpair, peryear, perinst, pevents, notrun = [], [], [], [], [], []
    for g in P.GROUPS:
        pairs = [p for p in usable if g == "all" or p[0] == g]
        for n in P.NS:
            did = "S3R-n%d-%s" % (n, g)
            if not pairs:
                notrun.append({"id": did, "reason": "no pair of the group has a common D1 discovery history (see pairs_left_out)"})
                continue
            Un = ACC.definition_universe(units, specs, conv, pairs, track_of, did)
            fig, res, bk, ev = ACC.run_definition(Un, pairs, n)
            rows.append({"id": did, "group": g, "n": n, "pairs": ",".join("%s-%s" % (x[1], x[2]) for x in pairs), "track": Un.track, "boundary_rule": Un.boundary_rule, **fig})
            pp = ACC.per_pair(res, bk, Un)
            pp.insert(0, "id", did)
            perpair.append(pp)
            ev.insert(0, "id", did)
            pevents.append(ev)
            peryear += [{"id": did, "year": int(y), "return_pct": float(v)} for y, v in AC.per_year(res.equity, ACC.START).items()]
            pi = AC.per_instrument(res, Un.boundary)
            pi.insert(0, "id", did)
            perinst.append(pi)
            print(did, "A t=%.2f B t=%.2f weeks=%d tickets=%d declined=%.2f" % (fig["A_t"], fig["B_t"], fig["A_weeks"], fig["tickets"], fig["declined_share"]), flush=True)
    wide = pd.DataFrame(rows)
    t_first = min(int(units[s].t[0]) for s in units)
    t_last = max(int(units[s].t[-1]) for s in units)
    date_range = "%s .. %s (discovery periods of the tracks)" % (dl.epoch_text(t_first, True), dl.epoch_text(t_last, True))
    footer = runlog.figure_footer(run.run_id, dh, date_range)
    outputs = []

    def table(df, name):
        p = tabs / ("part2_%s_%s" % (run.run_id, name))
        R3.write_table(df, p, footer)
        outputs.append(str(p))
    n_ = len(wide)
    ea, es_ = stats.chance(n_) if n_ else (0.0, 0.0)
    counts = pd.DataFrame([{"tested": n_, "not_run": len(notrun), "passed_A": int(wide["passed_A"].sum()), "survivors": int(wide["survivor"].sum()),
                            "expected_passed_A_by_chance": ea, "expected_survivors_by_chance": es_}])
    table(wide, "definitions.csv")
    table(counts, "counts.csv")
    table(pd.concat(perpair, ignore_index=True), "per_pair.csv")
    table(pd.concat(pevents, ignore_index=True), "pair_events.csv.gz")
    table(pd.DataFrame(peryear), "per_year.csv.gz")
    table(pd.concat(perinst, ignore_index=True), "per_instrument.csv.gz")
    table(pd.DataFrame(lefts + notrun), "left_out_and_not_run.csv")
    table(pd.DataFrame(d051), "d051_moves.csv")
    reg = []
    f = lambda x: "%.6g" % x if np.isfinite(x) else ""          # noqa: E731
    for r in rows:
        reg.append({"variant_id": r["id"], "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                    "rules_hash": hashlib.sha256(rules(r["group"], r["n"]).encode()).hexdigest(), "instrument_group": "pairs:" + r["group"], "timeframe": "D1",
                    "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": int(r["tickets"]), "win_rate": "",
                    "profit_factor": "", "reward_risk": "", "max_dd_pct": f(r["max_dd"]), "ann_return_pct": f(r["ret_per_year"]), "profitable_months_pct": "",
                    "score": "", "passes_gates": str(bool(r["survivor"]))})
    reg = pd.DataFrame(reg, columns=R3.REG_COLS)
    reg_path = None
    if not a.no_registry and not smoke:
        reg_path = REG_PATH
        assert not reg_path.exists(), "registry_stage3r.csv.gz exists already"
        reg.to_csv(reg_path, index=False, lineterminator="\n", compression="gzip")
        outputs.append(str(reg_path))
    runlog.finish_run(run, outputs, "ok", notes={"wall_seconds": round(time.time() - t0, 1), "date_range": date_range, "n_definitions": n_, "not_run": len(notrun),
                                                  "n_partA_passers": int(counts["passed_A"].iloc[0]), "n_survivors": int(counts["survivors"].iloc[0]), "registry": str(reg_path) if reg_path else None})
    if reg_path:
        cols = {"variant_id": "PAIRS-S3R:%s" % run.run_id, "run_id": run.run_id, "date": date, "phase": "3", "family": FAMILY,
                "rules_hash": hashlib.sha256("".join(sorted(reg["rules_hash"].unique())).encode()).hexdigest(), "instrument_group": "all", "timeframe": "D1",
                "direction": "both", "period": "discovery", "data_hash": dh[:16], "cost_model": "cm-mt5-0.1", "n_trades": str(n_)}
        header = pd.read_csv(SUMMARY, nrows=0).columns.tolist()
        with open(SUMMARY, "ab") as fh:
            fh.write((",".join(cols.get(k, "") for k in header) + "\n").encode("utf-8"))
    print("RESULT %s definitions=%d not_run=%d partA_passers=%d survivors=%d" % (run.run_id, n_, len(notrun), counts["passed_A"].iloc[0], counts["survivors"].iloc[0]))
    return run.run_id


if __name__ == "__main__":
    main()
