# -*- coding: utf-8 -*-
"""EDGE-2 settings grid of the list maker (make_level --settings grid): rounding, duplicate drop, identity of the default variant, pairs refused, side table. Stand-ins for the warm-up and the D7 check (no bars read)."""
import csv
import io
import json
import sys
from fractions import Fraction
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import make_level as ML  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_videoset_d import roles as R  # noqa: E402

CHARTS = [("EURUSD", "D1"), ("XAUUSD", "D1")]


def tw(short, params=None, tf_minutes=None):
    return R.test_warmup(short, params, tf_minutes)


def no_twin(a, b):
    return False, "stub"


def meta(short):
    import importlib
    return dict(importlib.import_module("research.p3_videoset_d.ind_%s" % short).META["defaults"])


@pytest.fixture(scope="module")
def pair():
    kw = dict(test_warmup=tw, same_as=no_twin, charts=CHARTS, has_history=None)
    return ML.make_level("alone", "A", "T-D", **kw), ML.make_level("alone", "A", "T-G", settings="grid", **kw)


def test_half_up_rounding_not_python_round():
    v, note = ML._grid_value("x", "p", 5, Fraction(1, 2), False)       # 2.5: Python round gives 2, the text wants 3
    assert v == 3 and "2.5" in note
    assert ML._grid_value("x", "p", 15, Fraction(1, 2), False)[0] == 8
    assert ML._grid_value("x", "p", 3, Fraction(3, 2), True)[0] == 5   # 4.5 -> 5 (whole-number input)
    assert ML._grid_value("x", "p", 1, Fraction(2, 3), True)[0] == 1
    assert ML._grid_value("x", "p", 14, Fraction(1, 2), False) == (7, None)


def test_minimum_one_and_float_is_plain_product():
    v, note = ML._grid_value("x", "p", 1, Fraction(1, 2), False)         # 0.5 -> 1 anyway; and the minimum applies below it
    assert v == 1
    assert ML._grid_value("x", "p", 1, Fraction(1, 4), False)[0] == 1 and "minimum" in ML._grid_value("x", "p", 1, Fraction(1, 4), False)[1]
    assert ML._grid_value("x", "bandwidth", 8.0, Fraction(1, 2), False) == (4.0, None)
    assert ML._grid_value("x", "m", 3.0, Fraction(2, 3), True)[0] == 2.0
    assert ML._grid_value("x", "m", 2.0, Fraction(3, 2), True)[0] == 3.0


def test_variants_per_indicator_and_order():
    nine = ("ai_neural_trend", "ai_st_knn", "alphatrend", "chandelier", "ml_adaptive_st", "ott", "pivot_st", "supertrend")
    three = ("cm_slingshot", "cm_ultima", "hull_suite", "nw_rqk", "pattern_scan", "sr_logreg", "tma_overlay", "zlma_levels")
    for ind in nine:
        kept, dropped = ML.grid_variants_of(ind, meta(ind))
        assert len(kept) == 9 and not dropped, ind
        assert kept[0]["default"] and kept[0]["params"] == {}
        assert [(e["L"], e["M"]) for e in kept[1:]] == [(l, m) for l in ("0.5", "1", "2") for m in ("2/3", "1", "1.5") if (l, m) != ("1", "1")]
    for ind in three:
        kept, dropped = ML.grid_variants_of(ind, meta(ind))
        assert [e["L"] for e in kept] == ["1", "0.5", "2"] and not dropped and all(e["M"] == "" for e in kept)
    assert ML.grid_variants_of("nw_rqk", meta("nw_rqk"))[0][1]["params"] == {"bandwidth": 4.0}
    tma = ML.grid_variants_of("tma_overlay", meta("tma_overlay"))[0][1]["params"]
    assert tma == {"len1": 11, "len2": 25, "len3": 50, "len4": 100}


def test_duplicate_after_rounding_is_dropped_keeping_the_first_in_order():
    kept, dropped = ML.grid_variants_of("ut_bot", meta("ut_bot"))         # key_value 1 is a whole-number input: 1 x 2/3 -> 1
    assert [(e["L"], e["M"]) for e in kept] == [("1", "1"), ("0.5", "2/3"), ("0.5", "1.5"), ("1", "1.5"), ("2", "2/3"), ("2", "1.5")]
    assert [(d["L"], d["M"], d["same_as_L"], d["same_as_M"]) for d in dropped] == [("0.5", "1", "0.5", "2/3"), ("1", "2/3", "1", "1"), ("2", "1", "2", "2/3")]
    assert all("same parameters" in d["reason"] for d in dropped)
    kept, dropped = ML.grid_variants_of("pivot_st", meta("pivot_st"))     # 2, 3, 5 for the factor: nothing coincides
    assert not dropped and {e["params"].get("factor", 3) for e in kept} == {2, 3, 5}


def test_default_mode_is_unchanged_and_default_variant_has_the_default_unit_ids(pair):
    d, g = pair
    base = ML.make_level("alone", "A", "T-D", test_warmup=tw, same_as=no_twin, charts=CHARTS, settings="default")
    assert base["json_text"] == d["json_text"] and base["md_text"] == d["md_text"] and base["settings_csv"] is None
    assert '"settings"' not in d["json_text"] and "Settings grid" not in d["md_text"]
    dflt_ids = {u.unit_id for u in d["units"]}
    rows = list(csv.DictReader(io.StringIO(g["settings_csv"])))
    unit_rows = [r for r in rows if r["unit_id"]]
    assert [r["unit_id"] for r in unit_rows] == [u.unit_id for u in g["units"]]
    l1m1 = {r["unit_id"] for r in unit_rows if r["L"] == "1" and r["M"] in ("1", "")}
    assert l1m1 == dflt_ids
    assert all(r["default_unit_id"] in dflt_ids for r in unit_rows)
    assert len(g["units"]) > len(d["units"]) and len({u.unit_id for u in g["units"]}) == len(g["units"])
    assert "Settings grid" in g["md_text"] and '"settings": "grid"' in g["json_text"]


def test_variant_params_warmup_and_side_table(pair):
    _, g = pair
    rows = [r for r in csv.DictReader(io.StringIO(g["settings_csv"])) if r["unit_id"]]
    by_id = {u.unit_id: u for u in g["units"]}
    for r in rows:
        u = by_id[r["unit_id"]]
        comp = u.components[0]
        ch = json.loads(r["params_changed"])
        assert {k: v for k, v in comp.params.items() if k != "tf_minutes" and k != "window_from"} == ch or r["indicator"] not in ML.GRID_PARAMS
        if r["indicator"] in ML.GRID_PARAMS:
            assert comp.warmup == tw(comp.indicator, {k: v for k, v in comp.params.items() if k != "tf_minutes"}, 1440)
    o = [r for r in rows if r["indicator"] == "ott" and r["L"] == "0.5" and r["M"] == "2/3"][0]
    assert json.loads(o["params_changed"]) == {"length": 1, "percent": 1.4 * 2 / 3}
    ict = [r for r in rows if r["indicator"] == "ict_turtle"]
    assert ict and all(r["rounded_note"] == "defaults only" and r["default_unit_id"] == r["unit_id"] for r in ict)
    dropped = [r for r in csv.DictReader(io.StringIO(g["settings_csv"])) if not r["unit_id"]]
    assert len(dropped) == 3 and all(r["indicator"] == "ut_bot" and r["rounded_note"].startswith("DROPPED") for r in dropped)


def test_pairs_refused_and_unknown_settings():
    with pytest.raises(ML.MakeLevelError, match="level alone"):
        ML.make_level("pairs", "A", "T", test_warmup=tw, same_as=no_twin, charts=CHARTS, settings="grid")
    with pytest.raises(ML.MakeLevelError, match="unknown"):
        ML.make_level("alone", "A", "T", test_warmup=tw, same_as=no_twin, charts=CHARTS, settings="wide")


def test_parameter_that_is_not_numeric_stops_with_a_clear_error():
    def bad(short):
        d = meta(short)
        if short == "hull_suite":
            d.pop("length")
        return d
    with pytest.raises(ML.MakeLevelError, match="hull_suite"):
        ML.grid_table(bad)


def test_cli_grid_writes_settings_csv(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ML, "discovery_history_exists", lambda s, t: True)
    import research.p3_exact.make_level as m
    real = m.make_level

    def fake(*a, **k):
        k.update(test_warmup=tw, same_as=no_twin, charts=CHARTS)
        return real(*a, **k)
    monkeypatch.setattr(m, "make_level", fake)
    assert m.main(["--level", "alone", "--group", "A", "--addendum-id", "T-C", "--settings", "grid", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "settings_T-C.csv").exists() and (tmp_path / "units_T-C.json").exists()
    assert m.main(["--level", "pairs", "--group", "A", "--addendum-id", "T-P", "--settings", "grid", "--out", str(tmp_path)]) == 2


@pytest.mark.parametrize("frames", ["base", "struct"])
def test_grid_with_sides_long_and_frames_keeps_default_ids(frames):
    kw = dict(test_warmup=tw, same_as=no_twin, charts=CHARTS, sides="long", frames=frames)
    d = ML.make_level("alone", "A", "T-D", **kw)
    g = ML.make_level("alone", "A", "T-G", settings="grid", **kw)
    rows = [r for r in csv.DictReader(io.StringIO(g["settings_csv"])) if r["unit_id"]]
    ids = {u.unit_id for u in d["units"]}
    assert {r["unit_id"] for r in rows if r["L"] == "1" and r["M"] in ("1", "")} == ids
    assert all(r["default_unit_id"] in ids for r in rows) and len(g["units"]) > len(d["units"])
