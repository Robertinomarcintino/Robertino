"""R1-0001 trade-anatomy study (descriptive, TRAIN windows only).  Stages: build | tables | figs | all.

HARD RULE: for every series only bars strictly before its train-window end (splits.t_train_end) are loaded
(data.row_arrays(..., end_ts)); asserted below.  Excursion paths that would cross the train end are censored
(NaN) for that horizon and dropped from the statistics of that horizon.  Nothing here reads validation, vault,
test or holdout bars, and nothing is optimised: every rule value in the tables is a fixed grid point.

Path conventions (all measured from the entry FILL = open of entry_idx, in units of the trade's own initial risk
`risk` = price distance signal-close -> stop, or of ATR14 at the signal bar):
  * horizon h = the first h entry-timeframe bars starting with the fill bar (bars entry_idx .. entry_idx+h-1);
  * favourable = high (long) / low (short); adverse = low (long) / high (short); intrabar order unknown, so
    "MAE before reaching +kR" includes the whole bar in which +kR was first touched (conservative for stops);
  * the script has no stop on the fill bar; the unmanaged path includes it.
"""
from __future__ import annotations

import os
import re
import sys
import json
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from numba import njit

from sim import fastsim as fs
from sim import indicators as ind
from pipe import data, pairs as pr

RUN = "R1-0001"
OUT = ROOT / "runs" / RUN
FIG = OUT / "figures"
S1 = ROOT / "runs" / "S1-0001"
SPLITS = ROOT / "runs" / "P1-0002" / "splits.parquet"
PAIRS = ["1W-1D", "1D-1H", "1D-4H"]
HZ = np.array([1, 2, 3, 5, 8, 13, 21, 34, 55], dtype=np.int64)
THR = np.array([1.0, 2.0, 3.0])
KS = np.array([3, 5, 8, 13], dtype=np.int64)
MAXH = 55
HOUR = 3600 * 10**9
DAY = 24 * HOUR
TIER = {1: 0.40, 2: 0.75, 3: 1.00, 4: 1.25}
W_PYR = 0.75 * 0.75           # nominal pyramid weight (fastsim: 0.75 * pyr_ratio), same risk-% units as TIER
THIN = 300


# --------------------------------------------------------------------------------------------- path engine
@njit(cache=True)
def engine(h, l, c, e, x, d, px, risk, hz, thr, ks):
    n = len(c)
    N = len(e)
    H = len(hz)
    nan = np.nan
    mfe = np.full((N, H), nan)
    mae = np.full((N, H), nan)
    mfeb = np.full((N, H), nan)
    maeb = np.full((N, H), nan)
    clr = np.full((N, H), nan)
    hit = np.zeros((N, len(thr)))
    maeb4 = np.full((N, len(thr)), nan)
    mfe_aft = np.full((N, len(ks)), nan)
    full55 = np.zeros(N, dtype=np.bool_)
    mfe_hold = np.full(N, nan)
    mae_hold = np.full(N, nan)
    post55 = np.full(N, nan)
    post21 = np.full(N, nan)
    for t in range(N):
        e0 = e[t]
        dd = d[t]
        p = px[t]
        rk = risk[t]
        bm = -1e18
        bmb = 0
        am = 0.0
        amb = 0
        j = 0
        # fav/adv per bar, running extremes
        fav_arr = np.full(MAXH, nan)
        for b in range(MAXH):
            i = e0 + b
            if i >= n:
                break
            if dd > 0:
                fav = (h[i] - p) / rk
                adv = (p - l[i]) / rk
            else:
                fav = (p - l[i]) / rk
                adv = (h[i] - p) / rk
            fav_arr[b] = fav
            if fav > bm:
                bm = fav
                bmb = b + 1
            if adv > am:
                am = adv
                amb = b + 1
            for q in range(len(thr)):
                if hit[t, q] == 0 and fav >= thr[q]:
                    hit[t, q] = b + 1
                    maeb4[t, q] = am
            if j < H and b + 1 == hz[j]:
                mfe[t, j] = max(bm, 0.0)
                mae[t, j] = am
                mfeb[t, j] = bmb
                maeb[t, j] = amb
                clr[t, j] = dd * (c[i] - p) / rk
                j += 1
        full55[t] = (e0 + MAXH - 1) < n
        if full55[t]:
            for q in range(len(ks)):
                m = -1e18
                for b in range(ks[q], MAXH):
                    if fav_arr[b] > m:
                        m = fav_arr[b]
                mfe_aft[t, q] = m
        # holding period e..x inclusive
        xi = x[t]
        m1 = -1e18
        a1 = 0.0
        for i in range(e0, min(xi, n - 1) + 1):
            if dd > 0:
                fv = (h[i] - p) / rk
                ad = (p - l[i]) / rk
            else:
                fv = (p - l[i]) / rk
                ad = (h[i] - p) / rk
            if fv > m1:
                m1 = fv
            if ad > a1:
                a1 = ad
        mfe_hold[t] = max(m1, 0.0)
        mae_hold[t] = a1
        # after the exit bar (censored if the window would cross the cut)
        if xi + MAXH < n:
            m2 = -1e18
            m3 = -1e18
            for b in range(1, MAXH + 1):
                i = xi + b
                fv = (h[i] - p) / rk if dd > 0 else (p - l[i]) / rk
                if fv > m2:
                    m2 = fv
                if b == 21:
                    m3 = m2
            post55[t] = m2
            post21[t] = m3
    return mfe, mae, mfeb, maeb, clr, hit, maeb4, mfe_aft, full55, mfe_hold, mae_hold, post55, post21


# --------------------------------------------------------------------------------------------- selection
def select_series(cells_path=S1 / "cells.parquet"):
    cells = pd.read_parquet(cells_path, filters=[("config_id", "==", 1), ("pair", "in", PAIRS)])
    cells = cells[["stem", "series_row", "symbol", "region", "asset_class", "cost_class", "pair", "tick"]].copy()
    cells["grp"] = cells.cost_class
    us = cells.region == "us"
    cells.loc[us & cells.asset_class.str.contains("etf"), "grp"] = "us_etf"
    cells.loc[us & ~cells.asset_class.str.contains("etf"), "grp"] = "us_stock"
    rng = np.random.default_rng(20261201)
    keep = ~us
    for grp, k in (("us_stock", 1500), ("us_etf", 500)):
        syms = np.array(sorted(cells.loc[cells.grp == grp, "symbol"].unique()))
        pick = set(rng.choice(syms, size=min(k, len(syms)), replace=False).tolist())
        keep |= (cells.grp == grp) & cells.symbol.isin(pick)
    cells = cells[keep].reset_index(drop=True)
    return cells


def load_trades(sel: pd.DataFrame, pair: str) -> pd.DataFrame:
    d = S1 / "trades" / f"pair={pair}" / "config=01"
    parts = []
    key = set(zip(sel.loc[sel.pair == pair, "stem"], sel.loc[sel.pair == pair, "series_row"]))
    for f in sorted(d.glob("*.parquet")):
        stem = re.match(r"part-(.+)-\d{5}\.parquet", f.name).group(1)
        t = pd.read_parquet(f)
        t["stem"] = stem
        t = t[[(stem, r) in key for r in t.series_row.values]]
        if len(t):
            parts.append(t)
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------------------------- build
def series_block(ixrow, sp, tr: pd.DataFrame, grp: str):
    pair = pr.PAIRS[sp["pair"]]
    end_ts = int(sp["t_train_end"])
    arrs = data.row_arrays(sp["stem"], ixrow, end_ts)
    assert int(arrs[0][-1]) < end_ts, "leakage: source bar at/after train end"
    E, S = pr.build_pair(arrs, sp["stem"], ixrow["region"], ixrow["asset_class"], pair)
    n = len(E)
    assert n == int(sp["i_train_end"]) and int(E.ts[-1]) < end_ts, "entry bars do not match the train boundary"
    assert int(E.close_ts[-1]) <= end_ts + int(E.close_ts[-1] - E.ts[-1]), "bar beyond window"
    h, l, c, o = E.h.copy(), E.l.copy(), E.c.copy(), E.o.copy()
    e = tr.entry_idx.values.astype(np.int64)
    x = tr.exit_idx.values.astype(np.int64)
    assert e.max() < n and x.max() < n and tr.sig_idx.max() < n, "trade index beyond train bars"
    d = tr.direction.values.astype(np.float64)
    px = tr.entry_px.values.astype(np.float64)
    rk = tr.risk.values.astype(np.float64)
    mfe, mae, mfeb, maeb, clr, hit, maeb4, mfe_aft, full55, mfe_hold, mae_hold, post55, post21 = engine(
        h, l, c, e, x, d, px, rk, HZ, THR, KS)
    atr = ind.atr(h, l, c, 14)
    si = tr.sig_idx.values.astype(np.int64)
    at = tr.atr14.values
    assert np.allclose(atr[si], at, rtol=1e-6, equal_nan=True), "atr14 mismatch with stored trades"
    adx = ind.dmi(h, l, c, 14, 14)[2]
    sumtr = ind.rsum(ind.tr(h, l, c, True), 14)
    rng14 = np.maximum(ind.highest(h, 14) - ind.lowest(l, 14), float(sp["tick"]))
    with np.errstate(divide="ignore", invalid="ignore"):
        chop = 100.0 * np.log10(sumtr / rng14) / np.log10(14.0)
    atrp = fs.percentrank(atr, 252)
    emaF = ind.ema(c, 50)
    # %R exhaustion (default thresholds; BASE keeps the script defaults)
    sR = ind.percent_r(h, l, c, 21, 7, False)
    lR = ind.percent_r(h, l, c, 112, 3, False)
    exn = 20
    fOB, fOS = sR >= -exn, sR <= -100 + exn
    dOB, dOS = fOB & (lR >= -exn), fOS & (lR <= -100 + exn)
    bs = lambda cnd: ind.barssince(cnd)
    sR1 = np.r_[np.nan, sR[:-1]]
    up, dn = sR > sR1, sR < sR1
    with np.errstate(invalid="ignore"):
        bullExh = (((dOS | (bs(dOS) <= 3)) & up) | ((fOS | (bs(fOS) <= 2)) & up))
        bearExh = (((dOB | (bs(dOB) <= 3)) & dn) | ((fOB | (bs(fOB) <= 2)) & dn))
    exh = np.where(d > 0, bullExh[si], bearExh[si])
    # HTF EMA50 slope (signal-timeframe bars visible at the signal bar close)
    hc = S.c
    hema = ind.ema(hc, 50)
    jv = np.searchsorted(S.close_ts, E.close_ts[si], side="right") - 1
    ok = jv >= 53
    slope = np.full(len(si), np.nan)
    slope[ok] = hema[jv[ok]] - hema[jv[ok] - 3]
    # 21-bar drift baseline over the whole train window (ATR units, all bars, not only entries)
    lo = int(sp["i_warm"])
    tt = np.arange(max(lo, 14), n - 21)
    ratio = np.clip((c[tt + 21] - c[tt]) / np.where(atr[tt] > 0, atr[tt], np.nan), -15, 15)   # clipped: tiny-ATR bars
    dr = np.nanmean(ratio) if len(tt) > 50 and np.isfinite(ratio).any() else np.nan
    out = tr[["stem", "series_row", "symbol", "sig_idx", "entry_idx", "exit_idx", "entry_ts", "exit_ts", "direction",
              "grade", "unit", "entry_px", "exit_px", "risk", "reason", "atr14", "r_gross", "r_net"]].copy()
    # PREREG 16.7 flag: any bar with |log return| > 0.40 or log(high/low) > 0.69 inside the trade's span
    # (fill .. max(exit, fill+54) + 55 bars) -> split/adjustment jumps and bad ticks; excluded from the tables
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.abs(np.log(c[1:] / c[:-1]))
        rg = np.log(h / l)
    badbar = np.r_[False, np.nan_to_num(lr, nan=9.0, posinf=9.0) > 0.40] | (np.nan_to_num(rg, nan=9.0, posinf=9.0) > 0.69) \
        | ~(np.isfinite(c) & (c > 0))
    cs = np.r_[0, np.cumsum(badbar)]
    hi_i = np.minimum(np.maximum(x, e + MAXH - 1) + MAXH, n - 1)
    out["jump"] = (cs[hi_i + 1] - cs[e]) > 0
    out["pair"] = sp["pair"]
    out["grp"] = grp
    out["t_warm"] = int(sp["t_warm"])
    out["t_train_end"] = end_ts
    mid = (int(sp["t_warm"]) + end_ts) // 2
    out["half"] = np.where(out.entry_ts.values < mid, 1, 2).astype(np.int8)
    out["risk_atr"] = rk / at
    for j, hz in enumerate(HZ):
        out[f"mfe_{hz}"] = mfe[:, j]
        out[f"mae_{hz}"] = mae[:, j]
        out[f"mfebar_{hz}"] = mfeb[:, j]
        out[f"maebar_{hz}"] = maeb[:, j]
        out[f"clr_{hz}"] = clr[:, j]
    for q, t in enumerate(THR.astype(int)):
        out[f"hit{t}"] = hit[:, q]
        out[f"maeb{t}"] = maeb4[:, q]
    for q, k in enumerate(KS):
        out[f"mfeaft_{k}"] = mfe_aft[:, q]
    out["full55"] = full55
    out["mfe_hold"] = mfe_hold
    out["mae_hold"] = mae_hold
    out["hold_bars"] = x - e + 1
    out["post55"] = post55
    out["post21"] = post21
    # context features at the signal bar
    out["f_adx"] = adx[si]
    out["f_chop"] = chop[si]
    out["f_atrp"] = atrp[si]
    out["f_emadist"] = d * (c[si] - emaF[si]) / at
    out["f_htf"] = np.sign(slope) * d
    out["f_rej"] = (h[si] - l[si]) / at
    out["f_exh"] = exh
    out["f_hour"] = ((E.ts[si] % DAY) // HOUR).astype(np.int16)
    out["drift21_atr"] = dr
    out["sig_close"] = c[si]
    # pyramid linkage (all units of a position share exit_idx): unit-1 progress at the add signal bar
    out["pos_id"] = out.exit_idx.astype(np.int64)
    u1 = out[out.unit == 1].set_index("pos_id")
    p1 = u1.entry_px.reindex(out.pos_id).values
    r1 = u1.risk.reindex(out.pos_id).values
    out["u1_r_at_add"] = np.where(out.unit > 1, out.direction * (out.sig_close - p1) / r1, np.nan)
    out["u1_grade"] = u1.grade.reindex(out.pos_id).values
    out["u1_bar_gap"] = np.where(out.unit > 1, out.entry_idx - u1.entry_idx.reindex(out.pos_id).values, np.nan)
    return out


def build(limit: int = 0):
    OUT.mkdir(parents=True, exist_ok=True)
    sel = select_series()
    sp = pd.read_parquet(SPLITS)
    sp = sp[sp.eligible & sp.pair.isin(PAIRS)]
    sel = sel.merge(sp, left_on=["stem", "series_row", "pair"], right_on=["stem", "row", "pair"], how="inner",
                    suffixes=("", "_sp"))
    meta = json.loads((S1 / "run_meta.json").read_text())
    blocks, t0, nser, skipped = [], time.time(), 0, 0
    for pair in PAIRS:
        trs = load_trades(sel, pair)
        s = sel[sel.pair == pair]
        if limit:
            s = s.groupby("grp").head(limit)
        gkey = {(a, b): g for (a, b), g in trs.groupby(["stem", "series_row"], sort=False)}
        for r in s.itertuples():
            tr = gkey.get((r.stem, r.series_row))
            if tr is None:
                skipped += 1
                continue
            ix = data.load_index(r.stem)
            ixrow = ix.iloc[int(r.series_row)]
            assert ixrow["symbol"] == r.symbol
            sprow = r._asdict()
            sprow["tick"] = r.tick
            blocks.append(series_block(ixrow, sprow, tr.sort_values(["entry_idx", "unit"]).reset_index(drop=True), r.grp))
            nser += 1
            if nser % 500 == 0:
                print(f"{pair} series {nser} trades {sum(len(b) for b in blocks)} {time.time()-t0:.0f}s", flush=True)
    tl = pd.concat(blocks, ignore_index=True)
    assert (tl.t_train_end > tl.entry_ts).all() and (tl.t_train_end > tl.exit_ts).all()
    tl.to_parquet(OUT / "trade_level.parquet", index=False)
    info = dict(run_id=RUN, series=nser, series_without_trades=skipped, rows=int(len(tl)),
                unit1=int((tl.unit == 1).sum()), data_hashes={k: v[0][:8] for k, v in meta["data_hashes"].items()},
                s1_run="S1-0001", s1_cost_model=meta["cost_model_version"], wall=round(time.time() - t0, 1),
                sample=sel.groupby(["pair", "grp"]).size().rename("series").reset_index().to_dict("records"))
    (OUT / "build_meta.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info)[:600])


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("build", "all"):
        build(int(os.environ.get("LIMIT", "0")))
    if stage in ("tables", "all"):
        import research.anatomy_tables as T
        T.main()
    if stage in ("figs", "all"):
        import research.anatomy_tables as T
        T.figs()
