"""Tests for sim/features.py. SYNTHETIC FIXTURES: seeded random walks, used only to test code."""
import ast
import inspect
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sim import features as F


def make_bars(n=6000, seed=1, start=1_200_000_000 - 1_200_000_000 % 86400 + 0, step=3600, weekends=True):
    """SYNTHETIC random-walk bid bars (not market data). Weekdays only if weekends=True."""
    rng = np.random.default_rng(seed)
    t, cur = [], start
    while len(t) < n:
        wd = ((cur // 86400) + 3) % 7
        if not (weekends and wd >= 5):
            t.append(cur)
        cur += step
    t = np.array(t, dtype=np.int64)
    ret = rng.normal(0, 0.0008, n) * (1 + 0.5 * np.sin(np.arange(n) / 300.0))
    c = 1.1 * np.exp(np.cumsum(ret))
    o = np.concatenate(([1.1], c[:-1])) * (1 + rng.normal(0, 0.0001, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0004, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0004, n)))
    vol = rng.integers(50, 500, n) * (1 + ((t // 3600) % 24 == 8))
    return pd.DataFrame({"time": t, "open": o, "high": hi, "low": lo, "close": c,
                         "tick_volume": vol.astype(np.int64), "spread": 10, "real_volume": 0})


BARS = make_bars()


def test_registry_shape():
    assert len(F.FEATURES) >= 55
    for name, (fn, warm, desc) in F.FEATURES.items():
        assert callable(fn) and isinstance(warm, int) and warm >= 0 and desc
    X = F.compute_features(BARS)
    assert list(X.columns) == list(F.FEATURES)
    assert (X.dtypes == np.float32).all()
    assert X.index.equals(BARS.index)


@pytest.mark.parametrize("name", list(F.FEATURES))
def test_leakage_every_feature(name):
    """Features on bars[:t] must equal the full-series features at indices < t."""
    full = F.compute_features(BARS, [name])[name].to_numpy()
    for t in (350, 1500, 2977, 4800):
        part = F.compute_features(BARS.iloc[:t], [name])[name].to_numpy()
        np.testing.assert_allclose(part, full[:t], rtol=1e-6, atol=1e-6, equal_nan=True,
                                   err_msg=f"{name} changes with future bars (cut {t})")


@pytest.mark.parametrize("name", list(F.FEATURES))
def test_warmup_is_honest(name):
    """Registered warm-up never understates the first valid index, and there are no NaNs after it."""
    _, warm, _ = F.FEATURES[name]
    x = F.compute_features(BARS, [name])[name].to_numpy()
    valid = np.nonzero(~np.isnan(x))[0]
    assert len(valid) > 0
    assert valid[0] <= warm, f"{name}: first valid {valid[0]} > warm-up {warm}"
    assert not np.isnan(x[warm:]).any(), f"{name}: NaN after warm-up"
    assert np.isfinite(x[warm:]).all()


def test_atr_matches_hand_value():
    b = pd.DataFrame({"time": np.arange(30) * 3600, "open": 1.0, "high": 1.0 + np.arange(30) * 0 + 0.002,
                      "low": 1.0 - 0.002, "close": 1.0, "tick_volume": 1})
    A = F.atr_wilder(b)
    assert np.isnan(A[:19]).all()
    np.testing.assert_allclose(A[19:], 0.004, rtol=1e-12)     # TR = 0.004 constant


def test_hand_checked_small_features():
    b = pd.DataFrame({
        "time": np.arange(6) * 3600 + 3 * 3600,
        "open": [1.0, 1.1, 1.0, 1.0, 1.3, 1.0], "high": [1.2, 1.2, 0.9, 1.4, 1.5, 1.1],
        "low": [0.8, 1.0, 0.8, 0.7, 1.2, 0.9], "close": [1.1, 1.05, 0.85, 1.3, 1.4, 1.0],
        "tick_volume": 10})
    X = F.compute_features(b, ["body_share", "upper_wick_share", "lower_wick_share", "inside_bar",
                               "outside_bar", "consec_up", "consec_dn", "hour", "weekday", "how"])
    np.testing.assert_allclose(X["body_share"][0], 0.1 / 0.4, rtol=1e-6)
    np.testing.assert_allclose(X["upper_wick_share"][0], 0.1 / 0.4, rtol=1e-6)
    np.testing.assert_allclose(X["lower_wick_share"][0], 0.2 / 0.4, rtol=1e-6)
    assert np.isnan(X["inside_bar"][0]) and X["inside_bar"][1] == 1 and X["inside_bar"][2] == 0
    assert X["outside_bar"][3] == 1 and X["outside_bar"][1] == 0
    assert list(X["consec_up"][1:]) == [0, 0, 1, 2, 0]
    assert list(X["consec_dn"][1:]) == [1, 2, 0, 0, 1]
    # t0 = 3h on 1970-01-01 (Thursday): hour 3, weekday 3
    assert X["hour"][0] == 3 and X["weekday"][0] == 3 and X["how"][0] == 3 * 24 + 3


def test_htf_uses_only_completed_bar():
    """Perturbing the current (incomplete) higher bar leaves the htf features unchanged."""
    b = BARS.copy()
    full = F.compute_features(b, ["htf4_ret4_A", "pd_close_dist_A"])
    i = 3001
    g = b["time"] - b["time"] % (4 * 3600)
    same_group_later = np.nonzero((g == g[i]) & (np.arange(len(b)) > i))[0]
    b2 = b.copy()
    b2.loc[same_group_later, ["open", "high", "low", "close"]] *= 1.01   # bars after i in its own group
    f2 = F.compute_features(b2, ["htf4_ret4_A"])
    assert f2["htf4_ret4_A"][i] == full["htf4_ret4_A"][i]
    # previous-day: changing today's later bars cannot change today's earlier features
    day = b["time"] // 86400
    later = np.nonzero((day == day[i]) & (np.arange(len(b)) > i))[0]
    b3 = b.copy()
    b3.loc[later, ["high", "low", "close"]] *= 1.05
    f3 = F.compute_features(b3, ["pd_close_dist_A"])
    assert f3["pd_close_dist_A"][i] == full["pd_close_dist_A"][i]


def test_previous_day_values_by_hand():
    # three days of 4 hourly bars each (no weekend issue: days 0..2 of 1970)
    t = np.concatenate([d * 86400 + np.arange(4) * 3600 for d in range(3)])
    n = len(t)
    c = np.arange(n, dtype=float) + 100.0
    b = pd.DataFrame({"time": t, "open": c, "high": c + 1, "low": c - 1, "close": c, "tick_volume": 5})
    X = F.compute_features(b, ["pd_high_dist_A", "pd_low_dist_A", "pd_close_dist_A", "A"])
    i = 9                                  # day 2, 2nd bar; previous day = bars 4..7
    A = X["A"][i]
    assert np.isnan(X["pd_close_dist_A"][3])
    np.testing.assert_allclose(X["pd_close_dist_A"][i], (c[i] - c[7]) / A, rtol=1e-5)
    np.testing.assert_allclose(X["pd_high_dist_A"][i], (c[i] - (c[7] + 1)) / A, rtol=1e-5)
    np.testing.assert_allclose(X["pd_low_dist_A"][i], (c[i] - (c[4] - 1)) / A, rtol=1e-5)


# ----------------------------------------------------------------------------- discovery clip
def test_clip_discovery_and_constant():
    assert F.DISCOVERY_END == 1546300800
    assert pd.Timestamp("2019-01-01").value // 10**9 == F.DISCOVERY_END
    t = np.array([F.DISCOVERY_END - 7200, F.DISCOVERY_END - 3600, F.DISCOVERY_END, F.DISCOVERY_END + 3600])
    b = pd.DataFrame({"time": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "tick_volume": 1})
    out = F.clip_discovery(b)
    assert out["time"].max() < F.DISCOVERY_END and len(out) == 2
    out2 = F.clip_discovery({k: b[k].to_numpy() for k in b.columns})      # dict input
    assert len(out2) == 2
    with pytest.raises(AssertionError):
        F.assert_discovery_only(b)
    F.assert_discovery_only(out)


def test_load_discovery_bars_clips_before_anything(monkeypatch, tmp_path):
    """The only real-data reader clips first: fake the file reader and check."""
    import sys
    exp = str(Path(F.__file__).resolve().parents[1] / "export")
    sys.path.insert(0, exp)
    import barsbin
    n = 3000
    t = (F.DISCOVERY_END - 2000 * 3600) + np.arange(n) * 3600       # straddles the cut
    c = np.linspace(1, 2, n)
    raw = {"time": t, "open": c, "high": c, "low": c, "close": c, "tick_volume": np.ones(n, np.int64),
           "spread": np.zeros(n, np.int32), "real_volume": np.zeros(n, np.int64), "meta": {}}
    monkeypatch.setattr(barsbin, "load_bars_bin", lambda p: raw)
    df = F.load_discovery_bars("ignored", symbol="EURUSD")
    assert df["time"].max() < F.DISCOVERY_END
    assert len(df) == 2000


def _tracks_csv(tmp_path):
    p = tmp_path / "tracks.csv"
    p.write_text("symbol,file_name,asset_class,first_H1,track\nLONGSYM,LONGSYM,Forex,2000-01-01,long\n"
                 "RECSYM,RECSYM,Forex,2017-01-01,recent\nNONESYM,NONESYM,Shares,2021-01-01,none\n")
    return p


def test_clip_discovery_end_parameter():
    end = 1640995200
    t = np.array([end - 7200, end - 3600, end, end + 3600])
    b = pd.DataFrame({"time": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "tick_volume": 1})
    assert len(F.clip_discovery(b, end)) == 2 and len(F.clip_discovery(b)) == 0   # default = 2019 date
    with pytest.raises(AssertionError):
        F.assert_discovery_only(b, end)


def test_load_discovery_bars_per_track(monkeypatch, tmp_path):
    import sys
    sys.path.insert(0, str(Path(F.__file__).resolve().parents[1] / "export"))
    import barsbin
    p = _tracks_csv(tmp_path)
    n = 40000
    t = 1_500_000_000 + np.arange(n) * 3600                  # 2017-07 .. 2022-03, straddles both ends
    c = np.linspace(1, 2, n)
    raw = {"time": t, "open": c, "high": c, "low": c, "close": c, "tick_volume": np.ones(n, np.int64),
           "spread": np.zeros(n, np.int32), "real_volume": np.zeros(n, np.int64), "meta": {}}
    monkeypatch.setattr(barsbin, "load_bars_bin", lambda q: raw)
    lg = F.load_discovery_bars("x/LONGSYM.bars.gz", tracks_csv=p)          # name from the path
    rc = F.load_discovery_bars("x/anything.bars.gz", symbol="RECSYM", tracks_csv=p)
    assert lg["time"].max() < 1546300800 < rc["time"].max() < 1640995200
    assert len(rc) > len(lg)
    for name in ("NONESYM", "MISSING"):
        with pytest.raises(ValueError, match=name):
            F.load_discovery_bars("x/%s.bars.gz" % name, tracks_csv=p)


def test_trim_sparse_history():
    # 1 bar per day in 2000 (366), 1 bar per day in 2001..., then hourly from 2003
    days = np.arange(0, 3 * 365) * 86400 + 946684800                # 2000-01-01 on
    hourly = (pd.Timestamp("2003-01-01").value // 10**9) + np.arange(0, 3000) * 3600
    t = np.concatenate([days[days < hourly[0]], hourly])
    b = pd.DataFrame({"time": t, "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "tick_volume": 1})
    out = F.trim_sparse_history(b)
    assert out["time"].min() == hourly[0] and len(out) == 3000
    # D1 input: no-op
    d1 = pd.DataFrame({"time": np.arange(1500) * 86400 + 946684800, "open": 1.0, "high": 1.0, "low": 1.0,
                       "close": 1.0, "tick_volume": 1})
    assert len(F.trim_sparse_history(d1)) == 1500


# ----------------------------------------------------------------------------- runners are not a feature
def test_features_never_use_runners():
    src = Path(F.__file__).read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any("runners" in a.name for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert "runners" not in (node.module or "")
            assert not any("runners" in a.name for a in node.names)
    assert "find_runners" not in src and "RunnerLabels" not in src
    for name, (fn, _, _) in F.FEATURES.items():
        code = fn.__code__
        assert not any("runner" in c.lower() for c in code.co_names), name
        g = getattr(fn, "__globals__", {})
        assert not any(getattr(v, "__name__", "").endswith("runners") for v in g.values()), name


def test_leakage_detector_catches_a_planted_leak():
    """Meta-test: a feature that peeks one bar ahead must fail the same comparison."""
    F.FEATURES["_planted_leak"] = (lambda x: np.concatenate((x.c[1:], [np.nan])), 0, "planted leak")
    try:
        full = F.compute_features(BARS, ["_planted_leak"])["_planted_leak"].to_numpy()
        part = F.compute_features(BARS.iloc[:1500], ["_planted_leak"])["_planted_leak"].to_numpy()
        assert not np.allclose(part, full[:1500], rtol=1e-6, atol=1e-6, equal_nan=True)
    finally:
        del F.FEATURES["_planted_leak"]
