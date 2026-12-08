# -*- coding: utf-8 -*-
"""Extra audit of a one-sided list (frozen texts EX06 / EX07, section 5): the stored trades of the one-sided run are compared,
unit for unit, with the stored trades of the SAME side of the matching unit of the list of both sides (EX01, run P3-0201),
in all three zones. Units are matched by their rules with the side field left out (the one-sided units have their own ids).
Not counted: no setup is tested, NO CANDLE IS READ; only two stored per-trade files and the two frozen lists.
Fields compared: signal time, entry time, exit time, side, fill, exit price, stop distance, R before and after commission, zone.
The exit reason is compared and reported apart (the label may differ where a trade of the other side would have closed it).
Usage: python -m research.p3_exact_audit.onesided_vs_both <one-sided run dir> <one-sided units.json> <sha> <both-sides run dir> <both-sides units.json> <sha>"""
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

SCRIPT = "research/p3_exact_audit/onesided_vs_both.py"
KEY = ["unit_key", "t_signal"]
NUM = ["t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "zone"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def body(u):
    d = json.loads(json.dumps(u))
    d["exit"]["sides"] = "x"
    for k in ("rules_hash", "setup_id", "unit_id"):
        d.pop(k)
    return json.dumps(d, sort_keys=True)


def main():
    one_dir, one_list, one_sha, both_dir, both_list, both_sha = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), Path(sys.argv[5]), sys.argv[6]
    t0 = time.time()
    if sha(one_list) != one_sha or sha(both_list) != both_sha:
        raise SystemExit("a unit list does not have the given sha256")
    L1 = json.loads(one_list.read_text(encoding="utf-8"))
    L2 = json.loads(both_list.read_text(encoding="utf-8"))
    side_name = L1.get("sides")
    if side_name not in ("long", "short"):
        raise SystemExit("the first list is not one-sided")
    side = 1 if side_name == "long" else -1
    key_of_body = {}
    for u in L2["units"]:
        key_of_body[body(u)] = u["unit_id"]
    match = {u["unit_id"]: key_of_body.get(body(u)) for u in L1["units"]}
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tabs = HERE / "tables"
    tag = "onesided_%s_of_%s_vs_%s" % (run.run_id, one_dir.name, both_dir.name)
    outputs = []
    notes = {"one_sided_run": one_dir.name, "both_sides_run": both_dir.name, "side": side_name, "counted": False, "candles_read": False,
             "one_sided_trades_sha256": sha(one_dir / "tables" / "trades_all_units.csv.gz"), "both_sides_trades_sha256": sha(both_dir / "tables" / "trades_all_units.csv.gz")}
    try:
        a = pd.read_csv(one_dir / "tables" / "trades_all_units.csv.gz", comment="#")
        b = pd.read_csv(both_dir / "tables" / "trades_all_units.csv.gz", comment="#")
        a = a[a["zone"].isin([1, 2, 3])].copy()
        b = b[b["zone"].isin([1, 2, 3])].copy()
        a["unit_key"] = a["unit_id"].map(match)
        units_unmatched = sorted(k for k, v in match.items() if v is None)
        b = b[b["side"] == side].copy()
        b = b[b["unit_id"].isin(set(v for v in match.values() if v))].copy()
        b["unit_key"] = b["unit_id"]
        m = a.merge(b, on=KEY, how="outer", suffixes=("_one", "_both"), indicator=True)
        only_one = m[m["_merge"] == "left_only"]
        only_both = m[m["_merge"] == "right_only"]
        both_ = m[m["_merge"] == "both"].copy()
        diff_cols = {}
        any_diff = np.zeros(len(both_), dtype=bool)
        for c in NUM:
            x, y = both_[c + "_one"].astype(float).to_numpy(), both_[c + "_both"].astype(float).to_numpy()
            dd = ~np.isclose(x, y, rtol=1e-9, atol=1e-9, equal_nan=True)
            diff_cols[c] = int(dd.sum())
            any_diff |= dd
        reason_diff = both_["exit_reason_one"].astype(str) != both_["exit_reason_both"].astype(str)
        rows = [{"item": "units in the one-sided list", "value": len(L1["units"])}, {"item": "units without a matching unit in the list of both sides", "value": len(units_unmatched)},
                {"item": "trades of the one-sided run, zones 1 to 3", "value": len(a)}, {"item": "trades of the side '%s' in the run of both sides (matched units)" % side_name, "value": len(b)},
                {"item": "trades found in both", "value": len(both_)}, {"item": "trades only in the one-sided run", "value": len(only_one)},
                {"item": "trades only in the run of both sides", "value": len(only_both)},
                {"item": "trades found in both and equal in every compared field", "value": int((~any_diff).sum())}]
        rows += [{"item": "field differs: %s" % c, "value": v} for c, v in diff_cols.items()]
        rows.append({"item": "exit reason label differs (reported apart)", "value": int(reason_diff.sum())})
        res = pd.DataFrame(rows)
        res.to_csv(tabs / (tag + "_summary.csv"), index=False)
        outputs.append(str(tabs / (tag + "_summary.csv")))
        if len(only_one) or len(only_both) or any_diff.any() or reason_diff.any():
            ex = pd.concat([only_one.assign(kind="only one-sided"), only_both.assign(kind="only both sides"), both_[any_diff].assign(kind="field differs"),
                            both_[reason_diff.to_numpy() & ~any_diff].assign(kind="label differs")]).head(5000)
            ex.to_csv(tabs / (tag + "_differences.csv.gz"), index=False)
            outputs.append(str(tabs / (tag + "_differences.csv.gz")))
            if reason_diff.any():
                lab = both_[reason_diff.to_numpy()].groupby(["exit_reason_one", "exit_reason_both"]).size().rename("trades").reset_index()
                lab.to_csv(tabs / (tag + "_label_pairs.csv"), index=False)
                outputs.append(str(tabs / (tag + "_label_pairs.csv")))
        by_zone = pd.DataFrame({"zone": [1, 2, 3], "one_sided": [int((a["zone"] == z).sum()) for z in (1, 2, 3)], "both_sides_same_side": [int((b["zone"] == z).sum()) for z in (1, 2, 3)]})
        by_zone.to_csv(tabs / (tag + "_by_zone.csv"), index=False)
        outputs.append(str(tabs / (tag + "_by_zone.csv")))
        footer = runlog.figure_footer(run.run_id, dh, "stored trades of %s and %s, zones 1 to 3; no candle read" % (one_dir.name, both_dir.name))
        txt = [res.to_string(index=False), "", by_zone.to_string(index=False), "", footer]
        (tabs / (tag + "_summary.txt")).write_text("\n".join(txt) + "\n", encoding="utf-8")
        outputs.append(str(tabs / (tag + "_summary.txt")))
        notes["wall_seconds"] = round(time.time() - t0, 1)
        runlog.finish_run(run, outputs, "ok", notes=notes)
        print(run.run_id)
        print("\n".join(txt))
    except Exception:
        runlog.finish_run(run, outputs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
