# -*- coding: utf-8 -*-
"""Level 'pairs' (round four, part J): a signal entry of indicator B filtered by a direction entry of another indicator A (run log D-130 step 5).
Engine part: hand-made flat bars, stand-in indicator outputs, every number worked out by hand. List part: the list maker with stand-in warm-up and the real roles inventory."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import engine as E  # noqa: E402
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import make_level as ML  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from test_p3_exact_make_level import CHARTS, TW, no_twin  # noqa: E402
from test_p3_exact_round3 import _flat_chart  # noqa: E402

N = 80


def spec_b(name="b"):
    return ML.Spec("%s|signal|s" % name, name, "signal", "s", {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}, ("buy", "sell"), {})


def spec_a(name="a", sides="both"):
    return ML.Spec("%s|direction|st" % name, name, "direction", "st", {"op": "flip", "comp": "a", "key": "st"}, ("st",), {"state_exits": [{"comp": "a", "key": "st"}], **({"sides": sides} if sides != "both" else {})})


def ev(*idx):
    a = np.zeros(N, bool)
    a[list(idx)] = True
    return a


def state(pieces, nan_from=None):
    s = np.zeros(N)
    for a, b, v in pieces:
        s[a:b] = v
    if nan_from is not None:
        s[nan_from[0]:nan_from[1]] = np.nan
    return s


def run_pair(sb, sa, outs, chart=None, warm_b=5, warm_a=5):
    """outs = {indicator name: {key: array}}"""
    d = ML.pair_unit_dict(sb, sa, "TST", "H1", {}, warm_b, {}, warm_a)
    d["fill_at"] = "signal_close"
    u = U.Unit.from_dict(d)

    def comp(name, bars, params):
        return outs[name]
    comp.kinds = {"buy": "event", "sell": "event", "st": "side"}
    return u, E.run_unit(u, chart or _flat_chart(N), compute=comp)


def test_unit_shape_gate_own_exit_of_the_opposite_mark_and_no_state_exit():
    u, _ = run_pair(spec_b("b"), spec_a("a"), {"b": {"buy": ev(30), "sell": ev(40)}, "a": {"st": state([(0, 80, 1.0)])}})
    assert [c.name for c in u.components] == ["a", "f"] and u.component("f").role == "direction" and u.component("a").indicator == "b" and u.component("f").indicator == "a"
    assert u.entry["op"] == "gate" and u.entry["state"] == {"comp": "f", "key": "st"} and u.exit["state_exits"] == []
    assert {(e["key"], e["closes"]) for e in u.exit["own_exits"]} == {("sell", "long"), ("buy", "short")}
    assert u.fill_at == "signal_close"


def test_buy_mark_opens_only_while_the_state_is_plus_one_sell_only_while_minus_one():
    b = {"buy": ev(30, 50), "sell": ev(40, 60)}
    # state: +1 on 0..25, -1 on 25..45, 0 after: buy at 10 passes, sell at 20 (state +1) blocked, buy at 30 (state -1) blocked, sell at 40 (state -1) passes
    u, r = run_pair(spec_b(), spec_a(), {"b": b, "a": {"st": state([(0, 45, 1.0), (45, 65, -1.0)])}})
    tr = r.trades
    assert list(tr["side"]) == [1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [40] and list(tr["reason"]) == [K.R_OWNC]       # the sell mark at 20 closes the long although A says +1
    assert r.counts["trades_taken"] == 1 and r.counts["incomplete_open_at_data_end"] == 1                # the short opened at 40 is still open at the end
    # nothing passes in a NaN state and in a flat (0) state
    _, r = run_pair(spec_b(), spec_a(), {"b": b, "a": {"st": state([(0, 80, 0.0)], nan_from=(25, 80))}})
    assert len(r.trades["r"]) == 0 and r.counts["entry_events_long"] == 0 and r.counts["entry_events_short"] == 0


def test_opposite_mark_closes_and_reverses_only_if_a_agrees():
    b = {"buy": ev(30), "sell": ev(40)}
    # A agrees with the sell (state -1 at 20): the long closes at the close of bar 20 and the short opens at that close
    _, r = run_pair(spec_b(), spec_a(), {"b": b, "a": {"st": state([(0, 35, 1.0), (35, 80, -1.0)])}})
    tr = r.trades
    assert list(tr["side"]) == [1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [40] and list(tr["reason"]) == [K.R_XCC]
    assert r.counts["incomplete_open_at_data_end"] == 1 and r.counts["reversal_entries_taken_at_exit_open"] == 1
    # A does not agree (state still +1 at 20): the long closes, no short opens
    _, r = run_pair(spec_b(), spec_a(), {"b": b, "a": {"st": state([(0, 80, 1.0)])}})
    tr = r.trades
    assert list(tr["ix"]) == [40] and list(tr["reason"]) == [K.R_OWNC] and r.counts["incomplete_open_at_data_end"] == 0 and r.counts["reversal_entries_taken_at_exit_open"] == 0


def test_a_state_changing_inside_the_trade_does_not_close_it():
    # long opened at 10 (state +1); the state goes to -1 at 15 and to NaN at 25; the trade lives until B's sell mark at 40
    st = state([(0, 35, 1.0), (35, 45, -1.0)], nan_from=(45, 80))
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(30), "sell": ev(60)}, "a": {"st": st}})
    tr = r.trades
    assert list(tr["ie"]) == [30] and list(tr["ix"]) == [60] and list(tr["reason"]) == [K.R_OWNC]


def test_short_side_mirror_and_stop_still_works():
    chart = _flat_chart(N)
    c = np.full(N, 100.0)
    h = c + 0.5
    l = c - 0.5
    h = h.copy()
    h[35] = 110.0                                           # a spike through the short's stop (1.5 above the fill)
    ch = E.ChartData(symbol="TST", tf="H1", t=chart.t, o=c, h=h, l=l, c=c, sp=np.zeros(N), ok=np.ones(N, bool), comm=0.0, key="spike")
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(50), "sell": ev(30)}, "a": {"st": state([(0, 80, -1.0)])}}, chart=ch)
    tr = r.trades
    assert list(tr["side"]) == [-1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [35] and list(tr["reason"]) == [K.R_STOP]


def test_both_orders_of_a_pair_are_two_different_units_with_their_own_roles():
    # indicator x as B (signal) with y as A (direction), and the other way round: the same two indicators, different units
    ob = {"x": {"buy": ev(30), "sell": ev(40), "st": state([(0, 80, 1.0)])}, "y": {"buy": ev(32), "sell": ev(42), "st": state([(0, 80, 1.0)])}}
    u1, r1 = run_pair(spec_b("x"), spec_a("y"), ob)
    u2, r2 = run_pair(spec_b("y"), spec_a("x"), ob)
    assert u1.unit_id != u2.unit_id and u1.component("a").indicator == "x" and u2.component("a").indicator == "y"
    assert list(r1.trades["ie"]) == [30] and list(r2.trades["ie"]) == [32]


def test_long_only_filter_or_signal_gives_a_long_only_unit():
    d = ML.pair_unit_dict(spec_b(), spec_a("a", sides="long"), "TST", "H1", {}, 3, {}, 3)
    assert d["exit"]["sides"] == "long"
    with pytest.raises(ML.MakeLevelError):
        ML.pair_unit_dict(ML.Spec("b|signal|s", "b", "signal", "s", spec_b().entry, ("buy", "sell"), {"sides": "short"}), spec_a("a", sides="long"), "TST", "H1", {}, 3, {}, 3)


def test_warmup_is_the_later_of_the_two():
    u, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(30, 50), "sell": ev(40, 60)}, "a": {"st": state([(0, 80, 1.0)])}}, warm_b=32, warm_a=45)
    assert r.warmup_end == 45 and r.counts["discarded_by_warmup_long"] == 1


def test_a_candle_with_both_marks_of_b_is_a_candle_with_no_mark():
    # (lead's reading) flat, A = +1: buy and sell on candle 30 -> no trade, although the buy alone would pass the gate
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(30), "sell": ev(30)}, "a": {"st": state([(0, 80, 1.0)])}})
    assert len(r.trades["r"]) == 0 and r.counts["incomplete_open_at_data_end"] == 0 and r.counts["entry_events_long"] == 0
    # the same candle while LONG (opened at 25, A +1): the sell mark does not close the long, the trade stays open (the end of data leaves it open)
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(25, 40), "sell": ev(40)}, "a": {"st": state([(0, 80, 1.0)])}})
    assert len(r.trades["r"]) == 0 and r.counts["incomplete_open_at_data_end"] == 1
    # while SHORT (opened at 25, A -1): the buy mark of the both-marks candle does not close the short
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(40), "sell": ev(25, 40)}, "a": {"st": state([(0, 80, -1.0)])}})
    assert len(r.trades["r"]) == 0 and r.counts["incomplete_open_at_data_end"] == 1
    # normal cases unchanged: a sell mark alone at 45 still closes the long (own exit), a buy mark alone at 45 closes the short
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(25, 40), "sell": ev(40, 45)}, "a": {"st": state([(0, 80, 1.0)])}})
    assert list(r.trades["ix"]) == [45] and list(r.trades["reason"]) == [K.R_OWNC]
    # the stop still acts on a both-marks candle's bar: spike through the long's stop on bar 40 stops it there
    c = np.full(N, 100.0)
    h = c + 0.5
    h = h.copy()
    lo_ = (c - 0.5).copy()
    lo_[40] = 90.0
    ch = E.ChartData(symbol="TST", tf="H1", t=_flat_chart(N).t, o=c, h=h, l=lo_, c=c, sp=np.zeros(N), ok=np.ones(N, bool), comm=0.0, key="dip")
    _, r = run_pair(spec_b(), spec_a(), {"b": {"buy": ev(25, 40), "sell": ev(40)}, "a": {"st": state([(0, 80, 1.0)])}}, chart=ch)
    assert list(r.trades["ix"]) == [40] and list(r.trades["reason"]) == [K.R_STOP]


def test_both_marks_candles_are_counted_in_the_events_dict_and_old_units_have_no_such_field():
    d = ML.pair_unit_dict(spec_b(), spec_a(), "TST", "H1", {}, 5, {}, 5)
    assert d["entry"]["both_marks"] == "none" and all(e["unless_also"] for e in d["exit"]["own_exits"])
    u = U.Unit.from_dict(d)

    def comp(name, bars, params):
        return {"b": {"buy": ev(30, 50), "sell": ev(30, 60)}, "a": {"st": state([(0, 80, 1.0)])}}[name]
    comp.kinds = {"buy": "event", "sell": "event", "st": "side"}
    e = E.unit_events(u, _flat_chart(N), compute=comp)
    assert list(np.flatnonzero(e["both_marks"])) == [30]
    old = ML.unit_dict(spec_b(), "TST", "H1", {}, 5)
    assert "both_marks" not in old["entry"] and all("unless_also" not in x for x in old["exit"].get("own_exits", []))
    assert E.unit_events(U.Unit.from_dict(old), _flat_chart(N), compute=lambda n, b, p: {"buy": ev(30), "sell": ev(40)})["both_marks"] is None


# ---------------------------------------------------------------------------------------------------------------------------------------------------- the list
@pytest.fixture(scope="module")
def pairs_made():
    return ML.make_level("pairs", "A", "T-P", test_warmup=TW(), same_as=no_twin, charts=CHARTS)


def test_pairs_list_structure_counts_and_round_trip(pairs_made, tmp_path):
    res = pairs_made
    alone = ML.make_level("alone", "A", "T-P0", test_warmup=TW(), same_as=lambda a, b: (True, "stub"), charts=CHARTS)
    units = res["units"]
    assert len(units) > 5000 and json.loads(res["json_text"])["level"] == "pairs" and json.loads(res["json_text"])["same_as_pairs"] == []
    for u in units:
        a, f = u.component("a"), u.component("f")
        assert a.indicator != f.indicator and a.role == "signal" and f.role == "direction" and u.entry["op"] == "gate" and u.fill_at == "signal_close"
        assert u.exit["state_exits"] == []
    # every signal unit of 'alone' is a B, every direction entry is an A, also the ones 'alone' listed once as 'same as' (stub: all of them dropped there)
    alone_specs = {s.key for s in alone["specs"] if s.role == "signal"}
    all_dirs = {s.key for s in alone["all_specs"] if s.role == "direction"}
    assert len(all_dirs) > len(alone["same_as_pairs"]) and res["n_pair_setups"] == sum(1 for b in alone["all_specs"] if b.role == "signal" for a in alone["all_specs"] if a.role == "direction" and a.indicator != b.indicator)
    f_keys = {u.component("f").keys[0] for u in units if u.component("f").indicator == "supertrend"}
    assert f_keys == {"trend"}                                               # supertrend trend is a filter although 'alone' lists it as the same as the supertrend signal
    # the own frame of B is there where B has own levels
    assert any(u.component("a").indicator == "pattern_scan" and u.exit["stop"]["mode"] == "own_fixed" for u in units) and any(u.component("a").indicator == "pattern_scan" and u.exit["stop"]["mode"] == "atr" for u in units)
    # ml_nn_engine daily only, in both roles
    assert {u.tf for u in units if "ml_nn_engine" in (u.component("a").indicator, u.component("f").indicator)} == {"D1"}
    # ict_turtle ranges: one unit per range variant of each ict_turtle component
    h1 = [u for u in units if u.tf == "H1" and u.component("a").indicator == "supertrend" and u.component("f").indicator == "ict_turtle" and u.component("f").keys[0] == "plan_side"]
    assert sorted(u.component("f").params["higher_tf_minutes"] for u in h1) == [240, 1440]
    # opposite marks as own exits, a long-only B keeps its own exit mark
    st = [u for u in units if u.component("a").indicator == "supertrend"][0]
    assert {(e["key"], e["closes"]) for e in st.exit["own_exits"]} == {("sell", "long"), ("buy", "short")}
    ml = [u for u in units if u.component("a").indicator == "ml_nn_engine"][0]
    assert ml.exit["sides"] == "long" and [e["key"] for e in ml.exit["own_exits"]] == ["cash_exit"]
    # warm-up = later of the two (the stand-in grows with the name length and the bar size)
    for u in units[:300]:
        assert u.component("a").warmup != 0 and u.component("f").warmup != 0
    p = tmp_path / "u.json"
    p.write_bytes(res["json_text"].encode())
    got, header, _ = U.load_unit_list(p, hashlib.sha256(p.read_bytes()).hexdigest())
    assert [x.unit_id for x in got] == [x.unit_id for x in units] and header["level"] == "pairs" and len({x.unit_id for x in got}) == len(got)
    for x in got[:200]:
        x.validate(check_indicators=True)
    # exact counts in the text, deterministic
    assert "Exact units per chart by bar size" in res["md_text"] and "Pair setups" in res["md_text"] and "A's state changing during a trade does NOT close the trade" in res["md_text"]
    res2 = ML.make_level("pairs", "A", "T-P", test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    assert res2["json_text"] == res["json_text"] and res2["md_text"] == res["md_text"]
    assert sum(res["chart_counts"].values()) == len(units)
