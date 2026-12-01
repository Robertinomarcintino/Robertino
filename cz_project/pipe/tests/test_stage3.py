import json
import math

import numpy as np
import pandas as pd
import pytest

from pipe import evalcore, figures, gate, optimize, plateau, portfolio, stats, validate, windows
from sim import fastsim as fs

SPL = "runs/P1-0002/splits.parquet"
KEY = "1D-4H__index"
D = 86400 * 10**9


def Phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def test_dsr_hand():
    # N=3, V=0.04 -> SR0 = 0.2*((1-g)*0.4307273 + g*1.1619569) = 0.1705609
    assert abs(stats.expected_max_sharpe(0.04, 3) - 0.17056089923) < 1e-9
    d = stats.deflated_sharpe(0.25, 101, 0.0, 3.0, 3, 0.04)
    z = (0.25 - 0.17056089923) * 10 / math.sqrt(1 - 0 + (3 - 1) / 4 * 0.0625)
    assert abs(d - Phi(z)) < 1e-9 and 0.78 < d < 0.79
    # skew and fat tails lower it
    assert stats.deflated_sharpe(0.25, 101, -1.0, 8.0, 3, 0.04) < d
    assert stats.sharpe_variance([0.1], 101) == pytest.approx(1 / 100)
    assert stats.sharpe_variance([0.1, 0.5, 0.9], 101) == pytest.approx(0.16)


def test_bh_hand():
    p = [0.001, 0.008, 0.039, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212, 0.216]
    rej, adj = stats.benjamini_hochberg(p, 0.05)
    assert rej.sum() == 2 and rej[:2].all()
    assert adj[0] == pytest.approx(0.01) and adj[1] == pytest.approx(0.04)
    assert adj[4] == pytest.approx(0.042 * 10 / 5) or adj[4] <= 0.42
    r2, _ = stats.benjamini_hochberg([0.01, np.nan, 0.5], 0.10)
    assert list(r2) == [True, False, False]


def test_portfolio_cap_and_units():
    t0 = 10**18
    # 7 instruments open at the same time: 6 admitted, the alphabetically last skipped
    sym = np.array(list("abcdefg"))
    ok = portfolio.admit(sym, np.full(7, t0), np.full(7, t0 + D), np.ones(7, int))
    assert ok.sum() == 6 and not ok[6]
    # same symbol, 4 units: 3 allowed
    ok = portfolio.admit(np.array(["x"] * 4), t0 + np.arange(4), np.full(4, t0 + D), np.array([1, 2, 3, 3]))
    assert list(ok) == [True, True, True, False]
    # a later trade is admitted once earlier exits free capacity (exit == entry frees)
    ok = portfolio.admit(np.array(list("abcdefg")), np.r_[np.full(6, t0), t0 + D], np.full(7, t0 + D), np.ones(7, int))
    assert ok.all()
    # skipped first unit -> its pyramid unit is skipped as well
    sym = np.array(list("abcdefg") + ["g"])
    ok = portfolio.admit(sym, np.r_[np.full(7, t0), t0 + 5], np.full(8, t0 + D), np.r_[np.ones(7, int), 2])
    assert not ok[6] and not ok[7]
    # deterministic: shuffled input gives the same admitted set
    rng = np.random.default_rng(0)
    n = 200
    e = t0 + rng.integers(0, 50, n)
    x = e + rng.integers(1, 30, n)
    s = rng.choice(list("abcdefghij"), n)
    u = rng.integers(1, 3, n)
    a1 = portfolio.admit(s, e, x, u)
    perm = rng.permutation(n)
    a2 = portfolio.admit(s[perm], e[perm], x[perm], u[perm])
    key = lambda m, ss, ee, xx, uu: sorted(zip(ss[m], ee[m], xx[m], uu[m]))
    assert key(a1, s, e, x, u) == key(a2, s[perm], e[perm], x[perm], u[perm])


def test_portfolio_metrics():
    t0 = np.datetime64("2026-01-05", "ns").astype(np.int64)
    df = pd.DataFrame(dict(symbol=["a", "b", "a"], entry_ts=[t0, t0, t0 + 3 * D], exit_ts=[t0 + D, t0 + 2 * D, t0 + 4 * D],
                           unit=[1, 1, 1], r0=[1.0, -0.5, 2.0]))
    m, mask = portfolio.run(df, t0, t0 + 30 * D)
    assert mask.all() and m["trades"] == 3 and m["skipped_cap"] == 0 and abs(m["net_r"] - 2.5) < 1e-12
    assert abs(m["max_dd_r"] - 0.5) < 1e-12 and abs(m["net_r_over_dd"] - 5.0) < 1e-12


def test_windows_and_sealed():
    sp = pd.read_parquet(SPL)
    h = sp[sp.eligible & (sp.track == "H")].iloc[0].to_dict()
    m = sp[sp.eligible & (sp.track == "M")].iloc[0].to_dict()
    assert windows.bounds(h, "vault")["sealed"] and windows.bounds(h, "test")["end_ts"] is None
    assert windows.bounds(h, "validation")["emb"] == h["t_train_end_embargo_until"]
    with pytest.raises(ValueError):
        windows.bounds(h, "holdout")
    with pytest.raises(ValueError):
        windows.bounds(m, "vault")
    assert windows.bounds(m, "holdout")["hi"] == m["n_entry"]
    for w in ("vault", "test"):
        with pytest.raises(PermissionError):
            evalcore.window_series(h, w)
    with pytest.raises(PermissionError):
        evalcore.Universe([h], "vault")


def test_pareto_score_and_neighbours():
    df = pd.DataFrame(dict(w_net_r=[10, 8, 5, 12], w_pf=[1.5, 1.6, 1.2, 1.4], w_win_rate=[.5, .5, .4, .45],
                           w_payoff=[1.5] * 4, w_max_dd_r=[5, 4, 9, 6], w_r2=[.9, .8, .5, .85]))
    pm = validate.pareto_mask(df)
    assert list(pm) == [True, True, False, True]          # 2 is dominated by 0
    sc = validate.section10_score(df[pm])
    assert len(sc) == 3 and sc.max() <= 1 and sc.min() >= 0
    one = validate.section10_score(df.iloc[:1])
    assert one[0] == pytest.approx(1.0)
    cells = pd.DataFrame(dict(symbol=["aaa.us", "bbb.us", "ccc.us", "ddd.us", "eurusd"], region=["us"] * 4 + ["world"],
                              asset_class=["nyse stocks"] * 3 + ["nasdaq stocks", "currencies"], cost_class=["us_stock"] * 4 + ["fx"],
                              dv=[1e6, 2e6, 1e9, 1e6, np.nan], net_r=[1.0, 2.0, -1.0, 5.0, 1.0]))
    p = validate.peers_of("aaa.us", cells)
    assert list(p.symbol) == ["bbb.us", "ccc.us"]         # same folder only, nearest dollar volume first
    sh, n, ok = validate.neighbour_check("aaa.us", cells)
    assert (sh, n, ok) == (0.5, 2, False)
    fx = pd.DataFrame(dict(symbol=["eurusd", "eurgbp", "gbpjpy", "usdchf"], region="world", asset_class="currencies",
                           cost_class="fx", dv=np.nan, net_r=[1, 1, 1, -1.0]))
    assert set(validate.peers_of("eurusd", fx).symbol) == {"eurgbp", "usdchf"}


def test_walk_forward_folds():
    pos = np.linspace(0, 0.9999, 1000)
    adm = pd.DataFrame(dict(pos=pos, r0=np.where(pos < 0.5, -1.0, 1.0)))
    nets = validate.walk_forward(adm)
    assert len(nets) == 5 and nets[0] < 0 and nets[-1] > 0


def _forward_doc():
    base = {c[1]: c[2] for c in __import__("pipe.configs", fromlist=["x"]).load_configs("runs/P1-0002/stage1_configs.json")}
    from pipe import configs as cm
    return dict(studies={KEY: dict(n_passing_selected=0, configs=[
        dict(name="BASE", trial=None, params=cm._vec_to_dict(base["BASE"])),
        dict(name="BASE_LONG", trial=None, params=cm._vec_to_dict(base["BASE_LONG"]))])})


def test_validate_pipeline_train_standin():
    cand, cells = validate.run_window(_forward_doc(), SPL, "train", 1000, jobs=1)
    assert len(cand) == 2 and set(validate.GATES) <= set(cand.columns)
    for c in ("dsr", "w_net_r_p1", "w_net_r_sp3", "w_n_long", "w_n_grade4", "wf_folds_positive", "neighbour_share_best",
              "bh_pass_portfolio", "pareto_front", "score_s10", "t_pf", "w_skew_daily"):
        assert c in cand.columns
    assert cand.cand_id.tolist() == [f"{KEY}#BASE", f"{KEY}#BASE_LONG"]
    assert (cand.w_n_short[cand.config == "BASE_LONG"] == 0).all()          # direction config honoured
    assert len(cells) == 0 or {"nw_p", "bh_q", "bh_reject", "n_ge30"} <= set(cells.columns)
    with pytest.raises(SystemExit):
        validate.main(["--window", "vault", "--forward", "x", "--out", "y", "--n-total", "1"])


def test_plateau_small(monkeypatch):
    st = [s for s in optimize.list_studies(SPL) if s["key"] == KEY][0]
    monkeypatch.setattr(plateau, "NUMERIC", ["ema_fast", "cooldown", "sl_mult", "wick_tol"])
    uni = evalcore.Universe(st["rows"], "train", jobs=1)
    vec = optimize.repair(fs.default_vector() * 1.0)
    vec[fs.IDX["sr_mult"]] = 0.25
    vec[fs.IDX["ema_band_mult"]] = 0.25
    vec[fs.IDX["sl_mult"]] = 0.6
    t, summ, keys = plateau.plateau(uni, vec, "train")
    uni.close()
    assert set(t.kind) <= {"oat", "grid"} and (t.kind == "oat").sum() == 8 and (t.kind == "grid").sum() > 0
    assert summ["n_variants_evaluated"] == len(keys) - 1 and "pass" in summ
    v = plateau.moved(vec, "cooldown", 1)
    assert v[fs.IDX["cooldown"]] == vec[fs.IDX["cooldown"]] + 1
    lo, hi, _ = fs.BOUNDS["wick_tol"]
    assert plateau.moved(vec, "wick_tol", -50)[fs.IDX["wick_tol"]] == lo


def _fake_trades(n_months=6, per=20, win=True):
    t0 = np.datetime64("2026-01-05", "ns").astype(np.int64)
    rows = []
    for mth in range(n_months):
        for i in range(per):
            e = t0 + (mth * 30 + i) * D
            r = 1.0 if i % 4 else -0.5
            rows.append(dict(symbol=f"s{i % 3}", entry_ts=e, exit_ts=e + D, unit=1, direction=1, grade=2, r0=r,
                             r1=r - .01, in_win=True))
    df = pd.DataFrame(rows)
    if not win:
        df[["r0", "r1"]] = -0.5
    meta = pd.DataFrame(dict(w0=[t0], w1=[t0 + 200 * D]))
    return df, meta


def _fwd_file(tmp_path, key=KEY):
    doc = _forward_doc()
    doc["studies"] = {key: doc["studies"][KEY]}
    p = tmp_path / "fwd.json"
    p.write_text(json.dumps(doc))
    return str(p)


def test_gate_one_read_and_test_after_vault(tmp_path):
    fwd = _fwd_file(tmp_path)
    spent, out = tmp_path / "spent", tmp_path / "gate"
    calls = []

    def ev(good):
        def f(rows, window, vec):
            marker = spent / f"{gate.safe(KEY + '#BASE')}__{window}.json"
            assert marker.exists(), "marker must exist before bars are read"
            calls.append(window)
            return _fake_trades(win=good)
        return f
    base = ["--candidate", f"{KEY}#BASE", "--forward", fwd, "--spent-dir", str(spent), "--out", str(out)]
    with pytest.raises(SystemExit, match="vault to have been read"):      # test before vault
        gate.main(base + ["--window", "test"], evaluator=ev(True))
    assert not (spent / f"{gate.safe(KEY + '#BASE')}__test.json").exists() and calls == []
    res = gate.main(base + ["--window", "vault"], evaluator=ev(True))
    assert res["passed"] and calls == ["vault"]
    with pytest.raises(SystemExit, match="already spent"):                 # second read refused
        gate.main(base + ["--window", "vault"], evaluator=ev(True))
    assert calls == ["vault"]
    res = gate.main(base + ["--window", "test"], evaluator=ev(True))     # 120 trades -> judged
    assert res["status"] == "pass" and calls == ["vault", "test"]
    with pytest.raises(SystemExit, match="already spent"):
        gate.main(base + ["--window", "test"], evaluator=ev(True))
    with pytest.raises(SystemExit, match="does not exist for track"):
        gate.main(base + ["--window", "holdout"], evaluator=ev(True))


def test_gate_test_refused_after_failed_vault_and_inconclusive(tmp_path):
    fwd = _fwd_file(tmp_path)
    spent, out = tmp_path / "spent", tmp_path / "gate"
    base = ["--candidate", f"{KEY}#BASE", "--forward", fwd, "--spent-dir", str(spent), "--out", str(out)]
    res = gate.main(base + ["--window", "vault"], evaluator=lambda r, w, v: _fake_trades(win=False))
    assert not res["passed"] and res["status"] == "fail"
    with pytest.raises(SystemExit, match="passed vault"):
        gate.main(base + ["--window", "test"], evaluator=lambda r, w, v: _fake_trades())
    # inconclusive: < 20 trades on test
    spent2, out2 = tmp_path / "s2", tmp_path / "o2"
    b2 = ["--candidate", f"{KEY}#BASE", "--forward", fwd, "--spent-dir", str(spent2), "--out", str(out2)]
    gate.main(b2 + ["--window", "vault"], evaluator=lambda r, w, v: _fake_trades())
    r = gate.main(b2 + ["--window", "test"], evaluator=lambda r, w, v: _fake_trades(1, 10))
    assert r["status"] == "inconclusive" and not r["passed"]


def test_gate_track_m_holdout_only(tmp_path):
    mkey = "1H-15m__index"
    fwd = _fwd_file(tmp_path, mkey)
    args = ["--candidate", f"{mkey}#BASE", "--forward", fwd, "--spent-dir", str(tmp_path / "s"), "--out", str(tmp_path / "o")]
    with pytest.raises(SystemExit, match="does not exist for track M"):
        gate.main(args + ["--window", "vault"], evaluator=lambda r, w, v: _fake_trades())
    r = gate.main(args + ["--window", "holdout"], evaluator=lambda r, w, v: _fake_trades())
    assert r["exploratory"]


def test_figures_smoke(tmp_path):
    df, _ = _fake_trades()
    foot = figures.footer_text("T-0", "2026", {"data-3": ["abcdef0123456789"]})
    assert "cm-0.3" in foot and "abcdef01" in foot
    figures.equity_curve(df, tmp_path / "e.png", foot, [("val", int(df.exit_ts.min()), int(df.exit_ts.max()))])
    figures.portfolio_equity_dd(df, tmp_path / "p.png", foot)
    figures.monthly_heatmap(df, tmp_path / "m.png", foot)
    figures.r_histogram(df, tmp_path / "h.png", foot)
    row = pd.Series(dict(cand_id="x", w_net_r=1., w_net_r_p1=.5, w_net_r_p2=0., w_net_r_atr=.2, w_net_r_sp2=.3, w_net_r_sp3=-.1,
                         **{f"w_n_grade{i}": i for i in (1, 2, 3, 4)}, **{f"w_net_r_grade{i}": i - 2. for i in (1, 2, 3, 4)}))
    figures.cost_sensitivity(row, tmp_path / "c.png", foot)
    figures.grade_breakdown(row, tmp_path / "g.png", foot)
    grid = pd.DataFrame(dict(kind="grid", p1="a", p2="b", d1=[-1, 1, 0], d2=[0, 1, -1], net_r=[1., -1., 2.]))
    figures.plateau_heatmap(grid, tmp_path / "pl.png", foot)
    figures.search_pressure(pd.DataFrame(dict(study="s", trial=range(5), score=[-1, .1, .05, .2, .1])), tmp_path / "s.png", foot)
    figures.pareto_scatter(pd.DataFrame(dict(w_pf=[1.2, 1.4], w_max_dd_r=[5, 8], w_win_rate=[.4, .5], pareto_front=[True, False])),
                           tmp_path / "pa.png", foot)
    assert len(list(tmp_path.glob("*.png"))) == 9
