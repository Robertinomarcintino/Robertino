# -*- coding: utf-8 -*-
"""Part E6 / E7 / E8: the 45 frames in frames.py and the list maker's --frames."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import frames as FR  # noqa: E402
from research.p3_exact import make_level as ML  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_videoset_d import roles as R  # noqa: E402
from test_p3_exact_make_level import CHARTS, TW, no_twin  # noqa: E402


def test_45_frames_ids_texts_and_the_lines_of_the_nine_trailing_indicators():
    assert len(FR.FRAMES) == 45 and len(set(FR.FRAME_IDS)) == 45 and FR.BASE_ID in FR.FRAMES and len(FR.REST_IDS) == 44
    assert [f for f in FR.FRAME_IDS if not f.startswith("TR_")] == ["%s_%s" % (s, w) for s in ("F15", "F30", "BE") for w in ("OPP", "T2", "T3")]
    assert len([f for f in FR.FRAME_IDS if f.startswith("TR_")]) == 36 and all(fr.text for fr in FR.FRAMES.values())
    lines = FR.line_keys(R)
    assert set(lines) == set(FR.TRAILING) and lines["supertrend"] == ("up_line", "dn_line") and lines["ut_bot"] == ("stop", "stop") and lines["ai_st_knn"] == ("st_line", "st_line") and lines["alphatrend"] == ("alphatrend", "alphatrend")
    # exactly the indicators of roles.py whose zone type is trailing_band
    assert {s for s, e in R.ROLES.items() if any(z["type"] == "trailing_band" for z in e["zone"])} == set(FR.TRAILING)
    for ind, (lk, sk) in lines.items():
        m = __import__("research.p3_videoset_d.ind_%s" % ind, fromlist=["META"]).META
        assert m["outputs"][lk]["kind"] in ("line", "value") and m["outputs"][sk]["kind"] in ("line", "value")


BASE = {"instrument": "TST", "tf": "H1", "htf": None, "fill_at": "signal_close",
        "components": [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {}, "tf": None, "warmup": 9}],
        "entry": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}, "exit": {}}


def test_apply_frame_blocks_and_roles_E8():
    assert FR.apply_frame(BASE, "F15_OPP") is BASE
    d = FR.apply_frame(BASE, "BE_T2")
    assert d["exit"]["stop"]["mode"] == "breakeven" and d["exit"]["target"] == {"mode": "r_multiple", "r": 2.0} and "opposite_exits" not in d["exit"]
    assert FR.apply_frame(BASE, "F30_OPP")["exit"]["stop"]["mult"] == 3.0
    t = FR.apply_frame(BASE, "TR_chandelier_ONLY", band_warmup=lambda ind: 22, lines=FR.line_keys(R))
    assert t["exit"]["opposite_exits"] is False and t["exit"]["own_exits"] == [] and t["exit"]["state_exits"] == [] and t["exit"]["stop"]["comp"] == "t"
    assert t["components"][-1] == {"name": "t", "indicator": "chandelier", "role": "own_stop", "keys": ["long_stop_line", "short_stop_line"], "params": {}, "tf": None, "warmup": 22}
    u = U.Unit.from_dict(t)
    assert u.component("t").role == "own_stop" and u.exit["stop"]["init"] == {"atr_len": 14, "mult": 1.5}
    # an own exit mark and a state exit: kept under OPP / T2 / T3, dropped under ONLY
    d0 = json.loads(json.dumps(BASE))
    d0["exit"] = {"sides": "long", "own_exits": [{"comp": "a", "key": "sell", "closes": "long"}], "state_exits": [{"comp": "a", "key": "buy"}]}
    for w in ("OPP", "T2", "T3"):
        e = FR.apply_frame(d0, "F15_%s" % w if w != "OPP" else "F30_OPP")["exit"]
        assert e["own_exits"] and e["state_exits"]
    e = FR.apply_frame(d0, "TR_ut_bot_ONLY", band_warmup=lambda ind: 5, lines=FR.line_keys(R))["exit"]
    assert e["own_exits"] == [] and e["state_exits"] == [] and e["opposite_exits"] is False and e["sides"] == "long"
    assert FR.frame_ids_for("base", False) == ["F15_OPP"] and FR.frame_ids_for("base", True) == ["OWN"] and FR.frame_ids_for("rest", True) == [] and len(FR.frame_ids_for("rest", False)) == 44
    assert len(FR.frame_ids_for("all", False)) == 45 and FR.frame_ids_for("all", True) == ["OWN"]
    with pytest.raises(ValueError):
        FR.frame_ids_for("some", False)


@pytest.fixture(scope="module")
def lists():
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    return {f: ML.make_level("alone", "A", "T-F", frames=f, **kw) for f in ("base", "rest", "all")}


def test_default_list_unchanged_and_all_is_base_plus_rest(lists):
    old = ML.make_level("alone", "A", "T-F", test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    assert old["json_text"] == lists["base"]["json_text"] and "frames" not in json.loads(lists["base"]["json_text"])
    b, r, a = (lists[k]["units"] for k in ("base", "rest", "all"))
    ids = lambda us: {u.unit_id for u in us}                         # noqa: E731
    assert ids(a) == ids(b) | ids(r) and not (ids(b) & ids(r)) and len(a) == len(b) + len(r) and len(ids(a)) == len(a)
    h = json.loads(lists["all"]["json_text"])
    assert h["frames"] == "all" and all(u["frame"] for u in h["units"]) and "frameall_" not in h["list_id"] and "framesall_" in h["list_id"]
    assert sum(lists["all"]["frame_counts"].values()) == len(a) and lists["base"]["frame_counts"].keys() <= {"F15_OPP", "OWN"}


def test_frames_all_per_chart_count_and_roles(lists):
    res = lists["all"]
    n_ch = len(res["charts"])
    # every non-OWN base unit gets 45 frames (one of them is F15_OPP itself); OWN units stay single
    base = lists["base"]
    n_own = sum(1 for u in base["units"] if u.exit["stop"]["mode"] != "atr" and u.component("a").role == "signal")
    assert len(res["units"]) == (len(base["units"]) - n_own) * 45 + n_own
    only_dir = [u for u in res["units"] if u.component("a").role == "direction" and u.exit["opposite_exits"] is False]
    assert only_dir and all(u.exit["state_exits"] == [] for u in only_dir) and all(u.exit["stop"]["mode"] == "trail_band" for u in only_dir)
    assert len(only_dir) == len([u for u in res["units"] if u.component("a").role == "direction"]) // 45 * 9
    keep = [u for u in res["units"] if u.exit["own_exits"] and u.exit["opposite_exits"]]
    assert keep and all(u.exit["target"]["mode"] in ("none", "r_multiple", "own_fixed") for u in keep)
    for u in res["units"][:2000:7]:
        u.validate(check_indicators=True)
    assert "## Exit frames" in res["md_text"] and "TR_supertrend_ONLY" in res["md_text"] and n_ch > 0


def test_frames_with_pairs_and_sides_and_round_trip(tmp_path):
    kw = dict(test_warmup=TW(), same_as=no_twin, charts=CHARTS[:1])
    r = ML.make_level("pairs", "A", "T-F", frames="rest", sides="short", **kw)
    assert r["units"] and all(u.exit["sides"] == "short" for u in r["units"])
    p = tmp_path / "u.json"
    p.write_bytes(r["json_text"].encode())
    got, _, _ = U.load_unit_list(p, hashlib.sha256(p.read_bytes()).hexdigest())
    assert [u.unit_id for u in got] == [u.unit_id for u in r["units"]]
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-F", frames="every", **kw)
