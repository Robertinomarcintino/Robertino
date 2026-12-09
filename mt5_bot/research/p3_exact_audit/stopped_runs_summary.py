# -*- coding: utf-8 -*-
"""Lead's summary of runs of the exact-indicator track that were STOPPED before their end (owner O-235, 2026-12-09: "cancel all test if they dont have any value"), from the part files of the
chart groups that had finished (a group is finished when its .done.json exists). Every unit of a finished group was simulated on all three zones, so it counts toward N and its result is
reported here in full; the units of unfinished groups were not simulated. No candle read, no part file changed.
Usage: python -m research.p3_exact_audit.stopped_runs_summary <run id> [<run id> ...]"""
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402

SCRIPT = "research/p3_exact_audit/stopped_runs_summary.py"


def summarize(rid):
    parts = ROOT / "runs" / rid / "parts"
    done = sorted(p.name[: -len(".done.json")] for p in parts.glob("*.done.json"))
    z = pd.concat([pd.read_csv(parts / (g + ".zone_rows.csv.gz"), usecols=["unit_id", "zone", "mean_r", "t_weekly", "ok_min_trades", "zone_ok", "unit_classified"], dtype={"zone": str})
                   for g in done], ignore_index=True)
    lk = pd.concat([pd.read_csv(parts / (g + ".luck.csv.gz"), comment="#") for g in done], ignore_index=True)
    z = z[z["zone"].isin(["1", "2", "3"])].copy()
    for c in ("ok_min_trades", "zone_ok", "unit_classified"):
        z[c] = z[c].astype(str).str.lower().eq("true")
    z["prof"] = z["ok_min_trades"] & (z["mean_r"].astype(float) > 0)
    g = z.groupby("unit_id").agg(enough=("ok_min_trades", "sum"), prof=("prof", "sum"), passed=("zone_ok", "sum"), cls=("unit_classified", "max"))
    return {"run": rid, "groups_finished": len(done), "units_simulated": len(g), "units_classified": int(g["cls"].sum()), "units_all_three_zones_passed": int((g["passed"] == 3).sum()),
            "units_passing_two_zones": int((g["passed"] == 2).sum()), "units_enough_trades_all_three": int((g["enough"] == 3).sum()),
            "units_profitable_all_three": int((g["prof"] == 3).sum()), "expected_by_luck_counted": float(lk["p_count_product"].astype(float).sum()),
            "luck_rows": len(lk)}


def main():
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    out = HERE / "tables" / ("stopped_runs_%s.csv" % run.run_id)
    try:
        df = pd.DataFrame([summarize(r) for r in sys.argv[1:]])
        footer = runlog.figure_footer(run.run_id, dh, "part files of the finished chart groups of stopped runs only; no candle read")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            df.to_csv(fh, index=False)
        runlog.finish_run(run, [str(out)], "ok", notes={"counted": False, "candles_read": False, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(df.T.to_string())
    except BaseException:
        runlog.finish_run(run, [], "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
