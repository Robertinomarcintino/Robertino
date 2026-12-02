import math

import pytest

from sim import score as S

MIN = dict(win_rate=0.40, profit_factor=1.30, reward_to_risk=1.20, max_drawdown=0.15,
           return_over_dd=1.0, profitable_month_share=0.60, best_month_share=0.25, n_episodes=200)
EXC = dict(win_rate=0.65, profit_factor=2.20, reward_to_risk=3.00, max_drawdown=0.05,
           return_over_dd=3.0, profitable_month_share=0.85, best_month_share=0.25, n_episodes=200)
STRESS_OK = {"profit_factor": 1.15, "total_net_profit": 1.0}


def test_table_is_exactly_the_plan():
    t = S.THRESHOLDS
    assert (t["T1"].minimum, t["T1"].excellent) == (0.40, 0.65)
    assert (t["T2"].minimum, t["T2"].excellent) == (1.30, 2.20)
    assert (t["T3"].minimum, t["T3"].excellent) == (1.20, 3.00)
    assert (t["T4"].minimum, t["T4"].excellent, t["T4"].op) == (0.15, 0.05, "<=")
    assert (t["T5"].minimum, t["T5"].excellent) == (1.0, 3.0)
    assert (t["T6"].minimum, t["T6"].excellent) == (0.60, 0.85)
    assert (t["T7"].minimum, t["T7"].op) == (0.25, "<=")
    assert t["T8"].minimum == 1.15
    assert S.T9_MIN_TRADES["validation"] == 200 and S.T9_MIN_TRADES["sealed"] == 60
    assert sum(S.SCORE_WEIGHTS.values()) == pytest.approx(1.0)
    with pytest.raises(TypeError):
        S.THRESHOLDS["T1"] = None  # frozen


def test_score_all_minimum_is_20_and_all_excellent_is_100():
    assert S.score(MIN) == pytest.approx(20.0)
    assert S.score(EXC) == pytest.approx(100.0)


def test_score_hand_value_one_metric_halfway():
    # PF halfway: u = 0.5 -> s = 0.6 ; others at minimum s=0.2 -> 100 * 0.6^0.2 * 0.2^0.8
    m = dict(MIN, profit_factor=1.75)
    assert S.score(m) == pytest.approx(100 * 0.6 ** 0.20 * 0.2 ** 0.80)


@pytest.mark.parametrize("metric,lo,hi", [
    ("win_rate", 0.30, 0.70), ("profit_factor", 1.0, 3.0), ("reward_to_risk", 1.0, 4.0),
    ("max_drawdown", 0.20, 0.0), ("return_over_dd", 0.5, 4.0), ("profitable_month_share", 0.5, 0.95)])
def test_score_monotonic_and_clipped(metric, lo, hi):
    n = 41
    vals = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    scores = [S.score(dict(MIN, **{metric: v})) for v in vals]
    assert all(b >= a - 1e-12 for a, b in zip(scores, scores[1:]))
    # below minimum earns nothing less than the minimum score; beyond excellent earns nothing extra
    assert scores[0] == pytest.approx(20.0)
    ex = S.score(dict(MIN, **{metric: EXC[metric]}))
    assert scores[-1] == pytest.approx(ex)


def test_inf_is_clipped_to_excellent_and_nan_is_refused():
    assert S.sub_score("profit_factor", math.inf) == pytest.approx(1.0)
    assert S.score(dict(EXC, profit_factor=math.inf, reward_to_risk=math.inf, return_over_dd=math.inf)) == pytest.approx(100)
    with pytest.raises(ValueError):
        S.score(dict(EXC, win_rate=math.nan))


# ----------------------------------------------------------------- gates
def test_gates_exactly_at_threshold_pass():
    rep = S.gates(MIN, "validation", STRESS_OK)
    assert rep["passed"] and not rep["failed"]
    assert all(g["passed"] for g in rep["gates"].values())


@pytest.mark.parametrize("metric,bad", [
    ("win_rate", 0.3999), ("profit_factor", 1.2999), ("reward_to_risk", 1.1999),
    ("max_drawdown", 0.1501), ("return_over_dd", 0.9999), ("profitable_month_share", 0.5999),
    ("best_month_share", 0.2501), ("n_episodes", 199)])
def test_gates_just_beyond_threshold_fail(metric, bad):
    rep = S.gates(dict(MIN, **{metric: bad}), "validation", STRESS_OK)
    assert not rep["passed"] and len(rep["failed"]) == 1


def test_gate_nan_fails_and_inf_passes():
    assert not S.gates(dict(MIN, win_rate=math.nan), "validation", STRESS_OK)["passed"]
    assert S.gates(dict(MIN, profit_factor=math.inf, reward_to_risk=math.inf,
                        return_over_dd=math.inf), "validation", STRESS_OK)["passed"]
    assert not S.gates(dict(MIN, best_month_share=math.inf), "validation", STRESS_OK)["passed"]


def test_t8_missing_is_not_evaluated_and_not_a_pass():
    rep = S.gates(MIN, "validation")
    assert rep["gates"]["T8"]["passed"] is None and rep["not_evaluated"] == ["T8"] and not rep["passed"]


def test_t8_boundaries():
    assert S.gates(MIN, "validation", {"profit_factor": 1.15, "total_net_profit": 0.01})["passed"]
    assert not S.gates(MIN, "validation", {"profit_factor": 1.1499, "total_net_profit": 5})["passed"]
    assert not S.gates(MIN, "validation", {"profit_factor": 2.0, "total_net_profit": 0.0})["passed"]


def test_t9_depends_on_period():
    m = dict(MIN, n_episodes=60)
    assert S.gates(m, "sealed", STRESS_OK)["passed"]
    assert not S.gates(m, "validation", STRESS_OK)["passed"]
    assert not S.gates(m, "development", STRESS_OK)["passed"]   # development uses the validation figure
    assert not S.gates(dict(MIN, n_episodes=59), "sealed", STRESS_OK)["passed"]
    with pytest.raises(ValueError):
        S.gates(MIN, "forward")


# ----------------------------------------------------------------- pareto & slots
def cand(cid, fam, grp, score_pf, **kw):
    m = dict(MIN, profit_factor=score_pf)
    m.update(kw)
    return {"id": cid, "family": fam, "instrument_group": grp, "metrics": m, "stress_metrics": STRESS_OK}


def test_dominates_direction_aware():
    a, b = dict(MIN, max_drawdown=0.10), dict(MIN, max_drawdown=0.12)
    assert S.dominates(a, b) and not S.dominates(b, a)
    assert not S.dominates(a, a)


def test_pareto_front():
    A = cand("A", "f1", "g1", 1.5, max_drawdown=0.10)
    B = cand("B", "f1", "g1", 1.4, max_drawdown=0.12)       # dominated by A on PF and DD
    C = cand("C", "f2", "g1", 1.3, max_drawdown=0.06)       # best drawdown -> trade-off
    D = cand("D", "f2", "g2", 1.5, max_drawdown=0.10)       # equal to A everywhere: not dominated
    ids = [c["id"] for c in S.pareto_front([A, B, C, D])]
    assert ids == ["A", "C", "D"]
    assert all("score" in c for c in S.pareto_front([A, B, C, D]))


def test_slots_highest_score_then_must_differ():
    A = cand("A", "trend", "g1", 2.0)
    B = cand("B", "trend", "g1", 1.9)       # same family and group as A -> rejected
    C = cand("C", "trend", "g2", 1.8)       # same family, different group -> accepted (slot 2)
    D = cand("D", "meanrev", "g1", 1.7)     # differs from A in family; from C in family and group -> slot 3
    E = cand("E", "meanrev", "g2", 1.6)     # would be a 4th
    got = S.choose_validation_slots([E, D, C, B, A])
    assert [c["id"] for c in got] == ["A", "C", "D"]


def test_slots_must_differ_from_every_filled_slot():
    A = cand("A", "trend", "g1", 2.0)
    C = cand("C", "trend", "g2", 1.8)
    X = cand("X", "meanrev", "g2", 1.7)     # differs from A (both) but equals C's group and differs in family -> ok
    Y = cand("Y", "trend", "g1", 1.6)       # same as A on both -> never
    got = S.choose_validation_slots([A, C, X, Y])
    assert [c["id"] for c in got] == ["A", "C", "X"]


def test_slots_group_as_list_is_order_insensitive():
    A = cand("A", "t", ["EURUSD", "GBPUSD"], 2.0)
    B = cand("B", "t", ["GBPUSD", "EURUSD"], 1.9)
    assert [c["id"] for c in S.choose_validation_slots([A, B])] == ["A"]


def test_slots_fewer_than_three_and_gate_failures_excluded():
    A = cand("A", "t", "g1", 2.0)
    bad = cand("B", "u", "g2", 2.1, max_drawdown=0.2)           # fails T4
    nostress = cand("C", "v", "g3", 2.1)
    nostress.pop("stress_metrics")                              # T8 not evaluated -> not eligible
    few = cand("D", "w", "g4", 2.1, n_episodes=100)             # fails T9 (200)
    got = S.choose_validation_slots([A, bad, nostress, few])
    assert [c["id"] for c in got] == ["D", "A"]
    assert S.choose_validation_slots([bad]) == []
    assert [c["id"] for c in S.choose_validation_slots([A, few])] == ["D", "A"]   # default T1-T8 only
    assert [c["id"] for c in S.choose_validation_slots([A, few], include_t9=True)] == ["A"]
