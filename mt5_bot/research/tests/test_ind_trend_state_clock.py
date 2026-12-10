# -*- coding: utf-8 -*-
"""Lead's own indicators ind_trend_state and ind_clock: hand-worked arrays, causality, validation, engine loading and a unit validate."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_exact import signals as S  # noqa: E402
from research.p3_videoset_d import ind_clock as CL  # noqa: E402
from research.p3_videoset_d import ind_trend_state as TS  # noqa: E402


def bars_c(c):
    c = np.asarray(c, dtype=np.float64)
    return {"t": np.arange(len(c), dtype=np.int64) * 3600, "o": c, "h": c, "l": c, "c": c, "v": None}


def ts_epoch(s):
    return int(np.datetime64(s, "s").astype("int64"))


def bars_t(times):
    t = np.array([ts_epoch(x) for x in times], dtype=np.int64)
    z = np.zeros(len(t))
    return {"t": t, "o": z, "h": z, "l": z, "c": z, "v": None}


# ------------------------------------------------------------------ trend_state
def test_momentum_hand_computed_with_tie_and_warmup():
    c = [1, 2, 3, 2, 2, 1, 4]
    out = TS.compute(bars_c(c), mode="momentum", length=2)
    # ref[i] = c[i-2]: nan, nan, 1, 2, 3, 2, 2 ; c > ref: -, -, T, F(tie 2=2), F, F, T
    np.testing.assert_array_equal(out["ref"], [np.nan, np.nan, 1, 2, 3, 2, 2])
    np.testing.assert_array_equal(out["state"], [0, 0, 1, -1, -1, -1, 1])
    np.testing.assert_array_equal(out["turn_up"], [0, 0, 0, 0, 0, 0, 1])
    np.testing.assert_array_equal(out["turn_down"], [0, 0, 0, 1, 0, 0, 0])


def test_sma_hand_computed():
    c = [1, 2, 3, 2, 2, 1, 4]
    out = TS.compute(bars_c(c), mode="sma", length=3)
    # sma incl. bar i: nan, nan, 2, 7/3, 7/3, 5/3, 7/3
    np.testing.assert_allclose(out["ref"], [np.nan, np.nan, 2, 7 / 3, 7 / 3, 5 / 3, 7 / 3])
    # c: 3>2 +1 ; 2<=7/3 -1 ; 2<=7/3 -1 ; 1<=5/3 -1 ; 4>7/3 +1
    np.testing.assert_array_equal(out["state"], [0, 0, 1, -1, -1, -1, 1])
    np.testing.assert_array_equal(out["turn_up"], [0, 0, 0, 0, 0, 0, 1])
    np.testing.assert_array_equal(out["turn_down"], [0, 0, 0, 1, 0, 0, 0])


def test_sma_tie_is_minus_one_and_length_one():
    out = TS.compute(bars_c([5, 5, 6]), mode="sma", length=1)     # ref == c: always a tie
    np.testing.assert_array_equal(out["state"], [-1, -1, -1])
    out = TS.compute(bars_c([5, 5, 6]), mode="momentum", length=1)
    np.testing.assert_array_equal(out["state"], [0, -1, 1])
    np.testing.assert_array_equal(out["turn_up"], [0, 0, 1])      # previous state -1 -> +1
    assert out["turn_up"].dtype == bool and out["turn_down"].dtype == bool


def test_no_turn_event_from_warmup_zero():
    out = TS.compute(bars_c([1, 2, 3, 4]), mode="momentum", length=1)
    np.testing.assert_array_equal(out["state"], [0, 1, 1, 1])
    assert not out["turn_up"].any() and not out["turn_down"].any()


def test_series_shorter_than_length():
    for m in TS.MODES:
        out = TS.compute(bars_c([1, 2]), mode=m, length=5)
        assert np.isnan(out["ref"]).all() and (out["state"] == 0).all() and len(out["state"]) == 2


@pytest.mark.parametrize("mode", ["momentum", "sma"])
def test_trend_state_causal(mode):
    rng = np.random.default_rng(1)
    c = 100 + np.cumsum(rng.normal(size=60))
    base = TS.compute(bars_c(c), mode=mode, length=7)
    k = 30
    c2 = c.copy()
    c2[k + 1:] = c2[k + 1:] + rng.normal(size=len(c) - k - 1) * 10
    alt = TS.compute(bars_c(c2), mode=mode, length=7)
    for key in base:
        np.testing.assert_array_equal(base[key][:k + 1], alt[key][:k + 1])


@pytest.mark.parametrize("kw", [{"mode": "ema"}, {"length": 0}, {"length": -3}, {"length": 2.5}, {"mode": "sma", "length": 0}])
def test_trend_state_validation(kw):
    with pytest.raises(ValueError):
        TS.compute(bars_c([1, 2, 3]), **kw)


# ------------------------------------------------------------------ clock
def test_hour_and_weekday_known_timestamps():
    b = bars_t(["2024-01-01T00:00", "2024-01-05T22:00", "2024-01-06T10:00", "2024-01-07T23:00", "2024-01-04T09:00"])
    t = b["t"]
    assert list(((t // 86400) + 3) % 7) == [0, 4, 5, 6, 3]       # Mon, Fri, Sat, Sun, Thu
    assert list((t // 3600) % 24) == [0, 22, 10, 23, 9]
    out = CL.compute(b, hour=0)
    assert list(out["at"]) == [True, False, False, False, False]
    out = CL.compute(b, hour=22)
    assert list(out["at"]) == [False, True, False, False, False]
    assert list(CL.compute(b, hour=10)["at"]) == [False] * 5       # Saturday excluded for mon-fri
    assert list(CL.compute(b, hour=10, days="all")["at"]) == [False, False, True, False, False]
    assert list(CL.compute(b, hour=23, days="all")["at"]) == [False, False, False, True, False]


def test_days_sets():
    b = bars_t(["2024-01-%02dT12:00" % d for d in range(1, 8)])   # Mon..Sun
    assert list(CL.compute(b, hour=12, days="mon-fri")["at"]) == [1, 1, 1, 1, 1, 0, 0]
    assert list(CL.compute(b, hour=12, days="mon-thu")["at"]) == [1, 1, 1, 1, 0, 0, 0]
    assert list(CL.compute(b, hour=12, days="all")["at"]) == [1] * 7
    assert list(CL.compute(b, hour=12, days="mon-thu")["window"]) == [1, 1, 1, 1, -1, -1, -1]


def test_window_bounds_and_always():
    b = bars_t(["2024-01-02T%02d:00" % h for h in range(24)] + ["2024-01-06T10:00"])   # Tuesday 0..23, Saturday 10
    out = CL.compute(b, hour=0, start=8, end=17)
    w = out["window"]
    assert list(w[:24]) == [-1] * 8 + [1] * 9 + [-1] * 7           # 8..16 inclusive in, 17 out
    assert w[24] == -1 and not (w == 0).any()
    assert (out["always"] == 1).all() and len(out["always"]) == 25
    full = CL.compute(b, hour=0)                                  # start 0, end 24: every weekday hour
    assert list(full["window"]) == [1] * 24 + [-1]
    last = CL.compute(b, hour=0, start=23, end=24)["window"]
    assert list(last[:24]) == [-1] * 23 + [1]


def test_clock_causal():
    t = np.arange(ts_epoch("2024-01-01T00:00"), ts_epoch("2024-01-01T00:00") + 200 * 3600, 3600, dtype=np.int64)
    z = np.zeros(len(t))
    base = CL.compute({"t": t, "o": z, "h": z, "l": z, "c": z, "v": None}, hour=5, start=3, end=9)
    t2 = t.copy()
    t2[101:] += 7 * 3600
    alt = CL.compute({"t": t2, "o": z, "h": z, "l": z, "c": z, "v": None}, hour=5, start=3, end=9)
    for k in base:
        np.testing.assert_array_equal(base[k][:101], alt[k][:101])


@pytest.mark.parametrize("kw", [{"hour": -1}, {"hour": 24}, {"hour": 1.5}, {"days": "mon-sat"}, {"start": -1}, {"start": 24}, {"end": 0}, {"end": 25},
                                {"start": 5, "end": 5}, {"start": 9, "end": 8}])
def test_clock_validation(kw):
    with pytest.raises(ValueError):
        CL.compute(bars_t(["2024-01-01T00:00"]), **kw)


# ------------------------------------------------------------------ engine integration
@pytest.mark.parametrize("short,mod", [("trend_state", TS), ("clock", CL)])
def test_engine_loads_module_and_meta_matches_compute(short, mod):
    m = E._indicator_module(short)
    assert m is mod
    out = m.compute(bars_c(np.arange(1.0, 400.0)), **({"hour": 3} if short == "clock" else {"length": 5}))
    assert set(out) == set(m.META["outputs"])
    for k, spec in m.META["outputs"].items():
        assert len(out[k]) == 399
        assert spec["kind"] in ("line", "side", "event", "value")
        if spec["kind"] == "event":
            assert out[k].dtype == bool
        if spec["kind"] == "side":
            assert set(np.unique(out[k])) <= {-1.0, 0.0, 1.0}
    assert m.META["defaults"].keys() <= set(m.compute.__code__.co_varnames[:m.compute.__code__.co_argcount])
    assert E.indicator_uses_volume(short, {}) is False


def test_unit_gate_clock_events_by_trend_state_validates():
    comps = [{"name": "a", "indicator": "clock", "role": "signal", "keys": ["at"], "params": {"hour": 8}, "tf": None, "warmup": 0},
             {"name": "b", "indicator": "trend_state", "role": "direction", "keys": ["state"], "params": {"mode": "momentum", "length": 120}, "tf": None, "warmup": 120}]
    entry = {"op": "gate", "events": {"op": "marks", "comp": "a", "long_key": "at", "short_key": None}, "state": {"comp": "b", "key": "state"}}
    u = U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": None, "components": comps, "entry": entry})
    u.validate(check_indicators=True)
    bad = [dict(comps[0], keys=["nope"]), comps[1]]
    with pytest.raises(ValueError):
        U.Unit.from_dict({"instrument": "TST", "tf": "H1", "htf": None, "components": bad, "entry": entry}).validate(check_indicators=True)


def test_gate_by_state_with_trend_state():
    st = TS.compute(bars_c([1, 2, 3, 2, 2, 1, 4]), mode="momentum", length=2)["state"]      # [0, 0, 1, -1, -1, -1, 1]
    ev = np.ones(len(st), dtype=bool)
    lo, sh = S.gate_by_state((ev, ev), st)
    np.testing.assert_array_equal(lo, [0, 0, 1, 0, 0, 0, 1])
    np.testing.assert_array_equal(sh, [0, 0, 0, 1, 1, 1, 0])
