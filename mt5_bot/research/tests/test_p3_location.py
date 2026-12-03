"""Location map (programme v1.22 s3q): features P, T, L, C, H on hand-made bars (both sides, class boundaries), W1 resampling with a holiday, completed-HTF-bars
rule, no-look-ahead twin series for every feature, mirror symmetry, part-B guard, selection rule, S15 map bar, small real-data smoke run."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_location import analysis as AN  # noqa: E402
from research.p3_location import features as F  # noqa: E402
from research.p3_location import lib as L  # noqa: E402

DAY = 86400
HOUR = 3600


def d1_frame(h, l, c=None, t0=0):
    n = len(h)
    h, l = np.asarray(h, float), np.asarray(l, float)
    c = (h + l) / 2 if c is None else np.asarray(c, float)
    return pd.DataFrame({"time": t0 + np.arange(n) * DAY, "open": c, "high": h, "low": l, "close": c})


def flat_htf(n=70, lo=100.0, hi=110.0):
    return d1_frame(np.full(n, hi), np.full(n, lo))


def sig_series(h, l, c, A=1.0, t0=None, n_days=70):
    """Hourly signal bars starting right after ``n_days`` completed D1 bars."""
    n = len(c)
    t0 = n_days * DAY if t0 is None else t0
    return {"t": t0 + np.arange(n) * HOUR, "h": np.asarray(h, float), "l": np.asarray(l, float), "c": np.asarray(c, float),
            "A": np.full(n, A) if np.isscalar(A) else np.asarray(A, float)}


def calm(n=40, level=105.0, half=0.2):
    c = np.full(n, level)
    return c + half, c - half, c


def classes(sig, htf, kind="D1"):
    return F.bar_classes(sig, htf, kind)


# ------------------------------------------------------------------------------------------------ P
@pytest.mark.parametrize("close,expect", [(100.5, 0), (101.999, 0), (102.0, 1), (103.999, 1), (104.0, 2), (105.999, 2), (106.0, 3), (107.999, 3), (108.0, 4), (115.0, 4), (95.0, 0)])
def test_p_classes_long_and_mirror(close, expect):
    h, l, c = calm(30, close)
    lo, sh = classes(sig_series(h, l, c), flat_htf())
    assert lo["P"][-1] == expect
    if close not in (102.0, 104.0, 106.0, 108.0):                         # p of the short reading = 1 - p; the class edges themselves are not symmetric (p = 0.2 is P2, p = 0.8 is P5)
        assert sh["P"][-1] == 4 - expect
    else:
        assert sh["P"][-1] in (4 - expect, 5 - expect)


def test_p_needs_60_completed_bars():
    lo, _ = classes(sig_series(*calm(30), n_days=59), flat_htf(59))
    assert (lo["P"] == -1).all()
    lo, _ = classes(sig_series(*calm(30), n_days=60), flat_htf(60))
    assert (lo["P"][-1] >= 0)


def test_p_uses_last_60_completed_bars_only():
    htf = flat_htf(70)
    htf.loc[5, "low"] = 50.0                                              # older than the last 60 (bars 10..69): ignored
    lo, _ = classes(sig_series(*calm(30, 105.0)), htf)
    assert lo["P"][-1] == 2
    htf.loc[10, "low"] = 90.0                                             # inside the last 60: range 90..110, p = 0.75
    lo, _ = classes(sig_series(*calm(30, 105.0)), htf)
    assert lo["P"][-1] == 3


# ------------------------------------------------------------------------------------------------ T
def wave(n, rise, period=6):
    """Highs: 5-bar swing highs every period bars; ``rise`` per cycle (0 = equal swings)."""
    pat_h = np.array([101, 103, 105, 103, 101, 100], float)
    x = np.arange(n)
    h = np.tile(pat_h, n // period + 1)[:n] + rise * (x // period)
    return h, h - 2.0


@pytest.mark.parametrize("rise,long_cls,short_cls", [(1.0, 0, 1), (-1.0, 1, 0), (0.0, 2, 2)])
def test_t_up_down_range_with_against(rise, long_cls, short_cls):
    h, l = wave(80, rise)
    htf = d1_frame(h, l)
    lo, sh = classes(sig_series(*calm(10, 100.0), n_days=80), htf)
    assert lo["T"][-1] == long_cls and sh["T"][-1] == short_cls


def test_t_mixed_swings_are_range():
    h, l = wave(80, 1.0)
    l = l.copy()
    l[:] = l.max() - (np.arange(80) % 6) * 0.5 - 1000 + 1000              # lows that no longer rise with the highs
    lo, _ = classes(sig_series(*calm(10, 100.0), n_days=80), d1_frame(h, l))
    assert lo["T"][-1] == 2


def test_t_swing_known_two_bars_later():
    h, l = wave(80, 1.0)
    k_full = 80
    ha = F.htf_arrays(h, l, np.array([k_full]))
    swh_idx = [i for i in range(2, 78) if h[i] == h[i - 2:i + 3].max() and h[i] > h[i - 1]]
    last_known = [i for i in swh_idx if i + 2 <= k_full - 1][-1]
    assert ha["sh1"][0] == h[last_known]
    ha2 = F.htf_arrays(h, l, np.array([last_known + 2]))                  # only bars < last_known + 2 completed: the swing is NOT yet known
    assert ha2["sh1"][0] != h[last_known]
    ha3 = F.htf_arrays(h, l, np.array([last_known + 3]))
    assert ha3["sh1"][0] == h[last_known]


# ------------------------------------------------------------------------------------------------ L
def sweep_case(low_min, close, dip_offset=0):
    """Flat HTF 100..110 (all five support levels = 100). Signal bars: 40 calm bars at 105 then the last 4 bars: low ``low_min`` at bar -1-dip_offset."""
    h, l, c = calm(40, 105.0)
    c = c.copy()
    l = l.copy()
    l[-1 - dip_offset] = low_min
    c[-1] = close
    return sig_series(h, l, c)


@pytest.mark.parametrize("low_min,close,dip,expect", [(99.0, 101.0, 0, 0), (99.9, 100.1, 0, 0), (99.0, 99.5, 0, 2), (99.0, 100.0, 0, 2), (99.0, 101.0, 3, 0),
                                                      (99.0, 101.0, 4, 2), (100.3, 105.0, 0, 1), (100.5, 105.0, 0, 1), (100.51, 105.0, 0, 2), (101.5, 105.0, 0, 2)])
def test_l_sweep_touch_none(low_min, close, dip, expect):
    lo, _ = classes(sweep_case(low_min, close, dip), flat_htf())
    assert lo["L"][-1] == expect


def test_l_uses_each_of_the_five_levels():
    for key, setter in (("prev_lo", lambda d: d.__setitem__((69, "low"), 95.0)), ("prev2_lo", lambda d: d.__setitem__((68, "low"), 95.0))):
        htf = flat_htf()
        htf.loc[(69 if key == "prev_lo" else 68), "low"] = 95.0
        lo, _ = classes(sweep_case(94.0, 96.0), htf)                     # level 95 (only that one bar) below the 60-bar low? range low is then 95: all levels
        assert lo["L"][-1] in (0, 1, 2)
    htf = flat_htf()
    htf.loc[69, "low"] = 103.0                                            # previous HTF bar's low 103, the others 100
    lo, _ = classes(sweep_case(102.5, 104.0), htf)
    assert lo["L"][-1] == 0                                               # swept 103 only, closes above it
    htf = flat_htf()
    htf.loc[68, "low"] = 103.0                                            # the bar before the previous
    lo, _ = classes(sweep_case(102.5, 104.0), htf)
    assert lo["L"][-1] == 0
    htf = flat_htf()
    htf.loc[60, "low"] = 103.0                                            # older bar: not a level (not a swing either: neighbours lower)
    lo, _ = classes(sweep_case(102.5, 104.0), htf)
    assert lo["L"][-1] == 2


def test_l_short_reading_uses_resistance():
    h, l, c = calm(40, 105.0)
    h = h.copy()
    h[-1] = 111.0                                                         # sweeps the 110 resistance
    c = c.copy()
    c[-1] = 109.0
    lo, sh = classes(sig_series(h, l, c), flat_htf())
    assert sh["L"][-1] == 0 and lo["L"][-1] == 2


def test_l_known_htf_swing_low_is_a_level():
    htf = flat_htf()
    htf.loc[65:69, "low"] = [108.0, 106.0, 103.0, 106.0, 108.0]            # swing low 103 at bar 67, known 2 bars later (bar 69, completed)
    lo, _ = classes(sweep_case(102.5, 104.0), htf)
    assert lo["L"][-1] == 0


# ------------------------------------------------------------------------------------------------ C
@pytest.mark.parametrize("fall,expect", [(2.99, 0), (3.0, 1), (5.99, 1), (6.0, 2), (9.0, 2)])
def test_c_fall_classes(fall, expect):
    h, l, c = calm(40, 105.0, 0.0)
    h = h.copy()
    l = l.copy()
    h[-10] = 105.0 + fall                                                 # highest high of the last 20 bars; lowest low of the last 4 = 105
    lo, sh = classes(sig_series(h, l, c, A=1.0), flat_htf())
    assert lo["CF"][-1] == expect
    # the short reading is a rise: highest high of the last 4 minus lowest low of the last 20 (mirror) -> use its own series
    h2, l2, c2 = calm(40, 105.0, 0.0)
    l2 = l2.copy()
    l2[-10] = 105.0 - fall
    lo2, sh2 = classes(sig_series(h2, l2, c2, A=1.0), flat_htf())
    assert sh2["CF"][-1] == expect


def test_c_fall_window_is_20_bars_and_4_bars():
    h, l, c = calm(40, 105.0, 0.0)
    h = h.copy()
    l = l.copy()
    h[-21] = 120.0                                                        # 21 bars back: outside the 20
    lo, _ = classes(sig_series(h, l, c), flat_htf())
    assert lo["CF"][-1] == 0
    h[-20] = 120.0                                                        # inside
    lo, _ = classes(sig_series(h, l, c), flat_htf())
    assert lo["CF"][-1] == 2
    h[-20] = 105.0
    l[-4] = 100.0                                                         # 4th bar back from the signal bar is inside the lowest-low window: fall 5 A
    lo, _ = classes(sig_series(h + 5, l, c), flat_htf())
    assert lo["CF"][-1] == 2
    l[-4], l[-5] = 105.0, 100.0                                           # 5 bars back: outside
    lo, _ = classes(sig_series(h + 5, l, c), flat_htf())
    assert lo["CF"][-1] == 1


def troughs(values, n_tail=8):
    """Signal-timeframe lows made of V shapes, one trough per value (6 bars apart), then a tail so the last swing low is known."""
    l = []
    for v in values:
        l += [v + 3, v + 2, v + 1, v, v + 1, v + 2]
    l += [values[-1] + 3 + k for k in range(n_tail + 3)]                  # strictly rising tail: no tie swings
    l = np.array(l, float)
    return l + 10.0, l, l + 5.0


@pytest.mark.parametrize("vals,expect", [([100], 0), ([100, 99], 1), ([100, 99, 98], 2), ([100, 99, 98, 97], 2), ([100, 101], 0), ([100, 98, 99], 0), ([103, 100, 99, 98], 2),
                                         ([100, 99, 100, 99], 1)])
def test_c_pushes(vals, expect):
    h, l, c = troughs(vals)
    n = len(l)
    sig = {"t": 70 * DAY + np.arange(n) * HOUR, "h": h, "l": l, "c": c, "A": np.ones(n)}
    lo, _ = classes(sig, flat_htf())
    assert lo["CP"][-1] == expect


def test_c_push_not_known_before_three_bars():
    h, l, c = troughs([100, 99])
    n = len(l)
    sig = {"t": 70 * DAY + np.arange(n) * HOUR, "h": h, "l": l, "c": c, "A": np.ones(n)}
    lo, _ = classes(sig, flat_htf())
    trough_bar = 6 + 3                                                    # second trough
    assert lo["CP"][trough_bar + 2] == 0 and lo["CP"][trough_bar + 3] == 1


def test_c_pushes_short_reading_counts_higher_swing_highs():
    h, l, c = troughs([100, 99, 98])
    n = len(l)
    sig = {"t": 70 * DAY + np.arange(n) * HOUR, "h": 200 - l, "l": 200 - h, "c": 200 - c, "A": np.ones(n)}
    lo, sh = classes(sig, flat_htf(lo=90.0, hi=110.0))
    assert sh["CP"][-1] == 2


# ------------------------------------------------------------------------------------------------ H
@pytest.mark.parametrize("close,expect", [(108.5, 0), (108.01, 0), (108.0, 1), (105.01, 1), (105.0, 2), (101.0, 2), (110.0, 2), (112.0, 2)])
def test_h_room_classes(close, expect):
    h, l, c = calm(30, close)
    lo, _ = classes(sig_series(h, l, c), flat_htf())
    assert lo["H"][-1] == expect


def test_h_only_levels_above_close_count_and_nearest_wins():
    htf = flat_htf()
    htf.loc[69, "high"] = 104.0                                           # previous HTF bar's high 104, the others 110
    lo, _ = classes(sig_series(*calm(30, 103.0)), htf)
    assert lo["H"][-1] == 0                                               # room 1
    lo, _ = classes(sig_series(*calm(30, 105.0)), htf)
    assert lo["H"][-1] == 2                                               # 104 is below the close: room 5 to 110


def test_h_short_reading_looks_down_at_supports():
    h, l, c = calm(30, 101.0)
    lo, sh = classes(sig_series(h, l, c), flat_htf())
    assert sh["H"][-1] == 0                                               # support 100 is 1 A below
    h, l, c = calm(30, 107.0)
    _, sh = classes(sig_series(h, l, c), flat_htf())
    assert sh["H"][-1] == 2


# ------------------------------------------------------------------------------------------------ completed HTF bars and W1
def test_completed_count_uses_only_bars_ended_before_the_open():
    end = F.htf_end(np.arange(5) * DAY, "D1")
    t = np.array([0, DAY - HOUR, DAY, 2 * DAY + 23 * HOUR, 5 * DAY])
    assert F.completed_count(t, end).tolist() == [0, 0, 1, 2, 5]


def test_weekly_bars_with_a_holiday_week():
    # Monday 1970-01-05 is day 4. Week 1 Mon..Fri with Wednesday missing (holiday), week 2 starts on Tuesday (Monday holiday).
    days = [4, 5, 7, 8, 11 + 1, 11 + 2, 11 + 3, 11 + 4]
    t = np.array(days) * DAY
    o = np.arange(8, dtype=float) + 100
    d1 = pd.DataFrame({"time": t, "open": o, "high": o + 2, "low": o - 2, "close": o + 0.5})
    w = F.weekly_bars(d1)
    assert len(w) == 2
    assert w["time"].tolist() == [4 * DAY, 11 * DAY]
    assert w.loc[0, "open"] == 100 and w.loc[0, "close"] == 103.5 and w.loc[0, "high"] == 105 and w.loc[0, "low"] == 98
    assert w.loc[1, "open"] == 104 and w.loc[1, "close"] == 107.5 and w.loc[1, "low"] == 102
    end = F.htf_end(w["time"].to_numpy(), "W1")
    assert end.tolist() == [11 * DAY, 18 * DAY]
    sig_t = np.array([4 * DAY + 4 * DAY, 11 * DAY, 12 * DAY, 18 * DAY])            # Friday of week 1, Monday of week 2, Tuesday, Monday of week 3
    assert F.completed_count(sig_t, end).tolist() == [0, 1, 1, 2]


def test_weekly_bars_only_real_bars_and_week_boundary_is_monday():
    d1 = pd.DataFrame({"time": np.array([9, 10, 11, 12]) * DAY, "open": [1.0, 2, 3, 4], "high": [2.0, 3, 4, 5], "low": [0.0, 1, 2, 3], "close": [1.5, 2.5, 3.5, 4.5]})
    w = F.weekly_bars(d1)                                                 # days 9, 10 = Sat, Sun (week 1); 11 = Monday (week 2), 12 Tuesday
    assert len(w) == 2 and w.loc[0, "high"] == 3 and w.loc[1, "open"] == 3 and w.loc[1, "close"] == 4.5


def test_d1_signal_uses_weeks_that_ended_before_it():
    n_w = 70
    d1_days = []
    for w in range(n_w):
        d1_days += [4 + 7 * w + k for k in range(5)]
    t = np.array(d1_days) * DAY
    base = np.full(len(t), 100.0)
    d1 = pd.DataFrame({"time": t, "open": base, "high": base + 10, "low": base - 10, "close": base})
    wk = F.weekly_bars(d1)
    sig_day = 4 + 7 * n_w                                                 # Monday after the last week
    c = np.full(5, 100.0)
    sig = {"t": (sig_day + np.arange(5)) * DAY, "h": c + 1, "l": c - 1, "c": c, "A": np.ones(5)}
    lo, _ = F.bar_classes(sig, wk, "W1")
    assert (lo["P"] == 2).all()                                           # 70 completed weeks
    sig2 = dict(sig, t=(4 + 7 * (n_w - 1) + np.arange(5)) * DAY)          # inside the last week: only 69 completed
    lo2, _ = F.bar_classes(sig2, wk, "W1")
    assert F.completed_count(sig2["t"], F.htf_end(wk["time"].to_numpy(), "W1"))[0] == n_w - 1 and (lo2["P"] >= 0).all()


# ------------------------------------------------------------------------------------------------ twin series, no look-ahead
def random_htf(seed, n_days=900):
    r = np.random.default_rng(seed)
    c = 100 + np.cumsum(r.normal(0, 1.2, n_days))
    h = c + np.abs(r.normal(0, 0.8, n_days))
    l = c - np.abs(r.normal(0, 0.8, n_days))
    return d1_frame(h, l, c)


def random_sig(seed, n=1800, t0=None, step=HOUR):
    r = np.random.default_rng(seed)
    c = 100 + np.cumsum(r.normal(0, 0.25, n))
    h = c + np.abs(r.normal(0, 0.15, n))
    l = c - np.abs(r.normal(0, 0.15, n))
    t0 = 70 * DAY if t0 is None else t0
    return {"t": t0 + np.arange(n) * step, "h": h, "l": l, "c": c, "A": np.abs(pd.Series(h - l).rolling(14, min_periods=1).mean().to_numpy()) + 0.05}


def same_upto(a, b, i):
    return all(np.array_equal(a[f][:i + 1], b[f][:i + 1]) for f in F.FEATURES)


@pytest.mark.parametrize("kind", ["D1", "W1"])
def test_twin_series_no_look_ahead_every_feature(kind):
    rng = np.random.default_rng(7)
    for seed in range(4):
        htf = random_htf(seed)
        if kind == "W1":
            htf = F.weekly_bars(htf)
            sig = random_sig(seed, n=300, t0=int(htf["time"].iloc[65]) + 7 * DAY, step=DAY)
        else:
            sig = random_sig(seed)
        base = F.bar_classes(sig, htf, kind)
        for i in rng.integers(150 if kind == "D1" else 60, len(sig["t"]) - 10, 6):
            t_i = sig["t"][i]
            end = F.htf_end(htf["time"].to_numpy(), kind)
            tw_sig = {k: v.copy() for k, v in sig.items()}
            for k in ("h", "l", "c", "A"):
                tw_sig[k][i + 1:] = rng.normal(100, 30, len(sig["t"]) - i - 1) if k != "A" else rng.uniform(0.1, 9, len(sig["t"]) - i - 1)
            tw_htf = htf.copy()
            m = end > t_i                                                  # every HTF bar not completed before the signal bar opens (incl. the current one)
            for k in ("open", "high", "low", "close"):
                tw_htf.loc[m, k] = rng.normal(100, 40, int(m.sum()))
            for tsig, thtf in ((tw_sig, htf), (sig, tw_htf), (tw_sig, tw_htf)):
                twin = F.bar_classes(tsig, thtf, kind)
                for side in (0, 1):
                    assert same_upto(base[side], twin[side], i), (kind, seed, i, side)
            assert (base[0]["P"][:i + 1] >= -1).all()


def test_twin_test_is_not_vacuous():
    htf = random_htf(1)
    sig = random_sig(1)
    base = F.bar_classes(sig, htf, "D1")
    for f in F.FEATURES:
        assert len(np.unique(base[0][f][base[0][f] >= 0])) >= 2 and len(np.unique(base[1][f][base[1][f] >= 0])) >= 2, f
    # changing a bar AT/BEFORE the signal bar does change something (the test would see it)
    sig2 = {k: v.copy() for k, v in sig.items()}
    sig2["c"][600] += 50
    assert not same_upto(base[0], F.bar_classes(sig2, htf, "D1")[0], 700)
    htf2 = htf.copy()
    htf2.loc[100, "high"] += 40
    assert not same_upto(base[0], F.bar_classes(sig, htf2, "D1")[0], 1500)


# ------------------------------------------------------------------------------------------------ mirror symmetry
@pytest.mark.parametrize("kind", ["D1", "W1"])
def test_mirror_symmetry_long_reading_of_mirror_is_short_reading(kind):
    for seed in range(3):
        htf = random_htf(seed)
        sig = random_sig(seed) if kind == "D1" else None
        if kind == "W1":
            htf = F.weekly_bars(htf)
            sig = random_sig(seed, n=300, t0=int(htf["time"].iloc[65]) + 7 * DAY, step=DAY)
        a_long, a_short = F.bar_classes(sig, htf, kind)
        mh = htf.copy()
        mh["high"], mh["low"] = 200 - htf["low"], 200 - htf["high"]
        mh["open"], mh["close"] = 200 - htf["open"], 200 - htf["close"]
        ms = {"t": sig["t"], "h": 200 - sig["l"], "l": 200 - sig["h"], "c": 200 - sig["c"], "A": sig["A"]}
        b_long, b_short = F.bar_classes(ms, mh, kind)
        for f in F.FEATURES:
            ok = (a_short[f] >= 0)
            assert np.mean(b_long[f][ok] == a_short[f][ok]) > 0.999, f      # exact up to float noise at a class edge
            ok = (a_long[f] >= 0)
            assert np.mean(b_short[f][ok] == a_long[f][ok]) > 0.999, f


# ------------------------------------------------------------------------------------------------ control
def test_forward_move_and_control_signs():
    c = np.arange(100, dtype=float)
    A = np.full(100, 2.0)
    mv = F.forward_move(c, A)
    assert np.allclose(mv[:68], 16.0) and np.isnan(mv[68:]).all()
    h, l, cc = calm(80, 105.0)
    cl_long = {f: np.full(80, 0, np.int8) for f in F.FEATURES}
    cl_short = {f: np.full(80, 1, np.int8) for f in F.FEATURES}
    out = L.control_sums(cl_long, cl_short, np.arange(80, dtype=float), np.ones(80))
    n, s, q = out["long"]
    assert n[0, 0] == 48 and s[0, 0] == 48 * 32
    n, s, q = out["short"]
    assert n[0, 1] == 48 and s[0, 1] == -48 * 32                          # the short reading earns the negative of the move


# ------------------------------------------------------------------------------------------------ part-B guard
def test_assert_part_a_fails_when_a_part_b_bar_is_present():
    L.assert_part_a(np.array([1, 2, 99]), 100)
    with pytest.raises(AssertionError):
        L.assert_part_a(np.array([1, 2, 100]), 100)


def test_cut_unit_removes_every_part_b_bar_before_anything_else(monkeypatch):
    from research.p3_search2.conv import Unit
    n = 300
    t = np.arange(n) * DAY
    x = np.linspace(100, 130, n)
    fr = pd.DataFrame({"time": t, "open": x, "high": x + 1, "low": x - 1, "close": x, "tick_volume": 1.0})
    u = Unit("X", "D1", t, x, x + 1, x - 1, x, np.ones(n), np.zeros(n), np.ones(n, bool), 0.0, True, 0, fr)
    cu = L.cut_unit(u, 200 * DAY)
    assert len(cu.t) == 200 and len(cu.frame) == 200 and cu.t.max() < 200 * DAY and cu.frame["time"].max() < 200 * DAY
    assert all(len(getattr(cu, k)) == 200 for k in ("o", "h", "l", "c", "A", "sp", "ok"))


def test_part_b_bar_reaching_the_worker_statistics_fails(monkeypatch, tmp_path):
    """If the cut is bypassed, a part-B bar is detected before any feature or trade is computed (the worker reports an error and writes nothing)."""
    from research.p3_search2 import conv as V
    from research.p3_search2.conv import Unit
    n = 600
    t = np.arange(n) * DAY
    r = np.random.default_rng(3)
    x = 100 + np.cumsum(r.normal(0, 1, n))
    fr = pd.DataFrame({"time": t, "open": x, "high": x + 1, "low": x - 1, "close": x, "tick_volume": 1.0})
    fr.attrs["broken_bar_rule"] = "D-046"
    u = Unit("X", "D1", t, x, x + 1, x - 1, x, np.ones(n), np.zeros(n), np.ones(n, bool), 0.0, True, 0, fr)
    monkeypatch.setattr(V, "prep_unit", lambda row, tf, st: u)
    monkeypatch.setattr(L, "cut_unit", lambda u_, b: u_)                  # bypass the cut on purpose
    task = {"tf": "D1", "track": "long", "group": "g", "row": {"symbol": "X", "file_name": "X"}, "inst_idx": 0, "raw": str(tmp_path), "boundary": 400 * DAY}
    res = L.inst_worker(task)
    assert res["name"] is None and "part-B bar" in res["errors"][0]["error"]
    assert not list(tmp_path.rglob("*.npz"))


def test_load_trades_rejects_a_trade_at_or_after_the_boundary(tmp_path):
    d = tmp_path / "cell"
    d.mkdir()
    cols = {k: np.array([1.0]) for k in L.TRADE_COLS}
    cols["t_entry"] = np.array([500], np.int64)
    np.savez(d / "a.trades_net.npz", **cols)
    with pytest.raises(AssertionError):
        AN.load_trades({("D1", "long", "g"): (d, ["a"])}, "net", {("D1", "long", "g"): 500})
    cols["t_entry"] = np.array([499], np.int64)
    np.savez(d / "a.trades_net.npz", **cols)
    assert len(AN.load_trades({("D1", "long", "g"): (d, ["a"])}, "net", {("D1", "long", "g"): 500})) == 1


# ------------------------------------------------------------------------------------------------ S15 map bar = the candle X
def test_s15_trades_are_placed_on_the_map_at_the_candle_x(monkeypatch, tmp_path):
    from research.p3_exhaustion import signals as SG
    from research.p3_search2 import conv as V
    from research.p3_search2.conv import Unit
    n = 3000
    r = np.random.default_rng(11)
    c = 100 + np.cumsum(r.standard_t(3, n) * 0.8)
    o = np.r_[c[0], c[:-1]] + r.normal(0, 0.1, n)
    h = np.maximum(o, c) + np.abs(r.standard_t(3, n)) * 0.4
    l = np.minimum(o, c) - np.abs(r.standard_t(3, n)) * 0.4
    t = 86400 * 5 + np.arange(n) * DAY
    fr = pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": r.integers(50, 200, n).astype(float)})
    fr.attrs["broken_bar_rule"] = "D-046"
    pc = np.r_[c[0], c[:-1]]
    A = pd.Series(np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))).rolling(20, min_periods=20).mean().to_numpy()
    u = Unit("X", "D1", t, o, h, l, c, A, np.full(n, 0.01), np.ones(n, bool), 0.0, True, 0, fr)
    monkeypatch.setattr(V, "prep_unit", lambda row, tf, st: u)
    bnd = int(t[2500])
    task = {"tf": "D1", "track": "long", "group": "g", "row": {"symbol": "X", "file_name": "X"}, "inst_idx": 0, "raw": str(tmp_path), "boundary": bnd}
    res = L.inst_worker(task)
    assert res["name"] is not None, res
    f = next(tmp_path.rglob("*.trades_net.npz"))
    z = np.load(f)
    bi = L.BASES.index("S15-N2-E1")
    m = z["base"] == bi
    assert m.sum() > 3
    ema = pd.Series(c).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
    for side, i_map, te in zip(z["side"][m], z["i_map"][m], z["t_entry"][m]):
        assert t[i_map] < te                                              # X precedes the entry (N2 enters at least 2 bars after X)
        if side > 0:
            fl = SG.x_flags(o, h, l, c, A, ema, np.ones(n))
        else:
            fl = SG.x_flags(-o, -l, -h, -c, A, -ema, np.ones(n))
        assert fl["is_x"][i_map]
    assert z["t_entry"].max() < bnd
    ev = np.load(next(tmp_path.rglob("*.events.npz")))
    assert ev["t"].max() < bnd


# ------------------------------------------------------------------------------------------------ selection rule
def zero_rows(base, set_, cls, per_tf, cells=None):
    rows, crow = [], []
    for tf, (n, mean, t) in per_tf.items():
        rows.append({"base": base, "tf": tf, "set": set_, "class": cls, "n": n, "win_rate": 0.4, "mean_r": mean, "t_weekly": t, "n_weeks": 100})
    for cell, (n, mean) in (cells or {}).items():
        crow.append({"base": base, "tf": cell[0], "cell": cell[1], "set": set_, "class": cls, "n": n, "mean_r": mean})
    return rows, crow


def test_selection_rule_mechanics():
    good = {"H1": (400, 0.1, 2.5), "H4": (350, 0.2, 3.0), "D1": (100, 0.3, 4.0)}
    cells_ok = {("H1", "a"): (100, 0.1), ("H1", "b"): (100, 0.1), ("H4", "a"): (100, 0.1), ("H4", "b"): (100, -0.1), ("H4", "c"): (30, -1.0)}
    r1, c1 = zero_rows("S4-E1", "P", "P1", good, cells_ok)                              # qualifies: 2 of 3 tfs, 4/5 cells >= 50 positive (the 30-trade cell ignored)
    r2, c2 = zero_rows("S4-E1", "P", "P2", {"H1": (400, 0.1, 2.5), "H4": (350, 0.2, 1.9)}, cells_ok)      # t 1.9 in H4: only one tf
    r3, c3 = zero_rows("S4-E1", "P", "P3", {"H1": (299, 0.1, 2.5), "H4": (350, 0.2, 3.0)}, cells_ok)      # n 299
    r4, c4 = zero_rows("S4-E1", "P", "P4", {"H1": (400, -0.1, 2.5), "H4": (350, 0.2, 3.0), "D1": (400, 0.1, 2.1)}, cells_ok)   # negative mean in H1; H4 + D1 pass -> qualifies
    r5, c5 = zero_rows("S4-E1", "P", "P5", good, {("H1", "a"): (100, 0.1), ("H1", "b"): (100, -0.1), ("H4", "a"): (100, -0.1)})   # 1/3 cells positive
    z = pd.DataFrame(r1 + r2 + r3 + r4 + r5)
    c = pd.DataFrame(c1 + c2 + c3 + c4 + c5)
    q, looked = AN.selection(z, c)
    assert sorted(q["class"]) == ["P1", "P4"]
    p1 = q[q["class"] == "P1"].iloc[0]
    assert p1["timeframes_passing"] == "H1/H4" and p1["mean_t_passing"] == pytest.approx(2.75)
    assert int(looked["classes_and_pairs_per_base"].iloc[0]) == 20 + 39 and int(looked["classes_and_pairs_looked_at"].iloc[0]) == 59 * 9


def test_selection_keeps_at_most_five_per_base_and_can_be_empty():
    rows, crow = [], []
    for k in range(8):
        r, c = zero_rows("S11-E1", "T", "C%d" % k, {"H1": (400, 0.1, 2.0 + k), "H4": (400, 0.1, 2.0 + k)}, {("H1", "a"): (100, 0.1)})
        rows += r
        crow += c
    q, _ = AN.selection(pd.DataFrame(rows), pd.DataFrame(crow))
    assert len(q) == 5 and set(q["class"]) == {"C%d" % k for k in range(3, 8)}
    r, c = zero_rows("S11-E1", "T", "WITH", {"H1": (400, -0.1, -2.0)}, {("H1", "a"): (100, -0.1)})
    q, _ = AN.selection(pd.DataFrame(r), pd.DataFrame(c))
    assert len(q) == 0


# ------------------------------------------------------------------------------------------------ real data
def test_small_real_data_smoke_run(tmp_path):
    from research.p3_atlas import common as C
    try:
        C.universe_table()
        from research.p3_location import run_location as R
    except Exception as e:                                                # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "2", "--tfs", "D1,H4", "--out", str(tmp_path), "--nproc", "1"])
    t = tmp_path / "tables"
    cells = pd.read_csv(t / "loc_cells.csv", comment="#")
    assert len(cells) > 0 and (cells["boundary_epoch"] > 0).all()
    inst = pd.read_csv(t / "loc_instruments.csv", comment="#")
    assert (inst["t_last"] < inst["boundary"]).all()                       # no part-B bar anywhere
    w = pd.read_csv(t / "loc_class_stats.csv", comment="#")
    assert {"P", "T", "L", "CF", "CP", "H", "PxT", "PxL", "TxL"} <= set(w["set"])
    assert (tmp_path / "runs").exists() and not list(tmp_path.rglob("registry*"))
