"""Metric tests against hand-computed values (arithmetic in the comments)."""
import math

import numpy as np
import pandas as pd
import pytest

from sim import metrics as M


def eps(pnls, symbols=None, t0=1_700_000_000):
    n = len(pnls)
    return pd.DataFrame({
        "episode_id": range(n),
        "symbol": symbols or ["EURUSD"] * n,
        "entry_time": [t0 + i * 86400 for i in range(n)],
        "exit_time": [t0 + i * 86400 + 3600 for i in range(n)],
        "net_pnl": pnls,
    })


def eq(points):
    return pd.Series([v for _, v in points], index=pd.to_datetime([d for d, _ in points]))


PNL = [100, -50, 200, -100, 50]
# wins: 100,200,50 -> 3 wins, gross win 350 ; losses: -50,-100 -> 2, gross loss 150
EQ = eq([("2023-01-15", 10100), ("2023-01-31", 10200), ("2023-02-28", 9900),
         ("2023-03-31", 10500), ("2023-04-10", 10300)])


def test_win_rate():
    assert M.win_rate(eps(PNL)) == pytest.approx(3 / 5)


def test_profit_factor():
    assert M.profit_factor(eps(PNL)) == pytest.approx(350 / 150)  # 2.3333


def test_reward_to_risk():
    # avg win = 350/3 = 116.667 ; avg loss = 150/2 = 75 ; RR = 1.55556
    assert M.reward_to_risk(eps(PNL)) == pytest.approx((350 / 3) / 75)


def test_identity_pf_wr_rr():
    e = eps(PNL)
    wr, rr = M.win_rate(e), M.reward_to_risk(e)
    assert M.profit_factor(e) == pytest.approx(wr / (1 - wr) * rr)  # 1.5 * 1.55556 = 2.3333


def test_number_of_episodes():
    assert M.number_of_episodes(eps(PNL)) == 5


def test_max_drawdown():
    # start 10000 -> 10100 -> 10200 (peak) -> 9900: (10200-9900)/10200 = 0.0294118
    # later peak 10500 -> 10300: 200/10500 = 0.0190 (smaller)
    assert M.max_drawdown(EQ) == pytest.approx(300 / 10200)


def test_max_drawdown_counts_day_one_fall_from_start_equity():
    assert M.max_drawdown(eq([("2023-01-02", 9000), ("2023-01-03", 9500)])) == pytest.approx(0.10)


def test_annual_return():
    # base = start equity 10000, last 10300 on Apr 10; days = (Jan15 -> Apr10 = 85) + 1 = 86
    expected = (10300 / 10000) ** (365.25 / 86) - 1
    assert (EQ.index[-1] - EQ.index[0]).days == 85
    assert M.annual_return(EQ) == pytest.approx(expected)
    assert M.annual_return(EQ, 20000) == pytest.approx((10300 / 20000) ** (365.25 / 86) - 1)
    one = eq([("2023-01-02", 10010)])
    assert M.annual_return(one) == pytest.approx(1.001 ** 365.25 - 1)   # single day: days = 1


def test_return_over_dd():
    ar, mdd = M.annual_return(EQ), M.max_drawdown(EQ)
    assert M.return_over_drawdown(ar, mdd) == pytest.approx(ar / mdd)


def test_monthly_results_first_month_from_start_equity():
    m = M.monthly_results(EQ)
    # Jan end 10200 -10000 = 200 ; Feb 9900-10200 = -300 ; Mar 10500-9900 = 600 ; Apr 10300-10500 = -200
    assert list(m.values) == [200, -300, 600, -200]
    assert str(m.index[0]) == "2023-01"


def test_profitable_month_share_and_best_month():
    m = M.monthly_results(EQ)
    assert M.profitable_month_share(m) == pytest.approx(2 / 4)
    # total = 10300 - 10000 = 300 ; best = 600 -> share 2.0
    assert M.best_month_share(m) == pytest.approx(600 / 300)


def test_months_without_data_count_as_flat_not_profitable():
    m = M.monthly_results(eq([("2023-01-31", 10100), ("2023-03-31", 10300)]))
    assert list(m.values) == [100, 0, 200]
    assert M.profitable_month_share(m) == pytest.approx(2 / 3)


def test_partial_first_and_last_months_are_included():
    m = M.monthly_results(eq([("2023-01-30", 10050), ("2023-02-02", 10010)]))
    assert list(m.values) == [50, -40]


def test_compute_all_hand_values():
    r = M.compute_all(eps(PNL), EQ)
    assert r["n_episodes"] == 5 and r["n_wins"] == 3 and r["n_losses"] == 2
    assert r["win_rate"] == pytest.approx(0.6)
    assert r["n_months"] == 4
    assert r["total_net_profit"] == pytest.approx(300)       # 10300 - 10000
    assert r["net_profit_episodes"] == pytest.approx(200)    # 100-50+200-100+50
    assert r["best_month_share"] == pytest.approx(2.0)


# ---------------- edge cases
def test_no_trades():
    r = M.compute_all(eps([]), EQ)
    assert r["n_episodes"] == 0
    assert math.isnan(r["win_rate"]) and math.isnan(r["profit_factor"]) and math.isnan(r["reward_to_risk"])


def test_no_losing_trades_gives_inf():
    e = eps([10, 20])
    assert M.profit_factor(e) == math.inf and M.reward_to_risk(e) == math.inf
    assert M.win_rate(e) == 1.0


def test_no_winning_trades():
    e = eps([-10, -20])
    assert M.win_rate(e) == 0.0 and M.profit_factor(e) == 0.0 and M.reward_to_risk(e) == 0.0


def test_breakeven_episode_is_neither_win_nor_loss():
    e = eps([100, 0, -50])
    assert M.win_rate(e) == pytest.approx(1 / 3)
    assert M.profit_factor(e) == pytest.approx(2.0)
    assert math.isnan(M.profit_factor(eps([0, 0])))


def test_zero_drawdown():
    e = eq([("2023-01-02", 10010), ("2023-01-03", 10020)])
    mdd = M.max_drawdown(e)
    assert mdd == 0.0
    assert M.return_over_drawdown(M.annual_return(e), mdd) == math.inf
    assert M.return_over_drawdown(0.0, 0.0) == 0.0


def test_total_profit_not_positive_fails_best_month():
    m = M.monthly_results(eq([("2023-01-31", 10200), ("2023-02-28", 9800)]))
    # total = -200 -> share inf, which fails "<= 0.25"
    assert M.best_month_share(m) == math.inf
    flat = M.monthly_results(eq([("2023-01-31", 10000)]))
    assert M.best_month_share(flat) == math.inf


def test_trade_belongs_to_period_of_first_entry():
    day = pd.Timestamp("2023-01-31").timestamp()
    e = pd.DataFrame({"episode_id": [1, 2], "symbol": ["A", "A"],
                      "entry_time": [day + 23 * 3600, day + 25 * 3600],   # Jan 31 23:00 ; Feb 1 01:00
                      "exit_time": [day + 30 * 3600, day + 26 * 3600],    # first one exits in Feb
                      "net_pnl": [5.0, 7.0]})
    jan = M.episodes_in_period(e, "2023-01-01", "2023-01-31")
    feb = M.episodes_in_period(e, "2023-02-01", "2023-02-28")
    assert list(jan["episode_id"]) == [1] and list(feb["episode_id"]) == [2]


# ---------------- schema validation
def test_schema_errors():
    with pytest.raises(M.SchemaError, match="missing required"):
        M.validate_episodes(pd.DataFrame({"episode_id": [1]}))
    bad = eps([1, 2])
    bad.loc[0, "net_pnl"] = np.nan
    with pytest.raises(M.SchemaError, match="NaN"):
        M.validate_episodes(bad)
    dup = eps([1, 2])
    dup["episode_id"] = [1, 1]
    with pytest.raises(M.SchemaError, match="unique"):
        M.validate_episodes(dup)
    rev = eps([1])
    rev["exit_time"] = rev["entry_time"] - 1
    with pytest.raises(M.SchemaError, match="exit_time"):
        M.validate_episodes(rev)
    with pytest.raises(M.SchemaError, match="empty"):
        M.validate_equity(pd.Series(dtype=float))
    with pytest.raises(M.SchemaError, match="strictly increasing"):
        M.validate_equity(eq([("2023-01-03", 1), ("2023-01-02", 2)]))
    with pytest.raises(M.SchemaError, match="NaN"):
        M.validate_equity(eq([("2023-01-03", float("nan"))]))
    with pytest.raises(M.SchemaError, match="negative"):
        M.validate_equity(eq([("2023-01-03", -1)]))
