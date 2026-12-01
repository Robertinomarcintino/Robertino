"""R1-0001 tables and figures from runs/R1-0001/trade_level.parquet (train windows only).
Every table is wide: metric (all), metric_h1, metric_h2 (first / second calendar half of each series' train
window), n / n_h1 / n_h2, thin (n < 300), thin_h (a half < 150 trades), and stable_* flags."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from research.anatomy import OUT, FIG, HZ, KS, TIER, W_PYR, THIN, RUN

RW = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
AW = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
GRPS = ["fx", "commodity", "crypto", "index", "us_stock", "us_etf"]


def _sign_ok(a, b, tol=0.0):
    return bool(np.isfinite(a) and np.isfinite(b) and np.sign(a) == np.sign(b) and abs(a) > tol and abs(b) > tol)


def stab_flag(a, b, kind):
    if not (np.isfinite(a) and np.isfinite(b)):
        return False
    if kind == "sign":
        return _sign_ok(a, b)
    if kind == "frac":
        return abs(a - b) <= 0.08
    if kind == "rel":
        return abs(a - b) <= 0.25 * max(abs(a), abs(b), 1e-9)
    raise ValueError(kind)


def agg3(df: pd.DataFrame, keys: list[str], fn, stab=()) -> pd.DataFrame:
    parts = {}
    for name, sub in (("", df), ("_h1", df[df.half == 1]), ("_h2", df[df.half == 2])):
        for k, s in sub.groupby(keys, observed=True, sort=True):
            k = k if isinstance(k, tuple) else (k,)
            parts.setdefault(k, {})[name] = fn(s)
    rows = []
    for k, d in parts.items():
        if "" not in d:
            continue
        r = dict(zip(keys, k))
        for suf in ("", "_h1", "_h2"):
            m = d.get(suf)
            for mk, mv in (m or {"n": 0}).items():
                r[mk + suf] = mv
        r["thin"] = r["n"] < THIN
        r["thin_h"] = min(r.get("n_h1", 0), r.get("n_h2", 0)) < 150
        for col, kind in stab:
            r["stable_" + col] = stab_flag(r.get(col + "_h1", np.nan), r.get(col + "_h2", np.nan), kind)
        rows.append(r)
    return pd.DataFrame(rows)


def with_all(df: pd.DataFrame, col="grp") -> pd.DataFrame:
    a = df.copy()
    a[col] = "ALL"
    return pd.concat([df, a], ignore_index=True)


def save(df: pd.DataFrame, name: str):
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.4f")
    print(f"{name}: {len(df)} rows")


def nm(x):
    return float(np.nanmean(x)) if len(x) and np.isfinite(x).any() else np.nan


def med(x):
    return float(np.nanmedian(x)) if len(x) and np.isfinite(x).any() else np.nan


def load():
    t = pd.read_parquet(OUT / "trade_level.parquet")
    jd = t[t.unit == 1].groupby(["pair", "grp"], observed=True).agg(n_unit1=("jump", "size"), n_jump=("jump", "sum")).reset_index()
    jd["share_jump"] = jd.n_jump / jd.n_unit1
    jd.to_csv(OUT / "T1_excluded_jump_trades.csv", index=False)
    t = t[~t.jump].reset_index(drop=True)
    t["grp"] = pd.Categorical(t.grp, GRPS)
    t["dir"] = np.where(t.direction > 0, "long", "short")
    return t


# ------------------------------------------------------------------------------------------- tables
def table_0(u):
    def fn(s):
        return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_r_net=nm(s.r_net), win_gross=float((s.r_gross > 0).mean()),
                    median_r_gross=med(s.r_gross), mean_risk_atr=nm(s.risk_atr), mean_hold=nm(s.hold_bars),
                    mean_mfe_hold=nm(s.mfe_hold), p_r_ge_2=float((s.r_gross >= 2).mean()))
    return agg3(with_all(u), ["pair", "grp"], fn, [("mean_r_gross", "sign"), ("mean_r_net", "sign")])


def table_A(u):
    base = ["pair", "grp", "dir", "grade", "half"]
    frames = []
    for hz in HZ:
        f = u[base + ["risk_atr"]].copy()
        f["hz"] = hz
        f["mfe"], f["mae"] = u[f"mfe_{hz}"], u[f"mae_{hz}"]
        f["mfebar"], f["maebar"], f["clr"] = u[f"mfebar_{hz}"], u[f"maebar_{hz}"], u[f"clr_{hz}"]
        frames.append(f.dropna(subset=["mfe"]))
    L = pd.concat(frames, ignore_index=True)
    L["mfeA"] = L.mfe * L.risk_atr
    L["maeA"] = L.mae * L.risk_atr

    def fn(s):
        return dict(n=len(s), med_mfe_R=med(s.mfe), mean_mfe_R=nm(s.mfe), med_mae_R=med(s.mae), mean_mae_R=nm(s.mae),
                    med_mfe_ATR=med(s.mfeA), med_mae_ATR=med(s.maeA), med_mfe_bar=med(s.mfebar),
                    med_mae_bar=med(s.maebar), mean_closeR=nm(s.clr), p_mfe_ge1R=float((s.mfe >= 1).mean()),
                    p_mae_ge1R=float((s.mae >= 1).mean()))
    st = [("med_mfe_R", "rel"), ("mean_closeR", "sign")]
    save(agg3(L, ["pair", "grp", "dir", "grade", "hz"], fn, st), "A1_excursions_pair_grp_dir_grade")
    save(agg3(with_all(L), ["pair", "grp", "hz"], fn, st), "A2_excursions_pair_grp")
    Lg = L.copy()
    save(agg3(Lg, ["pair", "dir", "grade", "hz"], fn, st), "A3_excursions_pair_dir_grade")


def table_B(u):
    f = u[u.full55 & (u.risk_atr > 0)].copy()
    f = with_all(f)
    rows = []
    for typ, widths in (("R", RW), ("ATR", AW)):
        for w in widths:
            g = f.assign(thr=(float(w) if typ == "R" else w / f.risk_atr))

            def fn(s, w=w, typ=typ):
                th = s.thr.values
                w2 = s.hit2 > 0
                w3 = s.hit3 > 0
                lo = s.hit1 == 0
                st21 = s.mae_21.values >= th
                st55 = s.mae_55.values >= th
                e21 = np.where(st21, -th, s.clr_21.values)
                e55 = np.where(st55, -th, s.clr_55.values)
                return dict(n=len(s), n_win2=int(w2.sum()), surv_win2=float((s.maeb2[w2] < th[w2.values]).mean()) if w2.any() else np.nan,
                            n_win3=int(w3.sum()), surv_win3=float((s.maeb3[w3] < th[w3.values]).mean()) if w3.any() else np.nan,
                            n_lose=int(lo.sum()), cut_lose=float((s.mae_55[lo].values >= th[lo.values]).mean()) if lo.any() else np.nan,
                            p_stopped21=float(st21.mean()), p_stopped55=float(st55.mean()),
                            exp21_R=float(e21.mean()), exp21_perrisk=float((e21 / th).mean()),
                            exp55_R=float(e55.mean()), exp55_perrisk=float((e55 / th).mean()))
            a = agg3(g, ["pair", "grp"], fn, [("surv_win2", "frac"), ("cut_lose", "frac"), ("exp21_perrisk", "sign")])
            a.insert(2, "stop_type", typ)
            a.insert(3, "stop_width", w)
            rows.append(a)
    save(pd.concat(rows, ignore_index=True), "B1_stop_tradeoff")

    def fq(s):
        out = dict(n=len(s))
        for q in (10, 25, 50, 75, 90):
            out[f"maeR_q{q}"] = float(np.nanpercentile(s.v, q))
            out[f"maeATR_q{q}"] = float(np.nanpercentile(s.v * s.risk_atr, q))
        return out
    rows = []
    for t in (1, 2, 3):
        s = f[f[f"hit{t}"] > 0].assign(v=lambda x: x[f"maeb{t}"])
        a = agg3(s, ["pair", "grp"], fq, [("maeR_q50", "rel")])
        a.insert(2, "reach", f"+{t}R")
        rows.append(a)
    save(pd.concat(rows, ignore_index=True), "B2_mae_before_reaching")

    def fr(s):
        return dict(n=len(s), **{f"risk_atr_q{q}": float(np.nanpercentile(s.risk_atr, q)) for q in (10, 25, 50, 75, 90)})
    save(agg3(with_all(u), ["pair", "grp"], fr, [("risk_atr_q50", "rel")]), "B3_initial_stop_distance_ATR")


def table_C(u):
    f = with_all(u[u.full55].copy())

    def fn(s):
        r = dict(n=len(s))
        for t in (1, 2):
            h = s[f"hit{t}"]
            reach = h > 0
            r[f"p_reach{t}R_55"] = float(reach.mean())
            for q in (25, 50, 75):
                r[f"bars_to_{t}R_q{q}"] = float(np.percentile(h[reach], q)) if reach.any() else np.nan
            for hz in (3, 5, 8, 13, 21, 34):
                r[f"p_reach{t}R_by{hz}"] = float(((h > 0) & (h <= hz)).mean())
        return r
    save(agg3(f, ["pair", "grp"], fn, [("p_reach1R_55", "frac"), ("bars_to_1R_q50", "rel")]), "C1_bars_to_target")
    rows = []
    for k in KS:
        def fk(s, k=k):
            below = s[f"clr_{k}"] < 0
            alive = below & (s[f"mae_{k}"] < 1.0)
            aliveup = (~below) & (s[f"mae_{k}"] < 1.0)
            hold = lambda m: np.where(s.mae_21[m] >= 1.0, -1.0, s.clr_21[m])
            r = dict(n=len(s), n_below=int(below.sum()), share_below=float(below.mean()),
                     E_clr21_all=nm(s.clr_21), E_clr21_below=nm(s.clr_21[below]), E_clr55_below=nm(s.clr_55[below]),
                     p_reach1R_after_all=float((s[f"mfeaft_{k}"] >= 1).mean()),
                     p_reach1R_after_below=float((s[f"mfeaft_{k}"][below] >= 1).mean()) if below.any() else np.nan,
                     n_alive_below=int(alive.sum()),
                     E_exit_at_k=nm(s[f"clr_{k}"][alive]), E_hold21_1Rstop=nm(hold(alive)) if alive.any() else np.nan,
                     E_hold21_1Rstop_aboveZero=nm(hold(aliveup)) if aliveup.any() else np.nan)
            r["hold_minus_exit"] = r["E_hold21_1Rstop"] - r["E_exit_at_k"]
            return r
        a = agg3(f, ["pair", "grp"], fk, [("hold_minus_exit", "sign"), ("E_clr21_below", "sign")])
        a.insert(2, "k", k)
        rows.append(a)
    save(pd.concat(rows, ignore_index=True), "C2_time_stop_conditional")


def table_D(u):
    f = u.copy()
    f["pen_atr"] = (f.mae_hold + f.r_gross) * f.risk_atr
    f["reason"] = f.reason.astype(int).astype(str)
    g = pd.concat([f, f.assign(reason="ALL")], ignore_index=True)
    g = with_all(g)

    def fn(s):
        pv = s.post55.notna()
        r1 = s.reason == "1"
        near = (s.pen_atr < 0.25) & (s.reason == "1")
        big = s.mfe_hold >= 2
        return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_r_net=nm(s.r_net), mean_hold_bars=nm(s.hold_bars),
                    mean_mfe_hold=nm(s.mfe_hold), capture=float(s.r_gross.sum() / max(s.mfe_hold.sum(), 1e-9)),
                    mean_mfe55_unmanaged=nm(s.mfe_55), mean_clr55_unmanaged=nm(s.clr_55), n_post=int(pv.sum()),
                    p_post_ge1R=float((s.post55[pv] >= 1).mean()) if pv.any() else np.nan,
                    p_post_ge2R=float((s.post55[pv] >= 2).mean()) if pv.any() else np.nan,
                    p_near_miss_025ATR=float(near.sum() / max(r1.sum(), 1)) if r1.any() else np.nan,
                    near_miss_p_post_ge1R=float((s.post55[near & pv] >= 1).mean()) if (near & pv).any() else np.nan,
                    n_ge2R_in_hold=int(big.sum()),
                    giveback_after_2R=nm((s.mfe_hold - s.r_gross)[big]) if big.any() else np.nan,
                    p_exit_below_1R_after_2R=float((s.r_gross[big] < 1).mean()) if big.any() else np.nan)
    save(agg3(g, ["pair", "grp", "reason"], fn, [("capture", "frac"), ("p_post_ge2R", "frac"), ("p_near_miss_025ATR", "frac")]),
         "D_management_capture")


def table_D2(u):
    """how far and how long winners run (managed path): MFE reached during the hold and bars held."""
    def fn(s):
        w2, w3 = s.r_gross >= 2, s.r_gross >= 3
        r = dict(n=len(s), p_mfe_ge2=float((s.mfe_hold >= 2).mean()), p_mfe_ge3=float((s.mfe_hold >= 3).mean()),
                 p_mfe_ge5=float((s.mfe_hold >= 5).mean()), p_mfe_ge8=float((s.mfe_hold >= 8).mean()),
                 mfe_q90=float(np.nanpercentile(s.mfe_hold, 90)), mfe_q99=float(np.nanpercentile(s.mfe_hold, 99)),
                 n_exit_ge2R=int(w2.sum()), hold_q25_exit_ge2R=float(np.percentile(s.hold_bars[w2], 25)) if w2.any() else np.nan,
                 hold_q50_exit_ge2R=float(np.percentile(s.hold_bars[w2], 50)) if w2.any() else np.nan,
                 hold_q75_exit_ge2R=float(np.percentile(s.hold_bars[w2], 75)) if w2.any() else np.nan,
                 n_exit_ge3R=int(w3.sum()), hold_q50_exit_ge3R=float(np.percentile(s.hold_bars[w3], 50)) if w3.any() else np.nan,
                 sum_R_exit_ge2R=float(s.r_gross[w2].sum()), sum_R_all=float(s.r_gross.sum()))
        return r
    save(agg3(with_all(u), ["pair", "grp"], fn, [("p_mfe_ge3", "frac"), ("hold_q50_exit_ge2R", "rel")]), "D2_winner_run_length")


def table_E(t):
    p = t.copy()
    p["w"] = p.u1_grade.map(TIER)
    ad = p[p.unit > 1].copy()
    ad["post_valid"] = ad.mfe_55.notna()
    pairs_all = with_all(ad)

    def fn(s):
        v = s.full55
        return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_r_net=nm(s.r_net), win_gross=float((s.r_gross > 0).mean()),
                    mean_risk_atr=nm(s.risk_atr), mean_u1_R_at_add=nm(s.u1_r_at_add), mean_bars_after_u1=nm(s.u1_bar_gap),
                    mean_mfe21=nm(s.mfe_21), mean_mae21=nm(s.mae_21), mean_clr21=nm(s.clr_21),
                    p_reach1R_55=float((s.hit1[v] > 0).mean()) if v.any() else np.nan)
    save(agg3(pairs_all, ["pair", "grp", "unit"], fn, [("mean_r_gross", "sign"), ("mean_clr21", "sign")]), "E1_add_units")
    # positions with adds
    key = ["stem", "series_row", "pair", "pos_id"]
    u1 = p[p.unit == 1].set_index(key)
    ad["c_g"] = W_PYR * ad.r_gross
    ad["c_n"] = W_PYR * ad.r_net
    sums = ad.groupby(key).agg(n_adds=("unit", "size"), add_g=("c_g", "sum"), add_n=("c_n", "sum"))
    pos = u1.join(sums, how="inner").reset_index()
    pos["w1r_g"] = pos.w * pos.r_gross
    pos["w1r_n"] = pos.w * pos.r_net
    pos["tot_g"] = pos.w1r_g + pos.add_g
    pos["tot_n"] = pos.w1r_n + pos.add_n
    pos["grp"] = pd.Categorical(pos.grp, GRPS)

    def fp(s):
        win = s.r_gross > 0
        return dict(n=len(s), mean_n_adds=nm(s.n_adds), mean_u1_r_gross=nm(s.r_gross),
                    mean_add_contrib_in_u1R_gross=nm(s.add_g / s.w), mean_add_contrib_in_u1R_net=nm(s.add_n / s.w),
                    share_add_negative_gross=float((s.add_g < 0).mean()), share_add_negative_net=float((s.add_n < 0).mean()),
                    n_u1_winners=int(win.sum()),
                    share_winner_to_smaller_winner=float(((s.tot_g < s.w1r_g) & (s.tot_g > 0) & win).sum() / max(win.sum(), 1)),
                    share_winner_to_loser=float(((s.tot_g <= 0) & win).sum() / max(win.sum(), 1)),
                    mean_pos_with_add_in_u1R=nm(s.tot_g / s.w), mean_u1_only_in_u1R=nm(s.r_gross),
                    mean_pos_with_add_net_in_u1R=nm(s.tot_n / s.w), mean_u1_only_net_in_u1R=nm(s.r_net))
    save(agg3(with_all(pos), ["pair", "grp"], fp, [("mean_add_contrib_in_u1R_gross", "sign"), ("share_add_negative_gross", "frac")]),
         "E2_position_with_add_dilution")
    # add conditions (one-way)
    ad2 = pairs_all.copy()
    ad2["b_u1R"] = pd.cut(ad2.u1_r_at_add, [-np.inf, 1, 2, 3, np.inf], labels=["<1R", "1-2R", "2-3R", ">=3R"]).astype(str)
    ad2["b_gap"] = pd.cut(ad2.u1_bar_gap, [-np.inf, 8, 13, 21, np.inf], labels=["<=8", "9-13", "14-21", ">21"]).astype(str)
    ad2["b_risk"] = pd.cut(ad2.risk_atr, [0, 0.8, 1.2, 2, np.inf], labels=["<0.8ATR", "0.8-1.2", "1.2-2", ">2ATR"]).astype(str)
    ad2["c_g"] = W_PYR * ad2.r_gross
    rows = []
    for feat in ("b_u1R", "b_gap", "b_risk"):
        def fa(s):
            return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_r_net=nm(s.r_net), win_gross=float((s.r_gross > 0).mean()),
                        mean_clr21=nm(s.clr_21), mean_mfe21=nm(s.mfe_21), mean_mae21=nm(s.mae_21))
        a = agg3(ad2, ["pair", "grp", feat], fa, [("mean_r_gross", "sign"), ("mean_clr21", "sign")])
        a = a.rename(columns={feat: "bucket"})
        a.insert(2, "feature", feat)
        rows.append(a)
    save(pd.concat(rows, ignore_index=True), "E3_add_conditions")


def bucketize(u):
    d = u.copy()
    d["f_atrp"] = d.f_atrp
    B = {}
    B["grade"] = d.grade.map({1: "g1 C", 2: "g2 B", 3: "g3 A", 4: "g4 A+"})
    core = np.select([d.grade == 1, (d.grade == 2) & d.f_exh, d.grade == 2, d.grade == 3, d.grade == 4],
                     ["1 EMA only", "2 EMA+%R", "3 EMA+S/R", "4 all three", "5 all three+vol"], "?")
    B["core"] = pd.Series(core, index=d.index)
    B["adx"] = pd.cut(d.f_adx, [-1, 20, 25, 35, 1000], labels=["<20", "20-25", "25-35", ">=35"]).astype(str)
    B["chop"] = pd.cut(d.f_chop, [-1e9, 38.2, 50, 61.8, 1e9], labels=["<38.2", "38.2-50", "50-61.8", ">=61.8"]).astype(str)
    B["atr_pct252"] = pd.cut(d.f_atrp, [-1, 25, 50, 75, 101], labels=["0-25", "25-50", "50-75", "75-100"]).astype(str)
    B["ema_dist_atr"] = pd.cut(d.f_emadist, [-1e9, -1, 0, 1, 2, 1e9], labels=["<-1", "-1..0", "0..1", "1..2", ">2"]).astype(str)
    B["htf_ema50_slope"] = d.f_htf.map({1.0: "with trade", -1.0: "against", 0.0: "flat"}).fillna("na")
    B["rej_range_atr"] = pd.cut(d.f_rej, [0, 0.75, 1.0, 1.5, 2.5, 1e9], labels=["<0.75", "0.75-1", "1-1.5", "1.5-2.5", ">=2.5"]).astype(str)
    B["stop_dist_atr"] = pd.cut(d.risk_atr, [0, 1.5, 2.0, 2.5, 3.0, 1e9], labels=["<1.5", "1.5-2", "2-2.5", "2.5-3", ">=3"]).astype(str)
    B["dir"] = d.dir
    hr = d.f_hour.astype(int).astype(str).str.zfill(2)
    B["hour_warsaw"] = hr.where(d.pair != "1W-1D", "na")
    return d, B


def table_F(u):
    d, B = bucketize(u)
    d["clr21_atr"] = d.clr_21 * d.risk_atr
    d["excess21_atr"] = d.clr21_atr - d.direction * d.drift21_atr
    rows = []
    for feat, b in B.items():
        x = d.assign(bucket=b.values)
        x = x[x.bucket != "na"] if feat == "hour_warsaw" else x
        x = x[x.bucket.notna() & (x.bucket != "nan")]
        x = with_all(x)

        def fn(s):
            return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_r_net=nm(s.r_net), win_gross=float((s.r_gross > 0).mean()),
                        mean_clr21=nm(s.clr_21), p_clr21_pos=float((s.clr_21 > 0).mean()), mean_mfe21=nm(s.mfe_21),
                        mean_mae21=nm(s.mae_21), mean_excess21_atr=nm(s.excess21_atr))
        a = agg3(x, ["pair", "grp", "bucket"], fn, [("mean_r_gross", "sign"), ("mean_clr21", "sign"), ("mean_excess21_atr", "sign")])
        a.insert(2, "feature", feat)
        rows.append(a)
    save(pd.concat(rows, ignore_index=True), "F_entry_context_one_way")

    def f0(s):
        return dict(n=len(s), mean_r_gross=nm(s.r_gross), mean_clr21=nm(s.clr_21), mean_clr21_atr=nm(s.clr21_atr),
                    mean_signed_drift21_atr=nm(s.direction * s.drift21_atr), mean_excess21_atr=nm(s.excess21_atr))
    save(agg3(with_all(d), ["pair", "grp", "dir"], f0, [("mean_r_gross", "sign"), ("mean_excess21_atr", "sign")]),
         "F0_direction_vs_drift")


def main():
    t = load()
    u = t[t.unit == 1].copy()
    table_0(u).pipe(save, "T0_baseline_unit1")
    table_A(u)
    table_B(u)
    table_C(u)
    table_D(u)
    table_D2(u)
    table_E(t)
    table_F(u)


# ------------------------------------------------------------------------------------------- figures
def _footer(fig):
    m = json.loads((OUT / "build_meta.json").read_text())
    h = ", ".join(f"{k} {v}" for k, v in m["data_hashes"].items())
    fig.text(0.01, 0.005, f"run ID {RUN} | train windows only | S1-0001 BASE config=1, unit-1 unless stated | data hash prefixes: {h}",
             fontsize=6.5, color="#555")


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False})
    return plt


def rd(name):
    return pd.read_csv(OUT / f"{name}.csv")


ORDER = {"adx": ["<20", "20-25", "25-35", ">=35"], "chop": ["<38.2", "38.2-50", "50-61.8", ">=61.8"],
         "atr_pct252": ["0-25", "25-50", "50-75", "75-100"], "ema_dist_atr": ["<-1", "-1..0", "0..1", "1..2", ">2"],
         "htf_ema50_slope": ["against", "with trade"], "stop_dist_atr": ["<1.5", "1.5-2", "2-2.5", "2.5-3", ">=3"], "rej_range_atr": ["<0.75", "0.75-1", "1-1.5", "1.5-2.5", ">=2.5"],
         "grade": ["g1 C", "g2 B", "g3 A", "g4 A+"],
         "core": ["1 EMA only", "2 EMA+%R", "3 EMA+S/R", "4 all three", "5 all three+vol"]}


def figs():
    plt = _plt()
    FIG.mkdir(parents=True, exist_ok=True)
    cols = dict(zip(GRPS + ["ALL"], ["#1b6ca8", "#b8860b", "#8e44ad", "#2e8b57", "#c0392b", "#7f8c8d", "#000000"]))
    pairs = ["1W-1D", "1D-1H", "1D-4H"]
    # A
    A = rd("A2_excursions_pair_grp")
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for a, p in zip(ax, pairs):
        for g in GRPS:
            s = A[(A.pair == p) & (A.grp == g)].sort_values("hz")
            if len(s) and s.n.max() >= THIN:
                a.plot(s.hz, s.med_mfe_R, "-o", ms=3, color=cols[g], label=g)
                a.plot(s.hz, s.med_mae_R, "--", color=cols[g])
        a.set_xscale("log"); a.set_title(f"{p}: median MFE (solid) / MAE (dashed), R", fontsize=8); a.set_xlabel("bars from fill")
    ax[0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "A_median_mfe_mae.png", dpi=130); plt.close(fig)
    # B
    B = rd("B1_stop_tradeoff")
    fig, ax = plt.subplots(2, 3, figsize=(12, 6.2))
    for j, p in enumerate(pairs):
        for g in ["fx", "crypto", "index", "us_stock", "ALL"]:
            s = B[(B.pair == p) & (B.grp == g) & (B.stop_type == "R")].sort_values("stop_width")
            if len(s) and s.n.min() >= THIN:
                ax[0, j].plot(s.cut_lose, s.surv_win2, "-o", ms=3, color=cols[g], label=g)
                ax[1, j].plot(s.stop_width, s.exp21_perrisk, "-o", ms=3, color=cols[g], label=g)
        ax[0, j].set_xlabel("share of never-+1R losers cut (MAE55 >= stop)"); ax[0, j].set_ylabel("share of +2R winners surviving")
        ax[0, j].set_title(f"{p}: stop widths 0.5..2.0 x script stop (left = wide stop, right = narrow)", fontsize=7)
        ax[1, j].axhline(0, color="k", lw=.5); ax[1, j].set_xlabel("stop width x script stop"); ax[1, j].set_ylabel("E[R per risk], fixed stop, exit bar 21")
    ax[0, 0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "B_stop_tradeoff.png", dpi=130); plt.close(fig)
    # C
    C = rd("C1_bars_to_target")
    C2 = rd("C2_time_stop_conditional")
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
    hz = [3, 5, 8, 13, 21, 34]
    for g in ["fx", "crypto", "index", "us_stock", "ALL"]:
        s = C[(C.pair == "1W-1D") & (C.grp == g)]
        if len(s) and s.n.iloc[0] >= THIN:
            ax[0].plot(hz + [55], [s[f"p_reach1R_by{h}"].iloc[0] for h in hz] + [s.p_reach1R_55.iloc[0]], "-o", ms=3, color=cols[g], label=g)
    ax[0].set_title("1W-1D: share reaching +1R by bar n", fontsize=8); ax[0].legend(fontsize=6)
    for g in ["fx", "us_stock", "ALL"]:
        s = C[(C.pair == "1D-1H") & (C.grp == g)]
        if len(s) and s.n.iloc[0] >= THIN:
            ax[1].plot(hz + [55], [s[f"p_reach1R_by{h}"].iloc[0] for h in hz] + [s.p_reach1R_55.iloc[0]], "-o", ms=3, color=cols[g], label=g)
    ax[1].set_title("1D-1H: share reaching +1R by bar n", fontsize=8)
    for p, mk in zip(pairs, "os^"):
        s = C2[(C2.grp == "ALL") & (C2.pair == p)].sort_values("k")
        ax[2].plot(s.k, s.hold_minus_exit, "-" + mk, label=p)
    ax[2].axhline(0, color="k", lw=.5); ax[2].set_title("time stop: E[hold to 21, 1R stop] - E[exit at close k] | below 0R & alive", fontsize=7)
    ax[2].set_xlabel("k"); ax[2].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "C_time.png", dpi=130); plt.close(fig)
    # D
    D = rd("D_management_capture")
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
    for a, p in zip(ax, pairs):
        s = D[(D.pair == p) & (D.grp == "ALL") & (D.reason.astype(str) != "ALL")]
        s = s[s.n >= 50]
        xs = np.arange(len(s))
        a.bar(xs - .2, s.capture, .4, label="capture (sum R / sum MFE in hold)", color="#1b6ca8")
        a.bar(xs + .2, s.p_post_ge2R, .4, label="share reaching +2R in 55 bars after exit", color="#c0392b")
        a.set_xticks(xs); a.set_xticklabels([f"r{int(r)}\nn={n}" for r, n in zip(s.reason, s.n)], fontsize=6)
        a.set_title(f"{p} by exit reason", fontsize=8)
    ax[0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "D_capture_by_reason.png", dpi=130); plt.close(fig)
    # E
    E1 = rd("E1_add_units"); E3 = rd("E3_add_conditions")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for p, mk in zip(pairs, "os^"):
        s = E1[(E1.pair == p) & (E1.grp == "ALL")]
        ax[0].plot(s.unit, s.mean_r_gross, "-" + mk, label=f"{p} gross"); ax[0].plot(s.unit, s.mean_r_net, "--" + mk, label=f"{p} net")
    ax[0].set_title("mean R per unit (own risk), by unit number", fontsize=8); ax[0].axhline(0, color="k", lw=.5); ax[0].legend(fontsize=6)
    s = E3[(E3.feature == "b_u1R") & (E3.grp == "ALL")]
    order = ["<1R", "1-2R", "2-3R", ">=3R"]
    for p, mk in zip(pairs, "os^"):
        q = s[s.pair == p].set_index("bucket").reindex(order)
        ax[1].plot(order, q.mean_r_gross, "-" + mk, label=p)
    ax[1].set_title("add: own R vs unit-1 open R at the add signal", fontsize=8); ax[1].axhline(0, color="k", lw=.5); ax[1].legend(fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "E_pyramids.png", dpi=130); plt.close(fig)
    # F
    F = rd("F_entry_context_one_way")
    feats = ["adx", "chop", "atr_pct252", "ema_dist_atr", "htf_ema50_slope", "rej_range_atr", "grade", "core"]
    fig, ax = plt.subplots(2, 4, figsize=(14, 6.5))
    for a, ft in zip(ax.ravel(), feats):
        for p, mk, col in zip(pairs, "os^", ["#1b6ca8", "#c0392b", "#2e8b57"]):
            s = F[(F.feature == ft) & (F.pair == p) & (F.grp == "ALL")].copy()
            order = ORDER.get(ft)
            s["o"] = s.bucket.map({b: i for i, b in enumerate(order)}) if order else range(len(s))
            s = s.sort_values("o")
            s = s[s.n >= THIN]
            a.plot(s.bucket, s.mean_r_gross, "-" + mk, color=col, label=p)
            a.plot(s.bucket, s.mean_r_gross_h1, ":", color=col, alpha=.6); a.plot(s.bucket, s.mean_r_gross_h2, "--", color=col, alpha=.6)
        a.axhline(0, color="k", lw=.5); a.set_title(f"{ft}: mean gross R (dotted h1, dashed h2)", fontsize=7); a.tick_params(axis="x", labelsize=6, rotation=30)
    ax[0, 0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "F_context.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    for a, p in zip(ax, ["1D-1H", "1D-4H"]):
        for g in ["fx", "us_stock", "crypto", "ALL"]:
            s = F[(F.feature == "hour_warsaw") & (F.pair == p) & (F.grp == g) & (F.n >= THIN)].sort_values("bucket")
            a.plot(s.bucket.astype(str), s.mean_r_gross, "-o", ms=3, color=cols[g], label=g)
        a.axhline(0, color="k", lw=.5); a.set_title(f"{p}: gross R by Warsaw-clock hour of signal bar (n>=300)", fontsize=8); a.tick_params(axis="x", labelsize=6)
    ax[0].legend(fontsize=6); fig.tight_layout(rect=(0, 0.03, 1, 1)); _footer(fig); fig.savefig(FIG / "F_hour.png", dpi=130); plt.close(fig)
    print("figures done")


if __name__ == "__main__":
    main()
    figs()
