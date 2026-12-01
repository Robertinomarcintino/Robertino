"""R2-0001 tables and figures (TRAIN windows only).  Wide csv layout as in R1: metric, _h1, _h2, n, thin flags."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from research.anatomy_tables import agg3, with_all, nm, med
from research.anatomy_r2 import OUT, FIG, R1, RUN, PAIRS, GRPS, THIN

RNG = np.random.default_rng(20261201)
B = 400
RB = [0, 1.5, 2.0, 2.5, 3.0, 1e9]


def save(df, name):
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    print(f"{name}: {len(df)} rows")


def auc(y, s):
    y = np.asarray(y, bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def load():
    f = pd.read_parquet(OUT / "real_features.parquet")
    x = pd.read_parquet(R1 / "trade_level.parquet", columns=["stem", "series_row", "pair", "entry_idx", "unit", "clr_5", "clr_13"])
    x = x[x.unit == 1].drop(columns="unit")
    f = f.merge(x, on=["stem", "series_row", "pair", "entry_idx"], how="left")
    f["grp"] = pd.Categorical(f.grp, GRPS)
    f["dir"] = np.where(f.direction > 0, "long", "short")
    f["runner3"] = np.where(f.full55, ((f.hit3 > 0) & (f.maeb3 < 1)).astype(float), np.nan)
    f["runner2"] = np.where(f.full55, ((f.hit2 > 0) & (f.maeb2 < 1)).astype(float), np.nan)
    r = pd.read_parquet(OUT / "random_entries.parquet")
    r = r[(~r.jump) & (r.risk_atr >= 0.75)].copy()   # real trades never have risk < 0.77 ATR
    r["grp"] = pd.Categorical(r.grp, GRPS)
    r["dir"] = np.where(r["dir"] > 0, "long", "short")
    a = pd.read_parquet(OUT / "hyp_adds.parquet")
    a["grp"] = pd.Categorical(a.grp, GRPS)
    return f, r, a


# ----------------------------------------------------------------------------------------------- Part 1
METS = ["runner3", "runner2", "clr_5", "clr_13", "clr_21", "clr_55"]


def _arrays(df, key):
    """per-series x risk-bucket sums and counts for every metric."""
    bk = np.clip(np.searchsorted(RB, df.risk_atr.values, side="right") - 1, 0, 4)
    out = {}
    for m in METS:
        v = df[m].values.astype(float)
        ok = np.isfinite(v)
        s = np.zeros((key.max() + 1, 5))
        n = np.zeros((key.max() + 1, 5))
        np.add.at(s, (key[ok], bk[ok]), v[ok])
        np.add.at(n, (key[ok], bk[ok]), 1)
        out[m] = (s, n)
    return out


def _stat(sr, nr, sa, na):
    """rows = resamples (B,5) bucket sums.  returns real mean, rand mean, matched rand mean."""
    R = sr.sum(-1) / np.maximum(nr.sum(-1), 1)
    A = sa.sum(-1) / np.maximum(na.sum(-1), 1)
    w = nr * (na > 0)
    wm = w / np.maximum(w.sum(-1, keepdims=True), 1)
    Am = (wm * (sa / np.maximum(na, 1))).sum(-1)
    return R, A, Am


def part1(f, r):
    rows = []
    fa, ra = with_all(f), with_all(r)
    fa["dir0"], ra["dir0"] = fa["dir"], ra["dir"]
    fb, rb = pd.concat([fa, fa.assign(dir0="ALL")]), pd.concat([ra, ra.assign(dir0="ALL")])
    for (pair, grp, dr), g in fb.groupby(["pair", "grp", "dir0"], observed=True):
        gr = rb[(rb.pair == pair) & (rb.grp == grp) & (rb.dir0 == dr)]
        for flav in ("a", "b"):
            ga = gr[gr.flav == flav]
            if len(ga) == 0:
                continue
            ser = pd.concat([g[["stem", "series_row"]], ga[["stem", "series_row"]]]).drop_duplicates()
            ser["k"] = np.arange(len(ser))
            kr = g[["stem", "series_row"]].merge(ser, on=["stem", "series_row"], how="left").k.values
            ka = ga[["stem", "series_row"]].merge(ser, on=["stem", "series_row"], how="left").k.values
            K = len(ser)
            AR, AA = _arrays(g, kr), _arrays(ga, ka)
            # arrays sized to K
            def sz(a):
                return {m: (np.pad(s, ((0, K - s.shape[0]), (0, 0))), np.pad(n, ((0, K - n.shape[0]), (0, 0)))) for m, (s, n) in a.items()}
            AR, AA = sz(AR), sz(AA)
            idx = RNG.integers(0, K, size=(B, K))
            row = dict(pair=pair, grp=grp, dir=dr, flav=flav, n_real=len(g), n_rand=len(ga), n_series=K,
                       mean_risk_atr_real=nm(g.risk_atr), mean_risk_atr_rand=nm(ga.risk_atr))
            for m in METS:
                sr, nr = AR[m]
                sa, na = AA[m]
                R0, A0, Am0 = _stat(sr.sum(0).reshape(1, 5), nr.sum(0).reshape(1, 5), sa.sum(0).reshape(1, 5), na.sum(0).reshape(1, 5))
                Rb, Ab, Amb = _stat(sr[idx].sum(1), nr[idx].sum(1), sa[idx].sum(1), na[idx].sum(1))
                row[f"{m}_real"], row[f"{m}_rand"], row[f"{m}_rand_matched"] = float(R0[0]), float(A0[0]), float(Am0[0])
                row[f"{m}_diff"] = float(R0[0] - A0[0])
                row[f"{m}_diff_ci_lo"], row[f"{m}_diff_ci_hi"] = (float(x) for x in np.percentile(Rb - Ab, [2.5, 97.5]))
                row[f"{m}_diffM"] = float(R0[0] - Am0[0])
                row[f"{m}_diffM_ci_lo"], row[f"{m}_diffM_ci_hi"] = (float(x) for x in np.percentile(Rb - Amb, [2.5, 97.5]))
            for h in (1, 2):
                gh, ah = g[g.half == h], ga[ga.half == h]
                row[f"n_real_h{h}"] = len(gh)
                for m in ("runner3", "clr_21"):
                    row[f"{m}_real_h{h}"] = nm(gh[m].values)
                    row[f"{m}_rand_h{h}"] = nm(ah[m].values)
                    row[f"{m}_diff_h{h}"] = row[f"{m}_real_h{h}"] - row[f"{m}_rand_h{h}"]
            row["thin"] = len(g) < THIN
            row["thin_h"] = min(row["n_real_h1"], row["n_real_h2"]) < 150
            rows.append(row)
    df = pd.DataFrame(rows)
    df["note"] = "CI = bootstrap over series (B=400, resampling series with replacement); *_matched = random entries re-weighted to the real risk/ATR bucket mix"
    save(df, "P1_real_vs_random_entries")
    # risk bucket view (pooled, ALL classes)
    rows = []
    for pair in PAIRS:
        for bi in range(5):
            lab = f"{RB[bi]}-{RB[bi+1] if RB[bi+1] < 1e8 else 'inf'}"
            gr = f[(f.pair == pair) & (f.risk_atr >= RB[bi]) & (f.risk_atr < RB[bi + 1])]
            row = dict(pair=pair, risk_atr_bucket=lab, n_real=len(gr), runner3_real=nm(gr.runner3.values), clr_21_real=nm(gr.clr_21.values))
            for flav in ("a", "b"):
                ga = r[(r.pair == pair) & (r.flav == flav) & (r.risk_atr >= RB[bi]) & (r.risk_atr < RB[bi + 1])]
                row[f"n_rand_{flav}"] = len(ga)
                row[f"runner3_rand_{flav}"] = nm(ga.runner3.values)
                row[f"clr_21_rand_{flav}"] = nm(ga.clr_21.values)
            row["thin"] = len(gr) < THIN
            rows.append(row)
    save(pd.DataFrame(rows), "P1b_by_stop_distance_bucket")


# ----------------------------------------------------------------------------------------------- Part 2
FEATS = ["mom_e63", "mom_e126", "mom_e252", "mom_s20", "mom_s50", "prox55", "prox252", "pull_depth", "pull_bars", "atr_ratio",
         "rng_ratio", "adx_s", "adx_s_chg5", "ema_stack", "ema200_slope", "pivot5", "sr_zone", "r_fast", "r_slow", "bs_dual",
         "trend_age", "mkt_pos"]
BIN = {"pivot5", "sr_zone", "mkt_pos"}
P4F = ["er20", "er50", "box20_atr", "chop14"]


def bucketize(f, feats):
    """quintile codes per pair (pooled over classes); binary features 0/1."""
    codes, labels = {}, {}
    for ft in feats:
        c = pd.Series(np.nan, index=f.index)
        lab = {}
        for pair in PAIRS:
            m = (f.pair == pair) & f[ft].notna()
            if not m.any():
                continue
            if ft in BIN:
                c[m] = f.loc[m, ft].astype(int)
                for v in (0, 1):
                    lab[(pair, v)] = f"{v}"
            else:
                try:
                    q, edges = pd.qcut(f.loc[m, ft], 5, labels=False, retbins=True, duplicates="drop")
                except ValueError:
                    continue
                c[m] = q
                for k in range(len(edges) - 1):
                    lab[(pair, k)] = f"Q{k+1} [{edges[k]:.3g},{edges[k+1]:.3g}]"
        codes[ft] = c
        labels[ft] = lab
    return codes, labels


def part2(f):
    ff = f[f.runner3.notna()].copy()
    codes, labels = bucketize(ff, FEATS + P4F)
    rows, summ = [], []

    def fn(s):
        return dict(n=len(s), runner3=float(s.runner3.mean()), runner2=float(s.runner2.mean()), mean_r_gross=nm(s.r_gross.values),
                    mean_clr21=nm(s.clr_21.values))
    for ft in FEATS + P4F:
        x = ff.assign(code=codes[ft]).dropna(subset=["code"])
        x = with_all(x)
        a = agg3(x, ["pair", "grp", "code"], fn, [("runner3", "frac"), ("mean_r_gross", "sign")])
        a["bucket"] = [labels[ft].get((p, int(k)), str(k)) for p, k in zip(a.pair, a.code)]
        a.insert(0, "feature", ft)
        rows.append(a)
        # univariate AUC and quintile spread, per pair, pooled classes, halves
        for pair in PAIRS:
            y = ff[ff.pair == pair]
            v = y[ft]
            ok = v.notna()
            rec = dict(feature=ft, pair=pair, n=int(ok.sum()))
            for h, nme in ((None, ""), (1, "_h1"), (2, "_h2")):
                m = ok if h is None else ok & (y.half == h)
                rec["auc_runner3" + nme] = auc(y.runner3[m], v[m]) if m.sum() > 50 else np.nan
                rec["auc_runner2" + nme] = auc(y.runner2[m], v[m]) if m.sum() > 50 else np.nan
                cd = codes[ft][y.index]
                top = m & (cd == (1 if ft in BIN else 4))
                bot = m & (cd == 0)
                rec["top_runner3" + nme] = float(y.runner3[top].mean()) if top.sum() else np.nan
                rec["bot_runner3" + nme] = float(y.runner3[bot].mean()) if bot.sum() else np.nan
                rec["top_gross" + nme] = float(y.r_gross[top].mean()) if top.sum() else np.nan
                rec["bot_gross" + nme] = float(y.r_gross[bot].mean()) if bot.sum() else np.nan
                rec["n_top" + nme] = int(top.sum())
                rec["n_bot" + nme] = int(bot.sum())
            rec["spread_runner3"] = rec["top_runner3"] - rec["bot_runner3"]
            rec["spread_runner3_h1"] = rec["top_runner3_h1"] - rec["bot_runner3_h1"]
            rec["spread_runner3_h2"] = rec["top_runner3_h2"] - rec["bot_runner3_h2"]
            rec["stable_auc"] = bool(np.sign(rec["auc_runner3_h1"] - .5) == np.sign(rec["auc_runner3_h2"] - .5))
            rec["thin"] = min(rec["n_top"], rec["n_bot"]) < THIN
            summ.append(rec)
    save(pd.concat(rows, ignore_index=True).query("feature in @FEATS"), "P2_feature_buckets")
    allb = pd.concat(rows, ignore_index=True)
    save(allb[allb.feature.isin(P4F)], "P4_efficiency_ratio_buckets")
    S = pd.DataFrame(summ)
    save(S[S.feature.isin(FEATS)], "P2_feature_univariate_auc")
    save(S[S.feature.isin(P4F)], "P4_univariate_auc")
    return S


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
        step = np.linalg.solve(H, g)
        b += step
        if np.abs(step).max() < 1e-7:
            break
    return b


def multivariate(f):
    ff = f[f.runner3.notna()].copy()
    rows, coefs = [], []
    for pair in PAIRS:
        d = ff[ff.pair == pair].copy()
        tr, te = d[d.half == 1], d[d.half == 2]
        X = d[FEATS].astype(float)
        lo, hi = tr[FEATS].quantile(0.01), tr[FEATS].quantile(0.99)
        Xc = X.clip(lo, hi, axis=1)
        med_, mu, sd = Xc.loc[tr.index].median(), Xc.loc[tr.index].mean(), Xc.loc[tr.index].std().replace(0, 1)
        Xz = ((Xc.fillna(med_)) - mu) / sd
        Xz = Xz.fillna(0)
        res = dict(pair=pair, n_train=len(tr), n_test=len(te), base_runner3_train=float(tr.runner3.mean()),
                   base_runner3_test=float(te.runner3.mean()))
        for name, cols in (("features", FEATS),):
            b = logit_fit(Xz.loc[tr.index, cols].values, tr.runner3.values)
            s_te = np.c_[np.ones(len(te)), Xz.loc[te.index, cols].values] @ b
            s_tr = np.c_[np.ones(len(tr)), Xz.loc[tr.index, cols].values] @ b
            res["auc_train"] = auc(tr.runner3, s_tr)
            res["auc_test"] = auc(te.runner3, s_te)
            res["auc_test_runner2_target_from_runner3_model"] = auc(te.runner2, s_te)
            q = pd.qcut(pd.Series(s_te, index=te.index).rank(method="first"), 5, labels=False)
            for nme, qq in (("top", 4), ("bottom", 0)):
                m = q == qq
                res[f"{nme}_n"] = int(m.sum())
                res[f"{nme}_runner3"] = float(te.runner3[m].mean())
                res[f"{nme}_runner2"] = float(te.runner2[m].mean())
                res[f"{nme}_mean_r_gross"] = float(te.r_gross[m].mean())
                res[f"{nme}_mean_clr21"] = float(te.clr_21[m].mean())
            # within-class test AUC
            for g in GRPS:
                m = (te.grp == g).values
                res[f"auc_test_{g}"] = auc(te.runner3[m], s_te[m]) if m.sum() >= 300 else np.nan
                res[f"n_test_{g}"] = int(m.sum())
            for ft, bb in zip(FEATS, b[1:]):
                coefs.append(dict(pair=pair, feature=ft, coef_std=float(bb)))
        # benchmarks: class dummies only, stop distance only
        cd = pd.get_dummies(d.grp.astype(str)).astype(float)
        b = logit_fit(cd.loc[tr.index].values, tr.runner3.values)
        res["auc_test_class_only"] = auc(te.runner3, np.c_[np.ones(len(te)), cd.loc[te.index].values] @ b)
        ra = np.log(d.risk_atr)
        z = ((ra - ra.loc[tr.index].mean()) / ra.loc[tr.index].std()).values.reshape(-1, 1)
        zz = pd.DataFrame(z, index=d.index)
        b = logit_fit(zz.loc[tr.index].values, tr.runner3.values)
        res["auc_test_stopdist_only"] = auc(te.runner3, np.c_[np.ones(len(te)), zz.loc[te.index].values] @ b)
        # features + stop distance, and the features' score judged WITHIN stop-distance buckets (R-unit confound)
        lr = np.log(d.risk_atr)
        lz = ((lr - lr.loc[tr.index].mean()) / lr.loc[tr.index].std()).fillna(0)
        Xs = np.c_[Xz.values, lz.values]
        Xs = pd.DataFrame(Xs, index=d.index)
        b2 = logit_fit(Xs.loc[tr.index].values, tr.runner3.values)
        res["auc_test_features_plus_stopdist"] = auc(te.runner3, np.c_[np.ones(len(te)), Xs.loc[te.index].values] @ b2)
        bk = np.clip(np.searchsorted(RB, te.risk_atr.values, side="right") - 1, 0, 4)
        aucs, ws = [], []
        for k in range(5):
            m = bk == k
            if m.sum() >= 300:
                a_ = auc(te.runner3.values[m], s_te[m])
                if np.isfinite(a_):
                    aucs.append(a_); ws.append(m.sum())
        res["auc_test_features_within_stopdist_buckets"] = float(np.average(aucs, weights=ws)) if aucs else np.nan
        b3 = logit_fit(Xs.loc[tr.index].values, tr.runner3.values)
        sc3 = np.c_[np.ones(len(te)), Xs.loc[te.index].values] @ b3
        q3 = pd.qcut(pd.Series(sc3, index=te.index).rank(method="first"), 5, labels=False)
        for nme, qq in (("top", 4), ("bottom", 0)):
            m = q3 == qq
            res[f"fs_{nme}_runner3"] = float(te.runner3[m].mean())
            res[f"fs_{nme}_mean_r_gross"] = float(te.r_gross[m].mean())
        res["verdict"] = "NOT PREDICTABLE (AUC <= 0.53)" if res["auc_test"] <= 0.53 else "weak/moderate signal (AUC > 0.53)"
        rows.append(res)
    save(pd.DataFrame(rows), "P2_multivariate_logit_second_half")
    save(pd.DataFrame(coefs), "P2_multivariate_coefficients")


# ----------------------------------------------------------------------------------------------- Part 3
def part3(f, a, S):
    ff = f.copy()
    rows = []
    for T in ("1", "1.5", "2"):
        d = ff[ff[f"reach_{T}"] > 0]
        d = with_all(d)

        def fn(s, T=T):
            r = dict(n=len(s))
            for nm_ in ("t3e", "t3a", "t5e", "t5a"):
                r["p_" + nm_] = float(s[f"p3_{T}_{nm_}"].mean())
            return r
        x = agg3(d, ["pair", "grp"], fn, [("p_t3e", "frac"), ("p_t5e", "frac")])
        x.insert(2, "trigger_R", T)
        # share of all trades reaching the trigger
        sh = with_all(ff).groupby(["pair", "grp"], observed=True)[f"reach_{T}"].mean().rename("share_trades_reaching").reset_index()
        rows.append(x.merge(sh, on=["pair", "grp"], how="left"))
    save(pd.concat(rows, ignore_index=True), "P3a_continuation_after_open_profit")
    # strongest Part-2 features (selected on FIRST-half AUC only, mean |AUC-0.5| over pairs, binary features excluded)
    S1 = S[S.feature.isin(FEATS) & ~S.feature.isin(BIN)].copy()
    S1["dev"] = (S1.auc_runner3_h1 - .5).abs()
    top = S1.groupby("feature").dev.mean().sort_values(ascending=False).head(3).index.tolist()
    codes, labels = bucketize(ff.assign(runner3=1.0), top)
    rows = []
    for ft in top:
        c = codes[ft]
        for T in ("1", "2"):
            d = ff[(ff[f"reach_{T}"] > 0)].assign(code=c).dropna(subset=["code"])
            d = d[d.code.isin([0, 4])]
            d["lvl"] = np.where(d.code == 0, "Q1 (low)", "Q5 (high)")
            d = with_all(d)

            def fn(s, T=T):
                r = dict(n=len(s))
                for nm_ in ("t3e", "t3a", "t5e", "t5a"):
                    r["p_" + nm_] = float(s[f"p3_{T}_{nm_}"].mean())
                return r
            x = agg3(d, ["pair", "grp", "lvl"], fn, [("p_t3e", "frac"), ("p_t5e", "frac")])
            x.insert(0, "feature", ft)
            x.insert(3, "trigger_R", T)
            rows.append(x)
    save(pd.concat(rows, ignore_index=True), "P3b_continuation_by_top_features")
    # hypothetical adds vs the script's actual adds
    t = pd.read_parquet(R1 / "trade_level.parquet")
    sc = t[(t.unit > 1) & (~t.jump)].copy()
    sc["grp"] = pd.Categorical(sc.grp, GRPS)
    sc["T"] = "script"
    sc["hit1v"] = sc.hit1
    h = a.copy()
    h["hit1v"] = h.hit1
    cols = ["pair", "grp", "half", "T", "risk_atr", "clr_21", "clr_55", "mae_21", "mae_55", "mfe_21", "full55", "hit1v", "hit3", "maeb3"]
    allx = pd.concat([h[cols], sc[cols]], ignore_index=True)
    allx["stop21"] = (allx.mae_21 >= 1).astype(float)
    allx["Rstop21"] = np.where(allx.mae_21 >= 1, -1.0, allx.clr_21)
    allx["Rstop55"] = np.where(allx.mae_55 >= 1, -1.0, allx.clr_55)
    allx["Rstop55"] = np.where(allx.full55, allx.Rstop55, np.nan)
    allx["runner3"] = np.where(allx.full55, ((allx.hit3 > 0) & (allx.maeb3 < 1)).astype(float), np.nan)
    allx["reach1_55"] = np.where(allx.full55, (allx.hit1v > 0).astype(float), np.nan)
    n_pos = f.groupby("pair").size()
    reach = {(p, T): int((f[(f.pair == p)][f"reach_{T}"] > 0).sum()) for p in PAIRS for T in ("1", "2")}

    def fn(s):
        return dict(n=len(s), median_risk_atr=med(s.risk_atr.values), mean_clr21=nm(s.clr_21.values), median_clr21=med(s.clr_21.values),
                    mean_clr55=nm(s.clr_55.values), p_stopped21=float(s.stop21.mean()), mean_R_with_1R_stop21=nm(s.Rstop21.values),
                    mean_R_with_1R_stop55=nm(s.Rstop55.values), p_touch_1R_55=nm(s.reach1_55.values), runner3=nm(s.runner3.values))
    x = agg3(with_all(allx), ["pair", "grp", "T"], fn, [("mean_R_with_1R_stop21", "sign"), ("p_touch_1R_55", "frac")])
    x["share_of_unit1_trigger_trades_with_add"] = [
        (r.n / reach[(r.pair, r.T)]) if (r.grp == "ALL" and (r.pair, r.T) in reach) else np.nan for r in x.itertuples()]
    save(x, "P3c_hypothetical_adds_vs_script_adds")


def main():
    f, r, a = load()
    part1(f, r)
    S = part2(f)
    multivariate(f)
    part3(f, a, S)
    part4_flags(f)


def part4_flags(f):
    rows = []
    for pair in PAIRS:
        d = f[f.pair == pair]
        rec = dict(pair=pair, n=len(d))
        rec["share_box20_lt_3ATR"] = float((d.box20_atr < 3).mean())
        rec["share_box20_lt_3.5ATR"] = float((d.box20_atr < 3.5).mean())
        rec["share_chop_ge_55"] = float((d.chop14 >= 55).mean())
        rec["share_chop_ge_61.5"] = float((d.chop14 >= 61.5).mean())
        rec["share_er20_lt_0.1"] = float((d.er20 < 0.1).mean())
        rec["share_er20_lt_0.2"] = float((d.er20 < 0.2).mean())
        rec["share_er50_lt_0.1"] = float((d.er50 < 0.1).mean())
        rec["median_er20"], rec["median_er50"] = float(d.er20.median()), float(d.er50.median())
        rec["note"] = "script lockout already removes box20<2.5 ATR and (CHOP>=61.5 & ADX<20)"
        rows.append(rec)
    save(pd.DataFrame(rows), "P4_flag_shares")


# ----------------------------------------------------------------------------------------------- figures
def _footer(fig):
    m = json.loads((OUT / "build_meta.json").read_text())
    h = ", ".join(f"{k} {v}" for k, v in m["data_hashes"].items())
    fig.text(0.01, 0.005, f"run ID {RUN} | train windows only | BASE unit-1 | data hash prefixes: {h}", fontsize=6.5, color="#555")


def figs():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
    FIG.mkdir(parents=True, exist_ok=True)
    P1 = pd.read_csv(OUT / "P1_real_vs_random_entries.csv")
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for a_, m in zip(ax, ("runner3", "clr_21")):
        x = np.arange(len(PAIRS))
        for k, (col, lab, c) in enumerate([(f"{m}_real", "real", "#1b6ca8"), (f"{m}_rand", "random bar", "#7f8c8d"),
                                           (f"{m}_rand_matched", "random bar, risk-matched", "#c0392b")]):
            v = [P1[(P1.pair == p) & (P1.grp == "ALL") & (P1.dir == "ALL") & (P1.flav == "a")][col].iloc[0] for p in PAIRS]
            a_.bar(x + (k - 1) * .27, v, .27, label=lab, color=c)
        v = [P1[(P1.pair == p) & (P1.grp == "ALL") & (P1.dir == "ALL") & (P1.flav == "b")][f"{m}_rand_matched"].iloc[0] for p in PAIRS]
        a_.plot(x + 0.27, v, "k_", ms=14, label="regime-matched random, risk-matched")
        a_.set_xticks(x); a_.set_xticklabels(PAIRS); a_.set_title(f"{m}: real vs random entries (ALL classes)", fontsize=8)
    ax[0].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "P1_real_vs_random.png", dpi=130); plt.close(fig)
    S = pd.read_csv(OUT / "P2_feature_univariate_auc.csv")
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.8), sharex=True)
    for a_, p in zip(ax, PAIRS):
        s = S[S.pair == p].sort_values("auc_runner3")
        y = np.arange(len(s))
        a_.barh(y - .2, s.auc_runner3_h1 - .5, .4, label="half 1", color="#1b6ca8")
        a_.barh(y + .2, s.auc_runner3_h2 - .5, .4, label="half 2", color="#c0392b")
        a_.set_yticks(y); a_.set_yticklabels(s.feature, fontsize=6); a_.axvline(0, color="k", lw=.5)
        a_.set_title(f"{p}: univariate AUC - 0.5 (runner3)", fontsize=8)
    ax[0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "P2_univariate_auc.png", dpi=130); plt.close(fig)
    M = pd.read_csv(OUT / "P2_multivariate_logit_second_half.csv")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].bar(M.pair, M.auc_test - .5, color="#1b6ca8"); ax[0].axhline(.03, color="r", ls="--", lw=.8)
    ax[0].set_title("2nd-half AUC - 0.5 (red = 0.53 bar)", fontsize=8)
    x = np.arange(len(M))
    ax[1].bar(x - .2, M.bottom_runner3, .4, label="bottom quintile", color="#7f8c8d"); ax[1].bar(x + .2, M.top_runner3, .4, label="top quintile", color="#c0392b")
    ax[1].set_xticks(x); ax[1].set_xticklabels(M.pair); ax[1].set_title("2nd-half runner3 rate by predicted-score quintile", fontsize=8); ax[1].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "P2_multivariate.png", dpi=130); plt.close(fig)
    P3 = pd.read_csv(OUT / "P3a_continuation_after_open_profit.csv")
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for a_, p in zip(ax, PAIRS):
        for col, c in (("p_t3e", "#1b6ca8"), ("p_t5e", "#2e8b57"), ("p_t3a", "#c0392b"), ("p_t5a", "#8e44ad")):
            s = P3[(P3.pair == p) & (P3.grp == "ALL")].sort_values("trigger_R")
            a_.plot(s.trigger_R.astype(str), s[col], "-o", ms=3, label=col, color=c)
        a_.set_title(f"{p}: P(target before stop | open profit trigger)", fontsize=8); a_.set_xlabel("trigger R")
    ax[0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "P3_continuation.png", dpi=130); plt.close(fig)
    P4 = pd.read_csv(OUT / "P4_efficiency_ratio_buckets.csv")
    fig, ax = plt.subplots(2, 3, figsize=(12, 6))
    for j, p in enumerate(PAIRS):
        for ft, c in (("er20", "#1b6ca8"), ("er50", "#c0392b")):
            s = P4[(P4.feature == ft) & (P4.pair == p) & (P4.grp == "ALL")].sort_values("code")
            ax[0, j].plot(s.code + 1, s.runner3, "-o", color=c, label=ft); ax[0, j].plot(s.code + 1, s.runner3_h1, ":", color=c); ax[0, j].plot(s.code + 1, s.runner3_h2, "--", color=c)
            ax[1, j].plot(s.code + 1, s.mean_r_gross, "-o", color=c); ax[1, j].plot(s.code + 1, s.mean_clr21, "--", color=c)
        ax[0, j].set_title(f"{p}: runner3 rate by ER quintile (dotted h1, dashed h2)", fontsize=7)
        ax[1, j].set_title("mean gross R (solid) and unmanaged 21-bar R (dashed)", fontsize=7); ax[1, j].axhline(0, color="k", lw=.5)
    ax[0, 0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "P4_efficiency_ratio.png", dpi=130); plt.close(fig)
    print("figures done")


if __name__ == "__main__":
    main()
    figs()
