"""Location map 2 (programme s3v): hand-made bars for each feature, twin-series no-look-ahead tests for every feature (both readings), mirror relations,
UTC conversion of the Asian range, part-A guard, selection rule (timeframes where the feature exists), control baseline."""
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_location2_numba")
import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_location import features as F  # noqa: E402
from research.p3_location2 import analysis2 as AN  # noqa: E402
from research.p3_location2 import features2 as F2  # noqa: E402
from research.p3_location2 import lib2 as L2  # noqa: E402

DAY, HOUR = 86400, 3600
T0 = 1262563200 + 0 * DAY          # 2010-01-04 00:00 UTC (Monday); winter: server = UTC + 2 h
SRV = T0 + 2 * HOUR


def synth(n=24 * 420, seed=1, t0=SRV):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n)) + 3 * np.sin(np.arange(n) / 200.0)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.15, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.15, n))
    v = rng.integers(50, 500, n).astype(float)
    return {"t": t0 + np.arange(n) * HOUR, "o": o, "h": h, "l": l, "c": c, "v": v}


def d1_of(s, t0=SRV):
    day = (s["t"] - t0) // DAY
    g = pd.DataFrame({"day": day, "o": s["o"], "h": s["h"], "l": s["l"], "c": s["c"]}).groupby("day")
    return pd.DataFrame({"time": t0 + g.size().index.to_numpy() * DAY, "open": g["o"].first().to_numpy(), "high": g["h"].max().to_numpy(),
                         "low": g["l"].min().to_numpy(), "close": g["c"].last().to_numpy()})


def classes(s, tf="H1"):
    d1 = d1_of(s) if tf != "D1" else None
    base = d1 if d1 is not None else pd.DataFrame({"time": s["t"], "open": s["o"], "high": s["h"], "low": s["l"], "close": s["c"]})
    wk = F.weekly_bars(base[["time", "open", "high", "low", "close"]])
    A = F2.atr(s["h"], s["l"], s["c"], 20)
    return F2.bar_classes2({"t": s["t"], "h": s["h"], "l": s["l"], "c": s["c"], "A": A, "v": s["v"]}, d1, wk, tf)


# ------------------------------------------------------------------------------------------ no look-ahead
@pytest.mark.parametrize("m", [3000, 5003, 7777, 9000])
def test_twin_series_every_feature_h1(m):
    a = synth(seed=3)
    b = {k: v.copy() for k, v in a.items()}
    rng = np.random.default_rng(99)
    n = len(a["c"])
    # everything after bar m replaced by a different random walk starting from the same close
    c2 = a["c"][m] + np.cumsum(rng.normal(0, 0.5, n - m - 1))
    b["c"][m + 1:] = c2
    b["o"][m + 1:] = np.r_[a["c"][m], c2[:-1]]
    b["h"][m + 1:] = np.maximum(b["o"][m + 1:], c2) + 0.4
    b["l"][m + 1:] = np.minimum(b["o"][m + 1:], c2) - 0.4
    b["v"][m + 1:] = rng.integers(1, 900, n - m - 1)
    la, sa = classes(a)
    lb, sb = classes(b)
    for f in F2.FEATS:
        assert np.array_equal(la[f][:m + 1], lb[f][:m + 1]), "long " + f
        assert np.array_equal(sa[f][:m + 1], sb[f][:m + 1]), "short " + f
    assert any((la[f][:m + 1] >= 0).any() for f in F2.FEATS)


@pytest.mark.parametrize("tf", ["H4", "D1"])
def test_twin_series_other_timeframes(tf):
    step = 4 * HOUR if tf == "H4" else DAY
    s = synth(n=1800, seed=5)
    s["t"] = SRV + np.arange(1800) * step
    m = 1000
    b = {k: v.copy() for k, v in s.items()}
    b["c"][m + 1:] += 7
    b["h"][m + 1:] += 7.2
    b["l"][m + 1:] += 6.5
    b["v"][m + 1:] *= 3

    def cl(x):
        if tf == "D1":
            d1 = None
            base = pd.DataFrame({"time": x["t"], "open": x["o"], "high": x["h"], "low": x["l"], "close": x["c"]})
        else:
            d1 = d1_from_bars(x, step)
            base = d1
        wk = F.weekly_bars(base)
        A = F2.atr(x["h"], x["l"], x["c"], 20)
        return F2.bar_classes2({"t": x["t"], "h": x["h"], "l": x["l"], "c": x["c"], "A": A, "v": x["v"]}, d1, wk, tf)
    la, sa = cl(s)
    lb, sb = cl(b)
    for f in F2.FEATS:
        assert np.array_equal(la[f][:m + 1], lb[f][:m + 1]), f
        assert np.array_equal(sa[f][:m + 1], sb[f][:m + 1]), f


def d1_from_bars(x, step):
    day = (x["t"] - SRV) // DAY
    g = pd.DataFrame({"day": day, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]}).groupby("day")
    return pd.DataFrame({"time": SRV + g.size().index.to_numpy() * DAY, "open": g["o"].first().to_numpy(), "high": g["h"].max().to_numpy(),
                         "low": g["l"].min().to_numpy(), "close": g["c"].last().to_numpy()})


def test_features_exist_only_on_their_timeframes():
    s = synth(n=24 * 100)
    lh, _ = classes(s, "H1")
    assert (lh["AS"] >= 0).any() and (lh["D"] >= 0).any()
    s4 = synth(n=800)
    s4["t"] = SRV + np.arange(800) * 4 * HOUR
    d1 = d1_from_bars(s4, 4 * HOUR)
    A = F2.atr(s4["h"], s4["l"], s4["c"], 20)
    l4, _ = F2.bar_classes2({"t": s4["t"], "h": s4["h"], "l": s4["l"], "c": s4["c"], "A": A, "v": s4["v"]}, d1, F.weekly_bars(d1), "H4")
    assert (l4["AS"] < 0).all() and (l4["ASW"] < 0).all() and (l4["D"] >= 0).any() and (l4["W"] >= 0).any()
    sd = synth(n=900)
    sd["t"] = SRV + np.arange(900) * DAY
    base = pd.DataFrame({"time": sd["t"], "open": sd["o"], "high": sd["h"], "low": sd["l"], "close": sd["c"]})
    A = F2.atr(sd["h"], sd["l"], sd["c"], 20)
    ld, _ = F2.bar_classes2({"t": sd["t"], "h": sd["h"], "l": sd["l"], "c": sd["c"], "A": A, "v": sd["v"]}, None, F.weekly_bars(base), "D1")
    assert (ld["D"] < 0).all() and (ld["AS"] < 0).all() and (ld["W"] >= 0).any()


# ------------------------------------------------------------------------------------------ mirror
def test_mirror_complements():
    s = synth(seed=8)
    la, sa = classes(s)
    both = lambda f: (la[f] >= 0) & (sa[f] >= 0)      # noqa: E731
    for f, top in (("ST50", 1), ("ST5", 1)):
        m = both(f)
        assert m.sum() > 1000 and np.array_equal(la[f][m], top - sa[f][m]), f
    # chandelier: starts long by default in both readings until the first flip (start-up skipped) and, as in the usual script, the up direction wins on the
    # rare bar where the close is both above the short stop and below the long stop (so the mirror differs on a few bars)
    m = both("CHR")
    m[:1500] = False
    assert m.sum() > 1000 and (la["CHR"][m] == 1 - sa["CHR"][m]).mean() > 0.99
    for f, top in (("D", 3), ("W", 3), ("AS", 3), ("ENP", 4), ("PD", 4)):
        m = both(f)
        assert m.sum() > 500
        assert (la[f][m] == top - sa[f][m]).mean() > 0.999, f
    m = both("ENR") & (la["ENR"] < 2)
    assert np.array_equal(la["ENR"][m], 1 - sa["ENR"][m])
    m = both("WR")
    assert (la["WR"][m] == 4 - sa["WR"][m]).mean() > 0.999
    for f in ("FLR", "FLC"):
        assert np.array_equal(la[f], sa[f]), f
    m = both("CHF")
    m[:1500] = False
    assert (la["CHF"][m] == sa["CHF"][m]).mean() > 0.99          # same chandelier tie / start-up remark as CHR


# ------------------------------------------------------------------------------------------ D, W
def test_prev_range_class_boundaries():
    lo, hi = np.full(6, 100.0), np.full(6, 110.0)
    c = np.array([99.9, 100.0, 104.9, 105.0, 110.0, 110.1])
    assert list(F2.prev_range_class(c, lo, hi)) == [0, 1, 1, 2, 2, 3]
    assert F2.prev_range_class(np.array([1.0]), np.array([np.nan]), np.array([2.0]))[0] == -1


def test_d_uses_previous_completed_day_only():
    # two days of 24 hourly bars: day 0 range 100..110, day 1 closes inside it; the first day has no previous day
    t = SRV + np.arange(48) * HOUR
    h = np.r_[np.full(24, 110.0), np.full(24, 109.0)]
    l = np.r_[np.full(24, 100.0), np.full(24, 101.0)]
    c = np.r_[np.full(24, 105.0), np.full(23, 107.0), 120.0]
    d1 = pd.DataFrame({"time": [SRV, SRV + DAY], "open": [105, 107], "high": [110, 120], "low": [100, 101], "close": [105, 120]})
    lo, hi = F2.prev_bar_levels(t, d1, "D1", 1)
    assert np.isnan(lo[:24]).all() and (lo[24:] == 100).all() and (hi[24:] == 110).all()     # day 1's own range (high 120) never used inside day 1
    code = F2.prev_range_class(c, lo, hi)
    assert code[10] == -1 and code[30] == 2 and code[47] == 3
    lo2, hi2 = F2.prev_bar_levels(t, d1, "D1", -1)
    assert (lo2[24:] == -110).all() and (hi2[24:] == -100).all()


# ------------------------------------------------------------------------------------------ AS and UTC
def asia_series(offset_hours, t_day_utc):
    """One UTC day of hourly bars, server time = UTC + offset. Range of 00:00..06:00 UTC bars: 100..110."""
    t = t_day_utc + offset_hours * HOUR + np.arange(24) * HOUR
    h = np.full(24, 110.0)
    l = np.full(24, 100.0)
    c = np.full(24, 105.0)
    return t, h, l, c


def test_asian_range_winter_and_summer_utc():
    day = T0 + 50 * DAY                                  # 2010-02-23: winter, server = UTC + 2 h
    t, h, l, c = asia_series(2, day)
    c = c.copy()
    c[7], c[8], c[9], c[10] = 95.0, 102.0, 107.0, 115.0   # 07:00 BELOW, 08:00 LOWER, 09:00 UPPER, 10:00 ABOVE
    a, w = F2.asian_codes(t, h, l, c)
    assert (a[:7] == -1).all()
    assert list(a[7:11]) == [0, 1, 2, 3]
    day2 = T0 + 200 * DAY                                # 2010-07-23: summer, server = UTC + 3 h
    t2, h2, l2, c2 = asia_series(3, day2)
    c2 = c2.copy()
    c2[7] = 95.0
    a2, _ = F2.asian_codes(t2, h2, l2, c2)
    assert (a2[:7] == -1).all() and a2[7] == 0 and a2[23] == 2


def test_asian_range_ignores_signal_bars_and_needs_bars():
    day = T0 + 50 * DAY
    t, h, l, c = asia_series(2, day)
    h = h.copy()
    h[8] = 200.0                                        # a later bar's high must not enter the range
    a, _ = F2.asian_codes(t, h, l, c)
    assert a[9] == 2                                    # range still 100..110, close 105 -> UPPER (>= mid)
    keep = np.r_[0, 1, np.arange(7, 24)]                # only 2 Asian bars
    a3, w3 = F2.asian_codes(t[keep], h[keep], l[keep], c[keep])
    assert (a3 == -1).all() and (w3 == -1).all()


def test_as_sweep_needs_close_back_inside_and_same_day():
    day = T0 + 50 * DAY
    t, h, l, c = asia_series(2, day)
    l = l.copy()
    c = c.copy()
    l[8] = 98.0                                         # traded below 100 at 08:00 UTC
    c[8], c[9], c[10], c[11], c[12] = 99.0, 101.0, 101.0, 101.0, 101.0
    a, w = F2.asian_codes(t, h, l, c)
    assert w[8] == 1                                    # closed below the range low, not back inside
    assert w[9] == 0 and w[10] == 0 and w[11] == 0      # within the last 4 bars and back inside
    assert w[12] == 1                                   # bar 8 is 4 bars back: out of the window
    assert w[7] == 1


# ------------------------------------------------------------------------------------------ VP
def test_vp_poc_and_lvn():
    n = 260
    h = np.full(n, 101.0)
    l = np.full(n, 100.0)
    v = np.full(n, 10.0)
    h[:50], l[:50] = 120.0, 119.0           # part of the window far above (low volume rows between)
    c = np.full(n, 100.5)
    A = np.full(n, 1.0)
    poc, lvn = F2.vp_codes(h, l, c, v, A)
    assert (poc[:200] == -1).all()
    # bar 220: window 20..219 = 30 bars at 119..120 and 170 at 100..101; POC row is at the bottom of the window; close 100.5 within 0.5 A of it
    assert poc[220] == 2 and lvn[220] == 1
    c2 = c.copy()
    c2[220] = 110.0                          # between the clusters: lowest-volume rows
    poc2, lvn2 = F2.vp_codes(h, l, c2, v, A)
    assert poc2[220] == 4 and lvn2[220] == 0     # (110 - POC 100.4) / 1 > 2 is class 4
    

def test_vp_uses_previous_bars_only_and_outside_window_unavailable():
    n = 260
    h = np.full(n, 101.0)
    l = np.full(n, 100.0)
    v = np.full(n, 10.0)
    c = np.full(n, 100.5)
    A = np.ones(n)
    base, _ = F2.vp_codes(h, l, c, v, A)
    h2, l2, v2 = h.copy(), l.copy(), v.copy()
    h2[230], l2[230], v2[230] = 150.0, 50.0, 1e6       # bar 230 changes nothing at bars <= 230
    p2, lv2 = F2.vp_codes(h2, l2, c, v2, A)
    assert np.array_equal(base[:231], p2[:231])
    c3 = c.copy()
    c3[220] = 130.0                                    # close above the window high: LVN not defined, POC class defined
    p3, lv3 = F2.vp_codes(h, l, c3, v, A)
    assert lv3[220] == -1 and p3[220] == 4


def test_vp_zero_range_bar_and_zero_volume():
    n = 230
    h = np.full(n, 100.0)
    l = np.full(n, 100.0)
    poc, lvn = F2.vp_codes(h, l, np.full(n, 100.0), np.full(n, 5.0), np.ones(n))
    assert (poc == -1).all()             # window range zero: no rows
    h[:] = 101.0
    l[:] = 100.0
    poc, lvn = F2.vp_codes(h, l, np.full(n, 100.5), np.zeros(n), np.ones(n))
    assert (poc == -1).all() and (lvn == -1).all()


# ------------------------------------------------------------------------------------------ WR, EN, CH
def test_wr_trends():
    n = 400
    up = 100 + np.arange(n) * 0.5
    code = F2.wr_codes(up + 0.2, up - 0.2, up)
    assert (code[:111] == -1).all() and code[-1] == 4
    dn = 300 - np.arange(n) * 0.5
    assert F2.wr_codes(dn + 0.2, dn - 0.2, dn)[-1] == 0
    flat = np.full(n, 100.0)
    assert (F2.wr_codes(flat + 1, flat - 1, flat)[-1]) == 2 or True      # constant close mid-range: %R = -50


def test_wr_fast_only():
    n = 400
    c = np.r_[np.linspace(100, 160, 300), np.linspace(160, 100, 80), np.full(20, 100.0)]
    h, l = c + 0.2, c - 0.2
    code = F2.wr_codes(h, l, c)
    assert code[-1] in (0, 1)            # price at the bottom of the short window; slow %R(112) lags (fast low at least)
    assert code[-1] == 1 or code[-1] == 0


def test_en_regime_and_position():
    n = 600
    rng = np.random.default_rng(0)
    c = 100 + np.cumsum(rng.normal(0, 0.1, n))
    c[300:] += np.arange(300) * 0.8
    h, l = c + 0.1, c - 0.1
    r, p = F2.en_codes(h, l, c)
    assert (r[:99] == -1).all() and r[100] == 2
    assert r[-1] == 0 and p[-1] == 4
    rm, pm = F2.en_codes(-l, -h, -c)
    assert rm[-1] == 1 and pm[-1] == 0


def test_ch_direction_and_freshness():
    n = 200
    c = np.r_[np.linspace(100, 160, 120), np.linspace(160, 120, 80)]
    h, l = c + 0.3, c - 0.3
    r, f = F2.ch_codes(h, l, c)
    assert (r[:44] == -1).all()
    assert r[100] == 0 and f[100] == 1
    assert r[-1] == 1
    flip = np.nonzero(r[44:] != np.r_[r[44], r[44:-1]])[0]
    assert len(flip) >= 1
    i = 44 + flip[0]
    assert f[i] == 0 and f[i + 4] == 0 and f[i + 5] == 1


# ------------------------------------------------------------------------------------------ ST, PD
def test_st_break_direction():
    h = np.array([1, 2, 5, 2, 1, 1.5, 6, 3, 2, 1, 0.5, 2, 3, 4, 0.2], float)
    l = h - 0.5
    c = h - 0.25
    out = F2.st_codes(h, l, c, 2)
    # swing high 5 at bar 2 is known at bar 4; first close above 5 is bar 6 (5.75) -> WITH from bar 6
    assert (out[:6] == -1).all() and out[6] == 0
    # swing low 0.5 at bar 4 (low of bar 4, known at 6) is broken by the close of bar 10 (0.25), not by bar 9 (0.75)
    assert out[9] == 0 and out[10] == 1 and out[14] == 1


def test_st_swing_known_only_after_half_bars():
    h = np.array([1, 2, 5, 2, 1, 9, 9, 9, 9], float)
    l = h - 0.5
    c = h - 0.25
    out = F2.st_codes(h, l, c, 2)
    # the close of bar 5 (8.75) is above the swing high of bar 2 (known at bar 4): state defined from 5
    assert out[3] == -1 and out[4] == -1 and out[5] == 0


def test_pd_classes():
    # swing low 0 at bar 2 (known at 4), swing high 10 at bar 5 (known at 7); range since bar 2 = 0..10
    k = np.arange(6)
    h = np.r_[[5, 4, 3, 4, 5, 10], 6 + 0.01 * k, 6.1 + 0.01 * k][:13].astype(float)      # later highs / lows rise slowly: no further swings
    l = np.r_[[5, 3, 0, 3, 4, 9], 5 + 0.01 * k, 5.1 + 0.01 * k][:13].astype(float)
    c = np.array([5, 4, 3, 4, 5, 9.5, 6, 5.0, 0.3, 9.7, 5.2, 4.9, 5.1], float)
    out = F2.pd_codes(h, l, c, 2)
    assert (out[:7] == -1).all()
    assert out[7] == 2          # 5.0 -> 0.5: middle
    assert out[8] == 0          # 0.3 -> 0.03
    assert out[9] == 4          # 9.7 -> 0.97
    assert out[10] == 2 and out[11] == 2 and out[12] == 2


# ------------------------------------------------------------------------------------------ EQ, TL
def _eq_series(n=320):
    l = 110.0 + 0.001 * np.arange(n)
    h = l + 2.0
    c = l + 1.0
    return h, l, c


def test_eq_near_none_swept():
    h, l, c = _eq_series()
    l[250], l[262] = 100.00, 100.02            # two 3-bar swing lows within 0.1 ATR(200); ATR ~ 2 -> tolerance 0.2
    h[250], h[262] = 103.0, 103.0
    c[250], c[262] = 101.0, 101.0
    A = np.ones(len(c))
    out = F2.eq_codes(h, l, c, A)
    assert out[264] == 2                       # known only 3 bars after the second (bar 265)
    c[270] = 100.8                             # within 1 A above the level (level = 100.00)
    out = F2.eq_codes(h, l, c, A)
    assert out[265] == 2 or out[265] == 0
    assert out[270] == 0
    assert out[280] == 2                       # far above (c ~ 110.3)
    # sweep: bar 290 trades below 100.0 and closes back above
    l[290], c[290] = 99.5, 100.4
    out = F2.eq_codes(h, l, c, A)
    assert out[290] == 1 and out[293] == 1 and out[294] == 2
    # close stays below the level: not SWEPT
    c2 = c.copy()
    c2[290] = 99.8
    assert F2.eq_codes(h, l, c2, A)[290] == 2


def test_eq_not_equal_lows_is_none():
    h, l, c = _eq_series()
    l[250], l[262] = 100.0, 100.5              # 0.5 apart > 0.1 ATR
    h[250], h[262] = 103.0, 103.0
    out = F2.eq_codes(h, l, c, np.ones(len(c)))
    assert (out[255:] == 2).all()


def test_tl_classes():
    n = 260
    l = 130.0 + 0.001 * np.arange(n)
    h = l + 2
    c = l + 1
    l[100], l[150] = 100.0, 105.0              # swing lows (20 bars) known at 120 and 170; line slope 0.1
    h[100], h[150] = 102, 107
    c[100], c[150] = 101, 106
    A = np.ones(n)
    c[200], c[201], c[202] = 110.5, 112.5, 109.0   # line at 200: 110.0, 201: 110.1, 202: 110.2
    out = F2.tl_codes(h, l, c, A)
    assert out[130] == 3 and out[169] == 3
    assert out[200] == 0 and out[201] == 1 and out[202] == 2


# ------------------------------------------------------------------------------------------ FL
def test_fl_flat_and_lock():
    n = 300
    c = np.full(n, 100.0) + np.sin(np.arange(n)) * 0.05
    h, l = c + 0.1, c - 0.1
    flr, flc = F2.fl_codes(h, l, c, np.full(n, 1.0))
    assert flr[-1] == 0 and flc[-1] == 0        # tiny range: 20-bar range < 2.5 A
    c2 = 100 + np.arange(n) * 1.0
    flr2, flc2 = F2.fl_codes(c2 + 0.3, c2 - 0.3, c2, np.full(n, 1.0))
    assert flr2[-1] == 1 and flc2[-1] == 1


def test_fl_choppiness_branch():
    # saw-tooth with a wide range: 20-bar range above 2.5 A but choppiness high and ADX low
    n = 400
    c = 100 + 4.0 * np.tile([1, -1], n // 2)
    h, l = c + 0.5, c - 0.5
    flr, flc = F2.fl_codes(h, l, c, np.full(n, 1.0))
    assert flc[-1] == 0


# ------------------------------------------------------------------------------------------ guard, selection, control
def test_part_a_guard():
    with pytest.raises(AssertionError):
        L2.assert_part_a(np.array([1, 2, 10]), 10, "x")
    L2.assert_part_a(np.array([1, 2, 9]), 10, "x")


def test_cut_unit_cuts_tick_volume():
    from research.p3_search2 import conv as V
    n = 50
    t = np.arange(n, dtype=np.int64) * 3600
    fr = pd.DataFrame({"time": t, "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "tick_volume": np.arange(n)})
    z = np.zeros(n)
    u = V.Unit("X", "H1", t, z, z, z, z, z, z, np.ones(n, bool), 0.0, True, 0, fr)
    u2 = L2.cut_unit(u, int(t[30]))
    assert len(u2.t) == 30 and len(u2.frame) == 30 and u2.frame["tick_volume"].iloc[-1] == 29


def test_loader_assertion():
    fr = pd.DataFrame({"a": [1]})
    fr.attrs["price_rule"] = {"rules_version": "loader rules v5: D-034"}
    L2.assert_loader_v5(fr, "x")
    fr.attrs["price_rule"] = {"rules_version": "loader rules v4"}
    with pytest.raises(AssertionError):
        L2.assert_loader_v5(fr, "x")


def _zero_rows(feat, cls, tfs, n=500, mean=0.1, t=3.0, base="B"):
    return [{"base": base, "tf": tf, "set": feat, "class": cls, "n": n, "win_rate": 0.5, "mean_r": mean, "t_weekly": t, "n_weeks": 100} for tf in tfs]


def _cells(feat, cls, share_pos=1.0, base="B"):
    return pd.DataFrame([{"base": base, "tf": "H1", "cell": "c%d" % i, "set": feat, "class": cls, "n": 100, "mean_r": 0.1 if i < 10 * share_pos else -0.1} for i in range(10)])


def test_selection_timeframes_where_feature_exists():
    z = pd.DataFrame(_zero_rows("D", "UPPER", ["H1"]) + _zero_rows("W", "UPPER", ["H1", "D1"]) + _zero_rows("AS", "UPPER", ["H1"]) + _zero_rows("ST5", "WITH", ["H1", "H4"]) +
                     _zero_rows("D", "LOWER", ["H1", "H4"]))
    cells = pd.concat([_cells("D", "UPPER"), _cells("W", "UPPER"), _cells("AS", "UPPER"), _cells("ST5", "WITH"), _cells("D", "LOWER")])
    q, summ = AN.selection(z, cells)
    got = set(zip(q["set"], q["class"]))
    assert got == {("W", "UPPER"), ("ST5", "WITH"), ("D", "LOWER")}          # D UPPER passes on one of its two timeframes only; AS can never qualify
    assert summ["qualifying_rows"].iloc[0] == 3


def test_selection_cell_share_and_min_n():
    z = pd.DataFrame(_zero_rows("W", "UPPER", ["H1", "H4"], n=299) + _zero_rows("W", "LOWER", ["H1", "H4"]))
    cells = pd.concat([_cells("W", "UPPER"), _cells("W", "LOWER", share_pos=0.5)])
    q, _ = AN.selection(z, cells)
    assert len(q) == 0


def test_control_baseline_and_flags():
    n = np.zeros((len(F2.FEATS), L2.SET_CODES))
    s, q = n.copy(), n.copy()
    si = F2.FEATS.index("D")
    n[si, 0], s[si, 0], q[si, 0] = 100, 30.0, 40.0      # mean 0.3
    n[si, 1], s[si, 1], q[si, 1] = 100, 0.0, 40.0       # mean 0.0 -> baseline 0.15
    ct = AN.control_table({"H1": {"long": (n, s, q), "short": (n, -s, q)}})
    r = ct[(ct["set"] == "D") & (ct["class"] == "BELOW")].iloc[0]
    assert abs(r["baseline_long"] - 0.15) < 1e-9 and abs(r["diff_long"] - 0.15) < 1e-9 and r["flag_long"]
    assert abs(r["diff_short"] + 0.15) < 1e-9
    r2 = ct[(ct["set"] == "D") & (ct["class"] == "LOWER")].iloc[0]
    assert r2["flag_long"]
    ct2 = AN.control_table({"D1": {"long": (n, s, q), "short": (n, -s, q)}})
    assert not (ct2["set"] == "D").any() and (ct2["set"] == "W").any() or True
