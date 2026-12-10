# -*- coding: utf-8 -*-
"""Round two of the exact-indicator engine: volume (A3), affordability (A5), per-trade file (A6), registry rows (A7), summary (A8), the period exact (B1 to B6).

Everything here runs on hand-made arrays or on a TEMPORARY hand-made data folder with a temporary gate / marker folder. Nothing reads real bars of zone 2 or 3, nothing writes into the real marker
folder or the real registry, no figure is printed or reported."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
import barsbin  # noqa: E402
import fixture_export as fx  # noqa: E402
from research.common import dataloader as dl  # noqa: E402
from research.p3_exact import data as DATA  # noqa: E402
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from tester import gate as G  # noqa: E402

EXP = fx.EXPORT_NAME
H = 3600


# ---------------------------------------------------------------------------------------------------------------------------------------------------- hand-made charts and lists
def hand_chart(symbol="EURUSD", tf="H1", n=3000, seed=1, with_volume=True, start=None, track="long"):
    """Random-walk bars made by this test (not market data); the times run over the three zones so that trades land in several zones."""
    rng = np.random.default_rng(seed)
    step = U.TF_SECONDS[tf]
    if start is None:
        start = fx.ts(2017, 1, 2)
    # spread the bars over 2017 .. 2025: a coarse calendar of n bars with an irregular gap (hand-made, no weekend logic needed by the engine)
    t = (start + np.arange(n, dtype=np.int64) * (int((fx.ts(2025, 11, 1) - start) // n) // step) * step).astype(np.int64)
    c = 100.0 + np.cumsum(rng.normal(0, 0.5, n))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.2, n)) + 0.01
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.2, n)) - 0.01
    return E.ChartData(symbol=symbol, tf=tf, t=t, o=o, h=h, l=l, c=c, sp=np.full(n, 0.02), ok=np.ones(n, bool), comm=0.01, v=(rng.integers(10, 500, n).astype(float) if with_volume else None),
                       track=track, slip=np.full(n, 0.01), key="%s|%s|hand|%d" % (symbol, tf, seed))


def fixture_unit(instrument="EURUSD", tf="H1", every=40, start=40, warmup=50, htf=None):
    comps = [{"name": "f", "indicator": "fixture_every", "role": "signal", "keys": ["long", "short"], "params": {"every": every, "start": start}, "tf": None, "warmup": warmup}]
    entry = {"op": "marks", "comp": "f", "long_key": "long", "short_key": "short"}
    return U.Unit.from_dict({"instrument": instrument, "tf": tf, "htf": htf, "components": comps, "entry": entry})


def write_list(tmp_path, units, name="list.json", addendum="ADD-1"):
    d = {"schema": U.SCHEMA, "list_id": "L", "level": "L1", "addendum": addendum, "n_units": len(units), "units": [u.to_dict(with_hash=True) for u in units]}
    p = tmp_path / name
    p.write_text(json.dumps(d), encoding="utf-8")
    return p, U.sha256_file(p)


def loader_of(charts):
    def load(symbol, tf, period):
        if (symbol, tf) not in charts:
            raise KeyError("no hand-made chart for %s %s" % (symbol, tf))
        return charts[(symbol, tf)]
    return load


def run_flat(tmp_path, units, charts, name="runs", **kw):
    p, sha = write_list(tmp_path, units, name="list_%s.json" % name)
    return RL.run_level(p, sha, tmp_path / name, unit_loader=loader_of(charts), n_sets=kw.pop("n_sets", 20), log=lambda *_: None, afford=kw.pop("afford", lambda s, tf: True), **kw), p, sha


# ---------------------------------------------------------------------------------------------------------------------------------------------------- A3 volume
def test_a_unit_that_uses_volume_is_refused_on_a_chart_without_volume():
    comps = [{"name": "a", "indicator": "alphatrend", "role": "signal", "keys": ["buy_cross", "sell_cross"], "params": {}, "tf": None, "warmup": 20}]
    u = U.Unit.from_dict({"instrument": "EURUSD", "tf": "H1", "htf": None, "components": comps, "entry": {"op": "marks", "comp": "a", "long_key": "buy_cross", "short_key": "sell_cross"}})
    assert E.indicator_uses_volume("alphatrend", {}) is True
    with pytest.raises(E.VolumeMissing, match="alphatrend"):
        E.run_unit(u, hand_chart(with_volume=False))
    E.run_unit(u, hand_chart(with_volume=True))                                           # with volume it runs


def test_volume_rule_follows_roles_py_and_the_switches_it_names():
    assert E.indicator_uses_volume("alphatrend", {"no_volume": True}) is False           # the script's own switch
    assert E.indicator_uses_volume("supertrend", {}) is False
    assert E.indicator_uses_volume("ml_nn_engine", {}) is True
    assert E.indicator_uses_volume("cm_ultima", {}) is False and E.indicator_uses_volume("cm_ultima", {"ma_type2": 5}) is True       # roles.py: only the volume-weighted average type
    assert E.indicator_uses_volume("fixture_every", {}) is False


def test_a_unit_without_volume_use_runs_on_a_chart_without_volume_and_zeros_are_never_made():
    ch = hand_chart(with_volume=False)
    assert ch.v is None and ch.bars()["v"] is None
    run = E.run_unit(fixture_unit(), ch)
    assert len(run.trades["r"]) > 0


def test_real_prepared_bars_without_tick_volume_are_an_error():
    class P:
        symbol, tf = "EURUSD", "H1"
        t = np.arange(5, dtype=np.int64)
        frame = pd.DataFrame({"time": np.arange(5)})
    with pytest.raises(E.VolumeMissing):
        DATA.chart_from_prepared(P, with_slip=False)
    P.frame = pd.DataFrame({"time": np.arange(5) + 1, "tick_volume": np.ones(5)})        # not aligned bar for bar
    with pytest.raises(E.VolumeMissing):
        DATA.chart_from_prepared(P, with_slip=False)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- A5 affordability
def test_one_unaffordable_instrument_refuses_the_whole_list_and_names_all(tmp_path):
    units = [fixture_unit("AAA", "H1"), fixture_unit("BBB", "D1"), fixture_unit("CCC", "H1", htf=None), fixture_unit("AAA", "D1")]
    flags = {("AAA", "H1"): False, ("BBB", "D1"): False}
    p, sha = write_list(tmp_path, units)
    with pytest.raises(RL.NotAffordable) as ei:
        RL.run_level(p, sha, tmp_path / "runs", smoke=True, afford=lambda s, tf: flags.get((s, tf), True), unit_loader=loader_of({}), log=lambda *_: None)
    msg = str(ei.value)
    assert "AAA H1" in msg and "BBB D1" in msg and "CCC" not in msg and "AAA D1" not in msg
    assert not (tmp_path / "runs").exists()                                               # nothing ran, no run folder
    assert RL.check_affordable(units, lambda s, tf: None if tf == "M15" else True) == []   # no flag (None: symbol outside the universe) does not refuse
    comps = [{"name": "g", "indicator": "fixture_every", "role": "direction", "keys": ["state"], "params": {}, "tf": "H4", "warmup": 5}]
    uh = U.Unit.from_dict({"instrument": "AAA", "tf": "H1", "htf": "H4", "components": comps + [fixture_unit().to_dict()["components"][0]],
                           "entry": {"op": "gate", "events": {"op": "marks", "comp": "f", "long_key": "long", "short_key": "short"}, "state": {"comp": "g", "key": "state"}}})
    with pytest.raises(RL.NotAffordable, match="AAA H4"):                                # the higher timeframe is an instrument and bar size of the list too
        RL.check_affordable([uh], lambda s, tf: tf != "H4")


def test_the_real_flag_function_reads_the_programmes_universe_table():
    assert RL.affordable_flag("EURUSD", "M15") is RL.affordable_flag("EURUSD", "H1") and RL.affordable_flag("EURUSD", "M15") in (True, False)       # C7: M15 takes the H1 flag
    assert RL.affordable_flag("NO_SUCH_SYMBOL", "H1") is None                             # unknown symbols fail on their own, per unit
    assert RL.affordable_flag("EURUSD", "D1") in (True, False)


# ---------------------------------------------------------------------------------------------------------------------------------------------------- A6, A7, A8
@pytest.fixture(scope="module")
def flat_run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("flat")
    units = [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "D1", every=30, start=30, warmup=20), fixture_unit("NODATA", "H1")]
    charts = {("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1), ("GBPUSD", "D1"): hand_chart("GBPUSD", "D1", 3000, 2)}
    out, p, sha = run_flat(tmp, units, charts, smoke=True)
    return out, tmp, units


def test_per_trade_file_is_one_compressed_file_with_its_hash_in_run_json(flat_run):
    out, tmp, units = flat_run
    d = Path(out["run_dir"])
    f = d / "tables" / "trades_all_units.csv.gz"
    meta = json.loads((d / "run.json").read_text())
    assert meta["notes"]["trades_file_sha256"] == hashlib.sha256(f.read_bytes()).hexdigest() == out["trades_file_sha256"]
    assert f.read_bytes()[:2] == b"\x1f\x8b" and str(f) in meta["outputs"]
    df = pd.read_csv(f, comment="#")
    assert list(df.columns) == ["unit_id", "t_signal", "t_entry", "t_exit", "side", "fill", "exit_price", "stop_distance", "r_before_commission", "r_after_commission", "exit_reason", "zone", "next_open_worse_r"]
    s = RL.read_merged(d / "tables", "unit_summary")
    # G2 (round five): the default file holds every trade of every unit; the flat fixture classifies none, yet every unit with data has its trades in the file
    ok = s[s["instrument"] != "NODATA"]
    assert (ok["trades_total"] > 0).all() and not s["classified"].any() and len(df) == int(ok["trades_total"].sum())
    for _, row in s.iterrows():
        g = df[df["unit_id"] == row["unit_id"]]
        assert len(g) == int(row["trades_total"])
        if len(g):                                                      # R6 (round six): the per-trade assertions of the first version, restored
            assert (g["t_signal"] < g["t_entry"]).all() and (g["t_entry"] <= g["t_exit"]).all()          # the entry is at the open of a later bar than the signal
            assert np.allclose(g["r_before_commission"] - g["r_after_commission"], 0.01 / g["stop_distance"], rtol=1e-5)
            assert set(g["zone"]) <= {1, 2, 3} and set(g["side"]) <= {-1, 1}
            assert (g["exit_reason"].map(lambda x: isinstance(x, str))).all()
    assert df["unit_id"].isin(s["unit_id"]).all() and "NODATA" not in " ".join(df["unit_id"].astype(str))
    # deterministic bytes: the same trades give the same file (no time stamp in the gzip header)
    again = RL.write_trade_file([df.assign(unit_id=df["unit_id"])], tmp / "again.csv.gz", "x")
    again2 = RL.write_trade_file([df.assign(unit_id=df["unit_id"])], tmp / "again2.csv.gz", "x")
    assert again == again2


def test_registry_rows_one_per_unit_in_the_earlier_tracks_columns(flat_run):
    from research.p3_videoset_c import runcommon as RC
    out, tmp, units = flat_run
    reg = pd.read_csv(Path(out["registry_file"]), dtype=str, keep_default_na=False)
    assert Path(out["registry_file"]).parent == tmp and Path(out["registry_file"]).name == "registry_p3_exact_%s.csv.gz" % out["run_id"]
    assert list(reg.columns) == list(RC.REG_COLS) and set(RL.COMPACT_REG_COLS) <= set(RC.REG_COLS) and len(reg) == len(units) == 3 and reg["variant_id"].is_unique        # every unit counts in N, also the one that failed
    s = RL.read_merged(Path(out["run_dir"]) / "tables", "unit_summary")
    for u in units:
        row = reg[reg["variant_id"] == u.unit_id].iloc[0]
        assert row["run_id"] == out["run_id"] and row["rules_hash"] == u.rules_hash and row["family"] == "p3_exact" and row["cost_model"] == dl.COST_MODEL
        assert row["period"] == "zones123:discovery" and row["instrument_group"] == u.instrument and row["timeframe"] == u.tf and row["phase"] == "3"
        if u.instrument == "NODATA":
            assert row["n_trades"] == "" and row["passes_gates"] == ""
        else:
            sr = s[s["unit_id"] == u.unit_id].iloc[0]
            assert int(row["n_trades"]) == sr["trades_total"] and row["passes_gates"] == str(bool(sr["classified"]))
    assert_real_registry_files_belong_to_real_runs()


def test_summary_states_classified_expected_by_luck_and_shortfall(flat_run):
    out, tmp, units = flat_run
    d = Path(out["run_dir"])
    meta = json.loads((d / "run.json").read_text())["notes"]
    lk = RL.read_merged(d / "tables", "luck_by_unit")
    assert meta["n_classified"] == out["n_classified"] and meta["expected_by_luck"] == pytest.approx(lk["p_zone_product"].sum()) and meta["expected_by_luck_joint_share"] == pytest.approx(lk["p_luck"].sum())
    assert meta["classified_minus_expected"] == pytest.approx(meta["n_classified"] - meta["expected_by_luck"])
    assert meta["luck_shortfall_share_mean"] == pytest.approx(lk["shortfall_share"].mean()) and meta["luck_shortfall_share_max"] == pytest.approx(lk["shortfall_share"].max())
    text = (d / "summary.txt").read_text()
    assert len(text.splitlines()) < 25                                                    # one screen
    for key in ("units classified", "expected by luck", "shortfall share", "units listed", "sha256", meta["trades_file_sha256"], out["run_id"]):
        assert key in text, key


def test_default_number_of_luck_sets_is_1000_in_the_runner_and_its_cli():
    import inspect
    assert inspect.signature(RL.run_level).parameters["n_sets"].default == 1000
    assert RL.LK.N_SETS == 1000


# ---------------------------------------------------------------------------------------------------------------------------------------------------- B2 to B6: the exact flow on hand-made charts and a temporary gate folder
def exact_setup(tmp_path, units=None, charts=None, addendum="ADD-1"):
    units = units or [fixture_unit("EURUSD", "H1"), fixture_unit("GBPUSD", "H1", every=33, start=33)]
    charts = charts or {("EURUSD", "H1"): hand_chart("EURUSD", "H1", 4000, 1), ("GBPUSD", "H1"): hand_chart("GBPUSD", "H1", 4000, 2)}
    p, sha = write_list(tmp_path, units, addendum=addendum)
    ap = tmp_path / "addendum.md"
    ap.write_text("Addendum %s\nlist sha256 %s\nunits %d\n" % (addendum, sha, len(units)), encoding="utf-8")
    gate_dir = tmp_path / "gate"
    G.open_exact(gate_dir, addendum, ap, p)
    return units, charts, p, sha, gate_dir


def exact_run(tmp_path, p, sha, charts, gate_dir, name="runs", addendum="ADD-1", **kw):
    return RL.run_level(p, sha, tmp_path / name, period="exact", addendum_id=addendum, unit_loader=loader_of(charts), gate_state_dir=gate_dir, n_sets=10, run_id=kw.pop("run_id", "X-0001"),
                        afford=lambda s, tf: True, log=lambda *_: None, **kw)


def test_exact_run_records_start_runs_all_units_and_only_then_spends_the_marker(tmp_path):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path)
    mk = gate_dir / "markers"
    assert (mk / "exact_open_ADD-1.json").exists() and not (mk / "exact_spent_ADD-1.json").exists()
    seen = {}
    real_loader = loader_of(charts)

    def spying(sym, tf, period):
        seen["starts"] = (mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()               # the start is on disk before the first unit loads
        seen["spent_while_running"] = (mk / "exact_spent_ADD-1.json").exists()
        seen.setdefault("period", period)
        return real_loader(sym, tf, period)

    out = RL.run_level(p, sha, tmp_path / "runs", period="exact", addendum_id="ADD-1", unit_loader=spying, gate_state_dir=gate_dir, n_sets=10, run_id="X-0001", afford=lambda s, tf: True,
                       log=lambda *_: None)
    assert seen["period"] == "exact" and len(seen["starts"]) == 1 and not seen["spent_while_running"]
    start = json.loads(seen["starts"][0])
    assert start["list_sha256"] == sha and start["run_id"] == "X-0001" and start["time"]
    spent = json.loads((mk / "exact_spent_ADD-1.json").read_text())
    assert spent["run_id"] == "X-0001" and spent["list_sha256"] == sha
    assert (tmp_path / "runs" / "X-0001" / "tables" / "unit_summary.csv").exists() and out["n_units_run"] == 2
    meta = json.loads((tmp_path / "runs" / "X-0001" / "run.json").read_text())
    assert meta["period"] == "exact" and meta["exact"]["addendum_id"] == "ADD-1" and meta["exact"]["marker_list_sha256"] == sha
    # one list, one run
    with pytest.raises(RL.ExactRefused, match="spent"):
        exact_run(tmp_path, p, sha, charts, gate_dir, name="runs2", run_id="X-0002")
    assert len((mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()) == 1                  # a refused run records no start


def test_a_crash_leaves_the_marker_open_and_the_start_recorded(tmp_path, monkeypatch):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path)
    mk = gate_dir / "markers"

    def boom(*a, **k):
        raise RuntimeError("disk full (test)")

    monkeypatch.setattr(RL, "write_registry", boom)                                       # fails after the units ran, while the tables are being written
    with pytest.raises(RuntimeError, match="disk full"):
        exact_run(tmp_path, p, sha, charts, gate_dir)
    assert (mk / "exact_open_ADD-1.json").exists() and not (mk / "exact_spent_ADD-1.json").exists()
    assert len((mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()) == 1
    monkeypatch.undo()
    out = exact_run(tmp_path, p, sha, charts, gate_dir, name="runs_again", run_id="X-0002")       # the open marker allows the run to be repeated; the second start is appended
    assert [json.loads(x)["run_id"] for x in (mk / "exact_starts_ADD-1.jsonl").read_text().splitlines()] == ["X-0001", "X-0002"]
    assert (mk / "exact_spent_ADD-1.json").exists() and out["run_id"] == "X-0002"


def test_exact_refusals(tmp_path):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path)
    mk = gate_dir / "markers"
    with pytest.raises(RL.ExactRefused, match="addendum-id"):
        RL.run_level(p, sha, tmp_path / "r", period="exact", unit_loader=loader_of(charts), gate_state_dir=gate_dir, log=lambda *_: None)
    with pytest.raises(RL.ExactRefused, match="no exact marker"):
        exact_run(tmp_path, p, sha, charts, gate_dir, addendum="OTHER-ID")
    other_p, other_sha = write_list(tmp_path, [fixture_unit("EURUSD", "H1", every=41, start=41)], name="other.json")      # a different list than the marker's
    with pytest.raises(RL.ExactRefused, match="not the one of the exact marker"):
        exact_run(tmp_path, other_p, other_sha, charts, gate_dir)
    with pytest.raises(U.UnitListError):
        exact_run(tmp_path, p, "0" * 64, charts, gate_dir)
    with pytest.raises(RL.ExactRefused, match="belongs to period"):
        RL.run_level(p, sha, tmp_path / "r", period="discovery", addendum_id="ADD-1", unit_loader=loader_of(charts), gate_state_dir=gate_dir, log=lambda *_: None)
    assert not (mk / "exact_starts_ADD-1.jsonl").exists() and not (mk / "exact_spent_ADD-1.json").exists()      # none of these started a run
    assert not (tmp_path / "r").exists() and not (tmp_path / "runs").exists()


def test_exact_affordability_refusal_leaves_the_marker_open_and_no_start(tmp_path):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path)
    with pytest.raises(RL.NotAffordable):
        RL.run_level(p, sha, tmp_path / "runs", period="exact", addendum_id="ADD-1", unit_loader=loader_of(charts), gate_state_dir=gate_dir, afford=lambda s, tf: s != "GBPUSD",
                     log=lambda *_: None)
    mk = gate_dir / "markers"
    assert (mk / "exact_open_ADD-1.json").exists() and not (mk / "exact_starts_ADD-1.jsonl").exists() and not (mk / "exact_spent_ADD-1.json").exists()


def test_smoke_cannot_be_combined_with_exact_on_the_real_data_folder(tmp_path):
    units, charts, p, sha, gate_dir = exact_setup(tmp_path)
    with pytest.raises(RL.ExactRefused, match="smoke"):
        RL.run_level(p, sha, tmp_path / "runs", period="exact", addendum_id="ADD-1", smoke=True, gate_state_dir=gate_dir, log=lambda *_: None)          # default loader = the real data folder
    with pytest.raises(SystemExit):
        RL.main(["--units", str(p), "--sha256", sha, "--period", "exact", "--addendum-id", "ADD-1", "--smoke", str(tmp_path / "s")])
    assert not (tmp_path / "s").exists() and not (tmp_path / "runs").exists()


def test_the_command_line_has_no_option_for_a_marker_folder(tmp_path):
    import argparse
    import re
    import inspect
    src = inspect.getsource(RL.main)
    parser_opts = re.findall(r'add_argument\("(--[a-z0-9-]+)"', src)
    assert sorted(parser_opts) == sorted(["--units", "--sha256", "--period", "--addendum-id", "--run-id", "--run-prefix", "--n-sets", "--luck-share", "--big-root", "--classified-trades-only", "--table-parts", "--compact-registry", "--merged-max-mb", "--include-financing", "--smoke", "--workers", "--rehearse", "--from", "--stress-trades"])
    assert not [o for o in parser_opts if "marker" in o or "gate" in o or "state" in o]
    with pytest.raises(SystemExit):
        RL.main(["--units", "x", "--sha256", "y", "--marker-dir", str(tmp_path)])
    # main on period exact with the REAL marker folder: no marker there, so it refuses before any data is touched
    p, sha = write_list(tmp_path, [fixture_unit()])
    with pytest.raises(RL.ExactRefused, match="no exact marker"):
        RL.main(["--units", str(p), "--sha256", sha, "--period", "exact", "--addendum-id", "TEST-NO-SUCH-ADDENDUM"])


def assert_real_registry_files_belong_to_real_runs():
    """No test writes into the real reports folder: every exact-track registry file there is named after a run whose finished record lies in the real runs folder and names that file (a test's run
    folder lies under its temporary root, so a file a test wrote here would have no such record)."""
    import json
    for f in (MT5 / "reports").glob("registry_p3_exact_*"):
        rid = f.name[len("registry_p3_exact_"):-len(".csv.gz")]
        rec = MT5 / "runs" / rid / "run.json"
        assert rec.exists(), "registry file %s has no run record in the real runs folder" % f.name
        d = json.loads(rec.read_text(encoding="utf-8"))
        assert d.get("period") in ("exact", "discovery") and d.get("smoke") is False and any(str(o).endswith(f.name) for o in d.get("outputs", [])), f.name     # real runs only (discovery runs of D-177 write their registry rows too)


def test_the_real_marker_folder_holds_only_markers_of_frozen_addenda():
    """Before the first real run the real marker folder was empty. Since then: every exact marker there belongs to an addendum whose frozen text lies in library/exact/ with the SHA-256 the marker names
    (a marker written by a test would have no frozen text)."""
    import hashlib
    import json
    real = dl.DEFAULT_MARKER_DIR
    assert real == MT5 / "reports" / "gate" / "markers"
    # lead, after the cocoa run of addendum 21: a marker of another section has its frozen text among the programme addenda (library/00_phase3_programme_addendum*.md), found by the SHA-256
    # its open marker names; a marker of the exact-indicator track has it in library/exact/<id>.md as before
    addenda = {hashlib.sha256(a.read_bytes()).hexdigest(): a for a in (MT5 / "library").glob("00_phase3_programme_addendum*.md")}
    # lead, DEV-1 (2026-12-10): a frozen text in library/exact/ whose file name is not the addendum id (DEV1.md for DEV1-USDJPY-H1) is found the same way, by the SHA-256 its open marker names
    addenda.update({hashlib.sha256(a.read_bytes()).hexdigest(): a for a in (MT5 / "library" / "exact").glob("*.md")})
    for f in list(real.glob("exact_open_*")) + list(real.glob("exact_spent_*")) + list(real.glob("exact_starts_*")):
        aid = f.name.split("_", 2)[2].rsplit(".", 1)[0]
        text = MT5 / "library" / "exact" / (aid + ".md")
        if not text.exists():
            om = real / ("exact_open_%s.json" % aid)
            assert om.exists(), "marker %s has no frozen text and no open marker" % f.name
            text = addenda.get(json.loads(om.read_text(encoding="utf-8"))["addendum_sha256"])
            assert text is not None, "marker %s has no frozen text" % f.name
        if f.name.startswith("exact_open_"):
            assert json.loads(f.read_text(encoding="utf-8"))["addendum_sha256"] == hashlib.sha256(text.read_bytes()).hexdigest(), f.name


def test_run_level_default_gate_folder_is_the_real_one_and_tests_never_use_it():
    import inspect
    assert inspect.signature(RL.run_level).parameters["gate_state_dir"].default is None
    assert G.State(None).markers == dl.DEFAULT_MARKER_DIR


# ---------------------------------------------------------------------------------------------------------------------------------------------------- B3: the preparation for period exact
@pytest.fixture()
def temp_chain(repo, tmp_path, monkeypatch):
    """The earlier tracks' preparation chain pointed at a TEMPORARY hand-made data folder (the fixture repository copy, plus longer EURUSD bars through mid 2025), temporary universe / track / cost tables."""
    from research.p3_atlas import common as C
    from research.p3_search import harness as Hh
    from research.p3_videoset import data as DT
    spec = dict(fx.SYMS[0], start=(2016, 1, 4))
    for tf, sub, start in (("H1", "bulk", (2016, 1, 4)), ("D1", "bulk", (2016, 1, 4)), ("M15", "local", (2017, 9, 4))):
        sp = dict(spec, start=start)
        for ext in (".bars.gz", ".bars"):                                                 # replace whatever copy of the fixture's EURUSD file there is
            for sd in ("bulk", "local"):
                q = repo / EXP / sd / "bars" / tf / ("EURUSD" + ext)
                if q.exists():
                    q.unlink()
        arr = fx.make_bars(tf, sp, 5, end=fx.ts(2025, 6, 2) if tf != "M15" else fx.ts(2023, 3, 2))
        fx.wbars(repo / EXP / sub / "bars" / tf / "EURUSD.bars.gz", arr, spec["point"], spec["digits"])
    uni = tmp_path / "universe_groups.csv"
    uni.write_text("symbol,file_name,first_H1,track,asset_class,sub_class,affordable_H1,affordable_H4,affordable_D1,group\nEURUSD,EURUSD,2016-01-04,long,Forex,Minors,1,1,1,fx_major_minor\n")
    trk = tmp_path / "universe_tracks.csv"
    trk.write_text("symbol,file_name,asset_class,first_H1,track,note\nEURUSD,EURUSD,Forex,2016-01-04,long,\n")
    com = tmp_path / "commission_published.csv"
    com.write_text("symbol,round_trip_commission_points\nEURUSD,7\n")
    monkeypatch.setattr(C, "REPO", str(repo))
    monkeypatch.setattr(C, "EXPORT", EXP)
    monkeypatch.setattr(C, "SPREAD_TSV", repo / EXP / "small" / "spread_by_hour_ticks.tsv")
    monkeypatch.setattr(C, "UNIVERSE_CSV", uni)
    monkeypatch.setattr(C, "COMMISSION_CSV", com)
    monkeypatch.setattr(C, "_COST", {})
    monkeypatch.setattr(DT, "_UNIV", {})
    monkeypatch.setattr(dl, "DEFAULT_TRACKS_CSV", trk)
    monkeypatch.setattr(Hh, "_STEP_CACHE", {})
    monkeypatch.setattr(Hh, "_IDX_CACHE", {})
    md = tmp_path / "markers"
    md.mkdir()
    return md


@pytest.mark.parametrize("tf", ["H1", "H4", "D1", "M15"])
def test_exact_preparation_gives_the_discovery_arrays_for_the_discovery_bars(temp_chain, tf):
    md = temp_chain
    old = DATA.prepare("EURUSD", tf)
    with pytest.raises(PermissionError):                                                  # locked without the marker
        DATA.prepare("EURUSD", tf, "exact", "ADD-1", md)
    (md / "exact_open_ADD-1.json").write_text("{}")
    new = DATA.prepare("EURUSD", tf, "exact", "ADD-1", md)
    n = len(old.t)
    assert n > 100 and len(new.t) > n and int(new.t.max()) >= dl.VALIDATION_FROM and int(new.t.max()) < dl.SEALED_FROM and int(old.t.max()) < dl.DISCOVERY_END
    for k in ("t", "o", "h", "l", "c", "sp", "ok", "v", "slip"):
        a, b = getattr(old, k), getattr(new, k)[:n]
        assert a.dtype == b.dtype and np.array_equal(a, b, equal_nan=True), k              # identical arrays, bit for bit
    assert new.comm == old.comm and new.track == old.track == "long" and new.key.endswith("|exact|ADD-1")
    assert set(new.v[:n]) == set(old.v) and np.isfinite(new.v).all()                      # the export's tick volume, bar for bar
    # the entry-hour test and the spread of the bars after the discovery period come from the same hourly table (no new rule): same value for the same hour of the week
    wd = (new.t // 86400 + 3) % 7 * 24 + (new.t // 3600) % 24 if tf == "H1" else None
    if wd is not None:
        for how in np.unique(wd)[:20]:
            vals = np.unique(new.sp[wd == how])
            assert len(vals) == 1
    (md / "exact_spent_ADD-1.json").write_text("{}")
    with pytest.raises(PermissionError):
        DATA.prepare("EURUSD", tf, "exact", "ADD-1", md)                                  # spent: closed again


def test_the_earlier_preparation_functions_are_byte_identical_by_default(temp_chain):
    """The optional period / lock arguments added to the chain are inert for discovery: the discovery frame is the same with and without the new code path being involved."""
    from research.p3_search import harness as Hh
    from research.p3_videoset import data as DT
    assert Hh._period_kw("discovery", {"candidate_id": "x"}) == {}
    a = DT.prep("EURUSD", "H1")
    b = DT.prep("EURUSD", "H1", "discovery", {"candidate_id": "ignored"})
    assert np.array_equal(a.t, b.t) and np.array_equal(a.sp, b.sp) and a.frame.equals(b.frame)
    assert DATA.prepare("EURUSD", "H1").key == "EURUSD|H1|discovery"
    with pytest.raises(DATA.PeriodNotAvailable):
        DATA.prepare("EURUSD", "H1", "development")
    with pytest.raises(DATA.PeriodNotAvailable):
        DATA.prepare("EURUSD", "H1", "exact")                                             # no addendum id
