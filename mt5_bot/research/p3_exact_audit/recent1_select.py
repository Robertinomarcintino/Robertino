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
import gzip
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
FROZEN_SHA = "b4cda78eac8c7cde5549440f9c696903a0350a531a0b7248a555d654267fa324"  # RECENT1.md; checked at start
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


def _footer_lines(path: Path) -> int:
    """Lines starting with '#' at the top of a per-trade file (run_level writes one footer line before the header)."""
    n = 0
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if not line.startswith("#"):
                break
            n += 1
    return n


KEYS = (("u", np.int32), ("te", np.int64), ("tx", np.int64), ("net", np.float64))


def _chunks(path: Path, chunksize: int):
    """Yield (arrays of a chunk, names, sides) for the trades whose fill lies in TUNE or CHECK. Unit codes in order of first
    appearance; a unit with buys and sells is refused (also across chunks)."""
    codes, names, sides = {}, [], []
    dtypes = {"unit_id": str, "t_entry": np.int64, "t_exit": np.int64, "side": np.int64, "r_after_commission": np.float64, "financing_r": np.float64}
    for ch in pd.read_csv(path, skiprows=_footer_lines(path), usecols=USECOLS, chunksize=chunksize, dtype=dtypes):
        ch = ch[(ch["t_entry"] >= TUNE[0]) & (ch["t_entry"] < CHECK[1])]
        if ch.empty:
            continue
        first = ch.drop_duplicates("unit_id")
        for x, sd in zip(first["unit_id"], first["side"]):
            if x not in codes:
                codes[x] = len(names)
                names.append(x)
                sides.append(int(sd))
        u = ch["unit_id"].map(codes).to_numpy(np.int32)
        if not np.array_equal(np.asarray(sides, np.int64)[u], ch["side"].to_numpy(np.int64)):
            raise SystemExit("a unit with buys and sells in a RECENT-1 list")
        fin = ch["financing_r"].to_numpy()
        yield ({"u": u, "te": ch["t_entry"].to_numpy(np.int64), "tx": ch["t_exit"].to_numpy(np.int64),
                "net": ch["r_after_commission"].to_numpy() - np.where(np.isfinite(fin), fin, 0.0)}, names, sides)


def extract(path: Path, chunksize: int = 4_000_000) -> dict:
    """{"names", "side", "u", "te", "tx", "net"} of the trades whose fill lies in TUNE or CHECK (side: +1 buys / -1 sells per unit),
    in memory. financing_r must be a column. Net R = r_after_commission - financing_r (missing financing as 0)."""
    parts, names, sides = [], [], []
    for arr, names, sides in _chunks(path, chunksize):
        parts.append(arr)
    out = {k: (np.concatenate([p[k] for p in parts]) if parts else np.zeros(0, t)) for k, t in KEYS}
    out["names"] = np.array(names, dtype=object)
    out["side"] = np.array(sides, np.int8)
    return out


def _load_dir(cd: Path, rows: int) -> dict:
    out = {}
    for k, t in KEYS:
        out[k] = np.memmap(cd / (k + ".bin"), dtype=t, mode="r", shape=(rows,)) if rows else np.zeros(0, t)
    out["names"] = np.array(json.loads((cd / "names.json").read_text(encoding="utf-8")), dtype=object)
    out["side"] = np.array(json.loads((cd / "side.json").read_text(encoding="utf-8")), np.int8)
    return out


def cached(run_id: str, stress: bool = False, chunksize: int = 4_000_000) -> dict:
    """Same arrays as extract(), kept on disk (raw arrays, read through memory maps) so that memory does not grow with the
    number of trades. Rebuilt when the per-trade file's size or time changes."""
    p = trades_file(run_id, stress)
    st = p.stat()
    cd = CACHE / ("%s%s" % (run_id, "_stress" if stress else ""))
    mp = cd / "meta.json"
    if mp.is_file():
        m = json.loads(mp.read_text())
        if m.get("size") == st.st_size and m.get("mtime") == int(st.st_mtime):
            return _load_dir(cd, int(m["rows"]))
        mp.unlink()
    cd.mkdir(parents=True, exist_ok=True)
    fh = {k: open(cd / (k + ".bin"), "wb") for k, _ in KEYS}
    rows, names, sides = 0, [], []
    try:
        for arr, names, sides in _chunks(p, chunksize):
            for k, t in KEYS:
                fh[k].write(np.ascontiguousarray(arr[k], dtype=t).tobytes())
            rows += len(arr["u"])
    finally:
        for f in fh.values():
            f.close()
    (cd / "names.json").write_text(json.dumps(list(names)), encoding="utf-8")
    (cd / "side.json").write_text(json.dumps([int(x) for x in sides]), encoding="utf-8")
    mp.write_text(json.dumps({"run": run_id, "stress": stress, "size": st.st_size, "mtime": int(st.st_mtime), "rows": rows}))
    return _load_dir(cd, rows)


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
    w0 = int(M.week_index(np.array([TUNE[0]], np.int64))[0])
    nw = int(M.week_index(np.array([TUNE[1] - 1], np.int64))[0]) - w0 + 1
    key = u.astype(np.int64) * nw + (M.week_index(te).astype(np.int64) - w0)          # dense (unit, week) bins, no sort
    ws = np.bincount(key, weights=net, minlength=nu * nw).reshape(nu, nw)
    has = np.bincount(key, minlength=nu * nw).reshape(nu, nw) > 0                       # weeks with at least one trade
    del key
    tot = ws.sum(axis=1)
    ss = (ws * ws).sum(axis=1)
    W = has.sum(axis=1).astype(np.float64)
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
def account_metrics(te, tx, net, win: tuple = None) -> dict:
    """compute_all (sim/metrics.py) at standard sizing on the closed-trade daily equity of the CHECK window (every calendar
    day of the window; a trade's result counts from the end of its exit day). Trades in entry order, one at a time."""
    o = np.argsort(te, kind="mergesort")
    te, tx, net = te[o], tx[o], net[o]
    _, pnl = ST.sequential_account(net, None, None)
    w = CHECK if win is None else win
    d0, d1 = w[0] // 86400, w[1] // 86400 - 1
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


# ------------------------------------------------------------------------------------------------------------------
# stage 2: the finalists' own lists, the stress trades, T8 and the best 3
# ------------------------------------------------------------------------------------------------------------------
STAGE2_IDS = {"H4": "RC04-F-H4", "H1": "RC05-F-H1", "M15": "RC06-F-M15"}
STAGE1_IDS = {"H4": "RC01-A-H4", "H1": "RC02-A-H1", "M15": "RC03-A-M15"}


def read_table(p: Path) -> pd.DataFrame:
    """Tables written by _write: one footer line, then the csv."""
    return pd.read_csv(p, skiprows=1)


def finalist_lists(finalists: pd.DataFrame, lists_dir: Path, out_dir: Path) -> list:
    """One list per bar size with finalists: their unit dicts copied unchanged from the RECENT-1 list of that bar size."""
    out = []
    for bar in ("H4", "H1", "M15"):
        ids = list(finalists.loc[finalists["bar"] == bar, "unit_id"])
        if not ids:
            continue
        src = json.loads((Path(lists_dir) / ("units_%s.json" % STAGE1_IDS[bar])).read_text(encoding="utf-8"))
        by = {u["unit_id"]: u for u in src["units"]}
        missing = [x for x in ids if x not in by]
        if missing:
            raise SystemExit("finalists not in %s: %s" % (STAGE1_IDS[bar], missing))
        units = [by[x] for x in ids]
        aid = STAGE2_IDS[bar]
        h = {k: v for k, v in src.items() if k not in ("units", "recent1")}
        h.update({"list_id": "recent1_finalists_%s_%s" % (bar, aid), "addendum": aid, "n_units": len(units), "units": units,
                  "recent1_stage2": {"source_list": STAGE1_IDS[bar], "source_sha256": hashlib.sha256((Path(lists_dir) / ("units_%s.json" % STAGE1_IDS[bar])).read_bytes()).hexdigest()}})
        text = json.dumps(h, sort_keys=True, indent=1, ensure_ascii=True, allow_nan=False) + "\n"
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        p = Path(out_dir) / ("units_%s.json" % aid)
        p.write_text(text, encoding="utf-8")
        out.append({"id": aid, "bar": bar, "n_units": len(units), "list": str(p), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
    return out


def _unit_trades(d: dict, uid: str) -> tuple:
    k = np.flatnonzero(d["names"] == uid)
    if len(k) == 0:
        return np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0)
    m = d["u"] == int(k[0])
    o = np.argsort(d["te"][m], kind="mergesort")
    return d["te"][m][o], d["tx"][m][o], d["net"][m][o]


def same_trades(a: dict, b: dict, uid: str) -> bool:
    ta, xa, ra = _unit_trades(a, uid)
    tb, xb, rb = _unit_trades(b, uid)
    return len(ta) == len(tb) and np.array_equal(ta, tb) and np.array_equal(xa, xb) and np.allclose(ra, rb, rtol=0, atol=1e-9)


def stress_t8(stress_d: dict, uid: str) -> dict:
    te, tx, net = _unit_trades(stress_d, uid)
    m = (te >= CHECK[0]) & (te < CHECK[1])
    if not m.any():
        return {"stress_trades": 0, "stress_profit_factor": np.nan, "stress_total_net_profit": np.nan, "T8": False}
    sm = account_metrics(te[m], tx[m], net[m])
    g = SC.gates(sm, "confirmation", sm)["gates"]["T8"]
    return {"stress_trades": int(m.sum()), "stress_profit_factor": sm["profit_factor"], "stress_total_net_profit": sm["total_net_profit"], "T8": bool(g["passed"])}


def failed_lines(r: dict) -> str:
    f = []
    if r.get("check_trades", 0) < MIN_CHECK_TRADES:
        f.append("trades %d < %d" % (r.get("check_trades", 0), MIN_CHECK_TRADES))
    if not r.get("check_mean_r", -1) > 0:
        f.append("mean R not above 0")
    t = r.get("check_weekly_t", np.nan)
    if not (np.isfinite(t) and t >= CHECK_T):
        f.append("weekly score below %.2f" % CHECK_T)
    f += [c for c in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8") if not r.get(c, False)]
    return "; ".join(f)


def best3(final: pd.DataFrame) -> pd.DataFrame:
    f = final.assign(_t=final["check_weekly_t"].astype(float).fillna(-np.inf), _e=final["edge_in_check"].astype(bool))
    b = f.sort_values(["_e", "_t", "unit_id"], ascending=[False, False, True], kind="mergesort").drop(columns=["_t", "_e"]).head(3).reset_index(drop=True)
    b["label"] = np.where(b["edge_in_check"], "edge in the check", "did not pass: " + b["failed"])
    return b


def stress(stage1_run: str, runs: dict, tab: Path, footer: str) -> dict:
    fin = read_table(HERE / "tables" / ("recent1_%s" % stage1_run) / "recent1_finalists.csv")
    s1runs = json.loads((ROOT / "runs" / stage1_run / "run.json").read_text(encoding="utf-8"))["arguments"]
    s1 = dict(x.split("=") for x in s1runs[s1runs.index("--runs") + 1].split(","))
    rows = []
    for _, f in fin.iterrows():
        bar, uid = f["bar"], f["unit_id"]
        base1 = cached(s1[bar])
        base2, st2 = cached(runs[bar]), cached(runs[bar], stress=True)
        if not same_trades(base1, base2, uid):
            raise SystemExit("STOP: the stage-2 trades of %s differ from stage 1" % uid)
        r = f.to_dict()
        r.update(stress_t8(st2, uid))
        r["edge_in_check"] = bool(f["passes_without_T8"]) and r["T8"]
        r["failed"] = failed_lines(r)
        rows.append(r)
    final = pd.DataFrame(rows)
    b3 = best3(final) if len(final) else final
    _write(final, tab / "recent1_final.csv", footer)
    _write(b3, tab / "recent1_best3.csv", footer)
    return {"finalists": int(len(final)), "with_edge": int(final["edge_in_check"].sum()) if len(final) else 0, "best3": b3.to_dict("records")}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--runs", required=True, help="H4=P3-a,H1=P3-b,M15=P3-c")
    fl = sub.add_parser("finalist-lists")
    fl.add_argument("--stage1", required=True)
    fl.add_argument("--lists", required=True, help="folder of the RECENT-1 lists (units_RC0x-*.json)")
    fl.add_argument("--out", required=True)
    s2 = sub.add_parser("stress")
    s2.add_argument("--stage1", required=True)
    s2.add_argument("--runs", required=True, help="the stage-2 runs: H4=P3-x,...")
    a = ap.parse_args()
    if FROZEN_SHA and W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    if a.cmd == "finalist-lists":
        fin = read_table(HERE / "tables" / ("recent1_%s" % a.stage1) / "recent1_finalists.csv")
        for x in finalist_lists(fin, Path(a.lists), Path(a.out)):
            print(json.dumps(x))
        return
    t0 = time.time()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=DATA.data_hash(), export_name="mt5bot_export")
    tab = HERE / "tables" / ("recent1_%s" % run.run_id)
    tab.mkdir(parents=True, exist_ok=True)
    footer = runlog.figure_footer(run.run_id, DATA.data_hash(), "RECENT-1 per-trade files; tune 2019-12-01..2023-11-30, check 2023-12-01..2025-11-30; net R with financing")
    try:
        runs = dict(x.split("=") for x in a.runs.split(","))
        res = select(runs, tab, footer) if a.cmd == "select" else stress(a.stage1, runs, tab, footer)
        runlog.finish_run(run, [str(p) for p in sorted(tab.iterdir())], "ok", notes={"wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(json.dumps(res, default=float, indent=1))
    except BaseException:
        runlog.finish_run(run, [], "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
