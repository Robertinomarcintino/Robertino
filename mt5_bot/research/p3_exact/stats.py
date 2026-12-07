# -*- coding: utf-8 -*-
"""Statistics of the exact-indicator track (PLAN 11.4 and 11.5).

Reused, not rewritten (file: function):
  research/p3_search/mining.py            week_index, weekly_t_events      weekly t-score: one-sample t of the weekly sums of R (week of the ENTRY bar, weeks with a trade only, at least MIN_WEEKS = 10)
  research/p3_search2/conv.py             profit_factor, pctile
  research/p3_setups/sim/stats.py         reward_risk
  sim/metrics.py                          compute_all (win rate, profit factor, reward-to-risk, max drawdown, annual return, return / drawdown, profitable and best month; account currency)
  sim/score.py                            gates (T1 to T9; T8 from the stress metrics)
  sim/proof.py                            weekday_equity, daily_returns
  research/p3_videoset/sim.py             financing (nights and the financing estimate by today's swap table), as the earlier tracks

Net result per trade in R: r = side * (exit - fill) / dist - commission / dist (spread is in the fill / exit prices). Financing is NOT part of r in the base setting (the newest earlier track,
research/p3_videoset_c, also screens without it and reports it beside); ``include_financing=True`` subtracts the estimate where it exists.

CLASSIFIED (PLAN 11.4): in EACH of zones 1, 2, 3: mean R > 0, trades >= 60 (30 on D1), weekly t >= 2. A NaN t-score (fewer than 10 weeks, or no variance) fails.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np
import pandas as pd

from research.p3_search import mining as M
from research.p3_search2 import conv as V
from research.p3_setups.sim import stats as ST
from sim import metrics as MET
from sim import proof as PROOF
from sim import score as SCORE

from . import zones as Z

T_MIN = 2.0
START_EQUITY = MET.START_EQUITY
RISK_FRACTION = 0.005            # PLAN section 2: standard sizing, 0.5% of current equity at the hard stop
SHARPE_DAYS = 260                # weekday returns (sim/proof.weekday_equity), annualised with sqrt(260); filled in by the Simulator
BOOT_RESAMPLES = 10000


def seed_from_text(text: str, base: int = 0) -> int:
    """Deterministic seed from a text (the unit id): first 8 hex digits of SHA-256, plus a base."""
    return (int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16) + int(base)) % (2 ** 31 - 1)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- net R
def net_r(trades: dict, fin_r=None, include_financing: bool = False) -> np.ndarray:
    r = np.asarray(trades["r"], np.float64)
    if include_financing and fin_r is not None:
        f = np.asarray(fin_r, np.float64)
        r = r - np.where(np.isfinite(f), f, 0.0)
    return r


# ---------------------------------------------------------------------------------------------------------------------------------------------------- classification
def zone_basic(r, t_entry, side=None) -> dict:
    """Trades, mean R and weekly t-score of one set of trades (one zone)."""
    r = np.asarray(r, np.float64)
    n = len(r)
    if n == 0:
        return {"n": 0, "n_long": 0, "n_short": 0, "mean_r": np.nan, "t_weekly": np.nan, "n_weeks": 0}
    t, w, mean = M.weekly_t_events(M.week_index(t_entry), r)
    sd = np.asarray(side) if side is not None else None
    return {"n": int(n), "n_long": int((sd > 0).sum()) if sd is not None else -1, "n_short": int((sd < 0).sum()) if sd is not None else -1, "mean_r": float(mean), "t_weekly": float(t), "n_weeks": int(w)}


def classify_zones(r, t_entry, zone, tf: str, side=None) -> dict:
    """PLAN 11.4. Returns {"zones": {z: {n, mean_r, t_weekly, min_trades, ok_mean, ok_n, ok_t, ok}}, "classified": bool}."""
    r, t_entry, zone = np.asarray(r, np.float64), np.asarray(t_entry, np.int64), np.asarray(zone)
    need = Z.min_trades(tf)
    out = {}
    for z in Z.ZONES:
        m = zone == z
        b = zone_basic(r[m], t_entry[m], None if side is None else np.asarray(side)[m])
        with np.errstate(invalid="ignore"):
            b.update(min_trades=need, ok_mean=bool(b["mean_r"] > 0), ok_n=bool(b["n"] >= need), ok_t=bool(b["t_weekly"] >= T_MIN))
        b["ok"] = b["ok_mean"] and b["ok_n"] and b["ok_t"]
        out[z] = b
    return {"zones": out, "classified": all(out[z]["ok"] for z in Z.ZONES)}


# ---------------------------------------------------------------------------------------------------------------------------------------------------- equity at standard sizing
def sequential_account(r, t_entry_day, t_exit_day, start=START_EQUITY, risk=RISK_FRACTION):
    """Account result of non-overlapping trades at standard sizing: each trade risks ``risk`` of the equity realised before it. Returns (E_before, pnl)."""
    r = np.asarray(r, np.float64)
    e_before = np.empty(len(r))
    pnl = np.empty(len(r))
    e = float(start)
    for i in range(len(r)):
        e_before[i] = e
        pnl[i] = risk * e * r[i]
        e += pnl[i]
    return e_before, pnl


def daily_equity(trades: dict, r, chart_t, chart_c, d0, d1, start=START_EQUITY, risk=RISK_FRACTION) -> tuple:
    """Daily marked-to-market equity (server-time calendar days d0 .. d1, epoch days) at standard sizing, and the pnl per trade in account currency. A trade open at the end of a day is marked at the bid
    close of that day's last bar (the exit spread and the commission are not in the mark; they are in the realised result). Trades are in entry order and do not overlap."""
    r = np.asarray(r, np.float64)
    n = len(r)
    e_before, pnl = sequential_account(r, None, None, start, risk)
    days = np.arange(d0, d1 + 1)
    eq = np.full(len(days), float(start))
    if n:
        t = np.asarray(chart_t, np.int64)
        ex_day = t[trades["ix"]] // 86400
        en_day = t[trades["ie"]] // 86400
        # realised: pnl of a trade counts from the end of its exit day
        add = np.zeros(len(days) + 1)
        pos = np.clip(ex_day - d0, 0, len(days))
        np.add.at(add, pos, pnl)
        eq = eq + np.cumsum(add[:-1])
        side, fill, dist, ie, ix = trades["side"], trades["fill"], trades["dist"], trades["ie"], trades["ix"]
        for i in range(n):
            a, b = int(max(en_day[i], d0)), int(min(ex_day[i] - 1, d1))
            if b < a:
                continue
            dd = np.arange(a, b + 1)
            m = np.searchsorted(t, (dd + 1) * 86400, side="left") - 1          # last bar of each day
            good = (m >= ie[i]) & (m < ix[i])
            if not good.any():
                continue
            un = risk * e_before[i] * side[i] * (np.asarray(chart_c, np.float64)[m[good]] - fill[i]) / dist[i]
            eq[dd[good] - d0] += un
    s = pd.Series(eq, index=pd.to_datetime(days * 86400, unit="s").normalize(), name="equity")
    return s, pnl


def longest_under_water_days(eq: pd.Series, start=START_EQUITY) -> int:
    """Longest stretch (calendar days) from an equity high to the day it is regained (or to the last day if it never is). The starting equity is the first high."""
    v = np.concatenate([[float(start)], eq.to_numpy(float)])
    d = np.concatenate([[eq.index[0] - pd.Timedelta(days=1)], eq.index.to_numpy()])
    d = pd.to_datetime(d)
    peak = v[0]
    peak_day = d[0]
    best = 0
    for i in range(1, len(v)):
        if v[i] >= peak:
            peak, peak_day = v[i], d[i]
        else:
            best = max(best, (d[i] - peak_day).days)
    return int(best)


def longest_losing_streak(r) -> int:
    best = cur = 0
    for x in np.asarray(r, float):
        cur = cur + 1 if x < 0 else 0
        best = max(best, cur)
    return int(best)


def bootstrap_mean_ci(r, seed: int, n_resamples: int = BOOT_RESAMPLES, level: float = 0.95) -> tuple:
    """95% interval of the mean result per trade from an i.i.d. bootstrap of the REAL trades (a confidence interval for the mean, not a test; resamples of real trades only). Seeded numpy Generator."""
    r = np.asarray(r, np.float64)
    if len(r) < 2:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(r), size=(n_resamples, len(r)))
    means = r[idx].mean(axis=1)
    a = (1.0 - level) / 2.0
    return float(np.quantile(means, a)), float(np.quantile(means, 1.0 - a))


# ---------------------------------------------------------------------------------------------------------------------------------------------------- full list of PLAN 11.5
def _account_metrics(trades: dict, r, chart_t, chart_c, d0, d1) -> dict:
    """compute_all of sim/metrics.py on the daily equity of these trades; {} when there is no trade."""
    if len(r) == 0 or d1 < d0:
        return {}
    eq, pnl = daily_equity(trades, r, chart_t, chart_c, d0, d1)
    t = np.asarray(chart_t, np.int64)
    ep = pd.DataFrame({"episode_id": np.arange(len(r)), "symbol": "x", "entry_time": t[trades["ie"]], "exit_time": t[trades["ix"]], "net_pnl": pnl})
    m = MET.compute_all(ep, eq)
    m["_eq"], m["_pnl"] = eq, pnl
    return m


def full_stats(trades: dict, mask, *, chart, tf: str, seed: int, fin_r=None, include_financing: bool = False, stress_trades: dict = None, stress_mask=None, bench: dict = None,
               span: tuple = None) -> dict:
    """PLAN 11.5 for one set of trades (mask picks the zone or all). ``chart`` supplies t, c, sp and the zone data span; ``stress_trades`` the same unit run with the stress slippage (T8);
    ``bench`` = {"mean_r": array of benchmark set means, "t": array} for the difference to the neutral benchmark. span = (d0, d1) epoch days of the data in this zone (defaults to the trades' span)."""
    sel = np.nonzero(np.asarray(mask))[0]
    tr = {k: (v[sel] if isinstance(v, np.ndarray) and len(v) == len(mask) else v) for k, v in trades.items() if k != "skips"}
    r = net_r(tr, None if fin_r is None else np.asarray(fin_r)[sel], include_financing)
    n = len(r)
    out = {"n": int(n), "n_long": int((tr["side"] > 0).sum()) if n else 0, "n_short": int((tr["side"] < 0).sum()) if n else 0}
    if n == 0:
        return out
    t_chart = np.asarray(chart.t, np.int64)
    if span is None:
        span = (int(t_chart[tr["ie"]].min() // 86400), int(t_chart[tr["ix"]].max() // 86400))
    d0, d1 = int(span[0]), int(span[1])
    d0, d1 = min(d0, int(t_chart[tr["ie"]].min() // 86400)), max(d1, int(t_chart[tr["ix"]].max() // 86400))      # a trade that exits after the zone's last bar is still in the equity
    wt, nw, mean = M.weekly_t_events(M.week_index(tr["t_entry"]), r)
    pos, neg = r[r > 0], r[r < 0]
    sp_r = tr["sp_cost"] / tr["dist"]
    cm_r = chart.comm / tr["dist"]
    fin = np.asarray(fin_r, np.float64)[sel] if fin_r is not None else np.full(n, np.nan)
    out.update({"mean_r": float(mean), "median_r": float(np.median(r)), "win_rate": float((r > 0).mean()), "pf_r": V.profit_factor(r), "reward_risk_r": ST.reward_risk(r), "total_net_r": float(r.sum()),
                "t_weekly": float(wt), "n_weeks": int(nw), "longest_losing_streak": longest_losing_streak(r),
                "mean_r_long": float(r[tr["side"] > 0].mean()) if (tr["side"] > 0).any() else np.nan, "mean_r_short": float(r[tr["side"] < 0].mean()) if (tr["side"] < 0).any() else np.nan,
                "cost_spread_r_mean": float(sp_r.mean()), "cost_commission_r_mean": float(cm_r.mean() if np.ndim(cm_r) else cm_r),
                "cost_financing_r_mean": float(np.nanmean(fin)) if np.isfinite(fin).any() else np.nan, "n_financing_available": int(np.isfinite(fin).sum()),
                "financing_in_net_r": bool(include_financing)})
    out["mean_r_before_costs"] = float(np.mean(r + sp_r + cm_r + (np.where(np.isfinite(fin), fin, 0.0) if include_financing else 0.0)))
    out["total_r_before_costs"] = out["mean_r_before_costs"] * n
    nxw, nxc = np.asarray(tr["next_open_worse_r"], np.float64) if "next_open_worse_r" in tr else np.zeros(0), np.asarray(tr["next_bar_not_at_close"], np.float64) if "next_bar_not_at_close" in tr else np.zeros(0)
    out["mean_next_open_worse_r"] = float(nxw[np.isfinite(nxw)].mean()) if np.isfinite(nxw).any() else np.nan           # C10d: positive = the open of the next bar was worse for the trade than the fill close
    out["share_next_bar_not_at_close"] = float(nxc[np.isfinite(nxc)].mean()) if np.isfinite(nxc).any() else np.nan
    out["mae_r_mean"], out["mfe_r_mean"] = float(tr["mae_r"].mean()), float(tr["mfe_r"].mean())
    held_days = (tr["t_exit"] - tr["t_entry"]) / 86400.0
    out["avg_holding_bars"] = float(tr["held"].mean())
    out["avg_holding_days"] = float(held_days.mean())
    span_days = max(d1 - d0 + 1, 1)
    in_zone_bars = int(((t_chart // 86400 >= d0) & (t_chart // 86400 <= d1)).sum())
    out["time_in_market_share"] = float(tr["held"].sum() / max(in_zone_bars, 1))
    out["trades_per_month"] = float(n / (span_days / 30.4375))
    lo, hi = bootstrap_mean_ci(r, seed)
    out["boot_ci95_mean_r_lo"], out["boot_ci95_mean_r_hi"] = lo, hi
    out["boot_label"] = "i.i.d. bootstrap of the real trades, %d resamples, seed %d (interval of the mean, not a test)" % (BOOT_RESAMPLES, seed)
    yr = pd.to_datetime(tr["t_entry"], unit="s").year
    out["by_year_entry_r"] = {int(y): float(r[yr == y].sum()) for y in np.unique(yr)}
    am = _account_metrics(tr, r, t_chart, chart.c, d0, d1)
    if am:
        eq = am.pop("_eq")
        pnl = am.pop("_pnl")
        out.update({"acct_" + k: v for k, v in am.items()})
        out["acct_total_net_pnl_sum_trades"] = float(pnl.sum())
        out["longest_under_water_days"] = longest_under_water_days(eq)
        we = PROOF.weekday_equity(eq)
        dr = PROOF.daily_returns(we)
        out["sharpe_annualised"] = float(dr.mean() / dr.std(ddof=1) * math.sqrt(SHARPE_DAYS)) if len(dr) > 2 and dr.std(ddof=1) > 0 else np.nan
        if stress_trades is not None:
            ssel = np.nonzero(np.asarray(stress_mask))[0]
            st = {k: (v[ssel] if isinstance(v, np.ndarray) and len(v) == len(stress_mask) else v) for k, v in stress_trades.items() if k != "skips"}
            sr = np.asarray(st["r"], np.float64)
            sm = _account_metrics(st, sr, t_chart, chart.c, d0, d1) if len(sr) else {}
            if sm:
                sm.pop("_eq"), sm.pop("_pnl")
            out["stress_n"], out["stress_mean_r"], out["stress_pf_r"] = int(len(sr)), (float(sr.mean()) if len(sr) else np.nan), (V.profit_factor(sr) if len(sr) else np.nan)
            out["stress_acct_profit_factor"] = sm.get("profit_factor", np.nan)
            out["stress_acct_total_net_profit"] = sm.get("total_net_profit", np.nan)
            g = SCORE.gates(am, period="development", stress_metrics=sm if sm else {"profit_factor": np.nan, "total_net_profit": np.nan})
        else:
            g = SCORE.gates(am, period="development", stress_metrics=None)
        for code, v in g["gates"].items():
            out["gate_" + code] = (None if v["passed"] is None else bool(v["passed"]))
        out["gate_T9_note"] = "T9 from sim/score.py (period development = 200 trades); the track's own minimum is %d" % Z.min_trades(tf)
    if bench is not None and len(bench.get("mean_r", [])):
        bm = np.asarray(bench["mean_r"], float)
        bm = bm[np.isfinite(bm)]
        out["bench_n_sets"] = int(len(bm))
        out["bench_mean_r_median"] = float(np.median(bm)) if len(bm) else np.nan
        out["diff_to_bench_mean_r"] = float(mean - np.median(bm)) if len(bm) else np.nan
        out["pctile_mean_r_among_bench"] = V.pctile(bm, mean)
    return out


def zone_spans(chart) -> dict:
    """{zone: (d0, d1)} epoch days of the bars of each zone (data actually loaded); zones without bars are absent. Key 0 = all loaded bars."""
    t = np.asarray(chart.t, np.int64)
    z = Z.zone_of_times(t, chart.track)
    sp = {}
    if len(t):
        sp[0] = (int(t[0] // 86400), int(t[-1] // 86400))
    for zz in Z.ZONES:
        m = z == zz
        if m.any():
            sp[zz] = (int(t[m][0] // 86400), int(t[m][-1] // 86400))
    return sp
