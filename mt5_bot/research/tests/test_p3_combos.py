# -*- coding: utf-8 -*-
"""Tests of section 3h (research/p3_combos). SYNTHETIC FIXTURES (hand-built bars, seeded random walks) used only to test code."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_combos import base as B  # noqa: E402
from research.p3_combos import defs, features as FT, h2, pipeline as PL, sim as SM  # noqa: E402
from research.p3_indicators import kernel as K  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402
from research.tests.test_p3_levels import make_bars  # noqa: E402

NAN = np.nan
T0 = 1_262_304_000 + 3600 * 24 * 2           # a Monday 00:00


def flat(n, level=100.0):
    n = n + 300
    return pd.DataFrame({"time": T0 + 3600 * np.arange(n, dtype=np.int64), "open": level, "high": level, "low": level, "close": level,
                         "tick_volume": 1.0})


def setbar(b, i, o, h, l, c):
    b.loc[i, ["open", "high", "low", "close"]] = [o, h, l, c]
    return b


def row(i, side, sno, etype="market", price=NAN, stop=98.0, expire=0, A=2.0, sdist=NAN, oco=0):
    return {"i_sig": i, "side": side, "entry_type": etype, "entry_price": price, "stop_price": stop, "expire_bars": expire,
            "cancel_level": NAN, "cancel_side": 0, "natural_target": NAN, "A": A, "trend_ok": True, "session_ok": True,
            "uses_entry_open": False, "setup": "T%d" % sno, "sdist_a": sdist, "oco": oco, "sno": sno}


def table(rows):
    return B.order_signals(pd.DataFrame(rows, columns=B.COLS))


# ------------------------------------------------------------------------------------------ agree
def test_agree_hand_built():
    # setup 3 long at bar 10; setup 5 long at bar 8 (inside the 3 bars before: 7..10 window includes 8? window = bars 7..10) ->
    # agree(3 at 10) counts 5; setup 6 long at bar 6 is outside; setup 7 SHORT at bar 10 is another direction.
    s = table([row(10, 1, 3), row(8, 1, 5), row(6, 1, 6), row(10, -1, 7), row(9, 1, 3)])
    a = B.agree_counts(s["i_sig"], s["side"], s["sno"], 30)
    got = {(int(i), int(sd), int(n)): int(v) for i, sd, n, v in zip(s["i_sig"], s["side"], s["sno"], a)}
    assert got[(10, 1, 3)] == 1                     # setup 5 at bar 8 counts; own setup 3 at bar 9 does not; 6 at bar 6 is too old
    assert got[(8, 1, 5)] == 1                      # setup 6 at bar 6 is within bars 5..8
    assert got[(6, 1, 6)] == 0                      # nothing at or before bar 6 from another setup
    assert got[(10, -1, 7)] == 0                    # no other short signal
    assert got[(9, 1, 3)] == 2                      # window bars 6..9: setups 5 (bar 8) and 6 (bar 6); the own bar 10 is in the future
    # the window is exactly the signal bar and the 3 bars before it
    s2 = table([row(10, 1, 1), row(7, 1, 2), row(6, 1, 3)])
    a2 = dict(zip(s2["sno"], B.agree_counts(s2["i_sig"], s2["side"], s2["sno"], 30)))
    assert a2[1] == 1                               # bar 7 is inside (10-3), bar 6 is not
    # same bar counts, and two signals of ONE family count once
    s3 = table([row(5, 1, 1), row(5, 1, 2), row(4, 1, 2), row(3, 1, 2)])
    a3 = dict(zip(zip(s3["i_sig"], s3["sno"]), B.agree_counts(s3["i_sig"], s3["side"], s3["sno"], 30)))
    assert a3[(5, 1)] == 1 and a3[(5, 2)] == 1


def test_agree_no_lookahead_future_signals_do_not_count():
    s = table([row(10, 1, 3), row(12, 1, 4)])
    a = B.agree_counts(s["i_sig"], s["side"], s["sno"], 30)
    assert a[0] == 0 and a[1] == 1                  # the later signal sees the earlier one, not the other way round
    s_prefix = s[s["i_sig"] <= 10].reset_index(drop=True)
    assert B.agree_counts(s_prefix["i_sig"], s_prefix["side"], s_prefix["sno"], 11)[0] == a[0]


# ------------------------------------------------------------------------------------------ levels
def test_level_counting_hand_built():
    n = 20
    z = lambda v: np.full(n, v, float)           # noqa: E731
    series = {"1": [z(99.8), z(50.0)], "2": [z(100.2)], "3": [z(99.75), z(99.0)], "4": [z(NAN)], "5": [z(100.0)], "6": [], "7": [z(99.7)]}
    ref, A = np.array([100.0, 100.0, 100.0]), np.array([1.0, 1.0, 1.0])
    side = np.array([1, -1, 1])
    i = np.array([5, 5, 19])
    out = B.count_levels(series, i, side, ref, A)
    # long at 100, A = 1: support in [99.75, 100.0]: class 1 (99.8) yes, 2 (100.2 is above = not protective) no, 3 (99.75 = exactly 0.25 A) yes,
    # 4 NaN no, 5 (100.0 = at the entry) yes, 7 (99.7 too far) no -> 3
    assert out[0] == 3
    # short at 100: resistance in [100.0, 100.25]: class 2 (100.2) yes, class 5 (at it) yes, the rest are below -> 2
    assert out[1] == 2
    # the last bar has no bar i+1: no level can be read -> 0
    assert out[2] == 0
    # several levels of one class count once
    s2 = {"1": [z(99.9), z(99.8), z(99.85)]}
    assert B.count_levels(s2, np.array([3]), np.array([1]), np.array([100.0]), np.array([1.0]))[0] == 1


def test_level_counting_mirror_symmetry():
    n = 10
    z = lambda v: np.full(n, v, float)           # noqa: E731
    lo = {"1": [z(99.9)], "3": [z(99.8)], "5": [z(99.0)]}
    hi = {"1": [z(100.1)], "3": [z(100.2)], "5": [z(101.0)]}
    a = B.count_levels(lo, np.array([2]), np.array([1]), np.array([100.0]), np.array([1.0]))
    b = B.count_levels(hi, np.array([2]), np.array([-1]), np.array([100.0]), np.array([1.0]))
    assert a[0] == b[0] == 2


def test_levels_read_closed_bars_only_prefix_invariance_of_counts():
    bars = make_bars("H1", 1500, seed=5)
    full = _signals_and_features(bars)
    for k in (900, 1200):
        part = _signals_and_features(bars.iloc[:k].reset_index(drop=True))
        sig_p, (X_p, ag_p, lv_p) = part
        sig_f, (X_f, ag_f, lv_f) = full
        # rows whose signal bar is at least 2 bars before the cut (the signal table itself is prefix invariant: tested in the signal packages)
        mp = sig_p["i_sig"].to_numpy() <= k - 3
        key = lambda s: list(zip(s["i_sig"].to_numpy(), s["sno"].to_numpy(), s["side"].to_numpy()))        # noqa: E731
        kf = {kk: j for j, kk in enumerate(key(sig_f))}
        idx = np.array([kf[kk] for kk, m in zip(key(sig_p), mp) if m])
        assert len(idx) > 50
        np.testing.assert_array_equal(ag_p[mp], ag_f[idx])
        np.testing.assert_array_equal(lv_p[mp], lv_f[idx])


def _signals_and_features(bars):
    from research.p3_setups.signals import api  # noqa: F401
    st = pd.DataFrame(bars).copy()
    sig = B.merged_signals(st, "H1", "fx_major_minor")
    A = core_atr(st)
    sp = np.full(len(st), 0.00002)
    X, ag, lv = FT.for_instrument(st, "H1", sig, sp, A, 5)
    return sig, (X, ag, lv)


def core_atr(df):
    from sim.features import atr_wilder
    return atr_wilder(df)


# ------------------------------------------------------------------------------------------ features
def test_feature_prefix_invariance():
    bars = make_bars("H1", 2600, seed=11)
    sig_f, (X_f, _, _) = _signals_and_features(bars)
    assert X_f.shape[1] == len(FT.NAMES)
    for k in (1300, 2000, 2400):
        sig_p, (X_p, _, _) = _signals_and_features(bars.iloc[:k].reset_index(drop=True))
        kf = {kk: j for j, kk in enumerate(zip(sig_f["i_sig"], sig_f["sno"], sig_f["side"]))}
        m = np.array([i <= k - 3 for i in sig_p["i_sig"]])
        idx = np.array([kf[kk] for kk, mm in zip(zip(sig_p["i_sig"], sig_p["sno"], sig_p["side"]), m) if mm])
        assert len(idx) > 100
        np.testing.assert_allclose(X_p[m], X_f[idx], rtol=0, atol=0, equal_nan=True)


def test_feature_values_hand_built():
    # constant-range bars: A = 1, trend rising by 1 per bar -> closed-form feature values
    n = 700
    t = T0 + 3600 * np.arange(n, dtype=np.int64)
    c = 100.0 + np.arange(n, dtype=float)
    o, h, l = c - 0.5, c + 0.25, c - 0.75
    v = np.full(n, 10.0)
    v[600] = 40.0
    frame = pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": v})
    A = np.full(n, 1.0)
    sig = table([row(600, 1, 4, stop=c[600] - 2.0, A=1.0), row(600, -1, 4, stop=c[600] + 2.0, A=1.0)])
    sp = np.full(n, 0.1)
    X, ag, lv = FT.for_instrument(frame, "H1", sig, sp, A, 3)
    nm = {k: j for j, k in enumerate(FT.NAMES)}
    long_, short_ = X[0], X[1]
    assert long_[nm["setup"]] == 4 and long_[nm["side"]] == 1 and short_[nm["side"]] == -1
    assert long_[nm["hour"]] == (t[600] // 3600) % 24 and long_[nm["weekday"]] == ((t[600] // 86400) + 3) % 7
    assert long_[nm["stop_A"]] == pytest.approx(2.0)
    assert long_[nm["spread_over_stop"]] == pytest.approx(0.1 / 2.0)
    assert long_[nm["ret24_A"]] == pytest.approx(24.0) and short_[nm["ret24_A"]] == pytest.approx(-24.0)           # signed by side
    assert long_[nm["pos480"]] == pytest.approx(short_[nm["pos480"]] * -1)
    assert long_[nm["range_A"]] == pytest.approx(1.0)
    assert long_[nm["vol_ratio20"]] == pytest.approx(40.0 / ((19 * 10.0 + 40.0) / 20.0))        # mean of 20 bars ending at the bar
    assert long_[nm["A_pct250"]] == pytest.approx(1.0)                                              # all values equal: all <= A
    assert long_[nm["rsi14"]] == pytest.approx(50.0) and short_[nm["rsi14"]] == pytest.approx(-50.0)   # a pure rise: RSI 100
    assert long_[nm["asset_class"]] == 3


def test_stop_distance_floor_and_fixed():
    sig = table([row(5, 1, 1, stop=99.9, A=2.0), row(6, 1, 2, stop=90.0, A=2.0), row(7, 1, 3, stop=90.0, A=2.0, sdist=2.0)])
    ref = np.full(len(sig), 100.0)
    d = FT.stop_distance_a(sig, ref)
    assert d[0] == pytest.approx(0.5)               # floored at 0.5 A
    assert d[1] == pytest.approx(5.0)
    assert d[2] == pytest.approx(2.0)               # fixed distance wins


# ------------------------------------------------------------------------------------------ one-position rule across setups
def _run_merged(bars, rows, exit_="E1"):
    sig = table(rows)
    t = bars["time"].to_numpy(np.int64)
    swh, swl = core.swing_known(bars["high"].to_numpy(), bars["low"].to_numpy())
    n = len(bars)
    sa = K.signal_arrays(sig)
    res = K.run_arrays(bars["open"].to_numpy(), bars["high"].to_numpy(), bars["low"].to_numpy(), bars["close"].to_numpy(), np.zeros(n),
                       np.ones(n, bool), swh, swl, sa, K.EXITS[exit_])
    return sig, res


def test_one_position_first_signal_wins_across_setups():
    b = flat(60)
    # setup 9 signals at bar 4; setup 2 signals at bar 6 while setup 9's position is still open (flat prices: runs to 64 bars) -> blocked
    sig, res = _run_merged(b, [row(4, 1, 9), row(6, 1, 2), row(100, 1, 2)])
    st = dict(zip(zip(sig["i_sig"], sig["sno"]), res.status))
    assert st[(4, 9)] == 0
    assert st[(6, 2)] == 1                          # ST_BLOCKED: first signal wins although the later one has the lower number
    assert st[(100, 2)] == 0                        # after the first position left (time exit after 64 bars) the later signal trades


def test_one_position_same_bar_lower_setup_number_wins():
    b = flat(40)
    rows = [row(10, 1, 7), row(10, 1, 2), row(10, 1, 11)]
    sig, res = _run_merged(b, rows)
    assert list(sig["sno"]) == [2, 7, 11]           # table order = tie rule, whatever the order of construction
    assert list(res.status[:3]) == [0, 1, 1]        # the lowest number trades, the others are blocked at that bar
    assert res.i_ent[0] == 11
    # short and long of different setups at the same bar: still the lower number
    sig2, res2 = _run_merged(b, [row(10, -1, 3), row(10, 1, 1)])
    assert list(sig2["sno"]) == [1, 3] and list(res2.status) == [0, 1]


def test_oco_pairs_are_not_paired_across_setups():
    # I9-like pair of setup 22 (long, short) and a lone stop row of setup 23 on the same bar: never paired with the other setup
    rows = [row(5, 1, 22, "stop", 101.0, 99.0, 1, oco=1), row(5, -1, 22, "stop", 99.0, 101.0, 1, oco=1), row(5, -1, 23, "stop", 98.0, 100.0, 1, oco=1)]
    s = table(rows)
    assert list(s["oco"]) == [1, 1, 0]
    # a pair that loses one row (filtered) leaves a lone row that can sit next to the other setup's row without being paired
    s2 = table(rows[:1] + rows[2:])
    assert list(s2["oco"]) == [0, 0]
    # two pairs on one bar stay pairs
    rows2 = rows[:2] + [row(5, 1, 23, "stop", 102.0, 100.0, 1, oco=1), row(5, -1, 23, "stop", 98.0, 100.0, 1, oco=1)]
    assert list(table(rows2)["oco"]) == [1, 1, 1, 1]


def test_alone_equals_one_position_on_the_trades_that_are_taken_and_blocked_signals_run_alone():
    bars = make_bars("H1", 1800, seed=2)
    frame = pd.DataFrame(bars)
    sig = B.merged_signals(frame, "H1", "fx_major_minor")
    o, h, l, c = (frame[k].to_numpy(np.float64) for k in ("open", "high", "low", "close"))
    n = len(frame)
    sp = np.full(n, 0.00002)
    swh, swl = core.swing_known(h, l)
    sa = K.signal_arrays(sig)
    ok = np.ones(n, bool)
    one = K.run_arrays(o, h, l, c, sp, ok, swh, swl, sa, K.EXITS["E1"])
    alone = SM.run_alone(o, h, l, c, sp, ok, swh, swl, sa, K.EXITS["E1"])
    m = one.status == 0
    assert m.sum() > 20
    np.testing.assert_array_equal(one.fill[m], alone.fill[m])
    np.testing.assert_array_equal(one.exit_px[m], alone.exit_px[m])
    assert (alone.status[m] == 0).all()
    assert (alone.status == 1).sum() == 0           # nothing is blocked when every signal runs on its own
    assert (alone.status == 0).sum() > m.sum()      # and more signals trade


def test_rules_and_definition_counts():
    assert len(defs.h1_definitions()) == 16 and len(defs.h2_definitions()) == 3
    ag = np.array([0, 1, 2, 3, 5])
    lv = np.array([0, 2, 1, 3, 2])
    assert list(PL.rule_mask("C1", ag, lv)) == [False, False, True, True, True]
    assert list(PL.rule_mask("C2", ag, lv)) == [False, False, False, True, True]
    assert list(PL.rule_mask("C3", ag, lv)) == [False, True, False, True, True]
    assert list(PL.rule_mask("C4", ag, lv)) == [False, False, False, True, True]


# ------------------------------------------------------------------------------------------ H2: thirds, part B isolation
def test_split_thirds():
    t = np.arange(900, dtype=np.int64) * 86400
    cut, fit, last = h2.split_thirds(t)
    assert abs(fit.mean() - 2 / 3) < 0.01
    assert (t[fit] <= cut).all() and (t[last] > cut).all() and (fit ^ last).all()
    assert cut == pytest.approx(np.quantile(t.astype(float), 2 / 3))


def _fake_cell(tmp_path, tf="H1", track="long", group="fx_cross", n=3, bnd=2_000_000):
    from research.p3_setups.sim.pipeline import cell_dir
    d = cell_dir(tmp_path, tf, track, group)
    d.mkdir(parents=True)
    rng = np.random.default_rng(0)
    names = []
    for k in range(n):
        m = 400
        t_sig = np.sort(rng.integers(1_000_000, 3_000_000, m)).astype(np.int64)
        te = t_sig + 3600
        X = rng.normal(size=(m, len(FT.NAMES))).astype(np.float32)
        X[:, 0] = rng.integers(1, 30, m)
        X[:, 17] = 3
        nm = "%03d_X" % k
        np.savez(d / (nm + ".h2.npz"), X=X, status_n=np.zeros(m, np.int8), t_ent_n=te, r_n=rng.normal(size=m).astype(np.float32), t_sig=t_sig,
                 agree=np.zeros(m, np.int16), levels=np.zeros(m, np.int16), sno=X[:, 0].astype(np.int16), s_side=np.ones(m, np.int64))
        np.save(d / (nm + ".pred.npy"), rng.normal(size=m).astype(np.float32))
        names.append(nm)
    return [{"track": track, "group": group, "names": names, "boundary_epoch": bnd, "cell_id": 0}]


def test_part_split_by_entry_time_and_part_b_guard(tmp_path):
    cells = _fake_cell(tmp_path)
    g = h2.PartBGuard()
    A = h2.load_rows(str(tmp_path), "H1", cells, "A", g)
    assert (A["t_ent"] < 2_000_000).all() and len(A["y"]) > 0
    with pytest.raises(AssertionError):
        h2.load_rows(str(tmp_path), "H1", cells, "B", g)                 # part B before the freeze
    assert g.b_reads == 0
    # a part-B row among the part-A rows is refused by the fit
    B_rows = dict(A)
    bad_t = A["t_ent"].copy()
    bad_t[0] = 2_500_000
    A_bad = {**A, "t_ent": bad_t}
    with pytest.raises(AssertionError):
        h2.fit_and_freeze(A_bad, "H1", h2.PartBGuard(), boundary_of_row=np.full(len(bad_t), 2_000_000))
    assert not g.frozen
    fro, last, p_last = h2.fit_and_freeze({**A, "t_ent": A["t_ent"]}, "H1", g, boundary_of_row=np.full(len(A["y"]), 2_000_000))
    assert g.frozen and fro.frozen and len(p_last) == last.sum()
    assert fro.thresholds["K3"] == 0.0 and fro.thresholds["K1"] >= fro.thresholds["K2"]
    # the model never saw the last third: fit rows are exactly the signal dates <= cut
    cut, fit, lastm = h2.split_thirds(A["t_sig"])
    assert fro.cut == cut and (lastm == last).all()
    Bm = h2.load_rows(str(tmp_path), "H1", cells, "B", g, with_pred=True)
    assert (Bm["t_ent"] >= 2_000_000).all() and g.b_reads == 1 and len(Bm["pred"]) == len(Bm["y"])
    with pytest.raises(AssertionError):                                     # fitting after the freeze is not possible either
        h2.fit_and_freeze(A, "H1", g)


def test_model_settings_are_the_specified_ones():
    p = h2.MODEL_PARAMS
    assert (p["max_iter"], p["learning_rate"], p["max_depth"], p["min_samples_leaf"], p["l2_regularization"], p["random_state"]) == (
        200, 0.05, 4, 200, 1.0, 20261212)
    assert p["early_stopping"] is False
    assert h2.QUANTILES == {"K1": 0.90, "K2": 0.75}


def test_rank_corr_and_deciles():
    rng = np.random.default_rng(1)
    p = rng.normal(size=5000)
    y = p + rng.normal(size=5000)
    assert h2.rank_corr(p, y) > 0.5
    d = h2.decile_table(p, y, "H1", "B")
    assert len(d) == 10 and d["n"].sum() == 5000 and (np.diff(d["mean_r"]) > -0.5).all() and d["mean_r"].iloc[-1] > d["mean_r"].iloc[0]


def test_judge_rows_thresholds():
    n = 300
    rng = np.random.default_rng(3)
    t_sig = np.sort(rng.integers(0, 2000, n)) * 86400 + 1_000_000_000
    tr = {"r": np.abs(rng.normal(0.3, 0.2, n)) + 0.1, "t_entry": t_sig + 3600, "t_sig": t_sig, "inst": rng.integers(0, 5, n), "stop_a": np.ones(n),
          "floor": np.zeros(n, bool)}
    bnd = int(np.quantile(tr["t_entry"], 0.6))
    cut = float(np.quantile(t_sig[tr["t_entry"] < bnd], 2 / 3))
    j = h2.judge_rows("H1", {}, "K3", tr, cut, bnd)
    assert j["mean_r_L"] > 0 and j["n_L"] < 100 and not j["pass_L"]       # fewer than 100 trades fails the last-third criterion
    assert h2.nmin_last_a("D1") == 40 and h2.nmin_last_a("H4") == 100


# ------------------------------------------------------------------------------------------ v1.11: H1b / H2b reduced base
def test_reduced_base_has_no_removed_family_and_agree_ignores_them():
    bars = pd.DataFrame(make_bars("H1", 3000, seed=7))
    full = B.merged_signals(bars, "H1", "fx_major_minor")
    red = B.merged_signals(bars, "H1", "fx_major_minor", exclude=defs.REMOVED_B)
    gone = {B.SNO[s] for s in defs.REMOVED_B}
    assert gone <= set(full["sno"].unique())                      # the fixture does contain the removed families
    assert not (set(red["sno"].unique()) & gone) and not red["setup"].isin(defs.REMOVED_B).any()
    keep = full[~full["sno"].isin(gone)].reset_index(drop=True)
    assert len(keep) == len(red) and (keep["i_sig"].to_numpy() == red["i_sig"].to_numpy()).all()
    assert (keep["sno"].to_numpy() == red["sno"].to_numpy()).all()            # setup numbers unchanged by the reduction
    n = len(bars)
    a_red = B.agree_counts(red["i_sig"], red["side"], red["sno"], n)
    a_keep_of_full = B.agree_counts(full["i_sig"], full["side"], full["sno"], n)[~full["sno"].isin(gone).to_numpy()]
    assert (a_red <= a_keep_of_full).all() and (a_red < a_keep_of_full).any()   # the removed families no longer count
    # agree on the reduced base never exceeds the number of remaining other setups
    assert a_red.max() <= B.NSET - len(gone) - 1
    assert not (red["oco"] == 1).any() or not red["sno"].isin(gone).any()


def test_h1b_h2b_definitions_and_rules():
    d1, d2 = defs.h1_defs_of("b"), defs.h2_defs_of("b")
    assert len(d1) == 16 and len(d2) == 3
    assert {r for r, _, _ in d1} == {"C1b", "C2b", "C3b", "C4b"} and {r for r, _, _ in d2} == {"K1b", "K2b", "K3b"}
    assert len(defs.h1_defs_of("")) == 16 and {r for r, _, _ in defs.h1_defs_of("")} == {"C1", "C2", "C3", "C4"}
    ag, lv = np.array([0, 2, 3]), np.array([2, 0, 2])
    for r in ("C1", "C2", "C3", "C4"):
        assert list(PL.rule_mask(r + "b", ag, lv)) == list(PL.rule_mask(r, ag, lv))
    assert defs.variant_id("C1b", "none", "E1", "H1", "long", "fx_cross") != defs.variant_id("C1", "none", "E1", "H1", "long", "fx_cross")
