# -*- coding: utf-8 -*-
"""The number expected by luck of run log D-146 (zone by zone) and the holding-time pool: hand-worked numbers. Written by the lead (run log D-151)."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import units as U  # noqa: E402


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def test_zone_chance_hand_worked():
    # weekly t of four sets: 0, 1, 2, 3 -> mean 1.5, standard deviation (n - 1) = sqrt(5 / 3) = 1.29099; chance of t >= 2 = 1 - Phi(0.5 / 1.29099) = 1 - Phi(0.38730) = 0.34927
    r = LK.zone_chance([0.0, 1.0, 2.0, 3.0], own_n=80, need=60)
    assert r["m_t"] == pytest.approx(1.5) and r["s_t"] == pytest.approx(math.sqrt(5.0 / 3.0)) and r["n_t"] == 4
    assert r["p_norm"] == pytest.approx(1.0 - phi(0.5 / math.sqrt(5.0 / 3.0))) and r["p_norm"] == pytest.approx(0.34927, abs=1e-4)
    # the unit itself has too few trades in the zone: it cannot classify there
    assert LK.zone_chance([0.0, 1.0, 2.0, 3.0], own_n=59, need=60)["p_norm"] == 0.0
    # equal values: the spread is floored at 0.5 -> 1 - Phi((2 - 1) / 0.5) = 1 - Phi(2) = 0.02275
    r = LK.zone_chance([1.0, 1.0, 1.0], own_n=60, need=60)
    assert r["s_t"] == LK.S_FLOOR == 0.5 and r["p_norm"] == pytest.approx(0.0227501, abs=1e-6)
    # values that are not numbers are left out; fewer than two values give no chance
    r = LK.zone_chance([float("nan"), 2.0, float("nan"), 4.0], own_n=60, need=60)
    assert r["n_t"] == 2 and r["m_t"] == pytest.approx(3.0) and r["p_norm"] == pytest.approx(1.0 - phi((2.0 - 3.0) / math.sqrt(2.0)))
    assert LK.zone_chance([float("nan"), 2.5], own_n=60, need=60) == {"m_t": pytest.approx(float("nan"), nan_ok=True), "s_t": pytest.approx(float("nan"), nan_ok=True), "p_norm": 0.0, "n_t": 1}
    assert LK.zone_chance([], own_n=60, need=60)["p_norm"] == 0.0


def _unit_trades(n=6000, seed=3):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 0.3, n))
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 0.2, np.minimum(o, c) - 0.2
    t = np.arange(n, dtype=np.int64) * 3600 + 1_300_000_000
    ch = E.ChartData(symbol="TST", tf="H1", t=t, o=o, h=h, l=l, c=c, sp=np.full(n, 0.05), ok=np.ones(n, bool), comm=0.02, key="lkz%d" % seed, track="long")
    atr = np.full(n, 0.6)
    ev_l, ev_s = np.zeros(n, bool), np.zeros(n, bool)
    ev_l[50::74] = True
    ev_s[87::74] = True
    ex = U.normalize_exit({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}})
    tr, _ = E.simulate(ch, ev_l, ev_s, np.zeros(n, bool), np.zeros(n, bool), exit_rule=ex, atr=atr, warmup=10, fill_at="signal_close")
    return ch, atr, tr


def test_holding_pool_is_the_signal_path_exits_and_the_product_follows_the_zone_numbers():
    ch, atr, tr = _unit_trades()
    by_signal = np.isin(tr["reason"], LK.SIGNAL_PATH_REASONS)
    assert by_signal.any() and (~by_signal).any()                     # the unit has both kinds of exit (opposite signal at a close, stop)
    assert set(np.unique(tr["reason"][by_signal])) <= {K.R_XCC, K.R_OWNC}
    a = LK.benchmark_unit(ch, atr, 10, tr, "u", "H1", n_sets=40, fill_at="signal_close")
    assert a["hold_pool"] == "signal-path exits (%d of %d trades)" % (int(by_signal.sum()), len(by_signal))
    # the product is exactly the product of the three per-zone chances, and each of those is zone_chance of that zone's weekly t
    need = 60
    for z in (1, 2, 3):
        pz = a["per_zone"][z]
        want = LK.zone_chance(pz["t"], pz["target"], need)
        assert pz["p_norm"] == want["p_norm"] and pz["n_t"] == want["n_t"]
        assert pz["emp"] == pytest.approx(float(((pz["mean"] > 0) & (pz["n"] >= need) & (pz["t"] >= 2.0)).mean()))
    assert a["p_zone_product"] == pytest.approx(a["per_zone"][1]["p_norm"] * a["per_zone"][2]["p_norm"] * a["per_zone"][3]["p_norm"])
    assert a["p_emp_product"] == pytest.approx(a["per_zone"][1]["emp"] * a["per_zone"][2]["emp"] * a["per_zone"][3]["emp"])
    assert LK.expected_by_luck_zone_product([a, a]) == pytest.approx(2 * a["p_zone_product"])
    # a unit whose trades all ended at the stop: the pool is all its holding times
    only_stops = {k: (v[~by_signal] if hasattr(v, "__len__") and len(v) == len(by_signal) else v) for k, v in tr.items()}
    b = LK.benchmark_unit(ch, atr, 10, only_stops, "u2", "H1", n_sets=10, fill_at="signal_close")
    assert b["hold_pool"] == "all holding times (no signal-path exit)"
    # no trades: no benchmark, every number 0
    none = {k: (v[:0] if hasattr(v, "__len__") and len(v) == len(by_signal) else v) for k, v in tr.items()}
    c = LK.benchmark_unit(ch, atr, 10, none, "u3", "H1", n_sets=10, fill_at="signal_close")
    assert c["p_zone_product"] == 0.0 and c["p_emp_product"] == 0.0 and c["n_sets"] == 0


def test_runner_luck_table_and_summary_carry_the_zone_numbers(tmp_path):
    import pandas as pd
    from research.p3_exact import run_level as RL
    from test_p3_exact_round2 import fixture_unit, write_list
    units = [fixture_unit("EURUSD", "H1", every=40, start=40)]
    p, sha = write_list(tmp_path, units)
    out = RL.run_level(p, sha, tmp_path / "runs", smoke=True, n_sets=10, log=lambda *_: None)
    d = Path(out["run_dir"]) / "tables"
    lk = pd.read_csv(d / "luck_by_unit.csv", comment="#")
    need = {"p_zone_product", "p_emp_product", "hold_pool", "p_luck"} | {"z%d_%s" % (z, k) for z in (1, 2, 3) for k in ("m_t", "s_t", "p_norm", "share_pass", "sets_with_t")}
    assert need <= set(lk.columns)
    assert out["expected_by_luck"] == pytest.approx(lk["p_zone_product"].sum()) and out["expected_by_luck_emp_product"] == pytest.approx(lk["p_emp_product"].sum())
    assert lk["p_zone_product"].iloc[0] == pytest.approx(lk["z1_p_norm"].iloc[0] * lk["z2_p_norm"].iloc[0] * lk["z3_p_norm"].iloc[0])
    sm = pd.read_csv(d / "unit_summary.csv", comment="#")
    assert "luck_p_zone_product" in sm.columns
    text = (Path(out["run_dir"]) / "summary.txt").read_text()
    assert "D-146" in text and "the same by counting" in text and "old measure" in text
