# -*- coding: utf-8 -*-
"""DEV-1 choice (library/exact/DEV1.md, D-183): the six USDJPY 1-hour buy variants on the development window
2019-12-01 .. 2025-11-30, one pass rule fixed before the run, the best passing variant by its weekly score.

  net R of a trade   r_after_commission - financing_r (missing financing as 0); a trade belongs to the window of its fill time
  pass               >= MIN_TRADES trades in the window, net mean R > 0, T1..T7 of sim/score.gates (period "confirmation") on the
                     closed-trade daily equity of the window at 0.5 % risk, and T8 = the STRESS trades of the window (same run,
                     --stress-trades) have net profit > 0 and profit factor >= 1.15
  choice             among passing variants the highest weekly score (t of the weekly net R sums), ties to the lower variant number
  description        per calendar year 1999..2025 and the totals 1999-2018, every variant (not a gate)
  check              V1 (the RECENT-1 unit) must have exactly the trades RECENT-1 had on 2019-12 .. 2025-11 (else stop)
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
from research.p3_exact_audit import recent1_select as R      # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402
from research.p3_search import mining as M                   # noqa: E402
from sim import score as SC                                  # noqa: E402

SCRIPT = "research/p3_exact_audit/dev1_select.py"
FROZEN = ROOT / "library" / "exact" / "DEV1.md"
FROZEN_SHA = "35cb4b9ef6657c8caac4fbc17e42d0d4a0fb85353bab87e2319397cb5d7dec32"  # DEV1.md; checked at start
DEV = (R._ts("2019-12-01"), R._ts("2025-12-01"))
OLD = (R._ts("1999-01-01"), R._ts("2019-01-01"))
MIN_TRADES = 450
BASE_ID = "Sfb0305349014|USDJPY|H1"
RECENT1_H1_RUN = "P3-0269"
COLS = ["unit_id", "t_entry", "t_exit", "r_after_commission", "financing_r"]


def read_trades(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, skiprows=R._footer_lines(path), usecols=COLS)
    fin = df["financing_r"].to_numpy(float)
    df["net"] = df["r_after_commission"].to_numpy(float) - np.where(np.isfinite(fin), fin, 0.0)
    return df.sort_values(["unit_id", "t_entry"], kind="mergesort").reset_index(drop=True)


def weekly_t(te, net) -> tuple:
    if len(te) == 0:
        return np.nan, 0
    uw, inv = np.unique(M.week_index(te), return_inverse=True)
    s = np.bincount(inv, weights=net)
    return float(W1.tstat(np.array([s.sum()]), np.array([(s * s).sum()]), np.array([float(len(uw))]))[0]), int(len(uw))


def window(df: pd.DataFrame, uid: str, w: tuple) -> tuple:
    m = (df["unit_id"] == uid) & (df["t_entry"] >= w[0]) & (df["t_entry"] < w[1])
    x = df[m]
    return x["t_entry"].to_numpy(np.int64), x["t_exit"].to_numpy(np.int64), x["net"].to_numpy(float)


def evaluate(base: pd.DataFrame, stress: pd.DataFrame, uid: str) -> dict:
    te, tx, net = window(base, uid, DEV)
    row = {"unit_id": uid, "dev_trades": int(len(te))}
    if not len(te):
        row.update({c: False for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8")})
        row["passes"] = False
        return row
    t, w = weekly_t(te, net)
    row.update({"dev_mean_r": float(net.mean()), "dev_sum_r": float(net.sum()), "dev_weeks": w, "dev_weekly_t": t})
    am = R.account_metrics(te, tx, net, DEV)
    row.update({"acct_" + k: v for k, v in am.items()})
    se, sx, sn = window(stress, uid, DEV)
    sm = R.account_metrics(se, sx, sn, DEV) if len(se) else None
    g = SC.gates(am, "confirmation", sm)["gates"]
    for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7"):
        row[c] = bool(g[c]["passed"])
    row["T8"] = bool(g["T8"]["passed"]) if sm is not None else False
    row["stress_trades"] = int(len(se))
    row["stress_profit_factor"] = sm["profit_factor"] if sm is not None else np.nan
    row["stress_total_net_profit"] = sm["total_net_profit"] if sm is not None else np.nan
    row["passes"] = bool(row["dev_trades"] >= MIN_TRADES and row["dev_mean_r"] > 0 and all(row[c] for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8")))
    return row


def failed(row: dict) -> str:
    f = []
    if row.get("dev_trades", 0) < MIN_TRADES:
        f.append("trades %d < %d" % (row.get("dev_trades", 0), MIN_TRADES))
    if not row.get("dev_mean_r", -1) > 0:
        f.append("mean R not above 0")
    return "; ".join(f + [c for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8") if not row.get(c, False)])


def choose(rows: pd.DataFrame) -> pd.DataFrame:
    """rows with columns variant (1..6), passes, dev_weekly_t. The chosen variant gets chosen=True (at most one)."""
    r = rows.copy()
    r["chosen"] = False
    p = r[r["passes"]].sort_values(["dev_weekly_t", "variant"], ascending=[False, True], kind="mergesort")
    if len(p):
        r.loc[p.index[0], "chosen"] = True
    return r


def years(df: pd.DataFrame, names: dict) -> pd.DataFrame:
    y = pd.to_datetime(df["t_entry"], unit="s").dt.year
    g = df.assign(year=y).groupby(["unit_id", "year"])["net"].agg(["count", "mean", "sum"]).reset_index()
    g["variant"] = g["unit_id"].map(names)
    return g


def old_totals(df: pd.DataFrame, uid: str) -> dict:
    te, tx, net = window(df, uid, OLD)
    t, w = weekly_t(te, net)
    return {"old_trades": int(len(te)), "old_mean_r": float(net.mean()) if len(net) else np.nan, "old_weekly_t": t}


def same_as_recent1(base: pd.DataFrame, rec: dict) -> bool:
    te, tx, net = window(base, BASE_ID, DEV)
    k = np.flatnonzero(rec["names"] == BASE_ID)
    if len(k) == 0:
        return False
    m = (np.asarray(rec["u"]) == int(k[0]))
    a_te, a_tx, a_net = np.asarray(rec["te"])[m], np.asarray(rec["tx"])[m], np.asarray(rec["net"])[m]
    keep = (a_te >= DEV[0]) & (a_te < DEV[1])
    o = np.argsort(a_te[keep], kind="mergesort")
    a_te, a_tx, a_net = a_te[keep][o], a_tx[keep][o], a_net[keep][o]
    return len(a_te) == len(te) and np.array_equal(a_te, te) and np.array_equal(a_tx, tx) and np.allclose(a_net, net, rtol=0, atol=1e-9)


def run(dev_run: str, tab: Path, footer: str, rec: dict = None) -> dict:
    tdir = ROOT / "runs" / dev_run / "tables"
    base, stress = read_trades(tdir / "trades_all_units.csv.gz"), read_trades(tdir / "trades_stress_all_units.csv.gz")
    lst = json.loads((ROOT / "runs" / dev_run / "run.json").read_text(encoding="utf-8"))
    names = _variant_names(lst)
    rec = R.cached(RECENT1_H1_RUN) if rec is None else rec
    if not same_as_recent1(base, rec):
        raise SystemExit("STOP: V1's trades on the development window differ from RECENT-1 (%s)" % RECENT1_H1_RUN)
    rows = []
    for uid, nm in names.items():
        r = evaluate(base, stress, uid)
        r["variant"] = int(nm.split()[0][1:])
        r["name"] = nm
        r.update(old_totals(base, uid))
        r["failed"] = failed(r)
        rows.append(r)
    fr = choose(pd.DataFrame(rows).sort_values("variant").reset_index(drop=True))
    R._write(fr, tab / "dev1_variants.csv", footer)
    R._write(years(base, names), tab / "dev1_years.csv", footer)
    ch = fr[fr["chosen"]]
    return {"variants": fr[["variant", "name", "dev_trades", "dev_mean_r", "dev_weekly_t", "passes", "failed"]].to_dict("records"),
            "chosen": ch.iloc[0]["unit_id"] if len(ch) else None}


def _variant_names(run_json: dict) -> dict:
    args = run_json["arguments"]
    lp = Path(args[args.index("--units") + 1])
    return json.loads(lp.read_text(encoding="utf-8"))["variant_names"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="the DEV-1 run (run_level with --stress-trades)")
    a = ap.parse_args()
    if FROZEN_SHA and W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    run_ = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("dev1_%s" % run_.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run_.run_id, DATA.data_hash(), "DEV-1 USDJPY 1-hour buys, run %s; development 2019-12-01..2025-11-30; net R with financing" % a.run)
    try:
        res = run(a.run, tab, footer)
        runlog.finish_run(run_, outputs=sorted(str(p) for p in tab.iterdir()), status="ok", notes={"seconds": round(time.time() - t0, 1), "chosen": res["chosen"]})
        print(json.dumps(res, indent=1, default=str))
    except BaseException:
        runlog.finish_run(run_, status="error")
        raise


if __name__ == "__main__":
    main()
