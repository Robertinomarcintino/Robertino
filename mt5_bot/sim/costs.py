"""Cost model ``cm-mt5-0.1`` for SCREENING (PLAN.md section 5).

Spread: measured median spread (points) per symbol, weekday and hour from tick statistics
(``spread_by_hour_ticks.tsv``). Commission: NOT measured yet (``COMMISSION_MEASURED = False``);
every summary produced by the screening code carries ``commission_notice()``.
Stress case (PLAN s5): every fill is worsened by 50% of the median spread of that hour, at least
1 point (``stress_slip_price``).

Time axis: raw broker server time as exported (epoch seconds of the naive datetime read as UTC).
weekday = ((t // 86400) + 3) % 7 (0 = Monday), hour = (t // 3600) % 24.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COST_MODEL_VERSION = "cm-mt5-0.1"
COMMISSION_MEASURED = False          # flip only when measured from tester deals / account history


def commission_notice() -> str:
    """Text every summary must surface while commission is not measured."""
    if COMMISSION_MEASURED:
        return "commission: measured table"
    return "commission not yet measured (treated as 0)"


def cost_info() -> dict:
    return {"cost_model": COST_MODEL_VERSION, "commission_measured": bool(COMMISSION_MEASURED),
            "commission_notice": commission_notice()}


def commission_price(symbol: str, table: dict | None = None) -> float:
    """Commission per ROUND TRIP in price units (same units as bar prices) for ``symbol``.

    ``table``: optional mapping symbol -> round-trip commission in price units. Default 0.
    """
    if not table:
        return 0.0
    return float(table.get(symbol, 0.0))


def weekday_hour(times) -> tuple[np.ndarray, np.ndarray]:
    t = np.asarray(times, dtype=np.int64)
    return ((t // 86400) + 3) % 7, (t // 3600) % 24


def _weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    ok = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not ok.any():
        return float("nan")
    v, w = values[ok], weights[ok]
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    cw = np.cumsum(w)
    return float(v[np.searchsorted(cw, 0.5 * cw[-1], side="left")])


class SpreadTable:
    """Per symbol a 7x24 table of median spread in points (+ overall weighted median)."""

    def __init__(self, tables: dict, overall: dict, points: dict):
        self.tables = tables      # symbol -> (7, 24) float64 points, NaN = no data
        self.overall = overall    # symbol -> float points
        self.points = points      # symbol -> point size (price units per point)

    @classmethod
    def from_tsv(cls, path) -> "SpreadTable":
        df = pd.read_csv(path, sep="\t")
        df = df.drop_duplicates(subset=["symbol", "weekday", "hour"], keep="last")
        tables, overall, points = {}, {}, {}
        for sym, g in df.groupby("symbol"):
            tab = np.full((7, 24), np.nan)
            tab[g["weekday"].to_numpy(int), g["hour"].to_numpy(int)] = g["median"].to_numpy(float)
            tables[sym] = tab
            overall[sym] = _weighted_median(g["median"].to_numpy(float), g["n_days"].to_numpy(float))
            points[sym] = float(g["point"].iloc[-1])
        return cls(tables, overall, points)

    def symbols(self):
        return sorted(self.tables)

    def median_points(self, symbol: str, times) -> np.ndarray:
        """Median spread in points per bar time (overall median where the bucket has no data)."""
        wd, hr = weekday_hour(times)
        out = self.tables[symbol][wd, hr]
        return np.where(np.isfinite(out), out, self.overall[symbol])

    def spread_price(self, symbol: str, times, point: float | None = None) -> np.ndarray:
        p = self.points[symbol] if point is None else point
        return self.median_points(symbol, times) * p

    def stress_slip_price(self, symbol: str, times, point: float | None = None) -> np.ndarray:
        """Stress case: per-fill worsening = max(50% of that hour's median spread, 1 point)."""
        p = self.points[symbol] if point is None else point
        return np.maximum(0.5 * self.median_points(symbol, times), 1.0) * p
