# -*- coding: utf-8 -*-
"""Episode table and account view of one event-simulator run (one definition x one cell)."""
from __future__ import annotations

import numpy as np
import pandas as pd

START = 10_000.0
EXTRA = ["gross", "commission", "swap", "spread_cost", "n_tp", "n_market", "n_moc", "adds_declined", "legs_declined", "gap"]
WORST_REASONS = ("sl", "stopout")


def _gap(rec, r, slx, k) -> bool:
    """A stop filled beyond its level (Q5: the last stop level of the episode is in ``stop_final``): the stop price was jumped at the open."""
    sf = rec.get("stop_final")
    if sf is None or k not in slx.index:
        return False
    tol = 1e-9 * max(1.0, abs(sf))
    return bool(slx.at[k, "min"] < sf - tol) if r.direction > 0 else bool(slx.at[k, "max"] > sf + tol)


def episode_table(strat, res, boundary: int) -> tuple:
    """(DataFrame of episodes, number of episodes without a strategy record). R = net result / planned risk (see DECISIONS)."""
    ep, tk = res.episodes, res.tickets
    if not len(ep):
        return pd.DataFrame(columns=["symbol", "t_entry", "t_exit", "net", "planned", "equity0", "r", "side", "part", "n_tickets",
                                     "n_sl", "both_stopped", "both_loss", "worst_exit", "stopout", "time_close", "data_end", "adds"] + EXTRA), 0
    g = tk.groupby("episode_id")
    n_sl = g["exit_reason"].apply(lambda s: int((s == "sl").sum()))
    worst = g["exit_reason"].apply(lambda s: bool(s.isin(WORST_REASONS).any()))
    so = g["exit_reason"].apply(lambda s: bool((s == "stopout").any()))
    tclose = g["exit_reason"].apply(lambda s: bool(s.isin(("market", "moc")).any()))
    dend = g["exit_reason"].apply(lambda s: bool((s == "end").any()))
    gx = tk.assign(is_tp=(tk["exit_reason"] == "tp"), is_mkt=(tk["exit_reason"] == "market"), is_moc=(tk["exit_reason"] == "moc")).groupby("episode_id").agg(
        gross=("gross_pnl", "sum"), commission=("commission", "sum"), swap=("swap", "sum"), spread_cost=("spread_cost", "sum"),
        n_tp=("is_tp", "sum"), n_market=("is_mkt", "sum"), n_moc=("is_moc", "sum"))
    slx = tk[tk["exit_reason"] == "sl"].groupby("episode_id")["exit_price"].agg(["min", "max"])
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
                     bool(tclose.get(k, False)), bool(dend.get(k, False)), int(rec.get("adds", 0)),
                     float(gx.at[k, "gross"]), float(gx.at[k, "commission"]), float(gx.at[k, "swap"]), float(gx.at[k, "spread_cost"]),
                     int(gx.at[k, "n_tp"]), int(gx.at[k, "n_market"]), int(gx.at[k, "n_moc"]), int(rec.get("adds_declined", 0)),
                     int(rec.get("legs_declined", 0)), _gap(rec, r, slx, k)))
    cols = ["symbol", "t_entry", "t_exit", "net", "planned", "equity0", "r", "side", "part", "n_tickets", "n_sl", "both_stopped",
            "both_loss", "worst_exit", "stopout", "time_close", "data_end", "adds"] + EXTRA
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


# ------------------------------------------------------------------------------------------------ Q5 / Q7 episode statistics
def _win_loss(r):
    w, l = r[r > 0], r[r < 0]
    return (float((r > 0).mean()) if len(r) else np.nan, float(w.mean()) if len(w) else np.nan, float(l.mean()) if len(l) else np.nan)


def structure_stats(e: pd.DataFrame, structure: str) -> dict:
    """Pooled episode statistics of one definition (one DataFrame of episodes, ``episode_table`` columns).
    Common: episodes, win rate, average win and loss (R), mean R in parts A and B. Q5: episodes with adds, their mean R and that of the
    others, share of episodes with adds that ended at a loss and the reason (see DECISIONS_Q5Q7). Q7: share of baskets ending at each leg
    count, at the hard stop, by target, by time; spread, financing and commission against the result before costs."""
    r = e["r"].to_numpy(float)
    wr, aw, al = _win_loss(r)
    out = {"episodes": int(len(e)), "win_rate": wr, "avg_win_r": aw, "avg_loss_r": al, "mean_r": float(r.mean()) if len(r) else np.nan,
           "net_usd": float(e["net"].sum()), "gross_usd": float(e["gross"].sum()), "spread_usd": float(e["spread_cost"].sum()),
           "financing_usd": float(-e["swap"].sum()), "commission_usd": float(e["commission"].sum())}
    for p in ("A", "B"):
        rp = e.loc[e["part"] == p, "r"].to_numpy(float)
        out["episodes_" + p], out["mean_r_" + p] = int(len(rp)), (float(rp.mean()) if len(rp) else np.nan)
        out["win_rate_" + p], out["avg_win_r_" + p], out["avg_loss_r_" + p] = _win_loss(rp)
    if structure == "Q5":
        wa = (e["adds"] > 0).to_numpy()
        out["episodes_with_adds"] = int(wa.sum())
        out["share_with_adds"] = float(wa.mean()) if len(e) else np.nan
        out["adds_total"] = int(e["adds"].sum())
        out["mean_r_with_adds"] = float(r[wa].mean()) if wa.any() else np.nan
        out["mean_r_without_adds"] = float(r[~wa].mean()) if (~wa).any() else np.nan
        lost = wa & (e["net"].to_numpy(float) < 0)
        out["with_adds_lost"] = int(lost.sum())
        out["share_with_adds_lost"] = float(lost.sum() / wa.sum()) if wa.any() else np.nan
        x = e[lost]
        gap = x["gap"].to_numpy(bool)
        time_ = ~gap & (x["n_moc"].to_numpy() > 0) & ~x["data_end"].to_numpy(bool)
        dend = ~gap & ~time_ & x["data_end"].to_numpy(bool)
        costs = ~gap & ~time_ & ~dend & (x["gross"].to_numpy(float) >= 0)
        unsafe = ~gap & ~time_ & ~dend & ~costs
        out |= {"lost_gap": int(gap.sum()), "lost_time_limit": int(time_.sum()), "lost_data_end": int(dend.sum()), "lost_costs": int(costs.sum()),
                "lost_unsafe_size": int(unsafe.sum()), "lost_with_declined_add": int((x["adds_declined"] > 0).sum()),
                "adds_declined_total": int(e["adds_declined"].sum())}
        out["mean_r_stopped_with_adds_gross_negative"] = float(r[wa & (e["gross"].to_numpy(float) < 0)].mean()) if (wa & (e["gross"].to_numpy(float) < 0)).any() else np.nan
    if structure == "Q7":
        n = e["n_tickets"].to_numpy(int)
        for k in (1, 2, 3, 4):
            out["share_%d_legs" % k] = float((n == k).mean()) if len(e) else np.nan
        tm = (e["n_market"].to_numpy(int) > 0)
        de = e["data_end"].to_numpy(bool)
        lvl = ~tm & ~de
        g = e["gross"].to_numpy(float)
        out["share_time"] = float(tm.mean()) if len(e) else np.nan
        out["share_data_end"] = float(de.mean()) if len(e) else np.nan
        out["share_target"] = float((lvl & (g > 0)).mean()) if len(e) else np.nan
        out["share_hard_stop"] = float((lvl & (g <= 0)).mean()) if len(e) else np.nan
        for k in (1, 2, 3, 4):
            out["hard_stop_at_%d_legs" % k] = int((lvl & (g <= 0) & (n == k)).sum())
        out["share_legs_declined"] = float((e["legs_declined"] > 0).mean()) if len(e) else np.nan
        before = out["gross_usd"] + out["spread_usd"]
        out["gross_before_spread_usd"] = before
        for k in ("spread", "financing", "commission"):
            out["%s_share_of_gross" % k] = out["%s_usd" % k] / before if before > 0 else np.nan
    return out


def structure_table(eps_by_def: dict, structure: str) -> pd.DataFrame:
    """Rows per definition x timeframe and per definition over all timeframes ('all'). ``eps_by_def`` = {(definition, tf): [episode frames]}."""
    rows = []
    keys = sorted(eps_by_def)
    for (d, tf) in keys:
        e = pd.concat(eps_by_def[(d, tf)], ignore_index=True)
        rows.append({"definition": d, "tf": tf} | structure_stats(e, structure))
    for d in sorted({k[0] for k in keys}):
        e = pd.concat([x for (dd, tf) in keys if dd == d for x in eps_by_def[(dd, tf)]], ignore_index=True)
        rows.append({"definition": d, "tf": "all"} | structure_stats(e, structure))
    return pd.DataFrame(rows)
