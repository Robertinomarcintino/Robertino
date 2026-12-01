"""Universe portfolio (PREREG 9): one shared curve in R.  Trades are admitted in entry-time order (ties:
symbol, then unit); an open unit counts 1R of risk; a trade is skipped when 6 units are already open
(max concurrent open risk 6R-equivalent) or its instrument already has 3 open units.  A pyramid unit
(unit > 1) whose position's first unit was skipped is skipped too.  Skipped trades are counted.
Admission depends only on timing, so every cost variant reuses the same admitted set."""
from __future__ import annotations

import heapq
import math

import numpy as np
import pandas as pd

from . import metrics

MAX_OPEN_R = 6
MAX_UNITS_PER_INSTRUMENT = 3


def admit(symbol, entry_ts, exit_ts, unit, max_open=MAX_OPEN_R, max_units=MAX_UNITS_PER_INSTRUMENT):
    """-> boolean admitted mask (original order).  symbol: array of str."""
    n = len(entry_ts)
    ok = np.zeros(n, bool)
    if n == 0:
        return ok
    _, code = np.unique(np.asarray(symbol).astype(str), return_inverse=True)   # sorted alphabetically
    order = np.lexsort((exit_ts, unit, code, entry_ts))
    heap, cnt, total = [], {}, 0
    skipped_pos = {}
    for i in order:
        t = entry_ts[i]
        while heap and heap[0][0] <= t:
            _, c = heapq.heappop(heap)
            cnt[c] -= 1
            total -= 1
        c = code[i]
        if unit[i] > 1 and skipped_pos.get(c, False):
            continue
        if unit[i] <= 1:
            skipped_pos[c] = False
        if total >= max_open or cnt.get(c, 0) >= max_units:
            if unit[i] <= 1:
                skipped_pos[c] = True
            continue
        ok[i] = True
        cnt[c] = cnt.get(c, 0) + 1
        total += 1
        heapq.heappush(heap, (exit_ts[i], c))
    return ok


def run(df: pd.DataFrame, w0: int, w1: int, rcol="r0", max_open=MAX_OPEN_R, max_units=MAX_UNITS_PER_INSTRUMENT,
        mask=None):
    """df needs symbol, entry_ts, exit_ts, unit, and the R column.  -> (metrics dict, admitted mask)"""
    if mask is None:
        mask = admit(df["symbol"].to_numpy(), df["entry_ts"].to_numpy(), df["exit_ts"].to_numpy(),
                     df["unit"].to_numpy(), max_open, max_units)
    a = df[mask]
    m = metrics.compute(a["exit_ts"].to_numpy(), a[rcol].to_numpy(), w0, w1)
    m["trades"] = int(mask.sum())
    m["skipped_cap"] = int((~mask).sum())
    m["net_r_over_dd"] = m["net_r"] / m["max_dd_r"] if m["max_dd_r"] and m["max_dd_r"] > 0 else float("nan")
    return m, mask


# ============================================================================ portfolio rule v2 (PREREG 22.1)
# Every admitted unit risks the same fraction f of equity; no cap on concurrent units; max 3 units per
# instrument.  f is set once per candidate so that p95(concurrent open units) * f = 6% of equity, the open units
# being counted at 00:00 of every calendar day of train + validation.  Equity compounds daily: each closed trade
# adds f * R_net on its exit day.  Months without a closed trade are excluded from the positive-month share.
DAY = 86400 * 10**9
TARGET_RISK = 0.06
NO_CAP = 10**9


def admit_v2(symbol, entry_ts, exit_ts, unit):
    return admit(symbol, entry_ts, exit_ts, unit, max_open=NO_CAP, max_units=MAX_UNITS_PER_INSTRUMENT)


def concurrent_units(entry_ts, exit_ts, d0, d1):
    """open units at 00:00 of calendar days d0..d1 (day numbers since epoch)"""
    t = np.arange(d0, d1 + 1, dtype=np.int64) * DAY
    e = np.sort(np.asarray(entry_ts, np.int64))
    x = np.sort(np.asarray(exit_ts, np.int64))
    return np.searchsorted(e, t, "right") - np.searchsorted(x, t, "right")


def estimate_f(entry_ts, exit_ts, d0, d1, target=TARGET_RISK):
    """-> dict(f, p50, p95, max).  p95 = 0 (nothing ever open at midnight) falls back to max(p95, 1)."""
    c = concurrent_units(entry_ts, exit_ts, d0, d1)
    if len(c) == 0:
        return dict(f=float("nan"), p50=0.0, p95=0.0, max=0)
    p95 = float(np.percentile(c, 95))
    return dict(f=target / max(p95, 1.0), p50=float(np.percentile(c, 50)), p95=p95, max=int(c.max()))


def equity_v2(exit_ts, r, f, d0, d1):
    """daily returns, equity (start 1.0 before day d0) over days d0..d1 inclusive"""
    nd = d1 - d0 + 1
    di = np.clip(np.asarray(exit_ts, np.int64) // DAY - d0, 0, nd - 1)
    dr = f * np.bincount(di, weights=np.asarray(r, float), minlength=nd)
    eq = np.cumprod(np.maximum(1.0 + dr, 1e-9))
    return dr, eq


def _v2_core(exit_ts, r, f, d0, d1):
    r = np.asarray(r, float)
    exit_ts = np.asarray(exit_ts, np.int64)
    n = len(r)
    nan = float("nan")
    out = dict(f=f, trades=n, net_r=float(r.sum()))
    wins, loss = r[r > 0], r[r < 0]
    gw, gl = wins.sum(), -loss.sum()
    out["pf"] = float(gw / gl) if gl > 0 else (float("inf") if gw > 0 else nan)
    out["win_rate"] = float((r > 0).mean()) if n else nan
    out["avg_win"] = float(wins.mean()) if len(wins) else nan
    out["avg_loss"] = float(-loss.mean()) if len(loss) else nan
    out["payoff"] = out["avg_win"] / out["avg_loss"] if len(wins) and len(loss) else nan
    out["expectancy"] = float(r.mean()) if n else nan
    dr, eq = equity_v2(exit_ts, r, f, d0, d1)
    nd = len(dr)
    out["n_days"] = nd
    out["net_ret_pct"] = float((eq[-1] - 1.0) * 100.0)
    out["cagr_pct"] = float((eq[-1] ** (365.0 / nd) - 1.0) * 100.0) if nd > 0 else nan
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    out["max_dd_pct"] = float(((peak - eq) / peak).max() * 100.0)
    out["ret_over_dd"] = out["net_ret_pct"] / out["max_dd_pct"] if out["max_dd_pct"] > 0 else nan
    le = np.log(eq)
    out["r2_logeq"] = float(np.corrcoef(np.arange(nd), le)[0, 1] ** 2) if nd > 2 and le.std() > 0 else nan
    # months with at least one closed trade
    md = (np.arange(d0, d1 + 1) * DAY).astype("datetime64[ns]").astype("datetime64[M]").astype(int)
    tm = (exit_ts.astype("datetime64[ns]").astype("datetime64[M]").astype(int)) if n else np.array([], int)
    months = np.unique(tm)
    prev = np.r_[1.0, eq]
    rets, labels = [], []
    for m in months:
        idx = np.flatnonzero(md == m)
        if len(idx) == 0:
            continue
        rets.append(eq[idx[-1]] / prev[idx[0]] - 1.0)
        labels.append(m)
    rets = np.array(rets)
    out["n_months_traded"] = len(rets)
    out["pos_month_share"] = float((rets > 0).mean()) if len(rets) else nan
    pos = rets[rets > 0].sum() if len(rets) else 0.0
    out["best_month_share"] = float(rets.max() / pos) if pos > 0 else nan
    sd = dr.std(ddof=1) if nd > 2 else 0.0
    if sd > 0:
        z = (dr - dr.mean()) / dr.std()
        out["sharpe_daily"] = float(dr.mean() / sd)
        out["sharpe_ann"] = out["sharpe_daily"] * math.sqrt(365.0)
        out["skew_daily"] = float((z ** 3).mean())
        out["kurt_daily"] = float((z ** 4).mean())
    else:
        out.update(sharpe_daily=nan, sharpe_ann=nan, skew_daily=nan, kurt_daily=nan)
    o = np.argsort(exit_ts, kind="stable")
    out["nw_t"], out["nw_p"] = metrics.newey_west_p(r[o]) if n >= 3 else (nan, nan)
    return out


COST_VARIANTS = (("r1", "p1"), ("r2", "p2"), ("ratr", "atr"), ("rsp2", "sp2"), ("rsp3", "sp3"))


def run_v2(df, d0, d1, f, rcol="r0"):
    """df = ADMITTED trades of the window (symbol/entry_ts/exit_ts/unit/r columns), d0..d1 = window day numbers.
    Returns the full dict at base cost plus net_r / pf / net_ret_pct / max_dd_pct / cagr_pct at +1, +2 ticks,
    0.1 ATR, spread x2, x3 (keys prefixed p1_, p2_, atr_, sp2_, sp3_)."""
    out = _v2_core(df["exit_ts"].to_numpy(), df[rcol].to_numpy(), f, d0, d1)
    for col, nm in COST_VARIANTS:
        if col in df:
            v = _v2_core(df["exit_ts"].to_numpy(), df[col].to_numpy(), f, d0, d1)
            for k in ("net_r", "pf", "net_ret_pct", "max_dd_pct", "cagr_pct"):
                out[f"{nm}_{k}"] = v[k]
    return out


def day_range(w0, w1):
    return int(w0) // DAY, (int(w1) - 1) // DAY
