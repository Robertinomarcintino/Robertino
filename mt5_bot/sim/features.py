"""Causal feature library (PLAN.md s2; programme 00_phase3_programme.md s3.1).

Every feature at bar i uses bars <= i only (higher-timeframe and previous-day features use the last
COMPLETED higher bar / day, i.e. bars strictly before the start of bar i's own group). A generic test
(tests/test_features.py) recomputes every registered feature on truncated data and compares.

DISCOVERY DATA ONLY: ``DISCOVERY_END`` (long-track default) and ``clip_discovery`` live here;
``load_discovery_bars`` is the only function in this package that reads real bar files; it takes the
unit's track end (PLAN v1.2: long 2019-01-01, recent 2022-01-01) from the data loader's
``period_bounds`` and clips before doing anything else. A unit of track none raises.

Output: DataFrame aligned to the input index, float32, NaN during warm-up.
This module must never import ``runners`` (look-ahead labels).
"""
from __future__ import annotations

import sys
from pathlib import Path

_MT5 = str(Path(__file__).resolve().parents[1])
if _MT5 not in sys.path:
    sys.path.insert(0, _MT5)

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from research.common import dataloader as _dl

DISCOVERY_END = 1546300800          # 2019-01-01 00:00 on the raw server-time axis (exclusive)
PRICE_COLS = ("time", "open", "high", "low", "close", "tick_volume")
SPARSE_MIN_BARS = 1000


# ------------------------------------------------------------------------------------------
# discovery clip, history trim, loading
# ------------------------------------------------------------------------------------------
def bars_to_frame(bars) -> pd.DataFrame:
    """dict from barsbin.load_bars_bin (or a DataFrame) -> DataFrame with 0..n-1 index."""
    if isinstance(bars, pd.DataFrame):
        return bars.reset_index(drop=True)
    return pd.DataFrame({k: v for k, v in bars.items() if k != "meta" and hasattr(v, "__len__")})


def clip_discovery(bars, end: int = DISCOVERY_END):
    """Drop every bar with time >= end (default DISCOVERY_END = 2019-01-01, the long track; the recent
    track ends 2022-01-01). Accepts DataFrame or dict of arrays."""
    df = bars_to_frame(bars)
    return df.loc[df["time"].to_numpy() < end].reset_index(drop=True)


def assert_discovery_only(bars, end: int = DISCOVERY_END) -> None:
    df = bars_to_frame(bars)
    if len(df) and int(df["time"].max()) >= end:
        raise AssertionError("bars at or after epoch %d present: discovery data only" % end)


def infer_step(time) -> int:
    """Bar step in seconds = most frequent positive time difference (metadata, not a feature)."""
    d = np.diff(np.asarray(time, dtype=np.int64))
    d = d[d > 0]
    if len(d) == 0:
        return 3600
    vals, cnt = np.unique(d, return_counts=True)
    return int(vals[np.argmax(cnt)])


def trim_sparse_history(bars) -> pd.DataFrame:
    """Drop everything before the first calendar year with >= 1000 bars (H1-or-lower data).

    D1-or-coarser input (step >= 86400) is returned unchanged. If no year reaches 1000 bars the
    input is returned unchanged (nothing to anchor on)."""
    df = bars_to_frame(bars)
    if len(df) == 0 or infer_step(df["time"].to_numpy()) >= 86400:
        return df
    years = pd.to_datetime(df["time"].to_numpy(), unit="s").year.to_numpy()
    ys, cnt = np.unique(years, return_counts=True)
    good = ys[cnt >= SPARSE_MIN_BARS]
    if len(good) == 0:
        return df
    return df.loc[years >= good[0]].reset_index(drop=True)


def _unit_name(path) -> str:
    n = Path(str(path)).name
    for ext in (".gz", ".bars"):
        if n.endswith(ext):
            n = n[: -len(ext)]
    return n


def load_discovery_bars(path, symbol: str | None = None, tracks_csv=None) -> pd.DataFrame:
    """Read a .bars/.bars.gz file, CLIP TO THE UNIT'S DISCOVERY END FIRST, then trim the sparse early
    history. `symbol` is the symbol or file name of the unit (default: the file name without
    extension); its track comes from reports/universe_tracks.csv (`tracks_csv` injectable) and the
    end epoch from ``dataloader.period_bounds``. Track none (or a unit missing from the table) raises
    ValueError naming the unit. Asserts that no bar at or after the end survives."""
    name = symbol if symbol is not None else _unit_name(path)
    _, end = _dl.period_bounds(_dl.track_of(name, tracks_csv), "discovery", name=name)
    exp = str(Path(__file__).resolve().parents[1] / "export")
    if exp not in sys.path:
        sys.path.insert(0, exp)
    import barsbin
    raw = barsbin.load_bars_bin(path)
    df = clip_discovery(bars_to_frame(raw), end)
    df = trim_sparse_history(df)
    assert_discovery_only(df, end)
    return df


# ------------------------------------------------------------------------------------------
# helpers on plain arrays
# ------------------------------------------------------------------------------------------
def _nan_inf(x):
    x = np.asarray(x, dtype=np.float64)
    return np.where(np.isfinite(x), x, np.nan)


def _shift(x, k):
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def _roll(x, w, how):
    s = pd.Series(x).rolling(w, min_periods=w)
    return getattr(s, how)().to_numpy()


def _div(a, b, zero=np.nan):
    """a/b with 0 where b == 0 (if zero is given) and NaN kept for NaN inputs."""
    with np.errstate(all="ignore"):
        out = np.divide(a, b)
    bad = (b == 0) & np.isfinite(a)
    return np.where(bad, zero, out)


def _run_length(b):
    idx = np.arange(len(b))
    last_false = np.maximum.accumulate(np.where(~b, idx, -1))
    return (idx - last_false).astype(np.float64)


def _bars_since_extreme(x, n, kind):
    """Bars since the most recent bar holding the max (kind='max') / min of the last n bars (incl. current)."""
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    chunk = 20000
    for s in range(0, len(x) - n + 1, chunk):
        e = min(len(x), s + chunk + n - 1)
        w = sliding_window_view(x[s:e], n)[:, ::-1]
        idx = np.argmax(w, axis=1) if kind == "max" else np.argmin(w, axis=1)
        out[s + n - 1:s + n - 1 + len(idx)] = idx
    return out


def wilder(x, n, min_periods=None):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False,
                            min_periods=n if min_periods is None else min_periods).mean().to_numpy()


def true_range(h, l, c):
    pc = _shift(c, 1)
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
    tr[0] = h[0] - l[0]
    return tr


def atr_wilder(bars, n=20) -> np.ndarray:
    """ATR(n) Wilder smoothing (recursive, seeded with the first true range), float64, NaN for the
    first n-1 bars. Public so outcomes use exactly the same A as the features."""
    df = bars_to_frame(bars)
    h, l, c = (df[k].to_numpy(np.float64) for k in ("high", "low", "close"))
    return wilder(true_range(h, l, c), n)


# ------------------------------------------------------------------------------------------
# context with cached building blocks
# ------------------------------------------------------------------------------------------
class Ctx:
    """Per-computation cache of building blocks for one bar DataFrame."""

    def __init__(self, bars, step=None):
        df = bars_to_frame(bars)
        self.n = len(df)
        self.t = df["time"].to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (df[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
        self.v = (df["tick_volume"].to_numpy(np.float64) if "tick_volume" in df.columns
                  else np.full(self.n, np.nan))
        self.step = int(step) if step else infer_step(self.t)
        self._cache = {}

    def memo(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    # --- building blocks
    @property
    def tr(self):
        return self.memo("tr", lambda: true_range(self.h, self.l, self.c))

    @property
    def A(self):
        return self.memo("A", lambda: wilder(self.tr, 20))

    def ret_A(self, k):
        return self.memo(("ret", k), lambda: _div(self.c - _shift(self.c, k), self.A))

    def ema(self, n):
        return self.memo(("ema", n), lambda: pd.Series(self.c).ewm(span=n, adjust=False, min_periods=n)
                        .mean().to_numpy())

    def ema_slope(self, n):
        """(EMA_i - EMA_{i-5}) / 5 / A: slope per bar, in A units, averaged over 5 bars."""
        return self.memo(("slope", n), lambda: _div((self.ema(n) - _shift(self.ema(n), 5)) / 5.0, self.A))

    def er(self, n):
        def f():
            net = np.abs(self.c - _shift(self.c, n))
            path = _roll(np.abs(self.c - _shift(self.c, 1)), n, "sum")
            return _nan_inf(_div(net, path, zero=0.0))
        return self.memo(("er", n), f)

    def adx_block(self, n=14):
        def f():
            h, l = self.h, self.l
            up, dn = h - _shift(h, 1), _shift(l, 1) - l
            pdm = np.where((up > dn) & (up > 0), up, 0.0)
            mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
            tr = self.tr.copy()
            for a in (pdm, mdm, tr):
                a[0] = np.nan
            str_ = wilder(tr, n)
            pdi = 100.0 * _div(wilder(pdm, n), str_)
            mdi = 100.0 * _div(wilder(mdm, n), str_)
            dx = 100.0 * _div(np.abs(pdi - mdi), pdi + mdi, zero=0.0)
            return pdi, mdi, wilder(dx, n)
        return self.memo(("adx", n), f)

    def hh(self, n):
        return self.memo(("hh", n), lambda: _roll(self.h, n, "max"))

    def ll(self, n):
        return self.memo(("ll", n), lambda: _roll(self.l, n, "min"))

    def bb(self):
        def f():
            sma = _roll(self.c, 20, "mean")
            sd = _roll(self.c, 20, "std")
            return sma, sd
        return self.memo("bb", f)

    @property
    def hour(self):
        return (self.t // 3600) % 24

    @property
    def weekday(self):
        return ((self.t // 86400) + 3) % 7

    # --- grouping into higher bars
    def group_bars(self, key):
        """Aggregate consecutive bars sharing ``key`` (non-decreasing int array) into OHLCV."""
        first = np.concatenate(([0], np.nonzero(np.diff(key) != 0)[0] + 1))
        last = np.concatenate((first[1:] - 1, [self.n - 1]))
        agg = pd.DataFrame({
            "time": key[first], "open": self.o[first],
            "high": np.maximum.reduceat(self.h, first), "low": np.minimum.reduceat(self.l, first),
            "close": self.c[last], "tick_volume": np.add.reduceat(np.nan_to_num(self.v), first)})
        return agg, key[first]

    def map_previous_group(self, key, values):
        """For each bar, the value of the PREVIOUS existing group (NaN if none)."""
        _, gkeys = self.group_bars(key)
        pos = np.searchsorted(gkeys, key, side="left") - 1
        out = np.full(self.n, np.nan)
        ok = pos >= 0
        out[ok] = values[pos[ok]]
        return out


# ------------------------------------------------------------------------------------------
# registry
# ------------------------------------------------------------------------------------------
FEATURES: dict = {}


def register(name, warmup, description):
    def deco(fn):
        if name in FEATURES:
            raise ValueError("duplicate feature " + name)
        FEATURES[name] = (fn, int(warmup), description)
        return fn
    return deco


def _add(name, warmup, description, fn):
    register(name, warmup, description)(fn)


# --- volatility and basics
_add("A", 20, "ATR(20), Wilder, price units", lambda x: x.A)
for _k in (1, 4, 16, 64):
    _add(f"ret{_k}_A", max(_k, 20), f"{_k}-bar close return / A", lambda x, k=_k: x.ret_A(k))
_add("tr_A", 20, "true range / A", lambda x: _div(x.tr, x.A))
_add("rv_ratio_20_120", 121, "std of log returns over 20 bars / over 120 bars",
     lambda x: _nan_inf(_div(_roll(np.log(x.c / _shift(x.c, 1)), 20, "std"),
                             _roll(np.log(x.c / _shift(x.c, 1)), 120, "std"))))
for _w in (120, 500):
    _add(f"A_pct{_w}", 19 + _w, f"percentile rank (0..1) of A within the last {_w} bars",
         lambda x, w=_w: pd.Series(x.A).rolling(w, min_periods=w).rank(pct=True).to_numpy())
_add("bb_width_pct120", 19 + 120, "percentile rank over 120 bars of Bollinger(20,2) width / SMA20",
     lambda x: pd.Series(_div(4 * x.bb()[1], x.bb()[0])).rolling(120, min_periods=120)
     .rank(pct=True).to_numpy())
_add("bb_z", 20, "(close - SMA20) / std20 (0 if std = 0)",
     lambda x: _nan_inf(_div(x.c - x.bb()[0], x.bb()[1], zero=0.0)))
for _n in (10, 40):
    _add(f"er{_n}", _n + 1, f"Kaufman efficiency ratio over {_n} bars (0 if no movement)",
         lambda x, n=_n: x.er(n))
_add("adx14", 28, "ADX(14) Wilder", lambda x: x.adx_block()[2])
_add("plus_di14", 14, "+DI(14) Wilder", lambda x: x.adx_block()[0])
_add("minus_di14", 14, "-DI(14) Wilder", lambda x: x.adx_block()[1])

# --- range position
for _n in (20, 55, 250):
    _add(f"dist_hh{_n}_A", _n, f"(close - highest high of last {_n} bars) / A (<= 0)",
         lambda x, n=_n: _div(x.c - x.hh(n), x.A))
    _add(f"dist_ll{_n}_A", _n, f"(close - lowest low of last {_n} bars) / A (>= 0)",
         lambda x, n=_n: _div(x.c - x.ll(n), x.A))
    _add(f"range_pos{_n}", _n, f"(close - LL) / (HH - LL) over last {_n} bars (0.5 if flat)",
         lambda x, n=_n: _div(x.c - x.ll(n), x.hh(n) - x.ll(n), zero=0.5))
    _add(f"since_hh{_n}", _n, f"bars since the highest high of the last {_n} bars",
         lambda x, n=_n: x.memo(("sh", n), lambda: _bars_since_extreme(x.h, n, "max")))
    _add(f"since_ll{_n}", _n, f"bars since the lowest low of the last {_n} bars",
         lambda x, n=_n: x.memo(("sl", n), lambda: _bars_since_extreme(x.l, n, "min")))

# --- trend
for _n in (20, 50, 200):
    _add(f"ema{_n}_slope_A", _n + 5, f"EMA{_n} slope per bar (5-bar average) in A units (EMA converges ~3x span)",
         lambda x, n=_n: x.ema_slope(n))
_add("ema_agree", 205, "sum of signs of the three EMA slopes (-3..+3)",
     lambda x: np.sign(x.ema_slope(20)) + np.sign(x.ema_slope(50)) + np.sign(x.ema_slope(200)))
_add("consec_up", 2, "consecutive closes above the previous close",
     lambda x: np.where(np.arange(x.n) < 1, np.nan, _run_length(x.c > _shift(x.c, 1))))
_add("consec_dn", 2, "consecutive closes below the previous close",
     lambda x: np.where(np.arange(x.n) < 1, np.nan, _run_length(x.c < _shift(x.c, 1))))

# --- candle shape
_rng = lambda x: x.h - x.l
_add("body_share", 1, "|close-open| / (high-low) (0 if flat bar)",
     lambda x: _div(np.abs(x.c - x.o), _rng(x), zero=0.0))
_add("upper_wick_share", 1, "(high - max(open,close)) / (high-low)",
     lambda x: _div(x.h - np.maximum(x.o, x.c), _rng(x), zero=0.0))
_add("lower_wick_share", 1, "(min(open,close) - low) / (high-low)",
     lambda x: _div(np.minimum(x.o, x.c) - x.l, _rng(x), zero=0.0))
_add("inside_bar", 2, "1 if high<=prev high and low>=prev low",
     lambda x: np.where(np.arange(x.n) < 1, np.nan,
                        ((x.h <= _shift(x.h, 1)) & (x.l >= _shift(x.l, 1))).astype(float)))
_add("outside_bar", 2, "1 if high>prev high and low<prev low",
     lambda x: np.where(np.arange(x.n) < 1, np.nan,
                        ((x.h > _shift(x.h, 1)) & (x.l < _shift(x.l, 1))).astype(float)))
_add("gap_A", 20, "(open - previous close) / A", lambda x: _div(x.o - _shift(x.c, 1), x.A))


# --- tick volume
def _vol_ratio20(x):
    den = _roll(_shift(x.v, 1), 20, "mean")
    return _nan_inf(_div(x.v, den))


def _vol_ratio_how(x):
    how = x.weekday * 24 + x.hour
    s = pd.Series(x.v)
    den = s.groupby(how).transform(lambda g: g.shift(1).rolling(60, min_periods=20).mean()).to_numpy()
    return _nan_inf(_div(x.v, den))


_add("vol_ratio20", 21, "tick volume / mean of the previous 20 bars", _vol_ratio20)
_add("vol_ratio_how60", 168 * 20 + 1,
     "tick volume / mean of the same hour-of-week over the previous 60 occurrences (needs >= 20)",
     _vol_ratio_how)

# --- calendar
_add("hour", 0, "hour of day (server time)", lambda x: x.hour.astype(float))
_add("weekday", 0, "weekday, 0 = Monday (server time)", lambda x: x.weekday.astype(float))
_add("how", 0, "hour of week = weekday*24 + hour", lambda x: (x.weekday * 24 + x.hour).astype(float))


# --- previous completed day
def _prev_day(x, which):
    def f():
        day = x.t // 86400
        agg, _ = x.group_bars(day)
        vals = {"high": agg["high"].to_numpy(), "low": agg["low"].to_numpy(),
                "close": agg["close"].to_numpy()}[which]
        return x.map_previous_group(day, vals)
    return x.memo(("pd", which), f)


_add("pd_high_dist_A", 24, "(close - previous completed day's high) / A (warm-up: 1 day of bars, H1 figure)",
     lambda x: _div(x.c - _prev_day(x, "high"), x.A))
_add("pd_low_dist_A", 24, "(close - previous completed day's low) / A (warm-up: 1 day of bars, H1 figure)",
     lambda x: _div(x.c - _prev_day(x, "low"), x.A))
_add("pd_close_dist_A", 24, "(close - previous completed day's close) / A (warm-up: 1 day of bars, H1 figure)",
     lambda x: _div(x.c - _prev_day(x, "close"), x.A))


# --- higher-timeframe context (last COMPLETED higher bar only)
def _htf_block(x, f):
    def build():
        key = x.t - x.t % (f * x.step)
        agg, _ = x.group_bars(key)
        hx = Ctx(agg, step=f * x.step)
        a = hx.A
        feats = {
            "ret4_A": hx.ret_A(4),
            "ema20_slope_A": hx.ema_slope(20),
            "close_vs_ema20_A": _div(hx.c - hx.ema(20), a),
            "er10": hx.er(10),
            "adx14": hx.adx_block()[2],
        }
        return key, {k: x.map_previous_group(key, v) for k, v in feats.items()}
    return x.memo(("htf", f), build)[1]


_HTF_WARM = {"ret4_A": 21, "ema20_slope_A": 26, "close_vs_ema20_A": 21, "er10": 11, "adx14": 29}
_HTF_DESC = {"ret4_A": "4-bar return / A_htf", "ema20_slope_A": "EMA20 slope per bar in A_htf units",
             "close_vs_ema20_A": "(close - EMA20) / A_htf", "er10": "efficiency ratio over 10 htf bars",
             "adx14": "ADX(14)"}
for _f in (4, 24):
    for _name, _w in _HTF_WARM.items():
        _add(f"htf{_f}_{_name}", _w * _f + _f,
             f"higher timeframe x{_f}, last completed htf bar: {_HTF_DESC[_name]}",
             lambda x, f=_f, nm=_name: _htf_block(x, f)[nm])


# ------------------------------------------------------------------------------------------
def feature_names() -> list:
    return list(FEATURES)


def warmup_bars(name, step=3600) -> int:
    """Warm-up in bars for bar length ``step`` seconds. Registry figures are for H1; the previous-day
    and hour-of-week features scale with the number of bars per day / week."""
    w = FEATURES[name][1]
    if name.startswith("pd_"):
        return max(20, 86400 // step)
    if name == "vol_ratio_how60":
        return (604800 // step) * 20 + 1
    return w


def compute_features(bars, names=None, step=None, dtype=np.float32) -> pd.DataFrame:
    """Compute registered features on one bar DataFrame; returns a DataFrame aligned to its index.

    names: iterable of feature names (default all). step: bar length in seconds (default inferred).
    """
    df = bars if isinstance(bars, pd.DataFrame) else bars_to_frame(bars)
    names = list(FEATURES) if names is None else list(names)
    for nm in names:
        if nm not in FEATURES:
            raise KeyError("unknown feature " + nm)
    ctx = Ctx(df, step=step)
    out = {nm: np.asarray(FEATURES[nm][0](ctx), dtype=np.float64).astype(dtype) for nm in names}
    return pd.DataFrame(out, index=df.index)
