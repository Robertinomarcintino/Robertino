"""Thresholds T1-T9, gates, score, Pareto front and validation-slot choice.

Implements PLAN.md v1.0 section 3 (3.1 thresholds, 3.2 score, 3.3 champion selection).
All metric values are fractions (see ``metrics.py``). NaN fails every gate.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Sequence

# ---------------------------------------------------------------------------------- table
@dataclass(frozen=True)
class Threshold:
    """One row of PLAN 3.1. ``op`` is '>=' or '<=' (as written in the plan)."""
    code: str
    name: str
    metric: str
    op: str
    minimum: float
    excellent: float | None


# PLAN 3.1 "Minimum thresholds (gates)": exact numbers, single frozen table.
THRESHOLDS: Mapping[str, Threshold] = MappingProxyType({
    "T1": Threshold("T1", "Win rate", "win_rate", ">=", 0.40, 0.65),
    "T2": Threshold("T2", "Profit factor", "profit_factor", ">=", 1.30, 2.20),
    "T3": Threshold("T3", "Reward-to-risk", "reward_to_risk", ">=", 1.20, 3.00),
    "T4": Threshold("T4", "Max drawdown", "max_drawdown", "<=", 0.15, 0.05),
    "T5": Threshold("T5", "Annual return / max drawdown", "return_over_dd", ">=", 1.0, 3.0),
    "T6": Threshold("T6", "Profitable months", "profitable_month_share", ">=", 0.60, 0.85),
    "T7": Threshold("T7", "No single month carries it", "best_month_share", "<=", 0.25, None),
    # T8: slippage stress, evaluated on the STRESS metrics: net profit > 0 and PF >= 1.15
    "T8": Threshold("T8", "Slippage stress", "profit_factor", ">=", 1.15, None),
    # T9: number of trades; minimum depends on the period (see T9_MIN_TRADES)
    "T9": Threshold("T9", "Number of trades", "n_episodes", ">=", 200.0, None),
})

# PLAN 3.1 T9: ">= 200 on validation, >= 60 on the sealed period". The plan gives no figure for the
# development period; the validation figure is used there (interpretation, stricter than 60).
T9_MIN_TRADES: Mapping[str, int] = MappingProxyType(
    {"development": 200, "confirmation": 200, "validation": 200, "sealed": 60})

# PLAN 3.2: weights. Score = 100 * prod(s_i ** w_i)
SCORE_WEIGHTS: Mapping[str, float] = MappingProxyType({
    "profit_factor": 0.20,
    "max_drawdown": 0.20,
    "profitable_month_share": 0.20,
    "win_rate": 0.15,
    "reward_to_risk": 0.15,
    "return_over_dd": 0.10,
})
SCORED_METRICS: tuple[str, ...] = tuple(SCORE_WEIGHTS)
_METRIC_TO_T = {t.metric: t for k, t in THRESHOLDS.items() if k in ("T1", "T2", "T3", "T4", "T5", "T6")}
LOWER_IS_BETTER = frozenset({"max_drawdown"})


# ---------------------------------------------------------------------------------- gates
def _cmp(value: float, op: str, limit: float) -> bool:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return False
    return value >= limit if op == ">=" else value <= limit


def gates(metrics: Mapping[str, Any], period: str = "validation",
          stress_metrics: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """PLAN 3.1: "A candidate must meet every line, at standard sizing, net of costs".

    period: 'confirmation' | 'development' | 'validation' | 'sealed' (selects the T9 minimum; development uses the
    validation figure of 200). ``stress_metrics`` are the metrics under the PLAN s5 stress case;
    without them T8 is "not evaluated" (passed=None) and the overall result is not a pass.

    Boundaries are as written in the plan: T1-T3, T5, T6, T9 pass at ">= minimum"; T4, T7 pass at
    "<= maximum". T8 passes when stress net profit > 0 and stress PF >= 1.15.
    Returns {"period", "gates": {code: {name, metric, op, threshold, value, passed}},
    "passed": bool, "failed": [...], "not_evaluated": [...]}.
    """
    if period not in T9_MIN_TRADES:
        raise ValueError(f"period must be one of {sorted(T9_MIN_TRADES)}, got {period!r}")
    out: dict[str, dict[str, Any]] = {}
    for code in ("T1", "T2", "T3", "T4", "T5", "T6", "T7"):
        t = THRESHOLDS[code]
        v = metrics.get(t.metric, math.nan)
        out[code] = {"name": t.name, "metric": t.metric, "op": t.op, "threshold": t.minimum,
                     "value": v, "passed": _cmp(v, t.op, t.minimum)}
    t8 = THRESHOLDS["T8"]
    if stress_metrics is None:
        out["T8"] = {"name": t8.name, "metric": "stress profit_factor and net profit", "op": ">=",
                     "threshold": {"profit_factor": t8.minimum, "total_net_profit": "> 0"},
                     "value": None, "passed": None}
    else:
        pf = stress_metrics.get("profit_factor", math.nan)
        np_ = stress_metrics.get("total_net_profit", math.nan)
        ok = _cmp(pf, ">=", t8.minimum) and (not math.isnan(np_)) and np_ > 0
        out["T8"] = {"name": t8.name, "metric": "stress profit_factor and net profit", "op": ">=",
                     "threshold": {"profit_factor": t8.minimum, "total_net_profit": "> 0"},
                     "value": {"profit_factor": pf, "total_net_profit": np_}, "passed": bool(ok)}
    t9 = THRESHOLDS["T9"]
    need = T9_MIN_TRADES[period]
    n = metrics.get("n_episodes", 0)
    out["T9"] = {"name": t9.name, "metric": t9.metric, "op": ">=", "threshold": need,
                 "value": n, "passed": bool(n >= need)}
    failed = [c for c, g in out.items() if g["passed"] is False]
    not_eval = [c for c, g in out.items() if g["passed"] is None]
    return {"period": period, "gates": out, "failed": failed, "not_evaluated": not_eval,
            "passed": not failed and not not_eval}


# ---------------------------------------------------------------------------------- score
def sub_score(metric: str, value: float) -> float:
    """PLAN 3.2: u = clip((value - minimum)/(excellent - minimum), 0, 1) (reversed for drawdown
    because minimum 0.15 > excellent 0.05 makes the same formula run the right way); s = 0.2 + 0.8 u.
    +inf is clipped to u = 1. NaN raises ValueError (a score of an undefined metric is undefined)."""
    if metric not in _METRIC_TO_T:
        raise KeyError(metric)
    if value is None or (isinstance(value, float) and math.isnan(value)):
        raise ValueError(f"cannot score undefined metric {metric!r}")
    t = _METRIC_TO_T[metric]
    if value == math.inf:
        u = 1.0
    elif value == -math.inf:
        u = 0.0
    else:
        u = (value - t.minimum) / (t.excellent - t.minimum)
        u = min(1.0, max(0.0, u))
    return 0.2 + 0.8 * u


def score(metrics: Mapping[str, Any]) -> float:
    """PLAN 3.2: Score = 100 x s_PF^0.20 x s_MDD^0.20 x s_months^0.20 x s_WR^0.15 x s_RR^0.15 x
    s_ret/DD^0.10  (weighted geometric mean; 20 = all at minimum, 100 = all excellent)."""
    result = 100.0
    for m, w in SCORE_WEIGHTS.items():
        result *= sub_score(m, metrics.get(m, math.nan)) ** w
    return result


# ---------------------------------------------------------------------------------- pareto
def _vec(metrics: Mapping[str, Any], cid: Any) -> tuple[float, ...]:
    """Direction-aware vector, larger = better, for the six scored metrics."""
    out = []
    for m in SCORED_METRICS:
        v = metrics.get(m, math.nan)
        if v is None or (isinstance(v, float) and math.isnan(v)):
            raise ValueError(f"candidate {cid!r}: metric {m!r} undefined, cannot compare")
        out.append(-v if m in LOWER_IS_BETTER else v)
    return tuple(out)


def dominates(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """PLAN 3.3 step 3: a dominates b if a is at least as good on all six metrics and better on one."""
    va, vb = _vec(a, "a"), _vec(b, "b")
    return all(x >= y for x, y in zip(va, vb)) and any(x > y for x, y in zip(va, vb))


def pareto_front(candidates: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """PLAN 3.3 step 3: "set of best trade-offs (no other candidate is at least as good on all six
    metrics and better on one)". Candidates: dicts with 'id' and 'metrics'. Raw (unclipped) metric
    values are compared. Returns copies of the non-dominated candidates, each with 'score' added,
    in input order."""
    vecs = [_vec(c["metrics"], c.get("id")) for c in candidates]
    front = []
    for i, c in enumerate(candidates):
        dominated = any(
            j != i and all(x >= y for x, y in zip(vecs[j], vecs[i]))
            and any(x > y for x, y in zip(vecs[j], vecs[i]))
            for j in range(len(candidates)))
        if not dominated:
            d = dict(c)
            d["score"] = score(c["metrics"])
            front.append(d)
    return front


# ---------------------------------------------------------------------------------- slots
def choose_validation_slots(candidates: Sequence[Mapping[str, Any]], max_slots: int = 3,
                            include_t9: bool = False) -> list[dict[str, Any]]:
    """PLAN 3.3 step 4: slot 1 = highest score; slots 2 and 3 = next highest scores that differ
    from the slots already filled in strategy family or instrument group.

    Candidates: dicts with 'id', 'family', 'instrument_group' (hashable or list), 'metrics' (the
    CONFIRMATION metrics; ranking is by their score, PLAN v1.1 3.3 step 4) and
    'stress_metrics'. Only candidates that pass the confirmation gates are eligible (T8 needs
    stress_metrics; if absent the candidate is not eligible). Default include_t9=False: T1-T8 on
    confirmation, as step 2 of 3.3 literally says (decided by lead 2026-12-02); include_t9=True also
    requires T9 = 200.
    "Differ from the slots already filled": a candidate is accepted if, for EVERY filled slot, its
    family differs or its instrument group differs. Score ties are broken by id. Fewer than
    max_slots eligible/compatible candidates simply gives fewer slots.
    """
    eligible = []
    for c in candidates:
        rep = gates(c["metrics"], "confirmation", c.get("stress_metrics"))
        failed = [g for g in rep["failed"] if include_t9 or g != "T9"]
        if failed or rep["not_evaluated"]:
            continue
        d = dict(c)
        d["score"] = score(c["metrics"])
        eligible.append(d)
    eligible.sort(key=lambda c: (-c["score"], str(c["id"])))

    def grp(c: Mapping[str, Any]) -> Any:
        g = c["instrument_group"]
        return tuple(sorted(g)) if isinstance(g, (list, tuple, set, frozenset)) else g

    slots: list[dict[str, Any]] = []
    for c in eligible:
        if len(slots) >= max_slots:
            break
        if all(c["family"] != s["family"] or grp(c) != grp(s) for s in slots):
            slots.append(c)
    return slots
