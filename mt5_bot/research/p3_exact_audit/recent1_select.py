# -*- coding: utf-8 -*-
"""RECENT-1 selection and check (frozen text `library/exact/RECENT1.md`; owner O-240 / O-241).

Stage 1 (``select``): from the per-trade files of the RECENT-1 runs (one per bar size), net R per trade =
r_after_commission minus financing_r (NaN counted as 0). Every unit's trades with a fill in the TUNE window
(2019-12-01 to 2023-11-30) decide the choice; nothing of the CHECK window (2023-12-01 to 2025-11-30) enters it.
  eligible unit: at least MIN_TUNE_TRADES tune trades and a net mean R above 0 in each of the four tune years
                 (December to November);
  per market:    the eligible unit with the highest weekly score of its tune trades, over all bar sizes and both
                 sides (ties: lower unit id);
  finalists:     the MAX_FINALISTS markets with the highest such score (ties: lower unit id).
Then each finalist's CHECK trades are judged once: at least MIN_CHECK_TRADES trades, net mean R above 0, weekly score
at least CHECK_T, and T1-T7 of PLAN 3.1 (sim/score.gates, period 'confirmation', T9 not used) at standard sizing on a
closed-trade daily equity. T8 needs the stress run of stage 2.

Stage 2 (``stress``): the finalists' own lists, run with --stress-trades; their base trades must equal stage 1's
(otherwise everything stops); T8 from the stress trades of the CHECK window; the final table and the best 3.

Usage:
  python -m research.p3_exact_audit.recent1_select select --runs H4=P3-a,H1=P3-b,M15=P3-c
  python -m research.p3_exact_audit.recent1_select stress --stage1 P3-s --runs P3-x[,P3-y,...]"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog                          # noqa: E402
from research.p3_exact import data as DATA                   # noqa: E402
from research.p3_exact import stats as ST                    # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402
from research.p3_search import mining as M                   # noqa: E402
from sim import metrics as MET                               # noqa: E402
from sim import score as SC                                  # noqa: E402

SCRIPT = "research/p3_exact_audit/recent1_select.py"
FROZEN = ROOT / "library" / "exact" / "RECENT1.md"
FROZEN_SHA = None                                            # written into the frozen text's log row; checked when set
CACHE = Path(os.environ.get("RECENT1_CACHE", "/home/user/recent1_cache"))


def _ts(s: str) -> int:
    return int(dt.datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())


TUNE_YEARS = [(_ts("2019-12-01"), _ts("2020-12-01")), (_ts("2020-12-01"), _ts("2021-12-01")), (_ts("2021-12-01"), _ts("2022-12-01")), (_ts("2022-12-01"), _ts("2023-12-01"))]
TUNE = (TUNE_YEARS[0][0], TUNE_YEARS[-1][1])
CHECK = (_ts("2023-12-01"), _ts("2025-12-01"))
MIN_TUNE_TRADES = 240
MIN_CHECK_TRADES = 120
MAX_FINALISTS = 30
CHECK_T = 2.94
USECOLS = ["unit_id", "t_entry", "t_exit", "side", "r_after_commission", "financing_r"]


# ------------------------------------------------------------------------------------------------------------------
# per-trade files -> compact arrays (TUNE and CHECK windows only)
# ------------------------------------------------------------------------------------------------------------------
def trades_file(run_id: str, stress: bool = False) -> Path:
    return ROOT / "runs" / run_id / "tables" / ("trades_stress_all_units.csv.gz" if stress else "trades_all_units.csv.gz")


def extract(path: Path, chunksize: int = 4_000_000) -> dict:
    """{"names", "side", "u", "te", "tx", "net"} of the trades whose fill lies in TUNE or CHECK (side: +1 buys / -1 sells per unit).
    financing_r must be a column."""
    codes, names, sides = {}, [], []
    parts = []
    for ch in pd.read_csv(path, usecols=USECOLS, chunksize=chunksize, dtype={"unit_id": str, "t_entry": np.int64, "t_exit": np.int64, "side": np.int64, "r_after_commission": np.float64, "financing_r": np.float64}):
        ch = ch[(ch["t_entry"] >= TUNE[0]) & (ch["t_entry"] < CHECK[1])]
        if ch.empty:
            continue
        first = ch.drop_duplicates("unit_id")
        for x, sd in zip(first["unit_id"], first["side"]):
            if x not in codes:
                codes[x] = len(names)
                names.append(x)
                sides.append(int(sd))
        if ch.groupby("unit_id")["side"].nunique().max() > 1:
            raise SystemExit("a unit with buys and sells in a RECENT-1 list")
        fin = ch["financing_r"].to_numpy()
        parts.append({"u": ch["unit_id"].map(codes).to_numpy(np.int32), "te": ch["t_entry"].to_numpy(np.int64), "tx": ch["t_exit"].to_numpy(np.int64),
                      "net": ch["r_after_commission"].to_numpy() - np.where(np.isfinite(fin), fin, 0.0)})
    if not parts:
        return {"names": np.array([], dtype=object), "side": np.zeros(0, np.int8), "u": np.zeros(0, np.int32), "te": np.zeros(0, np.int64), "tx": np.zeros(0, np.int64), "net": np.zeros(0)}
    out = {k: np.concatenate([p[k] for p in parts]) for k in ("u", "te", "tx", "net")}
    out["names"] = np.array(names, dtype=object)
    out["side"] = np.array(sides, np.int8)
    return out


def cached(run_id: str, stress: bool = False) -> dict:
    p = trades_file(run_id, stress)
    st = p.stat()
    CACHE.mkdir(parents=True, exist_ok=True)
    cp = CACHE / ("%s%s.npz" % (run_id, "_stress" if stress else ""))
    mp = cp.with_suffix(".json")
    if cp.is_file() and mp.is_file():
        m = json.loads(mp.read_text())
        if m.get("size") == st.st_size and m.get("mtime") == int(st.st_mtime):
            z = np.load(cp, allow_pickle=True)
            return {k: z[k] for k in z.files}
    d = extract(p)
    np.savez(cp, **d)
    mp.write_text(json.dumps({"run": run_id, "stress": stress, "size": st.st_size, "mtime": int(st.st_mtime), "rows": int(len(d["u"]))}))
    return d


# ------------------------------------------------------------------------------------------------------------------
# tune statistics per unit
# ------------------------------------------------------------------------------------------------------------------
def tune_stats(d: dict) -> pd.DataFrame:
    """One row per unit with tune trades: n, per-year sum and count, weekly score."""
    m = (d["te"] >= TUNE[0]) & (d["te"] < TUNE[1])
    u, te, net = d["u"][m], d["te"][m], d["net"][m]
    nu = len(d["names"])
    out = pd.DataFrame({"unit_id": d["names"]})
    out["n"] = np.bincount(u, minlength=nu)
    out["sum"] = np.bincount(u, weights=net, minlength=nu)
    for i, (a, b) in enumerate(TUNE_YEARS):
        k = (te >= a) & (te < b)
        out["y%d_n" % (i + 1)] = np.bincount(u[k], minlength=nu)
        out["y%d_sum" % (i + 1)] = np.bincount(u[k], weights=net[k], minlength=nu)
    wk = M.week_index(te).astype(np.int64)
    key = u.astype(np.int64) * 10_000_000 + wk
    uk, inv = np.unique(key, return_inverse=True)
    ws = np.bincount(inv, weights=net)
    wu = (uk // 10_000_000).astype(np.int64)
    tot = np.bincount(wu, weights=ws, minlength=nu)
    ss = np.bincount(wu, weights=ws * ws, minlength=nu)
    W = np.bincount(wu, minlength=nu).astype(np.float64)
    out["weeks"] = W
    out["t"] = W1.tstat(tot, ss, W)
    out["mean"] = np.where(out["n"] > 0, out["sum"] / out["n"].clip(lower=1), np.nan)
    return out[out["n"] > 0].reset_index(drop=True)


def eligible(ts: pd.DataFrame) -> pd.Series:
    ok = (ts["n"] >= MIN_TUNE_TRADES) & np.isfinite(ts["t"])
    for i in range(len(TUNE_YEARS)):
        ok &= (ts["y%d_n" % (i + 1)] > 0) & (ts["y%d_sum" % (i + 1)] > 0)
    return ok


def parts_of(unit_id: str) -> tuple:
    p = unit_id.split("|")
    return p[1], p[2]


def choose_finalists(ts_all: pd.DataFrame) -> pd.DataFrame:
    """ts_all: tune stats of every bar size with columns unit_id, bar, eligible, t. Best eligible unit per market, then the top markets."""
    el = ts_all[ts_all["eligible"]].copy()
    if el.empty:
        return el.assign(market=[], rank=[])
    el["market"] = [parts_of(x)[0] for x in el["unit_id"]]
    el = el.sort_values(["t", "unit_id"], ascending=[False, True], kind="mergesort")
    best = el.drop_duplicates("market", keep="first")
    best = best.sort_values(["t", "unit_id"], ascending=[False, True], kind="mergesort").head(MAX_FINALISTS).reset_index(drop=True)
    best["rank"] = np.arange(1, len(best) + 1)
    return best


# ------------------------------------------------------------------------------------------------------------------
# check window
# ------------------------------------------------------------------------------------------------------------------
def account_metrics(te, tx, net) -> dict:
    """compute_all (sim/metrics.py) at standard sizing on the closed-trade daily equity of the CHECK window (every calendar
    day of the window; a trade's result counts from the end of its exit day). Trades in entry order, one at a time."""
    o = np.argsort(te, kind="mergesort")
    te, tx, net = te[o], tx[o], net[o]
    _, pnl = ST.sequential_account(net, None, None)
    d0, d1 = CHECK[0] // 86400, CHECK[1] // 86400 - 1
    days = np.arange(d0, d1 + 1)
    add = np.zeros(len(days) + 1)
    pos = np.clip(tx // 86400 - d0, 0, len(days) - 1)
    np.add.at(add, pos, pnl)
    eq = pd.Series(float(ST.START_EQUITY) + np.cumsum(add[:-1]), index=pd.to_datetime(days * 86400, unit="s").normalize(), name="equity")
    ep = pd.DataFrame({"episode_id": np.arange(len(net)), "symbol": "x", "entry_time": te.astype(float), "exit_time": tx.astype(float), "net_pnl": pnl})
    return MET.compute_all(ep, eq)


def check_one(d: dict, code: int) -> dict:
    m = (d["u"] == code) & (d["te"] >= CHECK[0]) & (d["te"] < CHECK[1])
    te, tx, net = d["te"][m], d["tx"][m], d["net"][m]
    row = {"check_trades": int(m.sum())}
    if not m.any():
        return row
    wk = M.week_index(te)
    uw, inv = np.unique(wk, return_inverse=True)
    s = np.bincount(inv, weights=net)
    row.update({"check_mean_r": float(net.mean()), "check_sum_r": float(net.sum()), "check_weeks": int(len(uw)),
                "check_weekly_t": float(W1.tstat(np.array([s.sum()]), np.array([(s * s).sum()]), np.array([float(len(uw))]))[0])})
    am = account_metrics(te, tx, net)
    row.update({"acct_" + k: v for k, v in am.items()})
    g = SC.gates(am, "confirmation", None)
    for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7"):
        row[c] = bool(g["gates"][c]["passed"])
    return row


def base_pass(row: dict) -> bool:
    return (row.get("check_trades", 0) >= MIN_CHECK_TRADES and row.get("check_mean_r", -1) > 0 and np.isfinite(row.get("check_weekly_t", np.nan))
            and row["check_weekly_t"] >= CHECK_T and all(row.get(c, False) for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7")))


# ------------------------------------------------------------------------------------------------------------------
# commands
# ------------------------------------------------------------------------------------------------------------------
def _write(fr: pd.DataFrame, p: Path, footer: str):
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("# " + footer + "\n")
        fr.to_csv(fh, index=False)


def select(runs: dict, tab: Path, footer: str) -> dict:
    ts_parts, data, desc = [], {}, []
    for bar, rid in runs.items():
        d = cached(rid)
        data[bar] = d
        ts = tune_stats(d)
        ts["bar"] = bar
        ts["run"] = rid
        ts["eligible"] = eligible(ts)
        ts_parts.append(ts)
        desc.append({"bar": bar, "run": rid, "units_with_tune_trades": int(len(ts)), "tune_trades": int(ts["n"].sum()), "tune_net_mean_r": float(ts["sum"].sum() / max(ts["n"].sum(), 1)),
                     "eligible_units": int(ts["eligible"].sum())})
        print(json.dumps(desc[-1]), flush=True)
    ts_all = pd.concat(ts_parts, ignore_index=True)
    fin = choose_finalists(ts_all)
    rows = []
    for _, f in fin.iterrows():
        d = data[f["bar"]]
        code = int(np.flatnonzero(d["names"] == f["unit_id"])[0])
        r = {"rank": int(f["rank"]), "market": f["market"], "bar": f["bar"], "unit_id": f["unit_id"], "side": "buys" if d["side"][code] > 0 else "sells",
             "tune_trades": int(f["n"]), "tune_mean_r": float(f["mean"]), "tune_weekly_t": float(f["t"])}
        r.update(check_one(d, code))
        r["passes_without_T8"] = base_pass(r)
        rows.append(r)
    fr = pd.DataFrame(rows)
    _write(pd.DataFrame(desc), tab / "recent1_overview.csv", footer)
    _write(ts_all[ts_all["eligible"]].sort_values(["t", "unit_id"], ascending=[False, True]), tab / "recent1_eligible.csv", footer)
    _write(fr, tab / "recent1_finalists.csv", footer)
    return {"overview": desc, "finalists": rows}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--runs", required=True, help="H4=P3-a,H1=P3-b,M15=P3-c")
    a = ap.parse_args()
    if FROZEN_SHA and W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("recent1_%s" % run.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run.run_id, DATA.data_hash(), "RECENT-1 per-trade files; tune 2019-12-01..2023-11-30, check 2023-12-01..2025-11-30; net R with financing")
    try:
        runs = dict(x.split("=") for x in a.runs.split(","))
        res = select(runs, tab, footer)
        runlog.finish_run(run, [str(p) for p in sorted(tab.iterdir())], "ok", notes={"wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(json.dumps(res, default=float, indent=1))
    except BaseException:
        runlog.finish_run(run, [], "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
