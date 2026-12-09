# -*- coding: utf-8 -*-
"""Setup-by-setup comparison of two finished runs of the exact-indicator track whose lists hold the SAME setups with one difference in the rules (for example the pullback entry of
PB01 against the entry at the close of EX01, owner O-228: "compare how it'll be improve aspects"). Nothing is counted toward N, no candle is read: only the stored unit-zone rows of both runs
and the two frozen lists. Units are matched by their rules with the named fields left out (unit and setup ids, rules hash, and the fields that differ).
Tables written (research/p3_exact_audit/tables/compare_<RUN>_<NEW>_vs_<OLD>_*.csv): per zone, the matched setups with trades in both runs: trades, mean R, weekly t, passed zones, and how many
setups have a higher mean R / weekly t in the new run.
With --old-std the old units are restricted to the standard frame of the earlier lists (stop 1.5 x ATR, no target, no structure exit; frame absent or F15_OPP), for a new list that holds other exit
frames of the same entries (leave out the fields "exit" and "frame"); when the new units carry a frame, every table is also given per frame (rows "all" and one per frame).
Usage: python -m research.p3_exact_audit.compare_entries [--old-std] <new run dir> <new units.json> <old run dir> <old units.json> <field to leave out> [<field> ...]"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from research.common import runlog            # noqa: E402
from research.p3_exact import data as DATA     # noqa: E402

SCRIPT = "research/p3_exact_audit/compare_entries.py"
IDS = ("rules_hash", "setup_id", "unit_id")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def body(u, drop):
    d = json.loads(json.dumps(u))
    for k in IDS + tuple(drop):
        d.pop(k, None)
    if "exit" in drop:                      # a trailing exit frame adds a component that draws its line (role own_stop): it belongs to the exit
        d["components"] = [c for c in d["components"] if c["role"] != "own_stop"]
    return json.dumps(d, sort_keys=True)


def is_std(u):
    ex = u["exit"]
    return (u.get("frame") in (None, "F15_OPP") and ex["stop"]["mode"] == "atr" and float(ex["stop"].get("mult", 1.5)) == 1.5 and ex["target"]["mode"] == "none"
            and "structure" not in ex)


def match(new_units, old_units, drop):
    """{new unit id: old unit id}; every new unit must match exactly one old unit."""
    old = {}
    for u in old_units:
        b = body(u, drop)
        if b in old:
            raise SystemExit("two old units with the same rules: %s, %s" % (old[b], u["unit_id"]))
        old[b] = u["unit_id"]
    out = {}
    for u in new_units:
        b = body(u, drop)
        if b not in old:
            raise SystemExit("new unit %s has no old unit with the same rules" % u["unit_id"])
        out[u["unit_id"]] = old[b]
    return out


def zone_rows(run_dir):
    z = pd.read_csv(Path(run_dir) / "tables" / "unit_zone_rows.csv", comment="#")
    z = z[z["zone"].astype(str).isin(["1", "2", "3"])].copy()
    z["zone"] = z["zone"].astype(int)
    for c in ("ok_min_trades", "ok_mean_r_positive", "zone_ok"):
        z[c] = z[c].astype(str).str.lower().eq("true")
    return z[["unit_id", "zone", "n_trades", "mean_r", "t_weekly", "ok_min_trades", "ok_mean_r_positive", "zone_ok"]]


def compute(new_dir, new_list, old_dir, old_list, drop, old_std=False):
    nu = json.loads(Path(new_list).read_text(encoding="utf-8"))["units"]
    ou = json.loads(Path(old_list).read_text(encoding="utf-8"))["units"]
    if old_std:
        ou = [u for u in ou if is_std(u)]
    m = match(nu, ou, drop)
    frame_of = {u["unit_id"]: u["frame"] for u in nu if "frame" in u}
    zn, zo = zone_rows(new_dir), zone_rows(old_dir)
    zn["old_id"] = zn["unit_id"].map(m)
    j = zn.merge(zo, left_on=["old_id", "zone"], right_on=["unit_id", "zone"], suffixes=("_new", "_old"))
    groups = [(None, j)]
    if frame_of:
        j["frame"] = j["unit_id_new"].map(frame_of)
        groups = [("all", j)] + [(f, j[j["frame"] == f]) for f in sorted(set(frame_of.values()))]
    rows = []
    for fr, jj in groups:
        for k in (1, 2, 3):
            d = jj[jj["zone"] == k]
            both = d[(d["n_trades_new"] > 0) & (d["n_trades_old"] > 0)]
            enough = d[d["ok_min_trades_new"] & d["ok_min_trades_old"]]
            dm = both["mean_r_new"].astype(float) - both["mean_r_old"].astype(float)
            de = enough["t_weekly_new"].astype(float) - enough["t_weekly_old"].astype(float)
            rows.append(({"frame": fr} if fr is not None else {}) | {"zone": k, "setups_matched": int(len(d)), "trades_new": int(d["n_trades_new"].sum()), "trades_old": int(d["n_trades_old"].sum()),
                         "setups_with_trades_in_both": int(len(both)),
                         "share_higher_mean_r_new": float((dm > 0).mean()) if len(both) else float("nan"),
                         "median_change_mean_r": float(dm.median()) if len(both) else float("nan"),
                         "setups_with_enough_trades_new": int(d["ok_min_trades_new"].sum()), "setups_with_enough_trades_old": int(d["ok_min_trades_old"].sum()),
                         "setups_with_enough_trades_in_both": int(len(enough)),
                         "share_higher_weekly_t_new_among_enough": float((de > 0).mean()) if len(enough) else float("nan"),
                         "median_change_weekly_t_among_enough": float(de.median()) if len(enough) else float("nan"),
                         "setups_mean_r_positive_new": int((d["ok_min_trades_new"] & d["ok_mean_r_positive_new"]).sum()),
                         "setups_mean_r_positive_old": int((d["ok_min_trades_old"] & d["ok_mean_r_positive_old"]).sum()),
                         "zone_passed_new": int(d["zone_ok_new"].sum()), "zone_passed_old": int(d["zone_ok_old"].sum())})
    per_zone = pd.DataFrame(rows)
    per_unit = j[(["frame"] if frame_of else []) + ["unit_id_new", "unit_id_old", "zone", "n_trades_new", "n_trades_old", "mean_r_new", "mean_r_old", "t_weekly_new", "t_weekly_old", "zone_ok_new", "zone_ok_old"]]
    return per_zone, per_unit, len(m)


def main():
    argv = sys.argv[1:]
    old_std = "--old-std" in argv
    argv = [a for a in argv if a != "--old-std"]
    new_dir, new_list, old_dir, old_list = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3])
    drop = argv[4:]
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tag = "compare_%s_%s_vs_%s" % (run.run_id, new_dir.name, old_dir.name)
    tabs = HERE / "tables"
    outputs = []
    try:
        per_zone, per_unit, n = compute(new_dir, new_list, old_dir, old_list, drop, old_std)
        per_zone.to_csv(tabs / (tag + "_by_zone.csv"), index=False)
        per_unit.to_csv(tabs / (tag + "_by_unit.csv.gz"), index=False)
        outputs += [str(tabs / (tag + "_by_zone.csv")), str(tabs / (tag + "_by_unit.csv.gz"))]
        footer = runlog.figure_footer(run.run_id, dh, "stored unit-zone rows of %s and %s only; no candle read" % (new_dir.name, old_dir.name))
        txt = "%s against %s%s, %d units matched by their rules without %s\n\n%s\n\n%s\n" % (new_dir.name, old_dir.name, " (standard frame only)" if old_std else "", n, ", ".join(drop), per_zone.T.to_string(), footer)
        (tabs / (tag + "_summary.txt")).write_text(txt, encoding="utf-8")
        outputs.append(str(tabs / (tag + "_summary.txt")))
        runlog.finish_run(run, outputs, "ok", notes={"counted": False, "candles_read": False, "new_run": new_dir.name, "old_run": old_dir.name, "fields_left_out": drop, "old_standard_frame_only": old_std,
                                                    "new_list_sha256": sha(new_list), "old_list_sha256": sha(old_list), "setups_matched": n, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(txt)
    except BaseException:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
