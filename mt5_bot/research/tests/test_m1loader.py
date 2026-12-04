# -*- coding: utf-8 -*-
"""research/common/m1loader.py: cuts per track, sealed refusal, locked periods, data hash, session helper.
All bars are SYNTHETIC (written to a temporary directory with the project's own writer)."""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
for p in (str(MT5), str(MT5 / "export")):
    if p not in sys.path:
        sys.path.insert(0, p)

import barsbin  # noqa: E402
from research.common import dataloader as dl  # noqa: E402
from research.common import m1loader as ml  # noqa: E402

M1 = "mt5bot_export_m1"


def _arrays(t):
    t = np.asarray(t, dtype=np.int64)
    n = len(t)
    c = np.round(100.0 + 0.01 * (np.arange(n) % 50), 2)
    return {"time": t, "open": c, "high": c + 0.05, "low": c - 0.05, "close": c,
            "tick_volume": np.full(n, 7, np.int64), "spread": np.zeros(n, np.int32), "real_volume": np.zeros(n, np.int64)}


def _write(repo, name, t):
    p = Path(repo) / M1 / "local" / "bars" / "M1" / (name + ".bars.gz")
    p.parent.mkdir(parents=True, exist_ok=True)
    barsbin.write_bars_bin(str(p), _arrays(t), 0.01, 2)
    return p


@pytest.fixture()
def tracks(tmp_path):
    p = tmp_path / "tracks.csv"
    p.write_text("symbol,file_name,asset_class,first_H1,track,note\n"
                 "LONGX,LONGX,Test,2000-01-01,long,\nRECX,RECX,Test,2017-01-01,recent,\nNOPE,NOPE,Test,,none,\n",
                 encoding="utf-8")
    return str(p)


def _around(cut, k=3):
    return np.arange(cut - k * 60, cut + k * 60, 60, dtype=np.int64)


def test_discovery_cut_long_and_recent(tmp_path, tracks):
    repo = tmp_path / "repo"
    _write(repo, "LONGX", _around(dl.DISCOVERY_END))
    _write(repo, "RECX", _around(dl.RECENT_DISCOVERY_END))
    a = ml.load_m1_bars("LONGX", "discovery", repo=repo, tracks_csv=tracks)
    assert len(a) == 3 and int(a["time"].max()) == dl.DISCOVERY_END - 60 and a.attrs["period"] == "discovery"
    b = ml.load_m1_bars("RECX", "discovery", repo=repo, tracks_csv=tracks)
    assert len(b) == 3 and int(b["time"].max()) == dl.RECENT_DISCOVERY_END - 60
    assert list(a.columns) == ["time", "dt", "open", "high", "low", "close", "tick_volume", "spread", "real_volume"]
    assert a.attrs["digits"] == 2 and abs(a.attrs["point"] - 0.01) < 1e-12
    # the same cut as the main loader gives on the same bars
    assert str(a["dt"].iloc[-1]) == "2018-12-31 23:59:00"


def test_track_none_has_no_discovery(tmp_path, tracks):
    repo = tmp_path / "repo"
    _write(repo, "NOPE", _around(dl.DISCOVERY_END))
    with pytest.raises(ValueError, match="track none"):
        ml.load_m1_bars("NOPE", "discovery", repo=repo, tracks_csv=tracks)


def test_structure_returns_only_time(tmp_path, tracks):
    repo = tmp_path / "repo"
    t = _around(dl.DISCOVERY_END)
    _write(repo, "LONGX", t)
    s = ml.load_m1_bars("LONGX", "structure", repo=repo, tracks_csv=tracks)
    assert list(s.columns) == ["time"] and len(s) == len(t)


def test_locked_periods_need_gate_marker(tmp_path, tracks):
    repo = tmp_path / "repo"
    _write(repo, "LONGX", _around(dl.DISCOVERY_END))
    for per in ("confirmation", "validation"):
        with pytest.raises(PermissionError):
            ml.load_m1_bars("LONGX", per, repo=repo, tracks_csv=tracks)
        with pytest.raises(PermissionError, match="locked"):
            ml.load_m1_bars("LONGX", per, repo=repo, candidate_id="c1", marker_dir=tmp_path / "nomarkers", tracks_csv=tracks)
    md = tmp_path / "markers"
    md.mkdir()
    (md / "confirmation_open_c1.json").write_text("{}")
    c = ml.load_m1_bars("LONGX", "confirmation", repo=repo, candidate_id="c1", marker_dir=md, tracks_csv=tracks)
    assert len(c) == 3 and int(c["time"].min()) == dl.DISCOVERY_END
    (md / "confirmation_spent_c1.json").write_text("{}")
    with pytest.raises(PermissionError, match="closed"):
        ml.load_m1_bars("LONGX", "confirmation", repo=repo, candidate_id="c1", marker_dir=md, tracks_csv=tracks)


def test_unknown_period_refused(tmp_path, tracks):
    with pytest.raises(ValueError, match="period"):
        ml.load_m1_bars("LONGX", "everything", repo=tmp_path, tracks_csv=tracks)


@pytest.mark.parametrize("period", ["discovery", "structure", "development"])
def test_sealed_bar_refused_in_every_open_period(tmp_path, tracks, period):
    repo = tmp_path / "repo"
    _write(repo, "LONGX", np.concatenate([[dl.DISCOVERY_END - 120], _around(dl.SEALED_FROM, 2)]))
    with pytest.raises(ValueError, match="sealed"):
        ml.load_m1_bars("LONGX", period, repo=repo, tracks_csv=tracks)


def test_last_presealed_bar_is_accepted(tmp_path, tracks):
    repo = tmp_path / "repo"
    _write(repo, "LONGX", np.array([dl.DISCOVERY_END - 60, dl.SEALED_FROM - 60], dtype=np.int64))
    s = ml.load_m1_bars("LONGX", "structure", repo=repo, tracks_csv=tracks)
    assert len(s) == 2


def test_missing_file_is_an_error(tmp_path, tracks):
    with pytest.raises(FileNotFoundError):
        ml.load_m1_bars("LONGX", "discovery", repo=tmp_path / "empty", tracks_csv=tracks)


def test_non_minute_time_refused(tmp_path, tracks):
    repo = tmp_path / "repo"
    _write(repo, "LONGX", np.array([1000000030, 1000000090], dtype=np.int64))
    with pytest.raises(ValueError, match="whole minute"):
        ml.load_m1_bars("LONGX", "discovery", repo=repo, tracks_csv=tracks)


def test_rules_string_names_its_rules():
    for word in ("sealed", "strictly increasing", "discovery", "no bar is dropped"):
        assert word in ml.M1_RULES
    assert "1764547200" in ml.M1_RULES and ml.SEALED_FROM == 1764547200


def test_dataloader_untouched():
    assert dl.DISCOVERY_END == 1546300800 and dl.RECENT_DISCOVERY_END == 1640995200
    assert dl.SEALED_FROM == ml.SEALED_FROM


def test_data_hash_is_over_sorted_name_and_file_hash(tmp_path):
    repo = tmp_path / "repo"
    pb = _write(repo, "B", _around(dl.DISCOVERY_END))
    pa = _write(repo, "A", _around(dl.DISCOVERY_END, 2))
    h = hashlib.sha256()
    for p in (pa, pb):
        h.update(("%s\t%s\n" % (p.name, hashlib.sha256(p.read_bytes()).hexdigest())).encode())
    assert ml.m1_data_hash(repo) == h.hexdigest()
    h1 = ml.m1_data_hash(repo)
    _write(repo, "A", _around(dl.DISCOVERY_END, 4))     # other content -> other hash
    assert ml.m1_data_hash(repo) != h1
    with pytest.raises(Exception):
        ml.m1_data_hash(tmp_path / "nothing")


# ---------------------------------------------------------------------------- sessions
def _day(day0, start_min, end_min):
    return np.arange(day0 + start_min * 60, day0 + (end_min + 1) * 60, 60, dtype=np.int64)


D0 = 1546300800 + 7 * 86400          # a Tuesday 2019-01-08 00:00 (server axis)


def test_sessions_empty_and_single():
    s, f, l = ml.sessions([])
    assert len(s) == len(f) == len(l) == 0
    s, f, l = ml.sessions([D0])
    assert s.tolist() == [0] and f.tolist() == [0] and l.tolist() == [0]


def test_sessions_split_at_45_minutes_exactly():
    t = np.array([D0, D0 + 60, D0 + 60 + 44 * 60, D0 + 60 + 44 * 60 + 45 * 60], dtype=np.int64)
    s, f, l = ml.sessions(t, 45)       # gaps: 1, 44, 45 minutes -> only the 45 minute gap splits
    assert s.tolist() == [0, 0, 0, 1] and f.tolist() == [0, 3] and l.tolist() == [2, 3]
    s2, f2, l2 = ml.sessions(t, 44)
    assert s2.tolist() == [0, 0, 1, 2]


def test_sessions_two_days_and_weekend():
    fri = D0 + 3 * 86400               # Friday
    mon = fri + 3 * 86400
    t = np.concatenate([_day(fri, 60, 120), _day(mon, 60, 120)])
    s, f, l = ml.sessions(t)
    assert f.tolist() == [0, 61] and l.tolist() == [60, 121] and s[0] == 0 and s[-1] == 1
    assert t[f[1]] - t[l[0]] == 3 * 86400 - 60 * 60      # the weekend is one long gap


def test_sessions_day_with_a_hole():
    d = np.concatenate([_day(D0, 60, 100), _day(D0, 200, 260)])   # hole of 99 minutes
    s, f, l = ml.sessions(d)
    assert len(f) == 2 and f.tolist() == [0, 41] and l.tolist() == [40, 101]
    short = np.concatenate([_day(D0, 60, 100), _day(D0, 120, 160)])   # hole of 19 minutes stays one session
    assert len(ml.sessions(short)[1]) == 1


def test_sessions_rejects_unsorted_or_duplicate_times():
    with pytest.raises(ValueError):
        ml.sessions([D0 + 60, D0])
    with pytest.raises(ValueError):
        ml.sessions([D0, D0])
