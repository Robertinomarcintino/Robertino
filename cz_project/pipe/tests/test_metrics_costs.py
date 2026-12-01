import numpy as np
import pandas as pd

from pipe import costs, metrics

D = metrics.DAY


def test_metrics_hand_case():
    t0 = np.datetime64("2026-01-05", "ns").astype(np.int64)
    ex = t0 + np.array([0, 1, 2, 40, 41]) * D
    r = np.array([1.0, -1.0, 2.0, -0.5, 1.5])
    m = metrics.compute(ex, r, t0, t0 + 60 * D)
    assert m["n"] == 5 and abs(m["net_r"] - 3.0) < 1e-12
    assert abs(m["pf"] - 4.5 / 1.5) < 1e-12 and abs(m["win_rate"] - 0.6) < 1e-12
    assert abs(m["avg_win"] - 1.5) < 1e-12 and abs(m["avg_loss"] - 0.75) < 1e-12 and abs(m["payoff"] - 2.0) < 1e-12
    assert abs(m["max_dd_r"] - 1.0) < 1e-12 and abs(m["expectancy"] - 0.6) < 1e-12
    # months Jan, Feb, Mar: Jan = 2.0, Feb (day 40 -> Feb 14) = 1.0 total; March none
    assert abs(m["best_month_share"] - 2.0 / 3.0) < 1e-9
    assert 0 <= m["nw_p"] <= 1 and m["n_days"] == 60


def test_metrics_vs_references():
    rng = np.random.default_rng(3)
    n = 400
    t0 = np.datetime64("2025-01-01", "ns").astype(np.int64)
    ex = t0 + np.sort(rng.integers(0, 300 * D, n))
    r = rng.normal(0.05, 1, n)
    m = metrics.compute(ex, r, t0, t0 + 300 * D)
    o = np.argsort(ex, kind="stable")
    rr = r[o]
    # drawdown brute force
    best = dd = 0.0
    cum = 0.0
    for x in rr:
        cum += x
        best = max(best, cum)
        dd = max(dd, best - cum)
    assert abs(m["max_dd_r"] - dd) < 1e-9
    # NW with lag 0 equals the plain t-test statistic
    t, p = metrics.newey_west_p(rr, lag=0)
    from scipy import stats
    tt = stats.ttest_1samp(rr, 0.0)
    assert abs(t - rr.mean() / (rr.std() / np.sqrt(n))) < 1e-9
    assert abs(p - tt.pvalue / 2) < 5e-3     # t with n-1 df; ttest uses ddof=1
    daily = np.bincount(np.clip(ex // D - t0 // D, 0, 299), weights=r, minlength=300)
    assert abs(m["sharpe_daily"] - daily.mean() / daily.std(ddof=1)) < 1e-9
    assert abs(m["skew_daily"] - stats.skew(daily)) < 1e-9
    assert abs(m["kurt_daily"] - stats.kurtosis(daily, fisher=False)) < 1e-9
    y = np.cumsum(daily)
    assert abs(m["r2"] - stats.linregress(np.arange(300), y).rvalue ** 2) < 1e-9


def test_metrics_empty():
    m = metrics.compute([], [], 0, D)
    assert m["n"] == 0 and m["net_r"] == 0


def test_costs_classes():
    assert costs.cost_class("world", "currencies", "eurusd") == "fx"
    assert costs.cost_class("world", "currencies", "xauusd") == "commodity"
    assert costs.cost_class("world", "currencies", "xpdinr") == "commodity"
    assert costs.cost_class("world", "cryptocurrencies", "btcusd") == "crypto"
    for ac in ("indices", "indices cfds", "stooq stocks indices"):
        assert costs.cost_class("world", ac, "^ndx") == "index"
    assert costs.cost_class("us", "nyse etfs", "spy.us") == "us_stock"
    assert costs.tick_for("fx", "usdjpy", 0.0001) == 0.0001          # observed increment wins (cm-0.3)
    assert costs.tick_for("fx", "eurusd", 0.00001) == 0.00001
    assert costs.tick_for("index", "^ndx", 0.01) == 0.01
    for bad in (None, float("nan"), 0.0, -1.0):                      # fallback only if nothing observed
        assert costs.tick_for("index", "^ndx", bad) == 0.1
        assert costs.tick_for("fx", "usdjpy", bad) == 0.001
        assert costs.tick_for("us_stock", "x.us", bad) == 0.01


def test_costs_numbers():
    # fx major: 0.5 bps spread + 0.7 bps commission of price 1.10 ; +1 tick slip = 2 ticks round turn
    s = costs.make_spec("world", "currencies", "eurusd", 0.00001)
    px = np.array([1.10])
    assert abs(s.round_turn(px)[0] - (1.10 * 0.5e-4 + 1.10 * 0.7e-4)) < 1e-12
    assert abs(s.round_turn(px, slip_ticks=1)[0] - s.round_turn(px)[0] - 2e-5) < 1e-12
    assert abs(s.round_turn(px, spread_mult=2)[0] - (1.10 * 1.0e-4 + 1.10 * 0.7e-4)) < 1e-12
    assert abs(s.round_turn(px, atr=np.array([0.01]), slip_atr=0.1)[0] - s.round_turn(px)[0] - 0.002) < 1e-12
    assert costs.make_spec("world", "currencies", "eurgbp", 1e-5).spread_bps == 1.5
    assert costs.make_spec("world", "currencies", "usdzar", 1e-5).spread_bps == 8.0
    # listed point spread vs bps; one-tick floor
    g = costs.make_spec("world", "currencies", "xauusd", 0.01)
    assert g.spread_points == 0.12 and abs(g.round_turn(np.array([2000.0]))[0] - 0.12) < 1e-12
    n = costs.make_spec("world", "indices", "^ndx", 0.01)
    assert n.spread_points == 1.0
    o = costs.make_spec("world", "indices", "^bvp", 0.01)
    assert o.spread_points is None and abs(o.round_turn(np.array([1000.0]))[0] - 1000 * 1e-4) < 1e-9
    assert abs(o.round_turn(np.array([0.5]))[0] - 0.01) < 1e-12    # floor: 1 observed tick = 0.01
    u = costs.make_spec("us", "nyse stocks", "zzz.us", 0.01)
    assert u.spread_bps == 15.0 and abs(u.round_turn(np.array([10.0]))[0] - (10 * 15e-4 + 0.04)) < 1e-12
    assert costs.us_spread_bps(2e8) == 2 and costs.us_spread_bps(5e6) == 15 and costs.us_spread_bps(5e4) == 100
    c = costs.make_spec("world", "cryptocurrencies", "btcusd", 0.01)
    rn, cost = costs.net_r(np.array([1.0]), np.array([100.0]), np.array([50000.0]), c)
    assert abs(rn[0] - (1.0 - 50000 * 10e-4 / 100)) < 1e-12


def test_us_dollar_volume_train_window_only():
    ix = costs.data.load_index("data-6")
    sym = ix[(ix.end - ix.start) > 1500].symbol.iloc[0]
    row = ix[ix.symbol == sym].iloc[0]
    ts = costs.data.load_series("data-6", int(row.start), int(row.end))[0]
    t0, t1 = int(ts[300]), int(ts[900])
    assert costs.dollar_volume_median(sym, t0, t1) is not None
