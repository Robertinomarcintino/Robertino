import math
import statistics

import numpy as np
import pandas as pd
import pytest

from sim import proof as P


def eqs(points):
    return pd.Series([v for _, v in points], index=pd.to_datetime([d for d, _ in points]))


VAL_ENDS = ["2023-05-31", "2023-11-30", "2024-05-31", "2024-11-30", "2025-05-31", "2025-11-30"]


def val_equity(deltas):
    v, pts = 10000.0, []
    for d, x in zip(VAL_ENDS, deltas):
        v += x
        pts.append((d, v))
    return eqs(pts)


def test_fold_boundaries():
    v = P.fold_boundaries("validation")
    assert len(v) == 6 and str(v[0][0].date()) == "2022-12-01" and str(v[0][1].date()) == "2023-05-31"
    assert str(v[5][1].date()) == "2025-11-30"
    s = P.fold_boundaries("sealed")
    assert [str(a.date()) for a, _ in s] == ["2025-12-01", "2026-03-01", "2026-06-01", "2026-09-01"]
    assert str(s[3][1].date()) == "2026-11-30"


def test_p2_validation_exactly_four_of_six_passes():
    r = P.walk_forward_folds(val_equity([100, -50, 150, -50, 150, 100]), "validation")
    # nets: +100, -50, +150, -50, +150, +100 -> 4 profitable
    assert [f["net"] for f in r["folds"]] == [100, -50, 150, -50, 150, 100]
    assert r["n_profitable"] == 4 and r["passed"]


def test_p2_validation_three_of_six_fails_and_zero_is_not_profitable():
    r = P.walk_forward_folds(val_equity([100, -50, 150, -50, 0, 100]), "validation")
    assert r["n_profitable"] == 3 and not r["passed"]


def test_p2_missing_fold_counts_as_not_profitable():
    e = val_equity([100, 100, 100, 100, 100, 100]).iloc[:-1]       # last fold has no points
    r = P.walk_forward_folds(e, "validation")
    assert r["folds"][5]["evaluable"] is False and r["n_profitable"] == 5


def test_p2_sealed_three_of_four():
    e = eqs([("2026-02-28", 10100), ("2026-05-31", 10050), ("2026-08-31", 10200), ("2026-11-30", 10150)])
    r = P.walk_forward_folds(e, "sealed")
    assert [f["net"] for f in r["folds"]] == [100, -50, 150, -50]
    assert r["n_profitable"] == 2 and not r["passed"]
    e2 = eqs([("2026-02-28", 10100), ("2026-05-31", 10050), ("2026-08-31", 10200), ("2026-11-30", 10250)])
    assert P.walk_forward_folds(e2, "sealed")["passed"]       # 3 of 4


def mk(pairs):
    n = len(pairs)
    return pd.DataFrame({"episode_id": range(n), "symbol": [s for s, _ in pairs], "entry_time": [1.7e9] * n,
                         "exit_time": [1.7e9 + 1] * n, "net_pnl": [float(p) for _, p in pairs]})


GROUP5 = ["A", "B", "C", "D", "E"]


def test_p3_exactly_60_percent_and_exactly_35_percent_pass():
    # A 35, B 35, C 30 positive (3 of 5 = 0.60), D and E declared with no episodes (net 0, not profitable)
    # total 100 ; largest share 35/100 = 0.35 -> both boundaries pass
    r = P.across_instruments(mk([("A", 35), ("B", 35), ("C", 30)]), GROUP5)
    assert r["share_profitable"] == 0.6 and r["largest_share"] == 0.35
    assert r["passed"]


def test_p3_just_beyond_boundaries_fail():
    r = P.across_instruments(mk([("A", 36), ("B", 34), ("C", 30)]), GROUP5)
    assert not r["ok_concentration"] and not r["passed"]
    r = P.across_instruments(mk([("A", 50), ("B", 50)]), GROUP5)      # 2 of 5 = 0.4
    assert not r["ok_share_profitable"]
    r = P.across_instruments(mk([("A", 20), ("B", 20), ("C", 20), ("D", -1), ("E", -1)]), GROUP5)
    assert r["passed"] is True
    r = P.across_instruments(mk([("A", 30), ("B", 30), ("C", -100), ("D", 1), ("E", 1)]), GROUP5)
    assert not r["passed"]                                            # total <= 0


def test_p3_group_must_have_five_instruments():
    r = P.across_instruments(mk([("A", 10), ("B", 10), ("C", 10), ("D", 10)]), ["A", "B", "C", "D"])
    assert not r["ok_group_size"] and not r["passed"]


def test_neighbour_enumeration():
    nb = P.enumerate_neighbours({"fast": 20, "slow": 100, "mult": 2.0, "mode": "x", "flag": True})
    assert len(nb) == 6                                             # 3 numeric params x 2
    got = {(n["param"], n["direction"]): n["value"] for n in nb}
    assert got[("fast", "down")] == 17 and got[("fast", "up")] == 23      # 20*0.15 = 3
    assert got[("slow", "down")] == 85 and got[("slow", "up")] == 115
    assert got[("mult", "down")] == pytest.approx(1.7) and got[("mult", "up")] == pytest.approx(2.3)
    assert all(n["params"]["mode"] == "x" for n in nb)
    # only one parameter differs per neighbour
    base = {"fast": 20, "slow": 100, "mult": 2.0, "mode": "x", "flag": True}
    assert all(sum(n["params"][k] != base[k] for k in base) == 1 for n in nb)


def test_neighbour_integers_move_at_least_one_and_custom_steps():
    got = {(n["param"], n["direction"]): n["value"] for n in P.enumerate_neighbours({"n": 3})}
    assert got == {("n", "down"): 2, ("n", "up"): 4}                # 3*0.15 = 0.45 -> 0 -> at least 1
    got = {(n["param"], n["direction"]): n["value"] for n in P.enumerate_neighbours(
        {"n": 20, "x": 1.0}, {"n": {"abs": 5}, "x": {"rel": 0.5}})}
    assert got[("n", "down")] == 15 and got[("n", "up")] == 25
    assert got[("x", "down")] == 0.5 and got[("x", "up")] == 1.5


def test_p4_neighbours():
    ok = {"profit_factor": 1.15, "total_net_profit": 1.0}
    assert P.parameter_neighbours([ok, ok], expected=2)["passed"]
    assert not P.parameter_neighbours([ok, {"profit_factor": 1.1499, "total_net_profit": 1.0}])["passed"]
    assert not P.parameter_neighbours([ok, {"profit_factor": 2.0, "total_net_profit": 0.0}])["passed"]
    assert not P.parameter_neighbours([])["passed"]
    assert not P.parameter_neighbours([ok], expected=2)["passed"]


# ------------------------------------------------------------------ P5
def test_bootstrap_deterministic_with_seed():
    r = np.random.default_rng(1).normal(0.0005, 0.01, 300)
    a, b = P.block_bootstrap_p(r, seed=7), P.block_bootstrap_p(r, seed=7)
    assert a["p_value"] == b["p_value"]
    assert a["n_resamples"] == 10_000 and a["block"] == 10 and a["alpha"] == pytest.approx(0.05 / 3)


def test_bootstrap_zero_mean_noise_is_about_half():
    r = np.random.default_rng(2).normal(0, 0.01, 500)
    r -= r.mean()
    p = P.block_bootstrap_p(r, seed=3)["p_value"]
    assert 0.45 < p < 0.55 and not P.block_bootstrap_p(r, seed=3)["passed"]


def test_bootstrap_plus_one_correction_never_zero():
    r = np.random.default_rng(4).normal(0.003, 0.005, 500)
    res = P.block_bootstrap_p(r, seed=5)
    assert res["p_value"] == pytest.approx(1 / 10_001)      # no resample reaches the observed mean


def test_weekday_equity():
    # Fri 2023-01-06, Sat 07 (value 10050), Mon 09 missing, Tue 10 present
    e = eqs([("2023-01-06", 10000), ("2023-01-07", 10050), ("2023-01-10", 10100)])
    w = P.weekday_equity(e)
    assert [str(d.date()) for d in w.index] == ["2023-01-06", "2023-01-09", "2023-01-10"]
    assert list(w.values) == [10000, 10050, 10100]          # weekend change lands on Monday
    r = P.daily_returns(w, 10000)
    assert r == pytest.approx([0.0, 0.005, 10100 / 10050 - 1])
    # weekday without a row carries the previous value
    e2 = eqs([("2023-01-02", 10000), ("2023-01-04", 10100)])
    assert list(P.weekday_equity(e2).values) == [10000, 10000, 10100]


def test_bootstrap_strong_positive_is_tiny_and_passes():
    r = np.random.default_rng(4).normal(0.003, 0.005, 500)
    res = P.block_bootstrap_p(r, seed=5)
    assert res["p_value"] < 1e-3 and res["passed"]


def test_bootstrap_negative_mean_never_passes():
    r = np.random.default_rng(4).normal(-0.003, 0.005, 500)
    assert P.block_bootstrap_p(r, seed=5)["p_value"] > 0.99


def test_bootstrap_invariant_to_seed():
    r = np.random.default_rng(6).normal(0, 0.01, 500)
    r = r - r.mean() + 0.0005 * 1.0        # mean 0.0005, se ~ 0.01/sqrt(500) = 0.00045 -> p in the middle
    ps = [P.block_bootstrap_p(r, seed=s)["p_value"] for s in (1, 2, 3, 4, 5, 6)]
    assert max(ps) - min(ps) < 0.03
    assert 0.05 < np.mean(ps) < 0.35


def test_daily_returns_from_equity():
    e = eqs([("2023-01-02", 10100), ("2023-01-03", 10201)])
    r = P.daily_returns(e, 10000)
    assert r == pytest.approx([0.01, 0.01])


def test_deflated_sharpe_against_independent_computation():
    r = np.random.default_rng(11).normal(0.001, 0.01, 250) + np.where(np.arange(250) % 25 == 0, 0.02, 0.0)
    n_trials, var = 100, 0.0004
    # independent: pure-python moments and NormalDist
    x = [float(v) for v in r]
    T = len(x)
    mu = sum(x) / T
    sd = math.sqrt(sum((v - mu) ** 2 for v in x) / (T - 1))
    sr = mu / sd
    m2 = sum((v - mu) ** 2 for v in x) / T
    skew = (sum((v - mu) ** 3 for v in x) / T) / m2 ** 1.5
    kurt = (sum((v - mu) ** 4 for v in x) / T) / m2 ** 2
    nd = statistics.NormalDist()
    g = 0.5772156649015329
    sr0 = math.sqrt(var) * ((1 - g) * nd.inv_cdf(1 - 1 / n_trials) + g * nd.inv_cdf(1 - 1 / (n_trials * math.e)))
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)
    expected = nd.cdf(z)
    assert P.deflated_sharpe_ratio(r, n_trials, var) == pytest.approx(expected, rel=1e-9)
    assert 0 < expected < 1
    # one trial: no deflation
    z1 = sr * math.sqrt(T - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)
    assert P.deflated_sharpe_ratio(r, 1, var) == pytest.approx(nd.cdf(z1))
    assert P.deflated_sharpe_ratio(r, 1000, var) < P.deflated_sharpe_ratio(r, 10, var)
