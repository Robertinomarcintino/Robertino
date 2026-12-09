# -*- coding: utf-8 -*-
"""Lead's answer table for the owner's question "what was the highest scores" (2026-12-09), from the stored unit-zone rows and the frozen lists of the 13 finished lists of the
exact-indicator track (no candle read, nothing counted). Score = weekly t of the zone (the strength score of the pass rule).
Writes: the 15 setups with the highest LOWEST score of the three zones among setups profitable in all three zones (the closest to passing); the highest score reached in each zone
and how many setups reached 2 or more in 0 / 1 / 2 / 3 zones while profitable in all three. A description, not a selection: none of these is a candidate.
Usage: python -m research.p3_exact_audit.best_scores"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402

SCRIPT = "research/p3_exact_audit/best_scores.py"
RUNS = ["P3-0201", "P3-0208", "P3-0214", "P3-0212", "P3-0213", "P3-0232", "P3-0219", "P3-0220", "P3-0229", "P3-0237", "P3-0240", "P3-0245", "P3-0249"]
LIST = {"P3-0201": "EX01", "P3-0208": "EX02", "P3-0214": "EX03", "P3-0212": "EX04", "P3-0213": "EX05", "P3-0232": "EX09", "P3-0219": "EX06", "P3-0220": "EX07",
        "P3-0229": "PX01", "P3-0237": "PX02", "P3-0240": "PX03", "P3-0245": "PB01", "P3-0249": "XS01"}


def describe_unit(u):
    parts = ["%s %s" % (c["indicator"], c["role"]) for c in u["components"] if c["role"] != "own_stop"]
    ex = u["exit"]
    fr = u.get("frame") or ("OWN" if ex["stop"]["mode"] != "atr" or ex["target"]["mode"] != "none" else "STD")
    side = ex.get("sides", "both")
    return " + ".join(parts) + " | exit " + fr + ("" if side == "both" else " | " + side + " only")


def main():
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    outs = []
    try:
        wide_all, zmax = [], []
        for rid in RUNS:
            rj = json.loads((ROOT / "runs" / rid / "run.json").read_text(encoding="utf-8"))
            lp = rj["unit_list"] if isinstance(rj["unit_list"], str) else rj["unit_list"]["path"]
            z = pd.read_csv(ROOT / "runs" / rid / "tables" / "unit_zone_rows.csv", comment="#", usecols=["unit_id", "zone", "n_trades", "mean_r", "t_weekly", "ok_min_trades"],
                            dtype={"zone": str})
            z = z[z["zone"].isin(["1", "2", "3"])].copy()
            z["ok_min_trades"] = z["ok_min_trades"].astype(str).str.lower().eq("true")
            z["mean_r"], z["t_weekly"] = z["mean_r"].astype(float), z["t_weekly"].astype(float)
            ok = z[z["ok_min_trades"]]
            for k in ("1", "2", "3"):
                q = ok[ok["zone"] == k]
                if len(q):
                    zmax.append({"list": LIST[rid], "run": rid, "zone": int(k), "highest_score": float(q["t_weekly"].max()), "units_with_enough_trades": int(len(q))})
            w = z.pivot_table(index="unit_id", columns="zone", values=["n_trades", "mean_r", "t_weekly"], aggfunc="first")
            okw = z.pivot_table(index="unit_id", columns="zone", values="ok_min_trades", aggfunc="first")
            sel = okw.reindex(columns=["1", "2", "3"]).fillna(False).astype(bool).all(axis=1)
            w = w[sel.reindex(w.index).fillna(False).values]
            prof = (w["mean_r"][["1", "2", "3"]] > 0).all(axis=1)
            w = w[prof.values]
            if not len(w):
                continue
            t = w["t_weekly"][["1", "2", "3"]]
            d = pd.DataFrame({"list": LIST[rid], "run": rid, "unit_id": w.index, "lowest_score": t.min(axis=1).values, "zones_score_2_or_more": (t >= 2).sum(axis=1).values})
            for k in ("1", "2", "3"):
                d["trades_z" + k] = w["n_trades"][k].values.astype(int)
                d["mean_r_z" + k] = w["mean_r"][k].values
                d["score_z" + k] = w["t_weekly"][k].values
            d["_list_path"] = lp
            wide_all.append(d)
        W = pd.concat(wide_all, ignore_index=True)
        top = W.sort_values("lowest_score", ascending=False).head(15).copy()
        units = {}
        for lp in top["_list_path"].unique():
            for u in json.loads(Path(lp).read_text(encoding="utf-8"))["units"]:
                if u["unit_id"] in set(top["unit_id"]):
                    units[(lp, u["unit_id"])] = u
        top["setup"] = [describe_unit(units[(lp, uid)]) for lp, uid in zip(top["_list_path"], top["unit_id"])]
        top = top.drop(columns="_list_path")
        counts = W["zones_score_2_or_more"].value_counts().sort_index().rename_axis("zones_with_score_2_or_more").reset_index(name="setups_profitable_in_all_three")
        Z = pd.DataFrame(zmax)
        zbest = Z.groupby("zone").agg(highest_score=("highest_score", "max")).reset_index()
        footer = runlog.figure_footer(run.run_id, dh, "stored unit-zone rows and frozen lists of the 13 finished lists only; no candle read")
        for name, df in (("top15_closest_to_passing", top), ("zones_with_score_2", counts), ("highest_score_by_list_and_zone", Z)):
            p = tabs / ("best_scores_%s_%s.csv" % (run.run_id, name))
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("# " + footer + "\n")
                df.to_csv(fh, index=False)
            outs.append(str(p))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": False, "wall_seconds": round(time.time() - t0, 1)})
        pd.set_option("display.width", 250)
        print(run.run_id)
        print(top.round(3).to_string(index=False))
        print(counts.to_string(index=False))
        print(zbest.round(2).to_string(index=False))
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
