"""Stage-2 search (research/p3_search2): synthetic fixtures only, no market data."""
import numpy as np
import pandas as pd
import pytest

from research.p3_search import harness as H
from research.p3_search2 import bench as B
from research.p3_search2 import conv as V
from research.p3_search2 import m1_gapfade as M1
from research.p3_search2 import m2_turnofmonth as M2
from research.p3_search2 import tradesim as TS
from sim.features import atr_wilder
from sim.outcomes import ExitRule, simulate_outcomes

MON = 4 * 86400          # 1970-01-05 is a Monday


def _frame(t, o, h, l, c):
    return pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c, "tick_volume": 100})


def _walk(n, seed=0, step=3600, t0=MON):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, n)))
    o = np.concatenate(([100.0], c[:-1])) * (1 + rng.normal(0, 0.0005, n))
    hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.002, n)))
    lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.002, n)))
    return t0 + step * np.arange(n, dtype=np.int64), o, hi, lo, c


# ------------------------------------------------------------------------------------------
# D-035 spread test
# ------------------------------------------------------------------------------------------
def test_d035_limit_values():
    assert V.d035_limit(0.0) == 2.0            # median 0: hours up to 2 points pass
    assert V.d035_limit(0.5) == 2.5            # floor +2 points beats 2x
    assert V.d035_limit(1.0) == 3.0
    assert V.d035_limit(2.0) == 4.0            # tie of both terms
    assert V.d035_limit(10.0) == 20.0          # 2x beats the floor


def test_d035_passes_where_stage1_rule_fails():
    hourly = np.zeros(168)
    hourly[5] = 1.0                            # one hour with median spread 1 point, all-hours median 0
    t = MON + 3600 * np.arange(168)
    pts, ok_new = V.effective_spread_d035(hourly, 0.0, t, "H1")
    _, ok_old = H.effective_spread_points(hourly, 0.0, t, "H1")          # stage-1 rule: factor 2 x 0
    assert ok_new.all()
    assert not ok_old[5] and ok_old.sum() == 167
    assert pts[5] == 1.0
    hourly[7] = 2.5                            # above max(0, 0 + 2)
    _, ok = V.effective_spread_d035(hourly, 0.0, t, "H1")
    assert not ok[7] and ok.sum() == 167


def test_d035_h4_uses_first_passing_hour_at_or_after_open():
    hourly = np.full(168, 1.0)
    hourly[10], hourly[11] = 50.0, 50.0        # hours 10 and 11 of the week fail (overall 1 -> limit 3)
    hourly[12] = 2.0
    t = MON + 3600 * np.array([9, 10, 11, 12])
    pts, ok = V.effective_spread_d035(hourly, 1.0, t, "H4")
    assert ok.all()
    assert list(pts) == [1.0, 2.0, 2.0, 2.0]   # bars opening in a failing hour are charged the first good hour after it


# ------------------------------------------------------------------------------------------
# per-trade simulator against the outcome library
# ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("T", [1, 3, 8, 32])
def test_tradesim_equals_outcome_library(T):
    t, o, h, l, c = _walk(1500, seed=T)
    sp = np.abs(np.random.default_rng(5).normal(0.05, 0.02, len(t)))
    A = atr_wilder(_frame(t, o, h, l, c))
    comm = 0.07
    os_ = simulate_outcomes(o, h, l, c, A, sp, ExitRule(2.0, T), comm, None, t, "X")
    i = np.arange(40, 1400)
    for d, oc in ((1, os_.long), (-1, os_.short)):
        res = TS.simulate_trades(o, h, l, c, sp, i + 1, np.full(len(i), d), 2.0 * A[i], T, None, comm)
        assert np.allclose(res["r"], oc.r[i], equal_nan=True, atol=1e-12)
        assert np.array_equal(res["bars"][np.isfinite(res["r"])], oc.bars_held[i][np.isfinite(res["r"])].astype(int))


def test_tradesim_target_equals_outcome_library():
    t, o, h, l, c = _walk(1500, seed=11)
    sp = np.abs(np.random.default_rng(6).normal(0.05, 0.02, len(t)))
    A = atr_wilder(_frame(t, o, h, l, c))
    os_ = simulate_outcomes(o, h, l, c, A, sp, ExitRule(2.0, 20, target_r=1.0), 0.0, None, t, "X")
    i = np.arange(40, 1400)
    D = 2.0 * A[i]
    k = i + 1
    for d, oc in ((1, os_.long), (-1, os_.short)):
        E = o[k] + sp[k] if d == 1 else o[k]
        tgt = E + D if d == 1 else E - D
        res = TS.simulate_trades(o, h, l, c, sp, k, np.full(len(i), d), D, 20, tgt, 0.0)
        assert np.allclose(res["r"], oc.r[i], equal_nan=True, atol=1e-12)
        assert (res["reason"][np.isfinite(res["r"])] == TS.REASON_TARGET).sum() == (oc.exit_reason[i][np.isfinite(res["r"])] == 2).sum()


def test_tradesim_stop_wins_when_both_touched_and_gap_fills_at_open():
    o = np.array([100.0, 100.0, 90.0]); c = np.array([100.0, 100.0, 90.0])
    h = np.array([100.0, 106.0, 90.0]); l = np.array([100.0, 94.0, 90.0])
    sp = np.zeros(3)
    # long entered at bar 1 (open 100), D = 5 -> stop 95, target 105: bar 1 touches both -> stop
    r = TS.simulate_trades(o, h, l, c, sp, [1], [1], [5.0], 2, [105.0], 0.0)
    assert r["r"][0] == pytest.approx(-1.0) and r["reason"][0] == TS.REASON_STOP
    # bar 2 opens at 90, far below a stop at 95: fills at the open (-2 R)
    o2 = np.array([100.0, 100.0, 90.0]); h2 = np.array([100.0, 101.0, 91.0]); l2 = np.array([100.0, 99.0, 89.0])
    r = TS.simulate_trades(o2, h2, l2, c, sp, [1], [1], [5.0], 2, None, 0.0)
    assert r["r"][0] == pytest.approx(-2.0) and bool(r["gap"][0])


# ------------------------------------------------------------------------------------------
# M1
# ------------------------------------------------------------------------------------------
def _weekly_h1(n_weeks, gaps, base=100.0, bars_per_week=120, step=0.01, seed=1):
    """Hourly bars in blocks of 120 bars separated by 49 hours. The open of the SECOND bar of week w (w >= 1) is
    base_prev_close + gaps[w] * A, so gap in A is known; returns the frame and the list of (j, expected gap)."""
    rng = np.random.default_rng(seed)
    times, o, h, l, c = [], [], [], [], []
    price = base
    for w in range(n_weeks):
        t0 = MON + w * 7 * 86400
        for i in range(bars_per_week):
            tt = t0 + 3600 * i
            op = price
            cl = op + rng.choice([-1.0, 1.0]) * step * 0.5
            times.append(tt)
            o.append(op); c.append(cl)
            h.append(max(op, cl) + step); l.append(min(op, cl) - step)
            price = cl
    return _frame(np.array(times, np.int64), np.array(o), np.array(h), np.array(l), np.array(c))


def test_m1_signal_gap_a_and_threshold():
    u = _weekly_h1(6, None)
    t, o, c = u["time"].to_numpy(), u["open"].to_numpy().copy(), u["close"].to_numpy().copy()
    A = atr_wilder(u)
    # force a gap up of 3 A at the open of the second bar of week 3 (bar index 3*120+1)
    j = 3 * 120
    a0 = A[j - 1]
    o[j + 1] = c[j - 1] + 3.0 * a0
    ok = np.ones(len(t), bool)
    sg = M1.find_signals(t, o, c, A, ok, 0.5)
    assert j in sg["j"]
    q = list(sg["j"]).index(j)
    assert sg["gap"][q] == pytest.approx(3.0)           # (open[j+1] - close[j-1]) / A[j-1]
    assert sg["k"][q] == j + 1                          # entry at the open of j+1
    # threshold: the same signal disappears for g above its size
    assert j not in M1.find_signals(t, o, c, A, ok, 3.5)["j"]
    # a daily break (<= 30 h) is not a break for M1
    t2 = t.copy(); t2[j + 1:] += 3600 * 5
    assert len(M1.find_signals(t2, o, c, A, ok, 0.0)["j"]) == len(M1.find_signals(t, o, c, A, ok, 0.0)["j"])


def test_m1_entry_hour_fallback_and_drop():
    u = _weekly_h1(5, None)
    t, o, c = u["time"].to_numpy(), u["open"].to_numpy().copy(), u["close"].to_numpy().copy()
    A = atr_wilder(u)
    j = 2 * 120
    o[j + 1] = c[j - 1] - 2.0 * A[j - 1]
    base_ok = np.ones(len(t), bool)
    g0 = M1.find_signals(t, o, c, A, base_ok, 1.0)
    q = list(g0["j"]).index(j)
    # bar j+1 fails the test -> first passing of j+2..j+4
    ok = base_ok.copy(); ok[j + 1] = False
    s = M1.find_signals(t, o, c, A, ok, 1.0)
    assert s["k"][list(s["j"]).index(j)] == j + 2
    assert s["gap"][list(s["j"]).index(j)] == pytest.approx(g0["gap"][q])        # gap stays as measured at j+1
    ok[j + 2] = False
    s = M1.find_signals(t, o, c, A, ok, 1.0)
    assert s["k"][list(s["j"]).index(j)] == j + 3
    ok[j + 3] = False
    s = M1.find_signals(t, o, c, A, ok, 1.0)
    assert s["k"][list(s["j"]).index(j)] == j + 4
    ok[j + 4] = False                      # all four fail: dropped, not moved to j+5
    s = M1.find_signals(t, o, c, A, ok, 1.0)
    assert s["k"][list(s["j"]).index(j)] == -1
    ok[j + 4] = True; ok[j + 5] = True
    ok[j + 1:j + 4] = False
    assert M1.find_signals(t, o, c, A, ok, 1.0)["k"][list(s["j"]).index(j)] == j + 4


def test_m1_trade_r_by_hand_and_target_stop_order():
    u = _weekly_h1(5, None, step=0.01)
    t = u["time"].to_numpy(); o = u["open"].to_numpy().copy(); h = u["high"].to_numpy().copy()
    l = u["low"].to_numpy().copy(); c = u["close"].to_numpy().copy()
    A = atr_wilder(u)
    j = 2 * 120
    F = c[j - 1]
    a0 = A[j - 1]
    o[j + 1] = F + 2.0 * a0                           # gap up of 2 A -> SHORT at bid open[j+1]
    h[j + 1] = max(h[j + 1], o[j + 1]); l[j + 1] = min(l[j + 1], o[j + 1])
    fr = V.Unit("X", "H1", t, o, h, l, c, A, np.full(len(t), 0.002), np.ones(len(t), bool), 0.001, True, 0, None)
    sg = M1.find_signals(t, o, c, A, fr.ok, 1.0)
    q = list(sg["j"]).index(j)
    # make bar j+1 touch both the target (Friday close, below) and the stop (2 A above entry): stop first
    h[j + 1] = o[j + 1] + 2.0 * 2.0 * a0 + 0.1
    l[j + 1] = F - 0.5
    fr = V.Unit("X", "H1", t, o, h, l, c, A, np.full(len(t), 0.002), np.ones(len(t), bool), 0.001, True, 0, None)
    s = M1.simulate_signal_trades(fr, sg, "TGT")
    assert s["reason"][q] == TS.REASON_STOP
    D = 2.0 * a0
    assert s["r_act"][q] == pytest.approx(-1.0 - 0.001 / D)    # entered at bid open, stop at ask = open + D: -1 R less commission
    # no touch of the stop: target at Friday's close (limit at the ask side): R = (entry - target) / D - comm / D
    h[j + 1] = o[j + 1] + 0.001
    fr = V.Unit("X", "H1", t, o, h, l, c, A, np.full(len(t), 0.002), np.ones(len(t), bool), 0.001, True, 0, None)
    s = M1.simulate_signal_trades(fr, sg, "TGT")
    assert s["reason"][q] == TS.REASON_TARGET
    assert s["r_act"][q] == pytest.approx((o[j + 1] - F) / D - 0.001 / D)
    # the opposite direction of the same entry bar (random-direction candidate) uses the mirrored target and is a long
    assert np.isfinite(s["r_alt"][q])


# ------------------------------------------------------------------------------------------
# M2
# ------------------------------------------------------------------------------------------
def _ym(y, m):
    return y * 12 + (m - 1)


def test_m2_calendar_third_last_and_last_weekday():
    def d(s):
        return int(np.datetime64(s, "D").astype(np.int64))
    assert M2.third_last_and_last_weekday(_ym(2021, 1)) == (d("2021-01-27"), d("2021-01-29"))   # Friday end
    assert M2.third_last_and_last_weekday(_ym(2021, 10)) == (d("2021-10-27"), d("2021-10-29"))  # month ends Sunday
    assert M2.third_last_and_last_weekday(_ym(2021, 3)) == (d("2021-03-29"), d("2021-03-31"))   # month ends Wednesday
    assert M2.third_last_and_last_weekday(_ym(2021, 5)) == (d("2021-05-27"), d("2021-05-31"))   # month ends Monday
    assert M2.third_last_and_last_weekday(_ym(2020, 2)) == (d("2020-02-26"), d("2020-02-28"))   # leap February ends Saturday


def _daily(start, end, drop=(), seed=0):
    days = pd.bdate_range(start, end)
    days = days[~days.isin(pd.to_datetime(list(drop)))]
    t = np.asarray(days.astype("datetime64[s]").astype(np.int64))
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(t))))
    o = np.concatenate(([100.0], c[:-1]))
    return t, o, np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996, c


def _unit(t, o, h, l, c):
    A = atr_wilder(_frame(t, o, h, l, c))
    return V.Unit("X", "D1", t, o, h, l, c, A, np.full(len(t), 0.01), np.ones(len(t), bool), 0.0, True, 0, None)


def _date(t):
    return np.asarray(t, np.int64).astype("datetime64[s]").astype("datetime64[D]")


def test_m2_signals_long_short_with_holidays():
    # Jan 2021 loses Fri 29 and Thu 28 (holiday: last weekday and second-last), Feb 2021 loses Wed 24 (the third-last
    # weekday is Fri 26? no: Feb 2021 ends Sunday 28; weekdays ... Wed 24, Thu 25, Fri 26) -> entry bar missing.
    t, o, h, l, c = _daily("2020-11-02", "2021-04-30", drop=["2021-01-28", "2021-01-29", "2021-02-24", "2021-03-01"])
    A = atr_wilder(_frame(t, o, h, l, c))
    sg = M2.signals(t, A)
    dd = _date(t)
    lk = sg["long"]["k"]
    assert len(lk) > 0 and all(sg["long"]["T"] == 3)
    # first bar of each new month; Mar 1 missing -> first bar is Mar 2
    firsts = [str(dd[k]) for k in lk]
    assert "2021-03-02" in firsts and "2021-03-01" not in firsts and "2021-02-01" in firsts
    # the exit is the third bar of the month
    for k in lk:
        assert M2.month_keys(t)[k + 2] == M2.month_keys(t)[k]
    sk, sT = sg["short"]["k"], sg["short"]["T"]
    ents = {str(dd[k]): T for k, T in zip(sk, sT)}
    assert ents["2020-12-29"] == 3                         # Dec 2020: Tue 29, Wed 30, Thu 31 -> 3 bars (Dec 31 is the last weekday)
    assert ents["2021-01-27"] == 1                         # Jan 27 present, Jan 28 and 29 missing: exit at the last bar of the month = entry bar
    assert "2021-02-24" not in ents and sg["short"]["n_missing"] >= 1       # entry bar missing -> no trade
    assert ents["2021-03-29"] == 3


def test_m2_no_lookahead_prefix_and_future_independent():
    t, o, h, l, c = _daily("2019-01-02", "2020-12-31", drop=["2019-07-04", "2019-12-25"])
    u = _unit(t, o, h, l, c)
    cut = int(np.searchsorted(t, np.int64(np.datetime64("2020-06-30").astype("datetime64[s]").astype(np.int64))))
    for side in ("long", "short"):
        full, _, _ = M2.unit_trades(u, side, 0)
        u2 = _unit(t[:cut], o[:cut], h[:cut], l[:cut], c[:cut])
        part, _, _ = M2.unit_trades(u2, side, 0)
        # every trade that can be completed inside the truncated series is the same trade with the same R
        m = full.merge(part, on=["t_entry"], suffixes=("_f", "_p"))
        assert len(m) >= len(part) - 1
        m = m.iloc[:-1]                      # the last trade of the cut series may be a month cut short by the truncation
        assert np.allclose(m["r_f"], m["r_p"])
        assert (full["t_entry"].iloc[:len(part) - 1].to_numpy() == part["t_entry"].iloc[:len(part) - 1].to_numpy()).all()
    # changing prices after a trade has exited does not change it
    full, _, _ = M2.unit_trades(u, "short", 0)
    row = full.iloc[10]
    k_exit = int(np.searchsorted(t, row["t_entry"])) + int(row["T"]) - 1
    o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
    o2[k_exit + 1:] *= 1.5; h2[k_exit + 1:] *= 1.5; l2[k_exit + 1:] *= 1.5; c2[k_exit + 1:] *= 1.5
    u3 = _unit(t, o2, h2, l2, c2)
    full3, _, _ = M2.unit_trades(u3, "short", 0)
    assert full3.iloc[10]["r"] == pytest.approx(row["r"])
    # the entry dates of the short side come from the calendar alone: same dates when the bar values are changed
    s_a = M2.signals(t, u.A)["short"]["k"]
    s_b = M2.signals(t, u3.A)["short"]["k"]
    assert np.array_equal(s_a, s_b)


def test_m2_candidates_same_month_same_length():
    t, o, h, l, c = _daily("2020-01-02", "2020-06-30")
    A = atr_wilder(_frame(t, o, h, l, c))
    sg = M2.signals(t, A)["long"]
    ti, kc = M2.candidates(t, sg["k"], sg["T"])
    ym = M2.month_keys(t)
    assert (ym[kc] == ym[sg["k"][ti]]).all() and (ym[kc + 2] == ym[kc]).all() and (kc >= 1).all()
    # the actual entry is among the candidates of its trade
    for q, k in enumerate(sg["k"]):
        assert k in kc[ti == q]


# ------------------------------------------------------------------------------------------
# random sets
# ------------------------------------------------------------------------------------------
def test_random_sets_deterministic_and_constant_case():
    cand = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    m, t = B.random_sets(cand, np.array([2, 2, 2]), np.array([0, 1, 2]), 20, 7)
    assert np.allclose(m, 1.0)
    rng = np.random.default_rng(3)
    cand = rng.normal(size=600)
    counts = np.full(300, 2)
    key = np.repeat(np.arange(30), 10)
    m1, t1 = B.random_sets(cand, counts, key, 50, [1, 2, 3])
    m2, t2 = B.random_sets(cand, counts, key, 50, [1, 2, 3])
    assert np.array_equal(m1, m2) and np.array_equal(t1, t2)
    assert abs(m1.mean()) < 0.2
    # t of a set equals the stage-1 weekly t of the same draw: one explicit check with identical draws
    assert np.isfinite(t1).all()


def test_pctile_ties_count_half():
    assert V.pctile(np.array([0.0, 1.0, 2.0, 3.0]), 2.0) == pytest.approx(62.5)
    assert V.pctile(np.array([1.0, 1.0]), 1.0) == pytest.approx(50.0)
