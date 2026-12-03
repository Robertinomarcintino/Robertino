# -*- coding: utf-8 -*-
"""Stage 1a (event study), 1b (trade evaluation of part-A passers) and 1c (gradient-boosting filter) for one
cell = (timeframe, track, group). Reads and writes the per-instrument cache in ``rawdir`` (.npz)."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from research.p3_search import harness as H
from research.p3_search import mining as M
from sim import screen

ML_MIN_EVENTS_A = 20000
ML_PURGE_BARS = 64
ML_PERM_ROWS = 100000
ML_PERM_REPEATS = 3
MAX_1B_PER_CELL = 200
N_RESAMPLES_1B = 500
TOPQ = (("top10", 0.90), ("top2", 0.98))


# ------------------------------------------------------------------------------------------
# cache build
# ------------------------------------------------------------------------------------------
def build_cache(cell: dict, rawdir: Path) -> tuple:
    """Per instrument: bars -> X, outcomes -> npz. Returns (metas, errors)."""
    from research.p3_atlas import common as C
    st, _ = C.cost_tables()
    metas, errors = [], []
    tf = cell["tf"]
    for row in cell["rows"]:
        sym = row["symbol"]
        try:
            u = H.load_unit(row["file_name"], tf)
            assert u.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s %s" % (sym, tf)
            if len(u) < 50:
                raise ValueError("fewer than 50 bars")
            if sym not in st.tables or not np.isfinite(st.overall.get(sym, np.nan)):
                raise KeyError("no spread statistics for %s" % sym)
            comm, known = C.commission_price_table(sym)
            outs, n_fail = H.unit_outcomes(u, sym, tf, st, comm[sym])
            X = H.build_X(u, tf)
            path = rawdir / ("%s_%s_%s_%s.npz" % (tf, cell["track"], cell["group"], row["file_name"]))
            t = u["time"].to_numpy(np.int64)
            H.write_cache(path, t, X, outs, {"commission_known": known, "n_entry_fail": n_fail})
            metas.append({"symbol": sym, "path": str(path), "t0": int(t[0]), "t1": int(t[-1]), "n": int(len(t)),
                          "commission_known": bool(known), "n_entry_fail": n_fail})
        except H.NoHistory as e:
            errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": sym,
                           "error": "NoHistory (D-034): %s" % e})
        except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
            errors.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": sym,
                           "error": "%s: %s" % (type(e).__name__, e)})
    return metas, errors


# ------------------------------------------------------------------------------------------
# 1a
# ------------------------------------------------------------------------------------------
def stage_1a(cell: dict, metas: list, bnd: int) -> tuple:
    """(definitions DataFrame, baseline DataFrame, cell info dict)."""
    tf, tr, grp = cell["tf"], cell["track"], cell["group"]
    w0 = int(min(M.week_index(m["t0"]) for m in metas))
    w1 = int(max(M.week_index(m["t1"]) for m in metas))
    agg = M.CellAgg(w0, w1 - w0 + 1)
    for m in metas:
        z = H.read_cache(m["path"])
        t = z["t"]
        codes = M.codes_matrix(z["X"])
        wk = M.week_index(np.append(t[1:], t[-1]))
        for e in M.EXITS:
            for d in M.DIRECTIONS:
                r, bh = z["%s_%s_r" % (e, d)], z["%s_%s_bh" % (e, d)].astype(np.float64)
                vA, vB = M.split_valid(t, r, bh, bnd)
                agg.add((e, d, "A"), codes, r, wk, vA)
                agg.add((e, d, "B"), codes, r, wk, vB)
    names, bins = agg.feature_of_row()
    is_all = names == M.ALL_NAME
    frames, base_rows = [], []
    for e in M.EXITS:
        for d in M.DIRECTIONS:
            sA, sB = agg.stats((e, d, "A")), agg.stats((e, d, "B"))
            nall = sA["n"] + sB["n"]
            gp, gl = sA["gp"] + sB["gp"], sA["gl"] + sB["gl"]
            nwin, nneg = sA["nwin"] + sB["nwin"], sA["nneg"] + sB["nneg"]
            with np.errstate(all="ignore"):
                pf = np.where(gl < 0, gp / -gl, np.where(gp > 0, np.inf, np.nan))
                rr = (gp / nwin) / (-gl / nneg)
                wr = nwin / nall
            base = {"tf": tf, "track": tr, "group": grp, "direction": d, "exit": e}
            for p, s in (("A", sA), ("B", sB)):
                for k, col in (("n", "n"), ("mean", "mean_r"), ("t", "t"), ("weeks", "weeks"),
                               ("share_pos", "share_pos"), ("n_inst", "n_inst")):
                    base["%s_%s" % (col, p)] = float(s[k][is_all][0])
            base_rows.append(base)
            keep = (~is_all) & (nall > 0)
            df = pd.DataFrame({
                "tf": tf, "track": tr, "group": grp, "feature": names[keep],
                "bin": bins[keep], "direction": d, "exit": e,
                "n_A": sA["n"][keep], "mean_r_A": sA["mean"][keep], "t_A": sA["t"][keep],
                "weeks_A": sA["weeks"][keep], "share_pos_A": sA["share_pos"][keep], "n_inst_A": sA["n_inst"][keep],
                "n_B": sB["n"][keep], "mean_r_B": sB["mean"][keep], "t_B": sB["t"][keep],
                "weeks_B": sB["weeks"][keep], "share_pos_B": sB["share_pos"][keep], "n_inst_B": sB["n_inst"][keep],
                "n_all": nall[keep], "win_rate": wr[keep], "profit_factor": pf[keep], "reward_risk": rr[keep]})
            df["bin_label"] = [M.bin_label(f, int(b)) for f, b in zip(df["feature"], df["bin"])]
            for p in ("A", "B"):
                df["base_mean_r_" + p] = base["mean_r_" + p]
                df["base_t_" + p] = base["t_" + p]
                df["excess_r_" + p] = df["mean_r_" + p] - base["mean_r_" + p]
            frames.append(df)
    defs = pd.concat(frames, ignore_index=True)
    defs["pass_A"] = M.pass_a(defs)
    defs["survivor"] = defs["pass_A"] & M.pass_b(defs)
    basedf = pd.DataFrame(base_rows)
    bT32 = basedf[(basedf["exit"] == "T32") & (basedf["direction"] == "long")].iloc[0]
    info = {"tf": tf, "track": tr, "group": grp, "n_instruments": len(metas), "n_bars": int(sum(m["n"] for m in metas)),
            "n_entry_fail_bars": int(sum(m["n_entry_fail"] for m in metas)),
            "n_spread_only": int(sum(not m["commission_known"] for m in metas)),
            "events_A_T32_long": float(bT32["n_A"]), "events_B_T32_long": float(bT32["n_B"]),
            "weeks_A": float(bT32["weeks_A"]), "weeks_B": float(bT32["weeks_B"])}
    return defs, basedf, info


# ------------------------------------------------------------------------------------------
# 1b
# ------------------------------------------------------------------------------------------
def stage_1b(cell: dict, metas: list, defs: pd.DataFrame, bnd: int, seed: int, n_res: int = N_RESAMPLES_1B,
             cap: int = MAX_1B_PER_CELL) -> pd.DataFrame:
    """Trade-level evaluation (screen.trades_from_mask, summarise, random_benchmark) of the part-A passers
    (at most ``cap`` with the highest A t-statistic)."""
    pas = defs[defs["pass_A"]].sort_values("t_A", ascending=False).head(cap).reset_index(drop=True)
    if len(pas) == 0:
        return pd.DataFrame()
    fidx = {nm: k for k, nm in enumerate(M.STATE_COLUMNS)}
    store = {}
    for m in metas:
        z = H.read_cache(m["path"])
        codes = M.codes_matrix(z["X"])
        osets, valid = {}, {}
        for e in M.EXITS:
            osets[e] = H.outcome_set(z, e, m["symbol"])
            for d in M.DIRECTIONS:
                valid[(e, d)] = M.split_valid(z["t"], z["%s_%s_r" % (e, d)], z["%s_%s_bh" % (e, d)].astype(np.float64), bnd)
        store[m["symbol"]] = (codes, osets, valid)
    rows = []
    for k, p in pas.iterrows():
        e, d, f, b = p["exit"], p["direction"], int(fidx[p["feature"]]), int(p["bin"])
        rec = {c: p[c] for c in ("tf", "track", "group", "feature", "bin", "bin_label", "direction", "exit",
                                 "n_A", "mean_r_A", "t_A", "share_pos_A", "n_B", "mean_r_B", "t_B", "share_pos_B",
                                 "base_mean_r_A", "base_mean_r_B", "excess_r_A", "excess_r_B", "survivor")}
        for pi, part in enumerate(("A", "B")):
            items = {}
            for sym, (codes, osets, valid) in store.items():
                st_mask = codes[:, f] == b
                vd = valid[(e, d)][pi]
                v_both = valid[(e, "long")][pi] & valid[(e, "short")][pi]
                mk = st_mask & vd
                items[sym] = (osets[e], mk if d == "long" else None, mk if d == "short" else None, v_both)
            gr = screen.screen_group(items, n_resamples=n_res, seed=seed)
            s = gr.summary
            bm = gr.bench_means
            fin = bm[np.isfinite(bm)] if bm is not None else np.array([])
            rec.update({
                "trades_%s" % part: s["n"], "win_rate_%s" % part: s["win_rate"], "pf_%s" % part: s["profit_factor"],
                "rr_%s" % part: s["reward_to_risk"], "trade_mean_r_%s" % part: s["mean_r"],
                "trade_t_%s" % part: s["t_stat"], "top5_share_%s" % part: s["top5_share"],
                "share_instr_pos_%s" % part: s["share_symbols_positive"],
                "bench_mean_%s" % part: float(fin.mean()) if len(fin) else np.nan,
                "bench_p05_%s" % part: float(np.percentile(fin, 5)) if len(fin) else np.nan,
                "bench_p95_%s" % part: float(np.percentile(fin, 95)) if len(fin) else np.nan,
                "bench_pctile_%s" % part: gr.bench_percentile})
        rec["n_resamples"], rec["seed"] = n_res, seed
        rows.append(rec)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------
# 1c
# ------------------------------------------------------------------------------------------
def _side_data(metas, bnd, side: str, rank_a_col: int):
    """Stack all instruments: X, y, week, instrument id, part (0 A, 1 B), usable for one side (T32)."""
    Xs, ys, wk, iid, part = [], [], [], [], []
    for k, m in enumerate(metas):
        z = H.read_cache(m["path"])
        t = z["t"]
        n = len(t)
        r, bh = z["T32_%s_r" % side], z["T32_%s_bh" % side].astype(np.float64)
        vA, vB = M.split_valid(t, r, bh, bnd)
        ib = int(np.searchsorted(t, bnd, side="left"))              # first bar of part B
        purge = np.arange(n) >= ib - ML_PURGE_BARS
        has_hist = np.isfinite(z["X"][:, rank_a_col])
        use_a = vA & ~purge & has_hist
        use_b = vB & has_hist
        sel = use_a | use_b
        Xs.append(z["X"][sel])
        ys.append(r[sel])
        wk.append(M.week_index(np.append(t[1:], t[-1]))[sel])
        iid.append(np.full(int(sel.sum()), k, np.int32))
        part.append(np.where(use_b[sel], 1, 0).astype(np.int8))
    return (np.concatenate(Xs), np.concatenate(ys), np.concatenate(wk), np.concatenate(iid), np.concatenate(part))


def _sel_stats(mask, y, wk, iid, n_inst):
    if mask.sum() == 0:
        return {"n": 0, "mean_r": np.nan, "t": np.nan, "weeks": 0, "share_pos": np.nan}
    t, W, mean = M.weekly_t_events(wk[mask], y[mask])
    s = np.bincount(iid[mask], y[mask], n_inst)
    c = np.bincount(iid[mask], minlength=n_inst)
    return {"n": int(mask.sum()), "mean_r": mean, "t": t, "weeks": W,
            "share_pos": float((s[c > 0] > 0).mean())}


def stage_1c(cell: dict, metas: list, bnd: int, seed: int) -> tuple:
    """Two gradient-boosting models per qualifying cell. Returns (results DataFrame, importance DataFrame, info)."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.inspection import permutation_importance
    rank_a = M.ALL_FEATURES.index("A")
    res, imps = [], []
    for side in M.DIRECTIONS:
        t0 = time.time()
        X, y, wk, iid, part = _side_data(metas, bnd, side, rank_a)
        a, b = part == 0, part == 1
        n_a = int(a.sum())
        if n_a < ML_MIN_EVENTS_A:
            return pd.DataFrame(), pd.DataFrame(), {"skipped": "events in part A %d < %d" % (n_a, ML_MIN_EVENTS_A)}
        model = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=200,
                                              early_stopping=False, random_state=seed)
        model.fit(X[a], y[a])
        pa, pb = model.predict(X[a]), model.predict(X[b])
        n_inst = len(metas)
        base_b = _sel_stats(np.ones(int(b.sum()), bool), y[b], wk[b], iid[b], n_inst)
        base_a = _sel_stats(np.ones(n_a, bool), y[a], wk[a], iid[a], n_inst)
        for nm, q in TOPQ:
            thr = float(np.quantile(pa, q))
            sb = _sel_stats(pb >= thr, y[b], wk[b], iid[b], n_inst)
            sa = _sel_stats(pa >= thr, y[a], wk[a], iid[a], n_inst)
            res.append({"tf": cell["tf"], "track": cell["track"], "group": cell["group"], "side": side,
                        "selection": nm, "quantile": q, "threshold_from_A": thr, "events_A_train": n_a,
                        "events_B": int(b.sum()),
                        "n_B_selected": sb["n"], "share_B_selected": sb["n"] / max(int(b.sum()), 1),
                        "mean_r_B": sb["mean_r"], "t_B": sb["t"], "weeks_B": sb["weeks"],
                        "share_pos_B": sb["share_pos"], "base_mean_r_B_all_events": base_b["mean_r"],
                        "base_t_B_all_events": base_b["t"], "excess_r_B": sb["mean_r"] - base_b["mean_r"],
                        "n_A_selected_insample": sa["n"], "mean_r_A_insample": sa["mean_r"],
                        "base_mean_r_A": base_a["mean_r"], "seed": seed, "wall_s": round(time.time() - t0, 1)})
        rng = np.random.default_rng(seed)
        nb = int(b.sum())
        pick = np.sort(rng.choice(nb, size=min(ML_PERM_ROWS, nb), replace=False))
        Xb, yb = X[b][pick], y[b][pick]
        pi = permutation_importance(model, Xb, yb, n_repeats=ML_PERM_REPEATS, random_state=seed,
                                    scoring="neg_mean_squared_error", n_jobs=1)
        order = np.argsort(-pi.importances_mean)[:10]
        for rank, j in enumerate(order):
            imps.append({"tf": cell["tf"], "track": cell["track"], "group": cell["group"], "side": side,
                         "rank": rank + 1, "feature": M.ALL_FEATURES[j],
                         "importance_mean_mse_increase": float(pi.importances_mean[j]),
                         "importance_std": float(pi.importances_std[j]), "rows_used": int(len(pick))})
    return pd.DataFrame(res), pd.DataFrame(imps), {"events_A_train": n_a}


def events_in_a(metas, bnd) -> int:
    """Part-A T32 long events with a feature history (the 1c eligibility count) without loading X twice."""
    rank_a = M.ALL_FEATURES.index("A")
    tot = 0
    for m in metas:
        z = H.read_cache(m["path"])
        vA, _ = M.split_valid(z["t"], z["T32_long_r"], z["T32_long_bh"].astype(np.float64), bnd)
        tot += int((vA & np.isfinite(z["X"][:, rank_a])).sum())
    return tot
