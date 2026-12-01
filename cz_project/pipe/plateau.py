"""Plateau check (PREREG 11): one-step neighbourhood of every numeric (integer / float) parameter of a
candidate, one at a time (step = 10% of the range for floats, +-1 for integers, clipped to the bounds), plus the
3x3 grid of the two most sensitive parameters, evaluated on the given window with the universe portfolio at base
cost.  Toggles / categorical modes are not 'numeric' and are not stepped.  Every neighbour is a variant that
counts in N: neighbours are written to variants.json.

Usage: python -m pipe.plateau --candidate <id> --forward runs/S2-0001/forward_configs.json --window validation \
          --out runs/S3-0001/plateau --n-total N [--jobs 4]
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sim import fastsim as fs

from . import evalcore, optimize, portfolio, run_stage, validate, windows
import pandas as _pd

NUMERIC = [n for n in optimize.SEARCHED if fs.BOUNDS[n][2] in ("i", "f")]


def step_of(n):
    lo, hi, kind = fs.BOUNDS[n]
    return 1.0 if kind == "i" else 0.1 * (hi - lo)


def moved(vec, n, k):
    lo, hi, kind = fs.BOUNDS[n]
    v = vec.copy()
    x = v[fs.IDX[n]]
    if np.isnan(x):
        x = 0.5 * (lo + hi)
    x = min(max(x + k * step_of(n), lo), hi)
    v[fs.IDX[n]] = round(x) if kind == "i" else x
    return optimize.repair(v)


def vkey(v):
    v = fs.pad_vector(v)
    if np.array_equal(v[fs.N_LEGACY:], fs.default_vector()[fs.N_LEGACY:]):
        v = v[:fs.N_LEGACY]      # keys of pre-P2-0003 (legacy-length) vectors stay unchanged
    return hashlib.sha1(np.nan_to_num(v, nan=-9e9).round(9).tobytes()).hexdigest()[:16]


def evaluate_vec(uni, vec, window):
    df = uni.trades(vec)
    W = df[df.in_win] if len(df) else df
    m = uni.meta
    if not len(W):
        return dict(net_r=0.0, pf=np.nan, trades=0)
    pm, _ = portfolio.run(W, int(m.w0.min()), int(m.w1.max()))
    return dict(net_r=pm["net_r"], pf=pm["pf"], trades=pm["trades"])


def plateau(uni, vec, window, log=print):
    base = evaluate_vec(uni, vec, window)
    seen = {vkey(vec): base}
    rows = []
    sens = {}
    for n in NUMERIC:
        diffs = []
        for k in (-1, 1):
            v = moved(vec, n, k)
            key = vkey(v)
            if key == vkey(vec):
                continue
            if key not in seen:
                seen[key] = evaluate_vec(uni, v, window)
            r = seen[key]
            rows.append(dict(kind="oat", p1=n, d1=k, v1=v[fs.IDX[n]], p2="", d2=0, v2=np.nan, vec=key, **r))
            diffs.append(abs(r["net_r"] - base["net_r"]))
        sens[n] = max(diffs) if diffs else 0.0
    top = sorted(sens, key=lambda n: (-sens[n], n))[:2]
    if len(top) == 2:
        a, b = top
        for ka in (-1, 0, 1):
            for kb in (-1, 0, 1):
                if ka == 0 and kb == 0:
                    continue
                v = moved(moved(vec, a, ka), b, kb)
                key = vkey(v)
                if key == vkey(vec):
                    continue
                if key not in seen:
                    seen[key] = evaluate_vec(uni, v, window)
                rows.append(dict(kind="grid", p1=a, d1=ka, v1=v[fs.IDX[a]], p2=b, d2=kb, v2=v[fs.IDX[b]], vec=key,
                                 **seen[key]))
    t = pd.DataFrame(rows)
    uniq = t.drop_duplicates("vec")
    summ = dict(candidate_net_r=base["net_r"], n_variants_evaluated=len(seen) - 1, sensitive_params=top,
                share_neighbours_positive=float((uniq.net_r > 0).mean()) if len(uniq) else float("nan"),
                median_neighbour_net_r=float(uniq.net_r.median()) if len(uniq) else float("nan"))
    summ["median_share_of_candidate"] = (summ["median_neighbour_net_r"] / base["net_r"]
                                         if base["net_r"] > 0 else float("nan"))
    summ["pass"] = bool(summ["share_neighbours_positive"] >= 0.80 and summ["median_share_of_candidate"] >= 0.50)
    return t, summ, sorted(seen)


# ============================================================================ cycle-2 candidates (portfolio v2)
GATE_PARAMS = ("sig_mom_thr", "sig_mom_n", "min_init_stop_atr", "ema200_slope_thr")
INT_EXTRA = ("sig_mom_n",)


def c2_params(vecs):
    """numeric parameters that differ from the Config defaults in any study vector, plus the gate thresholds
    where active (value > 0).  Categorical / toggle fields are not stepped."""
    dflt = fs.default_vector()
    names = []
    for n in fs.PARAM_NAMES:
        kind = fs.BOUNDS[n][2] if n in fs.BOUNDS else "f"
        if kind in ("b", "c") or n in ("pyr_gate", "zero_vol_mode", "direction"):
            continue
        for v in vecs.values():
            x, d = v[fs.IDX[n]], dflt[fs.IDX[n]]
            diff = (np.isnan(x) != np.isnan(d)) or (not np.isnan(x) and x != d)
            if diff or (n in GATE_PARAMS and x > 0):
                if n == "sig_mom_n" and not any(vv[fs.IDX["sig_mom_thr"]] > 0 for vv in vecs.values()):
                    break
                names.append(n)
                break
    return names


def c2_moved(vec, n, k):
    x = vec[fs.IDX[n]]
    if n in fs.BOUNDS:
        return moved(vec, n, k)
    kind_int = n in INT_EXTRA
    step = max(0.1 * abs(x), 1.0 if kind_int else 0.01)
    v = vec.copy()
    nx = max(x + k * step, 0.0)
    v[fs.IDX[n]] = round(nx) if kind_int else nx
    return optimize.repair(v)


def eval_c2(unis, vecs, f, days, window):
    """unis: {study: (Universe, study dict)}; vecs: {study: vector}.  -> v2 metrics on the window"""
    parts = []
    for key, (u, st) in unis.items():
        df = u.trades(vecs[key])
        if len(df):
            W = df[df.in_win].copy()
            W["inst"] = st["pair"] + ":" + W.symbol
            parts.append(W)
    if not parts:
        return dict(net_ret_pct=0.0, net_r=0.0, pf=np.nan, trades=0, max_dd_pct=0.0)
    W = _pd.concat(parts, ignore_index=True)
    m = portfolio.admit_v2(W.inst.to_numpy(), W.entry_ts.to_numpy(), W.exit_ts.to_numpy(), W.unit.to_numpy())
    r = portfolio.run_v2(W[m], days[0], days[1], f)
    return {k: r[k] for k in ("net_ret_pct", "net_r", "pf", "trades", "max_dd_pct")}


def plateau_c2(unis, vecs, f, days, window="validation"):
    names = c2_params(vecs)
    base = eval_c2(unis, vecs, f, days, window)

    def key(vs):
        return "|".join(vkey(vs[k]) for k in sorted(vs))
    seen = {key(vecs): base}
    rows, sens = [], {}
    for n in names:
        diffs = []
        for k in (-1, 1):
            vs = {s: (c2_moved(v, n, k) if (not np.isnan(v[fs.IDX[n]]) and (v[fs.IDX[n]] != fs.default_vector()[fs.IDX[n]]
                                                                             or n in GATE_PARAMS and v[fs.IDX[n]] > 0)) else v)
                  for s, v in vecs.items()}
            kk = key(vs)
            if kk == key(vecs):
                continue
            if kk not in seen:
                seen[kk] = eval_c2(unis, vs, f, days, window)
            rows.append(dict(kind="oat", p1=n, d1=k, p2="", d2=0, vec=kk, **seen[kk]))
            diffs.append(abs(seen[kk]["net_ret_pct"] - base["net_ret_pct"]))
        sens[n] = max(diffs) if diffs else 0.0
    top = sorted(sens, key=lambda n: (-sens[n], n))[:2]
    if len(top) == 2:
        a, b = top

        def mv(vs, n, k):
            return {s: (c2_moved(v, n, k) if k else v) for s, v in vs.items()}
        for ka in (-1, 0, 1):
            for kb in (-1, 0, 1):
                if ka == 0 and kb == 0:
                    continue
                vs = mv(mv(vecs, a, ka), b, kb)
                kk = key(vs)
                if kk == key(vecs):
                    continue
                if kk not in seen:
                    seen[kk] = eval_c2(unis, vs, f, days, window)
                rows.append(dict(kind="grid", p1=a, d1=ka, p2=b, d2=kb, vec=kk, **seen[kk]))
    t = _pd.DataFrame(rows)
    uniq = t.drop_duplicates("vec") if len(t) else t
    summ = dict(candidate_net_ret_pct=base["net_ret_pct"], parameters=names, n_variants_evaluated=len(seen) - 1,
                sensitive_params=top,
                share_neighbours_positive=float((uniq.net_ret_pct > 0).mean()) if len(uniq) else float("nan"),
                median_neighbour_net_ret_pct=float(uniq.net_ret_pct.median()) if len(uniq) else float("nan"))
    summ["median_share_of_candidate"] = (summ["median_neighbour_net_ret_pct"] / base["net_ret_pct"]
                                         if base["net_ret_pct"] > 0 else float("nan"))
    summ["pass"] = bool(summ["share_neighbours_positive"] >= 0.80 and summ["median_share_of_candidate"] >= 0.50)
    return t, summ, sorted(seen)


def main_c2(a):
    fz = json.loads(Path(a.frozen).read_text())["candidates"].get(a.candidate)
    if fz is None:
        raise SystemExit("candidate not found in frozen cycle-2 file")
    sts = {s["key"]: s for s in optimize.list_studies(a.splits)}
    unis, vecs = {}, {}
    try:
        for k in fz["studies"]:
            unis[k] = (evalcore.Universe(sts[k]["rows"], a.window, jobs=a.jobs), sts[k])
            vecs[k] = validate.vec_of(fz["params"][k])
        days = fz["window_days"]["validation" if a.window == "validation" else "train"]
        t, summ, keys = plateau_c2(unis, vecs, fz["f"], days, a.window)
    finally:
        for u, _ in unis.values():
            u.close()
    return t, summ, keys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--forward", default="runs/S3-0001/focus_forward_configs.json")
    ap.add_argument("--frozen", default="runs/C4-0001/frozen.json")
    ap.add_argument("--window", default="validation")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-total", type=int, required=True)
    ap.add_argument("--splits", default="runs/P1-0002/splits.parquet")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.window in windows.SEALED:
        raise SystemExit(f"REFUSED: '{a.window}' is read only by gate.py")
    if a.candidate.startswith("C4:"):
        t, summ, keys = main_c2(a)
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        safe = a.candidate.replace(":", "_")
        t.to_parquet(out / f"{safe}__plateau_grid.parquet", index=False)
        (out / f"{safe}__plateau_summary.json").write_text(json.dumps(summ, indent=1, default=str))
        (out / f"{safe}__variants.json").write_text(json.dumps(dict(
            candidate=a.candidate, window=a.window, n_variants=len(keys), n_total_before=a.n_total,
            n_total_after=a.n_total + len(keys) - 1, vector_keys=keys, git_commit=run_stage.git_info()), indent=1))
        print(json.dumps({k: summ[k] for k in ("n_variants_evaluated", "pass")}))
        return
    doc = json.loads(Path(a.forward).read_text())
    hit = [(k, c) for k, s in doc["studies"].items() for c in s["configs"] if validate.cand_id(k, c["name"]) == a.candidate]
    if not hit:
        raise SystemExit("candidate not found in forward file")
    key, c = hit[0]
    st = {s["key"]: s for s in optimize.list_studies(a.splits)}[key]
    uni = evalcore.Universe(st["rows"], a.window, jobs=a.jobs)
    try:
        t, summ, keys = plateau(uni, validate.vec_of(c["params"]), a.window)
    finally:
        uni.close()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    safe = a.candidate.replace("#", "_")
    t.to_parquet(out / f"{safe}__plateau_grid.parquet", index=False)
    (out / f"{safe}__plateau_summary.json").write_text(json.dumps(summ, indent=1, default=str))
    (out / f"{safe}__variants.json").write_text(json.dumps(dict(
        candidate=a.candidate, window=a.window, n_variants=len(keys), n_total_before=a.n_total,
        n_total_after=a.n_total + len(keys), vector_keys=keys, git_commit=run_stage.git_info()), indent=1))
    print(json.dumps({k: summ[k] for k in ("n_variants_evaluated", "pass")}))


if __name__ == "__main__":
    main()
