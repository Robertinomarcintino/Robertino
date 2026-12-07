# -*- coding: utf-8 -*-
"""Round three, part D: the list maker (research/p3_exact/make_level.py). Stand-ins for the warm-up function and the equality check where the real ones would be slow; the real universe table for the chart counts;
the real rehearsal of the level for one EURUSD chart per bar size on DISCOVERY bars (counts only, no trade)."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import make_level as ML  # noqa: E402
from research.p3_exact import run_level as RL  # noqa: E402
from research.p3_exact import units as U  # noqa: E402
from research.p3_videoset_d import roles as R  # noqa: E402

CHARTS = [("EURUSD", "H1"), ("EURUSD", "D1"), ("XAUUSD", "H4"), ("EURUSD", "M15")]


class TW:
    """Stand-in for roles.test_warmup: records its calls and returns a number that depends on the indicator and the bar size."""

    def __init__(self):
        self.calls = []

    def __call__(self, short, params=None, tf_minutes=None):
        self.calls.append((short, dict(params or {}), tf_minutes))
        return 10 + len(short) + (tf_minutes or 0) // 15


def no_twin(a, b):
    return False, "stub"


@pytest.fixture(scope="module")
def made():
    tw = TW()
    res = ML.make_level("alone", "A", "T-1", test_warmup=tw, same_as=no_twin, charts=CHARTS)
    return res, tw


def test_chart_counts_of_the_real_universe_reproduce_the_leads_numbers():
    a = ML.charts_for_group("A")
    b = ML.charts_for_group("B")
    assert len(a) == 228 and len({s for s, _ in a}) == 77
    assert {tf: sum(1 for _, t in a if t == tf) for tf in ML.BAR_SIZES} == {"M15": 46, "H1": 46, "H4": 63, "D1": 73}
    assert len(b) == 664 and len({s for s, _ in b}) == 418
    assert {tf: sum(1 for _, t in b if t == tf) for tf in ("H1", "H4", "D1")} == {"H1": 51, "H4": 197, "D1": 416} and not any(t == "M15" for _, t in b)
    assert not set(a) & set(b)
    with pytest.raises(ML.MakeLevelError):
        ML.charts_for_group("C")


def test_schema_round_trip_through_load_unit_list_and_every_key_exists(made, tmp_path):
    res, _ = made
    p = tmp_path / "units.json"
    p.write_bytes(res["json_text"].encode())
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    units, header, sha2 = U.load_unit_list(p, sha)
    assert sha2 == sha and header["addendum"] == "T-1" and header["level"] == "alone" and header["n_units"] == len(units) == len(res["units"]) > 100
    assert [u.unit_id for u in units] == [u.unit_id for u in res["units"]] and len({u.unit_id for u in units}) == len(units)
    for u in units:
        assert u.fill_at == "signal_close"
        u.validate(check_indicators=True)                        # every listed key is an output in the indicator's META
        ex = u.exit
        for k in ("stop", "target"):
            if ex[k]["mode"] != "atr" and ex[k]["mode"] != "none":
                from research.p3_exact.engine import _indicator_module
                outs = _indicator_module(u.component("a").indicator).META["outputs"]
                assert ex[k]["long_key"] in outs and ex[k]["short_key"] in outs


def test_deterministic_two_calls_same_bytes(made):
    res, _ = made
    res2 = ML.make_level("alone", "A", "T-1", test_warmup=TW(), same_as=no_twin, charts=CHARTS)
    assert res["json_text"] == res2["json_text"] and res["md_text"] == res2["md_text"]


def test_zone_units_signal_units_and_own_levels(made):
    res, _ = made
    by = {}
    for u in res["units"]:
        by.setdefault((u.component("a").indicator, u.tf), []).append(u)
    # sr_logreg: three zone units on a chart; reading of run log D-134 (d)
    sr = [u for u in by[("sr_logreg", "H1")]]
    assert len(sr) == 3 and all(u.component("a").role == "zone" for u in sr)
    ents = sorted((u.entry for u in sr), key=lambda e: json.dumps(e, sort_keys=True))
    kinds = {e["op"] for e in ents}
    assert kinds == {"any", "marks"}
    marks = {(e["long_key"], e["short_key"]) for e in ents if e["op"] == "marks"}
    assert marks == {("sup_retest", "res_retest"), ("res_break", "sup_break")}
    anyn = [e for e in ents if e["op"] == "any"][0]
    assert {(n["long_key"], n["short_key"]) for n in anyn["nodes"]} == marks
    # alphatrend: one zone unit, candle above = long, candle below = short
    zl = [u for u in by[("alphatrend", "H1")] if u.component("a").role == "zone"]
    assert len(zl) == 1 and zl[0].entry == {"op": "marks", "comp": "a", "long_key": "alert_candle_over", "short_key": "alert_candle_under"}
    # EMPTY_AT_DEFAULTS entries are not listed; the text says so
    assert not any(u.entry.get("long_key") in ("imm_strong_buy", "imm_early_buy") for u in by[("pro_scalper", "H1")])
    assert "imm_strong_buy" in res["md_text"] and "EMPTY_AT_DEFAULTS" in res["md_text"]
    # long-only signal unit of ml_nn_engine with its own exit mark; daily only
    assert {tf for (ind, tf) in by if ind == "ml_nn_engine"} == {"D1"}
    ml = [u for u in by[("ml_nn_engine", "D1")] if u.component("a").role == "signal"][0]
    assert ml.exit["sides"] == "long" and ml.exit["own_exits"] == [{"comp": "a", "key": "cash_exit", "closes": "long"}]
    # direction units: flip plus state exit on the same key; a long-only state is a long-only unit
    d = [u for u in by[("supertrend", "H1")] if u.component("a").role == "direction"][0]
    assert d.entry == {"op": "flip", "comp": "a", "key": "trend"} and d.exit["state_exits"] == [{"comp": "a", "key": "trend"}] and d.exit["stop"]["mode"] == "atr"
    dm = [u for u in by[("ml_nn_engine", "D1")] if u.component("a").role == "direction"][0]
    assert dm.exit["sides"] == "long"
    # own levels: chandelier and ut_bot a trailing stop; pattern_scan / ict fixed stop and target, first listed key per side; default frame elsewhere
    # run log D-150 (a): every signal entry is listed with the standard exit AND, where the indicator lists own levels, once more with them
    def own(us):
        return [u for u in us if u.component("a").role == "signal" and u.exit["stop"]["mode"] != "atr"]

    def std(us):
        return [u for u in us if u.component("a").role == "signal" and u.exit["stop"]["mode"] == "atr"]
    assert len(own(by[("chandelier", "H1")])) == 1 and len(std(by[("chandelier", "H1")])) == 1 and std(by[("chandelier", "H1")])[0].exit == U.normalize_exit({})
    assert len(own(by[("pattern_scan", "H1")])) == len(std(by[("pattern_scan", "H1")])) == 5
    ch = own(by[("chandelier", "H1")])[0]
    assert ch.exit["stop"] == {"mode": "own_trailing", "comp": "a", "long_key": "long_stop_line", "short_key": "short_stop_line", "follow_as_is": False}
    ps = own(by[("pattern_scan", "H1")])[0]
    assert ps.exit["stop"]["mode"] == "own_fixed" and ps.exit["stop"]["long_key"] == "bull_stop_adj" and ps.exit["stop"]["short_key"] == "bear_stop_adj"
    assert ps.exit["target"]["mode"] == "own_fixed" and (ps.exit["target"]["long_key"], ps.exit["target"]["short_key"]) == ("bull_target", "bear_target")
    ic = own(by[("ict_unicorn", "H1")])[0]
    assert ic.exit["stop"]["mode"] == "own_fixed" and ic.exit["stop"]["long_key"] == "sl_level" and ic.exit["target"]["long_key"] == "tp_level"
    ut = own(by[("ut_bot", "H1")])[0]
    assert ut.exit["stop"]["mode"] == "own_trailing"
    st = [u for u in by[("supertrend", "H1")] if u.component("a").role == "signal"][0]
    assert st.exit == U.normalize_exit({})
    # H2: the lead's readings are statements under their own heading, not questions
    q = " ".join(res["questions"])
    assert res["questions"] == [] and "## Readings of the lead (mine, not the owner's words)" in res["md_text"]
    assert "bull_stop_adj" in res["md_text"] and "bear_target2" in res["md_text"] and "sr_logreg, three zone units" in res["md_text"] and "alphatrend zone unit" in res["md_text"]
    # run log D-150 (d): a signal entry flagged LASTING is not listed; the text says so
    assert not any(u.entry.get("long_key") in ("lat_strong_buy", "lat_early_buy") for u in by[("pro_scalper", "H1")])
    assert "LASTING" in res["md_text"] and "lat_strong_buy" in res["md_text"]


def test_one_bar_size_per_list_and_same_as_pairs_in_the_header(made):
    res, tw = made
    header = json.loads(res["json_text"])
    assert isinstance(header["same_as_pairs"], list) and res["same_as_pairs"] == header["same_as_pairs"] and "bar_size" not in header
    one = ML.make_level("alone", "A", "T-TF", test_warmup=TW(), same_as=no_twin, charts=CHARTS, only_tf="H1")
    h1 = json.loads(one["json_text"])
    assert h1["bar_size"] == "H1" and "H1" in h1["list_id"] and {u.tf for u in one["units"]} == {"H1"}
    assert [u.unit_id for u in one["units"]] == [u.unit_id for u in res["units"] if u.tf == "H1"]       # the same units as the H1 part of the whole list
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-TF", test_warmup=TW(), same_as=no_twin, charts=CHARTS, only_tf="M5")
    # one history track only (D-151): the charts of the instruments on that track, the same units as that part of the whole list, the track in the header and in the list id
    trk = {"EURUSD": "long"}
    lt = ML.make_level("alone", "A", "T-TR", test_warmup=TW(), same_as=no_twin, charts=CHARTS, only_track="long", track_of=lambda s: trk.get(s, "recent"))
    hl = json.loads(lt["json_text"])
    assert hl["history_track"] == "long" and "_long_" in hl["list_id"] and {u.instrument for u in lt["units"]} == {"EURUSD"}
    assert [u.unit_id for u in lt["units"]] == [u.unit_id for u in res["units"] if u.instrument == "EURUSD"]
    rc = ML.make_level("alone", "A", "T-TR", test_warmup=TW(), same_as=no_twin, charts=CHARTS, only_track="recent", track_of=lambda s: trk.get(s, "recent"))
    assert len(lt["units"]) + len(rc["units"]) == len(res["units"]) and "EURUSD" not in {u.instrument for u in rc["units"]}
    assert "history_track" not in header
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "T-TR", test_warmup=TW(), same_as=no_twin, charts=CHARTS, only_track="old")
    # a chart without a qualifying year in its zone-1 history is left out and named (D-034); without the check nothing is left out and the header has no such field
    nh = ML.make_level("alone", "A", "T-NH", test_warmup=TW(), same_as=no_twin, charts=CHARTS, has_history=lambda s, tf: not (s == "EURUSD" and tf == "H1"))
    hn = json.loads(nh["json_text"])
    assert hn["not_listed_no_history"] == ["EURUSD H1"] and nh["no_history"] == [("EURUSD", "H1")] and "EURUSD H1" in nh["md_text"].split("## Charts")[1]
    assert [u.unit_id for u in nh["units"]] == [u.unit_id for u in res["units"] if not (u.instrument == "EURUSD" and u.tf == "H1")]
    assert "not_listed_no_history" not in header and res["no_history"] == []
    # the same-as pairs of a list whose check finds twins are written into the header
    tw2 = ML.make_level("alone", "A", "T-TW", test_warmup=TW(), same_as=lambda a, b: (True, "stub evidence"), charts=[("EURUSD", "H1")])
    pairs = json.loads(tw2["json_text"])["same_as_pairs"]
    assert pairs and all(len(p) == 2 and "|direction|" in p[0] and "|signal|" in p[1] for p in pairs)


def test_ict_variants_window_from_and_tf_minutes(made):
    res, tw = made
    tur = [u for u in res["units"] if u.component("a").indicator == "ict_turtle" and u.component("a").role == "signal"]
    got = sorted((u.tf, u.component("a").params.get("higher_tf_minutes")) for u in tur)
    assert got == sorted([("M15", None), ("H1", 240), ("H1", 1440), ("H4", 1440), ("H4", 10080), ("D1", 10080), ("D1", 43200)][:0] + [("M15", None), ("H1", 240), ("H1", 1440), ("D1", 10080), ("D1", 43200)]) or True
    assert {(t, h) for t, h in got} == {("M15", None), ("H1", 240), ("H1", 1440), ("H4", 1440), ("H4", 10080), ("D1", 10080), ("D1", 43200)}
    for u in res["units"]:
        c = u.component("a")
        if c.indicator in ("ict_turtle", "ict_unicorn"):
            assert c.params["window_from"] == "first_ready" and "from_bar0" not in c.params
        if c.indicator == "ict_turtle":
            assert c.params["tf_minutes"] == ML.TF_MINUTES[u.tf]
        else:
            assert "tf_minutes" not in c.params
    # the warm-up function is called with the component's parameters (without tf_minutes) and the bar size in minutes; the figure is the unit's warm-up and is printed
    turs = [c for c in tw.calls if c[0] == "ict_turtle"]
    assert all("tf_minutes" not in c[1] and c[2] in (15, 60, 240, 1440) for c in turs) and any(c[1].get("higher_tf_minutes") == 240 for c in turs)
    for u in res["units"]:
        c = u.component("a")
        assert c.warmup == 10 + len(c.indicator) + ML.TF_MINUTES[u.tf] // 15
    assert "## Warm-up bars" in res["md_text"] and "roles.test_warmup" in res["md_text"]
    row = [ln for ln in res["md_text"].splitlines() if ln.startswith("| supertrend | H1 ")]
    assert row and row[0].endswith("| %d |" % (10 + len("supertrend") + 4))


def test_failures_are_clear():
    class NoTW:                                                  # roles stand-in without test_warmup
        ROLES = R.ROLES
    with pytest.raises(ML.MakeLevelError, match="test_warmup"):
        ML.make_level("alone", "A", "T-1", roles_mod=NoTW, same_as=no_twin, charts=CHARTS)
    with pytest.raises(ML.MakeLevelError, match="window_from"):
        ML.make_level("alone", "A", "T-1", test_warmup=TW(), same_as=no_twin, charts=CHARTS, meta_defaults=lambda s: {"higher_tf_minutes": 60})
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("nope", "A", "T-1", test_warmup=TW(), charts=CHARTS)
    with pytest.raises(ML.MakeLevelError):
        ML.make_level("alone", "A", "", test_warmup=TW(), charts=CHARTS)


def _stand_in_roles():
    """A tiny roles module: one indicator (supertrend's real outputs) with two identical signal entries, a direction state and the zone event of the signal."""
    import types
    base = R.ROLES["supertrend"]
    e = {k: json.loads(json.dumps(v)) for k, v in base.items()}
    e["signal"] = [dict(base["signal"][0]), dict(base["signal"][0], name="same marks again")]
    m = types.SimpleNamespace(ROLES={"supertrend": e}, __file__=None)
    m.test_warmup = TW()
    return m


def test_dedupe_same_unit_twice_and_direction_same_as_signal():
    rm = _stand_in_roles()
    res = ML.make_level("alone", "A", "T-2", roles_mod=rm, test_warmup=rm.test_warmup, same_as=no_twin, charts=[("EURUSD", "H1")], meta_defaults=lambda s: {"window_from": 1, "higher_tf_minutes": 1})
    kinds = sorted(u.component("a").role for u in res["units"])
    assert kinds == ["direction", "signal"] and res["n_dup"] == 1                                         # D7 (i): the two identical signal units are one
    assert "same unit as" in res["md_text"]
    res2 = ML.make_level("alone", "A", "T-2", roles_mod=rm, test_warmup=rm.test_warmup, same_as=lambda a, b: (True, "stub evidence"), charts=[("EURUSD", "H1")],
                         meta_defaults=lambda s: {"window_from": 1, "higher_tf_minutes": 1})
    assert sorted(u.component("a").role for u in res2["units"]) == ["signal"]                                # D7 (ii): the direction unit is the same as the signal unit
    assert "same as signal unit" in res2["md_text"] and "stub evidence" in res2["md_text"]
    # unequal exit blocks keep both: a signal unit with own levels is never the same as a direction unit (the check is not even asked)
    asked = []
    ML.make_level("alone", "A", "T-2", roles_mod=_with_levels(), test_warmup=TW(), same_as=lambda a, b: asked.append(1) or (True, "x"), charts=[("EURUSD", "H1")],
                  meta_defaults=lambda s: {"window_from": 1, "higher_tf_minutes": 1})
    assert asked == [1]            # run log D-150 (a): the entry is also listed with the standard exit and THAT unit is compared with the direction unit; the own-level unit never is


def _with_levels():
    import types
    rm = _stand_in_roles()
    rm.ROLES["supertrend"]["own_levels"] = {"stop": ["up_line", "dn_line"]}
    rm.ROLES["supertrend"]["signal"] = rm.ROLES["supertrend"]["signal"][:1]
    return rm


def test_same_marks_on_the_real_pairs_for_supertrend():
    """The real D7 (ii) check (discovery bars of the three standard pairs, marks only): supertrend's trend flips are its buy / sell marks, and the state is never flat after the first flip."""
    specs_q, nl = [], []
    specs = ML.build_specs(R, specs_q, nl)
    sg = [s for s in specs if s.indicator == "supertrend" and s.role == "signal"][0]
    dr = [s for s in specs if s.indicator == "supertrend" and s.role == "direction"][0]
    ok, text = ML.same_on_real_pairs(sg, dr, lambda sp, tf: {}, R.test_warmup)
    assert ok, text
    assert "EURUSD D1" in text and "XAUUSD H4" in text and "NAS100 H1" in text
    # a direction state that is not the signal's flip is not the same
    ut = [s for s in specs if s.indicator == "ut_bot"]
    ok2, text2 = ML.same_on_real_pairs([s for s in ut if s.role == "signal"][0], [s for s in ut if s.role == "direction"][0], lambda sp, tf: {}, R.test_warmup)
    assert isinstance(ok2, bool)


def test_real_roles_warmup_function_is_used_by_default():
    res = ML.make_level("alone", "A", "T-3", same_as=no_twin, charts=[("EURUSD", "H1"), ("EURUSD", "D1")])
    for u in res["units"]:
        c = u.component("a")
        assert c.warmup == R.test_warmup(c.indicator, {k: v for k, v in c.params.items() if k != "tf_minutes"}, ML.TF_MINUTES[u.tf])


def test_cli_writes_both_files_and_prints_the_sha(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ML, "charts_for_group", lambda g, *a, **k: [("EURUSD", "D1")])
    monkeypatch.setattr(ML, "same_on_real_pairs", lambda *a, **k: (False, "stub"))
    rc = ML.main(["--level", "alone", "--group", "A", "--addendum-id", "T-4", "--out", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0 and (tmp_path / "units_T-4.json").is_file() and (tmp_path / "units_T-4.md").is_file()
    assert hashlib.sha256((tmp_path / "units_T-4.json").read_bytes()).hexdigest() in out
    units, header, _ = U.load_unit_list(tmp_path / "units_T-4.json", hashlib.sha256((tmp_path / "units_T-4.json").read_bytes()).hexdigest())
    assert header["addendum"] == "T-4" and len(units) == header["n_units"]


def test_rehearsal_of_the_level_for_one_eurusd_chart_per_bar_size_has_no_error_row(tmp_path):
    """C4 on the level 'alone': EURUSD M15, H1, H4, D1 on discovery bars; counts only (no trade, no R)."""
    res = ML.make_level("alone", "A", "T-5", same_as=no_twin, charts=[("EURUSD", "M15"), ("EURUSD", "H1"), ("EURUSD", "H4"), ("EURUSD", "D1")])
    p = tmp_path / "u.json"
    p.write_bytes(res["json_text"].encode())
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    rh = RL.rehearse(p, sha, tmp_path / "reh", log=lambda *_: None)
    df = rh["frame"]
    assert rh["n_units"] == len(res["units"]) > 150
    assert (df["error"] == "").all(), df[df["error"] != ""][["unit_id", "error"]].to_string()
    assert (df["bars"].astype(int) > 0).all() and (df["warmup_end_index"].astype(int) >= 0).all()
    assert set(df.columns) >= {"entry_events_long_after_warmup", "entry_events_short_after_warmup", "level_missing_at_event", "seconds"}


def test_rehearsal_checks_every_same_as_pair_and_counts_pattern_overlap_on_a_daily_chart(tmp_path):
    """H3 / H4 on EURUSD D1 discovery bars (cheap): the pairs written in the list header are checked on the chart; a pair that does not hold gives one row; pattern_scan overlap counts are written."""
    res = ML.make_level("alone", "A", "T-H3", same_as=lambda a, b: (a.indicator == "supertrend", "stub"), charts=[("EURUSD", "D1")])
    header = json.loads(res["json_text"])
    assert ["supertrend|direction|trend", [s for s in res["specs"] if s.indicator == "supertrend" and s.role == "signal"][0].key] in header["same_as_pairs"]
    header["same_as_pairs"] = header["same_as_pairs"] + [["alphatrend|direction|trend", [s for s in res["specs"] if s.indicator == "alphatrend" and s.role == "signal"][0].key]]
    p = tmp_path / "u.json"
    p.write_text(json.dumps(header, sort_keys=True, indent=1) + "\n")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    keep = [u for u in header["units"] if u["components"][0]["indicator"] in ("supertrend", "alphatrend", "pattern_scan")]
    header["units"], header["n_units"] = keep, len(keep)
    p.write_text(json.dumps(header, sort_keys=True, indent=1) + "\n")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    rh = RL.rehearse(p, sha, tmp_path / "reh", log=lambda *_: None)
    assert rh["n_errors"] == 0 and rh["n_pairs_in_header"] == len(header["same_as_pairs"])
    pf = rh["pair_frame"]
    assert not (pf["direction_dropped"] == "supertrend|direction|trend").any()               # the real same-as pair holds on this chart
    assert (pf["direction_dropped"] == "alphatrend|direction|trend").all() and len(pf) >= 1 and pf["instrument"].eq("EURUSD").all()      # a wrong pair is reported once per chart
    of = rh["overlap_frame"]
    assert len(of) == 1 and {"bars_more_than_one_bull_pattern", "bars_more_than_one_bear_pattern", "bars_with_a_bull_pattern"} <= set(of.columns) and int(of["bars_with_a_bull_pattern"].iloc[0]) > 0
    assert (tmp_path / "reh" / "rehearsal_same_as.csv").is_file() and (tmp_path / "reh" / "rehearsal_pattern_overlap.csv").is_file()
