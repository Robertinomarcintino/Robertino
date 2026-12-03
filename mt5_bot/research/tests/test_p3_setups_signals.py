"""Tests of the stage-3 signal side (research/p3_setups/signals). SYNTHETIC FIXTURES ONLY (seeded random walks and
hand-built bar sequences): used to test code, never as data."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_setups import signals as S  # noqa: E402
from sim import features as F  # noqa: E402

T0 = 14004 * 86400          # a Monday 00:00 (server time)
PRICE = ["open", "high", "low", "close"]
# K: signals with i_sig < n - K are identical on a prefix of n bars (S10 needs the open of bar i_sig+1)
K_PREFIX = {s: 0 for s in S.SETUPS}
K_PREFIX["S10"] = 1


# ------------------------------------------------------------------------------------------
# fixtures
# ------------------------------------------------------------------------------------------
def rw_bars(n=4000, seed=1, step=3600, fat=False):
    """SYNTHETIC random-walk bars, weekdays only (weekend breaks exist)."""
    rng = np.random.default_rng(seed)
    t, cur = [], T0
    while len(t) < n:
        if ((cur // 86400) + 3) % 7 < 5:
            t.append(cur)
        cur += step
    t = np.array(t, np.int64)
    sd = 0.0008 * (1 + 0.5 * np.sin(np.arange(n) / 300.0))
    ret = rng.standard_t(3, n) * sd * 0.7 if fat else rng.normal(0, 1, n) * sd
    ev = list(range(200, n - 30, 250))               # injected capitulation / blow-off events (for S9)
    for q, e in enumerate(ev):
        sgn = -1.0 if q % 2 == 0 else 1.0
        ret[e:e + 12] += sgn * 0.002
        ret[e + 12] = -sgn * 0.0015
    c = 1.1 * np.exp(np.cumsum(ret))
    o = np.concatenate(([1.1], c[:-1])) * (1 + rng.normal(0, 1e-4, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0004, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0004, n)))
    vol = rng.integers(50, 500, n) * (1 + 2 * (rng.random(n) < 0.03))
    for q, e in enumerate(ev):
        j = e + 12
        if q % 2 == 0:
            lo[j] = o[j] * (1 - 0.006)
        else:
            hi[j] = o[j] * (1 + 0.006)
        vol[j] = 1500
    return pd.DataFrame({"time": t, "open": o, "high": hi, "low": lo, "close": c, "tick_volume": vol.astype(np.int64)})


def flip(bars, k=0.0):
    """The same bars upside down around the constant k (open/close -> k-p, high <-> low)."""
    b = bars.copy()
    b["open"], b["high"], b["low"], b["close"] = k - bars["open"], k - bars["low"], k - bars["high"], k - bars["close"]
    return b


class FB:
    """Hand-built bars: hourly from Monday 00:00 unless a step / skip is given."""

    def __init__(self, step=3600):
        self.rows = []
        self.times = []
        self.step = step

    def warm(self, n, level=100.0):
        for _ in range(n):
            k = len(self.rows)
            c = level + 0.1 * np.sin(k * 1.3)
            o = self.rows[-1][3] if self.rows else level
            h = max(o, c) + 1.0 + 0.05 * np.cos(0.7 * k)
            l = min(o, c) - 1.0 - 0.05 * np.cos(1.1 * k)
            self.add(o, h, l, c, 100)
        return self

    def add(self, o, h, l, c, v=100, t=None):
        if t is None:
            t = self.times[-1] + self.step if self.times else T0
        self.times.append(int(t))
        self.rows.append((o, h, l, c, v))
        return len(self.rows) - 1

    def frame(self):
        a = np.array(self.rows, float)
        return pd.DataFrame({"time": np.array(self.times, np.int64), "open": a[:, 0], "high": a[:, 1], "low": a[:, 2],
                             "close": a[:, 3], "tick_volume": a[:, 4].astype(np.int64)})


def sig(bars, setup, tf="H1"):
    return S.build(bars, tf, setup)


def A_of(bars):
    return F.atr_wilder(bars, 20)


def only(df, i, side=1):
    r = df[(df.i_sig == i) & (df.side == side)]
    assert len(r) == 1, "expected exactly one row at %d side %d, got\n%s" % (i, side, df)
    return r.iloc[0]


def assert_mirror_pair(bars, setup, tf="H1", i=None):
    """On the flipped fixture the same signal appears on the other side with mirrored prices."""
    a = sig(bars, setup, tf)
    b = sig(flip(bars), setup, tf)
    a2 = a.assign(side=-a.side).sort_values(["i_sig", "side"]).reset_index(drop=True)
    b2 = b.sort_values(["i_sig", "side"]).reset_index(drop=True)
    assert len(a2) == len(b2)
    assert (a2.i_sig.to_numpy() == b2.i_sig.to_numpy()).all() and (a2.side.to_numpy() == b2.side.to_numpy()).all()
    for col in ("entry_price", "stop_price", "cancel_level", "natural_target"):
        np.testing.assert_allclose(-a2[col].to_numpy(), b2[col].to_numpy(), rtol=0, atol=1e-9, equal_nan=True)
    np.testing.assert_allclose(a2.A, b2.A)
    assert (a2.cancel_side.to_numpy() == -b2.cancel_side.to_numpy()).all() or (a2.cancel_side == 0).all()


# ------------------------------------------------------------------------------------------
# generic: shape, columns, dtypes, applicable
# ------------------------------------------------------------------------------------------
def test_columns_and_dtypes():
    b = rw_bars(3000, 3, fat=True)
    for s in S.SETUPS:
        tf = "H1"
        d = sig(b, s, tf)
        assert list(d.columns) == S.COLUMNS
        assert d.i_sig.is_monotonic_increasing
        assert d.side.dtype == np.int8 and d.cancel_side.dtype == np.int8
        assert d.trend_ok.dtype == bool and d.session_ok.dtype == bool and d.uses_entry_open.dtype == bool
        assert set(d.side.unique()) <= {-1, 1}
        assert (d.setup == s).all()
        if s in ("S2", "S3", "S6"):
            assert (d.entry_type == "limit").all() and d.entry_price.notna().all() and d.cancel_level.notna().all()
            assert (d.expire_bars == {"S2": 24, "S3": 48, "S6": 24}[s]).all()
        else:
            assert (d.entry_type == "market").all() and d.entry_price.isna().all() and (d.expire_bars == 0).all()
            assert d.cancel_level.isna().all() and (d.cancel_side == 0).all()
        assert d.A.notna().all() and (d.A > 0).all()
        assert d.stop_price.notna().all()
        assert (d.uses_entry_open == (s == "S10")).all()
        if s in ("S7", "S10"):
            assert d.natural_target.notna().all()
        else:
            assert d.natural_target.isna().all()


def test_applicable():
    for s in S.SETUPS:
        assert S.applicable(s, "D1", "fx_cross") == (s not in ("S7", "S8", "S10"))
        assert S.applicable(s, "H4", "index") == (s not in ("S7", "S8", "S10"))
    assert S.applicable("S7", "H1", "fx_cross") and S.applicable("S8", "H1", "crypto")
    for g in ("index", "etf_us", "share_us", "share_de", "commodity"):
        assert S.applicable("S10", "H1", g)
    for g in ("fx_major_minor", "fx_cross", "fx_exotic", "crypto"):
        assert not S.applicable("S10", "H1", g)
    assert not S.applicable("S10", "H4", "index")
    with pytest.raises(ValueError):
        S.applicable("S14", "H1", "index")
    with pytest.raises(ValueError):
        S.build(rw_bars(200), "H4", "S7")
    with pytest.raises(ValueError):
        S.build(rw_bars(200), "H1", "S99")


def test_empty_and_tiny_inputs():
    for n in (0, 1, 5, 30):
        b = rw_bars(max(n, 1), 1).iloc[:n]
        for s in S.SETUPS:
            d = S.build(b, "H1", s)
            assert list(d.columns) == S.COLUMNS
            if n <= 5:
                assert len(d) == 0


def test_swings_function():
    b = rw_bars(500, 2)
    sh, sl, known = S.swings(b)
    h, l = b.high.to_numpy(), b.low.to_numpy()
    assert len(sh) == len(sl) == len(known) == len(b)
    for j in range(len(b)):
        if 3 <= j <= len(b) - 4:
            w = slice(j - 3, j + 4)
            assert (sh[j] == h[j]) == (h[j] >= h[w].max()) and (sl[j] == l[j]) == (l[j] <= l[w].min())
            assert np.isnan(sh[j]) == (h[j] < h[w].max())
        else:
            assert np.isnan(sh[j]) and np.isnan(sl[j])
    assert (known == np.arange(len(b)) + 3).all()
    # known 3 bars later: the value at j is unchanged when only bars <= j+3 are available
    sh2, sl2, _ = S.swings(b.iloc[:300])
    m = np.arange(300) <= 296
    assert np.array_equal(np.nan_to_num(sh2[m], nan=-1), np.nan_to_num(sh[:300][m], nan=-1))


# ------------------------------------------------------------------------------------------
# no look-ahead: prefix invariance
# ------------------------------------------------------------------------------------------
def _same(a, b, cols):
    for c in cols:
        x, y = a[c].to_numpy(), b[c].to_numpy()
        assert x.shape == y.shape, c
        if x.dtype.kind == "f":
            assert np.array_equal(x, y, equal_nan=True), c
        else:
            assert (x == y).all(), c


@pytest.mark.parametrize("setup", S.SETUPS)
@pytest.mark.parametrize("tf,seed,fat", [("H1", 11, False), ("H1", 12, True), ("D1", 13, True)])
def test_prefix_invariance(setup, tf, seed, fat):
    if tf != "H1" and setup in ("S7", "S8", "S10"):
        pytest.skip("H1 only")
    step = {"H1": 3600, "D1": 86400}[tf]
    full = S.build(rw_bars(4000, seed, step=step, fat=fat), tf, setup)
    bars = rw_bars(4000, seed, step=step, fat=fat)
    K = K_PREFIX[setup]
    cols = [c for c in S.COLUMNS if c != "session_ok"]
    for n in (700, 1900, 3333):
        pre = S.build(bars.iloc[:n].reset_index(drop=True), tf, setup)
        f = full[full.i_sig < n - K].reset_index(drop=True)
        p = pre[pre.i_sig < n - K].reset_index(drop=True)
        _same(f, p, cols)
        # session_ok uses the open time of bar i_sig+1: exact for i_sig < n-1
        f1 = full[full.i_sig < n - 1].reset_index(drop=True)
        p1 = pre[pre.i_sig < n - 1].reset_index(drop=True)
        assert (f1.session_ok.to_numpy() == p1.session_ok.to_numpy()).all()
        # a prefix never produces a row beyond its last bar (S10: not even the last one)
        assert (pre.i_sig <= n - 1 - (1 if setup == "S10" else 0)).all()


def test_fixtures_are_not_vacuous():
    """Every setup fires on the synthetic random-walk fixtures (otherwise the invariance tests prove nothing)."""
    tot = {s: 0 for s in S.SETUPS}
    for seed, fat in ((11, False), (12, True)):
        b = rw_bars(4000, seed, fat=fat)
        for s in S.SETUPS:
            tot[s] += len(S.build(b, "H1", s))
    for s, v in tot.items():
        assert v > 0, "%s never fires on the fixtures" % s


# ------------------------------------------------------------------------------------------
# mirror symmetry
# ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("setup", S.SETUPS)
def test_mirror_symmetry_random(setup):
    b = rw_bars(4000, 21, fat=True)
    a = S.build(b, "H1", setup)
    m = S.build(flip(b, 0.0), "H1", setup)          # pure negation: exact
    assert len(a) == len(m) and len(a) > 0
    a2 = a.assign(side=-a.side).sort_values(["i_sig", "side"]).reset_index(drop=True)
    m2 = m.sort_values(["i_sig", "side"]).reset_index(drop=True)
    for c in ("i_sig", "side", "expire_bars"):
        assert (a2[c].to_numpy() == m2[c].to_numpy()).all()
    for c in ("entry_price", "stop_price", "cancel_level", "natural_target"):
        assert np.array_equal(-a2[c].to_numpy(), m2[c].to_numpy(), equal_nan=True), c
    assert np.array_equal(a2.A.to_numpy(), m2.A.to_numpy())
    assert (a2.trend_ok.to_numpy() == m2.trend_ok.to_numpy()).all()
    assert (a2.cancel_side.to_numpy() == -m2.cancel_side.to_numpy()).all()
    # mirror around a non-zero constant: same signals up to floating-point rounding
    k = 2.0 * float(b.close.mean())
    mk = S.build(flip(b, k), "H1", setup).sort_values(["i_sig", "side"]).reset_index(drop=True)
    assert len(mk) == len(a2)
    assert (mk.i_sig.to_numpy() == a2.i_sig.to_numpy()).all() and (mk.side.to_numpy() == a2.side.to_numpy()).all()
    np.testing.assert_allclose(mk.stop_price.to_numpy(), k - a2.stop_price.to_numpy(), rtol=1e-9)
    np.testing.assert_allclose(mk.entry_price.to_numpy(), k - a2.entry_price.to_numpy(), rtol=1e-9)


# ------------------------------------------------------------------------------------------
# hand-built fixtures
# ------------------------------------------------------------------------------------------
def test_s2_fair_value_gap():
    f = FB().warm(30)
    f.add(100, 101, 99, 100)                         # 30 = i-2, high 101
    f.add(100, 104.5, 100, 104)                      # 31 up body 4
    f.add(104, 106, 102.5, 105)                      # 32 low 102.5 above 101 + 0.3 A
    f.add(105, 106, 104, 105)
    b = f.frame()
    A = A_of(b)
    d = sig(b, "S2")
    assert len(d) == 1
    r = only(d, 32)
    assert r.entry_type == "limit" and r.entry_price == 102.5 and r.expire_bars == 24
    assert r.cancel_level == 101 and r.cancel_side == -1
    assert r.stop_price == pytest.approx(101 - 0.25 * A[32]) and r.A == pytest.approx(A[32])
    assert 102.5 >= 101 + 0.3 * A[32] and 4 >= 1.0 * A[32]
    assert_mirror_pair(b, "S2")
    short = sig(flip(b), "S2")
    rs = only(short, 32, -1)
    assert rs.entry_price == -102.5
    assert rs.cancel_side == 1
    # near miss: gap smaller than 0.3 A
    g = FB().warm(30)
    g.add(100, 101, 99, 100)
    g.add(100, 104.5, 100, 104)
    g.add(104, 106, 101.5, 105)
    g.add(105, 106, 104, 105)
    assert len(sig(g.frame(), "S2")) == 0
    # near miss: middle body below 1 A
    g = FB().warm(30)
    g.add(100, 101, 99, 100)
    g.add(100, 104.5, 100, 101.8)
    g.add(104, 106, 102.5, 105)
    assert len(sig(g.frame(), "S2")) == 0


def _s3_base(break_close=113.0, lows_after=None):
    f = FB().warm(40)
    f.add(100, 110, 99, 100)                         # 40 swing high 110
    for _ in range(5):                               # 41..45 quiet, lows rising so that no swing high/low issue
        f.add(100, 101, 99, 100)
    f.add(101, 102, 99, 100)                         # 46 down close: the block
    f.add(100, 103, 100, 103)                        # 47
    f.add(103, 106, 102, 106)                        # 48
    f.add(106, 109, 105, 109)                        # 49
    f.add(109, break_close + 1, 108.5, break_close)  # 50 first close above 110
    f.add(break_close, break_close + 1, break_close - 1, break_close)
    return f.frame()


def test_s3_order_block():
    b = _s3_base()
    A = A_of(b)
    d = sig(b, "S3")
    d = d[d.i_sig == 50]
    r = only(d, 50)
    assert r.entry_type == "limit" and r.entry_price == 102 and r.expire_bars == 48
    assert r.cancel_level == 99 and r.cancel_side == -1
    assert r.stop_price == pytest.approx(99 - 0.25 * A[50])
    assert 113 - b.low.to_numpy()[46:51].min() >= 2 * A[50]
    assert_mirror_pair(b, "S3")
    # near miss: close not above the swing high
    assert len(sig(_s3_base(109.9), "S3").query("i_sig >= 41")) == 0
    # near miss: rise from the lowest low of the last 5 bars below 2 A
    f = FB().warm(40)
    f.add(100, 110, 99, 100)
    for _ in range(5):
        f.add(107, 108, 106, 107)
    f.add(108, 108.5, 106.5, 107)                    # 46 down close
    f.add(107, 109, 106.5, 108.5)
    f.add(108.5, 109.4, 108, 109)
    f.add(109, 109.5, 108.5, 109.2)
    f.add(109.2, 110.8, 108.8, 110.5)                # 50 closes above 110 but rise from min low (106.5) is 4.0 < 2A?
    b2 = f.frame()
    A2 = A_of(b2)
    assert 110.5 - b2.low.to_numpy()[46:51].min() < 2 * A2[50]
    assert len(sig(b2, "S3").query("i_sig == 50")) == 0


def _sweep_prefix():
    """Bars 0..54: warm-up, a swing low of 95 at bar 40, then strictly rising lows (the swing low stays the latest)."""
    f = FB().warm(36)
    for k in range(36, 40):
        f.add(99 - (k - 36) * 0.5, 100, 98.5 - (k - 36) * 0.8, 99 - (k - 36) * 0.5 - 0.2)
    f.add(97.5, 98.5, 95, 97.8)
    for k in range(41, 55):
        base = 96.5 + 0.3 * (k - 41)
        f.add(base + 0.5, base + 2.0, base, base + 1.6)
    return f


def _swing_low_base(sweep_close=96.0, sweep_at=55, extra=None):
    f = _sweep_prefix()
    while len(f.rows) > sweep_at:
        f.rows.pop()
        f.times.pop()
    f.add(98.5, 99, 94, sweep_close)                 # sweep bar
    f.add(sweep_close, sweep_close + 1, sweep_close - 0.5, sweep_close + 0.5)
    return f.frame()


def test_s4_liquidity_sweep_swing():
    b = _swing_low_base()
    A = A_of(b)
    d = sig(b, "S4")
    d = d[(d.i_sig >= 41) & (d.side == 1)]
    assert len(d) == 1
    r = only(d, 55)
    assert r.entry_type == "market" and r.stop_price == pytest.approx(94 - 0.25 * A[55])
    assert_mirror_pair(b, "S4")
    # near miss: closes at/below the swing low
    assert len(sig(_swing_low_base(94.8), "S4").query("i_sig >= 41 and side == 1")) == 0
    # near miss: swing low only 8 bars old (sweep at bar 48)
    assert len(sig(_swing_low_base(sweep_at=48), "S4").query("i_sig >= 41 and side == 1")) == 0
    # near miss: the level was already traded below by an earlier bar (broken)
    rows = _swing_low_base().copy()
    rows.loc[50, "low"] = 94.9                       # bar 50 wicks under 95 (the earlier wick consumes the level)
    assert len(sig(rows, "S4").query("i_sig == 55 and side == 1")) == 0
    # the same bar 50 is itself a sweep only if it closes back above: it does (close above 95)
    assert len(sig(rows, "S4").query("i_sig == 50 and side == 1")) == 1


def test_s5_previous_day_and_week():
    f = FB().warm(24)                                # day 0: 24 bars
    # day 0 low pushed to 95 at hour 20
    b0 = f.frame()
    rows = b0.copy()
    rows.loc[20, "low"] = 95.0
    f2 = FB()
    for r in rows.itertuples():
        f2.add(r.open, r.high, r.low, r.close, r.tick_volume)
    for k in range(24, 34):                          # day 1 hours 0..9, lows above 95
        f2.add(100, 101, 99, 100.2)
    f2.add(99, 99.5, 94.5, 95.5)                     # hour 10: sweep, closes back above 95
    f2.add(95.5, 97, 95.4, 96.5)
    b = f2.frame()
    A = A_of(b)
    d = sig(b, "S5")
    assert len(d) == 1
    r = only(d, 34)
    assert r.stop_price == pytest.approx(94.5 - 0.25 * A[34]) and r.entry_type == "market"
    assert_mirror_pair(b, "S5")
    # near miss: close not back above
    f3 = FB()
    for r_ in rows.itertuples():
        f3.add(r_.open, r_.high, r_.low, r_.close, r_.tick_volume)
    for k in range(24, 34):
        f3.add(100, 101, 99, 100.2)
    f3.add(99, 99.5, 94.5, 94.9)
    assert len(sig(f3.frame(), "S5")) == 0
    # near miss: an earlier bar of the day already traded below the previous day's low
    f4 = FB()
    for r_ in rows.itertuples():
        f4.add(r_.open, r_.high, r_.low, r_.close, r_.tick_volume)
    for k in range(24, 34):
        f4.add(100, 101, 99 if k != 30 else 94.8, 100.2)
    f4.add(99, 99.5, 94.5, 95.5)
    b4 = f4.frame()
    assert len(sig(b4, "S5").query("i_sig == 34")) == 0


def _d1_bars(rows):
    """rows: list of (o,h,l,c); weekdays only starting on a Monday."""
    t, cur = [], T0
    while len(t) < len(rows):
        if ((cur // 86400) + 3) % 7 < 5:
            t.append(cur)
        cur += 86400
    a = np.array(rows, float)
    return pd.DataFrame({"time": np.array(t, np.int64), "open": a[:, 0], "high": a[:, 1], "low": a[:, 2],
                         "close": a[:, 3], "tick_volume": 100})


def test_s5_d1_uses_previous_week():
    rows = []
    for k in range(25):                              # 5 weeks Monday..Friday, calm
        rows.append((100, 101, 99, 100 + 0.05 * np.sin(k)))
    rows[22] = (100, 101, 95, 100)                   # Wednesday of week 5: low 95 (prev week for week 6)
    # week 5 is days 20..24; week 6 = days 25..
    rows[23] = (100, 101, 99.0, 100)
    rows[24] = (100, 101, 96.0, 100)                 # Friday: previous DAY low 96 for Monday... not used on D1
    rows += [(100, 101, 99, 100), (100, 101, 99, 100)]    # week 6 Mon, Tue (lows 99)
    rows.append((99.5, 99.8, 94.5, 95.5))            # week 6 Wed: low below 95 (prev week low), close 95.5 above
    rows.append((95.5, 97, 95.4, 96.5))
    b = _d1_bars(rows)
    A = A_of(b)
    d = sig(b, "S5", "D1")
    d = d[d.i_sig >= 25]
    assert len(d) == 1
    r = only(d, 27)
    assert r.stop_price == pytest.approx(94.5 - 0.25 * A[27])
    # judged against the previous server day (D1 bars are one per day) bar 27 would NOT be a sweep: Tuesday's low is 99
    assert b.low.to_numpy()[26] == 99 and not (b.close.to_numpy()[27] > b.low.to_numpy()[26])


def test_s6_sweep_then_fvg():
    # explicit construction: sweep bar 55 itself is i-2, bar 56 the big up body, bar 57 the gap bar
    f = _sweep_prefix()
    f.add(97.0, 97.5, 94, 96.0)                      # 55 sweep, high 97.5
    f.add(96.0, 100, 95.8, 99.5)                     # 56 body 3.5
    f.add(99.5, 101, 98.5, 100.5)                    # 57 low 98.5 > 97.5 + 0.3 A
    f.add(100.5, 101, 100, 100.6)
    b = f.frame()
    A = A_of(b)
    d = sig(b, "S6")
    assert len(d) == 1
    r = only(d, 57)
    assert r.entry_type == "limit" and r.entry_price == 98.5 and r.expire_bars == 24
    assert r.cancel_level == 97.5 and r.cancel_side == -1
    assert r.stop_price == pytest.approx(94 - 0.25 * A[57])
    assert 98.5 >= 97.5 + 0.3 * A[57] and 3.5 >= 0.75 * A[57]
    assert_mirror_pair(b, "S6")
    # near miss: gap too small
    g = _sweep_prefix()
    g.add(97.0, 97.5, 94, 96.0)
    g.add(96.0, 100, 95.8, 99.5)
    g.add(99.5, 101, 97.9, 100.5)
    assert len(sig(g.frame(), "S6")) == 0
    # a gap 9 bars after the sweep is outside the window, 8 bars after is inside
    def late(gap_i):
        g = _sweep_prefix()
        g.add(97.0, 97.5, 94, 96.0)                  # 55
        p = 96.2
        while len(g.rows) < gap_i - 2:
            g.add(p, p + 0.4, p - 0.3, p + 0.05)
        g.add(p, p + 0.6, p - 0.3, p + 0.1)          # i-2
        g.add(p + 0.1, p + 4.6, p, p + 4.3)          # i-1 up body 4.2
        g.add(p + 4.3, p + 5, p + 3.0, p + 4.6)      # i   low p+3.0 > h[i-2] + 0.3A
        return g.frame()
    d8 = sig(late(63), "S6")
    d9 = sig(late(64), "S6")
    assert len(d8.query("i_sig == 63")) == 1 and len(d9.query("i_sig == 64")) == 0


def _s1_frame(retest_low=99.3, retest_close=100.4, extra=0, prior_above=0, void=False):
    f = FB().warm(80)
    for k in range(10):                              # 80..89 closes below the EMA50 (about 99.1)
        f.add(97, 97.8, 96.2, 100.5 if k < prior_above else 97.0)
    f.add(97.0, 102.0, 96.8, 101.0)                  # 90: break, close 101 > EMA + 0.25 A
    f.add(101, 102.5, 100.8, 102.0)                  # 91
    for _ in range(extra):
        f.add(102, 103, 101.5, 102.5)
    if void:
        f.add(102, 102.2, 96.0, 97.0)                # a close more than 0.25 A below the EMA before any retest
    f.add(101.5, 102, retest_low, retest_close)      # retest bar
    f.add(101, 102, 100.5, 101.5)
    return f.frame()


def test_s1_ema_break_and_retest():
    b = _s1_frame()
    A = A_of(b)
    ema = pd.Series(b.close).ewm(span=50, adjust=False, min_periods=50).mean().to_numpy()
    d = sig(b, "S1").query("side == 1")
    assert len(d) == 1
    r = only(d, 92)
    lows = b.low.to_numpy()
    assert r.entry_type == "market" and np.isnan(r.entry_price)
    assert r.stop_price == pytest.approx(lows[90:93].min() - 0.25 * A[92])   # lowest low since the break (bar 90 on)
    assert b.close[90] >= ema[90] + 0.25 * A[90] and (b.close.to_numpy()[80:90] < ema[80:90]).sum() == 10
    assert lows[92] <= ema[92] + 0.1 * A[92] and b.close[92] > ema[92]
    assert_mirror_pair(b, "S1")
    # near misses
    assert len(sig(_s1_frame(retest_low=99.8), "S1").query("side == 1")) == 0          # does not dip to the EMA
    assert len(sig(_s1_frame(retest_close=99.0), "S1").query("side == 1")) == 0        # dips but closes below it
    assert len(sig(_s1_frame(void=True), "S1").query("side == 1")) == 0                # close > 0.25 A below in between
    assert len(sig(_s1_frame(prior_above=3), "S1").query("side == 1")) == 0            # only 7 of the previous 10 below
    assert len(sig(_s1_frame(extra=10), "S1").query("side == 1 and i_sig == 102")) == 1   # 12th bar after the break
    assert len(sig(_s1_frame(extra=11), "S1").query("side == 1")) == 0                 # 13th bar: too late


def _vwap_sd(b, lo, hi):
    tp = ((b.high + b.low + b.close) / 3).to_numpy()[lo:hi]
    v = b.tick_volume.to_numpy()[lo:hi].astype(float)
    m = (tp * v).sum() / v.sum()
    return m, np.sqrt((v * (tp - m) ** 2).sum() / v.sum())


_S7_DAY = [(100, 100.6, 99.6, 100.2, 120), (100.2, 100.9, 99.9, 100.5, 80), (100.5, 101, 99.8, 100.1, 150),
           (100.1, 100.7, 99.5, 99.9, 90), (99.9, 100.4, 99.4, 100.0, 110)]


def test_s7_vwap_reversion():
    f = FB().warm(24)
    for r in _S7_DAY:
        f.add(*r)
    f.add(100.0, 100.2, 95.5, 96.0, 200)             # 6th bar of day 1 (index 29)
    b = f.frame()
    A = A_of(b)
    m, sd = _vwap_sd(b, 24, 30)
    assert 96.0 < m - 2 * sd and m - 96.0 >= 0.5 * A[29]
    d = sig(b, "S7").query("i_sig >= 24 and side == 1")
    assert len(d) == 1
    r = only(d, 29)
    assert r.stop_price == pytest.approx(95.5 - 1.0 * A[29]) and r.natural_target == pytest.approx(m)
    assert_mirror_pair(b, "S7")
    # near miss: below the VWAP by more than 0.5 A but not below the 2 sd band
    g = FB().warm(24)
    for r_ in _S7_DAY:
        g.add(*r_)
    g.add(100.0, 100.2, 95.5, 98.0, 200)
    bg = g.frame()
    m, sd = _vwap_sd(bg, 24, 30)
    assert m - 98.0 >= 0.5 * A_of(bg)[29] and 98.0 >= m - 2 * sd
    assert len(sig(bg, "S7").query("i_sig >= 24 and side == 1")) == 0
    # near miss: below the band but closer than 0.5 A to the VWAP (tight day)
    h = FB().warm(24)
    for k in range(5):
        h.add(100, 100.05, 99.95, 100.0, 100)
    h.add(100.0, 100.05, 99.2, 99.5, 100)
    bh = h.frame()
    m, sd = _vwap_sd(bh, 24, 30)
    assert 99.5 < m - 2 * sd and m - 99.5 < 0.5 * A_of(bh)[29]
    assert len(sig(bh, "S7").query("i_sig >= 24 and side == 1")) == 0
    # near miss: only the 5th bar of the day
    k = FB().warm(24)
    for r_ in _S7_DAY[:4]:
        k.add(*r_)
    k.add(100.0, 100.2, 95.5, 96.0, 200)
    assert len(sig(k.frame(), "S7").query("i_sig >= 24 and side == 1")) == 0


def _s8_frame(dip_bar=6, early_below=False):
    f = FB().warm(24)
    for k in range(6):
        p = 100 + 0.5 * k
        if early_below and k == 3:
            f.add(p, p + 0.7, p - 0.8, p - 0.6, 100 + 10 * k)
        else:
            f.add(p, p + 0.7, p - 0.2, p + 0.5, 100 + 10 * k)
    if dip_bar == 6:
        f.add(103.0, 103.6, 101.2, 103.3, 100)       # idx 6 of the day: touches the VWAP, closes above
    else:
        f.add(103.0, 103.6, 103.0, 103.3, 100)
    f.add(103.3, 104.0, 103.0, 103.8, 100)
    f.add(103.8, 104.2, 101.0, 103.9, 100)           # a second touch: not "first"
    f.add(103.9, 104.5, 103.7, 104.2, 100)
    return f.frame()


def test_s8_vwap_trend_pullback():
    b = _s8_frame()
    A = A_of(b)
    d = sig(b, "S8").query("i_sig >= 24 and side == 1")
    assert len(d) == 1
    r = only(d, 30)
    assert r.stop_price == pytest.approx(101.2 - 0.5 * A[30])
    tp = ((b.high + b.low + b.close) / 3).to_numpy()
    v = b.tick_volume.to_numpy().astype(float)
    vw = np.cumsum((tp * v)[24:31]) / np.cumsum(v[24:31])
    assert (b.close.to_numpy()[24:30] > vw[:6]).all() and b.low[30] <= vw[6] < b.close[30]
    assert_mirror_pair(b, "S8")
    assert len(sig(_s8_frame(early_below=True), "S8").query("i_sig >= 24 and side == 1")) == 0
    assert len(sig(_s8_frame(dip_bar=7), "S8").query("i_sig >= 24 and side == 1 and i_sig < 32")) == 0
    # a touch on the 6th bar of the day (only 5 closes so far) is too early
    f = FB().warm(24)
    for k in range(5):
        p = 100 + 0.5 * k
        f.add(p, p + 0.7, p - 0.2, p + 0.5, 100 + 10 * k)
    f.add(102.5, 103.0, 100.5, 102.8, 100)
    f.add(102.8, 103.5, 102.7, 103.2, 100)
    assert len(sig(f.frame(), "S8").query("i_sig >= 24 and side == 1 and i_sig < 30")) == 0


def _s9_frame(vol=300, c_last=88.5, lo=84.0, hi=89.5, decline=1.0):
    f = FB().warm(30)
    p = 100.0
    for k in range(12):
        f.add(p, p + 0.2, p - decline - 0.2, p - decline, 100)
        p -= decline
    f.add(p, hi, lo, c_last, vol)                    # index 42
    f.add(c_last, c_last + 1, c_last - 1, c_last + 0.2, 100)
    return f.frame()


def test_s9_exhaustion():
    b = _s9_frame()
    A = A_of(b)
    d = sig(b, "S9").query("side == 1")
    assert len(d) == 1
    r = only(d, 42)
    assert r.stop_price == pytest.approx(84.0 - 0.25 * A[42]) and r.entry_type == "market"
    assert b.high[42] - b.low[42] >= 2 * A[42] and b.close[41 - 10] - b.close[41] >= 3 * A[42]
    assert b.low[42] == b.low.to_numpy()[23:43].min()
    assert_mirror_pair(b, "S9")
    for kw in (dict(vol=190), dict(c_last=86.0), dict(lo=85.9, hi=89.0), dict(decline=0.15)):
        assert len(sig(_s9_frame(**kw), "S9").query("side == 1")) == 0, kw


def _s10_frame(gap_h=7, o2=97.5, gap2_h=1, n_after=3):
    f = FB().warm(30)
    t = f.times[-1]
    f.add(99.0, 99.5, 97.0, 98.0, 100, t=t + gap_h * 3600)          # index 30: first bar after the break
    f.add(o2, 98.5, 96.8, 98.0, 100, t=f.times[-1] + gap2_h * 3600)  # 31: second bar
    for _ in range(n_after - 1):
        f.add(98, 99, 97, 98)
    return f.frame()


def test_s10_session_gap_fill():
    b = _s10_frame()
    A = A_of(b)
    d = sig(b, "S10").query("side == 1")
    assert len(d) == 1
    r = only(d, 30)
    assert r.entry_type == "market" and np.isnan(r.entry_price) and r.uses_entry_open
    assert r.stop_price == pytest.approx(97.5 - 1.5 * A[30]) and r.natural_target == b.close[29]
    assert 97.5 <= b.close[29] - 1.0 * A[30]
    assert_mirror_pair(b, "S10")
    assert len(sig(_s10_frame(gap_h=6), "S10").query("side == 1")) == 0     # exactly 6 hours is not "more than"
    assert len(sig(_s10_frame(o2=98.5), "S10").query("side == 1")) == 0     # gap smaller than 1 A
    assert len(sig(_s10_frame(gap2_h=8), "S10").query("side == 1")) == 0    # the second bar is after another break
    # the signal needs the open of bar i_sig+1: absent on a series that ends at the first bar after the break
    assert len(sig(b.iloc[:31].reset_index(drop=True), "S10")) == 0


def _wave(closes):
    """Bars whose closes follow ``closes`` (open = previous close); distinct wicks so that swings are unique."""
    f = FB()
    for k, c in enumerate(closes):
        o = closes[k - 1] if k else c
        up = c >= o
        f.add(o, max(o, c) + (0.3 if up else 0.35), min(o, c) - (0.35 if up else 0.3), c, 100)
    return f


def _tri(n, period=20, lo=94.0, hi=106.0, drift=0.0):
    half = period // 2
    out = []
    for k in range(n):
        ph = k % period
        x = ph / half if ph <= half else (period - ph) / half
        out.append(lo + drift * (k // period) + (hi - lo) * x)
    return np.array(out)


def test_s11_support_bounce():
    b = _wave(_tri(300)).frame()
    A = A_of(b)
    d = sig(b, "S11").query("side == 1")
    # troughs (swing lows at bars 1 mod 20, all 93.65) form a level; the warm-up of 250 bars blocks bars < 250
    assert d.i_sig.tolist() == [261, 281]
    for i in (261, 281):
        r = only(d, i)
        assert r.stop_price == pytest.approx(min(93.65 - 0.75 * A[i], b.low[i] - 0.25 * A[i]))
        assert r.stop_price == pytest.approx(93.65 - 0.75 * A[i])
        assert b.close[i] >= 0.5 * (b.high[i] + b.low[i]) and b.close[i] > 93.65
    assert_mirror_pair(b, "S11")
    # near miss: only two swing points in the window (period 100) -> no level
    assert len(sig(_wave(_tri(330, period=100)).frame(), "S11").query("side == 1")) == 0
    # near miss: troughs rise by 0.6 per cycle -> never three within 0.25 A of their mean
    assert len(sig(_wave(_tri(300, drift=0.6)).frame(), "S11").query("side == 1")) == 0
    # near miss: the last trough is far above the level (low not within 0.1 A of it)
    cl = _tri(300)
    cl[280:283] += 3.0
    assert len(sig(_wave(cl).frame(), "S11").query("side == 1 and i_sig in [280, 281, 282]")) == 0


def _s12_frame(brk=108.0, retest_at=272):
    base = list(_tri(262))                                          # ends at the trough bar 261
    cl = base + [94.0 + 1.2 * (k - 260) for k in range(262, 271)] + [brk]   # break at bar 271
    while len(cl) < retest_at:
        cl.append(brk - 0.1 * (len(cl) - 271))
    cl += [brk - 0.8, brk - 0.3]
    b = _wave(cl).frame()
    b.loc[retest_at, "low"] = 106.3                                  # the retest bar dips to the level
    return b


def test_s12_resistance_break_and_retest():
    b = _s12_frame()
    A = A_of(b)
    d = sig(b, "S12").query("side == 1 and i_sig >= 262")
    assert d.i_sig.tolist() == [272]
    r = only(d, 272)
    lev = 106.35                                                    # swing highs of the peaks, all 106.35
    assert r.stop_price == pytest.approx(106.3 - 0.25 * A[272])
    assert b.close[271] > lev + 0.5 * A[271] and (b.close.to_numpy()[261:271] < lev).all()
    assert b.low[272] <= lev + 0.1 * A[272] and b.close[272] > lev
    assert_mirror_pair(b, "S12")
    assert len(sig(_s12_frame(brk=107.0), "S12").query("side == 1 and i_sig >= 262")) == 0   # break below 0.5 A
    assert sig(_s12_frame(retest_at=283), "S12").query("side == 1 and i_sig >= 262").i_sig.tolist() == [283]
    assert len(sig(_s12_frame(retest_at=284), "S12").query("side == 1 and i_sig >= 262")) == 0


def _s13_frame(kind="ok", n=700, slope=0.2, dip_back=False):
    f = FB()
    p = 100.0
    for _ in range(n):
        c = p + slope
        f.add(p + 0.05, c + 0.3, p - 0.3, c, 100)
        p = c
    if dip_back:                                                    # a low under EMA20 within the previous 5 bars
        o, h, l, c, v = f.rows[-3]
        f.rows[-3] = (o, h, l - 8.0, c, v)
    e0 = pd.Series(pd.DataFrame(f.rows)[3]).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()[-1]
    c = e0 + 1.0
    e1 = e0 + (c - e0) * 2 / 21
    if kind == "ok":
        f.add(e0 + 0.5, e0 + 0.9, e1 - 0.2, c, 100)
    elif kind == "down":                                            # closes above the EMA but below its own open
        f.add(e0 + 1.5, e0 + 1.6, e1 - 0.2, c, 100)
    elif kind == "notouch":
        f.add(e0 + 0.5, e0 + 0.9, e1 + 0.3, c, 100)
    f.add(c, c + 0.5, c - 0.3, c + 0.2, 100)
    return f.frame()


def test_s13_trend_pullback():
    b = _s13_frame()
    A = A_of(b)
    d = sig(b, "S13")
    assert d.i_sig.tolist() == [700] and d.side.tolist() == [1] and d.trend_ok.all()
    assert d.iloc[0].stop_price == pytest.approx(b.low[700] - 0.5 * A[700])
    ema20 = b.close.ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
    assert (b.low.to_numpy()[695:700] > ema20[695:700]).all() and b.low[700] <= ema20[700] < b.close[700]
    assert_mirror_pair(b, "S13")
    assert len(sig(_s13_frame("down"), "S13")) == 0
    assert len(sig(_s13_frame("notouch"), "S13")) == 0
    assert len(sig(_s13_frame(dip_back=True), "S13").query("i_sig == 700")) == 0
    # in a downtrend the long setup does not fire and the mirror image does
    assert sig(flip(b), "S13").side.tolist() == [-1]


# ------------------------------------------------------------------------------------------
# filters and columns
# ------------------------------------------------------------------------------------------
def test_trend_ok_matches_engine_features():
    b = rw_bars(4000, 31, fat=True)
    ft = F.compute_features(b, ["htf24_close_vs_ema20_A", "htf24_ema20_slope_A"], step=3600, dtype=np.float64)
    vs, sl = ft.iloc[:, 0].to_numpy(), ft.iloc[:, 1].to_numpy()
    for s in ("S2", "S4", "S7", "S11"):
        d = sig(b, s)
        i = d.i_sig.to_numpy()
        exp = np.where(d.side.to_numpy() == 1, (vs[i] > 0) & (sl[i] > 0), (vs[i] < 0) & (sl[i] < 0))
        assert (d.trend_ok.to_numpy() == exp).all()
        assert 0.0 < d.trend_ok.mean() < 1.0
    # the A column is the engine's ATR(20)
    d = sig(b, "S2")
    assert np.array_equal(d.A.to_numpy(), A_of(b)[d.i_sig.to_numpy()])


def test_session_ok_uses_next_bar_open_hour():
    b = rw_bars(4000, 32, fat=True)
    d = sig(b, "S7")
    t = b.time.to_numpy()
    nxt_hour = (t[np.minimum(d.i_sig.to_numpy() + 1, len(t) - 1)] // 3600) % 24
    assert (d.session_ok.to_numpy() == ((nxt_hour >= 9) & (nxt_hour <= 18))).all()
    assert 0.0 < d.session_ok.mean() < 1.0
    # only meaningful on H1: other timeframes are always True
    d4 = S.build(rw_bars(3000, 33, step=14400, fat=True), "H4", "S2")
    assert len(d4) > 0 and d4.session_ok.all()


def test_speed_125k_bars():
    import time
    b = rw_bars(125000, 41, fat=True)
    S.build(b.iloc[:3000].reset_index(drop=True), "H1", "S11")      # compile / cache load
    t0 = time.time()
    n = {s: len(S.build(b, "H1", s)) for s in S.SETUPS}
    dt = time.time() - t0
    print("125k bars, 13 setups: %.2f s" % dt, n)
    assert dt < 30.0


def test_real_instrument_prefix_invariance():
    """Optional: prefix invariance on one real discovery instrument (skipped when the data is not present)."""
    from research.p3_search import harness as H
    try:
        u = H.load_unit("EURUSD", "H1")
    except Exception as e:      # noqa: BLE001
        pytest.skip("real data not available: %s" % e)
    u = u.iloc[-60000:].reset_index(drop=True)
    for tf_setup in S.SETUPS:
        full = S.build(u, "H1", tf_setup)
        n = 41000
        pre = S.build(u.iloc[:n].reset_index(drop=True), "H1", tf_setup)
        K = K_PREFIX[tf_setup]
        cols = [c for c in S.COLUMNS if c != "session_ok"]
        _same(full[full.i_sig < n - K].reset_index(drop=True), pre[pre.i_sig < n - K].reset_index(drop=True), cols)
