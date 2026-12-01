"""Gross trades -> net R per cost_model.yaml (cm-0.3).  All numbers are the yaml's assumptions.
round-turn cost (price units) = spread_mult*spread + commission + 2*slippage_ticks*tick  [or 2*0.1*ATR]
net R = gross R - cost / risk (risk = initial risk distance of the unit, price units)."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

from . import data

YAML = Path(__file__).resolve().parent.parent / "cost_model.yaml"
CM = yaml.safe_load(YAML.read_text())
COST_MODEL_VERSION = CM["version"]
COST_MODEL_SHA256 = hashlib.sha256(YAML.read_bytes()).hexdigest()

# Stooq symbol -> yaml spread_points key (aliases are an interpretation: same index, different vendor name)
ALIASES = {"ndx": "nas100", "spx": "us500", "dji": "us30", "dax": "ger40", "ukx": "uk100", "nkx": "jp225",
           "nas100": "nas100", "us500": "us500", "us30": "us30", "ger40": "ger40", "uk100": "uk100",
           "jp225": "jp225"}
USD_MAJORS = {"eurusd", "gbpusd", "usdjpy", "usdchf", "usdcad", "audusd", "nzdusd"}
G10 = {"usd", "eur", "gbp", "jpy", "chf", "cad", "aud", "nzd", "sek", "nok"}
METALS = ("xau", "xag", "xpt", "xpd")


def cost_class(region: str, asset_class: str, symbol: str) -> str:
    s = symbol.lower()
    if region == "us":
        return "us_stock"
    if asset_class == "currencies":
        return "commodity" if s.startswith(METALS) else "fx"
    if asset_class == "cryptocurrencies":
        return "crypto"
    if asset_class in ("indices", "indices cfds", "stooq stocks indices"):
        return "index"
    return "other"


def tick_for(cls: str, symbol: str, min_tick_obs: float) -> float:
    """cm-0.3: tick = the series' observed minimum increment; the class value is only a FALLBACK used when
    no increment can be observed (missing / NaN / <= 0)."""
    t = float(min_tick_obs) if min_tick_obs is not None else float("nan")
    if np.isfinite(t) and t > 0:
        return t
    fb = CM["tick"]["fallback"]
    key = "fx_jpy" if (cls == "fx" and "jpy" in symbol.lower()) else cls
    return float(fb.get(key, fb["other"]))


def fx_tier(symbol: str) -> str:
    s = symbol.lower().split(".")[0]
    if s in USD_MAJORS:
        return "default"
    if len(s) == 6 and s[:3] in G10 and s[3:] in G10:
        return "minor"
    return "exotic"


def dollar_volume_median(symbol: str, t0: int, t1: int, min_bars: int = 20):
    """median(close*volume) of the symbol's data-6 daily bars with t0 <= ts < t1 (the series' TRAIN window).
    None if unavailable."""
    ix = data.load_index("data-6")
    if not hasattr(dollar_volume_median, "_map"):
        dollar_volume_median._map = dict(zip(ix["symbol"], zip(ix["start"], ix["end"])))
    se = dollar_volume_median._map.get(symbol)
    if se is None:
        return None
    ts, o, h, l, c, v = data.load_series("data-6", int(se[0]), int(se[1]), t1)
    m = ts >= t0
    if m.sum() < min_bars:
        return None
    return float(np.median(c[m] * v[m]))


def us_spread_bps(dv):
    tiers = CM["classes"]["us_stock"]["spread_bps_by_dollar_volume"]
    if dv is None or not np.isfinite(dv):
        return float(CM["classes"]["us_stock"]["spread_default_bps"])
    for t in tiers:                      # ordered high to low
        if dv >= t["min_usd"]:
            return float(t["bps"])
    return float(tiers[-1]["bps"])


@dataclass
class CostSpec:
    cls: str
    symbol: str
    tick: float
    spread_points: float | None   # price units, if listed
    spread_bps: float             # used when spread_points is None
    commission_bps: float         # of entry price (fx)
    commission_abs: float         # price units (us_stock)
    dv: float | None = None

    def round_turn(self, entry_px, atr=None, slip_ticks=0.0, slip_atr=0.0, spread_mult=1.0):
        """vector of round-turn costs in price units"""
        px = np.asarray(entry_px, float)
        sp = np.full(px.shape, self.spread_points) if self.spread_points is not None else px * self.spread_bps * 1e-4
        sp = np.maximum(sp, self.tick) * spread_mult           # floor one tick
        com = px * self.commission_bps * 1e-4 + self.commission_abs
        slip = 2.0 * slip_ticks * self.tick
        if slip_atr:
            slip = slip + 2.0 * slip_atr * np.nan_to_num(np.asarray(atr, float))
        return sp + com + slip


def make_spec(region, asset_class, symbol, min_tick_obs, train_t0=None, train_t1=None) -> CostSpec:
    cls = cost_class(region, asset_class, symbol)
    tick = tick_for(cls, symbol, min_tick_obs)
    C = CM["classes"]
    pts = None
    bps = float(C.get(cls, C["other"]).get("spread_default_bps", C["other"]["spread_default_bps"]))
    com_bps = com_abs = 0.0
    dv = None
    s = symbol.lower().lstrip("^").split(".")[0]
    if cls == "fx":
        bps = float(C["fx"]["spread_" + fx_tier(symbol) + "_bps"])
        com_bps = 0.7        # PREREG/brief: 7 USD per 100k round turn ~ 0.7 bps of entry price
    elif cls in ("index", "commodity"):
        key = ALIASES.get(s, s)
        pts_tab = C[cls].get("spread_points", {})
        if key in pts_tab:
            pts = float(pts_tab[key])
        if cls == "commodity" and s in pts_tab:
            pts = float(pts_tab[s])
    elif cls == "us_stock":
        if train_t0 is not None:
            dv = dollar_volume_median(symbol, train_t0, train_t1)
        bps = us_spread_bps(dv)
        com_abs = 2.0 * C["us_stock"]["commission"]["usd"]
    return CostSpec(cls, symbol, tick, pts, bps, com_bps, com_abs, dv)


def net_r(r_gross, risk, entry_px, spec: CostSpec, atr=None, **kw):
    cost = spec.round_turn(entry_px, atr=atr, **kw)
    return np.asarray(r_gross, float) - cost / np.asarray(risk, float), cost
