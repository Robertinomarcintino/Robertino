# -*- coding: utf-8 -*-
"""V5 of addendum 17 (s3az, row A9): three averages, thirds of the account. NAS100 D1, long only, no stop, no short. Pure functions, no data access.

Written reading (addendum 17, V5), with every fill-in of this module named:
- target share at the close of bar k = (number of the simple averages of 50, 150 and 200 closes (each including the close of bar k) that the close of bar k is ABOVE, strictly) / 3.
  The share is defined from the bar that has 200 closes (all three averages exist); before that nothing is held (module fill-in: not in the addendum).
- a change of the share decided at the close of bar k is executed at the OPEN of bar k + 1. At a change the position is set to share x equity of that open (equity = cash + units x bid open);
  between changes the number of units is not touched, so the share drifts with the price (module fill-in: no rebalancing without a change of the count).
- costs on every change (cm-mt5-0.1, bars are bid prices): buying pays the ask (open + spread of the bar) plus half of the round-trip commission per unit; selling is at the bid open and pays half of the round-trip commission per unit.
  A round trip therefore costs one spread and one round-trip commission, as §3c.
- cash earns nothing (module fill-in: the addendum gives no interest on cash). Equity is marked at the bid close.
- financing (reported separately): per unit and per bar, in price units (positive = paid), supplied by the caller (nights x today's swap table as it is); booked in the bar in which the night is held (the rollover at the end of the bar).
- always fully invested: the same engine with a share of 1 at every close (one purchase at the first open, no sale, marked at the last close)."""
from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

NS = (50, 150, 200)
DAY = 86400
YEAR_DAYS = 365.25


def above_counts(c, ns=NS) -> np.ndarray:
    """Number of the simple averages (of the last ``ns[i]`` closes, the close itself included) that the close is strictly above, per bar; NaN before the bar that has max(ns) closes."""
    c = np.asarray(c, np.float64)
    n, m = len(c), max(ns)
    out = np.full(n, np.nan)
    if n < m:
        return out
    acc = np.zeros(n - m + 1)
    for L in ns:
        sma = sliding_window_view(c, L).mean(axis=1)           # window i ends at bar i + L - 1
        acc += c[m - 1:] > sma[m - L:]
    out[m - 1:] = acc
    return out


def target_share(c, ns=NS) -> np.ndarray:
    """Target share (0, 1/3, 2/3, 1 for three averages) decided at each close; NaN before the first bar with all averages."""
    return above_counts(c, ns) / len(ns)


def simulate_account(o, c, sp, comm_rt, share, start, fin_unit=None, with_costs=True) -> dict:
    """Account of the rule. ``share[k]`` is the target decided at the close of bar k; it is executed at the open of bar k + 1. ``start`` = first bar whose open is traded (share[start - 1] must be finite).
    o, c: bid open and close; sp: spread in price units per bar (ask = bid + sp); comm_rt: round-trip commission in price units per unit; fin_unit[k]: financing per unit held through bar k (price units, positive = paid).
    Returns arrays over all bars (NaN before ``start``): e_open, e_close (equity, 1.0 = the account before the first open), held (share held during the bar), units, cost_frac (cost of the change / equity at the open),
    fin_frac (financing of the bar / equity at the open), changed (bool), ret (close-to-close return of the account; the first bar from 1.0)."""
    o, c, sp = (np.asarray(x, np.float64) for x in (o, c, sp))
    share = np.asarray(share, np.float64)
    n = len(o)
    nan = lambda: np.full(n, np.nan)       # noqa: E731
    e_open, e_close, held_a, units_a, cost_f, fin_f, ret = nan(), nan(), nan(), nan(), nan(), nan(), nan()
    changed = np.zeros(n, bool)
    cash, units, held, prev = 1.0, 0.0, 0.0, 1.0
    for k in range(int(start), n):
        want = share[k - 1]
        if not np.isfinite(want):
            raise ValueError("no target share at the close of bar %d" % (k - 1))
        eo = cash + units * o[k]
        cost = 0.0
        if want != held:
            u1 = want * eo / o[k]
            d = u1 - units
            if with_costs:
                cost = d * (sp[k] + comm_rt / 2.0) if d > 0 else -d * comm_rt / 2.0
            cash -= d * o[k] + cost
            units, held = u1, want
            changed[k] = True
        fin = units * fin_unit[k] if fin_unit is not None else 0.0
        cash -= fin
        ec = cash + units * c[k]
        e_open[k], e_close[k], held_a[k], units_a[k] = eo, ec, held, units
        cost_f[k], fin_f[k] = cost / eo, fin / eo
        ret[k] = ec / prev - 1.0
        prev = ec
    return {"e_open": e_open, "e_close": e_close, "held": held_a, "units": units_a, "cost_frac": cost_f, "fin_frac": fin_f, "changed": changed, "ret": ret}


def equity_stats(ret, t_first, t_last) -> dict:
    """Compounded return a year (percent), largest drawdown (percent, on the close-to-close equity curve that starts at 1.0) and their ratio, for the daily returns ``ret`` of a part.
    Years = calendar days from the open of the first bar (``t_first``) to the end of the last bar (``t_last`` + 1 day) / 365.25."""
    ret = np.asarray(ret, np.float64)
    eq = np.cumprod(1.0 + ret)
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    dd = float((1.0 - eq / peak).max())
    years = ((int(t_last) + DAY) - int(t_first)) / DAY / YEAR_DAYS
    total = float(eq[-1])
    cagr = (total ** (1.0 / years) - 1.0) if total > 0 else -1.0
    return {"years": years, "total_return_pct": 100.0 * (total - 1.0), "return_a_year_pct": 100.0 * cagr, "max_drawdown_pct": 100.0 * dd,
            "ratio": (100.0 * cagr) / (100.0 * dd) if dd > 0 else float("nan"), "n_days": int(len(ret))}
