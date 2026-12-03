# -*- coding: utf-8 -*-
"""Episode table and account view of one event-simulator run (one definition x one cell)."""
from __future__ import annotations

import numpy as np
import pandas as pd

START = 10_000.0
WORST_REASONS = ("sl", "stopout")


def episode_table(strat, res, boundary: int) -> tuple:
    """(DataFrame of episodes, number of episodes without a strategy record). R = net result / planned risk (see DECISIONS)."""
    ep, tk = res.episodes, res.tickets
    if not len(ep):
        return pd.DataFrame(columns=["symbol", "t_entry", "t_exit", "net", "planned", "equity0", "r", "side", "part", "n_tickets",
                                     "n_sl", "both_stopped", "both_loss", "worst_exit", "stopout", "time_close", "data_end", "adds"]), 0
    g = tk.groupby("episode_id")
    n_sl = g["exit_reason"].apply(lambda s: int((s == "sl").sum()))
    worst = g["exit_reason"].apply(lambda s: bool(s.isin(WORST_REASONS).any()))
    so = g["exit_reason"].apply(lambda s: bool((s == "stopout").any()))
    tclose = g["exit_reason"].apply(lambda s: bool(s.isin(("market", "moc")).any()))
    dend = g["exit_reason"].apply(lambda s: bool((s == "end").any()))
    legloss = g["net_pnl"].apply(lambda s: bool((s < 0).all()))
    rows, missing = [], 0
    for r in ep.itertuples(index=False):
        rec = strat.eps.get((r.symbol, int(r.entry_time)))
        if rec is None:
            missing += 1
            continue
        k = r.episode_id
        planned = float(rec["planned_risk"])
        rows.append((r.symbol, int(r.entry_time), int(r.exit_time), float(r.net_pnl), planned, float(rec["equity0"]),
                     float(r.net_pnl) / planned if planned > 0 else np.nan,
                     0 if "d_dist" in rec else int(np.sign(r.direction)),
                     "A" if int(r.entry_time) < boundary else "B", int(r.n_tickets), int(n_sl.get(k, 0)),
                     bool(n_sl.get(k, 0) >= 2), bool(legloss.get(k, False)), bool(worst.get(k, False)), bool(so.get(k, False)),
                     bool(tclose.get(k, False)), bool(dend.get(k, False)), int(rec.get("adds", 0))))
    cols = ["symbol", "t_entry", "t_exit", "net", "planned", "equity0", "r", "side", "part", "n_tickets", "n_sl", "both_stopped",
            "both_loss", "worst_exit", "stopout", "time_close", "data_end", "adds"]
    return pd.DataFrame(rows, columns=cols), missing


def account_view(res, start: float = START) -> dict:
    """Net result, max drawdown and longest time under water of the daily marked-to-market equity, financing, stop-outs."""
    eq = res.equity
    out = {"net_usd": float(res.balance - start), "n_episodes_engine": int(len(res.episodes)),
           "stop_outs": int(res.counters["stop_outs"]), "financing_paid_usd": float(res.costs["swap_cost"]),
           "spread_cost_usd": float(res.costs["spread"]), "commission_usd": float(res.costs["commission"])}
    if not len(eq):
        return out | {"max_dd_pct": np.nan, "longest_underwater_days": np.nan, "n_days": 0}
    v = np.concatenate([[start], eq.to_numpy(float)])
    days = eq.index.to_numpy().astype("datetime64[D]").astype(np.int64)
    t = np.concatenate([[days[0] - 1], days]).astype(np.int64)
    peak = np.maximum.accumulate(v)
    dd = (peak - v) / peak
    hi = np.flatnonzero(v >= peak)                     # days on which the equity is at (or ties) its running high
    gaps = np.diff(t[hi])[np.diff(hi) > 1] if len(hi) > 1 else np.array([0])
    tail = t[-1] - t[hi[-1]] if hi[-1] < len(v) - 1 else 0
    out |= {"max_dd_pct": float(100.0 * dd.max()), "longest_underwater_days": int(max(gaps.max() if len(gaps) else 0, tail)),
            "n_days": int(len(eq)), "final_equity": float(v[-1]), "min_equity": float(v.min())}
    return out
