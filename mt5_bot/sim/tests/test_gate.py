"""End-to-end life cycle of gate.py in a temporary state directory."""
import json

import numpy as np
import pandas as pd
import pytest

import gate as G

GROUP = ["EURUSD", "GBPUSD", "USDJPY", "XAUUSD", "US500"]
RGROUP = ["R1", "R2", "R3", "R4", "R5"]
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
    write_set(d, "rc", ("2022-01-01", "2022-11-30"), MONTH_CHANGES[:11], PATTERN)      # recent-track confirmation
    (d / "group.txt").write_text("\n".join(GROUP))
    (d / "rgroup.txt").write_text("\n".join(RGROUP))
    (d / "mixed.txt").write_text("\n".join(GROUP[:3] + RGROUP[:2]))
    (d / "withnone.txt").write_text("\n".join(GROUP[:4] + ["NOSHARE"]))
    (d / "tracks.csv").write_text("symbol,file_name,asset_class,first_H1,track\n"
                                  + "".join(f"{s},{s},X,2000-01-01,long\n" for s in GROUP)
                                  + "".join(f"{s},{s},X,2018-01-01,recent\n" for s in RGROUP)
                                  + "NOSHARE,NOSHARE,Shares,2021-01-01,none\n")
    (d / "params.json").write_text(json.dumps({"fast": 20, "slow": 100}))       # 4 neighbours
    (d / "disc.json").write_text(json.dumps(disc_metrics()))
    return d, state


def reg(env, cid, family, disc=True, track="long", group="group.txt"):
    d, state = env
    (d / f"{cid}_rules.txt").write_text(f"rules of {cid}")
    a = ["--state-dir", str(state), "register", "--id", cid, "--family", family,
         "--group-file", str(d / group), "--rules-file", str(d / f"{cid}_rules.txt"),
         "--params-file", str(d / "params.json"), "--timeframes", "H1", "--direction", "both",
         "--track", track, "--tracks-csv", str(d / "tracks.csv")]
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
        G.register(state, f"K{i}", "f", d / "group.txt", d / f"r{i}.txt", d / "params.json", ["H1"], "both",
                   track="long", tracks_csv=d / "tracks.csv")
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
            "--params-file", str(d / "params.json"), "--timeframes", "H1", "--direction", "long",
            "--track", "long", "--tracks-csv", str(d / "tracks.csv")]
    assert run(env, *base, "--id", "Z", "--rules-file", str(d / "Z_rules.txt")) == 2
    (d / "g4.txt").write_text("\n".join(GROUP[:4]))
    (d / "Y_rules.txt").write_text("other rules")
    b4 = list(base)
    b4[b4.index("--group-file") + 1] = str(d / "g4.txt")
    assert run(env, *b4, "--id", "Y", "--rules-file", str(d / "Y_rules.txt")) == 2
    assert run(env, "open-confirmation", "--id", "nobody") == 2


def test_register_track_rules(env, capsys):
    d, state = env
    # mixed-track group refused, offenders listed
    capsys.readouterr()
    assert reg(env, "M", "x", group="mixed.txt", track="long") == 2
    err = capsys.readouterr().err
    assert "R1 (recent)" in err and "R2 (recent)" in err and "EURUSD" not in err
    assert reg(env, "M", "x", group="mixed.txt", track="recent") == 2
    err = capsys.readouterr().err
    assert "EURUSD (long)" in err
    # a none-track (or unknown) instrument refused
    assert reg(env, "N", "x", group="withnone.txt", track="long") == 2
    assert "NOSHARE (none)" in capsys.readouterr().err
    # a long group registered as recent is refused; track is mandatory (argparse) and API refuses None
    assert reg(env, "L", "x", track="recent") == 2
    with pytest.raises(G.GateRefusal):
        G.register(state, "T", "x", d / "group.txt", d / "L_rules.txt", d / "params.json", ["H1"], "both",
                   track=None, tracks_csv=d / "tracks.csv")
    assert rd(env, "registry.json")["candidates"] == {} if (state / "registry.json").exists() else True
    # good registrations store the track
    assert reg(env, "OK1", "x", track="long") == 0 and reg(env, "OK2", "y", group="rgroup.txt", track="recent") == 0
    c = rd(env, "registry.json")["candidates"]
    assert c["OK1"]["track"] == "long" and c["OK2"]["track"] == "recent"


def test_recent_track_confirmation_window_and_leaderboard_note(env, capsys, tmp_path):
    d, state = env
    reg(env, "R", "rfam", group="rgroup.txt", track="recent")
    reg(env, "L", "lfam", track="long")
    assert run(env, "open-confirmation", "--id", "R") == 0
    assert rd(env, "markers/confirmation_open_R.json")["window"] == ["2022-01-01", "2022-11-30"]
    # judging with a 47-month long-track file: only episodes with first entry in 2022 count
    assert confirm(env, "R", "clo") == 0
    res = rd(env, "confirmation_result_R.json")
    assert res["track"] == "recent" and res["window"] == ["2022-01-01", "2022-11-30"]
    assert res["window_months"] == 11 and res["note"] == "11-month confirmation"
    assert 0 < res["episodes_outside_period_dropped"]["base"] < 250 and res["metrics"]["n_episodes"] < 250
    first = pd.Timestamp(res["window"][0]).timestamp()
    # clean recent set
    reg(env, "R2", "rfam2", group="rgroup.txt", track="recent")
    run(env, "open-confirmation", "--id", "R2")
    assert confirm(env, "R2", "rc") == 0
    r2 = rd(env, "confirmation_result_R2.json")
    assert r2["window_months"] == 11 and r2["overall"] == "PASS", r2["failed"]
    assert r2["metrics"]["n_episodes"] == 250 and r2["episodes_outside_period_dropped"]["base"] == 0
    # long track keeps 47 months and no note
    run(env, "open-confirmation", "--id", "L")
    assert confirm(env, "L", "clo") == 0
    rl = rd(env, "confirmation_result_L.json")
    assert rl["window"] == ["2019-01-01", "2022-11-30"] and rl["window_months"] == 47 and rl["note"] is None
    # leaderboard flags recent-track candidates
    capsys.readouterr()
    assert run(env, "leaderboard", "--registry-csv", str(tmp_path / "none.csv")) == 0
    out = capsys.readouterr().out
    assert out.count("[11-month confirmation]") == 2          # R and R2 only
    lb = rd(env, "leaderboard.json")
    by = {c["id"]: c for c in lb["candidates"]}
    assert by["R2"]["track"] == "recent" and by["R2"]["note"] == "11-month confirmation"
    assert by["R2"]["window_months"] == 11
    assert by["L"]["track"] == "long" and by["L"]["note"] is None and by["L"]["window_months"] == 47
    assert G.status(state)["confirmation_budget_remaining"] == 27       # budgets are global, both tracks
    # validation / sealed windows do not depend on the track
    assert run(env, "open-validation", "--id", "R2") == 0
    assert rd(env, "markers/validation_open_R2.json")["window"] == ["2022-12-01", "2025-11-30"]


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


# ------------------------------------------------------------------------------------------------------------------------------ exact-indicator track (D-138): open-exact / spend-exact
def _exact_unit_dict(instrument="EURUSD"):
    return {"instrument": instrument, "tf": "H1", "htf": None,
            "components": [{"name": "f", "indicator": "fixture_every", "role": "signal", "keys": ["long", "short"], "params": {}, "tf": None, "warmup": 5}],
            "entry": {"op": "marks", "comp": "f", "long_key": "long", "short_key": "short"}}


def _exact_files(tmp_path, addendum="ADD-1", n_listed=None, text_extra=None, list_addendum=None, schema=None, name="list.json"):
    """A unit list of two units and an addendum text that holds its SHA-256 and the count. Returns (list path, addendum path, list sha)."""
    import hashlib
    units = [_exact_unit_dict("EURUSD"), _exact_unit_dict("GBPUSD")]
    d = {"schema": schema or "p3_exact_units/1", "list_id": "L", "level": "L1", "addendum": addendum if list_addendum is None else list_addendum,
         "n_units": 2 if n_listed is None else n_listed, "units": units}
    lp = tmp_path / name
    lp.write_text(json.dumps(d), encoding="utf-8")
    sha = hashlib.sha256(lp.read_bytes()).hexdigest()
    ap = tmp_path / "addendum.md"
    ap.write_text("Addendum ADD-1\nunit list sha256: %s\nunits: 2\n" % sha if text_extra is None else text_extra.format(sha=sha), encoding="utf-8")
    return lp, ap, sha


def test_open_exact_writes_the_marker_with_its_fields(tmp_path):
    lp, ap, sha = _exact_files(tmp_path)
    st = tmp_path / "state"
    m = G.open_exact(st, "ADD-1", ap, lp)
    on_disk = json.loads((st / "markers" / "exact_open_ADD-1.json").read_text())
    assert on_disk == m
    assert m["addendum_id"] == "ADD-1" and m["list_sha256"] == sha and m["n_units"] == 2 and m["kind"] == "exact"
    import hashlib
    assert m["addendum_sha256"] == hashlib.sha256(ap.read_bytes()).hexdigest() and m["written_at"]
    assert G.exact_open_marker(st, "ADD-1")["list_sha256"] == sha


def test_open_exact_refusals_write_nothing(tmp_path):
    st = tmp_path / "state"
    lp, ap, sha = _exact_files(tmp_path)

    def refused(**kw):
        a = kw.pop("addendum_file", ap)
        l = kw.pop("list_file", lp)
        with pytest.raises(G.GateRefusal):
            G.open_exact(st, kw.pop("aid", "ADD-1"), a, l)
        assert not (st / "markers").exists() or not list((st / "markers").glob("exact_open_*"))

    refused(addendum_file=tmp_path / "missing.md")                                       # no addendum file
    refused(list_file=tmp_path / "missing.json")
    refused(aid="bad id/..")                                                              # id rule of the other markers
    bad = tmp_path / "noshaa.md"
    bad.write_text("units: 2\n")
    refused(addendum_file=bad)                                                            # no SHA-256 in the addendum
    bad.write_text("sha %s\nthe list has 20 units\n" % sha)
    refused(addendum_file=bad)                                                            # the count (2) is not in the text ('20' is a different number)
    bad.write_text("units: 2\nsha 0000\n")
    refused(addendum_file=bad)                                                            # a wrong hash text
    lp2, ap2, _ = _exact_files(tmp_path, n_listed=3, name="l2.json")                     # n_units field says 3, the list holds 2
    refused(addendum_file=ap2, list_file=lp2)
    lp3, ap3, _ = _exact_files(tmp_path, list_addendum="OTHER", name="l3.json")           # addendum field of the list is another id
    refused(addendum_file=ap3, list_file=lp3)
    lp4, ap4, _ = _exact_files(tmp_path, schema="p3_exact_units/0", name="l4.json")       # not the engine schema
    refused(addendum_file=ap4, list_file=lp4)
    (tmp_path / "l5.json").write_text("{not json")
    import hashlib
    ap5 = tmp_path / "a5.md"
    ap5.write_text("%s 2" % hashlib.sha256((tmp_path / "l5.json").read_bytes()).hexdigest())
    refused(addendum_file=ap5, list_file=tmp_path / "l5.json")


def test_open_exact_one_list_one_marker_and_spend(tmp_path):
    lp, ap, sha = _exact_files(tmp_path)
    st = tmp_path / "state"
    G.open_exact(st, "ADD-1", ap, lp)
    with pytest.raises(G.GateRefusal):
        G.open_exact(st, "ADD-1", ap, lp)                                                 # an open marker exists
    with pytest.raises(G.GateRefusal):
        G.spend_exact(st, "NOPE", "P3-0001")                                              # no open marker for that id
    with pytest.raises(G.GateRefusal):
        G.spend_exact(st, "ADD-1", "")
    s = G.spend_exact(st, "ADD-1", "P3-0001")
    assert json.loads((st / "markers" / "exact_spent_ADD-1.json").read_text()) == s and s["run_id"] == "P3-0001" and s["list_sha256"] == sha
    with pytest.raises(G.GateRefusal):
        G.open_exact(st, "ADD-1", ap, lp)                                                 # a spent marker also blocks a new open marker
    with pytest.raises(G.GateRefusal):
        G.spend_exact(st, "ADD-1", "P3-0002")
    with pytest.raises(G.GateRefusal):
        G.exact_open_marker(st, "ADD-1")                                                  # spent: the runner's check refuses
    assert (st / "markers" / "exact_open_ADD-1.json").exists()                           # never deleted


def test_exact_cli_and_starts_file(tmp_path, capsys):
    lp, ap, sha = _exact_files(tmp_path)
    st = tmp_path / "state"
    assert G.main(["--state-dir", str(st), "open-exact", "--addendum-id", "ADD-1", "--addendum-file", str(ap), "--units", str(lp)]) == 0
    assert G.main(["--state-dir", str(st), "open-exact", "--addendum-id", "ADD-1", "--addendum-file", str(ap), "--units", str(lp)]) == 2      # second time refused
    p = G.record_exact_start(st, "ADD-1", sha, "P3-0001")
    G.record_exact_start(st, "ADD-1", sha, "P3-0002")
    lines = [json.loads(x) for x in p.read_text().splitlines()]
    assert p.name == "exact_starts_ADD-1.jsonl" and p.parent == st / "markers" and [x["run_id"] for x in lines] == ["P3-0001", "P3-0002"] and lines[0]["list_sha256"] == sha and lines[0]["time"]
    assert G.main(["--state-dir", str(st), "spend-exact", "--addendum-id", "ADD-1", "--run-id", "P3-0002"]) == 0
    assert G.main(["--state-dir", str(st), "spend-exact", "--addendum-id", "ADD-1", "--run-id", "P3-0003"]) == 2
    assert (st / "markers" / "exact_spent_ADD-1.json").exists()
    assert G.main(["--state-dir", str(st), "status"]) == 0                                 # the other subcommands still read the folder with the new files in it
