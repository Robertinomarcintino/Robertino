"""Context setups and grades (programme v1.18 s3n): S14 conditions, K1-K6, grade partition, one-position handling, no look-ahead.
Hand-made bars only, except the last test (small real-data run, skipped without the export)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_context import context as X  # noqa: E402
from research.p3_context import lib as L  # noqa: E402
from research.p3_context import s14 as S14  # noqa: E402
from research.p3_setups import signals as SS  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from research.p3_windows import windows as W  # noqa: E402


# ----------------------------------------------------------------------------------------------- S14
def short_case(n=61):
    """EMA50 = EMA200 = 100 flat, A = 1; closes 100 except 99.6 on the 3 bars before the signal bar i = n-1 (99.4, high 99.95, low 99.3)."""
    c = np.full(n, 100.0)
    c[n - 4:n - 1] = 99.6
    c[n - 1] = 99.4
    h, l = c + 0.5, c - 0.5
    h[n - 1], l[n - 1] = 99.95, 99.3
    return dict(h=h, l=l, c=c, A=np.ones(n), e50=np.full(n, 100.0), e200=np.full(n, 100.0))


def flags(**kw):
    d = short_case()
    d.update({k: np.asarray(v) for k, v in kw.items()})
    return S14.conditions_short(d["h"], d["l"], d["c"], d["A"], d["e50"], d["e200"])


def test_s14_fires_on_the_full_pattern_and_only_there():
    r = flags()
    assert r["flag"][-1] and r["flag"].sum() == 1
    assert r["stop"][-1] == pytest.approx(99.95 + 0.25)


def test_s14_cluster_must_be_flat():
    n = 61
    assert not flags(e200=np.full(n, 101.0))["flag"][-1]                       # EMA50 - EMA200 = 1 A > 0.5 A
    assert not flags(e50=100.0 + 0.04 * np.arange(n), e200=100.0 + 0.04 * np.arange(n))["flag"][-1]    # EMAs 20 bars ago 0.8 A away
    e200 = np.full(n, 100.0)
    e200[-1] = 100.3                                                           # EMA200 moved 0.3 A in 20 bars (limit 0.25) and gap 0.3 <= 0.5
    assert not flags(e200=e200)["flag"][-1]
    e200[-1] = 100.2                                                           # 0.2 A: allowed
    assert flags(e200=e200)["flag"][-1]


def test_s14_price_must_be_with_the_lines_and_just_below():
    n = 61
    c = short_case()["c"].copy()
    c[n - 21:n - 4] = 95.0                                                     # 17 of the previous 20 closes far away: only 3 within 1.5 A
    assert not flags(c=c, l=c - 0.5, h=np.maximum(c + 0.5, short_case()["h"]))["flag"][-1]
    c = short_case()["c"].copy()
    c[n - 21:n - 11] = 95.0                                                    # exactly 10 of the 20 still near: allowed
    d = short_case()
    h = d["h"].copy()
    h[:n - 1] = c[:n - 1] + 0.5
    l = c - 0.5
    l[n - 1] = d["l"][n - 1]
    assert flags(c=c, h=h, l=l)["flag"][-1]
    c[n - 21:n - 10] = 95.0                                                    # 9 near: not allowed
    h[:n - 1] = c[:n - 1] + 0.5
    l[:n - 1] = c[:n - 1] - 0.5
    assert not flags(c=c, h=h, l=l)["flag"][-1]
    c = short_case()["c"].copy()
    c[n - 2] = 100.1                                                           # one of the previous 3 closes above the EMAs
    h = c + 0.5
    h[n - 1] = 99.95
    l = c - 0.5
    l[n - 1] = 99.3
    assert not flags(c=c, h=h, l=l)["flag"][-1]


def test_s14_retest_must_reach_the_cluster_but_not_exceed_it():
    d = short_case()
    h = d["h"].copy()
    h[-1] = 99.89
    assert not flags(h=h)["flag"][-1]                                          # stops 0.11 A short of the lower EMA: -0.1 A tolerance
    h[-1] = 99.95
    assert flags(h=h)["flag"][-1]                                              # reaches (>= 99.9)
    h[-1] = 100.45
    assert flags(h=h)["flag"][-1]                                              # exceeds the upper EMA by 0.45 A: allowed
    h[-1] = 100.55
    assert not flags(h=h)["flag"][-1]                                          # by 0.55 A: not allowed


def test_s14_rejection_close_below_both_emas_in_lower_half():
    d = short_case()
    c, h, l = d["c"].copy(), d["h"].copy(), d["l"].copy()
    c[-1] = 99.7                                                               # mid = 99.625: close in the upper half
    assert not flags(c=c)["flag"][-1]
    c[-1] = 99.625                                                             # on the midpoint: lower half includes it
    assert flags(c=c)["flag"][-1]
    h[-1], c[-1] = 100.3, 100.2                                                # closes above both EMAs: no rejection (mid 99.8 too)
    assert not flags(c=c, h=h)["flag"][-1]


def frame_from(c, spread=0.5, t0=1_577_836_800, step=3600, vol=100):
    c = np.asarray(c, float)
    n = len(c)
    o = np.concatenate(([c[0]], c[:-1]))
    return pd.DataFrame({"time": t0 + step * np.arange(n), "open": o, "high": np.maximum(o, c) + spread, "low": np.minimum(o, c) - spread,
                         "close": c, "tick_volume": np.full(n, float(vol))})


def s14_frame():
    c = np.full(304, 100.0)
    c[300:303] = 99.6
    c[303] = 99.4
    f = frame_from(c, spread=0.5)
    f.loc[303, ["open", "high", "low"]] = [99.7, 99.95, 99.3]
    return f


def test_s14_build_short_and_mirrored_long():
    f = s14_frame()
    s = S14.build(f, "H1")
    assert list(s["i_sig"]) == [303] and list(s["side"]) == [-1] and s["entry_type"].iloc[0] == "market"
    assert s["stop_price"].iloc[0] == pytest.approx(99.95 + 0.25 * s["A"].iloc[0])
    m = f.copy()
    m["open"], m["close"] = 200 - f["open"], 200 - f["close"]
    m["high"], m["low"] = 200 - f["low"], 200 - f["high"]
    sl = S14.build(m, "H1")
    assert list(sl["i_sig"]) == [303] and list(sl["side"]) == [1]
    assert sl["stop_price"].iloc[0] == pytest.approx(200 - s["stop_price"].iloc[0], abs=1e-9)
    assert sl["A"].iloc[0] == pytest.approx(s["A"].iloc[0])


def test_s14_signal_uses_only_bars_up_to_the_signal_bar():
    f = s14_frame()
    rng = np.random.default_rng(1)
    g = pd.concat([f, frame_from(100 + rng.normal(0, 1, 50).cumsum(), t0=int(f["time"].iloc[-1]) + 3600)], ignore_index=True)
    g.loc[len(f):, "tick_volume"] = 7.0
    assert 303 in list(S14.build(g, "H1")["i_sig"])
    assert list(S14.build(g.iloc[:304], "H1")["i_sig"]) == [303]


# ----------------------------------------------------------------------------------------------- K1-K6
def test_k2_volume_threshold_and_preceding_bars_only():
    v = np.full(40, 100.0)
    v[30] = 149.0
    assert not X.k2_volume(v)[30]                                              # 149 < 150 = 1.5 x 100
    v[30] = 150.0
    assert X.k2_volume(v)[30]                                                  # 150 >= 1.5 x mean of the 20 bars before
    assert not X.k2_volume(v)[:20].any()                                                    # fewer than 20 preceding bars
    v2 = np.zeros(40)
    assert not X.k2_volume(v2).any()                                           # zero mean: False
    v3 = np.full(40, 100.0)
    v3[35] = 1e9
    assert X.k2_volume(v3)[35]
    assert not X.k2_volume(v3)[36]                                             # the spike is part of bar 36's mean, 100 < 1.5 x mean


def test_k6_median_of_a():
    A = np.full(150, 1.0)
    A[120] = 0.99
    A[121] = 1.0
    A[122] = 1.01
    k = X.k6_moving(A)
    assert not k[:99].any()
    assert not k[120] and k[121] and k[122]
    A2 = np.full(150, np.nan)
    assert not X.k6_moving(A2).any()


def test_k4_hours_in_utc_across_the_us_summer_switch():
    ts = lambda s: int(pd.Timestamp(s).value // 10 ** 9)                       # noqa: E731
    # US summer time 2021-07-01: server = UTC+3
    assert X.k4_hours([ts("2021-07-01 10:00")])[0] and not X.k4_hours([ts("2021-07-01 09:59")])[0]
    assert X.k4_hours([ts("2021-07-01 20:59")])[0] and not X.k4_hours([ts("2021-07-01 21:00")])[0]
    # winter 2021-01-05: server = UTC+2
    assert X.k4_hours([ts("2021-01-05 09:00")])[0] and not X.k4_hours([ts("2021-01-05 08:59")])[0]
    assert X.k4_hours([ts("2021-01-05 19:59")])[0] and not X.k4_hours([ts("2021-01-05 20:00")])[0]
    # the window of this module agrees with the function of the time-window module
    t = ts("2021-03-10 12:00") + 3600 * np.arange(0, 24 * 40)
    m = W.utc_minute_of_day(t)
    assert (X.k4_hours(t) == ((m >= 420) & (m < 1080))).all()


def test_k3_sweep_in_the_previous_10_bars_same_side_only():
    s4 = pd.DataFrame({"i_sig": [50, 80], "side": [1, -1]})
    f = X.sweep_recent(100, s4, 1)
    assert not f[50] and f[51] and f[60] and not f[61] and not f[49]
    assert not X.sweep_recent(100, s4, -1)[55] and X.sweep_recent(100, s4, -1)[85]
    assert not X.sweep_recent(10, s4.iloc[0:0], 1).any()


def test_k5_room_long_and_short_levels_and_floor():
    k5 = lambda side, close, stop, A, pdh, pdl, sh, sl: bool(X.k5_room(np.array([side]), [close], [stop], [A], [pdh], [pdl], [sh], [sl])[0])  # noqa: E731
    nan = np.nan
    assert not k5(1, 100, 99, 1, 101.5, nan, nan, nan)                          # previous day high 1.5 R away
    assert k5(1, 100, 99, 1, 102.0, nan, nan, nan)                              # exactly 2 R
    assert not k5(1, 100, 99, 1, 105.0, nan, 101.0, nan)                        # the nearer of the two levels counts
    assert k5(1, 100, 99, 1, 105.0, nan, 99.0, nan)                             # a swing high below the close is no level above it
    assert k5(1, 100, 99, 1, nan, nan, nan, nan)                                # nothing known above: room
    assert not k5(1, 100, 99.9, 1, 100.9, nan, nan, nan)                        # R floored to 0.5 A = 0.5: 2 R = 1.0 > 0.9
    assert k5(1, 100, 99.9, 1, 101.2, nan, nan, nan)
    # short side is the mirror
    assert not k5(-1, 100, 101, 1, nan, 98.5, nan, nan)
    assert k5(-1, 100, 101, 1, nan, 98.0, nan, nan)
    assert not k5(-1, 100, 101, 1, nan, 90.0, nan, 99.0)
    assert k5(-1, 100, 101, 1, nan, 90.0, nan, 101.0)


def test_k5_uses_only_swings_known_at_the_signal_bar_and_previous_day():
    n = 30
    h = 100.0 - 0.1 * np.abs(np.arange(n) - 10)                                # a single peak (swing high) at bar 10, known at the close of bar 13
    l = h - 1.0
    swh, swl = X.known_swings(h, l)
    assert np.isnan(swh[12]) and swh[13] == 100.0
    t = 1_577_836_800 + 3600 * np.arange(72)
    hh = np.full(72, 100.0)
    hh[30] = 110.0                                                             # day 2 (bars 24-47)
    pdh, pdl = X.prev_day_levels(t, hh, np.full(72, 99.0))
    assert np.isnan(pdh[10]) and pdh[30] == 100.0
    assert pdh[50] == 110.0                                                    # day 3 sees the high of day 2


def test_grade_boundaries_and_partition():
    g = np.arange(0, 7)
    assert list(X.grade_of(g)) == ["C", "C", "C", "B", "A", "A+", "A+"]
    rng = np.random.default_rng(3)
    f = frame_from(100 + rng.normal(0, 1, 3000).cumsum() * 0.3)
    sig = SS.build(f, "H1", "S4")
    a = X.annotate(f, sig, sig)
    assert len(a) > 50
    assert (a["g"] == a[list(X.KS)].sum(axis=1)).all()
    masks = np.array([L.subset_mask(a, s) for s in L.GRADES])
    assert (masks.sum(axis=0) == 1).all()                                       # C + B + A + A+ = all signals, each signal in exactly one
    assert sum(int(m.sum()) for m in masks) == len(a)
    for k in X.KS:
        assert (L.subset_mask(a, k + "T") ^ L.subset_mask(a, k + "F")).all()
    assert (a["K1"] == a["trend_ok"]).all()


def test_conditions_do_not_use_bars_after_the_signal_bar_twin_series():
    rng = np.random.default_rng(5)
    c = 100 + rng.normal(0, 1, 2500).cumsum() * 0.3
    f1 = frame_from(c, vol=100)
    f1["tick_volume"] = rng.integers(50, 300, len(f1)).astype(float)
    cut = 1800
    f2 = f1.copy()
    tail = frame_from(100 + rng.normal(0, 3, len(f1) - cut).cumsum(), t0=int(f1["time"].iloc[cut]))
    for k in ("open", "high", "low", "close"):
        f2.loc[cut:, k] = tail[k].to_numpy()
    f2.loc[cut:, "tick_volume"] = 1e6
    for base in ("S4", "S1", "S11", "S13", "S14"):
        out = []
        for f in (f1, f2):
            s4 = SS.build(f, "H1", "S4")
            sg = S14.build(f, "H1") if base == "S14" else SS.build(f, "H1", base)
            out.append(X.annotate(f, sg, s4))
        a, b = (o[o["i_sig"] < cut - 5].reset_index(drop=True) for o in out)
        cols = list(X.KS) + ["g", "grade", "i_sig", "side", "stop_price"]
        pd.testing.assert_frame_equal(a[cols], b[cols])
        if base in ("S4", "S11", "S1"):
            assert len(a) > 5


# ----------------------------------------------------------------------------------------------- one-position rule per grade
def test_one_position_rule_is_applied_after_the_grade_filter_for_every_subset():
    n = 40
    o = np.full(n, 100.0)
    h = np.full(n, 100.5)
    l = np.full(n, 99.5)
    c = np.full(n, 100.0)
    h[11] = 105.0                                                              # bar 11 reaches the 2 R target of an entry at 100 with stop 98
    sig = pd.DataFrame({"i_sig": [10, 10], "side": np.array([1, 1], np.int64), "entry_type": ["market"] * 2, "entry_price": [np.nan] * 2,
                        "stop_price": [98.0, 98.0], "expire_bars": [0, 0], "cancel_level": [np.nan] * 2, "cancel_side": np.zeros(2, np.int64),
                        "natural_target": [np.nan] * 2, "A": [1.0, 1.0], "grade": ["C", "B"]})
    sp, ok = np.zeros(n), np.ones(n, bool)
    nan = np.full(n, np.nan)

    def taken(sub):
        sf = sig[L.subset_mask(sig, sub)]
        r = core.run_arrays(o, h, l, c, sp, ok, nan, nan, core.signal_arrays(sf), core.EXITS["E1"])
        return int((r.status == core.ST_OK).sum())
    assert taken("ALL") == 1                                                   # the second signal is blocked while the first is alive
    assert taken("C") == 1 and taken("B") == 1                                 # each grade is its own strategy: B takes the signal ALL blocked
    assert sum(taken(s) for s in L.GRADES) == 2 > taken("ALL")


def test_definitions_counted_and_reported():
    d = L.definitions()
    assert len(d) == len(set(d)) == 5 * len(L.SUBS) * 3
    counted = [x for x in d if L.is_counted(x[0], x[1])]
    assert len(counted) == 5 * 4 * 3 + 3 == 63
    assert {x for x in counted if x[1] == "ALL"} == {("S14", "ALL", e) for e in L.EXITS}


# ----------------------------------------------------------------------------------------------- real data (small run)
def test_small_real_run_partition_and_registry_counts(tmp_path):
    from research.p3_atlas import common as C
    from research.p3_context import run_context as R
    try:
        C.universe_table()
    except Exception as e:      # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "5", "--tfs", "D1", "--out", str(tmp_path), "--nproc", "1", "--n-sets", "20", "--no-registry"])
    fun = pd.read_csv(tmp_path / "tables" / "ctx_signal_funnel.csv.gz", comment="#")
    e1 = fun[fun["exit"] == "E1"]
    for (tf, cell, base), d in e1.groupby(["tf", "cell", "setup"]):
        tot = int(d[d["filter"] == "ALL"]["signals_after_filter"].iloc[0])
        assert int(d[d["filter"].isin(L.GRADES)]["signals_after_filter"].sum()) == tot == int(d["signals_before_filter"].iloc[0])
        for k in X.KS:
            t_ = int(d[d["filter"] == k + "T"]["signals_after_filter"].iloc[0])
            f_ = int(d[d["filter"] == k + "F"]["signals_after_filter"].iloc[0])
            assert t_ + f_ == tot
    w = pd.read_csv(tmp_path / "tables" / "ctx_definitions.csv.gz", comment="#")
    assert w["counted"].sum() == 63 * w["cell"].nunique()
