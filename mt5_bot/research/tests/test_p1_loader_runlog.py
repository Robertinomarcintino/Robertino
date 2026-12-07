import gzip
import hashlib
import json
import re

import numpy as np
import pandas as pd
import pytest

import barsbin
import fixture_export as fx
from research.common import dataloader as dl
from research.common import runlog

EXP = fx.EXPORT_NAME


def test_constants():
    assert dl.SEALED_FROM == 1764547200 == fx.ts(2025, 12, 1)
    assert dl.VALIDATION_FROM == 1669852800 == fx.ts(2022, 12, 1)
    assert dl.DISCOVERY_END == 1546300800 == fx.ts(2019, 1, 1)


def _early_h1(repo, end=(2019, 3, 1)):
    """EURUSD H1 reaching back to 2017 so that discovery has bars (the shared fixture starts 2019)."""
    spec = dict(fx.SYMS[0], start=(2017, 1, 2))
    arr = fx.make_bars("H1", spec, 3, end=fx.ts(*end))
    p = repo / EXP / "bulk" / "bars" / "H1" / "EURUSD.bars.gz"
    barsbin.write_bars_bin(str(p), arr, spec["point"], spec["digits"])


def test_discovery_is_the_default_and_clamped(repo):
    _early_h1(repo)
    df = dl.load_bars(repo, EXP, "H1", "EURUSD")
    assert df.attrs["period"] == "discovery"
    assert len(df) > 1000 and df["time"].min() < fx.ts(2017, 2, 1)
    assert df["time"].max() < dl.DISCOVERY_END


def test_confirmation_locked_opened_closed(repo, tmp_path):
    md = tmp_path / "markers"
    md.mkdir()
    _early_h1(repo)
    kw = dict(period="confirmation", marker_dir=md)
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="C1", **kw)
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", **kw)
    (md / "validation_open_C1.json").write_text("{}")          # a validation marker does not open it
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="C1", **kw)
    (md / "confirmation_open_C1.json").write_text("{}")
    df = dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="C1", **kw)
    assert df["time"].min() >= dl.DISCOVERY_END and df["time"].max() < dl.VALIDATION_FROM
    assert len(df) > 100
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="C2", **kw)
    (md / "confirmation_spent_C1.json").write_text("{}")
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="C1", **kw)
    # a confirmation marker does not open validation
    (md / "confirmation_open_C3.json").write_text("{}")
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", candidate_id="C3", marker_dir=md)


def test_development_is_union_for_structural_code(repo):
    _early_h1(repo)
    df = dl.load_bars(repo, EXP, "H1", "EURUSD", period="development")
    assert df["time"].min() < dl.DISCOVERY_END <= df["time"].max() < dl.VALIDATION_FROM
    assert list(df.columns[:2]) == ["time", "dt"]
    for c in ("open", "high", "low", "close", "tick_volume", "spread", "real_volume"):
        assert c in df.columns
    assert df["time"].dtype == np.int64
    # dt is the raw epoch read as a naive datetime, no timezone conversion
    assert df["dt"].dt.tz is None
    assert (df["dt"].values.astype("datetime64[s]").astype(np.int64) == df["time"].values).all()
    assert df.attrs["point"] == 1e-5


def test_validation_locked_without_marker(repo, tmp_path):
    md = tmp_path / "markers"
    md.mkdir()
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", candidate_id="C1", marker_dir=md)
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", marker_dir=md)
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", candidate_id="../x", marker_dir=md)


def test_validation_with_marker(repo, tmp_path):
    md = tmp_path / "markers"
    md.mkdir()
    (md / "validation_open_C1.json").write_text("{}")
    df = dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", candidate_id="C1", marker_dir=md)
    assert df["time"].min() >= dl.VALIDATION_FROM and df["time"].max() < dl.SEALED_FROM
    assert len(df) > 1000
    with pytest.raises(PermissionError):      # a marker for C1 does not open C2
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="validation", candidate_id="C2", marker_dir=md)


def test_default_marker_dir_is_the_gate_folder():
    assert str(dl.DEFAULT_MARKER_DIR).endswith("mt5_bot/reports/gate/markers")


def test_structure_returns_only_time(repo):
    df = dl.load_bars(repo, EXP, "D1", "EURUSD", period="structure")
    assert list(df.columns) == ["time"]
    assert df["time"].max() >= dl.VALIDATION_FROM
    with pytest.raises(ValueError):
        dl.load_bars(repo, EXP, "D1", "EURUSD", period="everything")


def test_sealed_bar_in_file_raises(repo):
    spec = fx.SYMS[0]
    arr = fx.make_bars("D1", spec, 5)             # runs to 2026-01-20: includes sealed bars
    assert arr["time"].max() >= dl.SEALED_FROM
    p = repo / EXP / "bulk" / "bars" / "D1" / "EURUSD.bars.gz"
    barsbin.write_bars_bin(str(p), arr, spec["point"], spec["digits"])
    for period in ("development", "structure"):
        with pytest.raises(ValueError, match="sealed"):
            dl.load_bars(repo, EXP, "D1", "EURUSD", period=period)


def test_missing_file(repo):
    with pytest.raises(FileNotFoundError):
        dl.load_bars(repo, EXP, "H1", "GBPUSD")       # a long-track unit without a bars file
    with pytest.raises(ValueError, match="NOPE"):      # not in universe_tracks.csv = track none
        dl.load_bars(repo, EXP, "H1", "NOPE")


# ------------------------------------------------------------------ PLAN v1.2 tracks
def _tracks(tmp_path):
    p = tmp_path / "tracks.csv"
    p.write_text("symbol,file_name,asset_class,first_H1,track\n"
                 "EURUSD,EURUSD,Forex,1971-01-04,recent\n"
                 "US500,US500,Indices,1999-04-30,long\n"
                 "AAPL.US,AAPL_US,Shares,2020-02-01,none\n")
    return p


def test_track_constants_and_lookup(tmp_path):
    assert dl.RECENT_DISCOVERY_END == 1640995200 == fx.ts(2022, 1, 1)
    p = _tracks(tmp_path)
    assert dl.track_of("EURUSD", p) == "recent" and dl.track_of("US500", p) == "long"
    assert dl.track_of("AAPL_US", p) == "none" and dl.track_of("AAPL.US", p) == "none"   # file_name or symbol
    assert dl.track_of("UNKNOWN", p) == "none"
    assert dl.track_of("EURUSD") == "long"          # real table
    assert dl.period_bounds("long", "discovery") == (None, 1546300800)
    assert dl.period_bounds("long", "confirmation") == (1546300800, 1669852800)
    assert dl.period_bounds("recent", "discovery") == (None, 1640995200)
    assert dl.period_bounds("recent", "confirmation") == (1640995200, 1669852800)
    with pytest.raises(ValueError, match="AAPL"):
        dl.period_bounds("none", "discovery", name="AAPL")
    with pytest.raises(ValueError):
        dl.period_bounds("long", "validation")


def test_track_table_is_read_once(tmp_path):
    p = _tracks(tmp_path)
    assert dl.track_of("EURUSD", p) == "recent"
    p.write_text(p.read_text().replace("EURUSD,EURUSD,Forex,1971-01-04,recent", "EURUSD,EURUSD,Forex,1971-01-04,long"))
    assert dl.track_of("EURUSD", p) == "recent"      # cached per path


def test_load_bars_bounds_per_track(repo, tmp_path):
    _early_h1(repo, end=(2022, 6, 1))                 # EURUSD H1 2017-01 .. 2022-06
    p = _tracks(tmp_path)                             # EURUSD = recent here
    md = tmp_path / "markers"
    md.mkdir()
    (md / "confirmation_open_C1.json").write_text("{}")
    d = dl.load_bars(repo, EXP, "H1", "EURUSD", tracks_csv=p)
    assert d["time"].max() < dl.RECENT_DISCOVERY_END and d["time"].max() > dl.DISCOVERY_END   # past 2019
    c = dl.load_bars(repo, EXP, "H1", "EURUSD", period="confirmation", candidate_id="C1",
                     marker_dir=md, tracks_csv=p)
    assert c["time"].min() >= dl.RECENT_DISCOVERY_END and c["time"].max() < dl.VALIDATION_FROM
    # same file as long track
    p2 = tmp_path / "t2.csv"
    p2.write_text(_tracks(tmp_path).read_text().replace("1971-01-04,recent", "1971-01-04,long"))
    d2 = dl.load_bars(repo, EXP, "H1", "EURUSD", tracks_csv=p2)
    assert d2["time"].max() < dl.DISCOVERY_END
    # none and unknown unit: clear error naming the unit, for both periods
    for unit in ("AAPL_US", "NOT_IN_TABLE"):
        for per in ("discovery", "confirmation"):
            with pytest.raises(ValueError, match=unit):
                dl.load_bars(repo, EXP, "H1", unit, period=per, candidate_id="C1", marker_dir=md, tracks_csv=p)
    # confirmation still needs the unspent marker for a recent unit
    (md / "confirmation_spent_C1.json").write_text("{}")
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="confirmation", candidate_id="C1", marker_dir=md, tracks_csv=p)
    # development / structure do not depend on the track
    assert dl.load_bars(repo, EXP, "H1", "EURUSD", period="development", tracks_csv=p)["time"].max() < dl.VALIDATION_FROM
    assert len(dl.load_bars(repo, EXP, "D1", "EURUSD", period="structure", tracks_csv=p)) > 0


def test_read_tsv_last_row_per_key(tmp_path):
    p = tmp_path / "x.tsv"
    p.write_text("symbol\tweekday\thour\tv\nA\t0\t1\told\nB\t0\t1\tb\nA\t0\t1\tnew\nA\t0\t2\tother\n"
                 "A\t0\n"                      # truncated row from an interrupted append: dropped
                 "symbol\tweekday\thour\tv\n")  # repeated header: skipped
    d = dl.read_tsv(p, ["symbol", "weekday", "hour"])
    assert len(d) == 3
    assert d[(d.symbol == "A") & (d.hour == "1")]["v"].item() == "new"
    assert d.attrs["n_dup_removed"] == 1 and d.attrs["n_bad"] == [6] and d.attrs["header_repeats"] == 1
    assert len(dl.read_tsv(p)) == 4


def test_fixture_duplicates_resolved(repo):
    inv = dl.list_units(repo, EXP)
    r = inv[(inv.symbol == "EURUSD") & (inv.tf == "H1")]
    assert len(r) == 1 and r["status"].item() == "done"          # stale failed row lost
    t = dl.read_small(repo, EXP, "spread_by_hour_ticks.tsv")
    r = t[(t.symbol == "EURUSD") & (t.weekday == "0") & (t.hour == "0")]
    assert len(r) == 1 and r["median"].item() == "12"             # stale 99 lost
    d = dl.read_small(repo, EXP, "ticks_by_day.tsv")
    assert d[(d.symbol == "EURUSD") & (d.day == "2026-11-26")]["n_ticks"].item() == "40000"


def test_data_hash(repo):
    h = hashlib.sha256((repo / EXP / "manifest_sha256.tsv").read_bytes()).hexdigest()
    assert dl.data_hash(repo, EXP) == h
    (repo / EXP / "manifest_sha256.tsv").unlink()
    assert dl.data_hash(repo, EXP) is None


def test_run_ids_increment_and_record(tmp_path):
    root = tmp_path / "r"
    a = runlog.new_run("P1", script="s.py", args=["--x"], data_hash="ab" * 32, export_name="e", runs_root=root)
    b = runlog.new_run("P1", runs_root=root)
    c = runlog.new_run("P2", runs_root=root)
    assert (a.run_id, b.run_id, c.run_id) == ("P1-0001", "P1-0002", "P2-0001")
    (root / "P1-0007").mkdir()
    assert runlog.new_run("P1", runs_root=root).run_id == "P1-0008"
    j = json.loads((a.dir / "run.json").read_text())
    for k in ("run_id", "started_utc", "script", "arguments", "data_hash", "export_name", "cost_model",
              "git_commit"):
        assert k in j
    assert j["cost_model"] == "cm-mt5-0.1" and j["status"] == "running" and j["data_hash"] == "ab" * 32
    runlog.finish_run(a, ["out.csv"], status="ok")
    j = json.loads((a.dir / "run.json").read_text())
    assert j["status"] == "ok" and j["outputs"] == ["out.csv"] and "finished_utc" in j


def test_runs_root_default_is_injectable(tmp_path):
    r = runlog.new_run("P1")      # autouse fixture sets MT5BOT_RUNS_ROOT to a tmp dir
    assert str(r.dir).startswith(str(tmp_path))
    assert "mt5_bot/runs" not in str(r.dir)


def test_figure_footer():
    f = runlog.figure_footer("P1-0003", "ab" * 32, "2019-01-01 .. 2022-11-30")
    assert "P1-0003" in f and ("ab" * 8) in f and ("ab" * 9) not in f
    assert "2019-01-01 .. 2022-11-30" in f and "cm-mt5-0.1" in f
    assert re.search(r"\d{4}-\d{2}-\d{2}$", f)


def test_spent_marker_closes_validation(tmp_path):
    # lead review: after the judge writes validation_spent_<id>.json the loader refuses again
    import pytest
    from mt5_bot.research.common import dataloader as dl
    (tmp_path / "validation_open_C1.json").write_text("{}")
    dl._check_marker("C1", tmp_path)
    (tmp_path / "validation_spent_C1.json").write_text("{}")
    with pytest.raises(PermissionError):
        dl._check_marker("C1", tmp_path)


# ------------------------------------------------------------------------------------------------------------------------------ period "exact" (exact-indicator track, D-138)
def test_exact_period_locked_opened_closed_and_covers_all_bars_before_the_sealed_period(repo, tmp_path):
    md = tmp_path / "markers"
    md.mkdir()
    _early_h1(repo, end=(2025, 6, 1))                                       # hand-made bars from 2017 to mid 2025: discovery, confirmation and validation bars
    kw = dict(period="exact", marker_dir=md)
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="ADD-1", **kw)           # no marker
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", **kw)                                 # no id
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="../x", **kw)            # id rule of the other markers
    for other in ("validation_open_ADD-1.json", "confirmation_open_ADD-1.json", "exact_open_ADD-2.json"):
        (md / other).write_text("{}")
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="ADD-1", **kw)          # only exact_open_<this id> opens it
    (md / "validation_open_ADD-1.json").unlink()
    (md / "confirmation_open_ADD-1.json").unlink()
    (md / "exact_open_ADD-1.json").write_text("{}")
    df = dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="ADD-1", **kw)
    assert df.attrs["period"] == "exact"
    assert df["time"].max() >= dl.VALIDATION_FROM and df["time"].max() < dl.SEALED_FROM            # all three zones are in it
    allb = dl.load_bars(repo, EXP, "H1", "EURUSD", period="structure")
    assert len(df) == int((allb["time"] < dl.SEALED_FROM).sum())
    disc = dl.load_bars(repo, EXP, "H1", "EURUSD")
    assert df.iloc[:len(disc)].reset_index(drop=True).drop(columns=["dt"]).equals(disc.reset_index(drop=True).drop(columns=["dt"]))     # discovery bars are the first rows, unchanged
    # an exact marker does not open the other locked periods
    for per in ("confirmation", "validation"):
        with pytest.raises(PermissionError):
            dl.load_bars(repo, EXP, "H1", "EURUSD", period=per, candidate_id="ADD-1", marker_dir=md)
    (md / "exact_spent_ADD-1.json").write_text("{}")
    with pytest.raises(PermissionError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", candidate_id="ADD-1", **kw)           # spent: closed again
    assert "exact" in dl._LOCKED and dl.EXACT_PERIOD == "exact"


def test_exact_period_is_not_a_period_of_the_other_loaders_and_the_default_marker_folder_is_unchanged(repo):
    from research.common import m1loader
    assert "exact" not in dl.PERIODS and "exact" not in m1loader.PERIODS
    with pytest.raises(ValueError):
        m1loader.load_m1_bars("EURUSD", period="exact", repo=str(repo))
    with pytest.raises(ValueError):
        dl.load_bars(repo, EXP, "H1", "EURUSD", period="nonsense")
    assert dl.DEFAULT_MARKER_DIR == dl.MT5_ROOT / "reports" / "gate" / "markers"
    assert dl.load_bars.__defaults__[0] == "discovery"


def test_exact_period_never_returns_sealed_bars(repo, tmp_path):
    md = tmp_path / "markers"
    md.mkdir()
    (md / "exact_open_ADD-1.json").write_text("{}")
    df = dl.load_bars(repo, EXP, "H1", "EURUSD", period="exact", candidate_id="ADD-1", marker_dir=md)
    assert (df["time"] < dl.SEALED_FROM).all()
