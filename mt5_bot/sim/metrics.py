"""Performance metrics for one candidate (PLAN.md v1.0 section 2, "How results are measured").

INPUT SCHEMA (validated; violations raise ``SchemaError`` with a plain message)
--------------------------------------------------------------------------------
``episodes``: pandas DataFrame, one row per trade episode (PLAN s2 "Trade": from first entry
until the position is flat; pyramid adds and partial exits belong to the episode).
    episode_id  unique id (any hashable)
    symbol      str
    entry_time  epoch seconds, broker SERVER time as exported (number)
    exit_time   epoch seconds, >= entry_time
    net_pnl     float, account currency, AFTER spread, commission, swap and slippage
    direction   optional (not used for metrics)
    risk_amount optional (not used for metrics)
A trade belongs to the period of its FIRST entry (PLAN s4): see ``episodes_in_period``.

``equity``: pandas Series (or DataFrame with an ``equity`` column, or a one-column DataFrame)
of DAILY marked-to-market equity (open positions included) at standard sizing.
    index  = server-time calendar date (DatetimeIndex, tz-naive; time-of-day is dropped),
             strictly increasing after dropping the time of day
    value  = equity at the END of that day, finite, >= 0
The series does not contain the starting equity itself; ``start_equity`` (default 10,000,
PLAN s2 "Start equity 10,000 in account currency") is passed separately and is treated as the
equity before the first date.

All ratios are FRACTIONS (win rate 0.40, drawdown 0.15, annual return 0.20), never percents.
NaN means "not defined" (for example win rate with no trades); every gate treats NaN as a FAIL.
+inf is a real value (profit factor with no losing trade); gates pass it, the score clips it.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np
import pandas as pd

START_EQUITY: float = 10_000.0
DAYS_PER_YEAR: float = 365.25
REQUIRED_EPISODE_COLUMNS: tuple[str, ...] = (
    "episode_id", "symbol", "entry_time", "exit_time", "net_pnl",
)


class SchemaError(ValueError):
    """Input tables do not follow the documented schema."""


# --------------------------------------------------------------------------- validation
def validate_episodes(episodes: pd.DataFrame) -> pd.DataFrame:
    """Return a checked copy of ``episodes`` (numeric columns as float). Raises SchemaError."""
    if not isinstance(episodes, pd.DataFrame):
        raise SchemaError("episodes must be a pandas DataFrame")
    missing = [c for c in REQUIRED_EPISODE_COLUMNS if c not in episodes.columns]
    if missing:
        raise SchemaError(f"episodes is missing required column(s): {missing}")
    df = episodes.copy()
    for col in ("entry_time", "exit_time", "net_pnl"):
        try:
            df[col] = pd.to_numeric(df[col], errors="raise").astype(float)
        except (ValueError, TypeError) as exc:
            raise SchemaError(f"episodes column {col!r} must be numeric: {exc}") from exc
        if not np.isfinite(df[col].to_numpy()).all():
            raise SchemaError(f"episodes column {col!r} contains NaN or infinite values")
    if df["episode_id"].isna().any() or df["symbol"].isna().any():
        raise SchemaError("episodes columns 'episode_id' and 'symbol' must not contain missing values")
    if df["episode_id"].duplicated().any():
        raise SchemaError("episodes column 'episode_id' must be unique")
    if (df["exit_time"] < df["entry_time"]).any():
        raise SchemaError("episodes has exit_time earlier than entry_time")
    return df


def validate_equity(equity: pd.Series | pd.DataFrame) -> pd.Series:
    """Return a checked daily equity Series (DatetimeIndex normalised to midnight). Raises SchemaError."""
    if isinstance(equity, pd.DataFrame):
        if "equity" in equity.columns:
            equity = equity["equity"]
        elif equity.shape[1] == 1:
            equity = equity.iloc[:, 0]
        else:
            raise SchemaError("equity DataFrame needs an 'equity' column or exactly one column")
    if not isinstance(equity, pd.Series):
        raise SchemaError("equity must be a pandas Series (or DataFrame)")
    if len(equity) == 0:
        raise SchemaError("equity is empty")
    try:
        idx = pd.DatetimeIndex(equity.index)
    except (ValueError, TypeError) as exc:
        raise SchemaError(f"equity index must be dates: {exc}") from exc
    if idx.tz is not None:
        raise SchemaError("equity index must be tz-naive (server-time dates)")
    idx = idx.normalize()
    try:
        values = pd.to_numeric(equity, errors="raise").astype(float).to_numpy()
    except (ValueError, TypeError) as exc:
        raise SchemaError(f"equity values must be numeric: {exc}") from exc
    if not np.isfinite(values).all():
        raise SchemaError("equity contains NaN or infinite values")
    if (values < 0).any():
        raise SchemaError("equity contains negative values")
    if not idx.is_monotonic_increasing or idx.has_duplicates:
        raise SchemaError("equity index must be strictly increasing, one value per calendar date")
    return pd.Series(values, index=idx, name="equity")


# --------------------------------------------------------------------------- periods
def _entry_dates(df: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(df["entry_time"], unit="s").dt.normalize()


def episodes_in_period(episodes: pd.DataFrame, start: str | pd.Timestamp,
                       end: str | pd.Timestamp | None = None) -> pd.DataFrame:
    """Episodes whose FIRST ENTRY date lies in [start, end] (both inclusive; end None = open).

    PLAN s4: "A trade belongs to the period of its first entry." Exit time is irrelevant.
    """
    df = validate_episodes(episodes)
    d = _entry_dates(df)
    mask = d >= pd.Timestamp(start).normalize()
    if end is not None:
        mask &= d <= pd.Timestamp(end).normalize()
    return df[mask].reset_index(drop=True)


def equity_in_period(equity: pd.Series | pd.DataFrame, start: str | pd.Timestamp,
                     end: str | pd.Timestamp | None = None) -> pd.Series:
    """Equity points whose date lies in [start, end] (inclusive)."""
    eq = validate_equity(equity)
    mask = eq.index >= pd.Timestamp(start).normalize()
    if end is not None:
        mask &= eq.index <= pd.Timestamp(end).normalize()
    return eq[mask]


# --------------------------------------------------------------------------- episode metrics
def _pnl(episodes: pd.DataFrame) -> np.ndarray:
    return validate_episodes(episodes)["net_pnl"].to_numpy(dtype=float)


def number_of_episodes(episodes: pd.DataFrame) -> int:
    """PLAN s2 / T9: number of episodes."""
    return int(len(validate_episodes(episodes)))


def win_rate(episodes: pd.DataFrame) -> float:
    """PLAN s2: "Win rate (WR) = wins / episodes"; win = net result > 0. NaN with no episodes."""
    p = _pnl(episodes)
    if len(p) == 0:
        return math.nan
    return float((p > 0).sum() / len(p))


def profit_factor(episodes: pd.DataFrame) -> float:
    """PLAN s2: "sum of winning episodes / abs(sum of losing episodes), net".

    No episodes, or only break-even episodes: NaN. No losing episode but a winner: +inf.
    No winning episode but a loser: 0.0.
    """
    p = _pnl(episodes)
    gross_win = float(p[p > 0].sum())
    gross_loss = float(-p[p < 0].sum())
    if gross_win == 0.0 and gross_loss == 0.0:
        return math.nan
    if gross_loss == 0.0:
        return math.inf
    return gross_win / gross_loss


def reward_to_risk(episodes: pd.DataFrame) -> float:
    """PLAN s2: "average winning episode / abs(average losing episode), net".

    No episodes / only break-even: NaN. Winners but no loser: +inf. Losers but no winner: 0.0.
    """
    p = _pnl(episodes)
    wins, losses = p[p > 0], p[p < 0]
    if len(wins) == 0 and len(losses) == 0:
        return math.nan
    if len(losses) == 0:
        return math.inf
    if len(wins) == 0:
        return 0.0
    return float(wins.mean() / abs(losses.mean()))


# --------------------------------------------------------------------------- equity metrics
def max_drawdown(equity: pd.Series | pd.DataFrame, start_equity: float = START_EQUITY) -> float:
    """PLAN s2: "largest peak-to-trough fall of daily marked-to-market equity, in %" (fraction here).

    The starting equity counts as the first peak, so a fall on day one is a drawdown.
    """
    eq = validate_equity(equity)
    v = np.concatenate([[float(start_equity)], eq.to_numpy()])
    peak = np.maximum.accumulate(v)
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peak > 0, (peak - v) / peak, 0.0)
    return float(dd.max())


def annual_return(equity: pd.Series | pd.DataFrame, start_equity: float = START_EQUITY) -> float:
    """PLAN s2: "compound annual growth of equity at standard sizing, net".

    (last / start_equity)^(365.25 / days) - 1 with days = (last date - first date).days + 1 (the
    first day's result belongs to the period; consistent with drawdown using the start as first
    peak). Decided by lead 2026-12-02. NaN if there is no equity point or start_equity <= 0;
    -1.0 if last equity is 0.
    """
    eq = validate_equity(equity)
    days = (eq.index[-1] - eq.index[0]).days + 1
    last = float(eq.iloc[-1])
    if start_equity <= 0:
        return math.nan
    if last <= 0:
        return -1.0
    return float((last / float(start_equity)) ** (DAYS_PER_YEAR / days) - 1.0)


def return_over_drawdown(annual_ret: float, mdd: float) -> float:
    """PLAN T5: annual return / max drawdown. Zero drawdown: +inf if return > 0, else 0.0 if return == 0.
    NaN input gives NaN."""
    if math.isnan(annual_ret) or math.isnan(mdd):
        return math.nan
    if mdd == 0.0:
        if annual_ret > 0:
            return math.inf
        return 0.0 if annual_ret == 0 else -math.inf
    return float(annual_ret / mdd)


def monthly_results(equity: pd.Series | pd.DataFrame, start_equity: float = START_EQUITY) -> pd.Series:
    """PLAN s2: "change of marked-to-market equity per calendar month (server time)".

    Month-end equity = last equity point of the month. Change = month-end minus previous month-end;
    the FIRST month is measured from ``start_equity``. Months between first and last date with no
    data carry the previous equity (change 0). Partial first/last months are included as they are.
    Returns a Series indexed by monthly PeriodIndex.
    """
    eq = validate_equity(equity)
    per = eq.index.to_period("M")
    month_end = eq.groupby(per).last()
    full = pd.period_range(month_end.index.min(), month_end.index.max(), freq="M")
    month_end = month_end.reindex(full).ffill()
    prev = month_end.shift(1)
    prev.iloc[0] = float(start_equity)
    return (month_end - prev).rename("monthly_change")


def profitable_month_share(monthly: pd.Series) -> float:
    """PLAN T6: share of months with change > 0 (flat or negative months count as not profitable)."""
    if len(monthly) == 0:
        return math.nan
    return float((monthly > 0).sum() / len(monthly))


def best_month_share(monthly: pd.Series) -> float:
    """PLAN T7: best month / total net profit (sum of monthly changes = last equity - start equity).

    Total net profit <= 0: the share is +inf so that "best month <= 25%" FAILS.
    """
    if len(monthly) == 0:
        return math.nan
    total = float(monthly.sum())
    if total <= 0:
        return math.inf
    return float(monthly.max() / total)


# --------------------------------------------------------------------------- all together
def compute_all(episodes: pd.DataFrame, equity: pd.Series | pd.DataFrame,
                start_equity: float = START_EQUITY) -> dict[str, Any]:
    """All PLAN s2 metrics as one flat dict of plain Python numbers.

    Keys: n_episodes, n_wins, n_losses, win_rate, profit_factor, reward_to_risk, max_drawdown,
    annual_return, return_over_dd, n_months, profitable_month_share, best_month_share,
    total_net_profit (equity based: last equity - start_equity), net_profit_episodes (sum of
    episode net_pnl), start_equity.
    """
    ep = validate_episodes(episodes)
    eq = validate_equity(equity)
    p = ep["net_pnl"].to_numpy(dtype=float)
    mdd = max_drawdown(eq, start_equity)
    ar = annual_return(eq, start_equity)
    monthly = monthly_results(eq, start_equity)
    return {
        "n_episodes": number_of_episodes(ep),
        "n_wins": int((p > 0).sum()),
        "n_losses": int((p < 0).sum()),
        "win_rate": win_rate(ep),
        "profit_factor": profit_factor(ep),
        "reward_to_risk": reward_to_risk(ep),
        "max_drawdown": mdd,
        "annual_return": ar,
        "return_over_dd": return_over_drawdown(ar, mdd),
        "n_months": int(len(monthly)),
        "profitable_month_share": profitable_month_share(monthly),
        "best_month_share": best_month_share(monthly),
        "total_net_profit": float(eq.iloc[-1] - float(start_equity)),
        "net_profit_episodes": float(p.sum()),
        "start_equity": float(start_equity),
    }
