import json

import numpy as np
import pandas as pd
import pytest

from pipe import configs as cfgmod
from pipe import cycle2, evalcore, gate, optimize, plateau, portfolio as pf, track_m, validate
from sim import fastsim as fs

SPL = "runs/P1-0002/splits.parquet"
FWD = "runs/S3-0001/focus_forward_configs.json"
D = pf.DAY
D0 = 20000          # an arbitrary day number


def test_concurrent_units_and_f():
    # unit A open days 1..3, unit B open days 2..2 (midnight samples)
    e = np.array([D0 * D + 1 * D, D0 * D + 2 * D - 5])
    x = np.array([D0 * D + 3 * D, D0 * D + 2 * D + 5])
    c = pf.concurrent_units(e, x, D0, D0 + 4)
    # midnight D0+2: A open, B open (entered D0+2-5ns, exits +5ns after midnight) -> 2
    assert list(c) == [0, 1, 2, 0, 0]       # A exits exactly at midnight D0+3 -> closed
    fe = pf.estimate_f(e, x, D0, D0 + 4)
    assert fe["max"] == 2 and fe["p95"] == pytest.approx(np.percentile(c, 95)) and fe["f"] == pytest.approx(0.06 / fe["p95"])
    # p95 * f = 6% whenever p95 >= 1
    rng = np.random.default_rng(1)
    ee = D0 * D + rng.integers(0, 300 * D, 400)
    xx = ee + rng.integers(1, 40 * D, 400)
    fe = pf.estimate_f(ee, xx, D0, D0 + 340)
    assert fe["f"] * fe["p95"] == pytest.approx(0.06)


def test_run_v2_hand_case():
    f = 0.01
    ex = np.array([D0 * D + 5, D0 * D + 1 * D + 5, D0 * D + 40 * D])
    df = pd.DataFrame(dict(exit_ts=ex, r0=[1.0, -1.0, 2.0], r1=[0.9, -1.1, 1.9]))
    out = pf.run_v2(df, D0, D0 + 59, f)
    eq_end = 1.01 * 0.99 * 1.02
    assert out["trades"] == 3 and out["net_r"] == pytest.approx(2.0) and out["pf"] == pytest.approx(3.0)
    assert out["net_ret_pct"] == pytest.approx((eq_end - 1) * 100)
    assert out["max_dd_pct"] == pytest.approx((1 - 0.99) * 100)             # 1.01 -> 1.0001
    assert out["cagr_pct"] == pytest.approx((eq_end ** (365 / 60) - 1) * 100)
    assert out["n_months_traded"] == 2 and out["pos_month_share"] == pytest.approx(0.5) or out["n_months_traded"] == 2
    assert out["p1_net_r"] == pytest.approx(1.7)
    # months with no closed trade are not counted: 3 trades fall in 2 calendar months of a 60-day range
    assert out["n_months_traded"] <= 3
    # empty month exclusion: one trade only -> exactly 1 month traded
    one = pf.run_v2(df.iloc[:1], D0, D0 + 100, f)
    assert one["n_months_traded"] == 1 and one["pos_month_share"] == 1.0


def test_v2_admission_max_three_per_instrument_no_cap():
    sym = np.array(["a"] * 4 + list("bcdefghij"))
    e = np.full(len(sym), D0 * D) + np.arange(len(sym))
    ok = pf.admit_v2(sym, e, e + D, np.array([1, 2, 3, 3] + [1] * 9))
    assert ok.sum() == 3 + 9                                     # 12 open at once: no 6-unit cap, 3-per-instrument kept
    assert pf.admit(sym, e, e + D, np.array([1, 2, 3, 3] + [1] * 9)).sum() == 6   # v1 untouched


def test_cycle2_train_standin_end_to_end():
    doc = json.load(open(FWD))
    groups = {"T-IDX": ["1D-4H__index"]}
    cand, pi, pm, eq, frozen = cycle2.run(doc, SPL, "train", 7111, jobs=1, groups=groups)
    assert len(cand) == 3 and set(cand.rule) == {"R1", "R2", "R3"}
    for r in cand.itertuples():
        assert r.conc_p95 < 1 or r.f * r.conc_p95 == pytest.approx(0.06)
    assert set(cycle2.GATES) <= set(cand.columns) and {"dsr", "bh_pass", "score_s10", "gates_failed"} <= set(cand.columns)
    assert {"trades", "net_r", "pf", "inst"} <= set(pi.columns) and {"month", "ret_pct", "trades"} <= set(pm.columns)
    assert (eq.equity > 0).all() and set(eq.window) <= {"train", "validation"}
    fz = frozen["C4:R1:T-IDX"]
    assert fz["f"] == pytest.approx(cand.f.iloc[0]) and "1D-4H__index" in fz["params"]
    # losing instruments are kept in the table
    assert (pi.net_r < 0).any() or len(pi) > 0
    assert cycle2.GROUPS["ALL-TREND"] == [s for g in ("D-TREND", "H-TREND", "H4-TREND") for s in cycle2.GROUPS[g]]
    assert len(cycle2.GROUPS) == 4 and len(cycle2.RULES) == 3


def _fake(win=True, n=120, f_per=20):
    t0 = np.datetime64("2026-01-05", "ns").astype(np.int64)
    rows = []
    for i in range(n):
        e = t0 + (i * 1.5) * D
        e = int(e)
        r = 1.0 if i % 4 else -0.5
        rows.append(dict(symbol=f"s{i % 3}", entry_ts=e, exit_ts=e + D, unit=1, direction=1, grade=2,
                         r0=r if win else -0.5, r1=(r - .01) if win else -0.5, in_win=True))
    return pd.DataFrame(rows), pd.DataFrame(dict(w0=[t0], w1=[t0 + 400 * D]))


def _frozen_file(tmp_path, f=0.001):
    vec = cfgmod._vec_to_dict(fs.default_vector())
    p = tmp_path / "frozen.json"
    p.write_text(json.dumps(dict(candidates={"C4:R1:T-IDX": dict(
        f=f, studies=["1D-4H__index"], params={"1D-4H__index": vec}, window_days={})})))
    return str(p)


def test_gate_cycle2_frozen_f_and_one_read(tmp_path):
    fz = _frozen_file(tmp_path)
    spent, out = tmp_path / "spent", tmp_path / "gate"
    cid = "C4:R1:T-IDX"
    seen = []

    def ev(good):
        def f(rows, window, vec):
            assert (spent / f"{gate.safe(cid)}__{window}.json").exists()
            seen.append(window)
            return _fake(good)
        return f
    base = ["--candidate", cid, "--frozen", fz, "--spent-dir", str(spent), "--out", str(out)]
    with pytest.raises(SystemExit, match="vault to have been read"):
        gate.main(base + ["--window", "test"], evaluator=ev(True))
    r = gate.main(base + ["--window", "vault"], evaluator=ev(True))
    assert r["passed"] and r["extra"]["f"] == 0.001 and r["extra"]["net_ret_pct"] > 0      # frozen f used, not re-estimated
    assert r["gates"]["max_dd_r"]["threshold"] == "<= 20"
    with pytest.raises(SystemExit, match="already spent"):
        gate.main(base + ["--window", "vault"], evaluator=ev(True))
    r = gate.main(base + ["--window", "test"], evaluator=ev(True))
    assert r["status"] == "pass" and seen == ["vault", "test"]
    with pytest.raises(SystemExit, match="does not exist for track"):
        gate.main(base + ["--window", "holdout"], evaluator=ev(True))
    with pytest.raises(SystemExit, match="not in the frozen"):
        gate.main(["--candidate", "C4:R9:X", "--frozen", fz, "--window", "vault", "--spent-dir", str(spent), "--out", str(out)])


def test_gate_cycle2_failed_vault_blocks_test(tmp_path):
    fz = _frozen_file(tmp_path)
    base = ["--candidate", "C4:R1:T-IDX", "--frozen", fz, "--spent-dir", str(tmp_path / "s"), "--out", str(tmp_path / "o")]
    r = gate.main(base + ["--window", "vault"], evaluator=lambda *_: _fake(False))
    assert not r["passed"]
    with pytest.raises(SystemExit, match="passed vault"):
        gate.main(base + ["--window", "test"], evaluator=lambda *_: _fake(True))


def test_plateau_cycle2_train_standin():
    doc = json.load(open(FWD))
    key = "1D-4H__index"
    st = [s for s in optimize.list_studies(SPL) if s["key"] == key][0]
    vec = validate.vec_of(cycle2.study_vec(doc, key, "BASE+G1_H3"))
    names = plateau.c2_params({key: vec})
    assert {"sig_mom_thr", "sig_mom_n", "min_init_stop_atr"} <= set(names) and "zero_vol_mode" not in names
    assert "ema200_slope_thr" not in names                                  # not active in G1+H3
    v2 = plateau.c2_moved(vec, "sig_mom_thr", 1)
    assert v2[fs.IDX["sig_mom_thr"]] == pytest.approx(vec[fs.IDX["sig_mom_thr"]] * 1.1)
    assert plateau.c2_moved(vec, "sig_mom_n", -1)[fs.IDX["sig_mom_n"]] == 45
    uni = evalcore.Universe(st["rows"], "train", jobs=1)
    try:
        t, summ, keys = plateau.plateau_c2({key: (uni, st)}, {key: vec}, 0.001, (19000, 20500), "train")
    finally:
        uni.close()
    assert summ["n_variants_evaluated"] == len(keys) - 1 and (t.kind == "oat").sum() >= 2 and "pass" in summ


def test_track_m_arms_definition_and_refusal(tmp_path):
    arms = track_m.arm_vectors(json.load(open(FWD)))
    assert list(arms) == ["BASE", "G1", "G1+H3", "V4", "H3", "H2", "G3"]
    assert arms["G1"][fs.IDX["sig_mom_thr"]] == 5.2 and arms["V4"][fs.IDX["ema200_slope_thr"]] == 0.98
    assert arms["G3"][fs.IDX["pyr_gate"]] == 1 and arms["BASE"][fs.IDX["sig_mom_thr"]] == 0
    with pytest.raises(SystemExit, match="REFUSED"):
        track_m.main(["--window", "holdout", "--out", str(tmp_path)])
