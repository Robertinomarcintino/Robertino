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


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
