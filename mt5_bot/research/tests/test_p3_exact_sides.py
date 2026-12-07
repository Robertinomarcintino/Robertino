# -*- coding: utf-8 -*-
"""One-sided lists (round four, part K): make_level --sides long|short. Only that side opens trades; the opposite mark or flip closes an open trade at its close and opens nothing.
Engine part hand-worked on flat bars; list part with the stand-in warm-up."""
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
from test_p3_exact_pairs import ev, state, spec_a, spec_b, N  # noqa: E402


def run_one_sided(sp, outs, sides):
    o = ML.one_sided_spec(sp, sides)
    d = ML.unit_dict(o, "TST", "H1", {}, 5)
    d["setup_id"] = ML.own_setup_id(d, sides)
    u = U.Unit.from_dict(d)

    def comp(name, bars, params):
        return outs
    comp.kinds = {"buy": "event", "sell": "event", "st": "side"}
    return u, E.run_unit(u, _flat_chart(N), compute=comp)


def test_long_only_marks_buy_opens_sell_closes_and_opens_nothing():
    # buy 30 opens a long (fill at the close of bar 30); sell 40 closes it at the close of bar 40 and does NOT open a short; the later sell 55 opens nothing; buy 60 opens a long, open at data end
    u, r = run_one_sided(spec_b(), {"buy": ev(30, 60), "sell": ev(40, 55)}, "long")
    tr = r.trades
    assert list(tr["side"]) == [1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [40] and list(tr["reason"]) == [K.R_XCC]
    assert r.counts["incomplete_open_at_data_end"] == 1 and r.counts["reversal_entries_taken_at_exit_open"] == 0
    assert u.exit["sides"] == "long"


def test_short_only_marks_mirror():
    u, r = run_one_sided(spec_b(), {"buy": ev(40, 55), "sell": ev(30, 60)}, "short")
    tr = r.trades
    assert list(tr["side"]) == [-1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [40] and list(tr["reason"]) == [K.R_XCC]
    assert r.counts["incomplete_open_at_data_end"] == 1 and r.counts["reversal_entries_taken_at_exit_open"] == 0


def test_flip_unit_long_only_closes_on_the_flip_and_opens_nothing():
    # state +1 from 30, -1 from 45 to 65, +1 from 65: the long opens at 30, closes at 45 (flip to -1) and no short opens; the next long opens at 65
    st = state([(0, 30, 0.0), (30, 45, 1.0), (45, 65, -1.0), (65, 80, 1.0)])
    u, r = run_one_sided(spec_a(), {"st": st}, "long")
    tr = r.trades
    assert list(tr["side"]) == [1] and list(tr["ie"]) == [30] and list(tr["ix"]) == [45]
    assert r.counts["incomplete_open_at_data_end"] == 1
    u, r = run_one_sided(spec_a(), {"st": st}, "short")
    tr = r.trades
    assert list(tr["side"]) == [-1] and list(tr["ie"]) == [45] and list(tr["ix"]) == [65]


def test_a_setup_without_events_on_the_side_is_not_one_sided_unit_of_it():
    only_long = ML.Spec("x|signal|l", "x", "signal", "l", {"op": "marks", "comp": "a", "long_key": "buy", "short_key": None}, ("buy",), {"sides": "long"}, [], (), {})
    assert ML.one_sided_spec(only_long, "short") is None
    o = ML.one_sided_spec(only_long, "long")
    assert o is not None and o.exit["sides"] == "long"
    assert only_long.exit == {"sides": "long"}                                                      # the original is not touched


def test_own_ids_differ_from_the_both_list_also_for_a_unit_that_was_one_sided_already():
    only_long = ML.Spec("x|signal|l", "x", "signal", "l", {"op": "marks", "comp": "a", "long_key": "buy", "short_key": None}, ("buy",), {"sides": "long"}, [], (), {})
    d = ML.unit_dict(only_long, "TST", "H1", {}, 5)
    same = U.Unit.from_dict(d)
    d2 = ML.unit_dict(ML.one_sided_spec(only_long, "long"), "TST", "H1", {}, 5)
    d2["setup_id"] = ML.own_setup_id(d2, "long")
    own = U.Unit.from_dict(d2)
    assert same.exit == own.exit and same.setup_id != own.setup_id and same.rules_hash != own.rules_hash


@pytest.fixture(scope="module")
def lists():
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    return {s: ML.make_level("alone", "A", "T-S", sides=s, **kw) for s in ("both", "long", "short")}


def test_default_is_the_old_list_byte_for_byte_and_has_no_sides_field(lists):
    old = ML.make_level("alone", "A", "T-S", test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    assert old["json_text"] == lists["both"]["json_text"] and old["md_text"] == lists["both"]["md_text"]
    assert "sides" not in json.loads(lists["both"]["json_text"])


def test_one_sided_lists_header_ids_counts_and_round_trip(lists, tmp_path):
    both = {u.unit_id for u in lists["both"]["units"]}
    for s in ("long", "short"):
        res = lists[s]
        h = json.loads(res["json_text"])
        assert h["sides"] == s and ("%sonly" % s) in h["list_id"] and h["n_units"] == len(res["units"]) > 0
        ids = {u.unit_id for u in res["units"]}
        assert not (ids & both) and len(ids) == len(res["units"])                                     # own ids, none shared with the list of both sides
        for u in res["units"]:
            assert u.exit["sides"] == s
        p = tmp_path / ("%s.json" % s)
        p.write_bytes(res["json_text"].encode())
        got, header, _ = U.load_unit_list(p, hashlib.sha256(p.read_bytes()).hexdigest())
        assert [x.unit_id for x in got] == [x.unit_id for x in res["units"]] and json.loads(p.read_text())["sides"] == s
        assert "One-sided list (%s only)" % s in res["md_text"]
        again = ML.make_level("alone", "A", "T-S", test_warmup=TW(), same_as=no_twin, charts=CHARTS, sides=s)
        assert again["json_text"] == res["json_text"]
    # a one-sided mark setup is only in its own side's list
    long_keys = {sp.key for sp in lists["long"]["specs"]}
    short_keys = {sp.key for sp in lists["short"]["specs"]}
    assert any(k not in short_keys for k in long_keys) or any(k not in long_keys for k in short_keys)
    assert len(lists["long"]["units"]) + len(lists["short"]["units"]) >= len(lists["both"]["units"])


def test_pairs_level_with_sides_and_bad_value():
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    r = ML.make_level("pairs", "A", "T-S", sides="long", **kw)
    assert r["units"] and all(u.exit["sides"] == "long" for u in r["units"]) and json.loads(r["json_text"])["sides"] == "long"
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-S", sides="up", **kw)


