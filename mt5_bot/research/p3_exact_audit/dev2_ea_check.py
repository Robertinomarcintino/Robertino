# -*- coding: utf-8 -*-
"""DEV-2 V2 Expert Advisor check, step 1 (D-186): the Python reference of the EA's decisions (ea/dev2_v1/ea_ref.py, written
independently of the engine) against the engine's V2 trades of run P3-0278, on zone-1 candles only (1999 .. 2018; the
discovery preparation, no gate marker needed).

  same bars       USDJPY H1 of the discovery preparation; spreads, the entry-hour test and the commission of the same chart
  compared        every engine V2 trade whose exit lies inside the zone-1 bars, one to one with the reference's trades:
                  signal bar, fill, stop distance, exit bar, exit price, reason, R after commission
  also            the EA's fixed entry-hour block (00:00 Mon..Fri, 23:00 Fri, by the close time) against the engine's table test on every zone-1 bar
Step 2 (the owner's Mac): the compiled EA in the Strategy Tester against the same engine trades.
"""
import argparse
import hashlib
import importlib.util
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
from research.p3_exact_audit import recent1_select as R      # noqa: E402

SCRIPT = "research/p3_exact_audit/dev2_ea_check.py"
EA_REF = ROOT / "ea" / "dev2_v1" / "ea_ref.py"
V2_ID = "S8034a3e66d49|USDJPY|H1"
DEV2_RUN = "P3-0278"
REASONS = {"gap_stop": "gap", "stop": "stop", "trailing_stop": "moved_stop", "opposite_signal_at_close": "cross_under"}


def load_ref():
    spec = importlib.util.spec_from_file_location("ea_ref", EA_REF)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def engine_trades(last_t: int) -> pd.DataFrame:
    p = ROOT / "runs" / DEV2_RUN / "tables" / "trades_all_units.csv.gz"
    df = pd.read_csv(p, skiprows=R._footer_lines(p))
    df = df[(df["unit_id"] == V2_ID) & (df["t_exit"] <= last_t)].sort_values("t_signal").reset_index(drop=True)
    return df


def compare(chart, ref, eng: pd.DataFrame) -> tuple:
    t = np.asarray(chart.t, np.int64)
    sp_c, ok_c, _ = chart.close_costs(False)
    trades = ref.simulate(t, chart.o, chart.h, chart.l, chart.c, sp_c, chart.sp, float(chart.comm))
    rt = pd.DataFrame(trades)
    rt["t_signal"] = t[rt["i_signal"].to_numpy(int)]
    rt["t_exit_bar"] = t[rt["i_exit"].to_numpy(int)]
    m = eng.merge(rt, on="t_signal", how="outer", suffixes=("_eng", "_ref"), indicator=True)
    both = m[m["_merge"] == "both"].copy()
    both["d_fill"] = (both["fill_eng"] - both["fill_ref"]).abs()
    both["d_dist"] = (both["stop_distance"] - both["dist"]).abs()
    both["d_exit"] = (both["exit_price_eng"] - both["exit_price_ref"]).abs()
    both["d_r"] = (both["r_after_commission"] - both["r"]).abs()
    both["same_reason"] = both["exit_reason"].map(REASONS) == both["reason"]
    blocked = np.array([bool(ref.entry_blocked(int(x) + 3600)) for x in t])
    hour_rule = {"bars": int(len(t)), "ea_blocked": int(blocked.sum()), "table_blocked": int((~np.asarray(ok_c, bool)).sum()),
                 "disagree": int((blocked == np.asarray(ok_c, bool)).sum())}
    tol = 1e-9
    res = {"engine_trades": int(len(eng)), "ref_trades_total": int(len(rt)), "matched": int(len(both)),
           "engine_only": int((m["_merge"] == "left_only").sum()), "ref_only": int((m["_merge"] == "right_only").sum()),
           "fill_diff_max": float(both["d_fill"].max()), "dist_diff_max": float(both["d_dist"].max()), "exit_diff_max": float(both["d_exit"].max()),
           "r_diff_max": float(both["d_r"].max()), "reason_mismatch": int((~both["same_reason"]).sum()),
           "trades_beyond_tolerance": int(((both["d_fill"] > tol) | (both["d_dist"] > tol) | (both["d_exit"] > tol) | (both["d_r"] > 1e-7) | ~both["same_reason"]).sum()),
           "hour_rule": hour_rule}
    return res, m


def main():
    ap = argparse.ArgumentParser()
    ap.parse_args()
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("dev2_ea_%s" % run_.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "DEV-2 V2 EA reference vs engine run %s; USDJPY H1 zone 1 (discovery bars)" % DEV2_RUN)
    try:
        chart = DATA.prepare("USDJPY", "H1", "discovery")
        if int(chart.t[-1]) >= int(R._ts("2019-01-01")):
            raise SystemExit("discovery bars reach past 2018: stop")
        ref = load_ref()
        eng = engine_trades(int(chart.t[-1]))
        res, m = compare(chart, ref, eng)
        res["bars_first"] = str(pd.to_datetime(int(chart.t[0]), unit="s"))
        res["bars_last"] = str(pd.to_datetime(int(chart.t[-1]), unit="s"))
        res["ea_ref_sha256"] = hashlib.sha256(EA_REF.read_bytes()).hexdigest()
        cols = [c for c in m.columns if c != "_merge"] + ["_merge"]
        R._write(m[cols].astype({"_merge": str}), tab / "dev2_ea_vs_engine.csv", footer)
        (tab / "result.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes={"seconds": round(time.time() - t0, 1), **{k: v for k, v in res.items() if k != "hour_rule"}})
        print(json.dumps(res, indent=1, default=str))
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
