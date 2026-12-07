# -*- coding: utf-8 -*-
"""ict_turtle: fast port == reference port on the three real pairs (several settings), META, source hash, content, hand-made cases. Engineering only."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ict_turtle as F  # noqa: E402
from research.p3_videoset_d import ref_ict_turtle as RF  # noqa: E402

# chart bar size and a larger higher bar size, in minutes (the script's own default of 60 is not above H1 / H4 / D1 and would stop the original)
TFS = {("EURUSD", "D1"): (1440, 10080), ("XAUUSD", "H4"): (240, 1440), ("NAS100", "H1"): (60, 240)}
SETTINGS = [
    {},
    {"breakout": "Close", "entry_method": "Adaptive"},
    {"tpsl_method": "Fixed", "tp_percent": 0.5, "sl_percent": 0.5},
    {"breakout": "Close", "entry_method": "Adaptive", "tpsl_method": "Fixed", "risk": "Lowest"},
    {"entry_method": "Adaptive", "max_tp_last_hour": True},
]


def _kw(sym, tf, extra, n=3000):
    a, b = TFS[(sym, tf)]
    kw = dict(tf_minutes=a, higher_tf_minutes=b, window_bars=n - 400)   # window starts at bar 400, after the range has history
    kw.update(extra)
    return kw


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("extra", SETTINGS)
def test_fast_equals_reference(sym, tf, extra):
    b = H.real_bars(sym, tf, 3000)
    kw = _kw(sym, tf, extra)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_content(sym, tf):
    b = H.real_bars(sym, tf, 3000)
    f = F.compute(b, **_kw(sym, tf, {}))
    for k in ("buy", "sell", "grab_buyside", "grab_sellside"):
        assert f[k].any(), k
    assert (f["tp_tick"] | f["sl_tick"]).any()
    assert np.isfinite(f["entry_price"]).any() and np.isfinite(f["sl_level"]).any()
    # one trade at a time: entries only while no trade is open
    assert not (f["buy"] & f["sell"]).any()
    # marks agree with ticks: every mark sits on a tick bar
    assert not ((f["mark_sl_top"] | f["mark_sl_bottom"]) & ~f["sl_tick"]).any()
    assert not ((f["mark_tp_top"] | f["mark_tp_bottom"]) & ~f["tp_tick"]).any()
    # before the window start nothing exists
    assert (f["state_code"][:400] == 0).all() and not np.isfinite(f["range_high"][:400]).any()


def test_window_and_from_bar0_default_path():
    b = H.real_bars("NAS100", "H1", 3000)
    a, hh = TFS[("NAS100", "H1")]
    w = F.compute(b, tf_minutes=a, higher_tf_minutes=hh, window_bars=1000)
    assert (w["state_code"][:2000] == 0).all() and (w["state_code"][2000:] > 0).any()
    z = F.compute(b, tf_minutes=a, higher_tf_minutes=hh, window_bars=1000, from_bar0=True)
    assert (z["state_code"][:100] > 0).all()
    # default window (4900) is wider than the 3000 bars given: processing starts at bar 0 and the first setup keeps the na range of bar 0 (stuck)
    d = F.compute(b, tf_minutes=a, higher_tf_minutes=hh)
    assert not (d["buy"] | d["sell"]).any() and (d["state_code"] == 1).all()
    r = RF.compute(b, tf_minutes=a, higher_tf_minutes=hh)
    H.assert_nan_equal(d["state_code"], r["state_code"], "stuck")


def test_tf_required_and_higher_tf_check():
    b = H.real_bars("NAS100", "H1", 200)
    with pytest.raises(ValueError):
        F.compute(b)
    with pytest.raises(ValueError):
        F.compute(b, tf_minutes=60)          # default higher tf is 60: not above the chart
    with pytest.raises(ValueError):
        RF.compute(b, tf_minutes=60)


def _hand(nan_start, n=900, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = c + rng.normal(0, 0.4, n)
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.6, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.6, n))
    b = {"t": np.arange(n, dtype=np.int64) * 900, "o": o, "h": h, "l": l, "c": c, "v": np.ones(n)}
    if nan_start:
        for k in ("o", "h", "l", "c"):
            b[k][:6] = np.nan
    return b


@pytest.mark.parametrize("nan_start", [False, True])
@pytest.mark.parametrize("extra", SETTINGS)
def test_hand_made(nan_start, extra):
    b = _hand(nan_start)
    kw = dict(tf_minutes=15, higher_tf_minutes=60, window_bars=700)
    kw.update(extra)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert (f["buy"] | f["sell"]).any()
    assert (f["state_code"][:200] == 0).all()


def test_nan_start_inside_window_gets_stuck():
    b = _hand(True, n=300)
    kw = dict(tf_minutes=15, higher_tf_minutes=60)   # window covers every bar: first setup is born on bar 0 with an na range
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    assert not (f["buy"] | f["sell"] | f["grab_buyside"] | f["grab_sellside"]).any()


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


# ---- window_from: "published" (default, today's behaviour) or "first_ready" (test setting: the window starts on bar max(N-1, mss_len, atr_len-1))
def _start(a, b, mss_len=10, atr_len=5):
    return max(int(b / a) - 1, mss_len, atr_len - 1)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_window_from_published_is_the_default(sym, tf):
    b = H.real_bars(sym, tf, 3000)
    a, hh = TFS[(sym, tf)]
    for extra in ({}, {"window_bars": 1000}, {"from_bar0": True}):
        d = F.compute(b, tf_minutes=a, higher_tf_minutes=hh, **extra)
        p = F.compute(b, tf_minutes=a, higher_tf_minutes=hh, window_from="published", **extra)
        for k in F.META["outputs"]:
            H.assert_nan_equal(d[k], p[k], k)
    with pytest.raises(ValueError):
        F.compute(b, tf_minutes=a, higher_tf_minutes=hh, window_from="nonsense")


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("extra", SETTINGS)
def test_first_ready_fast_equals_reference_and_starts_on_the_formula_bar(sym, tf, extra):
    b = H.real_bars(sym, tf, 4000)
    a, hh = TFS[(sym, tf)]
    kw = dict(tf_minutes=a, higher_tf_minutes=hh, window_from="first_ready")
    kw.update(extra)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    s = _start(a, hh, atr_len=kw.get("atr_len", 5))
    for k, o in F.META["outputs"].items():
        v = np.asarray(f[k])
        before = v[:s]
        assert (not before.any()) if v.dtype == bool else bool(np.all(np.isnan(before) | (before == 0))), (k, "defined before the start bar")
    assert float(np.asarray(f["state_code"])[s]) > 0               # the first setup exists on the start bar itself
    assert np.asarray(f["state_code"])[s - 1] == 0
    assert (np.asarray(f["grab_buyside"]) | np.asarray(f["grab_sellside"])).any()      # at least one setup leaves the waiting state (counts of marks only)


def test_first_ready_start_bar_at_the_lead_variants():
    b = H.real_bars("EURUSD", "D1", 1500)
    for tf, hh, want in ((15, 60, 10), (60, 240, 10), (60, 1440, 23), (240, 1440, 10), (240, 10080, 41), (1440, 10080, 10), (1440, 43200, 29)):
        f = F.compute(b, tf_minutes=tf, higher_tf_minutes=hh, window_from="first_ready")
        sc = np.asarray(f["state_code"])
        assert sc[want - 1] == 0 and sc[want] > 0, (tf, hh, want)
