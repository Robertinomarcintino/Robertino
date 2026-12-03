# -*- coding: utf-8 -*-
"""Account statistics of one definition: weekly returns in percent of equity, parts A / B, per-instrument results, per year, drawdown, cost shares, turnover."""
from __future__ import annotations

import numpy as np
import pandas as pd

START = 10_000.0
T_A, WEEKS_A, POS_SHARE = 3.0, 100, 0.60
T_B = 2.0


def weekly_returns(eq: pd.Series, first_entry: int | None, start=START) -> pd.Series:
    """Weekly returns (percent) from the daily equity: week = ISO week ending Sunday; counted from the first week with an open position."""
    if eq is None or not len(eq) or first_entry is None:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    w = eq.resample("W-SUN").last().dropna()
    prev = pd.concat([pd.Series([start], index=[w.index[0] - pd.Timedelta(days=7)]), w]).iloc[:-1].to_numpy()
    r = pd.Series(100.0 * (w.to_numpy() / prev - 1.0), index=w.index)
    wk = pd.Timestamp(first_entry, unit="s").normalize()
    wk = wk + pd.Timedelta(days=(6 - wk.weekday()))
    return r[r.index >= wk]


def tstat(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2 or x.std(ddof=1) == 0:
        return np.nan
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(n)))


def part_stats(w: pd.Series, tick: pd.DataFrame, boundary: int, part: str) -> dict:
    cut = pd.Timestamp(boundary, unit="s")
    ww = w[w.index < cut] if part == "A" else w[w.index >= cut]
    # tickets by exit time (part of the exit)
    ex = pd.to_datetime(tick["exit_time"], unit="s") if len(tick) else pd.Series(dtype="datetime64[ns]")
    tt = tick[(ex < cut) if part == "A" else (ex >= cut)] if len(tick) else tick
    per = tt.groupby("symbol")["net_pnl"].sum() if len(tt) else pd.Series(dtype=float)
    return {"weekly_mean": float(ww.mean()) if len(ww) else np.nan, "t": tstat(ww), "weeks": int(len(ww)),
            "pos_share": float((per > 0).mean()) if len(per) else np.nan, "n_instr": int(len(per))}


def judge(a: dict, b: dict) -> tuple:
    """(part A passed, survivor under s3c): A: mean > 0, t >= 3, weeks >= 100, positive share >= 60%; B: mean > 0, t >= 2, share >= 60%."""
    pa = bool(a["weekly_mean"] > 0 and a["t"] >= T_A and a["weeks"] >= WEEKS_A and a["pos_share"] >= POS_SHARE)
    pb = bool(b["weeks"] > 0 and b["weekly_mean"] > 0 and b["t"] >= T_B and b["pos_share"] >= POS_SHARE)
    return pa, pa and pb


def max_dd(eq: pd.Series, start=START) -> float:
    v = np.concatenate([[start], eq.to_numpy(float)]) if len(eq) else np.array([start])
    pk = np.maximum.accumulate(v)
    return float(100.0 * ((pk - v) / pk).max())


def per_year(eq: pd.Series, start=START) -> pd.Series:
    if not len(eq):
        return pd.Series(dtype=float)
    y = eq.groupby(eq.index.year).last()
    prev = np.r_[start, y.to_numpy()[:-1]]
    return pd.Series(100.0 * (y.to_numpy() / prev - 1.0), index=y.index)


def account(res, boundary, years, start=START, extra=None) -> dict:
    """All figures of one account run (``res`` a SimResult)."""
    tick = res.tickets
    fe = int(tick["entry_time"].min()) if len(tick) else None
    w = weekly_returns(res.equity, fe, start)
    a, b = part_stats(w, tick, boundary, "A"), part_stats(w, tick, boundary, "B")
    pa, sv = judge(a, b)
    gross = float(tick["gross_pnl"].sum()) if len(tick) else 0.0
    c = res.costs
    spread, comm, swap = float(c["spread"]), float(c["commission"]), float(c["swap_cost"])
    sh = lambda x: (x / gross if gross > 0 else np.nan)       # noqa: E731 - share of the gross result (only defined for a positive gross)
    n_t = int(len(tick))
    out = {"mean_w": float(w.mean()) if len(w) else np.nan, "t_w": tstat(w), "weeks": int(len(w)),
           "A_mean": a["weekly_mean"], "A_t": a["t"], "A_weeks": a["weeks"], "A_pos": a["pos_share"],
           "B_mean": b["weekly_mean"], "B_t": b["t"], "B_weeks": b["weeks"], "B_pos": b["pos_share"],
           "n_instr": int(tick["symbol"].nunique()) if n_t else 0,
           "pos_share": float((tick.groupby("symbol")["net_pnl"].sum() > 0).mean()) if n_t else np.nan,
           "ret_per_year": float(100.0 * ((res.balance / start) ** (1.0 / years) - 1.0)) if years > 0 and res.balance > 0 else np.nan,
           "max_dd": max_dd(res.equity, start), "net_usd": float(res.balance - start), "gross_usd": gross,
           "spread_usd": spread, "commission_usd": comm, "financing_usd": swap,
           "spread_share": sh(spread), "commission_share": sh(comm), "financing_share": sh(swap),
           "tickets": n_t, "turnover_per_year": n_t / years if years > 0 else np.nan,
           "stop_outs": int(res.counters.get("stop_outs", 0)), "passed_A": pa, "survivor": sv}
    if extra:
        out.update(extra)
    return out


def per_instrument(res, boundary) -> pd.DataFrame:
    """Net result (USD), tickets and gross result of every instrument in part A and part B (part of the ticket's exit time)."""
    t = res.tickets
    if not len(t):
        return pd.DataFrame(columns=["symbol", "part", "tickets", "net_usd", "gross_usd"])
    cut = int(boundary)
    t = t.assign(part=np.where(t["exit_time"].to_numpy() < cut, "A", "B"))
    g = t.groupby(["symbol", "part"]).agg(tickets=("net_pnl", "size"), net_usd=("net_pnl", "sum"), gross_usd=("gross_pnl", "sum")).reset_index()
    return g
