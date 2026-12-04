"""Weekday filter on the setup library (research/p3_weekday_setups): weekday by server date, signal partition incl. Saturday / Sunday, filter off ==
unchanged p3_setups code, no look-ahead (twin series), each weekday definition trades only its weekday, union comparison logic, descriptive tables,
and the three-step run order on toy data. Synthetic data only."""
import datetime as dt
import json

import numpy as np
import pandas as pd
import pytest

from research.p3_setups import signals as S
from research.p3_setups.sim import core as K
from research.p3_setups.sim import pipeline, toy
from research.p3_weekday_setups import pipeline_ws as PW
from research.p3_weekday_setups import report_ws as RW
from research.p3_weekday_setups import run_ws, ws

MON = 4 * 86400            # 1970-01-05, a Monday
NAN = float("nan")


# ------------------------------------------------------------------------------------------ weekday by server date
def test_weekday_by_server_date_known_dates_and_boundaries():
    mon = int(dt.datetime(2020, 1, 6, tzinfo=dt.timezone.utc).timestamp())
    for k, name in enumerate(ws.WD_ALL):
        assert ws.weekday_of_epoch(mon + k * 86400) == k, name
        assert ws.weekday_of_epoch(mon + k * 86400 + 86399) == k            # 23:59:59 server time is still that date
        assert ws.weekday_of_epoch(mon + k * 86400 - 1) == (k - 1) % 7      # 00:00:00 starts the next
    assert ws.weekday_of_epoch(0) == 3                                       # 1970-01-01 Thursday


def test_weekday_matches_datetime_on_random_epochs():
    rng = np.random.default_rng(1)
    t = rng.integers(500_000_000, 1_700_000_000, 500)
    got = ws.weekday_of_epoch(t)
    want = np.array([dt.datetime.fromtimestamp(int(x), dt.timezone.utc).weekday() for x in t])
    assert (got == want).all()


# ------------------------------------------------------------------------------------------ partition
def hourly_bars(n=24 * 70, seed=3):
    return toy.synthetic_bars(n, seed=seed, step=3600, t0=MON, vol=0.003)       # 24/7: includes Saturday and Sunday bars


@pytest.mark.parametrize("setup", ["T1", "T2", "T3"])
def test_partition_disjoint_complete_and_weekend_listed(setup):
    b = hourly_bars()
    sig = toy.build(b, "H1", setup, rate=0.2)
    p = ws.partition(b["time"].to_numpy(), sig)
    allpos = np.concatenate([p[w] for w in range(5)] + [p["weekend"]])
    assert len(sig) > 100 and len(np.unique(allpos)) == len(allpos) == len(sig)
    wk = ws.weekday_of_epoch(b["time"].to_numpy()[sig["i_sig"].to_numpy()])
    assert len(p["weekend"]) > 0 and (wk[p["weekend"]] >= 5).all()
    assert {int(x) for x in wk[p["weekend"]]} == {5, 6}                      # both Saturday and Sunday signals exist and are in no weekday
    for w in range(5):
        assert (wk[p[w]] == w).all() and len(p[w]) > 0
        assert ws.filter_weekday(b["time"].to_numpy(), sig, w).index.tolist() == sig.index[p[w]].tolist()
    with pytest.raises(ValueError):
        ws.filter_weekday(b["time"].to_numpy(), sig, 5)


def test_weekday_defs_five_per_base():
    base = [("S1", "none", "E1"), ("S7", "trend", "EN")]
    d = ws.weekday_defs(base)
    assert len(d) == 10 and d[0] == ("S1@MON", "none", "E1") and d[4] == ("S1@FRI", "none", "E1") and d[5][0] == "S7@MON"
    assert ws.split_setup("S13@WED") == ("S13", 2) and ws.split_setup("S13") == ("S13", None)


# ------------------------------------------------------------------------------------------ filter off == unchanged code
def task_for(tmp_path, seed=7, tfs="H1", setups=("T1", "T2", "T3"), group="toy_a"):
    src = toy
    defs_ = [(s, f, e) for s in setups for f in K.filters_for("H1") for e in (("E1", "E2", "E3", "EN") if s == "T3" else ("E1", "E2", "E3"))]
    return {"tf": "H1", "track": "long", "group": group, "row": {"symbol": "TOYX", "file_name": "toy", "toy": True, "seed": seed}, "inst_idx": 0,
            "raw": str(tmp_path / "ws"), "raw_ref": str(tmp_path / "ref"), "source": "toy", "defs": defs_, "cell_i": 0}


def test_filter_off_equals_unchanged_code_bitwise(tmp_path):
    r = PW.compare_worker(task_for(tmp_path))
    assert "error" not in r
    assert r["kernel_calls_ref"] == r["kernel_calls_ws"] > 20 and r["kernel_calls_identical"]
    assert r["unit_files_identical"] and r["trade_files_identical"] and r["errors_equal"] and r["n_trades_ref"] > 500


def test_comparison_detects_a_difference(tmp_path):
    """The check is not vacuous: a changed kernel input shows up in the digest."""
    task = task_for(tmp_path)
    log1, log2 = [], []
    PW._record_calls(PW.inst_worker_ws, task, log1)
    orig = K.swing_known

    def bent(h, l, half=K.SWING_HALF):
        a, b = orig(h, l, half)
        a = a.copy()
        a[np.nonzero(np.isfinite(a))[0][5]] += 1.0
        return a, b

    K.swing_known = bent
    try:
        PW._record_calls(PW.inst_worker_ws, task | {"raw": str(tmp_path / "ws2")}, log2)
    finally:
        K.swing_known = orig
    assert log1 != log2


# ------------------------------------------------------------------------------------------ no look-ahead (twin series)
def twin(n=4000, k=2500, seed=5):
    a = toy.synthetic_bars(n, seed=seed, step=3600, t0=MON, vol=0.004)
    b = a.copy()
    rng = np.random.default_rng(99)
    tail = 100 * np.exp(np.cumsum(rng.normal(0, 0.006, n - k)))
    for c in ("open", "high", "low", "close"):
        b.loc[k:, c] = tail * (1 + (0.002 if c == "high" else -0.002 if c == "low" else 0))
    b.loc[k:, "high"] = np.maximum(b.loc[k:, "high"], b.loc[k:, ["open", "close"]].max(axis=1))
    b.loc[k:, "low"] = np.minimum(b.loc[k:, "low"], b.loc[k:, ["open", "close"]].min(axis=1))
    assert a.iloc[:k].equals(b.iloc[:k]) and not a.iloc[k:].equals(b.iloc[k:])
    return a, b, k


@pytest.mark.parametrize("setup", ["S1", "S2", "S3", "S4", "S5", "S7", "S11"])
def test_twin_series_give_identical_weekday_filtered_signals_up_to_the_bar(setup):
    a, b, k = twin()
    margin = 400                                                  # more than the longest look-back / confirmation of any setup
    t = a["time"].to_numpy()
    sa, sb = S.build(a, "H1", setup), S.build(b, "H1", setup)
    cols = [c for c in S.COLUMNS if c != "session_ok"]
    total = 0
    for w in range(5):
        fa = ws.filter_weekday(t, sa, w)
        fb = ws.filter_weekday(t, sb, w)
        fa, fb = fa[fa.i_sig < k - margin].reset_index(drop=True), fb[fb.i_sig < k - margin].reset_index(drop=True)
        assert len(fa) == len(fb)
        total += len(fa)
        for c in cols:
            x, y = fa[c].to_numpy(), fb[c].to_numpy()
            assert np.array_equal(x, y, equal_nan=True) if x.dtype.kind == "f" else (x == y).all(), c
    assert total > 5                                              # not vacuous


def test_twin_series_toy_signals_and_trades_up_to_the_bar():
    a, b, k = twin()
    t = a["time"].to_numpy()
    for setup in ("T1", "T2", "T3"):
        sa, sb = toy.build(a, "H1", setup, rate=0.05), toy.build(b, "H1", setup, rate=0.05)
        for w in range(5):
            fa, fb = ws.filter_weekday(t, sa, w), ws.filter_weekday(t, sb, w)
            fa, fb = fa[fa.i_sig < k - 500], fb[fb.i_sig < k - 500]
            assert len(fa) > 0
            for c in ("i_sig", "side", "entry_type"):
                assert (fa[c].to_numpy() == fb[c].to_numpy()).all()


# ------------------------------------------------------------------------------------------ each weekday definition trades only its weekday
def test_each_weekday_definition_trades_only_signal_bars_of_that_weekday():
    b = hourly_bars(24 * 120, seed=11)
    t = b["time"].to_numpy()
    sig = toy.build(b, "H1", "T1", rate=0.1)
    A = toy.atr20(b["high"].to_numpy(), b["low"].to_numpy(), b["close"].to_numpy())
    n_tot = 0
    for w in range(5):
        sf = ws.filter_weekday(t, sig, w)
        tr = K.simulate(b, sf, "E1", 0.0, 0.0)
        assert len(tr) > 5
        n_tot += len(tr)
        assert (ws.weekday_of_epoch(tr["t_sig"].to_numpy()) == w).all()
        assert (ws.weekday_of_epoch(t[tr["i_sig"].to_numpy()]) == w).all()
    # through the worker: market entries of T1 are at the bar after the signal bar
    task = task_for(__import__("pathlib").Path("/tmp/ws_scratch/t_each"), setups=("T1",))
    deflist = ws.weekday_defs([("T1", "none", "E1")])
    r = PW.inst_worker_ws({**task, "defs": deflist, "raw_ref": None})
    d = pipeline.cell_dir(task["raw"], "H1", "long", "toy_a")
    with np.load(d / (r["name"] + ".trades.npz")) as z:
        kk, te = z["d"], z["t_entry"]
        assert set(np.unique(kk)) == set(range(5))
        for w in range(5):
            tw = te[kk == w]
            assert len(tw) > 20 and (ws.weekday_of_epoch(tw - 3600) == w).all()


# ------------------------------------------------------------------------------------------ union comparison logic
def flat_bars(n, t0=MON, p=100.0):
    t = t0 + 3600 * np.arange(n, dtype=np.int64)
    z = np.full(n, p)
    return pd.DataFrame({"time": t, "open": z, "high": z + 0.05, "low": z - 0.05, "close": z})


def sg(i, side=1, stop=98.0):
    return {"i_sig": i, "side": side, "entry_type": "market", "entry_price": NAN, "stop_price": stop, "expire_bars": NAN, "cancel_level": NAN,
            "cancel_side": NAN, "natural_target": NAN, "A": 1.0, "trend_ok": True, "session_ok": True, "uses_entry_open": False, "setup": "X"}


def union_of(bars, rows):
    sf = pd.DataFrame(rows)
    t = bars["time"].to_numpy()
    o, h, l, c = (bars[k].to_numpy() for k in ("open", "high", "low", "close"))
    n = len(bars)
    sp, ok = np.zeros(n), np.ones(n, bool)
    swh, swl = K.swing_known(h, l)
    idx = ws.partition(t, sf)
    sa_u = K.signal_arrays(sf)
    res_u = K.run_arrays(o, h, l, c, sp, ok, swh, swl, sa_u, K.EXITS["E1"])
    res_w = {w: K.run_arrays(o, h, l, c, sp, ok, swh, swl, K.signal_arrays(sf.iloc[idx[w]]), K.EXITS["E1"]) for w in range(5)}
    return PW.compare_union(len(sf), idx, res_u, res_w, sa_u)


def test_union_identical_when_nothing_blocks_and_no_weekend_signals():
    bars = flat_bars(24 * 30)
    # Monday 00:00 + 0 h, Wednesday 10:00 (i=58), Friday 12:00 (i=108); each trade lasts <= 64 bars: 0->64, 58 is blocked? use spacing > 64
    c = union_of(bars, [sg(1), sg(24 * 3 + 2), sg(24 * 9 + 5)])           # Mon, Thu, Wed(next week)
    assert c["identical"] and c["trades_unfiltered"] == c["trades_union"] == 3 and c["only_union"] == c["only_unfiltered"] == 0
    assert c["common_field_mismatches"] == 0


def test_union_difference_from_one_position_blocking_is_classified_and_chain_measured():
    bars = flat_bars(24 * 30)
    c = union_of(bars, [sg(1), sg(24 + 3)])          # Mon 01:00 position runs 64 bars; Tue 03:00 signal is blocked unfiltered, free in the Tuesday version
    assert not c["identical"] and c["only_union"] == 1 and c["only_union_blocked_in_unfiltered"] == 1 and c["only_union_other"] == 0
    assert c["only_unfiltered"] == 0 and c["chain_position_open"] == 1 and c["chain_not_found"] == 0


def test_union_weekend_signal_trade_is_listed_not_blocking_class():
    bars = flat_bars(24 * 30)
    c = union_of(bars, [sg(24 * 5 + 2), sg(24 * 5 + 40)])        # Saturday 02:00; the second signal is Sunday (i = 160 -> day 6)
    assert c["only_unfiltered_weekend_signal"] == 1 and c["only_unfiltered_other"] == 0 and c["only_union"] == 0
    assert len(c["weekend_rows_taken"]) == 1
    # a weekend position blocks a Monday signal in the unfiltered book only: the Monday trade is union-only, blocked by an open position
    c2 = union_of(bars, [sg(24 * 6 + 5), sg(24 * 7 + 2)])         # Sunday 05:00 then Monday 02:00 (21 h later)
    assert c2["only_union"] == 1 and c2["only_union_blocked_in_unfiltered"] == 1 and c2["chain_position_open"] == 1 and c2["only_unfiltered_weekend_signal"] == 1


def test_later_trade_moved_by_a_blocking_case_counts_as_unfiltered_only_blocked():
    bars = flat_bars(24 * 40)
    # Mon i=1 (long, runs to ~65). Tue i=27 blocked unfiltered, taken Tue-version (to ~91). Wed i=80: free in unfiltered (Mon trade over), blocked in Wed? no.
    # Make the later one the same weekday as the union-only one: Tue i=27 and Tue next week is too far; use Tue i=27 (union-only) and Tue i=40 (same day):
    c = union_of(bars, [sg(1), sg(27), sg(70)])    # i=70 is Wed 22:00 in the unfiltered book free after ~65 -> taken; Wed version: free too
    assert c["only_union"] == 1 and c["only_unfiltered"] == 0
    c = union_of(bars, [sg(1), sg(27), sg(90)])    # i=90 is Thu; Tue trade (27..) runs ~28-92 -> unfiltered takes Thu 90 (free since 65), Thu version also takes it
    assert c["only_unfiltered"] == 0
    c = union_of(bars, [sg(1), sg(27), sg(30)])    # two Tuesday signals: unfiltered: 1 taken, 27 blocked, 30 blocked; Tuesday version: 27 taken, 30 blocked
    assert c["only_union"] == 1 and c["only_unfiltered"] == 0


def test_verdict_logic():
    base = {"trades_unfiltered": 100, "trades_union": 100, "trades_in_both": 100, "common_field_mismatches": 0, "only_unfiltered": 0, "only_unfiltered_weekend_signal": 0,
            "only_unfiltered_weekday_blocked_in_weekday_version": 0, "only_unfiltered_other": 0, "only_union": 0, "only_union_blocked_in_unfiltered": 0, "only_union_other": 0,
            "chain_position_open": 0, "chain_pending_order_only": 0, "chain_not_found": 0, "identical": True}
    part = pd.DataFrame([{"weekday_sets_disjoint": True, "union_plus_weekend_equals_unfiltered": True, "n_weekend": 3, "signals_filtered": 50}])
    v = run_ws.verdict(pd.DataFrame([base]), part, True)
    assert v["section"] == "3ao_part3"
    d = base | {"identical": False, "only_union": 2, "only_union_blocked_in_unfiltered": 2, "chain_position_open": 2, "only_unfiltered_weekend_signal": 1, "only_unfiltered": 1}
    v = run_ws.verdict(pd.DataFrame([d]), part, True)
    assert v["section"] == "3aq" and v["condition_c_d081"] and not v["condition_c_strict_word_for_word"]
    assert run_ws.verdict(pd.DataFrame([d]), part, False)["section"] == "none"
    assert run_ws.verdict(pd.DataFrame([d | {"only_union_other": 1, "only_union": 3}]), part, True)["section"] == "none"
    assert run_ws.verdict(pd.DataFrame([d | {"chain_not_found": 1}]), part, True)["section"] == "none"
    bad = part.assign(weekday_sets_disjoint=False)
    assert run_ws.verdict(pd.DataFrame([d]), bad, True)["section"] == "none"


# ------------------------------------------------------------------------------------------ descriptive tables
def test_rank_corr_and_persistence_on_synthetic_table():
    assert RW.rank_corr([1, 2, 3, 4, 5], [10, 20, 30, 40, 50]) == pytest.approx(1.0)
    assert RW.rank_corr([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]) == pytest.approx(-1.0)
    assert np.isnan(RW.rank_corr([1, 1, 1, 1, 1], [1, 2, 3, 4, 5]))
    r = {"base_id": "b1", "base_setup": "S1", "filter": "none", "exit": "E1", "cell": "long:index"}
    mA, mB, n = [0.1, 0.3, -0.1, 0.0, 0.2], [0.0, 0.2, -0.2, 0.1, -0.1], 100
    for k, name in enumerate(ws.WD):
        r.update({"n_A_" + name: n, "mean_r_A_" + name: mA[k], "n_B_" + name: n, "mean_r_B_" + name: mB[k]})
    r2 = dict(r, base_id="b2", n_B_FRI=0, mean_r_B_FRI=NAN)
    pers = RW.persistence(pd.DataFrame([r, r2]))
    assert pers["complete"].tolist() == [True, False]
    p = pers.iloc[0]
    assert p["best_weekday_A"] == "TUE" and p["above_primary"] and p["above_secondary"] and p["mean_r_B_others_unweighted"] == pytest.approx(-0.05)
    assert p["spearman_A_B"] == pytest.approx(RW.rank_corr(mA, mB))
    s = RW.persistence_summary(pers)
    assert s.iloc[0]["complete"] == 1 and s.iloc[0]["best_A_above_others_B_primary"] == 1 and s.iloc[0]["expected_by_chance_50pct_primary"] == 0.5


# ------------------------------------------------------------------------------------------ run order on toy data
def test_three_modes_on_toy_data_and_the_order_is_enforced(tmp_path):
    out = str(tmp_path / "o")
    with pytest.raises(SystemExit):
        run_ws.main(["--mode", "union", "--source", "toy", "--out", out])
    with pytest.raises(SystemExit):
        run_ws.main(["--mode", "count", "--source", "toy", "--out", out])
    with pytest.raises(SystemExit):                                                    # smoke needs --out
        run_ws.main(["--mode", "compare", "--source", "toy"])
    c = run_ws.main(["--mode", "compare", "--source", "toy", "--out", out, "--n-sets", "5"])
    rj = json.load(open(tmp_path / "o" / "runs" / c / "run.json"))
    assert rj["counted"] is False and rj["notes"]["condition_b_ok"] is True and rj["loader_rules_required"].startswith("loader rules v5")
    u = run_ws.main(["--mode", "union", "--source", "toy", "--out", out, "--compare-run", c])
    uj = json.load(open(tmp_path / "o" / "runs" / u / "run.json"))
    assert uj["counted"] is False and uj["verdict"]["section"] in ("3aq", "3ao_part3", "none")
    if uj["verdict"]["section"] == "none":
        with pytest.raises(SystemExit):
            run_ws.main(["--mode", "count", "--source", "toy", "--out", out, "--union-run", u])
        return
    n = run_ws.main(["--mode", "count", "--source", "toy", "--out", out, "--union-run", u, "--n-sets", "5"])
    nj = json.load(open(tmp_path / "o" / "runs" / n / "run.json"))
    assert nj["counted"] is True and nj["notes"]["n_definitions_counted"] == 5 * nj["notes"]["n_base_definitions"]
    for k in ("programme_sha256", "addendum6_sha256", "addendum8_sha256"):
        assert len(nj[k]) == 64
    reg = pd.read_csv(tmp_path / "o" / "registry_stage3aq.csv.gz")
    assert reg.shape == (nj["notes"]["n_definitions_counted"], 21) and reg["variant_id"].is_unique
