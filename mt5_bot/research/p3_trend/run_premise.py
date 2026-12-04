# -*- coding: utf-8 -*-
"""s3z part 0, the premise (programme v1.31; PART A ONLY, descriptive, not counted, no registry rows). One logged run.

    python research/p3_trend/run_premise.py [--nproc 2] [--out DIR] [--limit N]

Per instrument and per class (index; commodity-and-metal; and the sub-classes gold, silver, other metals, energies, softs): the share of days with a close-to-close
move of 1, 2 and 5% or more; the share of five-day windows (close to close, every day, overlapping) with a move of 5, 10 and 15% or more; the median daily range in %;
spread plus commission as a share of the median daily range. Then the same shares split by the trend state (TA and TB, state known at the start of the window: the last
completed daily close before it): how often the large move goes with the trend and how often against it; and the mean return of the next day and the next five days in
the direction of the trend against all days. Daily bars of the D1 file, cut at the cell's A/B boundary right after loading (the boundary of the class's H1 cell)."""
import argparse
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_trend_numba")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.common import runlog  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_gaps.run_gapmap import LOADER_RULES  # noqa: E402
from research.p3_location import lib as L1  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_setups import run_stage3 as R3  # noqa: E402
from research.p3_trend import libz as Z  # noqa: E402
from research.p3_trend import trend as T  # noqa: E402
from research.p3_trend.run_trend import build_cells, list_sha  # noqa: E402

SCRIPT = "research/p3_trend/run_premise.py"
DAY_TH = (0.01, 0.02, 0.05)
WIN_TH = (0.05, 0.10, 0.15)
WIN = 5


def inst_worker(task: dict) -> dict:
    row, bnd = task["row"], int(task["boundary"])
    try:
        st, _ = C.cost_tables()
        d1 = H.load_unit(row["file_name"], "D1")
        Z.assert_loader_v5(d1, "D1 " + row["symbol"])
        d1 = d1[d1["time"] < bnd].reset_index(drop=True)                          # PART A ONLY from here on
        L1.assert_part_a(d1["time"], bnd, "daily series " + row["symbol"])
        if len(d1) < 250:
            return {"error": "fewer than 250 part-A daily bars"}
        dr = T.daily_arrays(d1)
        c, h, l = dr["c"], dr["h"], dr["l"]
        n = len(c)
        r1 = np.r_[np.nan, c[1:] / c[:-1] - 1.0]                                  # return of day t (close t-1 -> close t)
        r5 = np.full(n, np.nan)
        r5[WIN:] = c[WIN:] / c[:-WIN] - 1.0                                       # window ending at day t (close t-5 -> close t)
        rng_pct = (h - l) / c
        comm, _ = C.commission_price_table(row["symbol"])
        spread_price = float(st.overall[row["symbol"]]) * float(st.points[row["symbol"]])
        cost_price = spread_price + float(comm[row["symbol"]])
        med_rng_price = float(np.median(h - l))
        info = {"symbol": row["symbol"], "n_days": int(np.isfinite(r1).sum()), "first_day": dl.epoch_text(int(dr["time"][0]), True), "last_day": dl.epoch_text(int(dr["time"][-1]), True),
                **{"share_days_ge_%dpct" % round(100 * x): float((np.abs(r1[np.isfinite(r1)]) >= x).mean()) for x in DAY_TH},
                **{"share_5day_ge_%dpct" % round(100 * x): float((np.abs(r5[np.isfinite(r5)]) >= x).mean()) for x in WIN_TH},
                "median_daily_range_pct": float(np.median(rng_pct) * 100), "median_daily_range_price": med_rng_price, "spread_price": spread_price,
                "commission_price": float(comm[row["symbol"]]), "cost_share_of_median_range": cost_price / med_rng_price}
        # split by state: state after close t-1 is the state at the start of day t; window ending t starts from close t-5, state after close t-5
        arrays = {"r1": r1, "r5": r5}
        for sname in T.STATES:
            s = dr[sname].astype(np.int64)
            arrays["s1_" + sname] = np.r_[0, s[:-1]]                              # state known at the start of day t
            arrays["s5_" + sname] = np.r_[np.zeros(WIN, np.int64), s[:-WIN]]       # state at the start of the window ending at day t
            nx1 = np.r_[r1[1:], np.nan]                                           # next-day return after the close of day t
            nx5 = np.full(n, np.nan)
            nx5[:-WIN] = c[WIN:] / c[:-WIN] - 1.0
            arrays["nx1"], arrays["nx5"] = nx1, nx5
            arrays["st_" + sname] = s
        out = {k: v for k, v in arrays.items()}
        out["year"] = pd.to_datetime(dr["time"], unit="s").year.to_numpy()
        return {"info": info, "arrays": out}
    except Exception as e:                                                           # noqa: BLE001 - recorded, instrument skipped (rule 7)
        return {"error": "%s: %s" % (type(e).__name__, e)}


def split_rows(arr: dict, label: dict) -> tuple:
    """(moves-with/against rows, next-return rows) pooled over the arrays of one group of instruments (list of per-instrument dicts)."""
    rows, nrows = [], []
    for sname in T.STATES:
        for horizon, rk, sk, ths in (("1d", "r1", "s1_", DAY_TH), ("5d", "r5", "s5_", WIN_TH)):
            r = np.concatenate([a[rk] for a in arr])
            s = np.concatenate([a[sk + sname] for a in arr])
            fin = np.isfinite(r)
            has = fin & (s != 0)
            n_state = int(has.sum())
            for x in ths:
                big = has & (np.abs(r) >= x)
                withm = int((big & (np.sign(r) == s)).sum())
                againstm = int((big & (np.sign(r) == -s)).sum())
                allbig = int((fin & (np.abs(r) >= x)).sum())
                rows.append({**label, "state": sname, "horizon": horizon, "threshold_pct": 100 * x, "n_windows_all": int(fin.sum()), "n_windows_with_state": n_state,
                             "share_with_state": n_state / max(int(fin.sum()), 1), "n_large_all": allbig, "n_large_with_trend": withm, "n_large_against_trend": againstm,
                             "n_large_no_state": allbig - withm - againstm, "share_large_with_trend_of_large_in_state": withm / max(withm + againstm, 1),
                             "share_of_state_windows_large_with": withm / max(n_state, 1), "share_of_state_windows_large_against": againstm / max(n_state, 1),
                             "share_of_all_windows_large": allbig / max(int(fin.sum()), 1)})
        for hz, nk in (("next_1d", "nx1"), ("next_5d", "nx5")):
            nx = np.concatenate([a[nk] for a in arr])
            s = np.concatenate([a["st_" + sname] for a in arr])
            yr = np.concatenate([a["year"] for a in arr])
            ok = np.isfinite(nx)
            allm = float(nx[ok].mean()) if ok.any() else np.nan
            for nm, mask, sign in (("up state, long", ok & (s > 0), 1.0), ("down state, short", ok & (s < 0), -1.0), ("both, in the direction of the trend", ok & (s != 0), None)):
                v = nx[mask] if sign is None else sign * nx[mask]
                if sign is None:
                    v = nx[mask] * s[mask]
                nn = int(mask.sum())
                se = float(v.std(ddof=1) / np.sqrt(nn)) if nn > 2 else np.nan
                nrows.append({**label, "state": sname, "horizon": hz, "reading": nm, "n": nn, "mean_return_pct_in_direction": 100 * float(v.mean()) if nn else np.nan,
                              "naive_se_pct": 100 * se, "mean_return_all_days_long_pct": 100 * allm, "mean_return_all_days_short_pct": -100 * allm, "n_all_days": int(ok.sum()),
                              "excess_over_all_days_in_same_direction_pct": 100 * (float(v.mean()) - (allm if sign in (1.0,) else (-allm if sign == -1.0 else float(np.mean(np.where(s[mask] > 0, allm, -allm)))))) if nn else np.nan})
    return rows, nrows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--nproc", type=int, default=2)
    a = ap.parse_args(argv)
    smoke = bool(a.limit)
    if smoke and not a.out:
        ap.error("smoke runs (--limit) need --out pointing at a scratch folder")
    assert smoke or H.loader_rules_version() == LOADER_RULES
    out = Path(a.out or HERE)
    tabs = out / "tables"
    tabs.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:] if argv is None else argv, data_hash=dh, export_name=C.EXPORT, runs_root=str(out / "runs") if smoke else None)
    run["study"] = "S3z-trend-part0-premise"
    run["source"] = "real"
    run["loader_rules"] = H.loader_rules_version()
    run["instrument_lists_sha256"] = {tf: list_sha(tf) for tf in ("H1", "H4")}
    outputs = []
    date_range = "pending"
    footer = lambda: runlog.figure_footer(run.run_id, dh, date_range) + " | " + H.loader_rules_version()   # noqa: E731

    def table(df, name):
        p = tabs / name
        R3.write_table(df, p, footer())
        outputs.append(str(p))

    errors = []
    cells = build_cells(errors)
    # boundary per class from the H1 cell (bar times of its instruments); the H4 cell's boundary is computed too and must agree (logged)
    bnd, hows = {}, []
    for c in cells:
        rows = c["rows"][:a.limit] if a.limit else c["rows"]
        res = C.pool_map(L1.times_worker, [{"tf": c["tf"], "row": r} for r in rows], nproc=a.nproc)
        ts = [r["t"] for r in res if "error" not in r]
        for r, rr in zip(rows, res):
            if "error" in rr:
                errors.append({"tf": c["tf"], "group": c["group"], "symbol": r["symbol"], "error": "phase 0: " + rr["error"]})
        b, share, how = H.cell_boundary("recent" if c["track"] == "mixed" else c["track"], ts)
        bnd[(c["tf"], c["group"])] = int(b)
        hows.append({"tf": c["tf"], "track": c["track"], "group": c["group"], "n_instruments": len(ts), "boundary_epoch": int(b), "boundary_date": str(pd.Timestamp(int(b), unit="s").date()),
                     "rule": how, "share_bars_before_fixed_date": share})
    for g in ("index", "commodity_metal"):
        if bnd.get(("H1", g)) != bnd.get(("H4", g)):
            errors.append({"tf": "H1/H4", "group": g, "symbol": "(cell)", "error": "H1 and H4 boundaries differ: %s vs %s; H1 used" % (bnd.get(("H1", g)), bnd.get(("H4", g)))})
    insts = {}
    for c in cells:
        for r in (c["rows"][:a.limit] if a.limit else c["rows"]):
            insts.setdefault((c["group"], r["symbol"]), r)
    tasks = [{"row": r, "boundary": bnd[("H1", g)], "group": g} for (g, s), r in insts.items()]
    res = C.pool_map(inst_worker, tasks, nproc=a.nproc)
    info, per_inst = [], {}
    sub = {}
    for tk, r in zip(tasks, res):
        if "error" in r:
            errors.append({"tf": "D1", "group": tk["group"], "symbol": tk["row"]["symbol"], "error": r["error"]})
            continue
        r["info"]["group"] = tk["group"]
        r["info"]["sub_class"] = tk["row"].get("sub_class", "index")
        info.append(r["info"])
        per_inst[tk["row"]["symbol"]] = (tk["group"], r["info"]["sub_class"], r["arrays"])
    info_df = pd.DataFrame(info)
    date_range = ("%s .. %s (part A only: before the boundary of the class's H1 cell, D-046)" % (info_df["first_day"].min(), info_df["last_day"].max())) if len(info_df) else "no data"
    # class rows
    crows, srows, nrows = [], [], []
    classes = {"index": [s for s, (g, sc, _) in per_inst.items() if g == "index"], "commodity_metal": [s for s, (g, sc, _) in per_inst.items() if g == "commodity_metal"]}
    for sc in sorted({v[1] for v in per_inst.values() if v[0] == "commodity_metal"}):
        classes["commodity_metal:" + sc] = [s for s, (g, sc2, _) in per_inst.items() if g == "commodity_metal" and sc2 == sc]
    for cname, syms in classes.items():
        if not syms:
            continue
        d = info_df[info_df["symbol"].isin(syms)]
        n = d["n_days"].to_numpy()
        row = {"class": cname, "n_instruments": len(syms), "n_days": int(n.sum())}
        for col in d.columns:
            if col.startswith("share_days") or col.startswith("share_5day"):
                row[col + "_pooled"] = float((d[col] * n).sum() / n.sum())
                row[col + "_median_inst"] = float(d[col].median())
        row["median_daily_range_pct_median_inst"] = float(d["median_daily_range_pct"].median())
        row["cost_share_of_median_range_median_inst"] = float(d["cost_share_of_median_range"].median())
        row["cost_share_of_median_range_max_inst"] = float(d["cost_share_of_median_range"].max())
        crows.append(row)
        s_rows, n_rows = split_rows([per_inst[s][2] for s in syms], {"class": cname, "n_instruments": len(syms)})
        srows += s_rows
        nrows += n_rows
    table(info_df, "p0_instruments.csv")
    table(pd.DataFrame(crows), "p0_class_shares.csv")
    table(pd.DataFrame(srows), "p0_moves_with_against_trend.csv")
    table(pd.DataFrame(nrows), "p0_next_returns_by_trend.csv")
    table(pd.DataFrame(hows), "p0_boundaries.csv")
    table(pd.DataFrame(errors, columns=["tf", "group", "symbol", "error"]), "p0_skipped_units.csv")
    wall = round(time.time() - t0, 1)
    runlog.finish_run(run, outputs, "ok" if not errors else "ok_with_skips", notes={"wall_seconds": wall, "date_range": date_range, "smoke": smoke, "part": "A only", "registry": None,
                                                                                   "n_instruments": int(len(info_df)), "instrument_lists_sha256": {tf: list_sha(tf) for tf in ("H1", "H4")}})
    print("RESULT %s instruments=%d wall=%.0fs" % (run.run_id, len(info_df), wall))
    return run.run_id


if __name__ == "__main__":
    main()
