# -*- coding: utf-8 -*-
"""WF01-SELECT (frozen text `library/exact/WF01-SELECT.md`, D-172): does picking, on one chart, the setup with the highest weekly
score of the 36 months before a year keep making money in that year? Walk-forward inside the discovery period only.

Reads ONLY zone-1 rows of the stored per-trade files of ten finished lists: each file is decompressed and passed through a text
filter that keeps a line only when its zone field (second-to-last) is exactly 1; only those lines are parsed. A kept row with a
fill after 2018-12-31 stops the script. No candle read, no new unit simulated.

Stage 1 (cached outside the repository): per source run, sums and counts of r_after_commission per (unit, calendar year of the
fill, week of the fill), week as research/p3_search/mining.week_index. Stage 2: the walk-forward of the frozen text.

Usage: python -m research.p3_exact_audit.wf01_select [--check-only]"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from research.common import runlog              # noqa: E402
from research.p3_exact import data as DATA       # noqa: E402
from research.p3_search import mining as M       # noqa: E402

SCRIPT = "research/p3_exact_audit/wf01_select.py"
FROZEN = ROOT / "library" / "exact" / "WF01-SELECT.md"
FROZEN_SHA = "f85724a38256ba108f95224ca3a4dadf41981721a75ae8ed0c5c4ccd7cdc611b"
CACHE = Path(os.environ.get("WF01_CACHE", "/home/user/wf01_cache"))

# order fixed by the frozen text's table; a unit id met in two runs is kept from the first
SOURCES = [("D1", "EX01", "P3-0201"), ("D1", "EX06", "P3-0219"), ("D1", "EX07", "P3-0220"), ("D1", "PX01", "P3-0229"),
           ("D1", "PB01", "P3-0245"), ("D1", "XS01", "P3-0249"),
           ("H4", "EX02", "P3-0208"), ("H4", "PX02", "P3-0237"),
           ("H1", "EX03", "P3-0214"), ("H1", "PX03", "P3-0240")]
TEST_YEARS = list(range(2001, 2019))
LEARN_YEARS = 3
MIN_TRADES = {"D1": 30, "H4": 60, "H1": 60}
BAR_T = 2.39
TOPK_DESC = 5
END_DISCOVERY = 1546300800          # 2019-01-01 00:00 UTC
COLS = ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission",
        "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]


def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------------
# stage 1
# ------------------------------------------------------------------------------------------------------------------
def zone1_stream(path):
    """Popen whose stdout holds only the zone-1 lines of a per-trade file (zone = second-to-last field, exactly '1')."""
    cmd = "zcat %s | LC_ALL=C grep -E ',1,[^,]*$'" % sh_quote(str(path))
    return subprocess.Popen(["bash", "-o", "pipefail", "-c", cmd], stdout=subprocess.PIPE, bufsize=1 << 22)


def sh_quote(s):
    return "'" + s.replace("'", "'\\''") + "'"


def year_of(t):
    return pd.to_datetime(np.asarray(t, dtype=np.int64), unit="s", utc=True).year.to_numpy().astype(np.int16)


def extract(run_id, chunksize=4_000_000):
    """Aggregate the zone-1 trades of one run to (unit, year, week) -> sum R, count. Cached as npz under CACHE."""
    src = ROOT / "runs" / run_id / "tables" / "trades_all_units.csv.gz"
    st = src.stat()
    out = CACHE / ("agg_%s.npz" % run_id)
    meta_p = CACHE / ("agg_%s.json" % run_id)
    if out.exists() and meta_p.exists():
        meta = json.loads(meta_p.read_text())
        if meta.get("size") == st.st_size and meta.get("mtime") == int(st.st_mtime):
            return out, meta
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = zone1_stream(src)
    gid = {}
    parts, n_rows, t_max = [], 0, 0
    reader = pd.read_csv(p.stdout, header=None, names=COLS, usecols=["unit_id", "t_entry", "r_after_commission", "zone"],
                         dtype={"unit_id": str, "t_entry": np.int64, "r_after_commission": np.float64, "zone": np.int64},
                         chunksize=chunksize)
    for ch in reader:
        if (ch["zone"] != 1).any():
            raise SystemExit("%s: a row other than zone 1 passed the filter" % run_id)
        tm = int(ch["t_entry"].max())
        t_max = max(t_max, tm)
        if tm >= END_DISCOVERY:
            raise SystemExit("%s: zone-1 row with a fill after 2018-12-31 (t_entry %d); stopped as the frozen text says" % (run_id, tm))
        codes, uniq = pd.factorize(ch["unit_id"])
        g = np.array([gid.setdefault(u, len(gid)) for u in uniq], dtype=np.int32)
        df = pd.DataFrame({"u": g[codes], "y": year_of(ch["t_entry"]), "w": M.week_index(ch["t_entry"]).astype(np.int32),
                           "s": ch["r_after_commission"].to_numpy(), "n": np.ones(len(ch), dtype=np.int32)})
        parts.append(df.groupby(["u", "y", "w"], sort=False).agg(s=("s", "sum"), n=("n", "sum")).reset_index())
        n_rows += len(ch)
        if len(parts) >= 8:
            parts = [pd.concat(parts, ignore_index=True).groupby(["u", "y", "w"], sort=False).agg(s=("s", "sum"), n=("n", "sum")).reset_index()]
    rc = p.wait()
    if rc not in (0,):
        raise SystemExit("%s: filter pipeline ended with code %d" % (run_id, rc))
    a = pd.concat(parts, ignore_index=True).groupby(["u", "y", "w"]).agg(s=("s", "sum"), n=("n", "sum")).reset_index()
    units = np.empty(len(gid), dtype=object)
    for u, i in gid.items():
        units[i] = u
    np.savez(out, units=units.astype(str), u=a["u"].to_numpy(np.int32), y=a["y"].to_numpy(np.int16), w=a["w"].to_numpy(np.int32),
             s=a["s"].to_numpy(np.float64), n=a["n"].to_numpy(np.int32))
    meta = {"run": run_id, "size": st.st_size, "mtime": int(st.st_mtime), "zone1_rows": int(n_rows), "units": len(gid),
            "agg_rows": int(len(a)), "t_entry_max": t_max, "seconds": round(time.time() - t0, 1), "npz_sha256": sha256(out)}
    meta_p.write_text(json.dumps(meta, indent=1))
    return out, meta


# ------------------------------------------------------------------------------------------------------------------
# stage 2
# ------------------------------------------------------------------------------------------------------------------
def tstat(tot, ss, W):
    """Weekly t of mining.weekly_t from per-unit sums over weeks: mean / sqrt(var / W), var with W - 1; NaN if W < 10 or var <= 1e-12."""
    with np.errstate(all="ignore"):
        mean = tot / W
        var = (ss - W * mean * mean) / (W - 1.0)
        t = mean / np.sqrt(var / W)
    return np.where((W >= M.MIN_WEEKS) & (var > 1e-12), t, np.nan)


def load_tf(tf, sources):
    """All aggregated rows of one bar size with a global unit index; duplicate unit ids kept from the first source."""
    names, frames, seen, dups, per_src = [], [], {}, 0, []
    for (b, lst, rid) in sources:
        if b != tf:
            continue
        z = np.load(CACHE / ("agg_%s.npz" % rid), allow_pickle=False)
        units = z["units"]
        keep_u = np.zeros(len(units), dtype=bool)
        new_idx = np.full(len(units), -1, dtype=np.int64)
        for i, u in enumerate(units):
            if u in seen:
                dups += 1
                continue
            seen[u] = len(names)
            names.append(u)
            new_idx[i] = seen[u]
            keep_u[i] = True
        m = keep_u[z["u"]]
        frames.append(pd.DataFrame({"u": new_idx[z["u"][m]], "y": z["y"][m], "w": z["w"][m], "s": z["s"][m], "n": z["n"][m]}))
        per_src.append({"bar": tf, "list": lst, "run": rid, "units_in_file": int(len(units)), "units_kept": int(keep_u.sum())})
    df = pd.concat(frames, ignore_index=True)
    names = np.array(names, dtype=object)
    chart = np.array(["|".join(u.split("|")[1:3]) for u in names], dtype=object)
    return df, names, chart, dups, per_src


def walk_forward(df, names, chart, min_trades, topk=TOPK_DESC):
    picks, pooled_rows, topk_rows = [], [], []
    for Y in TEST_YEARS:
        L = df[(df["y"] >= Y - LEARN_YEARS) & (df["y"] <= Y - 1)]
        if L.empty:
            continue
        wk = L.groupby(["u", "w"], sort=False).agg(S=("s", "sum"), N=("n", "sum")).reset_index()
        wk["S2"] = wk["S"] * wk["S"]
        pu = wk.groupby("u").agg(tot=("S", "sum"), ss=("S2", "sum"), W=("S", "size"), ntr=("N", "sum")).reset_index()
        pu["t"] = tstat(pu["tot"].to_numpy(), pu["ss"].to_numpy(), pu["W"].to_numpy(np.float64))
        el = pu[(pu["ntr"] >= min_trades) & np.isfinite(pu["t"])].copy()
        if el.empty:
            continue
        T = df[df["y"] == Y]
        tu = T.groupby("u").agg(ts=("s", "sum"), tn=("n", "sum"))
        el = el.join(tu, on="u")
        el["ts"] = el["ts"].fillna(0.0)
        el["tn"] = el["tn"].fillna(0).astype(np.int64)
        el["chart"] = chart[el["u"].to_numpy()]
        el["uid"] = names[el["u"].to_numpy()]
        el["tmean"] = np.where(el["tn"] > 0, el["ts"] / el["tn"].where(el["tn"] > 0, 1), np.nan)
        el = el.sort_values(["chart", "t", "uid"], ascending=[True, False, True], kind="mergesort")
        el["rank"] = el.groupby("chart", sort=False).cumcount()
        base = el.groupby("chart")["tmean"].mean()          # NaN tmean (no test trade) left out by mean()
        nel = el.groupby("chart").size()
        top = el[el["rank"] == 0]
        for r in top.itertuples(index=False):
            b = base.get(r.chart, np.nan)
            picks.append({"chart": r.chart, "year": Y, "units_eligible": int(nel[r.chart]), "pick": r.uid, "learn_t": r.t,
                          "learn_trades": int(r.ntr), "learn_weeks": int(r.W), "test_trades": int(r.tn), "test_sum_r": r.ts,
                          "test_mean_r": r.tmean, "baseline_mean_r": b,
                          "premium": (r.tmean - b) if (r.tn > 0 and np.isfinite(b)) else np.nan})
        sel = T[T["u"].isin(top["u"])]
        pooled_rows.append(sel.assign(year_test=Y)[["u", "y", "w", "s", "n", "year_test"]])
        selk = T[T["u"].isin(el.loc[el["rank"] < topk, "u"])]
        topk_rows.append(selk.assign(year_test=Y)[["u", "y", "w", "s", "n", "year_test"]])
    picks = pd.DataFrame(picks)
    pooled = pd.concat(pooled_rows, ignore_index=True) if pooled_rows else pd.DataFrame(columns=["u", "y", "w", "s", "n", "year_test"])
    topkp = pd.concat(topk_rows, ignore_index=True) if topk_rows else pooled.iloc[0:0]
    return picks, pooled, topkp


def pooled_stats(rows):
    n = int(rows["n"].sum())
    if n == 0:
        return {"trades": 0, "mean_r": np.nan, "weekly_t": np.nan, "weeks": 0, "sum_r": 0.0}
    wk = rows.groupby("w").agg(S=("s", "sum"), N=("n", "sum"))
    wk = wk[wk["N"] > 0]
    t = tstat(np.array([wk["S"].sum()]), np.array([(wk["S"] ** 2).sum()]), np.array([float(len(wk))]))[0]
    return {"trades": n, "mean_r": float(rows["s"].sum() / n), "weekly_t": float(t), "weeks": int(len(wk)), "sum_r": float(rows["s"].sum())}


def summarize(tf, picks, pooled, topkp):
    if picks.empty:
        return {"bar": tf, "chart_years": 0, "works_on_discovery": False}
    ps = pooled_stats(pooled)
    ks = pooled_stats(topkp)
    with_tr = picks[picks["test_trades"] > 0]
    out = {"bar": tf, "chart_years": len(picks), "charts": int(picks["chart"].nunique()) if len(picks) else 0,
           "years": "%d-%d" % (picks["year"].min(), picks["year"].max()) if len(picks) else "",
           "pooled_trades": ps["trades"], "pooled_mean_r": ps["mean_r"], "pooled_weekly_t": ps["weekly_t"], "pooled_weeks": ps["weeks"],
           "picks_with_test_trades": len(with_tr), "picks_made_money": int((picks["test_sum_r"] > 0).sum()),
           "share_made_money_of_picks": float((picks["test_sum_r"] > 0).mean()) if len(picks) else np.nan,
           "share_made_money_of_picks_with_trades": float((with_tr["test_sum_r"] > 0).mean()) if len(with_tr) else np.nan,
           "mean_premium": float(picks["premium"].mean()) if picks["premium"].notna().any() else np.nan,
           "premium_count": int(picks["premium"].notna().sum()),
           "mean_baseline_mean_r": float(picks["baseline_mean_r"].mean()),
           "bar_mean_r_above_0": bool(ps["mean_r"] > 0) if ps["trades"] else False,
           "bar_weekly_t_at_least": BAR_T,
           "works_on_discovery": bool(ps["trades"] > 0 and ps["mean_r"] > 0 and np.isfinite(ps["weekly_t"]) and ps["weekly_t"] >= BAR_T),
           "desc_top%d_trades" % TOPK_DESC: ks["trades"], "desc_top%d_mean_r" % TOPK_DESC: ks["mean_r"],
           "desc_top%d_weekly_t" % TOPK_DESC: ks["weekly_t"]}
    return out


# ------------------------------------------------------------------------------------------------------------------
# self-check against mining.weekly_t_events on raw zone-1 trades (small daily run)
# ------------------------------------------------------------------------------------------------------------------
def self_check(run_id="P3-0201", n_units=200, seed=7):
    src = ROOT / "runs" / run_id / "tables" / "trades_all_units.csv.gz"
    p = zone1_stream(src)
    raw = pd.read_csv(p.stdout, header=None, names=COLS, usecols=["unit_id", "t_entry", "r_after_commission", "zone"])
    p.wait()
    assert (raw["zone"] == 1).all() and raw["t_entry"].max() < END_DISCOVERY
    z = np.load(CACHE / ("agg_%s.npz" % run_id))
    units = z["units"]
    df = pd.DataFrame({"u": z["u"], "y": z["y"], "w": z["w"], "s": z["s"], "n": z["n"]})
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(units), size=min(n_units, len(units)), replace=False)
    raw["y"] = year_of(raw["t_entry"])
    worst, compared, nan_agree = 0.0, 0, 0
    for i in pick:
        rr = raw[raw["unit_id"] == units[i]]
        for Y in (2005, 2010, 2016):
            w_raw = rr[(rr["y"] >= Y - 3) & (rr["y"] <= Y - 1)]
            t_ref, W_ref, _ = M.weekly_t_events(M.week_index(w_raw["t_entry"]), w_raw["r_after_commission"]) if len(w_raw) else (np.nan, 0, np.nan)
            L = df[(df["u"] == i) & (df["y"] >= Y - 3) & (df["y"] <= Y - 1)]
            wk = L.groupby("w")["s"].sum()
            t_me = tstat(np.array([wk.sum()]), np.array([(wk ** 2).sum()]), np.array([float(len(wk))]))[0] if len(wk) else np.nan
            if np.isnan(t_ref) and np.isnan(t_me):
                nan_agree += 1
                continue
            if np.isnan(t_ref) != np.isnan(t_me) or int(W_ref) != len(wk) or int(L["n"].sum()) != len(w_raw):
                raise SystemExit("self-check: unit %s year %d differs (%s vs %s)" % (units[i], Y, t_ref, t_me))
            worst = max(worst, abs(t_ref - t_me))
            compared += 1
    if worst > 1e-9:
        raise SystemExit("self-check: largest weekly-t difference %g" % worst)
    return {"units": len(pick), "unit_years_compared": compared, "both_undefined": nan_agree, "largest_abs_diff": worst,
            "zone1_rows_raw": int(len(raw)), "zone1_rows_agg": int(df["n"].sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    if sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tab = HERE / "tables"
    outs = []
    try:
        metas = []
        for (_, lst, rid) in SOURCES:
            _, meta = extract(rid)
            metas.append(dict(meta, list=lst))
            print("extracted", rid, meta["zone1_rows"], meta["seconds"], flush=True)
        chk = self_check()
        print("self-check", chk, flush=True)
        if a.check_only:
            runlog.finish_run(run, [], "ok", notes={"check_only": True, "self_check": chk, "extract": metas})
            return
        summ, src_rows, dup_rows = [], [], []
        footer = runlog.figure_footer(run.run_id, dh, "zone 1 (discovery, fills up to 2018-12-31) of stored per-trade files; no candle read; WF01-SELECT sha %s" % FROZEN_SHA[:16])
        for tf in ("D1", "H4", "H1"):
            df, names, chart, dups, per_src = load_tf(tf, SOURCES)
            src_rows += per_src
            dup_rows.append({"bar": tf, "duplicate_unit_ids_dropped": dups, "units": len(names), "charts": int(len(set(chart)))})
            picks, pooled, topkp = walk_forward(df, names, chart, MIN_TRADES[tf])
            summ.append(summarize(tf, picks, pooled, topkp))
            p_out = tab / ("wf01_picks_%s_%s.csv" % (run.run_id, tf))
            with open(p_out, "w", encoding="utf-8") as fh:
                fh.write("# " + footer + "\n")
                picks.to_csv(fh, index=False)
            outs.append(str(p_out))
            # per test year, pooled picks
            yr = []
            for Y, g in pooled.groupby("year_test"):
                st = pooled_stats(g)
                pk = picks[picks["year"] == Y]
                yr.append({"bar": tf, "year": Y, "picks": len(pk), "trades": st["trades"], "mean_r": st["mean_r"], "sum_r": st["sum_r"],
                           "mean_premium": float(pk["premium"].mean()) if pk["premium"].notna().any() else np.nan})
            y_out = tab / ("wf01_years_%s_%s.csv" % (run.run_id, tf))
            with open(y_out, "w", encoding="utf-8") as fh:
                fh.write("# " + footer + "\n")
                pd.DataFrame(yr).to_csv(fh, index=False)
            outs.append(str(y_out))
            print(tf, json.dumps(summ[-1], default=float), flush=True)
            del df, pooled, topkp
        s_out = tab / ("wf01_summary_%s.csv" % run.run_id)
        with open(s_out, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(summ).to_csv(fh, index=False)
        outs.append(str(s_out))
        i_out = tab / ("wf01_inputs_%s.csv" % run.run_id)
        with open(i_out, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(src_rows).merge(pd.DataFrame(metas).rename(columns={"run": "run"})[["run", "zone1_rows", "agg_rows", "t_entry_max", "npz_sha256"]],
                                         on="run").to_csv(fh, index=False)
            pd.DataFrame(dup_rows).to_csv(fh, index=False)
        outs.append(str(i_out))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": False, "frozen_sha256": FROZEN_SHA, "self_check": chk,
                                                   "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(pd.DataFrame(summ).T.to_string())
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
