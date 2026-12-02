"""End-to-end life cycle of gate.py in a temporary state directory."""
import json

import numpy as np
import pandas as pd
import pytest

import gate as G

GROUP = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "US500"]
PATTERN = [300.0, 100.0, -100.0, -100.0, -100.0]     # WR 0.4, PF 400/300 = 1.333, RR 2.0
MONTH_CHANGES = [250.0 if i % 5 in (0, 1, 2) else -100.0 for i in range(36)]


def build_equity(start, changes, scale=1.0):
    """Daily equity, linear inside each calendar month, ends each month at previous + change."""
    v = 10000.0
    rows = []
    cur = pd.Timestamp(start)
    for ch in changes:
        ch *= scale
        month_end = cur + pd.offsets.MonthEnd(0)
        days = pd.date_range(cur, month_end)
        for i, d in enumerate(days, 1):
            rows.append((d, v + ch * i / len(days)))
        v += ch
        cur = month_end + pd.Timedelta(days=1)
    return pd.DataFrame(rows, columns=["date", "equity"])


def build_episodes(start, end, n, pnl_adj=0.0):
    t0, t1 = pd.Timestamp(start).timestamp(), pd.Timestamp(end).timestamp()
    entry = np.linspace(t0 + 3600, t1 - 86400, n)
    return pd.DataFrame({
        "episode_id": range(n), "symbol": [GROUP[i % 5] for i in range(n)],
        "entry_time": entry, "exit_time": entry + 3600,
        "net_pnl": [PATTERN[(i // 5) % 5] + pnl_adj for i in range(n)]})


def dev_metrics(pf):
    return {"n_episodes": 500, "win_rate": 0.45, "profit_factor": pf, "reward_to_risk": 1.5,
            "max_drawdown": 0.10, "return_over_dd": 1.5, "profitable_month_share": 0.65,
            "best_month_share": 0.2, "total_net_profit": 1000.0,
            "stress_metrics": {"profit_factor": 1.2, "total_net_profit": 500.0}}


@pytest.fixture
def env(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    state = tmp_path / "state"
    # validation inputs
    build_episodes("2022-12-01", "2025-11-30", 250).to_csv(d / "v_ep.csv", index=False)
    build_episodes("2022-12-01", "2025-11-30", 250, -5.0).to_csv(d / "v_sep.csv", index=False)
    build_equity("2022-12-01", MONTH_CHANGES).to_csv(d / "v_eq.csv", index=False)
    build_equity("2022-12-01", MONTH_CHANGES, 0.9).to_csv(d / "v_seq.csv", index=False)
    # sealed inputs
    build_episodes("2025-12-01", "2026-11-30", 75).to_csv(d / "s_ep.csv", index=False)
    build_episodes("2025-12-01", "2026-11-30", 75, -5.0).to_csv(d / "s_sep.csv", index=False)
    build_equity("2025-12-01", MONTH_CHANGES[:12]).to_csv(d / "s_eq.csv", index=False)
    build_equity("2025-12-01", MONTH_CHANGES[:12], 0.9).to_csv(d / "s_seq.csv", index=False)
    ok = {"profit_factor": 1.4, "total_net_profit": 500.0}
    (d / "neigh.json").write_text(json.dumps([ok] * 4))
    (d / "group.txt").write_text("\n".join(GROUP))
    (d / "params.json").write_text(json.dumps({"fast": 20, "slow": 100}))       # 4 neighbours
    return d, state


def reg(env, cid, family, pf, group_extra=None):
    d, state = env
    (d / f"{cid}_rules.txt").write_text(f"rules of {cid}")
    (d / f"{cid}_dev.json").write_text(json.dumps(dev_metrics(pf)))
    return G.main(["--state-dir", str(state), "register", "--id", cid, "--family", family,
                   "--group-file", str(d / "group.txt"), "--rules-file", str(d / f"{cid}_rules.txt"),
                   "--params-file", str(d / "params.json"), "--dev-metrics", str(d / f"{cid}_dev.json"),
                   "--timeframes", "H1", "--direction", "both"])


def judge(env, kind, cid, **kw):
    d, state = env
    p = "v" if kind == "validation" else "s"
    a = ["--state-dir", str(state), f"judge-{kind}", "--id", cid,
         "--episodes", str(d / f"{p}_ep.csv"), "--equity", str(d / f"{p}_eq.csv"),
         "--stress-episodes", str(d / f"{p}_sep.csv"), "--stress-equity", str(d / f"{p}_seq.csv"),
         "--neighbours", str(d / "neigh.json"), "--source", kw.get("source", "tester"),
         "--redteam-clear", kw.get("redteam", "yes"), "--reproduction-ok", kw.get("repro", "yes")]
    return G.main(a)


def run(env, *args):
    return G.main(["--state-dir", str(env[1]), *args])


def test_fixture_data_passes_every_quantitative_test(env):
    """Sanity of the fixture itself, independent of gate.py."""
    from sim import metrics as M, score as S, proof as P
    d, _ = env
    ep, eq = G.load_episodes_csv(d / "v_ep.csv"), G.load_equity_csv(d / "v_eq.csv")
    m = M.compute_all(ep, eq)
    sm = M.compute_all(G.load_episodes_csv(d / "v_sep.csv"), G.load_equity_csv(d / "v_seq.csv"))
    rep = S.gates(m, "validation", sm)
    assert rep["passed"], rep["failed"]
    assert P.walk_forward_folds(eq, "validation")["passed"]
    assert P.across_instruments(ep, GROUP)["passed"]
    assert P.block_bootstrap_p(P.daily_returns(eq), 1)["passed"]


def test_full_life_cycle(env, capsys):
    d, state = env
    assert reg(env, "A", "trend", 1.5) == 0
    assert reg(env, "B", "trend", 2.0) == 0         # higher development score
    assert reg(env, "C", "meanrev", 1.9) == 0
    assert reg(env, "D", "breakout", 1.8) == 0
    assert reg(env, "E", "other", 1.7) == 0

    # cannot judge before opening
    assert judge(env, "validation", "A") == 2
    # open + judge A: PASS, marker spent, result written
    assert run(env, "open-validation", "--id", "A") == 0
    assert G.is_validation_open(state, "A")
    assert run(env, "open-validation", "--id", "A") == 2          # one per candidate
    assert judge(env, "validation", "A") == 0
    res = json.loads((state / "validation_result_A.json").read_text())
    assert res["overall"] == "PASS", res["failed"]
    assert res["P5"]["p_value"] <= 0.05 / 3
    assert (state / "markers" / "validation_spent_A.json").exists()
    assert not G.is_validation_open(state, "A")
    before = (state / "validation_result_A.json").read_text()
    assert judge(env, "validation", "A") == 2                     # second judge refused
    assert (state / "validation_result_A.json").read_text() == before

    # B passes, C fails (red team not clear), then the fourth marker is refused
    assert run(env, "open-validation", "--id", "B") == 0
    assert judge(env, "validation", "B") == 0
    assert run(env, "open-validation", "--id", "C") == 0
    assert judge(env, "validation", "C", redteam="no") == 0
    assert json.loads((state / "validation_result_C.json").read_text())["failed"] == ["P6"]
    assert run(env, "open-validation", "--id", "D") == 2          # 4th ever (spent ones count)
    assert not (state / "markers" / "validation_open_D.json").exists()

    # sealed: only B (highest dev score among passers A, B); A lower; C failed; D never validated
    assert run(env, "open-sealed", "--id", "A") == 2
    assert run(env, "open-sealed", "--id", "C") == 2
    assert run(env, "open-sealed", "--id", "D") == 2
    assert run(env, "open-sealed", "--id", "B") == 0
    assert run(env, "open-sealed", "--id", "B") == 2              # one sealed run, ever
    assert run(env, "open-sealed", "--id", "A") == 2
    assert judge(env, "sealed", "B") == 0
    sres = json.loads((state / "sealed_result_B.json").read_text())
    assert sres["overall"] == "PASS", (sres["failed"], sres["P1"]["failed"])
    assert sres["P5"]["applied"] is False
    assert judge(env, "sealed", "B") == 2

    capsys.readouterr()
    assert run(env, "status") == 0
    st = json.loads(capsys.readouterr().out)
    assert st["validation_slots_remaining"] == 0 and st["sealed_markers"] == 1
    byid = {c["id"]: c for c in st["candidates"]}
    assert byid["A"]["validation"] == {"marker": "spent", "result": "PASS"}
    assert byid["C"]["validation"]["result"] == "FAIL"
    assert byid["D"]["validation"]["marker"] == "none"


def test_simulator_source_cannot_pass(env):
    d, state = env
    reg(env, "A", "trend", 1.5)
    run(env, "open-validation", "--id", "A")
    judge(env, "validation", "A", source="simulator")
    res = json.loads((state / "validation_result_A.json").read_text())
    assert res["overall"] == "FAIL" and res["failed"] == ["P7"]
    assert run(env, "open-sealed", "--id", "A") == 2             # did not pass validation


def test_missing_stress_data_is_not_a_pass_and_bad_input_does_not_burn_marker(env):
    d, state = env
    reg(env, "A", "trend", 1.5)
    run(env, "open-validation", "--id", "A")
    (d / "bad.csv").write_text("a,b\n1,2\n")
    args = ["--state-dir", str(state), "judge-validation", "--id", "A", "--episodes", str(d / "bad.csv"),
            "--equity", str(d / "v_eq.csv"), "--stress-episodes", str(d / "v_sep.csv"),
            "--stress-equity", str(d / "v_seq.csv"), "--neighbours", str(d / "neigh.json")]
    assert G.main(args) == 1                                     # schema error, nothing written
    assert not (state / "markers" / "validation_spent_A.json").exists()
    assert not (state / "validation_result_A.json").exists()
    assert judge(env, "validation", "A") == 0                    # still available


def test_open_validation_requires_development_gates(env):
    d, state = env
    reg(env, "A", "trend", 1.2)                       # dev PF 1.2 < 1.30 -> T2 fails
    assert run(env, "open-validation", "--id", "A") == 2
    bad = dev_metrics(1.5)
    bad.pop("stress_metrics")                         # T8 not evaluated -> refused
    (d / "N_rules.txt").write_text("n")
    (d / "N_dev.json").write_text(json.dumps(bad))
    assert run(env, "register", "--id", "N", "--family", "x", "--group-file", str(d / "group.txt"),
               "--rules-file", str(d / "N_rules.txt"), "--params-file", str(d / "params.json"),
               "--dev-metrics", str(d / "N_dev.json"), "--timeframes", "H1", "--direction", "long") == 0
    assert run(env, "open-validation", "--id", "N") == 2
    assert not list((state / "markers").glob("validation_open_*")) if (state / "markers").exists() else True


def test_register_refusals(env):
    d, state = env
    assert reg(env, "A", "trend", 1.5) == 0
    assert reg(env, "A", "trend", 1.5) == 2                       # duplicate id
    (d / "A_rules.txt").write_text("rules of A")
    (d / "Z_dev.json").write_text(json.dumps(dev_metrics(1.5)))
    # same rules content under a new id -> duplicate rules hash
    (d / "Z_rules.txt").write_text("rules of A")
    assert run(env, "register", "--id", "Z", "--family", "x", "--group-file", str(d / "group.txt"),
               "--rules-file", str(d / "Z_rules.txt"), "--params-file", str(d / "params.json"),
               "--dev-metrics", str(d / "Z_dev.json"), "--timeframes", "H1", "--direction", "long") == 2
    # group of 4 refused
    (d / "g4.txt").write_text("\n".join(GROUP[:4]))
    (d / "Y_rules.txt").write_text("other rules")
    assert run(env, "register", "--id", "Y", "--family", "x", "--group-file", str(d / "g4.txt"),
               "--rules-file", str(d / "Y_rules.txt"), "--params-file", str(d / "params.json"),
               "--dev-metrics", str(d / "Z_dev.json"), "--timeframes", "H1", "--direction", "long") == 2
    assert run(env, "open-validation", "--id", "nobody") == 2     # unregistered


def test_tampered_rules_file_is_refused(env):
    d, state = env
    reg(env, "A", "trend", 1.5)
    reg(env, "B", "trend", 1.6)
    (d / "A_rules.txt").write_text("rules of A, quietly improved")
    assert run(env, "open-validation", "--id", "A") == 2
    assert not (state / "markers" / "validation_open_A.json").exists()
    # tampering after opening blocks the judge and the loader check
    assert run(env, "open-validation", "--id", "B") == 0
    (d / "B_rules.txt").write_text("changed after the marker")
    assert not G.is_validation_open(state, "B")
    assert judge(env, "validation", "B") == 2
    assert not (state / "validation_result_B.json").exists()


def test_nothing_in_gate_deletes_or_edits_markers():
    import inspect
    src = inspect.getsource(G)
    for forbidden in ("unlink(", "os.remove", "rmtree", "os.rename"):
        assert forbidden not in src
    assert src.count('"x"') >= 1
