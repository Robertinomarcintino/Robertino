"""Screening harness: score entry masks against the outcome library.

SCREENING APPROXIMATION ONLY. ``portfolio_equity`` books realised results at the exit date; there is
no marked-to-market, no portfolio risk cap. The event-driven simulator of phase 2 is the authority.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import costs as _costs
from .outcomes import OutcomeSet, REASON_NAMES

TRADE_COLUMNS = ["symbol", "signal_idx", "entry_time", "direction", "r", "bars_held", "exit_time",
                 "mae_r", "mfe_r", "exit_reason"]


# ------------------------------------------------------------------------------------------
# trades from masks
# ------------------------------------------------------------------------------------------
def _walk(sig, bars_held):
    """One-at-a-time walk. sig: sorted signal bar indices; bars_held: their holding bars (>= 1).
    Position from signal i occupies bars i+1 .. i+bars_held; the next signal may be on bar
    i + bars_held (enters at the open of the bar after the exit bar). Returns positions in ``sig``."""
    if len(sig) == 0:
        return np.zeros(0, np.int64)
    nxt = np.searchsorted(sig, sig + bars_held.astype(np.int64), side="left")
    taken = []
    k = 0
    m = len(sig)
    while k < m:
        taken.append(k)
        k = nxt[k]
    return np.asarray(taken, dtype=np.int64)


def _signals(mask_long, mask_short, outcome: OutcomeSet):
    """Signal bars and direction codes; bars where both masks fire are ignored; NaN outcomes dropped."""
    ml = np.asarray(mask_long, dtype=bool) if mask_long is not None else np.zeros(len(outcome.time), bool)
    ms = np.asarray(mask_short, dtype=bool) if mask_short is not None else np.zeros(len(outcome.time), bool)
    ml, ms = ml & np.isfinite(outcome.long.r), ms & np.isfinite(outcome.short.r)
    both = ml & ms
    ml, ms = ml & ~both, ms & ~both
    sig = np.nonzero(ml | ms)[0]
    d = np.where(ml[sig], 1, -1).astype(np.int8)
    bh = np.where(d == 1, outcome.long.bars_held[sig], outcome.short.bars_held[sig])
    return sig, d, bh, int(both.sum())


def trades_from_mask(mask_long, mask_short, outcome: OutcomeSet, one_at_a_time=True) -> pd.DataFrame:
    """Trade table from entry masks (signal known at the close of bar i, entry at the open of i+1).

    one_at_a_time: skip signals while a position from this definition is open (per symbol).
    Both masks true on the same bar -> the bar is ignored (ambiguous). Columns: TRADE_COLUMNS."""
    sig, d, bh, n_both = _signals(mask_long, mask_short, outcome)
    if one_at_a_time:
        pos = _walk(sig, bh)
        sig, d, bh = sig[pos], d[pos], bh[pos]
    lg = d == 1
    pick = lambda a, b: np.where(lg, a[sig], b[sig])      # noqa: E731
    ex = (sig + bh).astype(np.int64)
    tm = outcome.time
    tr = pd.DataFrame({
        "symbol": outcome.symbol, "signal_idx": sig, "entry_time": tm[sig + 1], "direction": d,
        "r": pick(outcome.long.r, outcome.short.r), "bars_held": bh.astype(np.int64),
        "exit_time": tm[ex],
        "mae_r": pick(outcome.long.mae_r, outcome.short.mae_r),
        "mfe_r": pick(outcome.long.mfe_r, outcome.short.mfe_r),
        "exit_reason": pick(outcome.long.exit_reason, outcome.short.exit_reason).astype(np.int8)})
    tr.attrs["n_both_masks_ignored"] = n_both
    return tr[TRADE_COLUMNS]


# ------------------------------------------------------------------------------------------
# summary
# ------------------------------------------------------------------------------------------
def _pf(r: np.ndarray) -> float:
    gp, gl = r[r > 0].sum(), -r[r < 0].sum()
    if gl == 0:
        return float("inf") if gp > 0 else float("nan")
    return float(gp / gl)


def _core(r: np.ndarray) -> dict:
    n = len(r)
    if n == 0:
        return {"n": 0, "win_rate": np.nan, "profit_factor": np.nan, "reward_to_risk": np.nan,
                "mean_r": np.nan, "median_r": np.nan, "t_stat": np.nan, "top5_share": np.nan}
    w, lo = r[r > 0], r[r < 0]
    rr = (w.mean() / -lo.mean()) if len(w) and len(lo) else np.nan
    sd = r.std(ddof=1) if n > 1 else np.nan
    t = r.mean() / (sd / np.sqrt(n)) if n > 1 and sd > 0 else np.nan
    k = max(1, int(np.ceil(0.05 * n)))
    tot = r.sum()
    top = np.sort(r)[::-1][:k].sum()
    return {"n": int(n), "win_rate": float((r > 0).mean()), "profit_factor": _pf(r),
            "reward_to_risk": float(rr), "mean_r": float(r.mean()), "median_r": float(np.median(r)),
            "t_stat": float(t), "top5_share": float(top / tot) if tot != 0 else np.nan}


def summarise(trades: pd.DataFrame, period=None) -> dict:
    """Summary of a trade table. Win = net R > 0 (costs already inside R).

    top5_share = sum of the best ceil(5%) trades / total R (NaN if total is 0; > 1 when the rest is
    net negative). by_year uses the calendar year of entry (server time). halves split the period
    (default: first to last entry time) at its midpoint in time. period = (t0, t1) epoch seconds."""
    out = _core(trades["r"].to_numpy(np.float64))
    out.update(_costs.cost_info())
    if len(trades) == 0:
        out.update({"by_year": pd.DataFrame(), "first_half": _core(np.zeros(0)), "second_half": _core(np.zeros(0))})
        return out
    et = trades["entry_time"].to_numpy(np.int64)
    year = pd.to_datetime(et, unit="s").year
    rows = {}
    for y in np.unique(year):
        rows[int(y)] = _core(trades["r"].to_numpy(np.float64)[year == y])
    out["by_year"] = pd.DataFrame(rows).T[["n", "win_rate", "profit_factor", "mean_r", "median_r", "t_stat"]]
    t0, t1 = period if period is not None else (et.min(), et.max())
    mid = t0 + (t1 - t0) / 2.0
    r = trades["r"].to_numpy(np.float64)
    out["first_half"] = _core(r[et <= mid])
    out["second_half"] = _core(r[et > mid])
    return out


# ------------------------------------------------------------------------------------------
# random benchmark
# ------------------------------------------------------------------------------------------
@dataclass
class BenchmarkResult:
    means: np.ndarray
    n_long: int
    n_short: int
    seed: int
    n_resamples: int
    short_draws: int = 0         # resamples where the requested counts could not be reached
    notes: list = field(default_factory=list)

    def percentile(self, observed: float) -> float:
        """Percent of resample means strictly below the observed value (ties count half)."""
        if len(self.means) == 0 or not np.isfinite(observed):
            return float("nan")
        lo = (self.means < observed).sum()
        eq = (self.means == observed).sum()
        return float(100.0 * (lo + 0.5 * eq) / len(self.means))

    def summary(self) -> dict:
        m = self.means[np.isfinite(self.means)]
        return {"mean": float(m.mean()) if len(m) else np.nan, "std": float(m.std(ddof=1)) if len(m) > 1 else np.nan,
                "p05": float(np.percentile(m, 5)) if len(m) else np.nan,
                "p95": float(np.percentile(m, 95)) if len(m) else np.nan,
                "n_resamples": self.n_resamples, "seed": self.seed}


def _random_trades(rng, elig_idx, n_long, n_short, outcome: OutcomeSet, one_at_a_time=True):
    """One resample: returns array of r values (n_long longs + n_short shorts) or None if impossible.

    Draw K random eligible bars with random direction (p = n_long / n), walk the one-at-a-time rule,
    then keep exactly n_long long and n_short short trades at random; double K until enough."""
    n_tot = n_long + n_short
    p_long = n_long / n_tot
    K = int(min(len(elig_idx), max(2 * n_tot, 10)))
    while True:
        sig = np.sort(rng.choice(elig_idx, size=K, replace=False))
        d = np.where(rng.random(K) < p_long, 1, -1)
        rl, rs = outcome.long.r[sig], outcome.short.r[sig]
        bh = np.where(d == 1, outcome.long.bars_held[sig], outcome.short.bars_held[sig])
        r = np.where(d == 1, rl, rs)
        ok = np.isfinite(r) & np.isfinite(bh)
        sig, d, bh, r = sig[ok], d[ok], bh[ok], r[ok]
        pos = _walk(sig, bh) if one_at_a_time else np.arange(len(sig))
        d, r = d[pos], r[pos]
        li, si = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        if len(li) >= n_long and len(si) >= n_short:
            sel = np.concatenate((rng.choice(li, n_long, replace=False) if n_long else li[:0],
                                  rng.choice(si, n_short, replace=False) if n_short else si[:0]))
            return r[sel]
        if K >= len(elig_idx):
            return None
        K = int(min(len(elig_idx), K * 2))


def random_benchmark(eligible_mask, n_long, n_short, outcome: OutcomeSet, n_resamples=1000, seed=0,
                     one_at_a_time=True) -> BenchmarkResult:
    """Distribution of mean R of random entries: same number of long / short trades, drawn from the
    eligible bars under the same one-at-a-time rule (neutral baseline Y0). Deterministic for a seed."""
    elig = np.asarray(eligible_mask, dtype=bool) & (np.isfinite(outcome.long.r) | np.isfinite(outcome.short.r))
    elig_idx = np.nonzero(elig)[0]
    rng = np.random.default_rng(seed)
    means = np.full(n_resamples, np.nan)
    res = BenchmarkResult(means, int(n_long), int(n_short), int(seed), int(n_resamples))
    if n_long + n_short == 0 or len(elig_idx) == 0:
        res.notes.append("no trades or no eligible bars")
        return res
    for b in range(n_resamples):
        r = _random_trades(rng, elig_idx, int(n_long), int(n_short), outcome, one_at_a_time)
        if r is None:
            res.short_draws += 1
        else:
            means[b] = r.mean()
    return res


# ------------------------------------------------------------------------------------------
# definition / group screening
# ------------------------------------------------------------------------------------------
@dataclass
class ScreenResult:
    symbol: str
    trades: pd.DataFrame
    summary: dict
    benchmark: BenchmarkResult | None
    bench_percentile: float


def screen_definition(outcome: OutcomeSet, mask_long, mask_short, eligible_mask=None, n_resamples=200,
                      seed=0, one_at_a_time=True) -> ScreenResult:
    """Screen one entry definition on one symbol. eligible_mask: bars from which random entries are
    drawn (default: all bars with a finite outcome). Counts are the trades actually taken."""
    tr = trades_from_mask(mask_long, mask_short, outcome, one_at_a_time)
    summ = summarise(tr)
    bench, pct = None, np.nan
    if n_resamples and len(tr):
        elig = np.ones(len(outcome.time), bool) if eligible_mask is None else eligible_mask
        n_l = int((tr["direction"] == 1).sum())
        bench = random_benchmark(elig, n_l, len(tr) - n_l, outcome, n_resamples, seed, one_at_a_time)
        pct = bench.percentile(summ["mean_r"])
    summ["bench_percentile"] = pct
    return ScreenResult(outcome.symbol, tr, summ, bench, pct)


@dataclass
class GroupResult:
    trades: pd.DataFrame
    summary: dict
    per_symbol: pd.DataFrame
    share_symbols_positive: float
    bench_means: np.ndarray | None
    bench_percentile: float


def screen_group(items: dict, n_resamples=200, seed=0, one_at_a_time=True) -> GroupResult:
    """Pool symbols. items: {symbol: (outcome, mask_long, mask_short[, eligible_mask])}.
    Pooled benchmark mean = trade-weighted mean of the per-symbol benchmark means (same resample index)."""
    parts, rows, benches, weights = [], [], [], []
    for k, (sym, item) in enumerate(sorted(items.items())):
        oc, ml, ms = item[0], item[1], item[2]
        elig = item[3] if len(item) > 3 else None
        res = screen_definition(oc, ml, ms, elig, n_resamples, seed + 1000 * k, one_at_a_time)
        if len(res.trades):
            res.trades["symbol"] = sym
        parts.append(res.trades)
        s = res.summary
        rows.append({"symbol": sym, "n": s["n"], "win_rate": s["win_rate"], "profit_factor": s["profit_factor"],
                     "mean_r": s["mean_r"], "t_stat": s["t_stat"], "bench_percentile": s["bench_percentile"]})
        if res.benchmark is not None:
            benches.append(res.benchmark.means)
            weights.append(s["n"])
    pooled = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=TRADE_COLUMNS)
    per = pd.DataFrame(rows).set_index("symbol") if rows else pd.DataFrame()
    summ = summarise(pooled)
    share = float((per["mean_r"] > 0).mean()) if len(per) else np.nan
    summ["share_symbols_positive"] = share
    bm, pct = None, np.nan
    if benches:
        w = np.asarray(weights, float)
        bm = (np.vstack(benches) * w[:, None]).sum(axis=0) / w.sum()
        pct = BenchmarkResult(bm, 0, 0, seed, n_resamples).percentile(summ["mean_r"])
    summ["bench_percentile"] = pct
    return GroupResult(pooled, summ, per, share, bm, pct)


# ------------------------------------------------------------------------------------------
# portfolio equity (screening approximation)
# ------------------------------------------------------------------------------------------
def portfolio_episodes(trades: pd.DataFrame, risk_fraction=0.005, start_equity=10_000.0) -> pd.DataFrame:
    """Trades -> episodes in the schema of metrics.py (episode_id, symbol, entry_time, exit_time,
    net_pnl, direction, risk_amount). Trades are booked in exit-time order at risk_fraction of the
    CURRENT (realised) equity; no marked-to-market, no portfolio risk cap."""
    t = trades.sort_values(["exit_time", "entry_time"], kind="stable").reset_index(drop=True)
    eq = float(start_equity)
    pnl = np.zeros(len(t))
    risk = np.zeros(len(t))
    r = t["r"].to_numpy(np.float64)
    for i in range(len(t)):
        risk[i] = eq * risk_fraction
        pnl[i] = risk[i] * r[i]
        eq = max(eq + pnl[i], 0.0)
    return pd.DataFrame({"episode_id": np.arange(len(t)), "symbol": t["symbol"].to_numpy(),
                         "entry_time": t["entry_time"].to_numpy(np.float64),
                         "exit_time": t["exit_time"].to_numpy(np.float64), "net_pnl": pnl,
                         "direction": t["direction"].to_numpy(), "risk_amount": risk})


def portfolio_equity(trades: pd.DataFrame, risk_fraction=0.005, start_equity=10_000.0) -> pd.Series:
    """Daily equity (end of day, tz-naive DatetimeIndex, calendar days first..last exit, forward
    filled), realised results booked at the exit date. SCREENING APPROXIMATION (see module doc)."""
    if len(trades) == 0:
        return pd.Series(dtype=float, name="equity")
    ep = portfolio_episodes(trades, risk_fraction, start_equity)
    day = pd.to_datetime(ep["exit_time"].to_numpy(np.int64), unit="s").normalize()
    eq = (start_equity + ep["net_pnl"].cumsum()).clip(lower=0.0)
    s = pd.Series(eq.to_numpy(), index=day).groupby(level=0).last()
    full = pd.date_range(s.index.min(), s.index.max(), freq="D")
    s = s.reindex(full).ffill()
    s.index.name = "date"
    s.name = "equity"
    return s
