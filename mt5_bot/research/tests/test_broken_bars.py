# -*- coding: utf-8 -*-
"""D-046 broken-bar rule in harness.load_unit. SYNTHETIC bars written to a temporary directory."""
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
PT = 1e-5


def _ep(s):
    return int(pd.Timestamp(s).timestamp())


def _series(step, start, end, broken=(), flat_open=True):
    t = np.arange(_ep(start), _ep(end), step, dtype=np.int64)
    t = t[((t // 86400 + 3) % 7) < 5]
    n = len(t)
    c = np.round(100000 + np.cumsum(np.random.default_rng(3).normal(0, 20, n))).astype(np.int64)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) + 5
    l = np.minimum(o, c) - 5
    for i in broken:
        o[i] = 0 if flat_open else o[i]
        l[i] = 0
    return {"time": t, "open": o * PT, "high": h * PT, "low": l * PT, "close": c * PT,
            "tick_volume": np.full(n, 9, np.int64), "spread": np.zeros(n, np.int32), "real_volume": np.zeros(n, np.int64)}


def _w(repo, tf, name, arr, sub):
    p = Path(repo) / EXP / sub / "bars" / tf / (name + ".bars.gz")
    p.parent.mkdir(parents=True, exist_ok=True)
    barsbin.write_bars_bin(str(p), arr, PT, 5)


@pytest.fixture()
def rp(tmp_path):
    repo = tmp_path / "repo"
    h1 = _series(3600, "2008-01-07", "2020-06-01")
    n = len(h1["time"])
    hb = [n // 3, n // 3 + 1, n // 2 + 2]          # last broken H1 bar sits mid-bucket probably
    h1 = _series(3600, "2008-01-07", "2020-06-01", broken=hb)
    d1 = _series(86400, "2005-01-03", "2020-06-01")
    nd = len(d1["time"])
    db = [nd // 4, nd // 2]
    d1 = _series(86400, "2005-01-03", "2020-06-01", broken=db)
    m15 = _series(900, "2015-01-05", "2020-03-01")
    nm = len(m15["time"])
    mb = [nm // 5]
    m15 = _series(900, "2015-01-05", "2020-03-01", broken=mb)
    _w(repo, "H1", "EURUSD", h1, "bulk")
    _w(repo, "D1", "EURUSD", d1, "bulk")
    _w(repo, "M15", "EURUSD", m15, "local")
    return {"repo": str(repo), "h1": h1, "hb": hb, "d1": d1, "db": db, "m15": m15, "mb": mb}


def _load(r, tf, **kw):
    return H.load_unit("EURUSD", tf, repo=r["repo"], export=EXP, **kw)


@pytest.mark.parametrize("tf,key,bk", [("H1", "h1", "hb"), ("D1", "d1", "db"), ("M15", "m15", "mb")])
def test_cut_placed_after_last_broken_bar(rp, tf, key, bk):
    t = rp[key]["time"]
    last = int(t[rp[bk][-1]])
    on = _load(rp, tf)
    off = _load(rp, tf, broken_bar_rule=False)
    assert on.attrs["broken_bar_cut"] == last and on.attrs["broken_bars"] == len(rp[bk])
    assert int(on["time"].min()) > last
    assert not H.broken_bar_mask(on).any()
    assert H.broken_bar_mask(off).sum() == len(rp[bk])
    # nothing after the cut is altered: identical to the old frame's rows after the cut
    exp = off[off["time"] > last].reset_index(drop=True)
    pd.testing.assert_frame_equal(on, exp, check_exact=True)
    assert on.attrs["broken_bars_lost"] == len(off) - len(on)


@pytest.mark.parametrize("tf", ["H1", "H4", "D1", "M15"])
def test_switch_off_reproduces_old_frame(rp, tf):
    off = _load(rp, tf, broken_bar_rule=False)
    old = H._load_unit_core("EURUSD", tf, rp["repo"], EXP)
    pd.testing.assert_frame_equal(off, old, check_exact=True)
    assert off.to_numpy().tobytes() == old.to_numpy().tobytes()
    assert off.attrs["broken_bar_rule"] == "off"


def test_h4_built_from_h1_no_broken_h1_leaks(rp):
    last_h1 = int(rp["h1"]["time"][rp["hb"][-1]])
    on = _load(rp, "H4")
    off = _load(rp, "H4", broken_bar_rule=False)
    assert H.broken_bar_mask(off).any() and not H.broken_bar_mask(on).any()
    cut = on.attrs["broken_bar_cut"]
    assert cut == last_h1 - last_h1 % 14400                 # the bucket holding the last broken H1 bar
    first = int(on["time"].min())
    assert first > last_h1 and first > cut                  # every kept H4 bar starts after the broken H1 bar
    exp = off[off["time"] > cut].reset_index(drop=True)
    pd.testing.assert_frame_equal(on, exp, check_exact=True)


def test_clean_series_unchanged(tmp_path):
    repo = tmp_path / "r"
    _w(repo, "D1", "EURUSD", _series(86400, "2005-01-03", "2020-06-01"), "bulk")
    on = H.load_unit("EURUSD", "D1", repo=str(repo), export=EXP)
    off = H.load_unit("EURUSD", "D1", repo=str(repo), export=EXP, broken_bar_rule=False)
    pd.testing.assert_frame_equal(on, off, check_exact=True)
    assert on.attrs["broken_bars"] == 0 and on.attrs["broken_bar_cut"] is None


def test_nonfinite_and_negative_count_as_broken():
    b = pd.DataFrame({"time": np.arange(6) * 86400, "open": [1.0, 1.0, np.nan, 1.0, 1.0, 1.0],
                      "high": [2.0] * 6, "low": [0.5, 0.5, 0.5, -0.1, 0.5, 0.5], "close": [1.0, np.inf, 1.0, 1.0, 1.0, 1.0],
                      "tick_volume": 1})
    m = H.broken_bar_mask(b)
    assert list(m) == [False, True, True, True, False, False]
    out = H.apply_broken_bar_rule(b)
    assert list(out["time"]) == [4 * 86400, 5 * 86400] and out.attrs["broken_bars"] == 3
    assert out.attrs["broken_bar_cut"] == 3 * 86400
    allbad = b.copy()
    allbad.loc[5, "open"] = 0.0
    with pytest.raises(H.NoHistory):
        H.apply_broken_bar_rule(allbad.iloc[[5]].reset_index(drop=True))


def test_broken_bar_after_discovery_end_not_seen_and_locked_periods(tmp_path):
    repo = tmp_path / "r"
    arr = _series(86400, "2005-01-03", "2021-01-01")
    arr = {k: v.copy() for k, v in arr.items()}
    i = int(np.searchsorted(arr["time"], _ep("2020-01-02")))        # after the long-track discovery end
    arr["open"][i] = 0.0
    arr["low"][i] = 0.0
    _w(repo, "D1", "EURUSD", arr, "bulk")
    on = H.load_unit("EURUSD", "D1", repo=str(repo), export=EXP)
    assert on.attrs["broken_bars"] == 0 and int(on["time"].max()) < dl.DISCOVERY_END
    for per in ("confirmation", "validation"):
        with pytest.raises(PermissionError):
            dl.load_bars(str(repo), EXP, "D1", "EURUSD", period=per, candidate_id="C1", marker_dir=tmp_path / "none")
