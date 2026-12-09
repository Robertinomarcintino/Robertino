# -*- coding: utf-8 -*-
"""RECENT-1 selection script on made-up trades (no market data)."""
import gzip

import numpy as np
import pandas as pd
import pytest

from research.p3_exact_audit import recent1_select as R
from research.p3_search import mining as M

DAY = 86400


def _rows(uid, side, t0, t1, n, r, fin=0.0, hold=DAY):
    te = np.linspace(t0, t1 - 2 * DAY, n).astype(np.int64)
    rr = np.broadcast_to(np.asarray(r, float), (n,)) if np.ndim(r) == 0 else np.asarray(r, float)
    return pd.DataFrame({"unit_id": uid, "t_signal": te, "t_entry": te, "t_exit": te + hold, "side": side, "fill": 1.0, "exit_price": 1.0, "stop_distance": 0.01,
                         "r_before_commission": rr, "r_after_commission": rr, "exit_reason": "XCC", "zone": 2, "next_open_worse_r": 0.0, "financing_r": fin})


def _write(df, p):
    with gzip.open(p, "wt") as fh:
        fh.write("# run P3-0000 | data x | footer line as run_level writes it\n")
        df.to_csv(fh, index=False)
    return p


def _alt(n, a, b):
    """n values alternating a, b (a win / loss pattern with a known mean)."""
    return np.where(np.arange(n) % 2 == 0, a, b).astype(float)


def test_extract_windows_net_and_side(tmp_path):
    df = pd.concat([_rows("S1|AAA|H4", 1, R._ts("2018-01-01"), R._ts("2019-01-01"), 10, 1.0),          # before TUNE: dropped
                    _rows("S1|AAA|H4", 1, R._ts("2020-01-01"), R._ts("2020-06-01"), 10, 0.5, fin=0.2),
                    _rows("S2|BBB|H4", -1, R._ts("2024-01-01"), R._ts("2024-03-01"), 5, 0.3, fin=np.nan)])
    d = R.extract(_write(df, tmp_path / "t.csv.gz"), chunksize=7)
    assert list(d["names"]) == ["S1|AAA|H4", "S2|BBB|H4"]
    assert list(d["side"]) == [1, -1]
    assert len(d["u"]) == 15
    assert np.allclose(d["net"][d["u"] == 0], 0.3) and np.allclose(d["net"][d["u"] == 1], 0.3)       # 0.5 - 0.2; NaN financing counted as 0


def test_extract_refuses_a_unit_with_both_sides(tmp_path):
    df = pd.concat([_rows("S1|AAA|H4", 1, R._ts("2020-01-01"), R._ts("2020-02-01"), 3, 0.1), _rows("S1|AAA|H4", -1, R._ts("2020-03-01"), R._ts("2020-04-01"), 3, 0.1)])
    with pytest.raises(SystemExit):
        R.extract(_write(df, tmp_path / "t.csv.gz"))


def _data(units):
    """units: list of (uid, side, [(t0, t1, n, r), ...]) -> the dict extract returns."""
    names, sides, us, tes, txs, nets = [], [], [], [], [], []
    for k, (uid, side, blocks) in enumerate(units):
        names.append(uid)
        sides.append(side)
        for (t0, t1, n, r) in blocks:
            f = _rows(uid, side, t0, t1, n, r)
            us.append(np.full(n, k, np.int32))
            tes.append(f["t_entry"].to_numpy())
            txs.append(f["t_exit"].to_numpy())
            nets.append(f["r_after_commission"].to_numpy())
    return {"names": np.array(names, dtype=object), "side": np.array(sides, np.int8), "u": np.concatenate(us), "te": np.concatenate(tes), "tx": np.concatenate(txs), "net": np.concatenate(nets)}


def _tune_blocks(n_per_year, r_per_year):
    return [(a, b, n_per_year, _alt(n_per_year, r + 1.0, r - 1.0)) for (a, b), r in zip(R.TUNE_YEARS, r_per_year)]


def test_tune_stats_and_eligibility():
    d = _data([("S1|AAA|H4", 1, _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])),            # eligible
               ("S2|AAA|H4", 1, _tune_blocks(70, [0.2, -0.1, 0.2, 0.2])),           # a losing tune year
               ("S3|BBB|H4", 1, _tune_blocks(50, [0.2, 0.2, 0.2, 0.2]))])           # 200 tune trades < 240
    ts = R.tune_stats(d)
    assert list(ts["n"]) == [280, 280, 200]
    assert ts.loc[0, "y2_sum"] == pytest.approx(70 * 0.2)
    m = d["u"] == 0
    wt, _, _ = M.weekly_t_events(M.week_index(d["te"][m]), d["net"][m]) if hasattr(M, "weekly_t_events") else (None, None, None)
    if wt is not None:
        assert ts.loc[0, "t"] == pytest.approx(wt)
    assert list(R.eligible(ts)) == [True, False, False]


def test_choice_ignores_the_check_window_and_takes_one_unit_per_market():
    good = _tune_blocks(70, [0.3, 0.3, 0.3, 0.3])
    ok = _tune_blocks(70, [0.1, 0.1, 0.1, 0.1])
    base = [("S1|AAA|H4", 1, good), ("S2|AAA|H4", -1, ok), ("S3|BBB|H4", 1, ok)]
    chk_a = [(R.CHECK[0], R.CHECK[1], 150, _alt(150, 2.0, -0.5))]
    chk_b = [(R.CHECK[0], R.CHECK[1], 150, _alt(150, -2.0, 0.5))]
    picks = []
    for chk in (chk_a, chk_b):
        d = _data([(u, s, b + chk) for u, s, b in base])
        ts = R.tune_stats(d).assign(bar="H4")
        ts["eligible"] = R.eligible(ts)
        f = R.choose_finalists(ts)
        picks.append(list(f["unit_id"]))
    assert picks[0] == picks[1]                                   # the check window does not change the choice
    assert picks[0][0] == "S1|AAA|H4" and len(picks[0]) == 2       # one unit per market: AAA's best, then BBB
    assert picks[0][1] == "S3|BBB|H4"


def test_ties_go_to_the_lower_unit_id_and_at_most_max_finalists():
    blocks = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    units = [("S%02d|M%02d|H4" % (k, k), 1, blocks) for k in range(R.MAX_FINALISTS + 5)]
    d = _data(units[::-1])
    ts = R.tune_stats(d).assign(bar="H4")
    ts["eligible"] = R.eligible(ts)
    f = R.choose_finalists(ts)
    assert len(f) == R.MAX_FINALISTS
    assert list(f["unit_id"]) == sorted(u for u, _, _ in units)[:R.MAX_FINALISTS]


def test_check_window_metrics_and_pass_rule():
    tune = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    strong = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.6))]                # mean +0.5 R, steady
    weak = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.0, -0.98))]                 # mean +0.01 R
    d = _data([("S1|AAA|H4", 1, tune + strong), ("S2|BBB|H4", 1, tune + weak)])
    a, b = R.check_one(d, 0), R.check_one(d, 1)
    assert a["check_trades"] == 300 and a["check_mean_r"] == pytest.approx(0.5)
    assert a["acct_n_episodes"] == 300 and a["T1"] and a["T2"] and a["T4"]
    assert R.base_pass(a) is True
    assert R.base_pass(b) is False and not b["T2"]


def test_account_metrics_drawdown_from_closed_trades():
    te = np.array([R.CHECK[0] + k * 10 * DAY for k in range(40)], np.int64)
    net = np.r_[np.full(20, -1.0), np.full(20, 1.0)]                               # 20 losses of 0.5 % then 20 wins
    m = R.account_metrics(te, te + DAY, net)
    assert m["max_drawdown"] == pytest.approx(1 - 0.995 ** 20, rel=1e-6)
    assert m["n_episodes"] == 40


# ------------------------------------------------------------------------------------------------------------------
# stage 2
# ------------------------------------------------------------------------------------------------------------------
def test_finalist_lists_copy_the_units_unchanged(tmp_path):
    import json
    import hashlib
    units = [{"unit_id": "S%d|AAA|H4" % k, "x": k, "nested": {"a": [1, 2]}} for k in range(4)]
    src = {"schema": "s", "list_id": "recent1_alone_groupA_H4_grid_RC01-A-H4", "addendum": "RC01-A-H4", "bar_size": "H4",
           "recent1": {"parts": 8}, "n_units": 4, "units": units}
    lists = tmp_path / "lists"
    lists.mkdir()
    (lists / "units_RC01-A-H4.json").write_text(json.dumps(src), encoding="utf-8")
    fin = pd.DataFrame({"bar": ["H4", "H4"], "unit_id": ["S2|AAA|H4", "S0|AAA|H4"]})
    out = R.finalist_lists(fin, lists, tmp_path / "out")
    assert len(out) == 1 and out[0]["id"] == "RC04-F-H4" and out[0]["n_units"] == 2
    p = tmp_path / "out" / "units_RC04-F-H4.json"
    got = json.loads(p.read_text(encoding="utf-8"))
    assert got["units"] == [units[2], units[0]]                  # unchanged, in finalist order
    assert got["addendum"] == "RC04-F-H4" and got["n_units"] == 2 and "recent1" not in got
    assert got["recent1_stage2"]["source_list"] == "RC01-A-H4"
    assert out[0]["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(SystemExit):
        R.finalist_lists(pd.DataFrame({"bar": ["H4"], "unit_id": ["S9|ZZZ|H4"]}), lists, tmp_path / "out2")


def test_same_trades_and_stress_t8():
    tune = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    chk = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.6))]
    base = _data([("S1|AAA|H4", 1, tune + chk)])
    other = _data([("S1|AAA|H4", 1, tune + [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.7))])])
    assert R.same_trades(base, base, "S1|AAA|H4")
    assert not R.same_trades(base, other, "S1|AAA|H4")
    good = R.stress_t8(_data([("S1|AAA|H4", 1, tune + [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.4, -0.8))])]), "S1|AAA|H4")
    assert good["stress_trades"] == 300 and good["T8"] and good["stress_profit_factor"] == pytest.approx(1.4 / 0.8, rel=0.05)
    bad = R.stress_t8(_data([("S1|AAA|H4", 1, tune + [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.0, -0.95))])]), "S1|AAA|H4")
    assert not bad["T8"]                                           # PF about 1.05 < 1.15
    none = R.stress_t8(_data([("S1|AAA|H4", 1, tune)]), "S1|AAA|H4")
    assert none["stress_trades"] == 0 and not none["T8"]
    assert R.stress_t8(base, "S9|ZZZ|H4")["stress_trades"] == 0


def test_best3_puts_passing_units_first_and_labels_the_rest():
    fr = pd.DataFrame({"unit_id": ["a", "b", "c", "d"], "check_weekly_t": [5.0, 3.5, np.nan, 4.0], "edge_in_check": [False, True, False, False],
                       "failed": ["T8", "", "trades 10 < 120", "T2"]})
    b = R.best3(fr)
    assert list(b["unit_id"]) == ["b", "a", "d"]
    assert list(b["label"]) == ["edge in the check", "did not pass: T8", "did not pass: T2"]


def test_failed_lines_names_each_failed_line():
    r = {"check_trades": 100, "check_mean_r": 0.1, "check_weekly_t": 2.0, "T1": True, "T2": False, "T3": True, "T4": True, "T5": True, "T6": True, "T7": True, "T8": False}
    assert R.failed_lines(r) == "trades 100 < 120; weekly score below 2.94; T2; T8"
    ok = dict(r, check_trades=200, check_weekly_t=3.0, T2=True, T8=True)
    assert R.failed_lines(ok) == ""


def test_stress_command_stops_on_changed_trades_and_writes_best3(tmp_path, monkeypatch):
    import json
    tune = _tune_blocks(70, [0.2, 0.2, 0.2, 0.2])
    chk = [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.6))]
    base = _data([("S1|AAA|H4", 1, tune + chk)])
    stressed = _data([("S1|AAA|H4", 1, tune + [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.5, -0.7))])])
    changed = _data([("S1|AAA|H4", 1, tune + [(R.CHECK[0], R.CHECK[1], 300, _alt(300, 1.6, -0.61))])])
    here, root = tmp_path / "audit", tmp_path / "root"
    (here / "tables" / "recent1_P3-9001").mkdir(parents=True)
    (root / "runs" / "P3-9001").mkdir(parents=True)
    (root / "runs" / "P3-9001" / "run.json").write_text(json.dumps({"arguments": ["select", "--runs", "H4=P3-1000"]}), encoding="utf-8")
    row = dict(rank=1, market="AAA", bar="H4", unit_id="S1|AAA|H4", side="buys", tune_trades=280, tune_mean_r=0.2, tune_weekly_t=4.0)
    row.update(R.check_one(base, 0))
    row["passes_without_T8"] = R.base_pass(row)
    R._write(pd.DataFrame([row]), here / "tables" / "recent1_P3-9001" / "recent1_finalists.csv", "footer")
    monkeypatch.setattr(R, "HERE", here)
    monkeypatch.setattr(R, "ROOT", root)
    store = {("P3-1000", False): base, ("P3-2000", False): base, ("P3-2000", True): stressed, ("P3-3000", False): changed, ("P3-3000", True): stressed}
    monkeypatch.setattr(R, "cached", lambda rid, stress=False: store[(rid, stress)])
    out = tmp_path / "out"
    out.mkdir()
    res = R.stress("P3-9001", {"H4": "P3-2000"}, out, "footer")
    assert res["finalists"] == 1 and res["with_edge"] == 1
    b = R.read_table(out / "recent1_best3.csv")
    assert list(b["label"]) == ["edge in the check"] and b.loc[0, "stress_trades"] == 300
    with pytest.raises(SystemExit, match="differ from stage 1"):
        R.stress("P3-9001", {"H4": "P3-3000"}, out, "footer")


def test_cached_on_disk_equals_extract_and_is_rebuilt_when_the_file_changes(tmp_path, monkeypatch):
    rng = np.random.default_rng(3)
    df = pd.concat([_rows("S%d|M%d|H1" % (k, k % 3), 1 if k % 2 else -1, R._ts("2019-06-01"), R._ts("2025-11-20"), 400, rng.normal(0, 1, 400),
                         fin=np.where(rng.random(400) < 0.1, np.nan, rng.normal(0, 0.05, 400))) for k in range(7)]).sort_values(["unit_id", "t_entry"])
    runs = tmp_path / "runs" / "P3-7000" / "tables"
    runs.mkdir(parents=True)
    _write(df, runs / "trades_all_units.csv.gz")
    monkeypatch.setattr(R, "ROOT", tmp_path)
    monkeypatch.setattr(R, "CACHE", tmp_path / "cache")
    ref = R.extract(runs / "trades_all_units.csv.gz", chunksize=333)
    for _ in range(2):                                                       # built, then read back from the memory maps
        d = R.cached("P3-7000", chunksize=333)
        assert list(d["names"]) == list(ref["names"]) and np.array_equal(d["side"], ref["side"])
        for k in ("u", "te", "tx", "net"):
            assert d[k].dtype == ref[k].dtype and np.array_equal(np.asarray(d[k]), ref[k])
    _write(df[df["unit_id"] != "S0|M0|H1"], runs / "trades_all_units.csv.gz")
    import os
    os.utime(runs / "trades_all_units.csv.gz", (1, 1))
    d = R.cached("P3-7000", chunksize=333)
    assert "S0|M0|H1" not in set(d["names"]) and len(d["u"]) < len(ref["u"])


def test_a_unit_whose_side_changes_across_chunks_is_refused(tmp_path):
    df = pd.concat([_rows("S1|AAA|H4", 1, R._ts("2020-01-01"), R._ts("2020-02-01"), 5, 0.1), _rows("S1|AAA|H4", -1, R._ts("2020-03-01"), R._ts("2020-04-01"), 5, 0.1)])
    with pytest.raises(SystemExit):
        R.extract(_write(df, tmp_path / "t.csv.gz"), chunksize=5)


def test_weekly_score_from_dense_bins_equals_a_sort_based_count():
    rng = np.random.default_rng(5)
    units = [("S%d|M%d|H1" % (k, k), 1, [(R.TUNE[0], R.TUNE[1], int(n), rng.normal(0.05, 1, int(n)))]) for k, n in enumerate(rng.integers(20, 600, 12))]
    d = _data(units)
    ts = R.tune_stats(d)
    m = (d["te"] >= R.TUNE[0]) & (d["te"] < R.TUNE[1])
    for i, uid in enumerate(ts["unit_id"]):
        k = int(np.flatnonzero(d["names"] == uid)[0])
        mm = m & (d["u"] == k)
        wk = M.week_index(d["te"][mm])
        uw, inv = np.unique(wk, return_inverse=True)
        s = np.bincount(inv, weights=d["net"][mm])
        n = len(uw)
        t = s.mean() / np.sqrt(s.var(ddof=1) / n)
        assert ts.loc[i, "weeks"] == n and ts.loc[i, "t"] == pytest.approx(t, rel=1e-9)
