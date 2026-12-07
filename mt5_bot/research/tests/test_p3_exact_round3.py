# -*- coding: utf-8 -*-
"""Round three: state exits (C8), groups / parts / workers / continuation (C1 to C3), rehearsal (C4), history start (C5), code hashes (C6), M15 affordability (C7), progress lines (C9).
Hand-made arrays and fixture indicators only (plus the discovery fixture-unit smoke runs of the earlier rounds for the worker test). No figure is printed."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_round2 import exact_setup, fixture_unit, hand_chart, loader_of, write_list  # noqa: E402


# ---------------------------------------------------------------------------------------------------------------------------------------------------- C8 state exits
def _state_unit(sides="both", state_exit=True, stop=None, fill_at="next_open"):
    comps = [{"name": "d", "indicator": "x", "role": "direction", "keys": ["state"], "params": {}, "tf": None, "warmup": 20}]
    ex = {"sides": sides}
    if state_exit:
        ex["state_exits"] = [{"comp": "d", "key": "state"}]
    if stop:
        ex["stop"] = stop
    return U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "flip", "comp": "d", "key": "state"}, "exit": ex, "fill_at": fill_at})


def _flat_chart(n=60, low_at=None):
    """Constant price 100, range +-0.5 (ATR 1.0 -> stop 1.5), no spread, no commission; one bar may dip to 90."""
    c = np.full(n, 100.0)
    h, l = c + 0.5, c - 0.5
    if low_at is not None:
        l = l.copy()
        l[low_at] = 90.0
    return E.ChartData(symbol="TST", tf="H1", t=np.arange(n, dtype=np.int64) * 3600 + 1_500_000_000, o=c, h=h, l=l, c=c, sp=np.zeros(n), ok=np.ones(n, bool), comm=0.0, key="flat%s" % low_at)


def _state(n, pieces):
    s = np.zeros(n)
    for a, b, v in pieces:
        s[a:b] = v
    return s


def _run_state(unit, chart, state):
    def comp(name, bars, params):
        return {"state": state}
    comp.kinds = {"state": "side"}
    return E.run_unit(unit, chart, compute=comp)


def test_state_exit_closes_a_long_when_the_state_goes_flat_at_the_next_open():
    chart = _flat_chart()
    run = _run_state(_state_unit(), chart, _state(60, [(25, 30, 1.0)]))               # state +1 on bars 25..29, 0 from bar 30
    tr = run.trades
    assert list(tr["sig_i"]) == [25] and list(tr["ie"]) == [26] and list(tr["side"]) == [1]
    assert list(tr["ix"]) == [31] and list(tr["reason"]) == [K.R_OWN]                     # the state is flat at the close of bar 30 -> exit at the open of bar 31
    assert np.allclose(tr["r"], 0.0)                                                      # flat price, no costs
    # without the state exit the same entry never closes (incomplete at the data end, not recorded)
    assert len(_run_state(_state_unit(state_exit=False), chart, _state(60, [(25, 30, 1.0)])).trades["r"]) == 0


def test_state_exit_short_side():
    chart = _flat_chart()
    run = _run_state(_state_unit(), chart, _state(60, [(25, 30, -1.0)]))
    tr = run.trades
    assert list(tr["sig_i"]) == [25] and list(tr["ie"]) == [26] and list(tr["side"]) == [-1] and list(tr["ix"]) == [31] and list(tr["reason"]) == [K.R_OWN]


def test_state_goes_flat_on_the_entry_bars_close():
    chart = _flat_chart()
    run = _run_state(_state_unit(), chart, _state(60, [(25, 26, 1.0)]))               # +1 on bar 25 only: the entry bar is 26 and its close already shows 0
    tr = run.trades
    assert list(tr["ie"]) == [26] and list(tr["ix"]) == [27] and list(tr["reason"]) == [K.R_OWN]


def test_state_flat_and_a_stop_in_the_same_bar_the_stop_wins_and_there_is_one_trade():
    chart = _flat_chart(low_at=28)                                                    # bar 28 dips to 90: through the stop at 98.5 (inside the bar, the bar opens at 100)
    run = _run_state(_state_unit(), chart, _state(60, [(25, 28, 1.0)]))               # state flat from bar 28 on, the same bar
    tr = run.trades
    assert list(tr["ie"]) == [26] and list(tr["ix"]) == [28] and list(tr["reason"]) == [K.R_STOP] and len(tr["r"]) == 1
    assert tr["r"][0] == pytest.approx(-1.0)
    assert run.counts["trades_taken"] == 1


def test_state_jump_to_the_other_side_closes_and_reverses_at_the_same_open():
    chart = _flat_chart()
    st = _state(60, [(25, 30, 1.0), (30, 36, -1.0)])                                   # long, then a jump to short at bar 30, then flat from bar 36
    run = _run_state(_state_unit(), chart, st)
    tr = run.trades
    assert list(tr["side"]) == [1, -1] and list(tr["ie"]) == [26, 31] and list(tr["ix"]) == [31, 37]
    assert tr["reason"][0] in (K.R_XC, K.R_OWN) and tr["reason"][1] == K.R_OWN


def test_long_only_state_unit_with_a_zero_state_and_the_state_exit_in_the_rules_hash():
    chart = _flat_chart()
    u = _state_unit(sides="long")
    run = _run_state(u, chart, _state(60, [(25, 30, 1.0), (33, 38, 1.0)]))              # model-long style 0 / 1 state: two long trades
    assert list(run.trades["side"]) == [1, 1] and list(run.trades["ie"]) == [26, 34] and list(run.trades["ix"]) == [31, 39]
    assert u.rules_hash != _state_unit(sides="long", state_exit=False).rules_hash
    assert U.Unit.from_dict(u.to_dict(with_hash=True)).rules_hash == u.rules_hash
    with pytest.raises(ValueError):
        U.Unit.from_dict(dict(u.to_dict(), exit={"state_exits": [{"comp": "d"}]}))
    with pytest.raises(ValueError):
        U.Unit.from_dict(dict(u.to_dict(), exit={"state_exits": [{"comp": "nope", "key": "state"}]}))        # unknown component


def test_any_node_unions_events():
    from research.p3_exact import signals as S
    ctx = S.ArrayContext({("a", "l"): np.array([1, 0, 0, 0], bool), ("a", "s"): np.array([0, 0, 1, 0], bool), ("a", "l2"): np.array([0, 1, 0, 0], bool), ("a", "s2"): np.array([0, 0, 0, 1], bool)})
    node = {"op": "any", "nodes": [{"op": "marks", "comp": "a", "long_key": "l", "short_key": "s"}, {"op": "marks", "comp": "a", "long_key": "l2", "short_key": "s2"}]}
    lo, sh = S.eval_node(node, ctx)
    assert list(lo) == [True, True, False, False] and list(sh) == [False, False, True, True] and S.node_components(node) == {"a"}


# ---------------------------------------------------------------------------------------------------------------------------------------------------- C7, C6
def test_m15_takes_the_h1_flag(monkeypatch):
    from research.p3_videoset_c import pipeline as VC
    seen = []
    monkeypatch.setattr(VC, "affordable", lambda s, tf: seen.append((s, tf)) or (s != "BAD"))
    assert RL.affordable_flag("OK", "M15") is True and RL.affordable_flag("BAD", "M15") is False and RL.affordable_flag("OK", "D1") is True
    assert seen == [("OK", "H1"), ("BAD", "H1"), ("OK", "D1")]
    units = [fixture_unit("OK", "M15"), fixture_unit("BAD", "M15")]
    with pytest.raises(RL.NotAffordable, match="BAD M15"):
        RL.check_affordable(units)
    monkeypatch.setattr(VC, "affordable", lambda s, tf: (_ for _ in ()).throw(KeyError(s)))
    assert RL.affordable_flag("NOPE", "M15") is None                                      # outside the universe: fails per unit, no refusal of the list


def test_code_hashes_name_every_indicator_module_of_the_list_and_pine_ta():
    comps = [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": None, "warmup": 9}]
    u = U.Unit.from_dict({"instrument": "EURUSD", "tf": "D1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}})
    from research.p3_exact import data as DATA
    ch = DATA.code_hashes(RL.extra_code_files([u, fixture_unit()]))
    for k in ("research/p3_videoset_d/ind_supertrend.py", "research/p3_videoset_d/pine_ta.py", "research/p3_exact/ind_fixture_every.py", "research/p3_exact/run_level.py"):
        assert k in ch and len(ch[k]) == 64


# ---------------------------------------------------------------------------------------------------------------------------------------------------- C1 to C3, C5, C9
def groups_setup(tmp_path):
    units = [fixture_unit("GBPUSD", "H1", every=33, start=33), fixture_unit("EURUSD", "D1", every=30, start=30, warmup=20), fixture_unit("EURUSD", "H1"), fixture_unit("EURUSD", "H1", every=50, start=50),
             fixture_unit("AUDUSD", "H1", every=45, start=45), fixture_unit("NODATA", "H1")]
    charts = {("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1), ("EURUSD", "D1"): hand_chart("EURUSD", "D1", 3000, 2), ("GBPUSD", "H1"): hand_chart("GBPUSD", "H1", 3500, 3),
              ("AUDUSD", "H1"): hand_chart("AUDUSD", "H1", 3600, 4)}
    p, sha = write_list(tmp_path, units)
    return units, charts, p, sha


def run_groups(tmp_path, name, p, sha, charts, **kw):
    return RL.run_level(p, sha, tmp_path / name, unit_loader=loader_of(charts), n_sets=10, run_id="X-0001", afford=lambda s, tf: True, log=kw.pop("log", lambda *_: None), registry_dir=tmp_path / name / "reg", **kw)


def tables_of(out):
    d = Path(out["run_dir"])
    names = ["unit_zone_rows.part001.csv.gz", "unit_summary.part001.csv.gz", "classified_full_stats.csv", "classified_by_year.csv", "luck_by_unit.part001.csv.gz", "unit_errors.csv", "trades_classified_units.csv.gz"]
    t = {n: (d / "tables" / n).read_bytes() for n in names}
    t["registry"] = Path(out["registry_file"]).read_bytes()
    return t


def test_groups_are_sorted_parts_exist_and_the_done_record_checks_out(tmp_path):
    units, charts, p, sha = groups_setup(tmp_path)
    out = run_groups(tmp_path, "a", p, sha, charts)
    d = Path(out["run_dir"])
    done = sorted((d / "parts").glob("*.done.json"))
    assert len(done) == 5 == out["n_groups"]                                              # AUDUSD H1, EURUSD D1, EURUSD H1, GBPUSD H1, NODATA H1
    stems = [x.name.split(".done")[0] for x in done]
    assert stems == sorted(stems) and [s.split("__")[1:] for s in stems] == [["AUDUSD", "H1", "none"], ["EURUSD", "D1", "none"], ["EURUSD", "H1", "none"], ["GBPUSD", "H1", "none"], ["NODATA", "H1", "none"]]
    rec = json.loads(done[2].read_text())
    assert rec["list_sha256"] == sha and rec["group_key"] == ["EURUSD", "H1", ""] and len(rec["unit_ids"]) == 2 and len(rec["code_sha256"]) == 64
    for kind, shaf in rec["files"].items():
        assert hashlib.sha256((d / "parts" / ("%s.%s.csv.gz" % (stems[2], kind))).read_bytes()).hexdigest() == shaf
    assert not list((d / "parts").glob("*.tmp"))
    meta = json.loads((d / "run.json").read_text())
    assert "research/p3_videoset_d/pine_ta.py" in meta["code_file_sha256"] and "research/p3_exact/ind_fixture_every.py" in meta["code_file_sha256"]
    lines = [x for x in (d / "progress.log").read_text().splitlines() if " done: " in x and "group" in x]
    assert len(lines) == 5 and "units done" in lines[-1] and "left" in lines[-1]                       # C9
    assert out["n_units_run"] == 5 and out["n_units_error"] == 1
    sm = RL.read_merged(d / "tables", "unit_summary")
    assert "seconds" not in sm.columns and (d / "tables" / "unit_seconds.part001.csv.gz").exists()


def test_interrupted_run_continues_and_gives_byte_identical_tables(tmp_path):
    units, charts, p, sha = groups_setup(tmp_path)
    full = run_groups(tmp_path, "full", p, sha, charts)

    class Kill(RuntimeError):
        pass

    def kill_after_two(n):
        if n == 2:
            raise Kill()

    with pytest.raises(Kill):
        run_groups(tmp_path, "cut", p, sha, charts, after_group=kill_after_two)
    d = tmp_path / "cut" / "X-0001"
    assert len(list((d / "parts").glob("*.done.json"))) == 2 and json.loads((d / "run.json").read_text())["status"] == "running"
    (d / "parts" / "stray.tmp").write_bytes(b"half")
    # a half-written part must never count: damage one finished group's part file and delete another's done record
    first = sorted((d / "parts").glob("*.done.json"))
    stem0 = first[0].name.split(".done")[0]
    f0 = d / "parts" / ("%s.summary.csv.gz" % stem0)
    f0.write_bytes(f0.read_bytes()[:20])                                                  # truncated: its hash no longer matches the done record
    logs = []
    out = run_groups(tmp_path, "cut", p, sha, charts, log=logs.append)
    assert any("CONTINUED" in x for x in logs) and any("reusing 1 complete" in x for x in logs)      # one group reused, the damaged one and the rest computed
    a, b = tables_of(full), tables_of(out)
    for k in a:
        assert a[k] == b[k], k
    assert json.loads((d / "run.json").read_text())["status"].startswith("ok") and len(json.loads((d / "run.json").read_text())["starts"]) == 2
    # a finished run is not continued
    with pytest.raises(FileExistsError):
        run_groups(tmp_path, "cut", p, sha, charts)


def test_continuation_refuses_another_list_other_settings_or_changed_code(tmp_path, monkeypatch):
    units, charts, p, sha = groups_setup(tmp_path)

    def kill_after_one(n):
        raise RuntimeError("kill")

    with pytest.raises(RuntimeError):
        run_groups(tmp_path, "r", p, sha, charts, after_group=kill_after_one)
    other_p, other_sha = write_list(tmp_path, units[:3], name="other.json")
    with pytest.raises(RL.ResumeRefused, match="unit list differs"):
        run_groups(tmp_path, "r", other_p, other_sha, charts)
    with pytest.raises(RL.ResumeRefused, match="settings differ"):
        RL.run_level(p, sha, tmp_path / "r", unit_loader=loader_of(charts), n_sets=11, run_id="X-0001", afford=lambda s, tf: True, log=lambda *_: None)
    from research.p3_exact import data as DATA
    real = DATA.code_hashes

    def changed(files=None):
        d = real(files)
        d["research/p3_videoset_d/pine_ta.py"] = "0" * 64
        return d

    monkeypatch.setattr(DATA, "code_hashes", changed)
    with pytest.raises(RL.ResumeRefused, match="pine_ta.py"):
        run_groups(tmp_path, "r", p, sha, charts)
    monkeypatch.undo()
    out = run_groups(tmp_path, "r", p, sha, charts)                                       # the unchanged command still continues
    assert out["n_groups"] == 5


def test_exact_continuation_appends_a_start_each_time_and_spends_only_at_the_end(tmp_path):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path, units=[fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "H1", every=33, start=33)])
    mk = gate_dir / "markers"

    def kill(n):
        raise RuntimeError("kill")

    kw = dict(period="exact", addendum_id="ADD-1", unit_loader=loader_of(charts), gate_state_dir=gate_dir, n_sets=10, run_id="X-0001", afford=lambda s, tf: True, log=lambda *_: None)
    with pytest.raises(RuntimeError):
        RL.run_level(p, sha, tmp_path / "runs", after_group=kill, **kw)
    assert not (mk / "exact_spent_ADD-1.json").exists() and len((mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()) == 1
    out = RL.run_level(p, sha, tmp_path / "runs", **kw)
    assert [json.loads(x)["run_id"] for x in (mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()] == ["X-0001", "X-0001"]
    assert (mk / "exact_spent_ADD-1.json").exists() and out["n_groups"] == 2
    with pytest.raises(RL.ExactRefused):                                                   # spent: no continuation, no new run
        RL.run_level(p, sha, tmp_path / "runs", **kw)


def test_history_start_columns_for_period_exact(tmp_path):
    units = [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "H1", every=33, start=33, warmup=50)]
    ex = hand_chart("EURUSD", "H1", 4000, 1)
    gb = hand_chart("GBPUSD", "H1", 4000, 2)
    gb_disc = hand_chart("GBPUSD", "H1", 800, 2, start=int(gb.t[0]) - 86400 * 400)        # the discovery preparation starts earlier than the exact one
    ex_disc = hand_chart("EURUSD", "H1", 800, 1)

    def loader(sym, tf, period):
        return {("EURUSD", "exact"): ex, ("GBPUSD", "exact"): gb, ("GBPUSD", "discovery"): gb_disc, ("EURUSD", "discovery"): ex_disc}[(sym, period)]

    units2, charts, p, sha, gate_dir = exact_setup(tmp_path, units=units)
    out = RL.run_level(p, sha, tmp_path / "runs", period="exact", addendum_id="ADD-1", unit_loader=loader, gate_state_dir=gate_dir, n_sets=5, run_id="X-0001", afford=lambda s, tf: True,
                       log=lambda *_: None)
    s = RL.read_merged(Path(out["run_dir"]) / "tables", "unit_summary").set_index("instrument")
    for c in ("first_bar_prepared", "first_bar_discovery", "history_start_differs", "zone1_bars_after_warmup", "zone1_empty_after_warmup"):
        assert c in s.columns
    assert s.loc["GBPUSD", "first_bar_prepared"] == gb.t[0] and s.loc["GBPUSD", "first_bar_discovery"] == gb_disc.t[0] and bool(s.loc["GBPUSD", "history_start_differs"])
    assert s.loc["EURUSD", "first_bar_discovery"] == ex.t[0] and not bool(s.loc["EURUSD", "history_start_differs"])
    assert out["n_charts_history_start_differs"] == 1
    assert "history start" in (Path(out["run_dir"]) / "summary.txt").read_text()


def test_workers_three_give_byte_identical_tables_to_one_worker(tmp_path):
    """Fixture units on REAL DISCOVERY bars (as the earlier rounds' smoke runs): three charts, worker processes spawned, own numba cache folder each."""
    units = [fixture_unit("EURUSD", "D1"), fixture_unit("EURUSD", "H1"), fixture_unit("EURUSD", "H1", every=60, start=60), fixture_unit("XAUUSD", "H4", every=30, start=30), fixture_unit("NOSUCHSYMBOL", "H1")]
    p, sha = write_list(tmp_path, units)
    outs = {}
    for w in (1, 3):
        outs[w] = RL.run_level(p, sha, tmp_path / ("w%d" % w) / "runs", smoke=True, n_sets=10, workers=w, log=lambda *_: None)
    assert (Path(outs[3]["run_dir"]) / "numba_cache").is_dir() and len(list((Path(outs[3]["run_dir"]) / "numba_cache").iterdir())) >= 2
    a, b = tables_of(outs[1]), tables_of(outs[3])
    assert outs[1]["run_id"] == outs[3]["run_id"] and outs[3]["workers"] == 3
    for k in a:
        assert a[k] == b[k], k


# ---------------------------------------------------------------------------------------------------------------------------------------------------- C4 rehearsal
def test_rehearsal_writes_counts_only_and_finds_technical_errors(tmp_path):
    units, charts, p, sha = groups_setup(tmp_path)
    comps = [{"name": "a", "indicator": "alphatrend", "role": "signal", "keys": ["buy_cross", "sell_cross"], "params": {}, "tf": None, "warmup": 16}]
    bad = U.Unit.from_dict({"instrument": "EURUSD", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "buy_cross", "short_key": "sell_cross"}})
    no_vol = hand_chart("EURUSD", "D1", 500, 7, with_volume=False)
    p2, sha2 = write_list(tmp_path, units[:3] + [bad], name="l2.json")
    res = RL.rehearse(p2, sha2, tmp_path / "reh", loader=loader_of({**charts, ("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1, with_volume=False)}), afford=lambda s, tf: s != "AUDUSD", log=lambda *_: None)
    df = res["frame"].set_index("unit_id")
    assert list(pd.read_csv(res["path"], comment="#").columns) == ["unit_id", "bars", "warmup_end_index", "entry_events_long_after_warmup", "entry_events_short_after_warmup", "level_missing_at_event",
                                                                  "both_marks_candles_after_warmup", "error", "seconds"]
    ok = df[df["error"] == ""]
    assert len(ok) == 3 and (ok["bars"].astype(int) > 0).all() and (ok["entry_events_long_after_warmup"].astype(int) + ok["entry_events_short_after_warmup"].astype(int) > 0).all()
    assert df[df.index.str.contains("EURUSD") & df["error"].str.contains("VolumeMissing")].shape[0] == 1                # the volume problem is found without simulating a trade
    # the counts equal the engine's own events after the warm-up
    u = units[2]
    ev = E.unit_events(u, charts[("EURUSD", "H1")])
    w = ev["warmup"]
    assert df.loc[u.unit_id, "entry_events_long_after_warmup"] == int(ev["lo"][w + 1:].sum()) and df.loc[u.unit_id, "warmup_end_index"] == w
    res2 = RL.rehearse(p2, sha2, tmp_path / "reh2", loader=loader_of(charts), afford=lambda s, tf: s != "EURUSD", log=lambda *_: None)
    assert (res2["frame"]["error"].str.contains("not affordable")).sum() >= 1


def test_rehearsal_cli_is_discovery_only_and_makes_no_run(tmp_path):
    units, charts, p, sha = groups_setup(tmp_path)
    with pytest.raises(SystemExit):
        RL.main(["--units", str(p), "--sha256", sha, "--rehearse", str(tmp_path / "r"), "--period", "exact"])
    with pytest.raises(SystemExit):
        RL.main(["--units", str(p), "--sha256", sha, "--rehearse", str(tmp_path / "r"), "--run-id", "X-1"])
    assert not (tmp_path / "r").exists()
    import inspect
    src = inspect.getsource(RL.rehearse)
    assert "E.simulate" not in src and "run_unit" not in src and "benchmark" not in src and "K.run" not in src
