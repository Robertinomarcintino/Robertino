# -*- coding: utf-8 -*-
"""DEV-2N verdict (library/exact/DEV2N.md): PLAN 6 P4 for DEV-2 V2 on the development window 2019-12-01 .. 2025-11-30.

  check   C0 (= DEV-2 V2) must have exactly the trades of V2 in run P3-0278, normal AND stress, all bars (else stop)
  P4      sim/proof.parameter_neighbours over the 16 neighbours: each net profitable (account total net profit > 0) with
          profit factor >= 1.15, on the closed-trade daily equity of the development window at 0.5 % risk, net R with financing
  beside  (not a gate) every neighbour's T1..T8 and numbers on the PLAN validation window 2022-12-01 .. 2025-11-30 and on 1999-2018;
          P5 of PLAN 6 for V2 on the development window, labelled in-sample (V2 was chosen there): circular block bootstrap of the
          weekday daily returns, 10-day blocks, 10,000 resamples, seed 20261210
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
from research.p3_exact_audit import dev2_select as D2        # noqa: E402
from research.p3_exact_audit import recent1_select as R      # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402
from sim import proof as PR                                  # noqa: E402

SCRIPT = "research/p3_exact_audit/dev2n_select.py"
FROZEN = ROOT / "library" / "exact" / "DEV2N.md"
FROZEN_SHA = "f1e033995d1e3ba7a466b9430b4d5fa08fc443b04e00eb887021b93996592786"  # DEV2N.md; checked at start
V2_ID = "S8034a3e66d49|USDJPY|H1"
DEV2_RUN = "P3-0278"
VALID = (R._ts("2022-12-01"), R._ts("2025-12-01"))
P5_SEED = 20261210


def equity(te, tx, net, win: tuple) -> pd.Series:
    """The closed-trade daily equity of recent1_select.account_metrics (same lines), returned instead of the metrics."""
    o = np.argsort(te, kind="mergesort")
    te, tx, net = te[o], tx[o], net[o]
    _, pnl = R.ST.sequential_account(net, None, None)
    d0, d1 = win[0] // 86400, win[1] // 86400 - 1
    days = np.arange(d0, d1 + 1)
    add = np.zeros(len(days) + 1)
    pos = np.clip(tx // 86400 - d0, 0, len(days) - 1)
    np.add.at(add, pos, pnl)
    return pd.Series(float(R.ST.START_EQUITY) + np.cumsum(add[:-1]), index=pd.to_datetime(days * 86400, unit="s").normalize(), name="equity")


def p5_in_sample(base: pd.DataFrame, uid: str) -> dict:
    te, tx, net = D1.window(base, uid, D1.DEV)
    eq = PR.weekday_equity(equity(te, tx, net, D1.DEV))
    r = PR.daily_returns(eq)
    out = PR.block_bootstrap_p(r, seed=P5_SEED)
    return {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in out.items()} | {"days": int(len(r)), "label": "in-sample (V2 was chosen on this window)"}


def neighbour_row(base, stress, uid: str, nb: dict) -> dict:
    r = D1.evaluate(base, stress, uid)
    r.update({"param": nb["param"], "direction": nb["direction"], "value": nb["value"]})
    r["p4_net_profitable"] = bool(r.get("acct_total_net_profit", np.nan) > 0)
    r["p4_pf_ok"] = bool(r.get("acct_profit_factor", np.nan) >= PR.P4_MIN_PF)
    te, tx, net = D1.window(base, uid, VALID)
    if len(te):
        am = R.account_metrics(te, tx, net, VALID)
        r.update({"valid_trades": int(len(te)), "valid_mean_r": float(net.mean()), "valid_profit_factor": am["profit_factor"], "valid_total_net_profit": am["total_net_profit"]})
    r.update(D1.old_totals(base, uid))
    r["failed_T"] = D1.failed(r)
    return r


def run(n_run: str, tab: Path, footer: str, dev2: tuple = None) -> dict:
    tdir = ROOT / "runs" / n_run / "tables"
    base, stress = D1.read_trades(tdir / "trades_all_units.csv.gz"), D1.read_trades(tdir / "trades_stress_all_units.csv.gz")
    if dev2 is None:
        d = ROOT / "runs" / DEV2_RUN / "tables"
        dev2 = (D1.read_trades(d / "trades_all_units.csv.gz"), D1.read_trades(d / "trades_stress_all_units.csv.gz"))
    if not (D2.same_trades(base, dev2[0], V2_ID) and D2.same_trades(stress, dev2[1], V2_ID)):
        raise SystemExit("STOP: C0's trades differ from DEV-2 V2 (%s)" % DEV2_RUN)
    lst = _list(json.loads((ROOT / "runs" / n_run / "run.json").read_text(encoding="utf-8")))
    rows = [neighbour_row(base, stress, uid, nb) for uid, nb in lst["neighbours"].items()]
    fr = pd.DataFrame(rows)
    fr.insert(0, "name", fr["unit_id"].map(lst["variant_names"]))
    p4 = PR.parameter_neighbours([{"label": n, "profit_factor": float(pf), "total_net_profit": float(tn)} for n, pf, tn in zip(fr["name"], fr["acct_profit_factor"], fr["acct_total_net_profit"])],
                                 expected=16)
    R._write(fr, tab / "dev2n_neighbours.csv", footer)
    p5 = p5_in_sample(base, V2_ID)
    return {"control_same_as_v2": True, "p4_passed": p4["passed"], "p4_n": p4["n_neighbours"], "p4_failed": [r["label"] for r in p4["neighbours"] if not r["passed"]],
            "neighbours": fr[["name", "dev_trades", "dev_mean_r", "acct_profit_factor", "acct_total_net_profit", "dev_weekly_t", "passes", "failed_T", "valid_mean_r", "valid_profit_factor", "old_mean_r"]].to_dict("records"),
            "p5_v2_in_sample": p5}


def _list(run_json: dict) -> dict:
    args = run_json["arguments"]
    return json.loads(Path(args[args.index("--units") + 1]).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="the DEV-2N run (run_level with --stress-trades)")
    a = ap.parse_args()
    if not FROZEN_SHA or W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text missing or changed: %s" % FROZEN)
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("dev2n_%s" % run_.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "DEV-2N neighbours of DEV-2 V2, run %s; development 2019-12-01..2025-11-30; net R with financing" % a.run)
    try:
        res = run(a.run, tab, footer)
        (tab / "result.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes={"seconds": round(time.time() - t0, 1), "p4_passed": res["p4_passed"], "p5_p": res["p5_v2_in_sample"].get("p_value")})
        print(json.dumps(res, indent=1, default=str))
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
