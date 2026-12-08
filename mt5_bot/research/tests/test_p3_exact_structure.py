# -*- coding: utf-8 -*-
"""Part S (round five): the structure exit and its frames. Hand-made bars, L = 5, every number worked out by hand, fill_at signal_close.

Bars: open 100, high 100.1, low 99.9, close 100 (spread 0.2, ATR 2) with the overrides below. Swing low at bar 7 (low 98.0): confirmed after bar 12, used from bar 13. A close below 98.0 at bar 13 (low 97.4,
close 97.5) is the earliest possible break. Swing high at bar 9 (high 102.0): used from bar 15; bar 16 closes at 102.5 (high 102.6) above it.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import frames as FR  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import luck as LK  # noqa: E402
from research.p3_exact import structure as STR  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_mechanics import ev, mk  # noqa: E402

OVER = {7: {"l": 98.0, "c": 99.0}, 9: {"h": 102.0}, 13: {"l": 97.4, "c": 97.5}, 16: {"h": 102.6, "c": 102.5}}
N = 30
BARS = [100.0] * N


def bars():
    return mk(BARS, OVER)


def arrays(L=5):
    b = bars()
    return STR.exit_arrays(b["l"], b["h"], b["c"], L)


def run(long_idx=(), short_idx=(), mult=4.0, xq=True, **kw):
    b = bars()
    xl, xs = arrays() if xq else (None, None)
    return K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(N, *long_idx), ev(N, *short_idx), ev(N), ev(N), fill_at="signal_close", stop_mult=mult, xq_long=xl, xq_short=xs, **kw)


def test_swing_points_and_the_confirmation_timing_by_hand():
    b = bars()
    sl, sh = STR.swing_points(b["l"], b["h"], 5)
    assert np.flatnonzero(np.isfinite(sl)).tolist() == [7, 13] and sl[7] == 98.0 and sl[13] == pytest.approx(97.4)
    assert np.flatnonzero(np.isfinite(sh)).tolist() == [9, 16] and sh[9] == 102.0 and sh[16] == pytest.approx(102.6)
    ll = STR.last_confirmed(sl, 5)
    assert not np.isfinite(ll[:13]).any()                              # swing 7 is confirmed after bar 12 and used from bar 13
    assert np.all(ll[13:19] == 98.0) and np.all(ll[19:] == pytest.approx(97.4))      # swing 13 is used from bar 19
    xl, xs = arrays()
    assert np.flatnonzero(xl).tolist() == [13]                          # the close 97.5 < 98.0 at bar 13; no earlier bar has a confirmed swing
    assert np.flatnonzero(xs).tolist() == [16]                          # bar 16 closes above the swing high 102.0 (used from bar 15)
    # strictness: a bar whose low EQUALS another low in its window is no swing
    lo = np.full(20, 100.0)
    lo[10] = 99.0
    lo[12] = 99.0
    s_l, _ = STR.swing_points(lo, lo + 1.0, 2)
    assert not np.isfinite(s_l[10]) and not np.isfinite(s_l[12])


def test_long_ends_at_the_close_of_the_break_and_not_earlier():
    r = run(long_idx=[2])
    assert len(r["r"]) == 1 and r["ie"][0] == 2 and r["ix"][0] == 13 and r["reason"][0] == K.R_STRUCT
    assert r["fill"][0] == pytest.approx(100.2) and r["exit_px"][0] == pytest.approx(97.5) and r["r"][0] == pytest.approx((97.5 - 100.2) / 8.0)
    # without the structure arrays the same long just stays open (stop 92.2 is never reached)
    assert len(run(long_idx=[2], xq=False)["r"]) == 0


def test_short_is_bought_back_at_the_ask_close_and_a_break_in_the_own_direction_is_no_exit():
    r = run(short_idx=[2])
    assert len(r["r"]) == 1 and r["side"][0] == -1 and r["ix"][0] == 16 and r["reason"][0] == K.R_STRUCT       # not at bar 13: that break is against a long, not a short
    assert r["fill"][0] == pytest.approx(100.0) and r["exit_px"][0] == pytest.approx(102.7) and r["r"][0] == pytest.approx(-(102.7 - 100.0) / 8.0)       # ask close 102.5 + 0.2
    # a long entered at bar 14: the close above the swing high at bar 16 does not end it
    r = run(long_idx=[14])
    assert len(r["r"]) == 0 and r["skips"]["incomplete_open_at_data_end"] == 1


def test_the_stop_acts_first_inside_the_candle():
    # long at bar 8: stop 98.2 (1.0 x ATR 2). Bar 13 trades down to 97.4 -> the stop is hit inside the candle at 98.2 (before the close-based structure exit)
    r = run(long_idx=[8], mult=1.0)
    assert len(r["r"]) == 1 and r["ix"][0] == 13 and r["reason"][0] == K.R_STOP and r["exit_px"][0] == pytest.approx(98.2)


def test_only_frame_ignores_the_opposite_mark_and_opp_frame_does_not():
    r = run(long_idx=[2], short_idx=[5], opposite_exits=False)
    assert len(r["r"]) == 1 and r["ix"][0] == 13 and r["reason"][0] == K.R_STRUCT and r["skips"]["opposite_event_ignored_in_position"] == 1
    r = run(long_idx=[2], short_idx=[5], opposite_exits=True)
    assert r["reason"][0] == K.R_XCC and r["ix"][0] == 5 and r["side"][0] == 1 and r["side"][1] == -1          # the opposite mark closes and reverses at bar 5
    assert r["ix"][1] == 16 and r["reason"][1] == K.R_STRUCT                                                    # the reversed short then ends by the structure exit


def test_frames_are_added_without_touching_the_45():
    assert len(FR.FRAME_IDS) == 45 and FR.STRUCT_IDS == ("XS5_OPP", "XS5_ONLY", "XS50_OPP", "XS50_ONLY") and not set(FR.STRUCT_IDS) & set(FR.FRAME_IDS)
    assert len(FR.frame_ids_for("all", False)) == 45 and FR.frame_ids_for("struct", False) == list(FR.STRUCT_IDS) and FR.frame_ids_for("struct", True) == []
    d = {"instrument": "EURUSD", "tf": "D1", "htf": None, "fill_at": "signal_close", "components": [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": None, "warmup": 9}],
         "entry": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}, "exit": {"own_exits": [{"comp": "a", "key": "sell", "closes": "long"}]}}
    x = FR.apply_frame(d, "XS5_OPP")["exit"]
    assert x["structure"] == {"L": 5} and x["stop"] == {"mode": "atr", "atr_len": 14, "mult": 1.5} and x["target"] == {"mode": "none"} and x.get("opposite_exits", True) and x["own_exits"]
    x = FR.apply_frame(d, "XS50_ONLY")["exit"]
    assert x["structure"] == {"L": 50} and x["opposite_exits"] is False and x["own_exits"] == [] and x["state_exits"] == []
    u = U.Unit.from_dict(FR.apply_frame(d, "XS5_OPP"))
    assert u.exit["structure"] == {"L": 5} and U.Unit.from_dict(d).setup_id != u.setup_id
    assert "structure" not in U.Unit.from_dict(d).exit and "structure" not in U.normalize_exit({})              # old rules keep their hashes
    with pytest.raises(ValueError):
        U.normalize_exit({"structure": {"L": 0}})
    with pytest.raises(ValueError):
        U.normalize_exit({"structure": {"L": 5, "x": 1}})


def test_unit_events_and_run_unit_use_the_structure_exit_and_share_it_per_chart():
    b = bars()
    n = N
    ch = E.ChartData(symbol="EURUSD", tf="D1", t=1_300_000_000 + np.arange(n, dtype=np.int64) * 86400, o=b["o"], h=b["h"], l=b["l"], c=b["c"], sp=b["sp"], ok=b["ok"], comm=0.0, key="st30", track="long")
    ex = U.normalize_exit({"structure": {"L": 5}, "stop": {"mode": "atr", "atr_len": 14, "mult": 4.0}})
    tr, cn = E.simulate(ch, ev(n, 2), ev(n), ev(n), ev(n), exit_rule=ex, atr=b["atr"], warmup=-1, fill_at="signal_close", xq_long=arrays()[0], xq_short=arrays()[1])
    assert tr["ix"][0] == 13 and tr["reason"][0] == K.R_STRUCT and tr["t_exit"][0] == ch.t[13] + 86400            # a structure exit is at the close of its candle
    assert K.REASONS[K.R_STRUCT] == "structure_exit_at_close"


def test_random_entries_of_the_benchmark_get_the_same_structure_exit():
    # flat chart, spread 0, no stop reachable, no bar limit (ONLY frame): without the structure exit no random trade ever ends (100 trades -> 0 recorded); with a structure exit true on every bar every random trade
    # ends at the close of the next bar at the same price: R = 0 exactly (the spread is 0), 100 per set.
    Nn = 3000
    c = np.full(Nn, 100.0)
    ch = E.ChartData(symbol="TST", tf="H1", t=np.arange(Nn, dtype=np.int64) * 3600 + 1_300_000_000, o=c, h=np.full(Nn, 100.1), l=np.full(Nn, 99.9), c=c, sp=np.zeros(Nn), ok=np.ones(Nn, bool), comm=0.0, key="lfs", track="long")
    own = {"r": np.zeros(100), "zone": np.ones(100, np.int64), "side": np.ones(100, np.int64), "held": np.full(100, 2), "reason": np.full(100, K.R_STOP)}
    ex = U.normalize_exit({"opposite_exits": False, "structure": {"L": 5}})
    evd = {"atr": np.ones(Nn), "stop_l": None, "stop_s": None, "tgt_l": None, "tgt_s": None}
    r = LK.benchmark_frame(ch, evd, ex, 10, own, "u1", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 0)
    evd.update(xq_l=np.ones(Nn, bool), xq_s=np.ones(Nn, bool))
    r = LK.benchmark_frame(ch, evd, ex, 10, own, "u2", "H1", n_sets=10)
    assert np.all(r["per_zone"][1]["n"] == 100) and np.allclose(r["per_zone"][1]["mean"], 0.0) and r["hold_pool"].startswith("no bar limit")


def test_list_maker_struct_frames_and_the_default_lists_stay_as_they_were():
    import json

    from research.p3_exact import make_level as ML  # noqa: E402
    from test_p3_exact_make_level import CHARTS, TW, no_twin  # noqa: E402
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    base = ML.make_level("alone", "A", "T-S", **kw)
    st = ML.make_level("alone", "A", "T-S", frames="struct", **kw)
    allf = ML.make_level("alone", "A", "T-S", frames="all", **kw)
    assert len(allf["units"]) == len(base["units"]) + len([u for u in ML.make_level("alone", "A", "T-S", frames="rest", **kw)["units"]])         # the 45 as before: base + rest
    assert set(st["frame_counts"]) == set(FR.STRUCT_IDS) and sum(st["frame_counts"].values()) == len(st["units"]) and "framesstruct_" in json.loads(st["json_text"])["list_id"]
    assert all("structure" in u.exit and u.exit["structure"]["L"] in (5, 50) for u in st["units"])
    assert all("structure" not in u.exit for u in base["units"]) and not any("XS" in k for k in allf["frame_counts"])
    assert "Structure frames XS5 / XS50" in st["md_text"] and "Structure frames" not in allf["md_text"]
