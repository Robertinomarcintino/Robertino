"""R3-0001 tables and figures (TRAIN windows only).  Wide csv: metric, metric_h1, metric_h2, thin (<300 events)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from research.entries_r3 import OUT, TMP, FIG, RUN, PAIRS, GRPS

MAIN3 = ["1W-1D", "1D-4H", "1D-1H"]
BL = ["A", "B", "C", "D", "E", "F", "H", "H1", "P", "P1", "X", "XT"]


def matched(label, ver):
    if label == "BENCH_A":
        return "B"
    if label.startswith("BENCH"):
        return None
    k = label.split(":")[0]
    base = {"E1a": "P", "E1b": "P", "E2a": "P", "E2b": "P", "E2xa": "H", "E2xb": "H", "E3": "H", "E4": "E", "E8": "E", "E6": "F",
            "E5": "P", "E7": "P", "COMBO": "B"}[k]
    if ver != "raw":
        base = "XT" if base in ("E", "F") else "X"        # G1 versions: random G1 bars that are NOT stretched (<=2 ATR from EMA50)
    return base
THIN = 300
B = 300
RNG = np.random.default_rng(20261201)
FORCE = False


def save(df, name):
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    print(f"{name}: {len(df)} rows")


def labels(m):
    """variant label -> boolean mask over module rows m (columns mod, var, nt, age, depth, emat)."""
    L = {}
    for src in ("a", "b"):
        e = m[(m["mod"] == "E1") & (m["var"] == src)]
        for lab, mask in ((f"E1{src}:nt>=2", e.nt >= 2), (f"E1{src}:nt=2", e.nt == 2), (f"E1{src}:nt=3", e.nt == 3),
                          (f"E1{src}:nt>=4", e.nt >= 4), (f"E1{src}:strong(nt>=3)", e.nt >= 3),
                          (f"E1{src}:strong,age<100", (e.nt >= 3) & (e.age < 100)), (f"E1{src}:strong,age>=100", (e.nt >= 3) & (e.age >= 100))):
            L[lab] = m.index.isin(e.index[mask])
        e = m[(m["mod"] == "E2") & (m["var"] == src)]
        L[f"E2{src}:retest strong"] = m.index.isin(e.index)
        L[f"E2{src}:retest nt>=4"] = m.index.isin(e.index[e.nt >= 4])
        e = m[(m["mod"] == "E2b") & (m["var"] == src)]
        L[f"E2x{src}:breakout strong"] = m.index.isin(e.index)
    L["E3:squeeze breakout"] = (m["mod"] == "E3").values
    e = m[m["mod"] == "E4"]
    L["E4:pullback all"] = m.index.isin(e.index)
    L["E4:depth1-2"] = m.index.isin(e.index[(e.depth >= 1) & (e.depth < 2)])
    L["E4:depth2-3"] = m.index.isin(e.index[(e.depth >= 2) & (e.depth < 3)])
    L["E4:depth>3"] = m.index.isin(e.index[e.depth >= 3])
    L["E4:EMA20 only"] = m.index.isin(e.index[e.emat == 20])
    L["E4:EMA50 reached"] = m.index.isin(e.index[e.emat == 50])
    for v in ("rejV", "rejT", "rtV", "rtT"):
        L[f"E5:{v}"] = ((m["mod"] == "E5") & (m["var"] == v)).values
    L["E6:exhaustion dip"] = (m["mod"] == "E6").values
    L["E7:sweep prior period"] = ((m["mod"] == "E7") & (m["var"] == "period")).values
    L["E7:sweep swing"] = ((m["mod"] == "E7") & (m["var"] == "swing")).values
    L["E8:NR7"] = ((m["mod"] == "E8") & (m["var"] == "nr7")).values
    L["E8:inside bar"] = ((m["mod"] == "E8") & (m["var"] == "inside")).values
    for k in ("1", "2", "3"):
        L[f"COMBO:count={k}" + ("+" if k == "3" else "")] = ((m["mod"] == "COMBO") & (m["var"] == k)).values
    return L



COLS = ["mod", "var", "nt", "age", "depth", "emat", "d", "i", "clr13", "clr21", "clr55", "runner3", "mg", "cost_r", "mg_s", "cost_r_s",
        "risk_atr", "hold", "g1", "stack", "half", "jump", "valid", "stem", "series_row", "grp", "hasvol", "g1val", "atr_ratio",
        "ema200_slope", "ext"]
HB = 1001


def pf_from(pos, neg):
    return np.where(neg < 0, pos / np.where(neg < 0, -neg, 1), np.nan)


def pair_stats(pair):
    """sufficient statistics per (label, version, grp, half, series) + net histograms, from one pair's event file."""
    f = TMP / f"events_{pair}.parquet"
    ev = pd.read_parquet(f, columns=COLS + [x for x in ("f_E1", "f_E2", "f_E3", "f_E4", "f_E5", "f_E6", "f_E7", "f_E8")])
    ev = ev[ev.valid & ~ev.jump & ev.mg.notna()]
    art = (ev.mg.abs() > 20) | (ev.cost_r > 3.0)          # data artefacts / untradable cost (>3R): excluded everywhere
    print(pair, "excluded artefact events", int(art.sum()), "of", len(ev), flush=True)
    ev = ev[~art].reset_index(drop=True)
    ev["stem"] = ev["stem"].astype("category")
    ev["grp"] = ev["grp"].astype("category")
    net = (ev.mg - ev.cost_r).values
    ev["net"] = net
    ev["netS"] = (ev.mg_s - ev.cost_r_s).values
    for k in ("13", "21", "55"):
        ev["n" + k] = ev["clr" + k] - ev.cost_r
    # logistic sample (COMBO rows) kept small
    cb = ev[ev["mod"] == "COMBO"]
    cb = cb.sample(n=min(len(cb), 300000), random_state=20261201)
    cb.assign(pair=pair).drop(columns=["jump", "valid"]).to_parquet(TMP / f"combo_sample_{pair}.parquet", index=False)
    L = labels(ev)
    for v in BL:
        L[f"BENCH_{v}"] = ((ev["mod"] == "BENCH") & (ev["var"] == v)).values
    ev["one"] = 1.0
    ev["pos"] = np.maximum(ev.net, 0.0)
    ev["neg"] = np.minimum(ev.net, 0.0)
    ev["win"] = (ev.net > 0).astype(float)
    ev["run"] = ev.runner3.fillna(0.0)
    ev["run_n"] = ev.runner3.notna().astype(float)
    for k in ("13", "21", "55"):
        ev["c" + k] = ev["n" + k].notna().astype(float)
        ev["n" + k] = ev["n" + k].fillna(0.0)
    ev["cS"] = ev.netS.notna().astype(float)
    ev["netS"] = ev.netS.fillna(0.0)
    ev["g1f"] = ev.g1.astype(bool)
    ev["stf"] = ev["stack"].astype(bool)
    ev["gx_in"] = ev.g1f & (ev.ext <= 2.0)
    ev["gx_out"] = ev.g1f & (ev.ext > 2.0)
    ev["hbin"] = np.clip(np.round(ev.net * 100) + 500, 0, 1000).astype(np.int16)
    sums = ["one", "net", "pos", "neg", "win", "mg", "run", "run_n", "n13", "c13", "n21", "c21", "n55", "c55", "cost_r", "risk_atr", "hold", "netS", "cS"]
    rows, hists = [], []
    for lab, mask in L.items():
        sub = ev[mask]
        if len(sub) == 0:
            continue
        vers = [("raw", slice(None))] if lab.startswith("BENCH") else [("raw", None), ("+G1", "g1f"), ("+stack", "stf"), ("+G1,ext<=2", "gx_in"), ("+G1,ext>2", "gx_out")]
        for ver, col in vers:
            s_ = sub if col is None or isinstance(col, slice) else sub[sub[col]]
            if len(s_) == 0:
                continue
            g = s_.groupby(["grp", "half", "stem", "series_row"], observed=True, sort=False)[sums].sum().reset_index()
            g.insert(0, "version", ver)
            g.insert(0, "label", lab)
            g.insert(0, "pair", pair)
            rows.append(g)
            h = s_.groupby(["grp", "half", "hbin"], observed=True, sort=False).size().rename("cnt").reset_index()
            h.insert(0, "version", ver)
            h.insert(0, "label", lab)
            h.insert(0, "pair", pair)
            hists.append(h)
    return pd.concat(rows, ignore_index=True), pd.concat(hists, ignore_index=True)



def auc(y, s):
    y = np.asarray(y, bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def logit_fit(X, y, lam=1.0, it=30):
    X1 = np.c_[np.ones(len(X)), X]
    b = np.zeros(X1.shape[1])
    P = lam * np.eye(X1.shape[1])
    P[0, 0] = 0
    for _ in range(it):
        z = np.clip(X1 @ b, -30, 30)
        p = 1 / (1 + np.exp(-z))
        W = p * (1 - p)
        H = X1.T @ (X1 * W[:, None]) + P
        g = X1.T @ (y - p) - P @ b
        st = np.linalg.solve(H, g)
        b += st
        if np.abs(st).max() < 1e-7:
            break
    return b



def logistic():
    rows = []
    for pair in PAIRS:
        f = TMP / f"combo_sample_{pair}.parquet"
        if not f.exists():
            continue
        c = pd.read_parquet(f)
        c["net"] = c.mg - c.cost_r
        c = c[c.runner3.notna()]
        flags = [x for x in c.columns if x.startswith("f_E")]
        sets = {"all": flags + ["g1val", "risk_atr", "atr_ratio", "ema200_slope"], "modules_only": flags,
                "context_only": ["g1val", "risk_atr", "atr_ratio", "ema200_slope"], "stop_only": ["risk_atr"]}
        tr, te = c[c.half == 1], c[c.half == 2]
        if len(tr) < 500 or len(te) < 500:
            continue
        for nm_, cols in sets.items():
            X = c[cols].astype(float)
            lo, hi = tr[cols].quantile(0.01), tr[cols].quantile(0.99)
            X = X.clip(lo, hi, axis=1)
            mu, sd = X.loc[tr.index].mean(), X.loc[tr.index].std().replace(0, 1)
            Z = ((X - mu) / sd).fillna(0)
            b = logit_fit(Z.loc[tr.index].values, tr.runner3.values)
            s_te = np.c_[np.ones(len(te)), Z.loc[te.index].values] @ b
            q = pd.qcut(pd.Series(s_te, index=te.index).rank(method="first"), 5, labels=False)
            r = dict(pair=pair, model=nm_, n_train=len(tr), n_test=len(te),
                     auc_train=auc(tr.runner3, np.c_[np.ones(len(tr)), Z.loc[tr.index].values] @ b), auc_test=auc(te.runner3, s_te),
                     base_runner3=float(te.runner3.mean()), base_net=float(te.net.mean()))
            for nme, qq in (("top", 4), ("bottom", 0)):
                m = q == qq
                r[f"{nme}_runner3"] = float(te.runner3[m].mean())
                r[f"{nme}_net"] = float(te.net[m].mean())
                pos, neg = te.net[m][te.net[m] > 0].sum(), -te.net[m][te.net[m] < 0].sum()
                r[f"{nme}_pf"] = float(pos / neg) if neg > 0 else np.nan
                r[f"{nme}_n"] = int(m.sum())
            rows.append(r)
    save(pd.DataFrame(rows), "L_logistic_second_half")




SUMC = ["one", "net", "pos", "neg", "win", "mg", "run", "run_n", "n13", "c13", "n21", "c21", "n55", "c55", "cost_r", "risk_atr", "hold", "netS", "cS"]


def derive(g, pre=""):
    """sums -> metrics"""
    o = pd.DataFrame(index=g.index)
    o["n"] = g["one"]
    o["net"] = g.net / g.one
    o["pf"] = pf_from(g.pos, g.neg)
    o["gross"] = g.mg / g.one
    o["win"] = g.win / g.one
    o["runner3"] = g.run / g.run_n.where(g.run_n > 0)
    for k in ("13", "21", "55"):
        o["net" + k] = g["n" + k] / g["c" + k].where(g["c" + k] > 0)
    o["cost_r"] = g.cost_r / g.one
    o["risk_atr"] = g.risk_atr / g.one
    o["hold"] = g.hold / g.one
    o["netS"] = g.netS / g.cS.where(g.cS > 0)
    return o


def build_stats():
    fs_, hs_ = [], []
    for p in PAIRS:
        if (TMP / f"events_{p}.parquet").exists():
            a, b = pair_stats(p)
            fs_.append(a)
            hs_.append(b)
            print("stats", p, len(a), flush=True)
    S = pd.concat(fs_, ignore_index=True)
    H = pd.concat(hs_, ignore_index=True)
    S.to_parquet(TMP / "stats_series.parquet", index=False)
    H.to_parquet(TMP / "stats_hist.parquet", index=False)
    return S, H


def levels(df, keys_extra):
    """expand (pair, grp, half) to pooled/ALL/all-half levels by summing."""
    key = ["pair", "grp", "half"] + keys_extra
    num = [c for c in df.columns if c not in key]
    g = df.groupby(key, observed=True)[num].sum().reset_index()
    pool = g[g.pair.isin(MAIN3)].assign(pair="POOL3").groupby(key, observed=True)[num].sum().reset_index()
    g = pd.concat([g, pool], ignore_index=True)
    allg = g.assign(grp="ALL").groupby(key, observed=True)[num].sum().reset_index()
    g = pd.concat([g, allg], ignore_index=True)
    if (df.half == 0).all():
        return g
    allh = g.assign(half=0).groupby(key, observed=True)[num].sum().reset_index()
    return pd.concat([g, allh], ignore_index=True)


def medians(H):
    H = levels(H.rename(columns={"hbin": "hb"}), ["label", "version", "hb"]) if False else H
    key = ["pair", "grp", "half", "label", "version"]
    g = H.groupby(key + ["hbin"], observed=True).cnt.sum().reset_index()
    pool = g[g.pair.isin(MAIN3)].assign(pair="POOL3").groupby(key + ["hbin"], observed=True).cnt.sum().reset_index()
    g = pd.concat([g, pool], ignore_index=True)
    g = pd.concat([g, g.assign(grp="ALL").groupby(key + ["hbin"], observed=True).cnt.sum().reset_index()], ignore_index=True)
    g = pd.concat([g, g.assign(half=0).groupby(key + ["hbin"], observed=True).cnt.sum().reset_index()], ignore_index=True)
    g = g.sort_values(key + ["hbin"])
    g["cum"] = g.groupby(key).cnt.cumsum()
    g["tot"] = g.groupby(key).cnt.transform("sum")
    m = g[g.cum >= g.tot / 2].groupby(key).hbin.first().rename("net_median").reset_index()
    m["net_median"] = (m.net_median - 500) / 100.0
    return m


def boot(S, ser, T):
    """bootstrap over series of (module - benchmark) for mean net and runner3; uses series-level sums (halves merged)."""
    S2 = S.groupby(["pair", "grp", "label", "version", "stem", "series_row"], observed=True)[["one", "net", "run", "run_n"]].sum().reset_index()
    S2["sid"] = S2.stem + "|" + S2.series_row.astype(str) + "|" + S2.pair
    ser = ser.copy()
    ser["sid"] = ser.stem + "|" + ser.series_row.astype(str) + "|" + ser.pair
    groups = {k: g for k, g in S2.groupby(["pair", "grp", "label", "version"], observed=True)}
    rows = []
    want = T[(T.half == 0) & (T.n >= THIN) & (~T.label.str.startswith("BENCH") | (T.label == "BENCH_A"))][["pair", "grp", "label", "version"]]
    for (pair, grp), wsub in want.groupby(["pair", "grp"]):
        pm = MAIN3 if pair == "POOL3" else [pair]
        gm = GRPS if grp == "ALL" else [grp]
        sel = ser[ser.pair.isin(pm) & ser.grp.isin(gm)]
        if len(sel) < 20:
            continue
        idx = {s: k for k, s in enumerate(sel.sid.values)}
        K = len(idx)
        ix = RNG.integers(0, K, size=(B, K))

        def vec(parts):
            n = np.zeros(K); sn = np.zeros(K); sr = np.zeros(K); nr = np.zeros(K)
            for df in parts:
                k = df.sid.map(idx).values
                ok = ~pd.isna(k)
                k = k[ok].astype(int)
                np.add.at(n, k, df.one.values[ok]); np.add.at(sn, k, df.net.values[ok])
                np.add.at(sr, k, df.run.values[ok]); np.add.at(nr, k, df.run_n.values[ok])
            return n, sn, sr, nr

        def parts(label, ver):
            return [groups[(p, g, label, ver)] for p in pm for g in gm if (p, g, label, ver) in groups]
        ben = {b: vec(parts(f"BENCH_{b}", "raw")) for b in BL}

        def stat(v):
            n, sn, sr, nr = v
            return (sn.sum() / max(n.sum(), 1), sr.sum() / max(nr.sum(), 1),
                    sn[ix].sum(1) / np.maximum(n[ix].sum(1), 1), sr[ix].sum(1) / np.maximum(nr[ix].sum(1), 1))
        bst = {b: stat(v) for b, v in ben.items()}
        for r in wsub.itertuples():
            ps = parts(r.label, r.version)
            if not ps:
                continue
            m = stat(vec(ps))
            row = dict(pair=pair, grp=grp, label=r.label, version=r.version)
            for b in ("B", "C", "M"):
                bb = matched(r.label, r.version) if b == "M" else b
                d1 = m[2] - bst[bb][2]
                d2 = m[3] - bst[bb][3]
                row[f"net_vs{b}_boot_lo"], row[f"net_vs{b}_boot_hi"] = np.percentile(d1, [2.5, 97.5])
                row[f"runner3_vs{b}_boot_lo"], row[f"runner3_vs{b}_boot_hi"] = np.percentile(d2, [2.5, 97.5])
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    if (TMP / "stats_series.parquet").exists() and not FORCE:
        S = pd.read_parquet(TMP / "stats_series.parquet")
        H = pd.read_parquet(TMP / "stats_hist.parquet")
    else:
        S, H = build_stats()
    ser = pd.read_parquet(TMP / "series.parquet")
    key = ["pair", "grp", "half", "label", "version"]
    G = levels(S.drop(columns=["stem", "series_row"]), ["label", "version"])
    D = derive(G.set_index(key))
    D = D.reset_index()
    med_ = medians(H)
    D = D.merge(med_, on=key, how="left")
    # series >= 20 events (halves merged)
    ss = S.groupby(["pair", "grp", "label", "version", "stem", "series_row"], observed=True)[["one", "net"]].sum().reset_index()
    ss["ge20"] = (ss.one >= 20).astype(float)
    ss["pos20"] = ((ss.one >= 20) & (ss.net > 0)).astype(float)
    sg = levels(ss.assign(half=0)[["pair", "grp", "half", "label", "version", "ge20", "pos20"]], ["label", "version"])
    sg = sg[sg.half == 0].drop(columns="half")
    sg["share_series_ge20_net_pos"] = sg.pos20 / sg.ge20.where(sg.ge20 > 0)
    sg = sg.rename(columns={"ge20": "n_series_ge20"}).drop(columns="pos20")
    bars = ser[ser.pair.isin(PAIRS)].groupby(["pair", "grp"]).nbars.sum().reset_index()
    bars = bars.assign(half=0)
    bl = levels(bars.rename(columns={"nbars": "bars"}).assign(label="x", version="x"), ["label", "version"])
    bl = bl[bl.half == 0][["pair", "grp", "bars"]]
    # wide: all / h1 / h2
    wide = D[D.half == 0].drop(columns="half")
    for h in (1, 2):
        w = D[D.half == h].drop(columns=["half"]).drop(columns=["net_median"]).set_index(["pair", "grp", "label", "version"]).add_suffix(f"_h{h}").reset_index()
        wide = wide.merge(w, on=["pair", "grp", "label", "version"], how="left")
    wide = wide.merge(sg, on=["pair", "grp", "label", "version"], how="left").merge(bl, on=["pair", "grp"], how="left")
    wide["events_per_1000_bars"] = wide.n / wide.bars * 1000
    wide["thin"] = wide.n < THIN
    wide["thin_h"] = np.minimum(wide.n_h1.fillna(0), wide.n_h2.fillna(0)) < 150
    bench = {v: wide[wide.label == f"BENCH_{v}"].set_index(["pair", "grp"]) for v in BL}
    mod = wide[~wide.label.str.startswith("BENCH")].copy()
    mod["bench_matched"] = [matched(l_, v_) for l_, v_ in zip(mod.label, mod.version)]
    kk = list(zip(mod.pair, mod.grp))
    for v in BL + ["M"]:
        for suf in ("", "_h1", "_h2"):
            if v == "M":
                refv = [bench[b_]["net" + suf].get(k, np.nan) if b_ else np.nan for b_, k in zip(mod.bench_matched, kk)]
                refr = [bench[b_]["runner3" + suf].get(k, np.nan) if b_ else np.nan for b_, k in zip(mod.bench_matched, kk)]
            else:
                refv = [bench[v]["net" + suf].get(k, np.nan) for k in kk]
                refr = [bench[v]["runner3" + suf].get(k, np.nan) for k in kk]
            mod[f"net_vs{v}{suf}"] = mod["net" + suf].values - np.array(refv, dtype=float)
            mod[f"runner_vs{v}{suf}"] = mod["runner3" + suf].values - np.array(refr, dtype=float)
        mod[f"stable_net_vs{v}"] = (np.sign(mod[f"net_vs{v}_h1"]) == np.sign(mod[f"net_vs{v}_h2"])) & mod[f"net_vs{v}_h1"].notna()
    bt = boot(S, ser, D[D.half == 0].assign(thin=lambda x: x.n < THIN))
    mod = mod.merge(bt, on=["pair", "grp", "label", "version"], how="left")
    bw = wide[wide.label.str.startswith("BENCH")].merge(bt[bt.label == "BENCH_A"], on=["pair", "grp", "label", "version"], how="left")
    save(bw, "T0_benchmarks")
    save(mod, "T1_modules_by_pair_class")
    P = mod[(mod.pair == "POOL3") & (mod.grp == "ALL") & ~mod.thin].sort_values("net", ascending=False)
    save(P, "T3_ranking_pooled_main_pairs")
    save(P.sort_values("net_vsM", ascending=False), "T3b_ranking_by_matched_diff")
    save(mod[mod.pair.isin(["4H-15m", "1H-15m"]) & (mod.grp == "ALL") & ~mod.thin], "T4_exploratory_15m")
    save(mod[mod.label.str.startswith("COMBO")], "T5_confirmation_count")
    cmp_ = wide[(wide.grp == "ALL") & (wide.version == "raw")][["pair", "label", "n", "net", "pf", "netS", "risk_atr", "net_median"]]
    save(cmp_, "T6_stop_comparison")
    logistic()



# ------------------------------------------------------------------------------------------ figures
def _footer(fig):
    m = json.loads((OUT / "build_meta.json").read_text())
    h = ", ".join(f"{k} {v}" for k, v in m["data_hashes"].items())
    fig.text(0.01, 0.005, f"run ID {RUN} | train windows only | world classes fx/commodity/crypto/index | data hash prefixes: {h}", fontsize=6.5, color="#555")


def figs():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 7, "axes.spines.top": False, "axes.spines.right": False})
    FIG.mkdir(parents=True, exist_ok=True)
    P = pd.read_csv(OUT / "T3_ranking_pooled_main_pairs.csv")
    B0 = pd.read_csv(OUT / "T0_benchmarks.csv")
    bc = B0[(B0.pair == "POOL3") & (B0.grp == "ALL")].set_index("label")
    for ver in ("raw", "+G1"):
        s = P[(P.version == ver)].sort_values("net").tail(22)
        fig, ax = plt.subplots(figsize=(8, 6))
        y = np.arange(len(s))
        ax.barh(y - .2, s.net_h1, .4, label="half 1", color="#1b6ca8")
        ax.barh(y + .2, s.net_h2, .4, label="half 2", color="#c0392b")
        ax.scatter(s.net, y, c="k", s=10, zorder=3, label="all")
        for k, col in (("BENCH_B", "#7f8c8d"), ("BENCH_C", "#2e8b57")):
            ax.axvline(bc.loc[k, "net"], color=col, ls="--", lw=1, label=k)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{l} (n={n})" for l, n in zip(s.label, s.n)], fontsize=6)
        ax.set_title(f"Managed net R per trade, version {ver}, pooled 1W-1D+1D-4H+1D-1H, all four classes")
        ax.legend(fontsize=6)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        _footer(fig)
        fig.savefig(FIG / f"R3_ranking_{ver.replace('+', 'plus')}.png", dpi=130)
        plt.close(fig)
    C = pd.read_csv(OUT / "T5_confirmation_count.csv")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for pair, mk in zip(["POOL3", "1W-1D", "1D-4H", "1D-1H"], "osv^"):
        s = C[(C.pair == pair) & (C.grp == "ALL") & (C.version == "raw")].sort_values("label")
        ax[0].plot(range(1, len(s) + 1), s.net, "-" + mk, label=pair)
        ax[1].plot(range(1, len(s) + 1), s.runner3, "-" + mk, label=pair)
    ax[0].set_title("managed net R by number of distinct modules firing in the last 3 bars")
    ax[1].set_title("runner3 rate by count")
    ax[0].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    _footer(fig)
    fig.savefig(FIG / "R3_confirmation_count.png", dpi=130)
    plt.close(fig)
    print("figures done")


if __name__ == "__main__":
    main()
    figs()


def direction_split():
    """T7: long vs short managed net R for the headline modules (G1 versions) vs the matched benchmarks; main pairs."""
    want = ["E3:squeeze breakout", "E4:pullback all", "E4:depth>3", "E8:NR7", "E5:rtT", "E1b:strong(nt>=3)", "E2xb:breakout strong"]
    rows = []
    for pair in MAIN3:
        ev = pd.read_parquet(TMP / f"events_{pair}.parquet", columns=["mod", "var", "nt", "age", "depth", "emat", "d", "mg", "cost_r", "g1", "stack",
                                                                      "runner3", "half", "jump", "valid", "grp", "ext"])
        ev = ev[ev.valid & ~ev.jump & ev.mg.notna()]
        ev = ev[~((ev.mg.abs() > 20) | (ev.cost_r > 3.0))].reset_index(drop=True)
        ev["net"] = ev.mg - ev.cost_r
        L = labels(ev)
        L["BENCH_X"] = ((ev["mod"] == "BENCH") & (ev["var"] == "X")).values
        L["BENCH_XT"] = ((ev["mod"] == "BENCH") & (ev["var"] == "XT")).values
        L["BENCH_B"] = ((ev["mod"] == "BENCH") & (ev["var"] == "B")).values
        for lab in want + ["BENCH_X", "BENCH_XT", "BENCH_B"]:
            sub = ev[L[lab]]
            if not lab.startswith("BENCH"):
                sub = sub[sub.g1.astype(bool)]
            for (g, d), s in sub.groupby(["grp", "d"]):
                rows.append(dict(pair=pair, label=lab + ("" if lab.startswith("BENCH") else " +G1"), grp=g, dir="long" if d > 0 else "short",
                                 n=len(s), net=float(s.net.mean()), pf=pf_from(s.net.clip(lower=0).sum(), -s.net.clip(upper=0).sum()),
                                 net_h1=float(s.net[s.half == 1].mean()), net_h2=float(s.net[s.half == 2].mean()), runner3=float(s.runner3.mean())))
    save(pd.DataFrame(rows), "T7_direction_split")
