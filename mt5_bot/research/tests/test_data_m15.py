# -*- coding: utf-8 -*-
"""M15 loader path: discovery cut per track, sealed refusal, history start (proposal DT-006), data hash,
manifest verification. Bars here are SYNTHETIC (test fixtures written to a temporary directory)."""
import gzip
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
for p in (str(MT5), str(MT5 / "export")):
    if p not in sys.path:
        sys.path.insert(0, p)

import barsbin  # noqa: E402
from research.common import dataloader as dl  # noqa: E402
from research.p3_search import harness as H  # noqa: E402

EXP = "mt5bot_export"
REAL_REPO = Path(dl.DEFAULT_REPO)


def _ep(s):
    return int(pd.Timestamp(s).timestamp())


def _m15_series(start, end, daily_before=None):
    """15-minute bars on weekdays from `start` to `end` (24 h). Optional daily placeholder bars before it."""
    t = np.arange(_ep(start), _ep(end), 900, dtype=np.int64)
    t = t[((t // 86400 + 3) % 7) < 5]
    if daily_before:
        d = np.arange(_ep(daily_before[0]), _ep(daily_before[1]), 86400, dtype=np.int64)
        t = np.concatenate([d, t])
    n = len(t)
    rng = np.random.default_rng(5)
    c = np.round(100000 + np.cumsum(rng.normal(0, 3, n))).astype(np.int64)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 2
    l = np.minimum(o, c) - 2
    pt = 1e-5
    return {"time": t, "open": np.round(o * pt, 5), "high": np.round(h * pt, 5), "low": np.round(l * pt, 5),
            "close": np.round(c * pt, 5), "tick_volume": np.full(n, 50, np.int64),
            "spread": np.full(n, 7, np.int32), "real_volume": np.zeros(n, np.int64)}


def _write(repo, tf, name, arr, sub="local"):
    p = Path(repo) / EXP / sub / "bars" / tf / (name + ".bars.gz")
    p.parent.mkdir(parents=True, exist_ok=True)
    barsbin.write_bars_bin(str(p), arr, 1e-5, 5)
    return p


def _manifest(repo, entries):
    """entries: [(manifest path, raw bytes)]"""
    lines = ["path\tbytes\tsha256"]
    for path, raw in entries:
        lines.append("%s\t%d\t%s" % (path, len(raw), hashlib.sha256(raw).hexdigest()))
    m = Path(repo) / EXP / "manifest_sha256.tsv"
    m.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return m


def _raw(p):
    with gzip.open(p, "rb") as f:
        return f.read()


def _recent_unit():
    t = pd.read_csv(MT5 / "reports" / "universe_tracks.csv")
    return str(t.loc[t["track"] == "recent", "file_name"].iloc[0])


@pytest.fixture()
def m15repo(tmp_path):
    repo = tmp_path / "repo"
    # EURUSD: long track. daily placeholders 2005-2011, real M15 2012-01 .. 2025-11-28 (past every cut)
    a = _m15_series("2012-01-02", "2025-11-29", daily_before=("2005-01-03", "2012-01-01"))
    pa = _write(repo, "M15", "EURUSD", a)
    # a recent-track unit with M15 from 2016 to 2025-11
    ru = _recent_unit()
    b = _m15_series("2016-03-01", "2025-11-29")
    pb = _write(repo, "M15", ru, b)
    # a unit with only daily bars in M15 file
    d = _m15_series("2013-01-01", "2013-01-02", daily_before=("2008-01-01", "2015-01-01"))
    keep = d["time"] < _ep("2013-01-01")
    pc = _write(repo, "M15", "GBPUSD", {k: v[keep] for k, v in d.items()})
    m = _manifest(repo, [("3_keep_local/bars/M15/EURUSD.bars", _raw(pa)), ("3_keep_local/bars/M15/%s.bars" % ru, _raw(pb)),
                         ("3_keep_local/bars/M15/GBPUSD.bars", _raw(pc))])
    return {"repo": repo, "recent": ru, "eur": a, "rec": b, "manifest": m}


def test_m15_found_in_local_and_discovery_cut_long(m15repo):
    r = m15repo
    assert r["eur"]["time"].max() >= dl.DISCOVERY_END and r["eur"]["time"].max() < dl.SEALED_FROM   # data exist beyond the cut
    df = dl.load_bars(r["repo"], EXP, "M15", "EURUSD", period="discovery")
    assert len(df) > 0 and int(df["time"].max()) < dl.DISCOVERY_END
    assert df.attrs["tf"] == "M15"
    u = H.load_unit("EURUSD", "M15", repo=str(r["repo"]), export=EXP)
    assert int(u["time"].max()) < dl.DISCOVERY_END
    assert int(u["time"].max()) >= dl.DISCOVERY_END - 7 * 86400          # the cut, not a gap, ends it


def test_m15_discovery_cut_recent_track_is_2022(m15repo):
    r = m15repo
    assert dl.track_of(r["recent"]) == "recent"
    assert r["rec"]["time"].max() >= dl.RECENT_DISCOVERY_END
    u = H.load_unit(r["recent"], "M15", repo=str(r["repo"]), export=EXP)
    assert int(u["time"].max()) < dl.RECENT_DISCOVERY_END
    assert int(u["time"].max()) >= dl.RECENT_DISCOVERY_END - 7 * 86400
    # and nothing leaks through any alternative argument of the loader
    for kw in ({}, {"m15_history_rule": False}):
        v = H.load_unit(r["recent"], "M15", repo=str(r["repo"]), export=EXP, **kw)
        assert int(v["time"].max()) < dl.RECENT_DISCOVERY_END


def test_m15_locked_periods_need_markers(m15repo, tmp_path):
    for per in ("confirmation", "validation"):
        with pytest.raises(PermissionError):
            dl.load_bars(m15repo["repo"], EXP, "M15", "EURUSD", period=per, candidate_id="C1", marker_dir=tmp_path / "none")


def test_m15_unit_without_track_raises(m15repo):
    _write(m15repo["repo"], "M15", "NOPE", _m15_series("2016-03-01", "2016-06-01"))
    with pytest.raises(ValueError, match="NOPE"):
        H.load_unit("NOPE", "M15", repo=str(m15repo["repo"]), export=EXP)


def test_m15_sealed_bar_refused(tmp_path):
    repo = tmp_path / "r"
    a = _m15_series("2025-11-24", "2025-12-03")
    assert a["time"].max() >= dl.SEALED_FROM
    _write(repo, "M15", "EURUSD", a)
    with pytest.raises(ValueError, match="sealed"):
        H.load_unit("EURUSD", "M15", repo=str(repo), export=EXP)


def test_m15_history_start_rule(m15repo):
    r = m15repo
    u = H.load_unit("EURUSD", "M15", repo=str(r["repo"]), export=EXP)
    assert u.attrs["history_start_year"] == 2012 and u.attrs["history_rule"] == H.M15_RULE_NAME
    assert pd.to_datetime(u["time"].min(), unit="s").year == 2012
    assert (np.diff(u["time"].to_numpy()) <= 3 * 86400).all()              # no daily-placeholder stretch left
    raw = H.load_unit("EURUSD", "M15", repo=str(r["repo"]), export=EXP, m15_history_rule=False)
    assert pd.to_datetime(raw["time"].min(), unit="s").year == 2005 and len(raw) > len(u)
    with pytest.raises(H.NoHistory):
        H.load_unit("GBPUSD", "M15", repo=str(r["repo"]), export=EXP)


def test_first_good_year_m15_unit():
    daily = _ep("2001-01-01") + 86400 * np.arange(1500)
    m15 = _ep("2010-01-04") + 900 * np.arange(5000)                         # 5000 bars of 2010 (52 days, 24 h)
    assert H.first_good_year_m15(np.concatenate([daily, m15])) == 2010
    assert H.first_good_year_m15(m15[:3999]) is None                         # 3,999 bars: below the bar minimum
    hourly = _ep("2012-01-01") + 3600 * np.arange(6000)
    assert H.first_good_year_m15(hourly) is None                             # enough bars, wrong step
    half = np.sort(np.concatenate([_ep("2014-01-06") + 900 * np.arange(2000), _ep("2014-03-01") + 7200 * np.arange(2001)]))
    assert H.first_good_year_m15(half) is None                               # < half of the steps are 900 s
    assert H.first_good_year_m15([]) is None


def test_symbol_resolves_to_file_name():
    g = pd.read_csv(MT5 / "reports" / "universe_groups.csv")
    d = g[g["symbol"] != g["file_name"]]
    if len(d):
        r = d.iloc[0]
        assert H.resolve_file_name(r["symbol"]) == r["file_name"]
        assert H.resolve_file_name(r["file_name"]) == r["file_name"]
    assert H.resolve_file_name("EURUSD") == "EURUSD" and H.resolve_file_name("ZZZ-unknown") == "ZZZ-unknown"


def test_data_hash_is_hash_of_manifest_and_verify(m15repo):
    r = m15repo
    assert dl.data_hash(r["repo"], EXP) == hashlib.sha256(r["manifest"].read_bytes()).hexdigest()
    ok, size, sha, msize, msha = dl.verify_against_manifest(r["repo"], EXP, "M15", "EURUSD")
    assert ok and size == msize and sha == msha
    p = r["repo"] / EXP / "local/bars/M15/EURUSD.bars.gz"
    other = _m15_series("2012-01-02", "2012-02-01")
    barsbin.write_bars_bin(str(p), other, 1e-5, 5)                           # tamper
    assert dl.verify_against_manifest(r["repo"], EXP, "M15", "EURUSD")[0] is False


def test_h1_path_unchanged_by_m15_branch(tmp_path):
    repo = tmp_path / "r"
    t = np.arange(_ep("2010-01-04"), _ep("2012-06-01"), 3600, dtype=np.int64)
    t = t[((t // 86400 + 3) % 7) < 5]
    n = len(t)
    c = np.round(100000 + np.cumsum(np.random.default_rng(1).normal(0, 3, n))).astype(np.int64)
    o = np.concatenate([[c[0]], c[:-1]])
    arr = {"time": t, "open": o * 1e-5, "high": (np.maximum(o, c) + 2) * 1e-5, "low": (np.minimum(o, c) - 2) * 1e-5,
           "close": c * 1e-5, "tick_volume": np.full(n, 5, np.int64), "spread": np.zeros(n, np.int32), "real_volume": np.zeros(n, np.int64)}
    _write(repo, "H1", "EURUSD", arr, sub="bulk")
    u = H.load_unit("EURUSD", "H1", repo=str(repo), export=EXP)
    assert pd.to_datetime(u["time"].min(), unit="s").year == 2010 and "history_rule" not in u.attrs
    assert int(u["time"].max()) < dl.DISCOVERY_END
    assert list(u.columns) == H.PRICE_COLS


@pytest.mark.skipif(not (REAL_REPO / EXP / "local/bars/M15/EURUSD.bars.gz").is_file(), reason="data repository not present")
def test_real_upload_manifest_and_cut():
    assert dl.data_hash(REAL_REPO, EXP) == hashlib.sha256((REAL_REPO / EXP / "manifest_sha256.tsv").read_bytes()).hexdigest()
    assert dl.verify_against_manifest(REAL_REPO, EXP, "M15", "EURUSD")[0]
    u = H.load_unit("EURUSD", "M15")
    assert int(u["time"].max()) < dl.DISCOVERY_END and u.attrs["history_start_year"] == 1999
