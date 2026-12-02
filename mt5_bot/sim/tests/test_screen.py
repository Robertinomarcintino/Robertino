"""Tests for sim/screen.py. SYNTHETIC FIXTURES (seeded random walks, hand-built outcomes) only,
plus one real-data smoke test (marker ``realdata``) that checks code paths and prints no performance."""
import os
import time

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from sim import features, screen
from sim.outcomes import ExitRule, Outcome, OutcomeSet, STANDARD_EXITS, simulate_outcomes
from sim.tests.test_outcomes import make_random

DAY = 86400
T0 = 1_262_304_000          # 2010-01-01 00:00 raw server time (fixture timeline, synthetic)


def hand_outcome(r_long, bh_long, r_short=None, bh_short=None, symbol="SYN", step=3600):
    n = len(r_long)
    r_short = np.full(n, np.nan) if r_short is None else np.asarray(r_short, float)
    bh_short = np.full(n, np.nan) if bh_short is None else np.asarray(bh_short, float)

    def oc(r, bh):
        r = np.asarray(r, float)
        return Outcome(r, np.asarray(bh, float), np.where(np.isfinite(r), 3, 0).astype(np.int8),
                       np.where(np.isfinite(r), 0.5, np.nan), np.where(np.isfinite(r), 1.0, np.nan),
                       np.zeros(n, np.int8))
    return OutcomeSet(T0 + np.arange(n) * step, oc(r_long, bh_long), oc(r_short, bh_short),
                      ExitRule(2, 3), symbol)


def mask(n, idx):
    m = np.zeros(n, bool)
    m[list(idx)] = True
    return m


# ----------------------------------------------------------------------------- one at a time
def test_one_at_a_time_by_hand():
    n = 12
    oc = hand_outcome(np.arange(n, dtype=float), np.full(n, 3.0))
    ml = mask(n, [0, 1, 2, 3, 4, 6])
    tr = screen.trades_from_mask(ml, None, oc)
    # signal 0 holds bars 1..3 (exit bar 3, bars_held 3); next allowed signal is bar 3, then 6
    assert list(tr["signal_idx"]) == [0, 3, 6]
    assert list(tr["r"]) == [0.0, 3.0, 6.0]
    assert list(tr["entry_time"]) == [T0 + 3600 * 1, T0 + 3600 * 4, T0 + 3600 * 7]
    assert list(tr["exit_time"]) == [T0 + 3600 * 3, T0 + 3600 * 6, T0 + 3600 * 9]
    assert list(tr["bars_held"]) == [3, 3, 3] and set(tr["direction"]) == {1}
    # without the rule every signal is a trade
    assert len(screen.trades_from_mask(ml, None, oc, one_at_a_time=False)) == 6


def test_one_at_a_time_mixed_directions_and_edge_cases():
    n = 14
    r_l = np.full(n, 1.0)
    r_s = np.full(n, -2.0)
    bh_l = np.array([5, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, np.nan, np.nan])
    bh_s = np.array([1, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, np.nan, np.nan])
    oc = hand_outcome(np.where(np.isfinite(bh_l), r_l, np.nan), bh_l, np.where(np.isfinite(bh_s), r_s, np.nan), bh_s)
    ml = mask(n, [0, 7, 12])           # 12 has NaN outcome -> dropped
    ms = mask(n, [1, 5, 9, 7])         # 7 fires on both sides -> ignored
    tr = screen.trades_from_mask(ml, ms, oc)
    # sig 0 (long, 5 bars) blocks 1,5? next allowed >= 5: bar 5 short (bh 4) -> next >= 9: bar 9 short
    assert list(tr["signal_idx"]) == [0, 5, 9]
    assert list(tr["direction"]) == [1, -1, -1]
    assert list(tr["r"]) == [1.0, -2.0, -2.0]
    assert tr.attrs["n_both_masks_ignored"] == 1
    assert len(screen.trades_from_mask(None, None, oc)) == 0


# ----------------------------------------------------------------------------- summary
def _trades(r, times):
    r = np.asarray(r, float)
    return pd.DataFrame({"symbol": "S", "signal_idx": np.arange(len(r)), "entry_time": times, "direction": 1,
                         "r": r, "bars_held": 1, "exit_time": np.asarray(times) + 3600, "mae_r": 0.0,
                         "mfe_r": 0.0, "exit_reason": 3})


def test_summarise_by_hand():
    r = [3, -1, -1, 2, -1, -1, 1, -1, -1, 0.6]
    y2010 = T0 + np.arange(6) * DAY                      # 6 trades in 2010
    y2011 = T0 + 365 * DAY + np.arange(4) * DAY          # 4 trades in 2011
    s = screen.summarise(_trades(r, np.concatenate((y2010, y2011))))
    assert s["n"] == 10 and s["win_rate"] == pytest.approx(0.4)
    assert s["profit_factor"] == pytest.approx(6.6 / 6.0)
    assert s["reward_to_risk"] == pytest.approx((6.6 / 4) / 1.0)
    assert s["mean_r"] == pytest.approx(0.06) and s["median_r"] == pytest.approx(-1.0)
    assert s["t_stat"] == pytest.approx(stats.ttest_1samp(r, 0).statistic)
    assert s["top5_share"] == pytest.approx(3 / 0.6)         # best ceil(5% of 10) = 1 trade
    by = s["by_year"]
    assert list(by.index) == [2010, 2011] and list(by["n"]) == [6, 4]
    assert by.loc[2010, "mean_r"] == pytest.approx((3 - 1 - 1 + 2 - 1 - 1) / 6)
    assert by.loc[2011, "mean_r"] == pytest.approx((1 - 1 - 1 + 0.6) / 4)
    # halves: period first..last entry; midpoint falls in 2010-2011 gap -> 6 / 4 trades
    assert s["first_half"]["n"] == 6 and s["second_half"]["n"] == 4
    assert s["first_half"]["mean_r"] == pytest.approx(by.loc[2010, "mean_r"])
    assert "not yet measured" in s["commission_notice"] and s["cost_model"] == "cm-mt5-0.1"


def test_summarise_edge_cases():
    s = screen.summarise(_trades([], np.array([], dtype=np.int64)))
    assert s["n"] == 0 and np.isnan(s["mean_r"])
    s = screen.summarise(_trades([1, 2, 3], T0 + np.arange(3) * DAY))
    assert s["profit_factor"] == np.inf and np.isnan(s["reward_to_risk"]) and s["win_rate"] == 1.0


# ----------------------------------------------------------------------------- random benchmark
def fixture_outcome(n=3000, seed=11, rule=None, drift=0.0):
    o, h, l, c, sp, _ = make_random(n=n, seed=seed, gappy=False)
    if drift:
        k = np.exp(np.arange(n) * drift)
        o, h, l, c = o * k, h * k, l * k, c * k
    A = features.atr_wilder(pd.DataFrame({"high": h, "low": l, "close": c}))
    rule = rule or STANDARD_EXITS["T8"]
    return simulate_outcomes(o, h, l, c, A, sp, rule, 0.0, time=T0 + np.arange(n) * 3600, symbol="SYN")


def test_random_benchmark_deterministic_and_centred():
    oc = fixture_outcome()
    elig = np.ones(len(oc.time), bool)
    b1 = screen.random_benchmark(elig, 60, 60, oc, n_resamples=400, seed=5)
    b2 = screen.random_benchmark(elig, 60, 60, oc, n_resamples=400, seed=5)
    b3 = screen.random_benchmark(elig, 60, 60, oc, n_resamples=400, seed=6)
    np.testing.assert_array_equal(b1.means, b2.means)
    assert not np.array_equal(b1.means, b3.means)
    assert b1.short_draws == 0 and np.isfinite(b1.means).all()
    uncond = 0.5 * np.nanmean(oc.long.r) + 0.5 * np.nanmean(oc.short.r)
    sd = b1.means.std(ddof=1)
    assert abs(b1.means.mean() - uncond) < 0.5 * sd, (b1.means.mean(), uncond, sd)
    # percentile helper
    assert b1.percentile(-1e9) == 0.0 and b1.percentile(1e9) == 100.0
    assert b1.percentile(np.median(b1.means)) == pytest.approx(50.0, abs=1.0)


def test_random_benchmark_direction_mix_and_one_at_a_time():
    """Long-only benchmark equals the long unconditional mean; counts respected."""
    oc = fixture_outcome()
    elig = np.ones(len(oc.time), bool)
    b = screen.random_benchmark(elig, 80, 0, oc, n_resamples=300, seed=2)
    assert abs(b.means.mean() - np.nanmean(oc.long.r)) < 0.5 * b.means.std(ddof=1)
    assert b.n_long == 80 and b.n_short == 0
    # infeasible request (more trades than non-overlapping bars) -> NaN draws counted, no crash
    tiny = screen.random_benchmark(mask(len(oc.time), range(0, 40)), 30, 0, oc, n_resamples=5, seed=1)
    assert tiny.short_draws == 5 and np.isnan(tiny.means).all()


def test_planted_signal_percentile_near_100():
    oc = fixture_outcome()
    n = len(oc.time)
    # oracle mask: only for testing the harness (uses the outcome itself)
    ml = np.isfinite(oc.long.r) & (oc.long.r > 0.5)
    res = screen.screen_definition(oc, ml, None, n_resamples=300, seed=3)
    assert res.summary["n"] > 30 and res.summary["mean_r"] > 0.3
    assert res.bench_percentile >= 99.0
    # a random mask is unremarkable
    rng = np.random.default_rng(4)
    rnd = screen.screen_definition(oc, rng.random(n) < 0.05, None, n_resamples=300, seed=3)
    assert 2.0 < rnd.bench_percentile < 98.0
    assert rnd.summary["bench_percentile"] == rnd.bench_percentile


def test_screen_group_pools_symbols():
    a = fixture_outcome(seed=11)
    b = fixture_outcome(seed=12)
    ml_a = np.isfinite(a.long.r) & (a.long.r > 0.5)
    ml_b = np.isfinite(b.long.r) & (b.long.r < -0.5)           # a losing definition on symbol B
    g = screen.screen_group({"AAA": (a, ml_a, None), "BBB": (b, ml_b, None)}, n_resamples=100, seed=1)
    assert set(g.per_symbol.index) == {"AAA", "BBB"}
    assert g.share_symbols_positive == pytest.approx(0.5)
    assert g.summary["n"] == int(g.per_symbol["n"].sum()) == len(g.trades)
    assert set(g.trades["symbol"]) == {"AAA", "BBB"}
    assert len(g.bench_means) == 100 and np.isfinite(g.bench_percentile)


# ----------------------------------------------------------------------------- portfolio equity
def test_portfolio_equity_by_hand_and_schema():
    ex = [T0 + 2 * DAY, T0 + 5 * DAY + 3600, T0 + 5 * DAY + 7200]
    tr = pd.DataFrame({"symbol": ["A", "B", "A"], "signal_idx": [0, 1, 2], "entry_time": [t - 3600 for t in ex],
                       "direction": 1, "r": [1.0, -1.0, 2.0], "bars_held": 1, "exit_time": ex,
                       "mae_r": 0.0, "mfe_r": 0.0, "exit_reason": 3})
    eq = screen.portfolio_equity(tr)
    e1 = 10000 + 50.0
    e2 = e1 - e1 * 0.005
    e3 = e2 + e2 * 0.005 * 2
    assert list(eq.index) == list(pd.date_range("2010-01-03", "2010-01-06"))
    np.testing.assert_allclose(eq.to_numpy(), [e1, e1, e1, e3])        # two exits on 01-06: end-of-day value
    ep = screen.portfolio_episodes(tr)
    np.testing.assert_allclose(ep["net_pnl"].to_numpy(), [50.0, -e1 * 0.005, e2 * 0.005 * 2])
    try:
        from sim import metrics
        metrics.validate_equity(eq)
        metrics.validate_episodes(ep)
    except ImportError:                                                  # pragma: no cover
        pytest.skip("metrics module unavailable")
    assert len(screen.portfolio_equity(tr.iloc[:0])) == 0


# ----------------------------------------------------------------------------- real-data smoke
EUR = "/home/user/robertino-mt5-data/mt5bot_export_quicktest/bulk/bars/H1/EURUSD.bars.gz"
SPR = "/home/user/robertino-mt5-data/mt5bot_export_quicktest/small/spread_by_hour_ticks.tsv"


@pytest.mark.realdata
@pytest.mark.filterwarnings("ignore::pytest.PytestUnknownMarkWarning")
@pytest.mark.skipif(not (os.path.exists(EUR) and os.path.exists(SPR)), reason="real data files absent")
def test_realdata_smoke_code_check_only(capsys):
    """CODE CHECK ONLY: loads, clips, computes, runs random benchmark. No performance number is asserted
    or printed (only counts and seconds)."""
    from sim import costs
    t0 = time.time()
    bars = features.load_discovery_bars(EUR)
    t_load = time.time() - t0
    assert bars["time"].max() < features.DISCOVERY_END and len(bars) > 50_000
    assert (pd.to_datetime(bars["time"].min(), unit="s").year) >= 1999
    t0 = time.time()
    X = features.compute_features(bars)
    t_feat = time.time() - t0
    assert X.shape == (len(bars), len(features.FEATURES))
    assert np.isfinite(X["A"].to_numpy()[100:]).all()
    st = costs.SpreadTable.from_tsv(SPR)
    timings = {}
    sets = {}
    for name, rule in STANDARD_EXITS.items():
        t0 = time.time()
        sets[name] = oc = __import__("sim.outcomes", fromlist=["x"]).outcomes_for_bars(bars, rule, "EURUSD", st)
        timings[name] = time.time() - t0
        T = rule.time_bars
        n = len(bars)
        assert np.isfinite(oc.long.r[200:n - T - 1]).all() and np.isfinite(oc.short.r[200:n - T - 1]).all()
        assert np.isnan(oc.long.r[n - T:]).all()
    oc = sets["T32"]
    elig = np.zeros(len(bars), bool)
    elig[200:] = True
    t0 = time.time()
    b = screen.random_benchmark(elig, 300, 300, oc, n_resamples=200, seed=1)
    t_bench = time.time() - t0
    assert len(b.means) == 200 and np.isfinite(b.means).all()
    with capsys.disabled():
        print("\nREALDATA SMOKE (EURUSD H1, discovery only): bars=%d features=%d load=%.2fs features=%.2fs "
              "(%.0f bars*features/s) outcomes_s=%s benchmark200=%.2fs" % (
                  len(bars), X.shape[1], t_load, t_feat, len(bars) * X.shape[1] / t_feat,
                  {k: round(v, 2) for k, v in timings.items()}, t_bench))
