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


def _early_h1(repo):
    """EURUSD H1 reaching back to 2017 so that discovery has bars (the shared fixture starts 2019)."""
    spec = dict(fx.SYMS[0], start=(2017, 1, 2))
    arr = fx.make_bars("H1", spec, 3, end=fx.ts(2019, 3, 1))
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
        dl.load_bars(repo, EXP, "H1", "NOPE")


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
