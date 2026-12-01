"""Trade-set metrics on a window (PREREG 9).  Inputs are net R per trade and exit timestamps (int64 ns).
Conventions (documented choices):
  * trades ordered by exit time (stable);  max DD = largest peak-to-trough fall of cumulative R (curve starts at 0)
  * daily series = summed R by calendar day of exit over EVERY calendar day of [win_start, win_end)
  * R^2 = squared correlation of cumulative daily R with the day index
  * months = every calendar month touched by the window; share_pos_months = months with R > 0 / all months;
    best_month_share = best month's R / sum of R over positive months
  * NW p = one-sided p(mean R > 0), Bartlett kernel, lag floor(4 (n/100)^(2/9)), Student t with n-1 df
  * sharpe_ann = daily Sharpe * sqrt(365); skew / kurt (Pearson, non-excess) of the daily R series (for DSR)."""
from __future__ import annotations

import math

import numpy as np
from scipy.special import stdtr

DAY = 86400 * 10**9
ANN = math.sqrt(365.0)
KEYS = ["n", "net_r", "pf", "win_rate", "avg_win", "avg_loss", "payoff", "expectancy", "max_dd_r", "r2",
        "pos_month_share", "best_month_share", "nw_t", "nw_p", "sharpe_daily", "sharpe_ann", "skew_daily",
        "kurt_daily", "n_days"]


def _empty(n=0):
    d = {k: float("nan") for k in KEYS}
    d["n"] = n
    d["net_r"] = 0.0
    return d


def newey_west_p(x, lag=None):
    n = len(x)
    if n < 3:
        return float("nan"), float("nan")
    m = x.mean()
    u = x - m
    L = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0))) if lag is None else lag
    L = min(L, n - 1)
    s = u @ u / n
    for l in range(1, L + 1):
        s += 2.0 * (1.0 - l / (L + 1.0)) * (u[l:] @ u[:-l]) / n
    if not s > 0:
        return float("nan"), float("nan")
    t = m / math.sqrt(s / n)
    return t, float(1.0 - stdtr(n - 1, t))


def compute(exit_ts, r, win_start, win_end):
    r = np.asarray(r, float)
    exit_ts = np.asarray(exit_ts, np.int64)
    n = len(r)
    if n == 0:
        return _empty()
    o = np.argsort(exit_ts, kind="stable")
    r = r[o]
    exit_ts = exit_ts[o]
    d = _empty(n)
    wins = r[r > 0]
    loss = r[r < 0]
    gw, gl = wins.sum(), -loss.sum()
    d["net_r"] = float(r.sum())
    d["pf"] = float(gw / gl) if gl > 0 else (float("inf") if gw > 0 else float("nan"))
    d["win_rate"] = float(len(wins) / n)
    d["avg_win"] = float(wins.mean()) if len(wins) else float("nan")
    d["avg_loss"] = float(-loss.mean()) if len(loss) else float("nan")
    d["payoff"] = d["avg_win"] / d["avg_loss"] if len(wins) and len(loss) else float("nan")
    d["expectancy"] = float(r.mean())
    cum = np.cumsum(r)
    d["max_dd_r"] = float(max((np.maximum.accumulate(np.r_[0.0, cum])[1:] - cum).max(), 0.0))
    # daily
    d0 = int(win_start) // DAY
    d1 = (int(win_end) - 1) // DAY
    nd = max(d1 - d0 + 1, 1)
    di = np.clip(exit_ts // DAY - d0, 0, nd - 1)
    daily = np.bincount(di, weights=r, minlength=nd)
    d["n_days"] = nd
    y = np.cumsum(daily)
    if nd > 2 and y.std() > 0:
        x = np.arange(nd, dtype=float)
        d["r2"] = float(np.corrcoef(x, y)[0, 1] ** 2)
    sd = daily.std(ddof=1) if nd > 2 else 0.0
    if sd > 0:
        sh = daily.mean() / sd
        d["sharpe_daily"] = float(sh)
        d["sharpe_ann"] = float(sh * ANN)
        z = (daily - daily.mean()) / daily.std()
        d["skew_daily"] = float((z ** 3).mean())
        d["kurt_daily"] = float((z ** 4).mean())
    # months
    m_all = np.arange(np.datetime64(int(win_start), "ns").astype("datetime64[M]").astype(int),
                      np.datetime64(int(win_end) - 1, "ns").astype("datetime64[M]").astype(int) + 1)
    mi = exit_ts.astype("datetime64[ns]").astype("datetime64[M]").astype(int)
    mi = np.clip(mi, m_all[0], m_all[-1]) - m_all[0]
    msum = np.bincount(mi, weights=r, minlength=len(m_all))
    d["pos_month_share"] = float((msum > 0).mean())
    pos = msum[msum > 0].sum()
    d["best_month_share"] = float(msum.max() / pos) if pos > 0 else float("nan")
    d["nw_t"], d["nw_p"] = newey_west_p(r)
    return d
