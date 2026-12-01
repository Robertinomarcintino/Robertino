"""R2-0001: can runners be known at entry?  TRAIN windows only (bars cut at t_train_end, asserted), 1 process,
descriptive.  Stages: build | tables | figs | all.  Reuses runs/R1-0001/trade_level.parquet (unit-1, jump-free)
for the real trades.  Conventions as in anatomy.py: R = own initial risk from the entry fill; paths include the
fill bar; runner3 = +3R touched with MAE (whole bar of the touch included) < 1R before; runner2 likewise."""
from __future__ import annotations

import os
import sys
import json
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from numba import njit
from scipy.stats import rankdata

from sim import fastsim as fs
from sim import indicators as ind
from pipe import data, pairs as pr
from pipe.run_stage import profile_for
from research.anatomy import (engine, HZ, THR, KS, DAY, HOUR, MAXH, THIN, select_series, SPLITS, S1)

RUN = "R2-0001"
OUT = ROOT / "runs" / RUN
FIG = OUT / "figures"
R1 = ROOT / "runs" / "R1-0001"
PAIRS = ["1W-1D", "1D-1H", "1D-4H"]
GRPS = ["fx", "commodity", "crypto", "index", "us_stock", "us_etf"]
W3 = 89            # window for Part 3 paths
NDRAW = 5


def run_engine(h, l, c, e, d, px, risk):
    mfe, mae, mfeb, maeb, clr, hit, maeb4, mfe_aft, full55, *_ = engine(h, l, c, e, e, d, px, risk, HZ, THR, KS)
    o = {"full55": full55}
    for hz in (5, 13, 21, 55):
        j = int(np.where(HZ == hz)[0][0])
        o[f"clr_{hz}"], o[f"mfe_{hz}"], o[f"mae_{hz}"] = clr[:, j], mfe[:, j], mae[:, j]
    for q, t in enumerate((1, 2, 3)):
        o[f"hit{t}"], o[f"maeb{t}"] = hit[:, q], maeb4[:, q]
    df = pd.DataFrame(o)
    df["runner3"] = np.where(df.full55, ((df.hit3 > 0) & (df.maeb3 < 1)).astype(float), np.nan)
    df["runner2"] = np.where(df.full55, ((df.hit2 > 0) & (df.maeb2 < 1)).astype(float), np.nan)
    return df


@njit(cache=True)
def p3_scan(h, l, c, o, atr, ema, e, d, px, risk, atrs, Ts, W):
    N = len(e)
    n = len(c)
    nT = len(Ts)
    reach = np.zeros((N, nT))
    res = np.full((N, nT, 4), np.nan)
    add_e = np.full((N, nT), -1, dtype=np.int64)
    add_r = np.full((N, nT), np.nan)
    for t in range(N):
        e0 = e[t]
        dd = d[t]
        p = px[t]
        rk = risk[t]
        last = min(e0 + W - 1, n - 1)
        complete = (e0 + W - 1) <= n - 1
        for k in range(nT):
            i0 = -1
            for i in range(e0, last + 1):
                fav = (h[i] - p) if dd > 0 else (p - l[i])
                if fav >= Ts[k] * rk:
                    i0 = i
                    break
            if i0 < 0:
                continue
            reach[t, k] = 1.0
            trig = p + dd * Ts[k] * rk
            stop_a = trig - dd * atrs[t]
            done = np.zeros(4, dtype=np.bool_)
            out = np.zeros(4)
            got_add = False
            alive = True
            for j in range(i0 + 1, last + 1):
                lo_adv = l[j] if dd > 0 else h[j]
                fav = (h[j] - p) if dd > 0 else (p - l[j])
                adv_e = (p - lo_adv) * dd if dd > 0 else (lo_adv - p)
                # adverse distance below/above entry in price units (positive = against)
                adv_e = (p - l[j]) if dd > 0 else (h[j] - p)
                adv_a = (trig - l[j]) if dd > 0 else (h[j] - trig)
                for q in range(4):
                    if done[q]:
                        continue
                    tg = 3.0 if q < 2 else 5.0
                    st_hit = (adv_e >= 0) if (q % 2 == 0) else (adv_a >= atrs[t])
                    if st_hit:
                        done[q] = True
                        out[q] = 0.0
                    elif fav >= tg * rk:
                        done[q] = True
                        out[q] = 1.0
                # hypothetical add at first pullback while the unit-1 initial stop is alive
                if alive and not got_add:
                    if adv_e >= rk:
                        alive = False
                    elif j >= 3 and j + 1 < n:
                        c1 = abs(c[j] - ema[j]) <= 0.5 * atr[j]
                        if dd > 0:
                            m3 = min(l[j - 3], min(l[j - 2], l[j - 1]))
                            c2 = (l[j - 1] <= m3) and (c[j] > h[j - 1])
                        else:
                            m3 = max(h[j - 3], max(h[j - 2], h[j - 1]))
                            c2 = (h[j - 1] >= m3) and (c[j] < l[j - 1])
                        if c1 or c2:
                            add_e[t, k] = j + 1
                            add_r[t, k] = 1.5 * atr[j]
                            got_add = True
            for q in range(4):
                if done[q]:
                    res[t, k, q] = out[q]
                else:
                    res[t, k, q] = 0.0 if complete else np.nan
    return reach, res, add_e, add_r


def jump_flags(c, h, l, e, x):
    n = len(c)
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = np.abs(np.log(c[1:] / c[:-1]))
        rg = np.log(h / l)
    bad = np.r_[False, np.nan_to_num(lr, nan=9.0, posinf=9.0) > 0.40] | (np.nan_to_num(rg, nan=9.0, posinf=9.0) > 0.69) \
        | ~(np.isfinite(c) & (c > 0))
    cs = np.r_[0, np.cumsum(bad)]
    hi_i = np.minimum(np.maximum(x, e + MAXH - 1) + MAXH, n - 1)
    return (cs[hi_i + 1] - cs[e]) > 0


def bs_arr(cond):
    out = ind.barssince(cond.astype(np.bool_))
    return np.where(np.isnan(out), 999.0, out)


def mkt_panel(sel, sp, pair, stems_cap):
    """daily cross-sectional median of 126-bar log returns of the sampled US stocks; each stock contributes only
    for days before ITS OWN train end (never beyond)."""
    ix6 = data.load_index("data-6")
    sym2row = {}
    for r, s in zip(ix6["row"].values, ix6["symbol"].values):
        sym2row.setdefault(s, int(r))
    days, rets = [], []
    for sym, cap in stems_cap:
        r = sym2row.get(sym)
        if r is None:
            continue
        row = ix6.iloc[r]
        ts, o, h, l, c, v = data.load_series("data-6", int(row["start"]), int(row["end"]), int(cap))
        if len(ts) and int(ts[-1]) >= cap:
            raise AssertionError("panel leak")
        if len(c) <= 130:
            continue
        days.append((ts[126:] // DAY).astype(np.int64))
        rets.append(np.log(c[126:] / c[:-126]))
    d = np.concatenate(days)
    r = np.concatenate(rets)
    df = pd.DataFrame({"d": d, "r": r}).replace([np.inf, -np.inf], np.nan).dropna()
    g = df.groupby("d").r.agg(["median", "size"])
    g = g[g["size"] >= 30]["median"]
    return g


def block(ixrow, sp, tr: pd.DataFrame, grp: str, rng, mkt):
    pair = pr.PAIRS[sp["pair"]]
    end_ts = int(sp["t_train_end"])
    arrs = data.row_arrays(sp["stem"], ixrow, end_ts)
    assert int(arrs[0][-1]) < end_ts
    E, S = pr.build_pair(arrs, sp["stem"], ixrow["region"], ixrow["asset_class"], pair)
    n = len(E)
    assert n == int(sp["i_train_end"]) and int(E.ts[-1]) < end_ts
    o, h, l, c = E.o, E.h, E.l, E.c
    atr = ind.atr(h, l, c, 14)
    atr100 = ind.atr(h, l, c, 100)
    emaF = ind.ema(c, 50)
    emaS = ind.ema(c, 200)
    lo = int(sp["i_warm"])
    mid = (int(sp["t_warm"]) + end_ts) // 2
    cls = grp if grp in ("fx", "commodity", "crypto", "index") else "us_stock"
    base_sr, base_ema, base_sl = (float(x) for x in profile_for(cls, ixrow["symbol"]))
    # ---------------- Part 1: random entries
    rLo6, rHi6 = ind.lowest(l, 6), ind.highest(h, 6)
    adx = ind.dmi(h, l, c, 14, 14)[2]
    sumtr = ind.rsum(ind.tr(h, l, c, True), 14)
    rng14 = np.maximum(ind.highest(h, 14) - ind.lowest(l, 14), float(sp["tick"]))
    with np.errstate(divide="ignore", invalid="ignore"):
        chop = 100.0 * np.log10(sumtr / rng14) / np.log10(14.0)
    box = ind.highest(h, 20) - ind.lowest(l, 20)
    isChop = (box < atr * 2.5) | ((chop >= 61.5) & (adx < 20))
    emaHalf = atr * base_ema
    slope = np.r_[np.full(5, np.nan), emaS[5:] - emaS[:-5]]
    sBull = (emaF > emaS) & (slope >= -atr * 0.05) & (c >= emaS - emaHalf * 1.15)
    sBear = (emaF < emaS) & (slope <= atr * 0.05) & (c <= emaS + emaHalf * 1.15)
    slBuf = atr * base_sl
    longSL = rLo6 - slBuf * 1.05
    shortSL = rHi6 + slBuf * 1.05
    valid = np.zeros(n, dtype=bool)
    valid[lo:n - 1] = np.isfinite(atr[lo:n - 1]) & (atr[lo:n - 1] > 0) & np.isfinite(emaS[lo:n - 1])
    p_long = float((tr.direction > 0).mean())
    nd = NDRAW * len(tr)
    rand_parts = []
    for flav in ("a", "b"):
        dirs = np.where(rng.random(nd) < p_long, 1, -1)
        idx = np.empty(nd, dtype=np.int64)
        ok = np.ones(nd, dtype=bool)
        for dv in (1, -1):
            m = dirs == dv
            if flav == "a":
                pool = np.flatnonzero(valid)
            else:
                pool = np.flatnonzero(valid & ~isChop & (sBull if dv > 0 else sBear))
            if len(pool) == 0:
                ok[m] = False
                continue
            idx[m] = rng.choice(pool, size=int(m.sum()))
        idx, dirs = idx[ok], dirs[ok]
        sl = np.where(dirs > 0, longSL[idx], shortSL[idx])
        risk = np.where(dirs > 0, c[idx] - sl, sl - c[idx])
        good = np.isfinite(risk) & (risk > 0)
        idx, dirs, risk = idx[good], dirs[good], risk[good]
        if len(idx) == 0:
            continue
        e = idx + 1
        px = o[e]
        r = run_engine(h, l, c, e, dirs.astype(float), px, risk)
        r["jump"] = jump_flags(c, h, l, e, e)
        r["flav"] = flav
        r["dir"] = dirs
        r["half"] = np.where(E.ts[e] < mid, 1, 2).astype(np.int8)
        r["risk_atr"] = risk / atr[idx]
        rand_parts.append(r)
    rand = pd.concat(rand_parts, ignore_index=True) if rand_parts else pd.DataFrame()
    if len(rand):
        rand["stem"], rand["series_row"], rand["pair"], rand["grp"] = sp["stem"], sp["series_row"], sp["pair"], grp
    # ---------------- Part 2/4: real-trade features at the signal bar
    si = tr.sig_idx.values.astype(np.int64)
    d = tr.direction.values.astype(float)
    f = pd.DataFrame({"stem": sp["stem"], "series_row": sp["series_row"], "pair": sp["pair"], "entry_idx": tr.entry_idx.values})
    a = atr[si]

    def back(L):
        j = si - L
        return np.where(j >= 0, d * (c[si] - c[np.maximum(j, 0)]) / a, np.nan)
    for L in (63, 126, 252):
        f[f"mom_e{L}"] = back(L)
    hc = np.r_[0.0, np.cumsum(h)]  # unused guard
    hh55, ll55 = ind.highest(h, 55), ind.lowest(l, 55)
    hh252, ll252 = ind.highest(h, 252), ind.lowest(l, 252)
    f["prox55"] = np.where(d > 0, (c[si] - hh55[si]) / a, (ll55[si] - c[si]) / a)
    f["prox252"] = np.where(d > 0, (c[si] - hh252[si]) / a, (ll252[si] - c[si]) / a)
    hh20p, ll20p = ind.highest(ind.shift(h, 1), 20), ind.lowest(ind.shift(l, 1), 20)
    f["pull_depth"] = np.where(d > 0, (hh20p[si] - l[si]) / a, (h[si] - ll20p[si]) / a)
    # bars since the prior-20 extreme
    bsx = np.full(len(si), np.nan)
    for k, i in enumerate(si):
        if i >= 21:
            w = h[i - 20:i] if d[k] > 0 else -l[i - 20:i]
            bsx[k] = 20 - int(np.argmax(w))
    f["pull_bars"] = bsx
    f["atr_ratio"] = atr[si] / atr100[si]
    rng20 = ind.highest(h, 20) - ind.lowest(l, 20)
    rng100 = ind.highest(h, 100) - ind.lowest(l, 100)
    f["rng_ratio"] = rng20[si] / rng100[si]
    # signal timeframe
    Sh, Sl, Sc = S.h, S.l, S.c
    atrS = ind.atr(Sh, Sl, Sc, 14)
    adxS = ind.dmi(Sh, Sl, Sc, 14, 14)[2]
    jv = np.searchsorted(S.close_ts, E.close_ts[si], side="right") - 1
    for L in (20, 50):
        j0 = jv - L
        okj = (jv >= 0) & (j0 >= 0)
        f[f"mom_s{L}"] = np.where(okj, d * (Sc[np.maximum(jv, 0)] - Sc[np.maximum(j0, 0)]) / atrS[np.maximum(jv, 0)], np.nan)
    okj = jv >= 5
    f["adx_s"] = np.where(jv >= 0, adxS[np.maximum(jv, 0)], np.nan)
    f["adx_s_chg5"] = np.where(okj, adxS[np.maximum(jv, 0)] - adxS[np.maximum(jv - 5, 0)], np.nan)
    f["ema_stack"] = d * (emaF[si] - emaS[si]) / a
    f["ema200_slope"] = d * (emaS[si] - emaS[np.maximum(si - 20, 0)]) / a
    # %R
    sR = ind.percent_r(h, l, c, 21, 7, False)
    lR = ind.percent_r(h, l, c, 112, 3, False)
    f["r_fast"] = np.where(d > 0, sR[si], -100 - sR[si])      # low = exhausted against the trade (oversold for longs)
    f["r_slow"] = np.where(d > 0, lR[si], -100 - lR[si])
    dOS = (sR <= -80) & (lR <= -80)
    dOB = (sR >= -20) & (lR >= -20)
    f["bs_dual"] = np.where(d > 0, bs_arr(dOS)[si], bs_arr(dOB)[si])
    # pivots (2,2) formed within the last 5 bars
    pl = ~np.isnan(ind.pivot_low(l, 2, 2, 0))
    ph = ~np.isnan(ind.pivot_high(h, 2, 2, 0))
    csl, csh = np.r_[0, np.cumsum(pl)], np.r_[0, np.cumsum(ph)]
    cntl = csl[si + 1] - csl[np.maximum(si - 4, 0)]
    cnth = csh[si + 1] - csh[np.maximum(si - 4, 0)]
    f["pivot5"] = np.where(d > 0, cntl > 0, cnth > 0).astype(float)
    g = tr.grade.values
    exh = tr.f_exh.values.astype(bool)
    f["sr_zone"] = ((g >= 3) | ((g == 2) & ~exh)).astype(float)       # inferred by elimination from the grade
    # trend age
    sgn = np.sign(emaF - emaS)
    chg = np.r_[True, sgn[1:] != sgn[:-1]]
    last = np.maximum.accumulate(np.where(chg, np.arange(n), 0))
    f["trend_age"] = (np.arange(n) - last)[si]
    # efficiency ratios
    dc = np.abs(np.diff(c, prepend=c[0]))
    csd = np.r_[0, np.cumsum(dc)]
    for L in (20, 50):
        j = np.maximum(si - L, 0)
        den = csd[si + 1] - csd[j + 1]
        f[f"er{L}"] = np.where(si >= L, np.abs(c[si] - c[j]) / np.where(den > 0, den, np.nan), np.nan)
    f["box20_atr"] = box[si] / a
    f["chop14"] = chop[si]
    # market regime (US stocks only)
    if mkt is not None and len(mkt):
        day = (E.ts[si] // DAY).astype(np.int64)
        dd_ = day if sp["pair"] == "1W-1D" else day - 1
        mi, mv = mkt.index.values, mkt.values
        k = np.searchsorted(mi, dd_, side="right") - 1
        okm = (k >= 0) & (np.abs(dd_ - mi[np.maximum(k, 0)]) <= 5)
        f["mkt_pos"] = np.where(okm, (mv[np.maximum(k, 0)] > 0).astype(float), np.nan)
    else:
        f["mkt_pos"] = np.nan
    assert si.max() < n and tr.entry_idx.max() < n
    # ---------------- Part 3: paths from the unit-1 entry
    e = tr.entry_idx.values.astype(np.int64)
    px = tr.entry_px.values
    rk = tr.risk.values
    Ts = np.array([1.0, 1.5, 2.0])
    reach, res, add_e, add_r = p3_scan(h, l, c, o, atr, emaF, e, d, px, rk, a, Ts, W3)
    for k, T in enumerate(("1", "1.5", "2")):
        f[f"reach_{T}"] = reach[:, k]
        for q, nm_ in enumerate(("t3e", "t3a", "t5e", "t5a")):
            f[f"p3_{T}_{nm_}"] = np.where(reach[:, k] > 0, res[:, k, q], np.nan)
    adds = []
    for k, T in ((0, "1"), (2, "2")):
        m = add_e[:, k] >= 0
        if m.any():
            ae = add_e[m, k]
            r = run_engine(h, l, c, ae, d[m], o[ae], add_r[m, k])
            r["T"] = T
            r["stem"], r["series_row"], r["pair"], r["grp"] = sp["stem"], sp["series_row"], sp["pair"], grp
            r["half"] = np.where(E.ts[ae] < mid, 1, 2).astype(np.int8)
            r["risk_atr"] = add_r[m, k] / atr[ae - 1]
            r["bars_after_entry"] = ae - e[m]
            adds.append(r)
    adds = pd.concat(adds, ignore_index=True) if adds else pd.DataFrame()
    return f, rand, adds


def build(limit=0):
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.read_parquet(R1 / "trade_level.parquet")
    t = t[(t.unit == 1) & (~t.jump)]
    keep = ["stem", "series_row", "pair", "entry_idx", "sig_idx", "direction", "grade", "entry_px", "risk", "atr14", "f_exh",
            "grp", "half", "r_gross", "r_net", "risk_atr", "hit2", "hit3", "maeb2", "maeb3", "full55", "clr_21", "clr_55",
            "mfe_21", "mae_21"]
    t = t[keep]
    sel = select_series()
    sp = pd.read_parquet(SPLITS)
    sp = sp[sp.eligible & sp.pair.isin(PAIRS)]
    sel = sel.merge(sp, left_on=["stem", "series_row", "pair"], right_on=["stem", "row", "pair"], how="inner", suffixes=("", "_sp"))
    rng = np.random.default_rng(20261201)
    gk = {k: g for k, g in t.groupby(["stem", "series_row", "pair"], sort=False)}
    F, Rr, Aa = [], [], []
    t0, nser = time.time(), 0
    for pair in PAIRS:
        s = sel[sel.pair == pair]
        if limit:
            s = s.groupby("grp").head(limit)
        panel = None
        us = s[s.grp == "us_stock"]
        if len(us):
            panel = mkt_panel(sel, sp, pair, list(zip(us.symbol, us.t_train_end)))
        for r in s.sort_values(["stem", "series_row"]).itertuples():
            tr = gk.get((r.stem, r.series_row, r.pair))
            if tr is None:
                continue
            ixrow = data.load_index(r.stem).iloc[int(r.series_row)]
            f, rd, ad = block(ixrow, r._asdict(), tr.sort_values("entry_idx").reset_index(drop=True), r.grp, rng,
                              panel if r.grp == "us_stock" else None)
            tr2 = tr.sort_values("entry_idx").reset_index(drop=True)
            f = pd.concat([f, tr2.drop(columns=["stem", "series_row", "pair", "entry_idx"])], axis=1)
            F.append(f); Rr.append(rd); Aa.append(ad)
            nser += 1
            if nser % 500 == 0:
                print(f"{pair} {nser} series {time.time()-t0:.0f}s", flush=True)
    pd.concat(F, ignore_index=True).to_parquet(OUT / "real_features.parquet", index=False)
    pd.concat([x for x in Rr if len(x)], ignore_index=True).to_parquet(OUT / "random_entries.parquet", index=False)
    pd.concat([x for x in Aa if len(x)], ignore_index=True).to_parquet(OUT / "hyp_adds.parquet", index=False)
    meta = json.loads((S1 / "run_meta.json").read_text())
    (OUT / "build_meta.json").write_text(json.dumps(dict(
        run_id=RUN, series=nser, wall=round(time.time() - t0, 1), seed=20261201, ndraw=NDRAW,
        data_hashes={k: v[0][:8] for k, v in meta["data_hashes"].items()}), indent=1))
    print("build done", nser, time.time() - t0)


if __name__ == "__main__":
    st = sys.argv[1] if len(sys.argv) > 1 else "all"
    if st in ("build", "all"):
        build(int(os.environ.get("LIMIT", "0")))
    if st in ("tables", "all"):
        import research.anatomy_r2_tables as T
        T.main()
    if st in ("figs", "all"):
        import research.anatomy_r2_tables as T
        T.figs()
