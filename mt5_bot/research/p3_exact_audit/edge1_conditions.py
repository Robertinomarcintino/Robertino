# -*- coding: utf-8 -*-
"""EDGE-1 stage A (frozen text `library/exact/EDGE1-CONDITIONS.md`, D-175): do five market conditions at the close of the
signal candle make the setups' trades better? Walk-forward 2001 to 2018 inside the discovery period, all setups pooled.

Reads ONLY zone-1 rows of the stored per-trade files (the WF01 text filter) and only DISCOVERY candles
(research.p3_exact.data.prepare(..., "discovery")). Stops if a kept row has a fill after 2018-12-31. No new unit simulated.

Usage: python -m research.p3_exact_audit.edge1_conditions"""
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
from research.common import runlog                         # noqa: E402
from research.p3_exact import data as DATA                  # noqa: E402
from research.p3_exact_audit import wf01_select as W1       # noqa: E402
from research.p3_search import mining as M                  # noqa: E402
from research.p3_videoset_d import pine_ta as PT            # noqa: E402

SCRIPT = "research/p3_exact_audit/edge1_conditions.py"
FROZEN = ROOT / "library" / "exact" / "EDGE1-CONDITIONS.md"
FROZEN_SHA = "bf3028ebd71303e63073511ae0bc26ef4891dc463e6564bc733f207a0586be7e"
CACHE = Path(os.environ.get("EDGE1_CACHE", "/home/user/edge1_cache"))
BAR_T = 2.80
MIN_BUCKET_TRADES = 1000
TF_SEC = {"H1": 3600, "H4": 14400, "D1": 86400}
HTF_OF = {"H1": "H4", "H4": "D1", "D1": "W1"}
CONDS = {"C1": ["WITH", "AGAINST"], "C2": ["WITH", "AGAINST"], "C3": ["LOW", "MID", "HIGH"],
         "C4H1": ["H00-05", "H06-11", "H12-17", "H18-23"], "C4H4": ["H00", "H04", "H08", "H12", "H16", "H20"],
         "C5": ["LOW", "MID", "HIGH"]}
TESTS = [(tf, c) for tf in ("D1", "H4", "H1") for c in ("C1", "C2", "C3", "C4", "C5") if not (c == "C4" and tf == "D1")]


# ------------------------------------------------------------------------------------------------------------------
# per-trade extraction (zone-1 rows only)
# ------------------------------------------------------------------------------------------------------------------
def extract_trades(run_id, chunksize=4_000_000):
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
    gid, U, TS, TE, SD, R = {}, [], [], [], [], []
    rows = 0
    reader = pd.read_csv(p.stdout, header=None, names=W1.COLS, usecols=["unit_id", "t_signal", "t_entry", "side", "r_after_commission", "zone"],
                         dtype={"unit_id": str, "t_signal": np.int64, "t_entry": np.int64, "side": np.int8, "r_after_commission": np.float64, "zone": np.int64},
                         chunksize=chunksize)
    for ch in reader:
        if (ch["zone"] != 1).any():
            raise SystemExit("%s: a row other than zone 1 passed the filter" % run_id)
        if int(ch["t_entry"].max()) >= W1.END_DISCOVERY:
            raise SystemExit("%s: zone-1 row with a fill after 2018-12-31; stopped as the frozen text says" % run_id)
        codes, uniq = pd.factorize(ch["unit_id"])
        g = np.array([gid.setdefault(u, len(gid)) for u in uniq], dtype=np.int32)
        U.append(g[codes]); TS.append(ch["t_signal"].to_numpy()); TE.append(ch["t_entry"].to_numpy())
        SD.append(ch["side"].to_numpy()); R.append(ch["r_after_commission"].to_numpy(np.float32))
        rows += len(ch)
    if p.wait() != 0:
        raise SystemExit("%s: filter pipeline failed" % run_id)
    units = np.empty(len(gid), dtype=object)
    for u, i in gid.items():
        units[i] = u
    np.savez(out, units=units.astype(str), u=np.concatenate(U), ts=np.concatenate(TS), te=np.concatenate(TE), side=np.concatenate(SD), r=np.concatenate(R))
    meta = {"run": run_id, "size": st.st_size, "mtime": int(st.st_mtime), "zone1_rows": rows, "units": len(gid),
            "seconds": round(time.time() - t0, 1), "npz_sha256": W1.sha256(out)}
    meta_p.write_text(json.dumps(meta, indent=1))
    return meta


def load_bar_size(tf):
    """All zone-1 trades of one bar size: arrays u (global), ts, te, side, r and per-unit chart symbol."""
    names, parts, seen = [], [], {}
    for (b, _, rid) in W1.SOURCES:
        if b != tf:
            continue
        z = np.load(CACHE / ("trades_%s.npz" % rid))
        units = z["units"]
        idx = np.empty(len(units), dtype=np.int32)
        for i, u in enumerate(units):
            if u in seen:
                raise SystemExit("unit id in two lists: %s" % u)
            seen[u] = len(names)
            names.append(u)
            idx[i] = seen[u]
        parts.append({"u": idx[z["u"]], "ts": z["ts"], "te": z["te"], "side": z["side"], "r": z["r"]})
    cat = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    sym = np.array([u.split("|")[1] for u in names], dtype=object)
    return cat, sym


# ------------------------------------------------------------------------------------------------------------------
# conditions on the discovery candles
# ------------------------------------------------------------------------------------------------------------------
def atr_rank_share(atr, win=250):
    """Share of the other win-1 ATR values of the window ending at bar i that are below the value of bar i; NaN unless all win values exist."""
    n = len(atr)
    out = np.full(n, np.nan)
    if n < win:
        return out
    sw = np.lib.stride_tricks.sliding_window_view(atr, win)            # row k = bars k .. k+win-1, ends at bar k+win-1
    cur = sw[:, -1][:, None]
    ok = np.isfinite(sw).all(axis=1)
    below = (sw[:, :-1] < cur).sum(axis=1) / float(win - 1)
    out[win - 1:] = np.where(ok, below, np.nan)
    return out


def weekly_from_daily(t, c):
    wk = M.week_index(t)
    last = np.r_[wk[1:] != wk[:-1], True]
    return wk[last], c[last]


def chart_conditions(sym, tf):
    """Per candle of the chart's discovery candles: trend sign of the larger bar size (C1), of EMA(200) (C2), ATR rank share (C3),
    server hour of the open (C4), spread in R (C5). Returns (t, dict of arrays) or None when the chart has no discovery candles."""
    ch = DATA.prepare(sym, tf, "discovery")
    t = np.asarray(ch.t, np.int64)
    c = np.asarray(ch.c, np.float64)
    atr = PT.atr(ch.h, ch.l, ch.c, 14)
    e200 = PT.ema(c, 200)
    s2 = np.where(np.isfinite(e200), np.sign(c - e200), np.nan)
    rank = atr_rank_share(np.asarray(atr, np.float64))
    sp_close = np.asarray(ch.close_costs(False)[0], np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        spread_r = sp_close / (1.5 * atr)
    hour = (t // 3600) % 24
    # C1: larger bar size
    s1 = np.full(len(t), np.nan)
    htf = HTF_OF[tf]
    if htf == "W1":
        wk_end, wc = weekly_from_daily(t, c)
        we = PT.ema(wc, 50)
        ws = np.where(np.isfinite(we), np.sign(wc - we), np.nan)
        wk = M.week_index(t)
        j = np.searchsorted(wk_end, wk, side="left") - 1                # last week that ended before the week of the candle
        okj = j >= 0
        s1[okj] = ws[j[okj]]
    else:
        try:
            hc = DATA.prepare(sym, htf, "discovery")
        except Exception as e:                                          # no larger bar size for this instrument: undefined
            print("no %s candles for %s: %s" % (htf, sym, e), flush=True)
            hc = None
        if hc is not None:
            ht = np.asarray(hc.t, np.int64)
            hcl = np.asarray(hc.c, np.float64)
            he = PT.ema(hcl, 50)
            hs = np.where(np.isfinite(he), np.sign(hcl - he), np.nan)
            j = np.searchsorted(ht + TF_SEC[htf], t + TF_SEC[tf], side="right") - 1   # last larger candle whose end <= close of this candle
            okj = j >= 0
            s1[okj] = hs[j[okj]]
    return t, {"s1": s1, "s2": s2, "rank": rank, "hour": hour, "spread_r": spread_r}


def buckets_for(tf, cat, sym):
    """Bucket code per trade for each condition (-1 = undefined)."""
    n = len(cat["r"])
    scode, snames = pd.factorize(sym, sort=True)
    tcode = scode.astype(np.int16)[cat["u"]]
    out = {k: np.full(n, -1, np.int8) for k in ("C1", "C2", "C3", "C4", "C5")}
    info = {"trades": n, "signal_not_found": 0}
    order = np.argsort(tcode, kind="stable")
    codes, starts = np.unique(tcode[order], return_index=True)
    ends = np.r_[starts[1:], n]
    for sc, a, b in zip(codes, starts, ends):
        s = snames[sc]
        ii = order[a:b]
        t, cd = chart_conditions(s, tf)
        k = np.searchsorted(t, cat["ts"][ii])
        k = np.minimum(k, len(t) - 1)
        found = t[k] == cat["ts"][ii]
        info["signal_not_found"] += int((~found).sum())
        side = cat["side"][ii].astype(np.float64)
        for cname, key in (("C1", "s1"), ("C2", "s2")):
            v = cd[key][k]
            b_ = np.where(np.isfinite(v) & (v != 0) & found, np.where(v * side > 0, 0, 1), -1)
            out[cname][ii] = b_
        rk = cd["rank"][k]
        out["C3"][ii] = np.where(np.isfinite(rk) & found, np.where(rk < 1 / 3, 0, np.where(rk > 2 / 3, 2, 1)), -1)
        hr = cd["hour"][k]
        if tf == "H1":
            out["C4"][ii] = np.where(found, hr // 6, -1)
        elif tf == "H4":
            out["C4"][ii] = np.where(found & (hr % 4 == 0), hr // 4, -1)
        sr = cd["spread_r"][k]
        out["C5"][ii] = np.where(np.isfinite(sr) & found, np.where(sr < 0.02, 0, np.where(sr > 0.05, 2, 1)), -1)
        print("  %s %s: %d trades, %d not found" % (tf, s, len(ii), int((~found).sum())), flush=True)
    return out, info


# ------------------------------------------------------------------------------------------------------------------
# stage A walk-forward
# ------------------------------------------------------------------------------------------------------------------
def walk_forward_condition(year, week, bucket, r, n_buckets, min_trades=MIN_BUCKET_TRADES):
    df = pd.DataFrame({"y": year, "w": week, "b": bucket, "s": r.astype(np.float64), "n": 1})
    allw = df.groupby(["y", "w"]).agg(s=("s", "sum"), n=("n", "sum")).reset_index()
    d = df[df["b"] >= 0].groupby(["y", "w", "b"]).agg(s=("s", "sum"), n=("n", "sum")).reset_index()
    choices, kept, base = [], [], []
    for Y in W1.TEST_YEARS:
        L = d[(d["y"] >= Y - W1.LEARN_YEARS) & (d["y"] <= Y - 1)]
        if L.empty:
            continue
        wk = L.groupby(["b", "w"]).agg(S=("s", "sum"), N=("n", "sum")).reset_index()
        wk["S2"] = wk["S"] ** 2
        pb = wk.groupby("b").agg(tot=("S", "sum"), ss=("S2", "sum"), W=("S", "size"), ntr=("N", "sum")).reset_index()
        pb["t"] = W1.tstat(pb["tot"].to_numpy(), pb["ss"].to_numpy(), pb["W"].to_numpy(np.float64))
        el = pb[(pb["ntr"] >= min_trades) & np.isfinite(pb["t"])].sort_values(["t", "b"], ascending=[False, True], kind="mergesort")
        if el.empty:
            continue
        bsel = int(el.iloc[0]["b"])
        T = d[(d["y"] == Y) & (d["b"] == bsel)]
        A = allw[allw["y"] == Y]
        choices.append({"year": Y, "bucket": bsel, "learn_t": float(el.iloc[0]["t"]), "learn_trades": int(el.iloc[0]["ntr"]),
                        "learn_t_by_bucket": json.dumps({int(r_.b): round(float(r_.t), 3) for r_ in pb.itertuples()}),
                        "test_trades": int(T["n"].sum()), "test_mean_r": float(T["s"].sum() / T["n"].sum()) if T["n"].sum() else np.nan,
                        "all_trades": int(A["n"].sum()), "all_mean_r": float(A["s"].sum() / A["n"].sum()) if A["n"].sum() else np.nan})
        kept.append(T[["w", "s", "n"]])
        base.append(A[["w", "s", "n"]])
    ch = pd.DataFrame(choices)
    k = W1.pooled_stats(pd.concat(kept, ignore_index=True)) if kept else {"trades": 0, "mean_r": np.nan, "weekly_t": np.nan, "weeks": 0}
    b = W1.pooled_stats(pd.concat(base, ignore_index=True)) if base else {"trades": 0, "mean_r": np.nan, "weekly_t": np.nan, "weeks": 0}
    return ch, k, b


def main():
    if W1.sha256(FROZEN) != FROZEN_SHA:
        raise SystemExit("frozen text changed: %s" % FROZEN)
    t0 = time.time()
    dh = DATA.data_hash()
    run = runlog.new_run("P3", script=SCRIPT, args=sys.argv[1:], data_hash=dh, export_name="mt5bot_export")
    tab = HERE / "tables"
    outs = []
    try:
        metas = [extract_trades(rid) for (_, _, rid) in W1.SOURCES]
        for m in metas:
            print("extracted", m["run"], m["zone1_rows"], m["seconds"], flush=True)
        footer = runlog.figure_footer(run.run_id, dh, "zone-1 trades and discovery candles only (up to 2018-12-31); EDGE1-CONDITIONS sha %s" % FROZEN_SHA[:16])
        summ, binfo = [], []
        for tf in ("D1", "H4", "H1"):
            cat, sym = load_bar_size(tf)
            bk, info = buckets_for(tf, cat, sym)
            year = W1.year_of(cat["te"])
            week = M.week_index(cat["te"]).astype(np.int32)
            for cname in ("C1", "C2", "C3", "C4", "C5"):
                if cname == "C4" and tf == "D1":
                    continue
                labels = CONDS["C4" + tf] if cname == "C4" else CONDS[cname]
                b = bk[cname]
                binfo.append({"bar": tf, "condition": cname, "trades": int(len(b)), "undefined": int((b < 0).sum()),
                              **{"bucket_%s" % lab: int((b == i).sum()) for i, lab in enumerate(labels)}})
                ch, k, base = walk_forward_condition(year, week, b, cat["r"], len(labels))
                ch["bucket_label"] = [labels[i] for i in ch["bucket"]] if len(ch) else []
                p = tab / ("edge1_choices_%s_%s_%s.csv" % (run.run_id, tf, cname))
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write("# " + footer + "\n")
                    ch.to_csv(fh, index=False)
                outs.append(str(p))
                row = {"bar": tf, "condition": cname, "years": len(ch), "kept_trades": k["trades"], "kept_mean_r": k["mean_r"],
                       "kept_weekly_t": k["weekly_t"], "all_trades": base["trades"], "all_mean_r": base["mean_r"], "all_weekly_t": base["weekly_t"],
                       "diff_mean_r": (k["mean_r"] - base["mean_r"]) if k["trades"] else np.nan,
                       "buckets_chosen": json.dumps(ch["bucket_label"].value_counts().to_dict()) if len(ch) else "{}",
                       "bar_weekly_t_at_least": BAR_T,
                       "useful": bool(k["trades"] > 0 and k["mean_r"] > 0 and np.isfinite(k["weekly_t"]) and k["weekly_t"] >= BAR_T)}
                summ.append(row)
                print(json.dumps(row, default=float), flush=True)
            binfo.append({"bar": tf, "condition": "signal_not_found", "trades": info["trades"], "undefined": info["signal_not_found"]})
            del cat, bk
        p = tab / ("edge1_summary_%s.csv" % run.run_id)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(summ).to_csv(fh, index=False)
        outs.append(str(p))
        p = tab / ("edge1_buckets_%s.csv" % run.run_id)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("# " + footer + "\n")
            pd.DataFrame(binfo).to_csv(fh, index=False)
            pd.DataFrame(metas).to_csv(fh, index=False)
        outs.append(str(p))
        runlog.finish_run(run, outs, "ok", notes={"counted": False, "candles_read": "discovery only", "frozen_sha256": FROZEN_SHA,
                                                   "wall_seconds": round(time.time() - t0, 1)})
        print(run.run_id)
        print(pd.DataFrame(summ).to_string())
    except BaseException:
        runlog.finish_run(run, outs, "crashed", notes={"wall_seconds": round(time.time() - t0, 1)})
        raise


if __name__ == "__main__":
    main()
