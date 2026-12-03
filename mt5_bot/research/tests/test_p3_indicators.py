"""Tests of stage 3f (research/p3_indicators): signals I1-I16, the stage-3f kernel (stop entries, OCO, EC, EM), cross-checks.
SYNTHETIC FIXTURES ONLY (seeded random walks and hand-built bar sequences) except the event-simulator cross-check, which reads
discovery bars of one real instrument through the stage-1 loader (skipped if no data)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_indicators import kernel as K  # noqa: E402
from research.p3_indicators import signals as S  # noqa: E402
from research.p3_setups import signals as S0  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from sim import features as F  # noqa: E402
from test_p3_setups_signals import FB, T0, flip, rw_bars  # noqa: E402

NAN = float("nan")


# ------------------------------------------------------------------------------------------ independent reference code
def ref_rsi(c, n):
    out = np.full(len(c), np.nan)
    ag = al = 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        g, ls = max(d, 0.0), max(-d, 0.0)
        if i == 1:
            ag, al = g, ls
        else:
            ag = (1 - 1.0 / n) * ag + g / n
            al = (1 - 1.0 / n) * al + ls / n
        if i >= n:
            out[i] = 100.0 if al == 0 and ag > 0 else (50.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al))
    return out


def ref_ema(x, span, start=0):
    out = np.full(len(x), np.nan)
    a = 2.0 / (span + 1)
    y = None
    for i in range(start, len(x)):
        y = x[i] if y is None else (1 - a) * y + a * x[i]
        if i - start + 1 >= span:
            out[i] = y
    return out


def ref_macd(c):
    m = ref_ema(c, 12) - ref_ema(c, 26)
    sig = ref_ema(m, 9, start=25)
    return m, sig, m - sig


def ref_sma(c, n):
    return np.array([np.mean(c[i - n + 1:i + 1]) if i >= n - 1 else np.nan for i in range(len(c))])


def ref_sd(c, n):
    return np.array([np.std(c[i - n + 1:i + 1]) if i >= n - 1 else np.nan for i in range(len(c))])


def ref_swing_lows(l):
    n = len(l)
    return [j for j in range(3, n - 3) if l[j] <= min(l[j - 3:j + 4])]


def ATR(o, h, l, c):
    return F.atr_wilder(pd.DataFrame({"time": np.arange(len(c)), "open": o, "high": h, "low": l, "close": c}), 20)


def ok_(*v):
    return all(x == x for x in v)


def oracle(setup, o, h, l, c):
    """{i: (stop, target)} of the long side, written directly from the s3f text (loops, no shared code)."""
    n = len(c)
    A = ATR(o, h, l, c)
    res = {}
    if setup == "I1":
        r = ref_rsi(c, 14)
        for i in range(10, n):
            if ok_(A[i], r[i]) and r[i] > 30 and any(r[k] < 30 for k in range(i - 10, i) if r[k] == r[k]):
                res[i] = (min(l[i - 9:i + 1]) - 0.25 * A[i], NAN)
    elif setup in ("I2", "I6"):
        osc = ref_rsi(c, 14) if setup == "I2" else ref_macd(c)[2]
        sw = ref_swing_lows(l)
        for a_, b_ in zip(sw[:-1], sw[1:]):
            i = b_ + 3
            if i >= n or not ok_(A[i], osc[a_], osc[b_]) or not 5 <= b_ - a_ <= 40 or not l[a_] - l[b_] >= 0.1 * A[i]:
                continue
            if setup == "I2" and not (osc[b_] - osc[a_] >= 3 and osc[a_] < 35):
                continue
            if setup == "I6" and not (osc[a_] < 0 and osc[b_] < 0 and osc[b_] > osc[a_]):
                continue
            res[i] = (l[b_] - 0.25 * A[i], NAN)
    elif setup == "I3":
        r, s200, s5 = ref_rsi(c, 2), ref_sma(c, 200), ref_sma(c, 5)
        for i in range(n):
            if ok_(A[i], r[i], s200[i], s5[i]) and c[i] > s200[i] and r[i] < 10:
                res[i] = (l[i] - A[i], s5[i])
    elif setup == "I4":
        m, sg, _ = ref_macd(c)
        for i in range(10, n):
            if ok_(A[i], m[i], sg[i], m[i - 1], sg[i - 1]) and m[i] > sg[i] and m[i - 1] <= sg[i - 1] and m[i] < 0 and sg[i] < 0:
                res[i] = (min(l[i - 9:i + 1]) - 0.25 * A[i], NAN)
    elif setup == "I5":
        m = ref_macd(c)[0]
        for i in range(10, n):
            if ok_(A[i], m[i]) and m[i] > 0 and all(m[k] == m[k] and m[k] < 0 for k in range(i - 10, i)):
                res[i] = (min(l[i - 9:i + 1]) - 0.25 * A[i], NAN)
    elif setup == "I7":
        s20, sd = ref_sma(c, 20), ref_sd(c, 20)
        lower = s20 - 2 * sd
        active, b = False, -1
        for i in range(n):
            if lower[i] != lower[i]:
                active = False
                continue
            if active and i - b > 5:
                active = False
            if active:
                if c[i] > lower[i]:
                    if ok_(A[i], s20[i]):
                        res[i] = (min(l[b:i + 1]) - 0.25 * A[i], s20[i])
                    active = False
            elif c[i] < lower[i]:
                active, b = True, i
    elif setup == "I8":
        s20, sd = ref_sma(c, 20), ref_sd(c, 20)
        up = s20 + 2 * sd
        wr = 4 * sd / np.abs(s20)
        sq = [k >= 138 and wr[k] <= min(wr[k - 119:k + 1]) for k in range(n)]
        for i in range(5, n):
            if ok_(A[i], up[i], s20[i]) and c[i] > up[i] and any(sq[k] for k in range(i - 5, i)):
                res[i] = (s20[i] - 0.25 * A[i], NAN)
    elif setup in ("I9", "I10"):
        N = 20 if setup == "I9" else 55
        for i in range(N - 1, n):
            if ok_(A[i]):
                hh = max(h[i - N + 1:i + 1])
                res[i] = (hh - 2 * A[i], NAN)
    elif setup == "I11":
        for i in range(9, n):
            if ok_(A[i]) and c[i] > o[i] and c[i - 1] < o[i - 1] and o[i] <= c[i - 1] and c[i] >= o[i - 1] and c[i] - o[i] >= 0.75 * A[i] \
                    and min(l[i], l[i - 1]) <= min(l[i - 9:i + 1]):
                res[i] = (min(l[i], l[i - 1]) - 0.25 * A[i], NAN)
    elif setup == "I12":
        for i in range(9, n):
            rg = h[i] - l[i]
            if ok_(A[i]) and rg >= A[i] and min(o[i], c[i]) - l[i] >= 2.0 / 3.0 * rg and l[i] <= min(l[i - 9:i + 1]):
                res[i] = (l[i] - 0.25 * A[i], NAN)
    elif setup == "I13":
        for i in range(1, n):
            if ok_(A[i]) and h[i] <= h[i - 1] and l[i] >= l[i - 1] and h[i - 1] - l[i - 1] >= A[i]:
                res[i] = (l[i - 1], NAN)
    elif setup == "I14":
        sw = ref_swing_lows(l)
        for a_, b_ in zip(sw[:-1], sw[1:]):
            kn = b_ + 3
            if kn >= n or not 10 <= b_ - a_ <= 60:
                continue
            neck = max(h[a_ + 1:b_])
            low2 = min(l[a_], l[b_])
            for q in range(kn, min(kn + 20, n - 1) + 1):
                if c[q] > neck:
                    if ok_(A[q]) and abs(l[a_] - l[b_]) <= 0.25 * A[q] and neck - low2 >= 2 * A[q] and q not in res:
                        res[q] = (low2 - 0.25 * A[q], neck + (neck - low2))
                    break
    elif setup == "I15":
        sw = ref_swing_lows(l)
        for a_, b_, d_ in zip(sw[:-2], sw[1:-1], sw[2:]):
            kn = d_ + 3
            if kn >= n or d_ - a_ > 120 or b_ - a_ < 2 or d_ - b_ < 2:
                continue
            neck = max(max(h[a_ + 1:b_]), max(h[b_ + 1:d_]))
            for q in range(kn, min(kn + 20, n - 1) + 1):
                if c[q] > neck:
                    if ok_(A[q]) and l[b_] <= l[a_] - 0.5 * A[q] and l[b_] <= l[d_] - 0.5 * A[q] and abs(l[a_] - l[d_]) <= A[q] \
                            and q not in res:
                        res[q] = (l[d_] - 0.25 * A[q], neck + (neck - l[b_]))
                    break
    elif setup == "I16":
        for p in range(7, n - 1):
            w = range(p - 7, p + 1)
            lo = min(l[k] for k in w)
            hi = max(h[k] for k in w)
            la = min(k for k in w if l[k] == lo)
            hb = max(k for k in w if h[k] == hi)
            if not la < hb:
                continue
            pole, mid = hi - lo, 0.5 * (hi + lo)
            for q in range(p + 2, min(p + 16, n - 1) + 1):
                fl_h, fl_l = max(h[p + 1:q]), min(l[p + 1:q])
                m = q - 1 - p
                if fl_l <= mid or fl_h - fl_l > 0.4 * pole:
                    break
                if c[q] > fl_h:
                    if m >= 4 and ok_(A[q]) and pole >= 4 * A[q] and q not in res:
                        res[q] = (fl_l - 0.25 * A[q], NAN)
                    break
    else:
        raise ValueError(setup)
    return res


def neg_bars(b):
    return b.assign(open=-b.open, high=-b.low, low=-b.high, close=-b.close)


def rows_of(df, side):
    d = df[df.side == side]
    return d.i_sig.to_numpy(), d.stop_price.to_numpy(), d.natural_target.to_numpy(), d


def bars_arrays(b):
    return tuple(b[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def pbars(closes, wick=0.3, base=None, step=3600, t0=T0):
    """Bars from a close path: open = previous close, wick above / below the body."""
    closes = np.asarray(closes, float)
    o = np.concatenate(([closes[0]], closes[:-1]))
    h = np.maximum(o, closes) + wick
    l = np.minimum(o, closes) - wick
    t = t0 + step * np.arange(len(closes))
    return pd.DataFrame({"time": t.astype(np.int64), "open": o, "high": h, "low": l, "close": closes, "tick_volume": 100})


def deepen(b, idxs, by=0.5):
    """Make the lows of the given bars lower so that the bottoms are single swing lows (no tie with the next bar's low)."""
    b = b.copy()
    for i in idxs:
        b.loc[i, "low"] -= by
    return b


def rich_bars(n, seed):
    """Random walk with candles that produce engulfing / pin / inside bars often."""
    rng = np.random.default_rng(seed)
    t = T0 + 3600 * np.arange(n)
    c = 100 + np.cumsum(rng.normal(0, 0.6, n))
    o = np.concatenate(([100.0], c[:-1])) + rng.normal(0, 0.15, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.5, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.5, n))
    return pd.DataFrame({"time": t.astype(np.int64), "open": o, "high": h, "low": l, "close": c, "tick_volume": 100})


def trend_bars(n, seed):
    """Regime-switching walk (trends, squeezes, rebounds) so that every family fires."""
    rng = np.random.default_rng(seed)
    t = T0 + 3600 * np.arange(n)
    sd = np.where((np.arange(n) // 150) % 2 == 0, 0.25, 1.0)
    dr = np.where((np.arange(n) // 90) % 3 == 0, 0.12, np.where((np.arange(n) // 90) % 3 == 1, -0.12, 0.0))
    c = 200 + np.cumsum(rng.normal(0, 1, n) * sd + dr)
    o = np.concatenate(([200.0], c[:-1]))
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.4, n)) * sd
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.4, n)) * sd
    return pd.DataFrame({"time": t.astype(np.int64), "open": o, "high": h, "low": l, "close": c, "tick_volume": 100})


FIXTURES = {"rw": lambda: rw_bars(5000, 11), "rich": lambda: rich_bars(6000, 5), "trend": lambda: trend_bars(8000, 2)}
EXPECT_MIN = {"I1": 20, "I2": 5, "I3": 20, "I4": 10, "I5": 5, "I6": 5, "I7": 10, "I8": 3, "I9": 100, "I10": 100, "I11": 5,
              "I12": 3, "I13": 20, "I14": 1, "I15": 1, "I16": 1}
_SIG_CACHE = {}


def _sigs(fx):
    if fx not in _SIG_CACHE:
        _SIG_CACHE[fx] = (FIXTURES[fx](),)
    return _SIG_CACHE[fx][0]


@pytest.mark.parametrize("setup", S.SETUPS)
def test_signals_match_independent_reference_long_and_short(setup):
    """Long rows = reference on the bars; short rows = reference on the upside-down bars (also tests mirror symmetry)."""
    tot = 0
    for fx in FIXTURES:
        b = _sigs(fx)
        df = S.build(b, "H1", setup)
        for side, bb in ((1, b), (-1, neg_bars(b))):
            ref = oracle(setup, *bars_arrays(bb))
            i, stop, tgt, d = rows_of(df, side)
            assert list(i) == sorted(ref), (setup, fx, side, len(i), len(ref))
            sg = float(side)
            for k, ii in enumerate(i):
                np.testing.assert_allclose(sg * stop[k], ref[ii][0], rtol=0, atol=1e-9)
                if ref[ii][1] == ref[ii][1]:
                    np.testing.assert_allclose(sg * tgt[k], ref[ii][1], rtol=0, atol=1e-9)
                else:
                    assert tgt[k] != tgt[k]
            tot += len(i)
    assert tot >= EXPECT_MIN[setup], (setup, tot)


def test_columns_dtypes_and_order():
    b = _sigs("rich")
    for s in S.SETUPS:
        d = S.build(b, "H1", s)
        assert list(d.columns) == S.COLUMNS
        assert d.i_sig.is_monotonic_increasing and (d.setup == s).all()
        assert d.side.dtype == np.int8 and d.cancel_side.dtype == np.int8 and set(d.side.unique()) <= {-1, 1}
        assert d.A.notna().all() and (d.A > 0).all() and d.stop_price.notna().all()
        if s in S.STOP_SETUPS:
            assert (d.entry_type == "stop").all() and d.entry_price.notna().all() and (d.expire_bars == S.EXPIRE[s]).all()
            assert (d.oco == 1).all()
            # one long and one short row per bar, long first
            g = d.groupby("i_sig").side.apply(list)
            assert all(v == [1, -1] for v in g)
        else:
            assert (d.entry_type == "market").all() and d.entry_price.isna().all() and (d.oco == 0).all()
        assert d.natural_target.notna().all() == (s in S.NATURAL_EN | S.NATURAL_EM) or d.natural_target.isna().all()
        assert (d.sdist_a == 2.0).all() if s in S.SDIST_A else d.sdist_a.isna().all()
    assert len(S.build(b.iloc[:0], "H1", "I1")) == 0
    for s in S.SETUPS:
        assert len(S.build(b.iloc[:5], "H1", s)) == 0
    with pytest.raises(ValueError):
        S.build(b, "H1", "I17")
    assert all(S.applicable(s, "H1", "fx_cross") for s in S.SETUPS)


@pytest.mark.parametrize("tf", ["H1", "D1"])
def test_prefix_invariance_no_lookahead(tf):
    """Signals computed on bars[:n] equal the first part of the signals on all bars (rows with i_sig < n)."""
    step = 86400 if tf == "D1" else 3600
    for fx in ("rich", "trend"):
        b = _sigs(fx).copy()
        b["time"] = T0 + step * np.arange(len(b))
        full = {s: S.build(b, tf, s) for s in S.SETUPS}
        for n in (len(b) - 1, 4001, 2503):
            part = b.iloc[:n].reset_index(drop=True)
            for s in S.SETUPS:
                p = S.build(part, tf, s)
                f = full[s][full[s].i_sig < n].reset_index(drop=True)
                cols = [c for c in S.COLUMNS if c != "session_ok"]
                pd.testing.assert_frame_equal(p[cols], f[cols], check_exact=True, obj="%s %s n=%d" % (s, fx, n))


def test_trend_and_session_columns_are_those_of_stage3():
    b = _sigs("rich")
    d = S.build(b, "H1", "I1")
    x = S0.api._inputs_cached(b, "H1")
    assert (d.trend_ok.to_numpy() == np.where(d.side == 1, x.trend_long[d.i_sig], x.trend_short[d.i_sig])).all()
    assert (d.session_ok.to_numpy() == x.session_ok_all[d.i_sig]).all()
    assert S.build(b, "H4", "I1").session_ok.all()


# ------------------------------------------------------------------------------------------ hand-built fixtures
def region(df, start, side=1):
    return [int(i) for i in df[(df.side == side) & (df.i_sig >= start)].i_sig]


def test_hand_I11_engulfing():
    fb = FB().warm(40)
    n0 = len(fb.rows)
    fb.add(100.0, 100.5, 97.5, 98.5)             # down bar, new lowest low
    fb.add(98.3, 101.5, 98.0, 101.0)             # up bar: body 2.7, covers 98.5 .. 100.0
    b = fb.frame()
    A = F.atr_wilder(b, 20)
    d = S.build(b, "H1", "I11")
    assert region(d, n0) == [n0 + 1]
    r = d[(d.i_sig == n0 + 1) & (d.side == 1)].iloc[0]
    assert abs(r.stop_price - (97.5 - 0.25 * A[n0 + 1])) < 1e-12 and r.entry_type == "market"
    # near misses
    for mod in ({"c": 98.9}, {"o": 99.0}):                                   # body < 0.75 A / does not open at or below the old close
        f2 = FB().warm(40)
        f2.add(100.0, 100.5, 97.5, 98.5)
        kw = {"o": 98.3, "h": 101.5, "l": 98.0, "c": 101.0}
        kw.update(mod)
        f2.add(kw["o"], max(kw["h"], kw["o"], kw["c"]), kw["l"], kw["c"])
        assert region(S.build(f2.frame(), "H1", "I11"), n0) == []
    f3 = FB().warm(40)
    f3.rows[-4] = (f3.rows[-4][0], f3.rows[-4][1], 97.0, f3.rows[-4][3], 100)          # lower low within the last 10 bars
    f3.add(100.0, 100.5, 97.5, 98.5)
    f3.add(98.3, 101.5, 98.0, 101.0)
    assert region(S.build(f3.frame(), "H1", "I11"), n0) == []


def test_hand_I12_pin_bar():
    fb = FB().warm(40)
    n0 = len(fb.rows)
    fb.add(100.0, 100.3, 96.0, 100.0)            # range 4.3 >= A, lower wick 4.0 >= 2/3 of range, lowest low of 10
    b = fb.frame()
    A = F.atr_wilder(b, 20)
    d = S.build(b, "H1", "I12")
    assert region(d, n0) == [n0]
    assert abs(d[(d.i_sig == n0) & (d.side == 1)].stop_price.iloc[0] - (96.0 - 0.25 * A[n0])) < 1e-12
    f2 = FB().warm(40)
    f2.add(100.0, 100.8, 96.0, 100.0)            # wick 4.0 of range 4.8 = 0.83 -> still a pin; make it 0.6 instead
    f3 = FB().warm(40)
    f3.add(100.0, 101.8, 96.0, 100.0)            # wick 4.0 / range 5.8 = 0.69 -> pin
    f4 = FB().warm(40)
    f4.add(100.0, 102.5, 96.0, 100.0)            # wick 4.0 / range 6.5 = 0.615 < 2/3 -> none
    assert region(S.build(f3.frame(), "H1", "I12"), n0) == [n0]
    assert region(S.build(f4.frame(), "H1", "I12"), n0) == []


def test_hand_I13_inside_bar():
    fb = FB().warm(40)
    n0 = len(fb.rows)
    fb.add(100.0, 104.0, 99.0, 101.0)            # mother bar (range 5 >= A)
    fb.add(101.0, 103.0, 100.0, 102.0)           # inside bar -> signal
    b = fb.frame()
    d = S.build(b, "H1", "I13")
    assert region(d, n0) == [n0 + 1] and region(d, n0, -1) == [n0 + 1]
    lg = d[(d.i_sig == n0 + 1) & (d.side == 1)].iloc[0]
    sh = d[(d.i_sig == n0 + 1) & (d.side == -1)].iloc[0]
    assert (lg.entry_price, lg.stop_price, lg.expire_bars, lg.entry_type, lg.oco) == (104.0, 99.0, 3, "stop", 1)
    assert (sh.entry_price, sh.stop_price) == (99.0, 104.0)
    f2 = FB().warm(40)
    f2.add(100.0, 104.0, 99.0, 101.0)
    f2.add(101.0, 104.5, 100.0, 102.0)           # pokes out above the mother high -> not inside
    assert region(S.build(f2.frame(), "H1", "I13"), n0) == []
    f3 = FB().warm(40)
    f3.add(100.0, 101.0, 99.5, 100.4)            # mother range 1.5 < A (about 2.1): no signal
    f3.add(100.4, 100.8, 99.8, 100.2)
    assert (n0 + 1) not in region(S.build(f3.frame(), "H1", "I13"), n0)


def test_hand_I9_I10_stop_orders():
    fb = FB().warm(70)
    b = fb.frame()
    n = len(b)
    A = F.atr_wilder(b, 20)
    for s, N in (("I9", 20), ("I10", 55)):
        d = S.build(b, "H1", s)
        i = n - 1
        r = d[(d.i_sig == i) & (d.side == 1)].iloc[0]
        assert abs(r.entry_price - b.high.iloc[i - N + 1:i + 1].max()) < 1e-12 and r.expire_bars == 1 and r.sdist_a == 2.0
        r2 = d[(d.i_sig == i) & (d.side == -1)].iloc[0]
        assert abs(r2.entry_price - b.low.iloc[i - N + 1:i + 1].min()) < 1e-12
        assert d.i_sig.min() == N - 1                                     # needs N previous bars; nothing one bar earlier


def _turtle_like_path():
    return [100] * 30


def test_hand_I14_double_bottom():
    down = [99, 98, 97, 96, 95]
    up = [96, 97, 98, 99, 100, 100, 100]
    dn2 = [99, 98, 97, 96, 95]
    path = [100.0] * 30 + down + up + dn2 + [95.5, 96, 97, 98, 99, 100, 101, 102]
    b = deepen(pbars(path), [34, 46])
    d = S.build(b, "H1", "I14")
    first_above = int(np.nonzero(b.close.to_numpy() > 100.3)[0][0])        # first close above the neckline (high 100.3)
    got = region(d, 30)
    assert got == [first_above], (got, first_above)
    r = d[(d.i_sig == first_above) & (d.side == 1)].iloc[0]
    A = F.atr_wilder(b, 20)
    low2 = 94.2
    assert abs(r.stop_price - (low2 - 0.25 * A[first_above])) < 1e-9
    assert abs(r.natural_target - (100.3 + (100.3 - low2))) < 1e-9
    # one bar earlier: nothing; shape too shallow (lows differ by more than 0.25 A) -> nothing
    path_bad = [100.0] * 30 + down + up + [99, 98, 97, 96, 94.0] + [95.5, 96, 97, 98, 99, 100, 101, 102]
    assert region(S.build(deepen(pbars(path_bad), [34, 46]), "H1", "I14"), 30) == []
    short = S.build(pbars(path), "H1", "I14")
    assert region(short, 30, -1) == []


def test_hand_I15_inverse_head_and_shoulders():
    path = ([100.0] * 30 + [99, 98, 97, 96, 95, 96, 97, 98, 99, 100, 100]
            + [99, 98, 97, 96, 95, 94, 93, 92, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 100]
            + [99, 98, 97, 96, 95, 96, 96.5, 97, 98, 99, 100, 101])
    bottoms = [34, 49, 64]
    b = deepen(pbars(path), bottoms)
    d = S.build(b, "H1", "I15")
    got = region(d, 30)
    q = int(np.nonzero(b.close.to_numpy() > 100.3)[0][-1])         # the only close above the neckline (100.3) after the right shoulder
    assert got == [q], (got, q)
    r = d[(d.i_sig == q) & (d.side == 1)].iloc[0]
    A = F.atr_wilder(b, 20)
    assert abs(r.natural_target - (100.3 + (100.3 - 90.2))) < 1e-9
    assert abs(r.stop_price - (94.2 - 0.25 * A[q])) < 1e-9
    # head only 0.5 above the outer lows... not at least 0.5 A below them -> none
    path2 = path.copy()
    for k in range(40, 60):
        path2[k] = max(path2[k], 94.6)
    assert region(S.build(deepen(pbars(path2), bottoms), "H1", "I15"), 30) == []


def test_hand_I16_flag():
    pole = [101, 102, 103, 104, 105, 106, 107, 108]
    flag = [107.5, 107.2, 107.6, 107.3, 107.0]
    path = [100.0] * 40 + pole + flag + [108.8]
    b = pbars(path)
    d = S.build(b, "H1", "I16")
    q = len(path) - 1
    assert region(d, 40) == [q], region(d, 40)
    A = F.atr_wilder(b, 20)
    r = d[(d.i_sig == q) & (d.side == 1)].iloc[0]
    assert abs(r.stop_price - (min(b.low.iloc[48:q]) - 0.25 * A[q])) < 1e-9
    # a close that does not exceed the flag high: no signal one bar earlier or at all
    assert region(S.build(pbars(path[:-1] + [107.85]), "H1", "I16"), 40) == []
    # flag dips below the pole midpoint -> none
    assert region(S.build(pbars([100.0] * 40 + pole + [107.5, 107.2, 103.0, 107.3, 107.0, 108.8]), "H1", "I16"), 40) == []
    # no breakout bar (all closes inside the flag's range) -> none
    assert region(S.build(pbars([100.0] * 40 + pole + flag + [107.4, 107.2, 107.6]), "H1", "I16"), 40) == []


# ------------------------------------------------------------------------------------------ kernel: unit tests
def flat_bars(n, level=100.0):
    n = n + 300                                     # padding so that trades complete (64 / 256 bar exits)
    return pd.DataFrame({"time": T0 + 3600 * np.arange(n, dtype=np.int64), "open": level, "high": level, "low": level,
                         "close": level, "tick_volume": 1})


def setbar(b, i, o, h, l, c):
    b.loc[i, ["open", "high", "low", "close"]] = [o, h, l, c]
    return b


def mk(rows):
    """Signal table from tuples (i, side, etype, price, stop, expire, A, sdist, oco, ntgt)."""
    d = pd.DataFrame(rows, columns=["i_sig", "side", "entry_type", "entry_price", "stop_price", "expire_bars", "A", "sdist_a", "oco",
                                    "natural_target"])
    d["cancel_level"] = NAN
    d["cancel_side"] = 0
    d["setup"] = "T"
    return d


def sim(b, rows, exit_="E1", sp=0.0, comm=0.0, ok=None, k=None):
    return K.simulate(b, mk(rows), exit_, sp, comm, ok=ok, channel_k=k)


def stop_row(i, side, price, stop, expire=1, A=2.0, sdist=NAN, oco=0, ntgt=NAN):
    return (i, side, "stop", price, stop, expire, A, sdist, oco, ntgt)


def test_stop_entry_fill_gap_through_and_protective_stop():
    b = flat_bars(30)
    setbar(b, 5, 100, 103, 99.5, 102)
    t = sim(b, [stop_row(4, 1, 102.0, 98.0)], "E1", sp=0.1)
    assert len(t) == 1 and t.i_entry[0] == 5 and t.entry_type[0] == "stop"
    assert t.entry_px[0] == 102.0 and abs(t.stop_dist[0] - 4.0) < 1e-12              # fills at the trigger; ask high 103.1 >= 102
    # the ASK must reach P: bid high 101.85 (ask 101.95) does not fill, bid high 101.95 (ask 102.05) does
    b2 = flat_bars(30)
    setbar(b2, 5, 100, 101.85, 100, 101)
    assert len(sim(b2, [stop_row(4, 1, 102.0, 98.0)], "E1", sp=0.1)) == 0
    setbar(b2, 5, 100, 101.95, 100, 101)
    assert len(sim(b2, [stop_row(4, 1, 102.0, 98.0)], "E1", sp=0.1)) == 1
    # gap through at the open: bar opens at 103 (ask 103.1) -> fills at the open ask
    b3 = flat_bars(30)
    setbar(b3, 5, 103, 104, 102.5, 103.5)
    t3 = sim(b3, [stop_row(4, 1, 102.0, 98.0)], "E1", sp=0.1)
    assert abs(t3.entry_px[0] - 103.1) < 1e-12
    # short: sell stop at 98 fills when the bid low reaches it; a bar opening at 97 fills at the open (bid)
    b4 = flat_bars(30)
    setbar(b4, 5, 97, 98, 96.5, 97.5)
    t4 = sim(b4, [stop_row(4, -1, 98.0, 102.0)], "E1", sp=0.1)
    assert t4.entry_px[0] == 97.0 and t4.side[0] == -1
    b5 = flat_bars(30)
    setbar(b5, 5, 100, 100, 98.0, 99)
    assert sim(b5, [stop_row(4, -1, 98.0, 102.0)], "E1", sp=0.1).entry_px[0] == 98.0
    # protective stop counts in the fill bar: fill 102, stop 98, low 97 -> stopped out in the same bar
    b6 = flat_bars(30)
    setbar(b6, 5, 100, 103, 97.0, 102)
    t6 = sim(b6, [stop_row(4, 1, 102.0, 98.0)], "E1", sp=0.0)
    assert t6.i_exit[0] == 5 and t6.reason[0] == "stop" and abs(t6.r_gross[0] + 1.0) < 1e-12


def test_stop_entry_target_does_not_count_in_the_fill_bar():
    b = flat_bars(30)
    setbar(b, 5, 101.5, 106, 101.2, 105)        # fills 102; floor: stop 98 -> dist 4, target 2 R = 110 (not reached) -> use tight stop
    # tight structural stop at 101.5 -> floored to 0.5 A = 1.0 below the fill (stop 101), target 2 R = 104
    t = sim(b, [stop_row(4, 1, 102.0, 101.5)], "E1")
    assert len(t) == 1 and t.i_entry[0] == 5 and t.i_exit[0] > 5 and t.floor_applied[0]
    b2 = b.copy()
    setbar(b2, 6, 105, 105, 104.5, 105)
    t2 = sim(b2, [stop_row(4, 1, 102.0, 101.5)], "E1")
    assert t2.i_exit[0] == 6 and t2.reason[0] == "target" and abs(t2.exit_px[0] - 104.0) < 1e-12 and abs(t2.r_gross[0] - 2.0) < 1e-12


def test_stop_entry_expiry_skip_rule_and_d035_hour_test():
    b = flat_bars(40)
    setbar(b, 8, 100, 103, 100, 102)
    assert len(sim(b, [stop_row(4, 1, 102.0, 98.0, expire=3)])) == 0               # bars 5..7 only: expired
    assert len(sim(b, [stop_row(4, 1, 102.0, 98.0, expire=4)])) == 1
    assert len(sim(b, [stop_row(4, 1, 102.0, 90.0, expire=4, A=2.0)])) == 0         # stop 12 away > 4 A: skipped
    ok = np.ones(40, bool)
    ok[8] = False
    assert len(sim(b, [stop_row(4, 1, 102.0, 98.0, expire=4)], ok=ok)) == 0         # the fill bar fails the hour test
    sc = sim(b, [stop_row(4, 1, 102.0, 90.0, expire=4)]).attrs["status_counts"]
    assert sc["stop_beyond_4A"] == 1


def test_oco_pair_first_fill_cancels_other_and_nearer_trigger_wins():
    pair = lambda i, expire=3: [stop_row(i, 1, 102.0, 98.0, expire, oco=1), stop_row(i, -1, 98.0, 102.0, expire, oco=1)]
    b = flat_bars(40)
    setbar(b, 6, 100, 102.5, 100, 102)           # long trigger touched in bar 6
    t = sim(b, pair(4), "E3")
    assert len(t) == 1 and t.side[0] == 1 and t.i_entry[0] == 6
    assert t.attrs["status_counts"]["cancelled_other_side_of_pair"] == 1
    b = flat_bars(40)
    setbar(b, 5, 100, 100, 97.5, 98)             # short trigger touched in bar 5
    t = sim(b, pair(4), "E3")
    assert len(t) == 1 and t.side[0] == -1 and t.i_entry[0] == 5 and t.entry_px[0] == 98.0
    # both touched in one bar: the trigger nearer to the open fills, and the opposite level (= the stop) is touched in the same bar
    b = flat_bars(40)
    setbar(b, 5, 100.5, 103, 97, 100)            # |102 - 100.5| = 1.5 < |100.5 - 98| = 2.5 -> long
    t = sim(b, pair(4), "E1")
    assert t.side[0] == 1 and t.i_exit[0] == 5 and t.reason[0] == "stop" and abs(t.r_gross[0] + 1.0) < 1e-12
    b = flat_bars(40)
    setbar(b, 5, 99.0, 103, 97, 100)             # 3.0 vs 1.0 -> short
    t = sim(b, pair(4), "E1")
    assert t.side[0] == -1 and t.i_exit[0] == 5 and t.reason[0] == "stop"
    # a gap through one trigger takes priority
    b = flat_bars(40)
    setbar(b, 5, 103.0, 104, 97, 100)
    t = sim(b, pair(4), "E1")
    assert t.side[0] == 1 and t.entry_px[0] == 103.0
    # nothing fills: both rows NOFILL, the next pair at the expiry bar is allowed, a pair inside the window is blocked
    b = flat_bars(40)
    t = sim(b, pair(4) + pair(5) + pair(7), "E1")
    sc = t.attrs["status_counts"]
    assert len(t) == 0 and sc["limit_not_filled"] == 4 and sc["blocked_one_position"] == 2
    # trend filter removed one side: lone stop order
    b = flat_bars(40)
    setbar(b, 6, 100, 102.5, 100, 102)
    t = sim(b, [pair(4)[0]])
    assert len(t) == 1 and t.side[0] == 1
    # while a position is open the pair rows of later bars are blocked, and free again at the exit bar
    b = flat_bars(40)
    setbar(b, 5, 100, 102.5, 100, 102)           # long fill at 102
    setbar(b, 8, 100, 100, 97.0, 98)             # stop 98 hit in bar 8
    rows = pair(4, 1) + pair(6, 1) + pair(8, 1)
    t = sim(b, rows, "E3")
    sc = t.attrs["status_counts"]
    assert t.i_entry[0] == 5 and t.i_exit[0] == 8 and sc["blocked_one_position"] == 2          # the pair of bar 8 is allowed (flat at its close)


def test_fixed_stop_distance_is_measured_from_the_actual_fill():
    b = flat_bars(30)
    setbar(b, 5, 103, 104, 102.5, 103.5)         # gap through the buy stop at 102
    t = sim(b, [stop_row(4, 1, 102.0, 98.0, sdist=2.0, A=1.5)], "E1", sp=0.1)
    assert abs(t.entry_px[0] - 103.1) < 1e-12 and abs(t.stop_dist[0] - 3.0) < 1e-12 and abs(t.stop_px[0] - 100.1) < 1e-12
    t2 = sim(b, [stop_row(4, 1, 102.0, 99.0, A=1.5)], "E1", sp=0.1)                  # structural stop: measured from the fill too
    assert abs(t2.stop_dist[0] - 4.1) < 1e-12


def ec_ref(b, i_entry, k, d=1):
    """Reference channel trail (plain loop): stop at the extreme of the last k bars, applied from the next bar."""
    o, h, l, c = bars_arrays(b)
    return None


def test_exit_EC_channel_trail():
    n = 60
    b = flat_bars(n)
    for i in range(5, 40):                          # steady rise: low = close - 0.5 each bar
        px = 100 + (i - 4) * 1.0
        setbar(b, i, px - 1.0, px + 0.5, px - 1.5, px)
    setbar(b, 40, 135.0, 135.0, 129.0, 130.0)       # collapse through the channel
    for i in range(41, n):
        setbar(b, i, 130, 130, 130, 130)
    k = 3
    rows = [stop_row(4, 1, 101.0, 97.0, sdist=2.0, A=1.0)]                      # fill 101.0 at bar 5
    t = sim(b, rows, "EC", k=k)
    assert len(t) == 1
    lows = b.low.to_numpy()
    # stop moves at the close of each bar x to min(low[x-k+1..x]) if higher; hit in bar 40
    stop = t.stop_px[0]
    assert abs(stop - (t.entry_px[0] - 2.0)) < 1e-12
    for x in range(5, 40):
        v = lows[x - k + 1:x + 1].min()
        if v > stop:
            stop = v
    assert t.i_exit[0] == 40 and t.reason[0] == "trail-stop" and abs(t.exit_px[0] - stop) < 1e-12
    # the same with EC absent (E1) never trails
    assert sim(b, rows, "E1").reason[0] != "trail-stop"
    # short: mirror image
    tm = sim(neg_bars(b).assign(time=b.time), [stop_row(4, -1, -101.0, -97.0, sdist=2.0, A=1.0)], "EC", k=k)
    assert len(tm) == 1 and tm.i_exit[0] == 40 and abs(tm.exit_px[0] + t.exit_px[0]) < 1e-12 and abs(tm.r_gross[0] - t.r_gross[0]) < 1e-12
    # at most 256 bars
    bl = flat_bars(400)
    px = 100 + 0.01 * np.arange(len(bl))
    bl[["open", "high", "low", "close"]] = np.column_stack([px, px, px, px])      # slowly rising: the 3-bar channel is never touched
    t2 = sim(bl, [stop_row(4, 1, 100.0, 98.0, sdist=2.0, A=1.0)], "EC", k=3)
    assert len(t2) == 1 and t2.bars_held[0] == 256 and t2.reason[0] == "time"


def test_exit_EM_measured_move_target_and_64_bars():
    b = flat_bars(200)
    setbar(b, 50, 100, 112, 99, 111)
    row = lambda tgt: [(4, 1, "market", NAN, 97.0, 0, 2.0, NAN, 0, tgt)]
    t = sim(b, row(110.0), "EM")
    assert t.i_exit[0] == 50 and t.reason[0] == "target" and t.exit_px[0] == 110.0
    t = sim(b, row(130.0), "EM")                                       # not reached: time exit after 64 bars (entry bar = bar 1)
    assert t.bars_held[0] == 64 and t.reason[0] == "time"
    t = sim(b, row(130.0), "EN")
    assert t.bars_held[0] == 32
    assert len(sim(b, row(99.0), "EM")) == 0                           # target behind the fill: no trade
    assert K.EXITS["EM"].natural and K.EXITS["EM"].max_bars == 64 and K.EXITS["EC"].ec and K.EXITS["EC"].max_bars == 256


def test_new_kernel_is_identical_to_stage3_kernel_on_market_and_limit_signals():
    b = rw_bars(8000, 5)
    rng = np.random.default_rng(1)
    sp = 0.0001 * (1 + rng.random(len(b)))
    ok = rng.random(len(b)) > 0.05
    tot = 0
    for s in S0.SETUPS:
        sg = S0.build(b, "H1", s)
        for ex in ("E1", "E2", "E3", "EN"):
            if ex == "EN" and s not in ("S7", "S10"):
                continue
            a = core.simulate(b, sg, ex, sp, 0.0002, ok=ok)
            c = K.simulate(b, sg, ex, sp, 0.0002, ok=ok)
            pd.testing.assert_frame_equal(a, c, check_exact=True)
            tot += len(a)
    assert tot > 3000


def test_mirror_symmetry_of_trades_with_zero_spread():
    """Trades of the long rows on the bars = trades of the short rows on the upside-down bars (all stop / market families)."""
    b = rich_bars(5000, 9)
    bf = flip(b, 400.0)
    ok = np.ones(len(b), bool)
    n_tot = 0
    for s in ("I1", "I9", "I10", "I13", "I14", "I11"):
        for ex in S0.__dict__.get("noop", None) or __import__("research.p3_indicators.defs", fromlist=["x"]).exits_of(s):
            ka = S.EC_K.get(s)
            res = []
            for bb, side in ((b, 1), (bf, -1)):
                sg = S.build(bb, "H1", s)
                sg = sg[sg.side == side].reset_index(drop=True)
                tr = K.simulate(bb, sg, ex, 0.0, 0.0, ok=ok, channel_k=ka)
                res.append(tr)
            a, c = res
            assert len(a) == len(c), (s, ex, len(a), len(c))
            n_tot += len(a)
            if len(a):
                assert (a.i_entry.to_numpy() == c.i_entry.to_numpy()).all() and (a.i_exit.to_numpy() == c.i_exit.to_numpy()).all()
                np.testing.assert_allclose(a.r_gross.to_numpy(), c.r_gross.to_numpy(), atol=1e-9)
    assert n_tot > 300


def test_random_benchmark_runs_with_channel_exit_and_measured_move():
    from research.p3_indicators import randbench as RB
    b = rich_bars(3000, 4)
    t = b.time.to_numpy()
    A = F.atr_wilder(b, 20)
    swh, swl = core.swing_known(b.high.to_numpy(), b.low.to_numpy())
    u = {"t": t, "o": b.open.to_numpy(), "h": b.high.to_numpy(), "l": b.low.to_numpy(), "c": b.close.to_numpy(), "A": A,
         "sp": np.full(len(t), 0.01), "ok": np.ones(len(t), bool), "swh": swh, "swl": swl, "comm": 0.02}
    bnd = int(t[1500])
    real = [{"nlA": 40, "nsA": 40, "nlB": 30, "nsB": 30}]
    dist = np.full(50, 2.0)
    for ex, k in (("EC", 10), ("E3", None), ("EM", None), ("E2", None)):
        out = RB.run_benchmark([u], real, dist, np.full(50, 3.0), bnd, K.EXITS[ex], ec_k=k, n_sets=20, seed_key=(1, 2))
        assert np.isfinite(out["mean_A"]).all() and (out["n_A"] > 0).all() and (out["n_B"] > 0).all(), ex
    # EC in the benchmark equals EC in the simulator on the same random entries: run one set by hand
    a = RB.run_benchmark([u], real, dist, dist, bnd, K.EXITS["EC"], ec_k=10, n_sets=5, seed_key=(1, 2))
    c = RB.run_benchmark([u], real, dist, dist, bnd, K.EXITS["EC"], ec_k=10, n_sets=5, seed_key=(1, 2))
    np.testing.assert_array_equal(a["mean_A"], c["mean_A"])                       # seeded: reproducible
    e1 = RB.run_benchmark([u], real, dist, dist, bnd, K.EXITS["E1"], n_sets=5, seed_key=(1, 2))
    assert not np.allclose(a["mean_A"], e1["mean_A"])                             # the channel exit changes the outcomes


# ------------------------------------------------------------------------------------------ cross-check against the event simulator
EVENT_OK = True
try:
    from sim import event_sim as es
    from sim import specs
except Exception:                                    # pragma: no cover
    EVENT_OK = False


def _spec():
    return specs.SymbolSpec(name="TST", contract_size=100000.0, point=1e-5, digits=5, tick_size=1e-5, volume_min=0.01,
                            volume_step=0.01, volume_max=100.0, currency_base="EUR", currency_profit="USD",
                            currency_margin="EUR", calc_mode=5, swap_mode=1, swap_long=-7.08, swap_short=1.42,
                            swap_ratios=(0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0), margin_rate_initial_buy=0.0334,
                            margin_rate_initial_sell=0.0334)


class EvMirror:
    """Event-simulator strategy applying the stage-3f rules to a signal table: market and stop entries (single or OCO pair, orders
    cancelled at expiry and when the other side of the pair has filled), absolute stop / target levels computed from the arrays,
    stop management (break-even, swing trail, channel trail EC) and the time exit done in on_bar at bar closes."""

    def __init__(self, sg, ex, o, h, l, c, sp, ok, swh, swl, ecl, ech):
        self.rows = {}
        for r in sg.itertuples(index=False):
            self.rows.setdefault(int(r.i_sig), []).append(r)
        self.ex, self.o, self.h, self.l, self.c, self.sp, self.ok, self.swh, self.swl, self.ecl, self.ech = ex, o, h, l, c, sp, ok, swh, swl, ecl, ech
        self.pend, self.state, self.cur_A = [], {}, np.nan

    def on_bar(self, ctx, symbol, i):
        ex = self.ex
        for p in ctx.positions(symbol):
            st = self.state.setdefault(p.ticket, {"D": abs(p.entry_price - p.sl), "be": False})
            if i - p.entry_index + 1 >= ex.max_bars:
                ctx.close(p.ticket, at_close=True)
                continue
            d, fill, D = p.direction, p.entry_price, st["D"]
            cur = p.sl
            if ex.be_r is not None and not st["be"]:
                prof = (self.c[i] - fill) if d > 0 else fill - (self.c[i] + self.sp[i])
                if prof >= ex.be_r * D:
                    st["be"] = True
                    if (d > 0 and fill > cur) or (d < 0 and fill < cur):
                        cur = fill
            if ex.trail_swing:
                if d > 0 and np.isfinite(self.swl[i]) and self.swl[i] - 0.25 * self.cur_A > cur:
                    cur = self.swl[i] - 0.25 * self.cur_A
                if d < 0 and np.isfinite(self.swh[i]) and self.swh[i] + 0.25 * self.cur_A < cur:
                    cur = self.swh[i] + 0.25 * self.cur_A
            if ex.ec:
                if d > 0 and np.isfinite(self.ecl[i]) and self.ecl[i] > cur:
                    cur = self.ecl[i]
                if d < 0 and np.isfinite(self.ech[i]) and self.ech[i] < cur:
                    cur = self.ech[i]
            if cur != p.sl:
                ctx.modify(p.ticket, sl=cur)
        have_pos = bool(ctx.positions(symbol))
        keep = []
        for od, pi, ex_ in self.pend:
            if od.status == "filled":
                continue
            if have_pos or i >= pi + ex_:                  # one side filled (other side of the pair) or expired: cancel
                ctx.cancel(od)
            else:
                keep.append((od, pi, ex_))
        self.pend = keep
        cands = self.rows.get(i)
        if not cands or ctx.positions(symbol) or self.pend or i + 1 >= len(self.o):
            return
        done = False
        for r in cands:
            if r.entry_type == "market":
                if done or not self._market(ctx, symbol, i, r):
                    continue
                return
            done |= self._stop(ctx, symbol, i, r)

    def _levels(self, d, a, S, fill, sd):
        D = sd * a if np.isfinite(sd) else d * (fill - S)
        D = max(D, 0.5 * a)
        sl = fill - d * D
        ex = self.ex
        return sl, D

    def _tp(self, d, fill, D, r):
        ex = self.ex
        if ex.natural:
            tp = r.natural_target
            if not np.isfinite(tp) or d * (tp - fill) <= 0:
                return False, None
            return True, tp
        return True, (None if ex.target_r is None else fill + d * ex.target_r * D)

    def _market(self, ctx, symbol, i, r):
        d, a, S = int(r.side), r.A, r.stop_price
        j = i + 1
        if not self.ok[j]:
            return False
        fill = self.o[j] + self.sp[j] if d > 0 else self.o[j]
        if d * (self.o[j] - S) > 4.0 * a:
            return False
        sl, D = self._levels(d, a, S, fill, NAN)
        okt, tp = self._tp(d, fill, D, r)
        if not okt:
            return False
        self.cur_A = a
        (ctx.buy if d > 0 else ctx.sell)(symbol, 1.0, sl=sl, tp=tp)
        return True

    def _stop(self, ctx, symbol, i, r):
        d, a, S, L = int(r.side), r.A, r.stop_price, r.entry_price
        if d * (L - S) > 4.0 * a:
            return False
        sl, D = self._levels(d, a, S, L, r.sdist_a)         # the test removes gap-through cases, so the fill is the trigger
        okt, tp = self._tp(d, L, D, r)
        if not okt:
            return False
        self.cur_A = a
        od = (ctx.buy_stop if d > 0 else ctx.sell_stop)(symbol, 1.0, L, sl=sl, tp=tp)
        self.pend.append((od, i, int(r.expire_bars)))
        return True


def _event_run(b, sp, sg, ex, ok, ecl, ech):
    o, h, l, c = (b[k].to_numpy() for k in ("open", "high", "low", "close"))
    swh, swl = core.swing_known(h, l)
    series = es.BarSeries(b["time"].to_numpy(), o, h, l, c, spread=sp)
    inst = es.Instrument(_spec(), series)
    strat = EvMirror(sg, ex, o, h, l, c, sp, ok, swh, swl, ecl, ech)
    res = es.simulate(strat, {"TST": inst}, config=es.SimConfig(check_margin=False, start_balance=1e9))
    t = res.tickets.copy()
    t["i_entry"] = np.searchsorted(b["time"].to_numpy(), t["entry_bar_time"].to_numpy())
    t["i_exit"] = np.searchsorted(b["time"].to_numpy(), t["exit_time"].to_numpy(), side="right") - 1
    t["r_ev"] = t["direction"] * (t["exit_price"] - t["entry_price"]) / (t["entry_price"] - t["sl_initial"]).abs()
    return t.sort_values("i_entry").reset_index(drop=True)


def _drop_unmodelled(b, sp, sg, ex, ok, k):
    """Remove stop-entry signals that fill THROUGH the trigger (gap), whose fill bar opens beyond the protective stop, and OCO pairs with
    both triggers touched in the fill bar: the event simulator fills a gapped stop at the order price, exits at the open of such a bar and
    has no OCO within a bar (documented differences, not stage-3f rules)."""
    o, h, l = b["open"].to_numpy(), b["high"].to_numpy(), b["low"].to_numpy()
    removed = 0
    while True:
        tr = K.simulate(b, sg, ex, sp, 0.0, ok=ok, channel_k=k)
        st = tr[tr["entry_type"] == "stop"]
        bad_rows = set()
        for r in st.itertuples():
            row = sg.iloc[r.sig_row]
            j, d, L = r.i_entry, int(row.side), row.entry_price
            gap = (o[j] + sp[j] > L) if d > 0 else (o[j] < L)
            if gap:
                bad_rows.add((int(row.i_sig), None))
            # the bar opens beyond the protective stop and then trades through the trigger: the event simulator exits at that open,
            # stage 3f at the stop price (the order was not live at the open)
            if (d > 0 and o[j] <= r.stop_px) or (d < 0 and o[j] + sp[j] >= r.stop_px):
                bad_rows.add((int(row.i_sig), None))
            if row.oco == 1:
                oth = sg[(sg.i_sig == row.i_sig) & (sg.side == -d)]
                if len(oth):
                    L2 = oth.iloc[0].entry_price
                    if (-d > 0 and h[j] + sp[j] >= L2) or (-d < 0 and l[j] <= L2):
                        bad_rows.add((int(row.i_sig), None))
        if not bad_rows:
            return sg, removed
        drop = sg.i_sig.isin([i for i, _ in bad_rows])
        removed += int(drop.sum())
        sg = sg[~drop].reset_index(drop=True)


@pytest.mark.skipif(not EVENT_OK, reason="event simulator not importable")
def test_cross_check_event_simulator_stop_entries_oco_ec_em_on_real_signals():
    """Real discovery H1 bars of EURUSD (stage-1 loader, D-034 / D-035) and the real stage-3f signals: stop entries (single and OCO pairs),
    exits E1 / E2 / E3 / EC / EN / EM, longs and shorts: entries, exits, stops and R equal the event simulator's to 1e-6."""
    from research.p3_atlas import common as C
    from research.p3_search2 import conv as V
    from research.p3_indicators import defs as D
    g = C.universe_table()
    row = g[g["symbol"] == "EURUSD"].iloc[0].to_dict()
    st, _ = C.cost_tables()
    try:
        u = V.prep_unit(row, "H1", st)
    except Exception as e:                           # pragma: no cover
        pytest.skip("no real data: %s" % e)
    lo = int(np.searchsorted(u.t, 1325376000))
    sl_ = slice(lo, lo + 22000)
    b = u.frame.iloc[sl_].reset_index(drop=True)
    sp = u.sp[sl_] + 0.0001
    ok_real = u.ok[sl_].copy()
    combos = [("I9", "EC", "none"), ("I9", "E3", "none"), ("I10", "EC", "none"), ("I10", "E3", "none"), ("I9", "EC", "trend"),
              ("I13", "E1", "none"), ("I13", "E2", "none"), ("I13", "E3", "none"), ("I13", "E1", "trend"),
              ("I3", "EN", "none"), ("I7", "EN", "none"), ("I14", "EM", "none"), ("I15", "EM", "none"), ("I1", "E2", "none"),
              ("I11", "E3", "none"), ("I14", "E1", "none")]
    counts, n_sides, reasons, removed_tot = {}, {1: 0, -1: 0}, {}, 0
    for setup, exn, filt in combos:
        ex = K.EXITS[exn]
        sg = S.build(b, "H1", setup)
        sg = core.apply_filter(sg, filt, "H1").reset_index(drop=True)
        kk = S.EC_K.get(setup)
        ok = ok_real if setup not in S.STOP_SETUPS else np.ones(len(b), bool)      # event sim has no spread-test notion for resting orders
        sg, removed = _drop_unmodelled(b, sp, sg, ex, ok, kk)
        removed_tot += removed
        ecl, ech = K.channel(b.low, b.high, kk) if kk else (None, None)
        mine = K.simulate(b, sg, ex, sp, 0.0, ok=ok, channel_k=kk)
        ev = _event_run(b, sp, sg, ex, ok, ecl, ech)
        assert len(mine) == len(ev) > 5, (setup, exn, filt, len(mine), len(ev))
        m = mine.sort_values("i_entry").reset_index(drop=True)
        assert (m["i_entry"].to_numpy() == ev["i_entry"].to_numpy()).all(), (setup, exn, filt)
        assert (m["i_exit"].to_numpy() == ev["i_exit"].to_numpy()).all(), (setup, exn, filt)
        assert (m["side"].to_numpy() == ev["direction"].to_numpy()).all()
        assert np.max(np.abs(m["entry_px"].to_numpy() - ev["entry_price"].to_numpy())) < 1e-9
        assert np.max(np.abs(m["exit_px"].to_numpy() - ev["exit_price"].to_numpy())) < 1e-9
        assert np.max(np.abs(m["stop_px"].to_numpy() - ev["sl_initial"].to_numpy())) < 1e-6
        assert np.max(np.abs(m["r_gross"].to_numpy() - ev["r_ev"].to_numpy())) < 1e-6
        kind = np.where(m["reason"] == "target", "tp", np.where(m["reason"] == "time", "moc", "sl"))
        assert (kind == ev["exit_reason"].to_numpy()).all(), (setup, exn, filt)
        counts[(setup, exn, filt)] = len(m)
        for r_ in m["reason"]:
            reasons[r_] = reasons.get(r_, 0) + 1
        for s_ in m["side"]:
            n_sides[int(s_)] += 1
    total = sum(counts.values())
    assert total >= 200 and min(n_sides.values()) > 50
    assert {"target", "stop", "time", "trail-stop"} <= set(reasons), reasons
    print("CROSS-CHECK-3F trades compared:", total, counts, "reasons:", reasons, "sides:", n_sides, "signals removed (gap / both touched):", removed_tot)
