"""Stage-1 discovery search (research/p3_search): synthetic fixtures only, no market data."""
import numpy as np
import pandas as pd
import pytest

from research.p3_search import harness as H
from research.p3_search import mining as M
from sim import features as F
from sim.costs import SpreadTable


# ------------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------------
def _walk_bars(n, step=3600, seed=0, t0=14400 * 4000):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, n)))
    o = np.concatenate(([100.0], c[:-1])) * (1 + rng.normal(0, 0.0005, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.002, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.002, n)))
    return pd.DataFrame({"time": t0 + step * np.arange(n), "open": o, "high": hi, "low": lo, "close": c,
                         "tick_volume": rng.integers(50, 500, n)})


# ------------------------------------------------------------------------------------------
# weekly t
# ------------------------------------------------------------------------------------------
def test_weekly_t_matches_hand_computation():
    week = np.array([10, 10, 11, 12, 12, 12])
    r = np.array([1.0, 2.0, -1.0, 0.5, 0.5, 0.5])
    sums = np.array([3.0, -1.0, 1.5])
    expect = sums.mean() / (sums.std(ddof=1) / np.sqrt(3))
    t, W, mean = M.weekly_t_events(week, r, min_weeks=3)
    assert W == 3 and mean == pytest.approx(r.mean())
    assert t == pytest.approx(expect, rel=1e-12)
    # matrix form with an empty week column in between must not change it
    S = np.array([[3.0, 0.0, -1.0, 1.5]])
    N = np.array([[2, 0, 1, 3]])
    t2, W2 = M.weekly_t(S, N, min_weeks=3)
    assert W2[0] == 3 and t2[0] == pytest.approx(expect, rel=1e-12)


def test_weekly_t_nan_cases():
    t, W = M.weekly_t(np.zeros((1, 5)), np.ones((1, 5), int), min_weeks=3)     # zero variance
    assert np.isnan(t[0])
    t, W = M.weekly_t(np.array([[1.0, 2.0, 0, 0]]), np.array([[1, 1, 0, 0]]), min_weeks=3)   # too few weeks
    assert np.isnan(t[0]) and W[0] == 2


def test_week_index_matches_iso_week():
    t = pd.date_range("2012-12-20", "2013-01-20", freq="D")
    ep = (t.astype("int64") // 10**9).to_numpy() if t.dtype == "datetime64[ns]" else t.view("int64") // 10**9
    ep = np.asarray(pd.to_datetime(t).map(lambda x: int(x.timestamp())))
    wk = M.week_index(ep)
    iso = pd.Series([(d.isocalendar().year, d.isocalendar().week) for d in t])
    # same iso (year, week) <=> same week index
    codes_iso = pd.factorize(iso)[0]
    assert (np.diff(wk) == np.diff(codes_iso)).all()
    assert (wk[t.dayofweek == 0][1:] - wk[t.dayofweek == 0][:-1] == 1).all()


# ------------------------------------------------------------------------------------------
# causal binning
# ------------------------------------------------------------------------------------------
def test_causal_rank_values_and_warmup():
    rng = np.random.default_rng(1)
    x = rng.normal(size=300)
    r = M.causal_rank(x, window=100, min_obs=40)
    assert np.isnan(r[:39]).all() and np.isfinite(r[39:]).all()
    i = 250
    w = x[i - 99:i + 1]
    manual = ((w < x[i]).sum() + 0.5 * ((w == x[i]).sum() + 1) - 0.5 + 0.5) / 100.0 if False else \
        (pd.Series(w).rank(pct=True, method="average").iloc[-1])
    assert r[i] == pytest.approx(manual)


def test_causal_rank_prefix_invariant_and_ignores_future():
    rng = np.random.default_rng(2)
    x = rng.normal(size=1500)
    x[100:110] = np.nan
    full = M.causal_rank(x, window=300, min_obs=100)
    for cut in (400, 777, 1200):
        pre = M.causal_rank(x[:cut], window=300, min_obs=100)
        assert np.allclose(pre, full[:cut], equal_nan=True)
    y = x.copy()
    y[900:] += 50.0                                   # change the future only
    assert np.allclose(M.causal_rank(y, 300, 100)[:900], full[:900], equal_nan=True)


def test_terciles_split_a_trend_into_thirds():
    x = np.arange(3000, dtype=float)                  # monotone: always the top of its window
    codes = M.codes_from_column("A", M.causal_rank(x).astype(np.float32))
    assert (codes[M.RANK_MIN_OBS:] == 2).all() and (codes[:M.RANK_MIN_OBS - 1] == -1).all()
    u = np.random.default_rng(3).uniform(size=20000)
    c = M.codes_from_column("A", M.causal_rank(u).astype(np.float32))
    c = c[c >= 0]
    assert abs((c == 0).mean() - 1 / 3) < 0.03 and abs((c == 2).mean() - 1 / 3) < 0.03


def test_discrete_codes():
    assert list(M.codes_from_column("consec_up", np.array([0, 1, 5, 6, 40, np.nan], np.float32))) == [0, 1, 5, 5, 5, -1]
    assert list(M.codes_from_column("ema_agree", np.array([-3, 0, 3, np.nan], np.float32))) == [0, 3, 6, -1]
    assert list(M.codes_from_column("weekday", np.array([0, 4, 5, 6], np.float32))) == [0, 4, -1, -1]
    assert list(M.codes_from_column("hour", np.array([0, 23], np.float32))) == [0, 23]
    assert M.bin_label("consec_dn", 5) == "5+" and M.bin_label("ema_agree", 0) == "-3"


def test_state_set_is_every_feature_but_how():
    assert "how" not in M.STATE_FEATURES and set(M.STATE_FEATURES) | {"how"} == set(F.FEATURES)
    bt = M.binning_table()
    assert len(bt) == len(F.FEATURES) - 1 and (bt["n_bins"] >= 2).all()
    n_def = int(bt["n_bins"].sum())
    assert n_def == 3 * len(M.CONT_FEATURES) + sum(M.DISCRETE.values())


def test_codes_pipeline_is_prefix_invariant():
    """Same idea as the engine's leakage test: features -> ranks -> codes of a truncated series equal the
    prefix of the full computation."""
    bars = _walk_bars(3200, step=3600, seed=5)
    full = M.codes_matrix(M.feature_matrix(F.compute_features(bars, step=3600)))
    assert (full[:, :-1] >= 0).any()
    for cut in (1500, 2600):
        pre = M.codes_matrix(M.feature_matrix(F.compute_features(bars.iloc[:cut].reset_index(drop=True), step=3600)))
        assert np.array_equal(pre, full[:cut])


# ------------------------------------------------------------------------------------------
# split A / B
# ------------------------------------------------------------------------------------------
def test_split_valid_purges_holding_period():
    t = 1000 + 10 * np.arange(100)
    r = np.ones(100)
    bh = np.full(100, 8.0)
    bnd = int(t[50])
    vA, vB = M.split_valid(t, r, bh, bnd)
    # signal i: entry bar i+1, exit bar i+8. A needs t[i+8] < bnd -> i + 8 <= 49 -> i <= 41
    assert vA[41] and not vA[42] and vA.sum() == 42
    assert not vB[48] and vB[49] and not vB[99] is False
    assert (vA & vB).sum() == 0
    r2 = r.copy()
    r2[10] = np.nan
    assert not M.split_valid(t, r2, bh, bnd)[0][10]


# ------------------------------------------------------------------------------------------
# event study on synthetic cells
# ------------------------------------------------------------------------------------------
def _synthetic_cell(n_inst, n_bars, edge_bin0=0.0, seed=0, n_feat=3, nbins=None, edge_share=1.0, other_offset=0.0):
    """Instruments with independent random codes; r ~ N(0,1) (+ edge in feature 0 bin 2 when edge_bin0).
    Bars 0..n/2 are part A, the rest part B; 5 bars per week."""
    rng = np.random.default_rng(seed)
    nbins = np.array(nbins if nbins is not None else [3] * n_feat + [1])
    w0 = 100
    nw = n_bars // 5 + 1
    agg = M.CellAgg(w0, nw, nbins=nbins)
    for k in range(n_inst):
        codes = np.stack([rng.integers(0, nb, n_bars) for nb in nbins], axis=1).astype(np.int8)
        codes[:, -1] = 0
        r = rng.normal(0, 1, n_bars)
        if edge_bin0 and k < int(round(edge_share * n_inst)):
            r = r + edge_bin0 * (codes[:, 0] == 2)
        else:
            r = r + other_offset
        wk = w0 + np.arange(n_bars) // 5
        part_a = np.arange(n_bars) < n_bars // 2
        agg.add(("x", "long", "A"), codes, r, wk, part_a)
        agg.add(("x", "long", "B"), codes, r, wk, ~part_a)
    return agg


def _table(agg):
    sA, sB = agg.stats(("x", "long", "A")), agg.stats(("x", "long", "B"))
    names, bins = agg.feature_of_row()
    df = pd.DataFrame({"tf": "H4", "feature": names, "bin": bins, "n_A": sA["n"], "mean_r_A": sA["mean"], "t_A": sA["t"],
                       "share_pos_A": sA["share_pos"], "n_B": sB["n"], "mean_r_B": sB["mean"], "t_B": sB["t"],
                       "share_pos_B": sB["share_pos"]})
    df["pass_A"] = M.pass_a(df)
    df["survivor"] = df["pass_A"] & M.pass_b(df)
    return df


def test_planted_edge_is_found_and_survives():
    agg = _synthetic_cell(n_inst=10, n_bars=6000, edge_bin0=0.30, seed=11)
    df = _table(agg)
    row = df[(df["feature"] == "f0") & (df["bin"] == 2)].iloc[0]
    assert row["mean_r_A"] > 0.2 and row["t_A"] > 4 and row["t_B"] > 4
    assert row["share_pos_A"] >= 0.9 and row["survivor"]
    # bins of the same feature without the edge do not survive; the planted bin has the largest t
    assert not df[(df["feature"] == "f0") & (df["bin"] < 2)]["survivor"].any()
    assert df[df["feature"] != "f3"].sort_values("t_A").iloc[-1]["bin"] == 2
    # the unconditional bin of the planted state also moves, but the other bins of feature 0 do not
    assert abs(df[(df["feature"] == "f0") & (df["bin"] == 0)].iloc[0]["mean_r_A"]) < 0.1


def test_planted_edge_in_few_instruments_fails_the_breadth_rule():
    agg = _synthetic_cell(n_inst=10, n_bars=6000, edge_bin0=0.50, seed=12, edge_share=0.3, other_offset=-0.05)
    df = _table(agg)
    row = df[(df["feature"] == "f0") & (df["bin"] == 2)].iloc[0]
    assert row["mean_r_A"] > 0 and row["share_pos_A"] < 0.6
    assert not row["pass_A"]


def test_pure_noise_survivors_at_about_the_chance_rate():
    # 60 independent noise cells x 20 features x 3 bins = 3,600 definitions, 6 instruments each
    dfs = []
    for seed in range(60):
        agg = _synthetic_cell(n_inst=6, n_bars=2400, seed=100 + seed, nbins=[3] * 20 + [1])
        d = _table(agg)
        dfs.append(d[d["feature"] != "f20"])
    df = pd.concat(dfs, ignore_index=True)
    assert len(df) == 3600
    t = df["t_A"].dropna()
    assert abs(t.mean()) < 0.25 and 0.85 < t.std() < 1.2            # calibrated clustered t
    frac2 = (t >= 2).mean()
    assert 0.010 < frac2 < 0.040                                  # about 0.023
    exp_a, exp_s = M.chance_expectations(len(df))
    assert exp_a == pytest.approx(3600 * 0.00135) and exp_s == pytest.approx(3600 * 0.00135 * 0.023)
    # expected: ~4.9 pass A (t >= 3 plus the other conditions), ~0.1 survivors
    assert df["pass_A"].sum() <= 16 and df["survivor"].sum() <= 1


def test_pass_rule_thresholds_and_d1_event_floor():
    base = {"mean_r_A": 0.1, "t_A": 3.2, "share_pos_A": 0.7, "mean_r_B": 0.05, "t_B": 2.1, "share_pos_B": 0.65}
    d = pd.DataFrame([dict(base, tf="H4", n_A=299), dict(base, tf="H4", n_A=300),
                      dict(base, tf="D1", n_A=99), dict(base, tf="D1", n_A=100),
                      dict(base, tf="H4", n_A=500, t_A=2.99), dict(base, tf="H4", n_A=500, share_pos_A=0.59),
                      dict(base, tf="H4", n_A=500, mean_r_A=0.0)])
    assert list(M.pass_a(d)) == [False, True, False, True, False, False, False]
    d2 = pd.DataFrame([base, dict(base, t_B=1.99), dict(base, share_pos_B=0.59), dict(base, mean_r_B=-0.01)])
    assert list(M.pass_b(d2)) == [True, False, False, False]


def test_aggregator_matches_pandas_groupby():
    rng = np.random.default_rng(5)
    n = 4000
    codes = np.stack([rng.integers(0, 3, n), rng.integers(0, 2, n), np.zeros(n, int)], axis=1).astype(np.int8)
    r = rng.normal(0.05, 1, n)
    wk = 500 + np.arange(n) // 7
    valid = rng.random(n) < 0.9
    agg = M.CellAgg(500, n // 7 + 1, nbins=[3, 2, 1])
    agg.add("k", codes, r, wk, valid)
    st = agg.stats("k")
    d = pd.DataFrame({"c": codes[:, 0], "r": r, "wk": wk})[valid]
    for b in range(3):
        g = d[d["c"] == b]
        assert st["n"][b] == len(g) and st["mean"][b] == pytest.approx(g["r"].mean())
        s = g.groupby("wk")["r"].sum()
        assert st["t"][b] == pytest.approx(s.mean() / (s.std(ddof=1) / np.sqrt(len(s))))
        assert st["weeks"][b] == len(s)
    assert st["n"][-1] == valid.sum()                       # ALL pseudo feature


# ------------------------------------------------------------------------------------------
# harness conventions (D-031)
# ------------------------------------------------------------------------------------------
def _ep(s):
    return int(pd.Timestamp(s).timestamp())


def test_first_good_year_h1_needs_hourly_steps():
    daily = _ep("2001-01-01") + 86400 * np.arange(1500)             # 1500 daily bars (2001-2005): not hourly
    hourly = _ep("2007-01-01") + 3600 * np.arange(3000)
    t = np.concatenate([daily, hourly])
    assert H.first_good_year_h1(t) == 2007
    assert H.first_good_year_h1(daily) is None and H.first_good_year_h1([]) is None
    four = _ep("2010-01-01") + 14400 * np.arange(2000)
    assert H.first_good_year_h1(four) is None
    short = _ep("2010-01-01") + 3600 * np.arange(900)
    assert H.first_good_year_h1(short) is None


def test_first_good_year_d1_flat_bars():
    n = 300
    t = _ep("2003-01-01") + 86400 * np.arange(n + 400)
    px = np.linspace(100, 110, n + 400)
    hi = px + 1.0
    lo = px - 1.0
    hi[:n] = lo[:n] = px[:n]                                         # 2003: every bar flat
    b = pd.DataFrame({"time": t, "open": px, "high": hi, "low": lo, "close": px})
    y = H.first_good_year_d1(b)
    assert y is not None and y >= 2004


def test_cell_boundary_fixed_or_quantile():
    fixed = H.BOUNDARY["long"]
    t_ok = np.linspace(fixed - 5e8, fixed + 3e8, 1000).astype(np.int64)      # ~62% before
    assert H.cell_boundary("long", [t_ok])[2] == "fixed"
    t_bad = np.linspace(fixed - 1e8, fixed + 5e8, 1000).astype(np.int64)     # ~17% before
    b, share, how = H.cell_boundary("long", [t_bad])
    assert how == "quantile" and share < 0.4
    assert pd.Timestamp(b, unit="s").day == 1 and pd.Timestamp(b, unit="s").hour == 0
    assert abs((t_bad < b).mean() - 0.6) < 0.05


def _spread_table(sym="TST", base=1.0, wide_hours=(0,), wide=40.0):
    tab = np.full((7, 24), base)
    for h in wide_hours:
        tab[:, h] = wide
    st = SpreadTable({sym: tab}, {sym: base}, {sym: 0.0001})
    return st


def test_effective_spread_h1_marks_failing_hours():
    st = _spread_table(wide_hours=(0, 1), wide=40)
    hourly, ov = H.hourly_table(st, "TST")
    t = 86400 * 7 * 100 + 3600 * np.arange(48)
    pts, ok = H.effective_spread_points(hourly, ov, t, "H1")
    hr = (t // 3600) % 24
    assert (ok == ~np.isin(hr, (0, 1))).all() and pts[hr == 0][0] == 40 and pts[hr == 5][0] == 1


def test_effective_spread_h4_d1_uses_first_good_hour():
    st = _spread_table(wide_hours=(0, 1), wide=40)
    hourly, ov = H.hourly_table(st, "TST")
    t = 86400 * 7 * 100 + 3600 * np.arange(0, 24, 4)               # H4 bars 00,04,...
    pts, ok = H.effective_spread_points(hourly, ov, t, "H4")
    assert ok.all() and (pts == 1).all()                            # 00:00 bar -> hour 02 spread
    pts_d, _ = H.effective_spread_points(hourly, ov, np.array([86400 * 7 * 100]), "D1")
    assert pts_d[0] == 1
    # factor: a spread of exactly 2x the median passes, above does not
    st2 = _spread_table(wide_hours=(0,), wide=2.0)
    h2, o2 = H.hourly_table(st2, "TST")
    assert H.effective_spread_points(h2, o2, np.array([86400 * 700]), "H1")[1][0]
    st3 = _spread_table(wide_hours=(0,), wide=2.01)
    h3, o3 = H.hourly_table(st3, "TST")
    assert not H.effective_spread_points(h3, o3, np.array([86400 * 700]), "H1")[1][0]


def test_h1_entries_in_failing_hours_are_not_taken():
    st = _spread_table(wide_hours=(0,), wide=40)
    n = 24 * 40
    bars = _walk_bars(n, step=3600, t0=86400 * 7 * 200)
    outs, nfail = H.unit_outcomes(bars, "TST", "H1", st, 0.0)
    hr = (bars["time"].to_numpy() // 3600) % 24
    skipped_signal = np.nonzero(hr[1:] == 0)[0]                      # signal i whose entry bar i+1 is hour 0
    for e, os_ in outs.items():
        for oc in (os_.long, os_.short):
            assert np.isnan(oc.r[skipped_signal]).all()
            ok_sig = np.nonzero(hr[1:] != 0)[0]
            ok_sig = ok_sig[(ok_sig < n - 300) & (ok_sig > 25)]
            assert np.isfinite(oc.r[ok_sig]).all()
    assert nfail == int((hr == 0).sum())


def test_h4_entry_cost_uses_good_hour_not_rollover_hour():
    st = _spread_table(wide_hours=(0,), wide=40)
    bars = _walk_bars(6 * 200, step=14400, t0=86400 * 7 * 200)
    cheap, _ = H.unit_outcomes(bars, "TST", "H4", st, 0.0)
    flat = _spread_table(wide_hours=(), wide=1)
    ref, _ = H.unit_outcomes(bars, "TST", "H4", flat, 0.0)
    for e in M.EXITS:
        assert np.allclose(cheap[e].long.r, ref[e].long.r, equal_nan=True)     # the wide hour never enters a cost
