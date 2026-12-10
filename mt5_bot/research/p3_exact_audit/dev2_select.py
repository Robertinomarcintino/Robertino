# -*- coding: utf-8 -*-
"""DEV-2 choice (library/exact/DEV2.md): the USDJPY 1-hour buy variants with a locked-profit stop, on the development window
2019-12-01 .. 2025-11-30, with the pass rule and choice of DEV-1 unchanged (research/p3_exact_audit/dev1_select.py).

  check      C0 (= DEV-1 V3, lock 0) must have exactly the trades of DEV-1 V3 in run P3-0276, normal AND stress, all bars (else stop)
  pass       >= 450 trades in the window, net mean R > 0, T1..T7 (sim/score.gates, "confirmation") at 0.5 % risk, T8 from the stress trades
  choice     among passing V1..V3 the highest weekly score, ties to the lower variant number; C0 is never chosen
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.common import runlog                          # noqa: E402
from research.p3_exact import data as DATA                   # noqa: E402
from research.p3_exact_audit import dev1_select as D1        # noqa: E402
from research.p3_exact_audit import recent1_select as R      # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402

SCRIPT = "research/p3_exact_audit/dev2_select.py"
FROZEN = ROOT / "library" / "exact" / "DEV2.md"
FROZEN_SHA = "64242f679cb7584920adb19bd2159eb333fb204ddfb98e6c6b0302a413c60dab"  # DEV2.md; checked at start
CONTROL_ID = "S0a93266e99a2|USDJPY|H1"
DEV1_RUN = "P3-0276"


def same_trades(a: pd.DataFrame, b: pd.DataFrame, uid: str) -> bool:
    x, y = a[a["unit_id"] == uid], b[b["unit_id"] == uid]
    if len(x) == 0 or len(x) != len(y):
        return False
    return (np.array_equal(x["t_entry"].to_numpy(np.int64), y["t_entry"].to_numpy(np.int64)) and np.array_equal(x["t_exit"].to_numpy(np.int64), y["t_exit"].to_numpy(np.int64))
            and np.allclose(x["net"].to_numpy(float), y["net"].to_numpy(float), rtol=0, atol=1e-9))


def choose(rows: pd.DataFrame) -> pd.DataFrame:
    """As DEV-1, but the control (variant 0) is never chosen."""
    r = rows.copy()
    r.loc[r["variant"] == 0, "passes_choosable"] = False
    r.loc[r["variant"] != 0, "passes_choosable"] = r.loc[r["variant"] != 0, "passes"]
    c = D1.choose(r.assign(passes=r["passes_choosable"].astype(bool)))
    r["chosen"] = c["chosen"]
    return r.drop(columns="passes_choosable")


def run(dev_run: str, tab: Path, footer: str, dev1: tuple = None) -> dict:
    tdir = ROOT / "runs" / dev_run / "tables"
    base, stress = D1.read_trades(tdir / "trades_all_units.csv.gz"), D1.read_trades(tdir / "trades_stress_all_units.csv.gz")
    if dev1 is None:
        d1 = ROOT / "runs" / DEV1_RUN / "tables"
        dev1 = (D1.read_trades(d1 / "trades_all_units.csv.gz"), D1.read_trades(d1 / "trades_stress_all_units.csv.gz"))
    if not (same_trades(base, dev1[0], CONTROL_ID) and same_trades(stress, dev1[1], CONTROL_ID)):
        raise SystemExit("STOP: C0's trades differ from DEV-1 V3 (%s): the engine change altered an old unit" % DEV1_RUN)
    names = D1._variant_names(json.loads((ROOT / "runs" / dev_run / "run.json").read_text(encoding="utf-8")))
    rows = []
    for uid, nm in names.items():
        r = D1.evaluate(base, stress, uid)
        r["variant"] = int(nm.split()[0][1:])
        r["name"] = nm
        r.update(D1.old_totals(base, uid))
        r["failed"] = D1.failed(r)
        rows.append(r)
    fr = choose(pd.DataFrame(rows).sort_values("variant").reset_index(drop=True))
    R._write(fr, tab / "dev2_variants.csv", footer)
    R._write(D1.years(base, names), tab / "dev2_years.csv", footer)
    ch = fr[fr["chosen"]]
    return {"control_same_as_dev1_v3": True,
            "variants": fr[["variant", "name", "dev_trades", "dev_mean_r", "dev_weekly_t", "passes", "failed"]].to_dict("records"),
            "chosen": ch.iloc[0]["unit_id"] if len(ch) else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="the DEV-2 run (run_level with --stress-trades)")
    a = ap.parse_args()
    if not FROZEN_SHA or W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text missing or changed: %s" % FROZEN)
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("dev2_%s" % run_.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "DEV-2 USDJPY 1-hour buys, locked-profit stop, run %s; development 2019-12-01..2025-11-30; net R with financing" % a.run)
    try:
        res = run(a.run, tab, footer)
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes={"seconds": round(time.time() - t0, 1), "chosen": res["chosen"]})
        print(json.dumps(res, indent=1, default=str))
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
