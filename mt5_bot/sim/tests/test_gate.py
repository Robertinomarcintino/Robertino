"""End-to-end life cycle of gate.py in a temporary state directory."""
import json

import numpy as np
import pandas as pd
import pytest

import gate as G

GROUP = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "US500"]
PATTERN = [300.0, 100.0, -100.0, -100.0, -100.0]     # WR 0.4, PF 400/300 = 1.333, RR 2.0
PATTERN_HI = [400.0, 150.0, -100.0, -100.0, -100.0]   # PF 550/300 = 1.833, RR 2.75
MONTH_CHANGES = [250.0 if i % 5 in (0, 1, 2) else -100.0 for i in range(47)]
BAD_CHANGES = [-100.0] * 47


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


def build_episodes(start, end, n, pnl_adj=0.0, pattern=None):
    pattern = pattern or PATTERN
    t0, t1 = pd.Timestamp(start).timestamp(), pd.Timestamp(end).timestamp()
    entry = np.linspace(t0 + 3600, t1 - 86400, n)
    return pd.DataFrame({
        "episode_id": range(n), "symbol": [GROUP[i % 5] for i in range(n)],
        "entry_time": entry, "exit_time": entry + 3600,
        "net_pnl": [pattern[(i // 5) % 5] + pnl_adj for i in range(n)]})


def disc_metrics():
    return {"n_episodes": 900, "win_rate": 0.5, "profit_factor": 2.0, "reward_to_risk": 2.0,
            "max_drawdown": 0.08, "return_over_dd": 2.0, "profitable_month_share": 0.7,
            "best_month_share": 0.2, "annual_return": 0.2}


CW = ("2019-01-01", "2022-11-30")
VW = ("2022-12-01", "2025-11-30")


def write_set(d, prefix, window, changes, pattern, n=250):
    build_episodes(*window, n, pattern=pattern).to_csv(d / f"{prefix}_ep.csv", index=False)
    build_episodes(*window, n, -5.0, pattern=pattern).to_csv(d / f"{prefix}_sep.csv", index=False)
    build_equity(window[0], changes).to_csv(d / f"{prefix}_eq.csv", index=False)
    build_equity(window[0], changes, 0.9).to_csv(d / f"{prefix}_seq.csv", index=False)


@pytest.fixture
def env(tmp_path):
    d = tmp_path / "in"
    d.mkdir()
    state = tmp_path / "state"
    write_set(d, "clo", CW, MONTH_CHANGES, PATTERN)        # confirmation, PF 1.33
    write_set(d, "chi", CW, MONTH_CHANGES, PATTERN_HI)     # confirmation, PF 1.83 (higher score)
    write_set(d, "cbad", CW, BAD_CHANGES, PATTERN)         # confirmation, losing equity
    write_set(d, "v", VW, MONTH_CHANGES[:36], PATTERN)
    write_set(d, "s", ("2025-12-01", "2026-11-30"), MONTH_CHANGES[:12], PATTERN, 75)
    ok = {"profit_factor": 1.4, "total_net_profit": 500.0}
    (d / "neigh.json").write_text(json.dumps([ok] * 4))
    (d / "group.txt").write_text("\n".join(GROUP))
    (d / "params.json").write_text(json.dumps({"fast": 20, "slow": 100}))       # 4 neighbours
    (d / "disc.json").write_text(json.dumps(disc_metrics()))
    return d, state


def reg(env, cid, family, disc=True):
    d, state = env
    (d / f"{cid}_rules.txt").write_text(f"rules of {cid}")
    a = ["--state-dir", str(state), "register", "--id", cid, "--family", family,
         "--group-file", str(d / "group.txt"), "--rules-file", str(d / f"{cid}_rules.txt"),
         "--params-file", str(d / "params.json"), "--timeframes", "H1", "--direction", "both"]
    if disc:
        a += ["--discovery-metrics", str(d / "disc.json")]
    return G.main(a)


def confirm(env, cid, which="clo", **kw):
    d, state = env
    a = ["--state-dir", str(state), "judge-confirmation", "--id", cid,
         "--episodes", str(d / f"{which}_ep.csv"), "--equity", str(d / f"{which}_eq.csv"),
         "--stress-episodes", str(d / f"{which}_sep.csv"), "--stress-equity", str(d / f"{which}_seq.csv")]
    if "source" in kw:
        a += ["--source", kw["source"]]
    return G.main(a)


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


def rd(env, name):
    return json.loads((env[1] / name).read_text())


def test_fixture_data_passes_every_quantitative_test(env):
    """Sanity of the fixtures themselves, independent of gate.py."""
    from sim import metrics as M, score as S, proof as P
    d, _ = env
    for pre, per in (("clo", "confirmation"), ("chi", "confirmation"), ("v", "validation")):
        ep, eq = G.load_episodes_csv(d / f"{pre}_ep.csv"), G.load_equity_csv(d / f"{pre}_eq.csv")
        m = M.compute_all(ep, eq)
        sm = M.compute_all(G.load_episodes_csv(d / f"{pre}_sep.csv"), G.load_equity_csv(d / f"{pre}_seq.csv"))
        rep = S.gates(m, per, sm)
        assert rep["passed"], (pre, rep["failed"])
    eq = G.load_equity_csv(d / "v_eq.csv")
    assert P.walk_forward_folds(eq, "validation")["passed"]
    assert P.across_instruments(G.load_episodes_csv(d / "v_ep.csv"), GROUP)["passed"]
    assert P.block_bootstrap_p(P.daily_returns(P.weekday_equity(eq)), 1)["passed"]
    bad = M.compute_all(G.load_episodes_csv(d / "cbad_ep.csv"), G.load_equity_csv(d / "cbad_eq.csv"))
    assert not S.gates(bad, "confirmation")["passed"]


def test_full_life_cycle(env, capsys):
    d, state = env
    for cid, fam in (("A", "trend"), ("B", "trend"), ("C", "meanrev"), ("D", "breakout"), ("E", "other")):
        assert reg(env, cid, fam) == 0
    assert "dev_score" not in rd(env, "registry.json")["candidates"]["A"]

    # validation / judge refused before confirmation
    assert run(env, "open-validation", "--id", "A") == 2
    assert confirm(env, "A") == 2                                   # no confirmation marker yet
    # confirmation
    assert run(env, "open-confirmation", "--id", "A") == 0
    assert run(env, "open-confirmation", "--id", "A") == 2          # one per candidate
    assert G.main(["--state-dir", str(state), "open-confirmation", "--id", "ghost"]) == 2
    assert run(env, "open-validation", "--id", "A") == 2            # opened but not yet judged
    assert confirm(env, "A", "clo") == 0
    res = rd(env, "confirmation_result_A.json")
    assert res["overall"] == "PASS" and res["score"] is not None and res["t9_required"] is False
    assert (state / "markers" / "confirmation_spent_A.json").exists()
    assert res["window"] == ["2019-01-01", "2022-11-30"]
    before = (state / "confirmation_result_A.json").read_text()
    assert confirm(env, "A", "clo") == 2                            # second judge refused
    assert (state / "confirmation_result_A.json").read_text() == before
    assert run(env, "open-confirmation", "--id", "B") == 0 and confirm(env, "B", "chi") == 0
    assert run(env, "open-confirmation", "--id", "C") == 0 and confirm(env, "C", "cbad") == 0
    assert rd(env, "confirmation_result_C.json")["overall"] == "FAIL"
    assert rd(env, "confirmation_result_B.json")["score"] > rd(env, "confirmation_result_A.json")["score"]
    # open-validation: refused after a failed confirmation; unconfirmed candidate refused
    assert run(env, "open-validation", "--id", "C") == 2
    assert run(env, "open-validation", "--id", "D") == 2
    assert not (state / "markers" / "validation_open_C.json").exists()

    # validation
    assert run(env, "open-validation", "--id", "A") == 0
    assert G.is_validation_open(state, "A")
    assert judge(env, "validation", "A") == 0
    assert rd(env, "validation_result_A.json")["overall"] == "PASS"
    assert judge(env, "validation", "A") == 2
    assert run(env, "open-validation", "--id", "B") == 0 and judge(env, "validation", "B") == 0
    assert rd(env, "validation_result_B.json")["overall"] == "PASS"

    # sealed goes to the highest CONFIRMATION score among validation passers (B, not A)
    assert run(env, "open-sealed", "--id", "A") == 2
    assert run(env, "open-sealed", "--id", "C") == 2
    assert run(env, "open-sealed", "--id", "D") == 2
    assert run(env, "open-sealed", "--id", "B") == 0
    assert run(env, "open-sealed", "--id", "B") == 2                # one sealed run, ever
    assert judge(env, "sealed", "B") == 0
    sres = rd(env, "sealed_result_B.json")
    assert sres["overall"] == "PASS", sres["failed"]
    assert sres["P5"]["applied"] is False
    assert judge(env, "sealed", "B") == 2

    capsys.readouterr()
    assert run(env, "status") == 0
    st = json.loads(capsys.readouterr().out)
    assert st["confirmation_budget_remaining"] == 27 and st["validation_slots_remaining"] == 1
    assert st["sealed_markers"] == 1
    by = {c["id"]: c for c in st["candidates"]}
    assert by["A"]["validation"] == {"marker": "spent", "result": "PASS"}
    assert by["C"]["confirmation"]["result"] == "FAIL" and by["D"]["confirmation"]["marker"] == "none"


def test_fourth_validation_marker_refused(env):
    for i, cid in enumerate("ABCD"):
        reg(env, cid, f"fam{i}")
        assert run(env, "open-confirmation", "--id", cid) == 0 and confirm(env, cid, "clo") == 0
    for cid in "ABC":
        assert run(env, "open-validation", "--id", cid) == 0
    assert run(env, "open-validation", "--id", "D") == 2            # 4th ever
    assert not (env[1] / "markers" / "validation_open_D.json").exists()


def test_confirmation_budget_of_30_counts_spent_and_refuses_31st(env):
    d, state = env
    for i in range(31):
        (d / f"r{i}.txt").write_text(f"rules {i}")
        G.register(state, f"K{i}", "f", d / "group.txt", d / f"r{i}.txt", d / "params.json", ["H1"], "both")
    for i in range(30):
        G.open_confirmation(state, f"K{i}")
    assert confirm(env, "K0") == 0                                  # spending a marker does not free budget
    assert run(env, "open-confirmation", "--id", "K30") == 2
    assert not (state / "markers" / "confirmation_open_K30.json").exists()
    assert G.status(state)["confirmation_budget_remaining"] == 0


def test_confirmation_rules(env):
    d, state = env
    reg(env, "A", "t")
    reg(env, "B", "t", disc=False)
    run(env, "open-confirmation", "--id", "A")
    # T9 not required at confirmation: 120 episodes (< 200) still PASS; T9 reported as failed
    build_episodes(*CW, 120).to_csv(d / "few_ep.csv", index=False)
    build_episodes(*CW, 120, -5.0).to_csv(d / "few_sep.csv", index=False)
    assert G.main(["--state-dir", str(state), "judge-confirmation", "--id", "A", "--episodes", str(d / "few_ep.csv"),
                   "--equity", str(d / "clo_eq.csv"), "--stress-episodes", str(d / "few_sep.csv"),
                   "--stress-equity", str(d / "clo_seq.csv")]) == 0
    r = rd(env, "confirmation_result_A.json")
    assert r["overall"] == "PASS" and r["gates"]["gates"]["T9"]["passed"] is False
    assert r["gates"]["gates"]["T9"]["threshold"] == 200
    # shrinkage = confirmation minus discovery
    assert r["shrinkage"]["win_rate"] == pytest.approx(r["metrics"]["win_rate"] - 0.5)
    assert r["shrinkage"]["max_drawdown"] == pytest.approx(r["metrics"]["max_drawdown"] - 0.08)
    # no discovery metrics -> no shrinkage
    run(env, "open-confirmation", "--id", "B")
    confirm(env, "B")
    assert rd(env, "confirmation_result_B.json")["shrinkage"] is None
    # episodes whose first entry is outside the window are cut and counted
    both = pd.concat([G.load_episodes_csv(d / "clo_ep.csv"), G.load_episodes_csv(d / "v_ep.csv").assign(
        episode_id=lambda x: x["episode_id"] + 10_000)])
    both.to_csv(d / "both_ep.csv", index=False)
    reg(env, "Z", "z")
    run(env, "open-confirmation", "--id", "Z")
    assert G.main(["--state-dir", str(state), "judge-confirmation", "--id", "Z", "--episodes", str(d / "both_ep.csv"),
                   "--equity", str(d / "clo_eq.csv"), "--stress-episodes", str(d / "clo_sep.csv"),
                   "--stress-equity", str(d / "clo_seq.csv")]) == 0
    rz = rd(env, "confirmation_result_Z.json")
    assert rz["episodes_outside_period_dropped"]["base"] == 250 and rz["metrics"]["n_episodes"] == 250


def test_leaderboard_constructed_set(env, capsys, tmp_path):
    d, state = env
    csv = tmp_path / "registry.csv"
    csv.write_text("variant_id,run_id\n" + "\n".join(f"v{i},r{i}" for i in range(7)) + "\n")
    spec = [("A", "trend", "clo"), ("B", "meanrev", "chi"), ("C", "trend", "cbad"),
            ("D", "meanrev", "clo")]       # D: same family and group as B -> not a second slot
    for cid, fam, which in spec:
        reg(env, cid, fam)
        run(env, "open-confirmation", "--id", cid)
        confirm(env, cid, which)
    reg(env, "U", "unconfirmed")
    capsys.readouterr()
    assert run(env, "leaderboard", "--registry-csv", str(csv)) == 0
    out = capsys.readouterr().out
    assert "N (variants tried) = 7" in out and "confirmation budget left = 26" in out
    lb = rd(env, "leaderboard.json")
    assert lb["N_variants"] == 7 and lb["n_confirmed"] == 4 and lb["n_passed_t1_t8"] == 3
    by = {c["id"]: c for c in lb["candidates"]}
    assert "U" not in by
    assert not by["C"]["passed_t1_t8"] and by["C"]["suggested_slot"] is None and not by["C"]["on_pareto_front"]
    # B (PF 1.83, RR 2.75) dominates A and D (identical to each other apart from PF/RR)
    assert by["B"]["on_pareto_front"] and not by["A"]["on_pareto_front"] and not by["D"]["on_pareto_front"]
    # slots: B first (highest score), A next (trend differs from meanrev), D same family as B and
    # same group as both -> not eligible: it differs from B in neither, so rejected
    assert lb["suggested_validation_slots"] == ["B", "A"]
    assert by["B"]["suggested_slot"] == 1 and by["A"]["suggested_slot"] == 2 and by["D"]["suggested_slot"] is None
    assert [c["id"] for c in lb["candidates"]][0] == "B"           # sorted by score
    # shrinkage vs discovery (PF 2.0): A has PF 4/3
    assert by["A"]["shrinkage"]["profit_factor"] == pytest.approx(4 / 3 - 2.0)
    assert by["B"]["shrinkage"]["profit_factor"] == pytest.approx(550 / 300 - 2.0)
    assert by["A"]["gates"]["T8"] is True and by["C"]["gates"]["T4"] in (True, False)
    assert by["B"]["score"] > by["A"]["score"]


def test_simulator_source_cannot_pass_validation(env):
    reg(env, "A", "trend")
    run(env, "open-confirmation", "--id", "A")
    confirm(env, "A")
    run(env, "open-validation", "--id", "A")
    judge(env, "validation", "A", source="simulator")
    res = rd(env, "validation_result_A.json")
    assert res["overall"] == "FAIL" and res["failed"] == ["P7"]
    assert run(env, "open-sealed", "--id", "A") == 2


def test_bad_input_does_not_burn_marker(env):
    d, state = env
    reg(env, "A", "trend")
    run(env, "open-confirmation", "--id", "A")
    (d / "bad.csv").write_text("a,b\n1,2\n")
    args = ["--state-dir", str(state), "judge-confirmation", "--id", "A", "--episodes", str(d / "bad.csv"),
            "--equity", str(d / "clo_eq.csv"), "--stress-episodes", str(d / "clo_sep.csv"),
            "--stress-equity", str(d / "clo_seq.csv")]
    assert G.main(args) == 1
    assert not (state / "markers" / "confirmation_spent_A.json").exists()
    assert not (state / "confirmation_result_A.json").exists()
    assert confirm(env, "A") == 0


def test_register_refusals(env):
    d, state = env
    assert reg(env, "A", "trend") == 0
    assert reg(env, "A", "trend") == 2                       # duplicate id
    (d / "Z_rules.txt").write_text("rules of A")             # same content as A's rules
    base = ["register", "--family", "x", "--group-file", str(d / "group.txt"),
            "--params-file", str(d / "params.json"), "--timeframes", "H1", "--direction", "long"]
    assert run(env, *base, "--id", "Z", "--rules-file", str(d / "Z_rules.txt")) == 2
    (d / "g4.txt").write_text("\n".join(GROUP[:4]))
    (d / "Y_rules.txt").write_text("other rules")
    b4 = list(base)
    b4[b4.index("--group-file") + 1] = str(d / "g4.txt")
    assert run(env, *b4, "--id", "Y", "--rules-file", str(d / "Y_rules.txt")) == 2
    assert run(env, "open-confirmation", "--id", "nobody") == 2


def test_tampered_rules_file_is_refused(env):
    d, state = env
    reg(env, "A", "trend")
    reg(env, "B", "trend2")
    (d / "A_rules.txt").write_text("rules of A, quietly improved")
    assert run(env, "open-confirmation", "--id", "A") == 2
    assert not (state / "markers" / "confirmation_open_A.json").exists()
    # tampering after the confirmation marker blocks the judge; after confirmation it blocks validation
    assert run(env, "open-confirmation", "--id", "B") == 0
    (d / "B_rules.txt").write_text("changed after the marker")
    assert confirm(env, "B") == 2
    (d / "B_rules.txt").write_text("rules of B")
    assert confirm(env, "B") == 0
    (d / "B_rules.txt").write_text("changed after confirmation")
    assert run(env, "open-validation", "--id", "B") == 2


def test_nothing_in_gate_deletes_or_edits_markers():
    import inspect
    src = inspect.getsource(G)
    for forbidden in ("unlink(", "os.remove", "rmtree", "os.rename"):
        assert forbidden not in src
    assert src.count('"x"') >= 1
