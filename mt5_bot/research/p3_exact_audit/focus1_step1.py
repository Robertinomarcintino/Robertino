# -*- coding: utf-8 -*-
"""FOCUS-1 step 1 (frozen text `library/exact/FOCUS1.md`, D-177): per bar size, filters chosen over all focus charts and the
setup chosen per chart in each 36-month learning window, judged on the next calendar year, 2001 to 2018; then the last
window's choice (2016-2018) and the finalist rule.

Reads ONLY zone-1 rows of the discovery runs' per-trade files (fills up to 2018-12-31) and discovery candles. The net R of a
trade = r_after_commission minus the financing estimate of the runner's own function (focus1_lib). No new unit.

Usage: python -m research.p3_exact_audit.focus1_step1 --bar H4 --runs P3-a,P3-b [--bar H1 --runs P3-c,P3-d]"""
import argparse
import itertools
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
from research.common import runlog                          # noqa: E402
from research.p3_exact import data as DATA                   # noqa: E402
from research.p3_exact import kernel as K                    # noqa: E402
from research.p3_exact_audit import edge1_conditions as E1   # noqa: E402
from research.p3_exact_audit import focus1_lib as FL         # noqa: E402
from research.p3_exact_audit import wf01_select as W1        # noqa: E402
from research.p3_search import mining as M                   # noqa: E402

SCRIPT = "research/p3_exact_audit/focus1_step1.py"
FROZEN = ROOT / "library" / "exact" / "FOCUS1.md"
FROZEN_SHA = "620f99cee226575f3c9e12b05c531084c049321b4a1f347c3e8e8edb822012a7"
CACHE = Path(os.environ.get("FOCUS1_CACHE", "/home/user/focus1_cache"))
BAR_T = 2.84
MIN_FILTER_TRADES = 1000
MIN_UNIT_TRADES = 60
FINALIST_MIN_LEARN_TRADES = 200
MAX_FINALISTS = 30
LAST_WINDOW_Y = 2019                      # the window 2016-01-01 to 2018-12-31; its test year is never read
HOURS = {"H1": ["H00-05", "H06-11", "H12-17", "H18-23"], "H4": ["H00", "H04", "H08", "H12", "H16", "H20"]}
VOL = ["LOW", "MID", "HIGH"]
COLS = W1.COLS


# ------------------------------------------------------------------------------------------------------------------
# trades
# ------------------------------------------------------------------------------------------------------------------
def extract(run_id, chunksize=4_000_000):
    src = ROOT / "runs" / run_id / "tables" / "trades_all_units.csv.gz"
    st = src.stat()
    out = CACHE / ("trades_%s.npz" % run_id)
    meta_p = CACHE / ("trades_%s.json" % run_id)
    if out.exists() and meta_p.exists():
        meta = json.loads(meta_p.read_text())
        if meta.get("size") == st.st_size and meta.get("mtime") == int(st.st_mtime):
            return meta
    CACHE.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    p = W1.zone1_stream(src)
    gid, parts, rows = {}, [], 0
    reader = pd.read_csv(p.stdout, header=None, names=COLS,
                         usecols=["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "stop_distance", "r_after_commission", "exit_reason", "zone"],
                         dtype={"unit_id": str, "t_signal": np.int64, "t_entry": np.int64, "t_exit": np.int64, "side": np.int8, "fill": np.float64,
                                "stop_distance": np.float64, "r_after_commission": np.float64, "exit_reason": str, "zone": np.int64}, chunksize=chunksize)
    for ch in reader:
        if (ch["zone"] != 1).any():
            raise SystemExit("%s: a row other than zone 1 passed the filter" % run_id)
        if int(ch["t_entry"].max()) >= W1.END_DISCOVERY:
            raise SystemExit("%s: a fill after 2018-12-31; stopped as the frozen text says" % run_id)
        codes, uniq = pd.factorize(ch["unit_id"])
        g = np.array([gid.setdefault(u, len(gid)) for u in uniq], dtype=np.int32)
        rc = np.array([FL.CODE_OF[x] for x in ch["exit_reason"]], dtype=np.int8)
        parts.append({"u": g[codes], "ts": ch["t_signal"].to_numpy(), "te": ch["t_entry"].to_numpy(), "tx": ch["t_exit"].to_numpy(),
                      "side": ch["side"].to_numpy(), "fill": ch["fill"].to_numpy(), "dist": ch["stop_distance"].to_numpy(),
                      "r": ch["r_after_commission"].to_numpy(), "rc": rc})
        rows += len(ch)
    if p.wait() != 0:
        raise SystemExit("%s: filter pipeline failed" % run_id)
    units = np.empty(len(gid), dtype=object)
    for u, i in gid.items():
        units[i] = u
    cat = {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}
    np.savez(out, units=units.astype(str), **cat)
    meta = {"run": run_id, "size": st.st_size, "mtime": int(st.st_mtime), "zone1_rows": rows, "units": len(gid),
            "seconds": round(time.time() - t0, 1), "npz_sha256": W1.sha256(out)}
    meta_p.write_text(json.dumps(meta, indent=1))
    return meta


def load_bar(tf, run_ids):
    names, parts, seen = [], [], {}
    for rid in run_ids:
        z = np.load(CACHE / ("trades_%s.npz" % rid))
        units = z["units"]
        idx = np.empty(len(units), dtype=np.int32)
        for i, u in enumerate(units):
            if u in seen:
                raise SystemExit("unit id in two runs: %s" % u)
            if u.split("|")[2] != tf:
                raise SystemExit("unit of another bar size in %s: %s" % (rid, u))
            seen[u] = len(names)
            names.append(u)
            idx[i] = seen[u]
        parts.append({k: (idx[z["u"]] if k == "u" else z[k]) for k in ("u", "ts", "te", "tx", "side", "fill", "dist", "r", "rc")})
    cat = {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}
    names = np.array(names, dtype=object)
    sym = np.array([u.split("|")[1] for u in names], dtype=object)
    return cat, names, sym


def enrich(tf, cat, names, sym):
    """Per trade: net R with financing, trend bucket (1 = larger-size close above its EMA(50)), volatility bucket, hour bucket."""
    n = len(cat["r"])
    if (cat["side"] != 1).any():
        raise SystemExit("a sell trade in a buys-only list")
    net = np.full(n, np.nan)
    tb = np.zeros(n, np.int8)
    vb = np.full(n, -1, np.int8)
    hb = np.full(n, -1, np.int8)
    scode, snames = pd.factorize(sym, sort=True)
    tcode = scode.astype(np.int16)[cat["u"]]
    order = np.argsort(tcode, kind="stable")
    codes, starts = np.unique(tcode[order], return_index=True)
    ends = np.r_[starts[1:], n]
    info = []
    for sc, a, b in zip(codes, starts, ends):
        s = snames[sc]
        ii = order[a:b]
        chart = DATA.prepare(s, tf, "discovery")
        rnames = np.array([K.REASONS.get(i, "") for i in range(max(K.REASONS) + 1)], dtype=object)
        fin = FL.fin_from_trades(chart, cat["ts"][ii], cat["tx"][ii], cat["side"][ii], cat["fill"][ii], cat["dist"][ii], rnames[cat["rc"][ii]], tf)
        net[ii] = FL.net_with_financing(cat["r"][ii], fin)
        t, cd = E1.chart_conditions(s, tf)
        k = np.minimum(np.searchsorted(t, cat["ts"][ii]), len(t) - 1)
        found = t[k] == cat["ts"][ii]
        if not found.all():
            raise SystemExit("%s %s: signal candles not among the discovery candles" % (s, tf))
        tb[ii] = np.where(np.isfinite(cd["s1"][k]) & (cd["s1"][k] > 0), 1, 0)
        rk = cd["rank"][k]
        vb[ii] = np.where(np.isfinite(rk), np.where(rk < 1 / 3, 0, np.where(rk > 2 / 3, 2, 1)), -1)
        hr = cd["hour"][k]
        hb[ii] = (hr // 6) if tf == "H1" else np.where(hr % 4 == 0, hr // 4, -1)
        info.append({"bar": tf, "market": s, "trades": int(len(ii)), "financing_missing": int((~np.isfinite(fin)).sum()),
                     "financing_mean_r": float(np.nanmean(fin)) if np.isfinite(fin).any() else np.nan,
                     "net_mean_r_all_years": float(net[ii].mean())})
        print("  %s %s: %d trades, financing mean %.4f R" % (tf, s, len(ii), info[-1]["financing_mean_r"]), flush=True)
    return net, tb, vb, hb, pd.DataFrame(info)


# ------------------------------------------------------------------------------------------------------------------
# filters and the per-chart choice
# ------------------------------------------------------------------------------------------------------------------
def combos(tf):
    """(trend, vol, hour) with None = no filter; the order is the order of the frozen text (no filter first)."""
    return list(itertools.product([None, 1], [None, 0, 1, 2], [None] + list(range(len(HOURS[tf])))))


def combo_label(tf, c):
    tr, vo, ho = c
    return "trend %s / vol %s / hours %s" % ("ABOVE" if tr else "any", VOL[vo] if vo is not None else "any", HOURS[tf][ho] if ho is not None else "any")


def combo_mask(c, tb, vb, hb):
    m = np.ones(len(tb), bool)
    if c[0] is not None:
        m &= tb == c[0]
    if c[1] is not None:
        m &= vb == c[1]
    if c[2] is not None:
        m &= hb == c[2]
    return m


def choose_filter(tf, cells, Y):
    """cells: sums per (y, w, tb, vb, hb). The combination with the highest pooled learning-window weekly score (>= 1,000 trades)."""
    L = cells[(cells["y"] >= Y - W1.LEARN_YEARS) & (cells["y"] <= Y - 1)]
    best = None
    rows = []
    for c in combos(tf):
        m = np.ones(len(L), bool)
        if c[0] is not None:
            m &= L["tb"].to_numpy() == c[0]
        if c[1] is not None:
            m &= L["vb"].to_numpy() == c[1]
        if c[2] is not None:
            m &= L["hb"].to_numpy() == c[2]
        sub = L[m]
        n = int(sub["n"].sum())
        wk = sub.groupby("w")["s"].sum()
        t = W1.tstat(np.array([wk.sum()]), np.array([(wk ** 2).sum()]), np.array([float(len(wk))]))[0] if len(wk) else np.nan
        rows.append((c, n, t))
        if n >= MIN_FILTER_TRADES and np.isfinite(t) and (best is None or t > best[2]):
            best = (c, n, t)
    return best, rows


def choose_units(df_chart, Y, topk=5):
    """df_chart: filtered trades of one chart with u, y, w, net. Returns the eligible units ranked (best first)."""
    L = df_chart[(df_chart["y"] >= Y - W1.LEARN_YEARS) & (df_chart["y"] <= Y - 1)]
    if L.empty:
        return pd.DataFrame()
    wk = L.groupby(["u", "w"], sort=False)["net"].agg(["sum", "size"]).reset_index()
    wk["s2"] = wk["sum"] ** 2
    pu = wk.groupby("u").agg(tot=("sum", "sum"), ss=("s2", "sum"), W=("sum", "size"), ntr=("size", "sum"))
    pu["t"] = W1.tstat(pu["tot"].to_numpy(), pu["ss"].to_numpy(), pu["W"].to_numpy(np.float64))
    yr = L.groupby(["u", "y"])["net"].agg(["sum", "size"]).reset_index()
    ok_years = yr[(yr["size"] > 0) & (yr["sum"] > 0)].groupby("u")["y"].nunique()
    pu["years_pos"] = ok_years.reindex(pu.index).fillna(0).astype(int)
    el = pu[(pu["ntr"] >= MIN_UNIT_TRADES) & np.isfinite(pu["t"]) & (pu["years_pos"] == W1.LEARN_YEARS)].copy()
    return el


def walk(tf, df, names, cells, use_filters=True):
    """The walk-forward of step 1. df: per trade u, chart, y, w, net, tb, vb, hb. Returns picks, test rows (pooled), top-5 rows."""
    picks, test_rows, top5_rows = [], [], []
    charts = sorted(df["chart"].unique())
    for Y in W1.TEST_YEARS + [LAST_WINDOW_Y]:
        if use_filters:
            best, _ = choose_filter(tf, cells, Y)
            if best is None:
                continue
            c = best[0]
        else:
            c, best = (None, None, None), None
        m = combo_mask(c, df["tb"].to_numpy(), df["vb"].to_numpy(), df["hb"].to_numpy())
        dff = df[m]
        for ch in charts:
            dc = dff[dff["chart"] == ch]
            el = choose_units(dc, Y)
            if el.empty:
                continue
            el = el.assign(uid=names[el.index.to_numpy()]).sort_values(["t", "uid"], ascending=[False, True], kind="mergesort")
            top = el.iloc[0]
            u = int(el.index[0])
            rec = {"bar": tf, "chart": ch, "year": Y, "filters": combo_label(tf, c), "filter_learn_t": best[2] if best else np.nan,
                   "units_eligible": len(el), "pick": top["uid"], "learn_t": float(top["t"]), "learn_trades": int(top["ntr"])}
            if Y != LAST_WINDOW_Y:
                T = dc[(dc["y"] == Y) & (dc["u"] == u)]
                rec.update({"test_trades": int(len(T)), "test_mean_r": float(T["net"].mean()) if len(T) else np.nan, "test_sum_r": float(T["net"].sum())})
                test_rows.append(T[["w", "net"]].rename(columns={"net": "s"}).assign(n=1, chart=ch, year=Y))
                k5 = el.index[:5].to_numpy()
                T5 = dc[(dc["y"] == Y) & dc["u"].isin(k5)]
                top5_rows.append(T5[["w", "net"]].rename(columns={"net": "s"}).assign(n=1))
            picks.append(rec)
    picks = pd.DataFrame(picks)
    tr = pd.concat(test_rows, ignore_index=True) if test_rows else pd.DataFrame(columns=["w", "s", "n", "chart", "year"])
    t5 = pd.concat(top5_rows, ignore_index=True) if top5_rows else pd.DataFrame(columns=["w", "s", "n"])
    return picks, tr, t5


def finalists(picks, test_rows):
    last = picks[picks["year"] == LAST_WINDOW_Y]
    per_chart = []
    for ch, g in test_rows.groupby("chart"):
        st = W1.pooled_stats(g)
        per_chart.append({"chart": ch, "wf_trades": st["trades"], "wf_mean_r": st["mean_r"], "wf_weekly_t": st["weekly_t"], "wf_sum_r": st["sum_r"]})
    pc = pd.DataFrame(per_chart)
    if pc.empty or last.empty:
        return pd.DataFrame(), pc
    f = last.merge(pc, on="chart", how="left")
    f["eligible"] = (f["wf_mean_r"] > 0) & (f["learn_trades"] >= FINALIST_MIN_LEARN_TRADES)
    f = f.sort_values(["eligible", "wf_weekly_t"], ascending=[False, False], kind="mergesort")
    f["finalist"] = False
    idx = f.index[f["eligible"]][:MAX_FINALISTS]
    f.loc[idx, "finalist"] = True
    return f, pc


def run_bar(tf, run_ids):
    metas = [extract(r) for r in run_ids]
    cat, names, sym = load_bar(tf, run_ids)
    net, tb, vb, hb, finfo = enrich(tf, cat, names, sym)
    ccode, cnames = pd.factorize(sym, sort=True)
    df = pd.DataFrame({"u": cat["u"], "chart": ccode.astype(np.int16)[cat["u"]], "y": W1.year_of(cat["te"]), "w": M.week_index(cat["te"]).astype(np.int32),
                       "net": net, "tb": tb, "vb": vb, "hb": hb})
    cells = df.groupby(["y", "w", "tb", "vb", "hb"]).agg(s=("net", "sum"), n=("net", "size")).reset_index()
    picks, tr, t5 = walk(tf, df, names, cells, use_filters=True)
    picks0, tr0, _ = walk(tf, df, names, cells, use_filters=False)
    for fr in (picks, picks0, tr, tr0):
        if len(fr):
            fr["chart"] = np.asarray(cnames, dtype=object)[fr["chart"].to_numpy(np.int64)]
    s, s5, s0 = W1.pooled_stats(tr), W1.pooled_stats(t5), W1.pooled_stats(tr0)
    fin, pc = finalists(picks, tr)
    row = {"bar": tf, "charts": int(df["chart"].nunique()), "units": len(names), "trades": int(len(df)),
           "test_trades": s["trades"], "test_mean_r": s["mean_r"], "test_weekly_t": s["weekly_t"], "test_weeks": s["weeks"],
           "chart_years": int((picks["year"] != LAST_WINDOW_Y).sum()), "chart_years_made_money": int(((picks["year"] != LAST_WINDOW_Y) & (picks["test_sum_r"] > 0)).sum()),
           "bar_weekly_t_at_least": BAR_T, "works": bool(s["trades"] > 0 and s["mean_r"] > 0 and np.isfinite(s["weekly_t"]) and s["weekly_t"] >= BAR_T),
           "desc_top5_mean_r": s5["mean_r"], "desc_top5_weekly_t": s5["weekly_t"], "desc_nofilter_mean_r": s0["mean_r"], "desc_nofilter_weekly_t": s0["weekly_t"],
           "desc_all_trades_net_mean_r": float(np.nanmean(net)), "finalists": int(fin["finalist"].sum()) if len(fin) else 0}
    return row, {"picks": picks, "picks_nofilter": picks0, "finalists": fin, "charts": pc, "financing": finfo}, metas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bar", action="append", required=True)
    ap.add_argument("--runs", action="append", required=True)
    a = ap.parse_args()
    if len(a.bar) != len(a.runs):
        raise SystemExit("give --runs once per --bar")
    if W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tab = HERE / "tables"
    outs = []
    try:
        footer = runlog.figure_footer(run.run_id, dh, "zone-1 trades of FOCUS-1 discovery runs and discovery candles (up to 2018-12-31); net R with financing; FOCUS1 sha %s" % FROZEN_SHA[:16])
        rows, metas_all = [], []
        for tf, runs in zip(a.bar, a.runs):
            row, tables, metas = run_bar(tf, runs.split(","))
            rows.append(row)
            metas_all += metas
            for k, fr in tables.items():
                p = tab / ("focus1_%s_%s_%s.csv" % (k, run.run_id, tf))
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write("# " + footer + "\n")
                    fr.to_csv(fh, index=False)
                outs.append(str(p))
            print(json.dumps(row, default=float), flush=True)
        p = tab / ("focus1_summary_%s.csv" % run.run_id)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(rows).to_csv(fh, index=False)
            pd.DataFrame(metas_all).to_csv(fh, index=False)
        outs.append(str(p))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": "discovery only", "frozen_sha256": FROZEN_SHA, "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(pd.DataFrame(rows).T.to_string())
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
