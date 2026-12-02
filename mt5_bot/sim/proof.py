"""Proof tests P2-P5 (PLAN.md v1.0 section 6) and the deflated Sharpe ratio (information only).

P1 (thresholds) is ``score.gates``. P6 (red team) and P7 (authority) are inputs recorded by gate.py.
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import stats

from .metrics import START_EQUITY, validate_episodes, validate_equity

# PLAN 6: pass thresholds
P2_MIN_PROFITABLE = {"validation": 4, "sealed": 3}
P2_START = {"validation": "2022-12-01", "sealed": "2025-12-01"}
P2_FOLDS = {"validation": (6, 6), "sealed": (4, 3)}      # (number of folds, months per fold)
P3_MIN_SHARE_PROFITABLE = 0.60
P3_MAX_INSTRUMENT_SHARE = 0.35
P3_MIN_INSTRUMENTS = 5
P4_MIN_PF = 1.15
P4_DEFAULT_REL_STEP = 0.15
P5_BLOCK = 10
P5_RESAMPLES = 10_000
P5_ALPHA = 0.05 / 3          # Bonferroni over at most 3 validation candidates


# ---------------------------------------------------------------------------------- P2
def fold_boundaries(period: str) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """PLAN 6 P2: validation = 6 consecutive half-years from 2022-12-01; sealed = 4 consecutive
    quarters from 2025-12-01. Each fold is [start, end] inclusive dates."""
    if period not in P2_FOLDS:
        raise ValueError("period must be 'validation' or 'sealed'")
    n, months = P2_FOLDS[period]
    t0 = pd.Timestamp(P2_START[period])
    out = []
    for i in range(n):
        s = t0 + pd.DateOffset(months=months * i)
        e = t0 + pd.DateOffset(months=months * (i + 1)) - pd.Timedelta(days=1)
        out.append((s, e))
    return out


def walk_forward_folds(equity: pd.Series | pd.DataFrame, period: str,
                       start_equity: float = START_EQUITY) -> dict[str, Any]:
    """PLAN 6 P2: "a fold's net result = change of marked-to-market equity over the fold".

    net = last equity on/before the fold end - last equity before the fold start (``start_equity``
    if there is none). A fold with no equity point inside it is "not evaluable" and counts as NOT
    profitable. Profitable = net > 0. Pass: >= 4 of 6 (validation), >= 3 of 4 (sealed).
    """
    eq = validate_equity(equity)
    folds = []
    for s, e in fold_boundaries(period):
        inside = eq[(eq.index >= s) & (eq.index <= e)]
        before = eq[eq.index < s]
        base = float(before.iloc[-1]) if len(before) else float(start_equity)
        if len(inside) == 0:
            folds.append({"start": str(s.date()), "end": str(e.date()), "evaluable": False,
                          "equity_start": base, "equity_end": None, "net": None, "profitable": False})
            continue
        end_v = float(inside.iloc[-1])
        net = end_v - base
        folds.append({"start": str(s.date()), "end": str(e.date()), "evaluable": True,
                      "equity_start": base, "equity_end": end_v, "net": net, "profitable": net > 0})
    n_prof = sum(f["profitable"] for f in folds)
    need = P2_MIN_PROFITABLE[period]
    return {"folds": folds, "n_folds": len(folds), "n_profitable": n_prof, "required": need,
            "passed": n_prof >= need}


# ---------------------------------------------------------------------------------- P3
def across_instruments(episodes: pd.DataFrame,
                       declared_instruments: Sequence[str] | None = None) -> dict[str, Any]:
    """PLAN 6 P3: ">= 60% of the group's instruments net profitable; no instrument > 35% of net
    profit"; and (PLAN s2) the group has >= 5 instruments.

    Per-instrument net profit = sum of episode net_pnl by symbol. ``declared_instruments`` is the
    registered group: a declared instrument with no episode counts as not profitable (net 0). The
    group size is the number of declared instruments (or symbols seen if none declared). If total
    net profit <= 0 the concentration test fails (a share of a non-positive total is meaningless).
    Boundaries: share profitable >= 0.60 passes; largest share <= 0.35 passes.
    """
    ep = validate_episodes(episodes)
    nets = ep.groupby("symbol")["net_pnl"].sum().to_dict()
    names = list(dict.fromkeys(list(declared_instruments) if declared_instruments is not None
                               else list(nets)))
    for s in nets:
        if s not in names:
            names.append(s)           # episodes of an undeclared symbol still count
    per = {s: float(nets.get(s, 0.0)) for s in names}
    n = len(per)
    n_prof = sum(v > 0 for v in per.values())
    share_prof = n_prof / n if n else math.nan
    total = float(sum(per.values()))
    if total > 0:
        top_symbol = max(per, key=lambda s: per[s])
        max_share = per[top_symbol] / total
    else:
        top_symbol, max_share = (max(per, key=lambda s: per[s]) if per else None), math.inf
    ok_size = n >= P3_MIN_INSTRUMENTS
    ok_prof = (not math.isnan(share_prof)) and share_prof >= P3_MIN_SHARE_PROFITABLE
    ok_conc = max_share <= P3_MAX_INSTRUMENT_SHARE
    return {"per_instrument_net": per, "n_instruments": n, "n_profitable": n_prof,
            "share_profitable": share_prof, "total_net": total, "largest_share": max_share,
            "largest_symbol": top_symbol, "ok_group_size": ok_size, "ok_share_profitable": ok_prof,
            "ok_concentration": ok_conc, "passed": bool(ok_size and ok_prof and ok_conc)}


# ---------------------------------------------------------------------------------- P4
def enumerate_neighbours(params: Mapping[str, Any],
                         steps: Mapping[str, Mapping[str, float]] | None = None,
                         default_rel: float = P4_DEFAULT_REL_STEP) -> list[dict[str, Any]]:
    """PLAN 6 P4: "every parameter moved one declared step up and down (default +-15%)".

    One parameter at a time, giving 2 x k neighbours for k numeric parameters. ``steps[name]`` is
    {"rel": fraction} or {"abs": amount}; absent = relative 15%. Integer parameters move by
    round(|value * rel|) but at least 1 (an "abs" step on an integer is rounded, at least 1).
    bool and non-numeric parameters have no neighbours and are skipped. No clamping: a neighbour
    may leave a sensible range (the caller must declare steps that avoid that).
    Returns [{"param", "direction" ('down'|'up'), "value", "params": full dict}, ...].
    """
    steps = steps or {}
    out = []
    for name, val in params.items():
        if isinstance(val, bool) or not isinstance(val, (int, float, np.integer, np.floating)):
            continue
        spec = steps.get(name, {"rel": default_rel})
        is_int = isinstance(val, (int, np.integer))
        if "abs" in spec:
            delta = float(spec["abs"])
        elif "rel" in spec:
            delta = abs(float(val) * float(spec["rel"]))
        else:
            raise ValueError(f"step for {name!r} must have 'rel' or 'abs'")
        if is_int:
            delta = max(1, int(round(delta)))
        for direction, sign in (("down", -1), ("up", 1)):
            nv = val + sign * delta
            if is_int:
                nv = int(nv)
            p = dict(params)
            p[name] = nv
            out.append({"param": name, "direction": direction, "value": nv, "params": p})
    return out


def parameter_neighbours(neighbour_metrics: Sequence[Mapping[str, Any]],
                         expected: int | None = None) -> dict[str, Any]:
    """PLAN 6 P4: "each neighbour net profitable with PF >= 1.15". Net profitable = total_net_profit
    > 0. An empty list, or fewer neighbours than ``expected``, fails (nothing was proven)."""
    rows = []
    for i, m in enumerate(neighbour_metrics):
        pf = m.get("profit_factor", math.nan)
        net = m.get("total_net_profit", math.nan)
        ok = (not math.isnan(net)) and net > 0 and (not math.isnan(pf)) and pf >= P4_MIN_PF
        rows.append({"index": i, "label": m.get("label"), "profit_factor": pf,
                     "total_net_profit": net, "passed": bool(ok)})
    complete = len(rows) > 0 and (expected is None or len(rows) >= expected)
    return {"neighbours": rows, "n_neighbours": len(rows), "expected": expected,
            "complete": complete, "passed": bool(complete and all(r["passed"] for r in rows))}


# ---------------------------------------------------------------------------------- P5
def daily_returns(equity: pd.Series | pd.DataFrame, start_equity: float = START_EQUITY) -> np.ndarray:
    """Daily net returns r_t = E_t / E_(t-1) - 1; the first one relative to ``start_equity``."""
    v = validate_equity(equity).to_numpy()
    prev = np.concatenate([[float(start_equity)], v[:-1]])
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(prev > 0, v / prev - 1.0, 0.0)


def weekday_equity(equity: pd.Series | pd.DataFrame) -> pd.Series:
    """Reduce any equity series to Monday-Friday rows (decided by lead 2026-12-02): for each weekday
    in [first date, last date] take the last equity value on or before that day. Weekend changes
    therefore fall on Monday; a weekday without a row carries the previous value (return 0)."""
    eq = validate_equity(equity)
    full = pd.date_range(eq.index[0], eq.index[-1], freq="D")
    filled = eq.reindex(full).ffill()
    return filled[filled.index.dayofweek < 5].rename("equity")


def block_bootstrap_p(returns: Sequence[float], seed: int, n_resamples: int = P5_RESAMPLES,
                      block: int = P5_BLOCK) -> dict[str, Any]:
    """PLAN 6 P5: one-sided test that the mean daily net return > 0. Circular block bootstrap of the
    real daily returns CENTRED ON ZERO (sample mean subtracted), blocks of 10 days, 10,000
    resamples, seeded numpy Generator. The plan fixes the test and the threshold; p is the
    conservative estimator of it: p = (1 + count(resampled means >= observed)) / (1 + n_resamples)
    (decided by lead 2026-12-02), so p is never 0. Pass if p <= 0.05/3."""
    r = np.asarray(returns, dtype=float)
    n = len(r)
    if n < 2 or not np.isfinite(r).all():
        raise ValueError("need at least 2 finite daily returns")
    obs = float(r.mean())
    c = r - obs
    rng = np.random.default_rng(seed)
    nb = -(-n // block)
    offs = np.arange(block)
    means = np.empty(n_resamples)
    chunk = max(1, 2_000_000 // max(n, 1))
    done = 0
    while done < n_resamples:
        k = min(chunk, n_resamples - done)
        starts = rng.integers(0, n, size=(k, nb))
        idx = ((starts[:, :, None] + offs[None, None, :]) % n).reshape(k, nb * block)[:, :n]
        means[done:done + k] = c[idx].mean(axis=1)
        done += k
    p = float((1 + int((means >= obs).sum())) / (1 + n_resamples))
    return {"p_value": p, "observed_mean_daily_return": obs, "n_days": n, "block": block,
            "n_resamples": n_resamples, "seed": int(seed), "alpha": P5_ALPHA,
            "passed": bool(p <= P5_ALPHA)}


def deflated_sharpe_ratio(daily_returns_: Sequence[float], n_trials: int,
                          trial_sharpe_variance: float) -> float:
    """Deflated Sharpe ratio, Bailey & Lopez de Prado (2014). INFORMATION ONLY (PLAN 6).

        SR0  = sqrt(V) * ( (1 - g) * Phi^-1(1 - 1/N) + g * Phi^-1(1 - 1/(N e)) ),  g = 0.5772156649
        DSR  = Phi( (SR_hat - SR0) * sqrt(T - 1) / sqrt(1 - skew * SR_hat + (kurt - 1)/4 * SR_hat^2) )

    SR_hat = mean/std (sample std, ddof=1) of the daily returns, NOT annualised; skew and kurt are the
    sample skewness and (non-excess) kurtosis; T = number of returns; V = ``trial_sharpe_variance`` =
    variance across the N trials of their (non-annualised, same-frequency) Sharpe ratios; N =
    ``n_trials``. N <= 1 gives SR0 = 0. Returns NaN when the denominator is not positive.
    """
    r = np.asarray(daily_returns_, dtype=float)
    t = len(r)
    if t < 3:
        raise ValueError("need at least 3 returns")
    sd = r.std(ddof=1)
    if sd == 0:
        return math.nan
    sr = r.mean() / sd
    skew = float(stats.skew(r, bias=True))
    kurt = float(stats.kurtosis(r, fisher=False, bias=True))
    if n_trials <= 1:
        sr0 = 0.0
    else:
        g = 0.5772156649015329
        sr0 = math.sqrt(max(trial_sharpe_variance, 0.0)) * (
            (1 - g) * stats.norm.ppf(1 - 1.0 / n_trials)
            + g * stats.norm.ppf(1 - 1.0 / (n_trials * math.e)))
    denom = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if denom <= 0:
        return math.nan
    return float(stats.norm.cdf((sr - sr0) * math.sqrt(t - 1) / math.sqrt(denom)))
