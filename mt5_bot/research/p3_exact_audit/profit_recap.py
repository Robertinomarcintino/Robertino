# -*- coding: utf-8 -*-
"""Lead's recap for the owner's question "how many were profitable" (2026-12-09): per finished list of the exact-indicator track, from the stored unit-zone rows only (no candle read,
nothing counted toward N). A setup is profitable in a zone when it has the minimum number of trades of that zone (30 daily, 60 otherwise) and its mean R after costs is above 0.
Columns: units; with enough trades in all three zones; profitable in at least one zone; profitable in all three zones; profitable in all three and a strength score (weekly t) of 2 or more
in at least one zone; classified (all three zones passed). Usage: python -m research.p3_exact_audit.profit_recap"""
import sys
import time
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402

SCRIPT = "research/p3_exact_audit/profit_recap.py"
RUNS = [("EX01", "P3-0201", "each indicator alone, daily, long history"), ("EX02", "P3-0208", "alone, 4-hour, long"), ("EX03", "P3-0214", "alone, 1-hour, long"),
        ("EX04", "P3-0212", "alone, 4-hour, recent"), ("EX05", "P3-0213", "alone, 1-hour, recent"), ("EX09", "P3-0232", "alone, 15-minute, recent"),
        ("EX06", "P3-0219", "alone, daily, buys only"), ("EX07", "P3-0220", "alone, daily, sells only"), ("PX01", "P3-0229", "pairs, daily"), ("PX02", "P3-0237", "pairs, 4-hour"),
        ("PX03", "P3-0240", "pairs, 1-hour"), ("PB01", "P3-0245", "alone, daily, pullback entry (lead's values)"), ("XS01", "P3-0249", "alone, daily, structure exit")]


def recap(run_dir):
    z = pd.read_csv(Path(run_dir) / "tables" / "unit_zone_rows.csv", comment="#", usecols=["unit_id", "zone", "mean_r", "t_weekly", "ok_min_trades", "zone_ok"], dtype={"zone": str})
    z = z[z["zone"].isin(["1", "2", "3"])]
    for c in ("ok_min_trades", "zone_ok"):
        z[c] = z[c].astype(str).str.lower().eq("true")
    z["prof"] = z["ok_min_trades"] & (z["mean_r"].astype(float) > 0)
    z["strong"] = z["prof"] & (z["t_weekly"].astype(float) >= 2)
    g = z.groupby("unit_id").agg(enough=("ok_min_trades", "sum"), prof=("prof", "sum"), strong=("strong", "sum"), passed=("zone_ok", "sum"))
    return {"units": len(g), "enough_trades_all_three": int((g["enough"] == 3).sum()), "profitable_at_least_one_zone": int((g["prof"] >= 1).sum()),
            "profitable_all_three_zones": int((g["prof"] == 3).sum()), "profitable_all_three_and_t2_in_one_zone_or_more": int(((g["prof"] == 3) & (g["strong"] >= 1)).sum()),
            "classified_all_three_passed": int((g["passed"] == 3).sum())}


def main():
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    out = HERE / "tables" / ("profit_recap_%s.csv" % run.run_id)
    try:
        rows = []
        for lst, rid, what in RUNS:
            rows.append({"list": lst, "run": rid, "what": what} | recap(HERE.parents[1] / "runs" / rid))
        df = pd.DataFrame(rows)
        tot = {"list": "total", "run": "", "what": ""} | {c: int(df[c].sum()) for c in df.columns if c not in ("list", "run", "what")}
        df = pd.concat([df, pd.DataFrame([tot])], ignore_index=True)
        footer = runlog.figure_footer(run.run_id, dh, "stored unit-zone rows of the 13 finished lists only; no candle read")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            df.to_csv(fh, index=False)
        runlog.finish_run(run, [str(out)], "ok", notes={"counted": False, "candles_read": False, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(df.to_string(index=False))
    except BaseException:
        runlog.finish_run(run, [], "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
