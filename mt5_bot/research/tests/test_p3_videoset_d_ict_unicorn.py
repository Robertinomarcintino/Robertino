# -*- coding: utf-8 -*-
"""ict_unicorn: fast port == reference port on the three real pairs (several settings), META, source hash, content, hand-made cases. Engineering only."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import ind_ict_unicorn as F  # noqa: E402
from research.p3_videoset_d import ref_ict_unicorn as RF  # noqa: E402

N = 2500
SETTINGS = [
    {},
    {"tpsl_method": "Dynamic", "risk": "Low"},
    {"tpsl_method": "Fixed", "tp_percent": 0.5, "sl_percent": 0.5, "fvg_sensitivity": "Extreme"},
    {"require_retracement": True, "fvg_sensitivity": "High"},
    {"entry_wait": 0, "swing_len": 5, "fvg_sensitivity": "Low"},
]


def _eq(f, r):
    assert set(f) >= set(F.META["outputs"])
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("extra", SETTINGS)
def test_fast_equals_reference(sym, tf, extra):
    b = H.real_bars(sym, tf, N)
    kw = dict(window_bars=N - 400)        # window starts at bar 400: indicator history exists before it
    kw.update(extra)
    _eq(F.compute(b, **kw), RF.compute(b, **kw))


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_default_window_covers_all_bars(sym, tf):
    b = H.real_bars(sym, tf, N)           # fewer bars than the default window (3000): processing starts at bar 0
    _eq(F.compute(b), RF.compute(b))
    _eq(F.compute(b, from_bar0=True), F.compute(b))


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_content(sym, tf):
    b = H.real_bars(sym, tf, N)
    f = F.compute(b, window_bars=N - 400)
    for k in ("fvg_bull_new", "fvg_bear_new", "bb_bull_new", "bb_bear_new", "overlap_bull", "buy"):
        assert f[k].any(), k
    assert (f["tp_tick"] | f["sl_tick"]).any()
    assert not (f["buy"] & f["sell"]).any()
    # an entry is taken exactly one bar after the overlap bar (entry_wait = 1, no retracement)
    ov = np.flatnonzero(f["overlap_bull"] | f["overlap_bear"])
    en = np.flatnonzero(f["buy"] | f["sell"])
    assert all((i + 1) in set(en) for i in ov if i + 1 < len(b["t"]))
    assert not ((f["mark_sl_top"] | f["mark_sl_bottom"]) & ~f["sl_tick"]).any()
    assert not ((f["mark_tp_top"] | f["mark_tp_bottom"]) & ~f["tp_tick"]).any()
    assert (f["state_code"][:400] == 0).all() and (f["fvg_active_n"][:400] == 0).all()
    assert np.isfinite(f["sl_level"]).any() and np.isfinite(f["fvg_top"]).any()
    ok = np.isfinite(f["fvg_top"])
    assert (f["fvg_top"][ok] > f["fvg_bottom"][ok]).all() and (f["bb_top"][ok] > f["bb_bottom"][ok]).all()


def test_window_default_relative_to_bars_given():
    b = H.real_bars("NAS100", "H1", N)
    w = F.compute(b, window_bars=1000)
    assert (w["state_code"][:1500] == 0).all() and (w["state_code"][1500:] > 0).any()


LEVEL_KEYS = ("sl_level", "tp_level", "exit_price", "entry_price", "fvg_top", "fvg_bottom", "bb_top", "bb_bottom", "retrace_level")


def _hand(nan_start, n=1500, seed=11):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1.2, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.15, n)          # small gaps, strong trends: gaps and breaker blocks occur
    h = np.maximum(o, c) + np.abs(rng.normal(0, 0.3, n))
    l = np.minimum(o, c) - np.abs(rng.normal(0, 0.3, n))
    b = {"t": np.arange(n, dtype=np.int64) * 3600, "o": o, "h": h, "l": l, "c": c, "v": np.ones(n)}
    if nan_start == "open":
        b["o"][:7] = np.nan
    elif nan_start:
        for k in ("o", "h", "l", "c"):
            b[k][:7] = np.nan
    return b


def _eq_na_start(f, r):
    """All discrete outputs exact; price levels to 1e-4 relative: with na in high / low / close at the start, pine_ta.atr and pine_ref.atr differ slightly on the first valid bars
    (pine_ta.tr(handle_na=True) only repairs bar 0, pine_ref repairs any bar whose previous close is na; the seed of the 50-bar atr then differs and decays slowly). Reported to the lead."""
    for k in F.META["outputs"]:
        if k in LEVEL_KEYS:
            assert np.allclose(f[k], r[k], rtol=1e-4, atol=0, equal_nan=True), k
        else:
            H.assert_nan_equal(f[k], r[k], k)


@pytest.mark.parametrize("extra", SETTINGS)
def test_hand_made(extra):
    b = _hand(False)
    kw = dict(window_bars=1100, fvg_sensitivity="Extreme")
    kw.update(extra)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    _eq(f, r)
    assert (f["fvg_bull_new"] | f["fvg_bear_new"]).any()
    assert (f["state_code"][:400] == 0).all()


@pytest.mark.parametrize("extra", SETTINGS)
def test_hand_made_na_open_at_start(extra):
    b = _hand("open")
    kw = dict(window_bars=1100, fvg_sensitivity="Extreme")
    kw.update(extra)
    _eq(F.compute(b, **kw), RF.compute(b, **kw))


@pytest.mark.parametrize("extra", SETTINGS)
def test_hand_made_na_ohlc_at_start(extra):
    b = _hand(True)
    kw = dict(window_bars=1100, fvg_sensitivity="Extreme")
    kw.update(extra)
    _eq_na_start(F.compute(b, **kw), RF.compute(b, **kw))


def test_nan_start_inside_window():
    b = _hand(True, n=600)
    kw = dict(fvg_sensitivity="Extreme")     # window covers all bars, including the na start
    _eq_na_start(F.compute(b, **kw), RF.compute(b, **kw))


def test_meta():
    assert H.validate_meta(F.META) == []
    H.verify_source(F.META)


# ---- window_from: "published" (default, today's behaviour) or "first_ready" (test setting: the window starts on bar max(swing_len, atr_len-1, 2, stop history / second ATR per stop method))
def _start(tpsl="Unicorn", swing_len=10, atr_len=10, unicorn_atr_len=50, tpsl_len=100):
    need = [swing_len, atr_len - 1, 2]
    if tpsl == "Unicorn":
        need += [tpsl_len - 1, unicorn_atr_len - 1]
    elif tpsl == "Dynamic":
        need += [unicorn_atr_len - 1]
    return max(need)


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_window_from_published_is_the_default(sym, tf):
    b = H.real_bars(sym, tf, N)
    for extra in ({}, {"window_bars": 1000}, {"from_bar0": True}):
        d = F.compute(b, **extra)
        p = F.compute(b, window_from="published", **extra)
        for k in F.META["outputs"]:
            H.assert_nan_equal(d[k], p[k], k)
    with pytest.raises(ValueError):
        F.compute(b, window_from="nonsense")


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
@pytest.mark.parametrize("extra", SETTINGS)
def test_first_ready_fast_equals_reference_and_has_no_stuck_entry(sym, tf, extra):
    b = H.real_bars(sym, tf, 4000)
    kw = dict(window_from="first_ready")
    kw.update(extra)
    f, r = F.compute(b, **kw), RF.compute(b, **kw)
    for k in F.META["outputs"]:
        H.assert_nan_equal(f[k], r[k], k)
    s = _start(kw.get("tpsl_method", "Unicorn"), kw.get("swing_len", 10))
    for k in F.META["outputs"]:
        v = np.asarray(f[k])
        before = v[:s]
        assert (not before.any()) if v.dtype == bool else bool(np.all(np.isnan(before) | (before == 0))), (k, "defined before the start bar")
    ent = np.asarray(f["buy"]) | np.asarray(f["sell"])
    assert ent.any()
    assert not np.isnan(np.asarray(f["sl_level"])[ent]).any() and not np.isnan(np.asarray(f["tp_level"])[ent]).any()      # no entry mark with an undefined stop or target
    assert (np.asarray(f["overlap_bull"]) | np.asarray(f["overlap_bear"])).any()                                         # at least one setup leaves the waiting state
