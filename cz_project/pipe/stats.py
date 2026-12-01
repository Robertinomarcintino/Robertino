"""Multiple-testing statistics.
DSR (Bailey & Lopez de Prado 2014): SR0 = sqrt(V) * ((1-g) Phi^-1(1-1/N) + g Phi^-1(1-1/(N e))), g = Euler-Mascheroni;
DSR = Phi( (SR - SR0) sqrt(T-1) / sqrt(1 - skew SR + (kurt-1)/4 SR^2) ), SR = NON-annualised daily Sharpe, T = daily
observations, kurt = Pearson (non-excess).  V = variance of Sharpe across trials: estimated per study as
max(sample variance of the daily Sharpes of the study's evaluated candidates on the same window,
1/(T-1)) -- the cross-candidate variance of a handful of selected configs understates the variance over all N
trials, the floor is the null sampling variance of a Sharpe estimate (conservative choice)."""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm

from .metrics import newey_west_p  # noqa: F401  (re-export; one-sided NW p of mean trade R > 0)

EULER = 0.5772156649015329


def expected_max_sharpe(v, n_trials):
    n = max(float(n_trials), 2.0)
    return math.sqrt(v) * ((1 - EULER) * norm.ppf(1 - 1 / n) + EULER * norm.ppf(1 - 1 / (n * math.e)))


def sharpe_variance(sharpes, T):
    s = np.asarray([x for x in sharpes if np.isfinite(x)], float)
    floor = 1.0 / max(T - 1, 1)
    return max(float(np.var(s, ddof=1)), floor) if len(s) >= 3 else floor


def deflated_sharpe(sr, T, skew, kurt, n_trials, v):
    if not (np.isfinite(sr) and T > 2 and np.isfinite(skew) and np.isfinite(kurt)):
        return float("nan")
    sr0 = expected_max_sharpe(v, n_trials)
    den = 1 - skew * sr + (kurt - 1) / 4.0 * sr * sr
    if den <= 0:
        return float("nan")
    return float(norm.cdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(den)))


def benjamini_hochberg(p, q=0.10):
    """-> (reject mask, BH-adjusted p).  NaN p-values never reject and are excluded from m."""
    p = np.asarray(p, float)
    ok = np.isfinite(p)
    rej = np.zeros(len(p), bool)
    adj = np.full(len(p), np.nan)
    m = int(ok.sum())
    if m == 0:
        return rej, adj
    pv = p[ok]
    o = np.argsort(pv, kind="stable")
    ranked = pv[o] * m / (np.arange(m) + 1)
    a = np.minimum.accumulate(ranked[::-1])[::-1]
    a = np.minimum(a, 1.0)
    adj_ok = np.empty(m)
    adj_ok[o] = a
    adj[ok] = adj_ok
    rej[ok] = adj_ok <= q
    return rej, adj
