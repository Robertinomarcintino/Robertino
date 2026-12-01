"""Leakage tests (PREREG sec. 12 a, b).  Run:  python -m sim.leakage_tests [stem ...]

(a) Future-perturbation.  For sampled bars t, every chart bar after t and every HTF bar from
    the HTF bar that contains t onward (that bar's own OHLC still contains the future) is
    replaced by randomised values.  Features are recomputed on the perturbed arrays; the
    per-bar signal log (grades, stop, zone count, orders, equity) up to and including t must
    be identical to the unperturbed run.  The perturbed bars are a test-harness device only;
    no result anywhere uses them.
(b) HTF close.  For every chart bar the HTF bar whose values are used must have closed
    (the next HTF bar has opened) no later than the chart bar opens; additionally the HTF
    pivot/ATR values are recomputed by brute force from HTF bars <= j only and compared.
Negative controls: the same tests run on a deliberately leaky replica (`htf_lookahead_leak`)
and must FAIL, proving the tests can detect leakage.
"""
from __future__ import annotations

import json
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import indicators as ind
from sim.replica import (Config, SymInfo, compute_features, run_replica, htf_pivot_series,
                         map_htf_to_chart)
from sim.tvdata import load_ohlcv, TV_BARS

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "P2-0001")


def perturb_future(bars, htf, t_idx, rng):
    """Return (bars2, htf2): everything after chart bar t_idx / from the HTF bar containing t."""
    b = bars.copy()
    n = len(b)
    if t_idx + 1 < n:
        m = n - t_idx - 1
        scale = float(b["close"].iloc[t_idx])
        steps = rng.normal(0.0, 0.02, m)  # 2 % bar-to-bar shocks: very different path
        c = scale * np.exp(np.cumsum(steps))
        o = np.concatenate([[scale], c[:-1]]) * (1 + rng.normal(0, 0.003, m))
        hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.004, m)))
        lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.004, m)))
        b.loc[b.index[t_idx + 1:], ["open", "high", "low", "close"]] = np.column_stack([o, hi, lo, c])
        b.loc[b.index[t_idx + 1:], "volume"] = rng.integers(1, 10000, m)
    h = htf.copy()
    k = int(np.searchsorted(h["time"].to_numpy(np.int64), int(bars["time"].iloc[t_idx]), side="right") - 1)
    k = max(k, 0)
    m = len(h) - k
    if m > 0:
        scale = float(h["close"].iloc[max(k - 1, 0)])
        steps = rng.normal(0.0, 0.03, m)
        c = scale * np.exp(np.cumsum(steps))
        o = np.concatenate([[scale], c[:-1]])
        hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.006, m)))
        lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.006, m)))
        h.loc[h.index[k:], ["open", "high", "low", "close"]] = np.column_stack([o, hi, lo, c])
    return b, h


def test_a(bars, htf, cfg, sym, n_samples=200, seed=20261201, min_bar=300):
    rng = np.random.default_rng(seed)
    base_trades, base_info = run_replica(bars, htf, cfg, sym, log_signals=True)
    base_log = base_info["signal_log"]
    n = len(bars)
    lo_t = min(min_bar, n // 3)
    ts = np.sort(rng.choice(np.arange(lo_t, n - 2), size=min(n_samples, n - 2 - lo_t), replace=False))
    fails = []
    for t in ts:
        b2, h2 = perturb_future(bars, htf, int(t), rng)
        _, inf2 = run_replica(b2, h2, cfg, sym, log_signals=True, stop_at=int(t))
        if inf2["signal_log"][: t + 1] != base_log[: t + 1]:
            first = next(i for i in range(t + 1) if inf2["signal_log"][i] != base_log[i])
            fails.append({"t": int(t), "first_diff_bar": int(first)})
    return {"samples": int(len(ts)), "failures": len(fails), "first_failures": fails[:5], "passed": len(fails) == 0}


def test_b(bars, htf, cfg, sym, n_samples=500, seed=7):
    t = bars["time"].to_numpy(np.int64)
    j, audit = map_htf_to_chart(t, htf, cfg)
    ht = htf["time"].to_numpy(np.int64)
    ph, pl, ha, tph, tpl = htf_pivot_series(htf, cfg)
    F = compute_features(bars, htf, cfg, sym)
    rng = np.random.default_rng(seed)
    idx = rng.choice(np.arange(len(t)), size=min(n_samples, len(t)), replace=False)
    bad_close = bad_val = 0
    hh, ll, cc = htf["high"].to_numpy(float), htf["low"].to_numpy(float), htf["close"].to_numpy(float)
    for i in idx:
        jj = int(j[i])
        if jj < 0:
            continue
        # HTF bar jj must be closed: HTF bar jj+1 opened at or before this chart bar's open
        if not (jj + 1 < len(ht) and ht[jj + 1] <= t[i]):
            bad_close += 1
        # brute-force recomputation using HTF bars 0..jj only
        sub_h, sub_l, sub_c = hh[: jj + 1], ll[: jj + 1], cc[: jj + 1]
        L_, R_ = cfg.htfPivotLeft, cfg.htfPivotRight
        exp_ph = np.nan
        if jj >= L_ + R_:
            cidx = jj - R_
            win = sub_h[cidx - L_: cidx + R_ + 1]
            if sub_h[cidx] >= win.max():
                exp_ph = sub_h[cidx]
        got = F["htf_ph"][i]
        if not ((np.isnan(exp_ph) and np.isnan(got)) or exp_ph == got):
            bad_val += 1
        exp_atr = ind.atr(sub_h, sub_l, sub_c, cfg.atrLen)[-1]
        got_atr = F["htf_atr"][i]
        if not ((np.isnan(exp_atr) and np.isnan(got_atr)) or abs(exp_atr - got_atr) <= 1e-12 * max(1.0, abs(exp_atr))):
            bad_val += 1
    return {"chart_bars": audit["chart_bars"], "bars_with_htf": audit["bars_with_htf"],
            "full_scan_violations": audit["non_repainting_violations"],
            "sampled": int(len(idx)), "sample_close_violations": bad_close, "sample_value_mismatches": bad_val,
            "passed": audit["non_repainting_violations"] == 0 and bad_close == 0 and bad_val == 0}


def run_cell(name, bars, htf, cfg, sym, n_samples):
    res = {"cell": name, "bars": int(len(bars)), "htf_bars": int(len(htf))}
    res["a_future_perturbation"] = test_a(bars, htf, cfg, sym, n_samples=n_samples)
    res["b_htf_close"] = test_b(bars, htf, cfg, sym)
    leak = Config(**{**cfg.__dict__, "htf_lookahead_leak": True})
    ctrl_a = test_a(bars, htf, leak, sym, n_samples=min(n_samples, 40))
    ctrl_b = test_b(bars, htf, leak, sym)
    res["negative_control_leaky_htf"] = {"a_detects_leak": not ctrl_a["passed"], "a_failures": ctrl_a["failures"],
                                         "b_detects_leak": not ctrl_b["passed"],
                                         "b_full_scan_violations": ctrl_b["full_scan_violations"]}
    res["passed"] = bool(res["a_future_perturbation"]["passed"] and res["b_htf_close"]["passed"]
                         and res["negative_control_leaky_htf"]["a_detects_leak"]
                         and res["negative_control_leaky_htf"]["b_detects_leak"])
    return res


def _harness_cell():
    """Fallback cell for the pure-code check: real TV daily bars (probe pull) with a weekly HTF
    aggregated from those same real bars.  Test-harness use only (not parity data)."""
    d = json.load(open(os.path.join(TV_BARS, "OANDA_EURUSD_1D_ohlcv_probe.json")))
    b = d["bars"]
    df = pd.DataFrame({"time": b["t"], "open": b["o"], "high": b["h"], "low": b["l"], "close": b["c"], "volume": b["v"]})
    wk = df.assign(w=pd.to_datetime(df.time, unit="s").dt.to_period("W-FRI"))
    htf = wk.groupby("w").agg(time=("time", "first"), open=("open", "first"), high=("high", "max"),
                              low=("low", "min"), close=("close", "last")).reset_index(drop=True)
    return df, htf


def main(argv):
    from sim.tv_parity import CELLS, load_cell
    n_samples = 200
    results = []
    stems = argv or []
    if not stems:
        for sym, tf in CELLS:
            try:
                bars, htf, symi, _ = load_cell(sym, tf)
            except FileNotFoundError:
                continue
            results.append(run_cell(f"{sym}_{tf}", bars, htf, Config(), symi, n_samples))
    if not results:
        bars, htf = _harness_cell()
        results.append(run_cell("HARNESS_OANDA_EURUSD_1D_probe+weeklyAgg", bars, htf, Config(), SymInfo(), n_samples))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "leakage_tests.json"), "w") as f:
        json.dump(results, f, indent=1)
    for r in results:
        print(r["cell"], "PASS" if r["passed"] else "FAIL", json.dumps({k: r[k] for k in r if k.startswith(("a_", "b_", "neg"))})[:600])
    return 0 if all(r["passed"] for r in results) else 1


# ============================================================================ fastsim (P2-0002)
# The same two tests against sim/fastsim.py.  Run:  python -I sim/leakage_tests.py --fastsim
#   (a) future perturbation: everything after chart bar t and every HTF/weekly bar from the one that
#       contains t onward is replaced by random bars (test harness only, never saved); the per-bar log
#       (grades, allow flags, stop, zone count, pending orders, zone checksum) up to t and the trades
#       closed by t must be identical.
#   (b) HTF close: for every chart bar the HTF bar used has closed (HTF close time = open of the next
#       HTF bar <= chart bar open <= chart bar close); sampled bars are recomputed by brute force from
#       HTF bars 0..j only (pivots, ATR, and the M2 EMA/close/EMA[3 bars earlier], daily and weekly).
# Negative controls: a deliberately leaky mapping (htf_leak) must fail both.

def _fs():
    from sim import fastsim as fs
    from sim import stooq_loader as sl
    return fs, sl


def _perturb_np(S, t, rng, fs):
    """Return a new fastsim.Series whose bars after t (and HTF/weekly bars from the one containing t) are random."""
    n = S.n
    o, h, l, c, v = S.o.copy(), S.h.copy(), S.l.copy(), S.c.copy(), S.v.copy()
    m = n - t - 1
    if m > 0:
        scale = float(c[t])
        cc = scale * np.exp(np.cumsum(rng.normal(0.0, 0.02, m)))
        oo = np.concatenate([[scale], cc[:-1]]) * (1 + rng.normal(0, 0.003, m))
        hh = np.maximum(oo, cc) * (1 + np.abs(rng.normal(0, 0.004, m)))
        ll = np.minimum(oo, cc) * (1 - np.abs(rng.normal(0, 0.004, m)))
        o[t + 1:], h[t + 1:], l[t + 1:], c[t + 1:] = oo, hh, ll, cc
        v[t + 1:] = rng.integers(1, 10000, m)

    def pert_htf(arrs):
        ht, ho, hh_, hl, hc = (a.copy() for a in arrs)
        k = max(int(np.searchsorted(ht, S.ts[t], side="right") - 1), 0)
        mm = len(ht) - k
        if mm > 0:
            sc = float(hc[max(k - 1, 0)])
            c2 = sc * np.exp(np.cumsum(rng.normal(0.0, 0.03, mm)))
            o2 = np.concatenate([[sc], c2[:-1]])
            ho[k:], hc[k:] = o2, c2
            hh_[k:] = np.maximum(o2, c2) * (1 + np.abs(rng.normal(0, 0.006, mm)))
            hl[k:] = np.minimum(o2, c2) * (1 - np.abs(rng.normal(0, 0.006, mm)))
        return ht, ho, hh_, hl, hc

    return fs.Series(S.ts, o, h, l, c, v, pert_htf(S.htf), S.tick, S.profile,
                     htf2=None if S.htf2 is None else pert_htf(S.htf2), htf_leak=S.htf_leak)


def test_a_fast(S, cfg, n_samples=200, seed=20261201, min_bar=300):
    fs, _ = _fs()
    rng = np.random.default_rng(seed)
    base_tr, base_lg = S.run(cfg, want_log=True)
    n = S.n
    lo_t = min(min_bar, n // 3)
    ts = np.sort(rng.choice(np.arange(lo_t, n - 2), size=min(n_samples, n - 2 - lo_t), replace=False))
    fails = []
    for t in ts:
        S2 = _perturb_np(S, int(t), rng, fs)
        tr2, lg2 = S2.run(cfg, last_i=int(t), want_log=True)
        same_log = np.array_equal(lg2[: t + 1], base_lg[: t + 1], equal_nan=True)
        b = base_tr[base_tr[:, 2] <= t] if len(base_tr) else base_tr
        same_tr = b.shape == tr2.shape and np.array_equal(b, tr2, equal_nan=True)
        if not (same_log and same_tr):
            first = int(np.argmax(~np.all((lg2[: t + 1] == base_lg[: t + 1]) | (np.isnan(lg2[: t + 1]) & np.isnan(base_lg[: t + 1])), axis=1))) if not same_log else -1
            fails.append({"t": int(t), "first_diff_bar": first, "log_equal": bool(same_log), "trades_equal": bool(same_tr)})
    return {"samples": int(len(ts)), "failures": len(fails), "first_failures": fails[:5], "passed": len(fails) == 0,
            "trades_in_series": int(len(base_tr))}


def test_b_fast(S, cfg, n_samples=500, seed=7):
    fs, _ = _fs()
    from sim import indicators as ind
    j = S.htf_index(cfg)
    ht = S.htf[0]
    ok = j >= 0
    full_viol = int(np.sum([(jj + 1 >= len(ht)) or (ht[jj + 1] > t) for jj, t in zip(j[ok], S.ts[ok])]))
    rng = np.random.default_rng(seed)
    idx = rng.choice(np.arange(S.n), size=min(n_samples, S.n), replace=False)
    L_, R_, A_ = int(cfg.htf_pivot_left), int(cfg.htf_pivot_right), int(cfg.atr_len)
    blk = S._htf_block(L_, R_, A_)
    _, vph, vpl, va, tph, tpl = blk
    _, _, hh, hl, hc = S.htf
    bad = 0
    for i in idx:
        jj = int(j[i])
        if jj < 0:
            continue
        sub_h, sub_l, sub_c = hh[: jj + 1], hl[: jj + 1], hc[: jj + 1]
        eph = ind.pivot_high(sub_h, L_, R_, 0)[-1]
        epl = ind.pivot_low(sub_l, L_, R_, 0)[-1]
        ea = ind.atr(sub_h, sub_l, sub_c, A_)[-1]
        for e, g in ((eph, vph[i]), (epl, vpl[i])):
            if not ((np.isnan(e) and np.isnan(g)) or e == g):
                bad += 1
        if not ((np.isnan(ea) and np.isnan(va[i])) or abs(ea - va[i]) <= 1e-12 * max(1.0, abs(ea))):
            bad += 1
        # M2 (both the signal series and, if present, the weekly series), N = 20 and 50
        for tf, src in ((0, S.htf), (1, S.htf2)):
            if src is None:
                continue
            jt = int(np.searchsorted(src[0], S.ts[i], side="right") - 2)
            for N in (20, 50):
                c_i, e_i, e3_i = S._m2_block(N, tf)
                if jt < 0:
                    if not (np.isnan(c_i[i]) and np.isnan(e_i[i])):
                        bad += 1
                    continue
                em = ind.ema(src[4][: jt + 1], N)
                exp = (src[4][jt], em[-1], em[-4] if jt >= 3 else np.nan)
                for e, g in zip(exp, (c_i[i], e_i[i], e3_i[i])):
                    if not ((np.isnan(e) and np.isnan(g)) or abs(e - g) <= 1e-12 * max(1.0, abs(e))):
                        bad += 1
    return {"chart_bars": int(S.n), "bars_with_htf": int(ok.sum()), "full_scan_violations": full_viol,
            "sampled": int(len(idx)), "sample_value_mismatches": int(bad),
            "passed": full_viol == 0 and bad == 0}


def main_fastsim():
    fs, sl = _fs()
    picks = []
    allp = {f: sl.pick(f) for f in ("hourly", "5min")}
    for f, cls in (("hourly", "currencies"), ("hourly", "crypto"), ("hourly", "indices"), ("hourly", "us_stocks"),
                   ("5min", "currencies"), ("5min", "us_stocks")):
        picks.append([p for p in allp[f] if p["cls"] == cls][0])
    rng = np.random.default_rng(1201)
    cfgs = [("default", fs.Config())]
    probe = sl.fast_series(sl.build_case(picks[0], cap=30000), fs)
    while len(cfgs) < 4:          # draw random configs; keep those that trade (>=20 trades on the probe series)
        cand = fs.random_config(rng, weekly=True)
        if len(probe.run(cand)) >= 20:
            cfgs.append((f"random{len(cfgs)}", cand))
    results = []
    for p in picks:
        case = sl.build_case(p, cap=30000)          # test-size cap; first 30000 real bars, unmodified
        S = sl.fast_series(case, fs)
        for cname, cfg in cfgs:
            r = {"series": f"{p['freq']}:{p['cls']}:{case['ticker']}", "config": cname, "bars": int(S.n)}
            r["a_future_perturbation"] = test_a_fast(S, cfg)
            r["b_htf_close"] = test_b_fast(S, cfg)
            r["passed"] = bool(r["a_future_perturbation"]["passed"] and r["b_htf_close"]["passed"])
            results.append(r)
            print(r["series"], cname, "PASS" if r["passed"] else "FAIL", r["a_future_perturbation"]["failures"],
                  r["b_htf_close"]["full_scan_violations"], r["b_htf_close"]["sample_value_mismatches"], flush=True)
    # negative control: leaky HTF mapping must be detected by both tests
    case = sl.build_case(picks[0], cap=30000)
    Sl = sl.fast_series(case, fs, htf_leak=True)
    ca = test_a_fast(Sl, fs.Config(), n_samples=40)
    cb = test_b_fast(Sl, fs.Config())
    ctrl = {"series": f"{picks[0]['freq']}:{picks[0]['cls']}:{case['ticker']}", "a_detects_leak": not ca["passed"],
            "a_failures": ca["failures"], "b_detects_leak": not cb["passed"], "b_full_scan_violations": cb["full_scan_violations"]}
    out = {"cells": results, "negative_control_leaky_htf": ctrl,
           "passed": bool(all(r["passed"] for r in results) and ctrl["a_detects_leak"] and ctrl["b_detects_leak"])}
    out_dir = os.path.join(os.path.dirname(OUT), "P2-0002")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "leakage.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("negative control", ctrl)
    print("ALL PASSED" if out["passed"] else "FAILED")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    if "--fastsim" in sys.argv:
        sys.exit(main_fastsim())
    sys.exit(main(sys.argv[1:]))
