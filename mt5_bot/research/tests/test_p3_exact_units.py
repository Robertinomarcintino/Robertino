# -*- coding: utf-8 -*-
"""Unit description, ids, hashes and the frozen unit list (brief section 1 and 6)."""
import copy
import json
import sys
from pathlib import Path

import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import units as U  # noqa: E402

BASE = {
    "instrument": "EURUSD", "tf": "H1", "htf": "H4",
    "components": [{"name": "a", "indicator": "supertrend", "role": "signal", "keys": ["buy", "sell"], "params": {"periods": 10}, "tf": None, "warmup": 9},
                   {"name": "b", "indicator": "hull_suite", "role": "direction", "keys": ["hull_color"], "params": {}, "tf": "H4", "warmup": 62}],
    "entry": {"op": "gate", "events": {"op": "marks", "comp": "a", "long_key": "buy", "short_key": "sell"}, "state": {"comp": "b", "key": "hull_color"}},
}


def unit(**over):
    d = copy.deepcopy(BASE)
    d.update(over)
    return U.Unit.from_dict(d)


def test_ids_same_rules_other_instrument_share_the_setup_id_not_the_unit_id():
    a, b = unit(), unit(instrument="XAUUSD")
    assert a.setup_id == b.setup_id and a.setup_id.startswith("S") and len(a.setup_id) == 13
    assert a.unit_id != b.unit_id and a.unit_id == "%s|EURUSD|H1" % a.setup_id
    assert a.rules_hash != b.rules_hash and len(a.rules_hash) == 64


def test_any_change_of_the_rules_changes_the_hash_and_a_parameter_change_changes_the_setup():
    a = unit()
    d = copy.deepcopy(BASE)
    d["components"][0]["params"] = {"periods": 11}
    b = U.Unit.from_dict(d)
    assert b.setup_id != a.setup_id and b.rules_hash != a.rules_hash
    d = copy.deepcopy(BASE)
    d["components"][0]["warmup"] = 10                                      # the warm-up is part of the unit (hash) but not of the setup
    c = U.Unit.from_dict(d)
    assert c.setup_id == a.setup_id and c.rules_hash != a.rules_hash
    d = copy.deepcopy(BASE)
    d["exit"] = {"stop": {"mode": "atr", "mult": 2.0}}
    assert U.Unit.from_dict(d).setup_id != a.setup_id
    assert unit(tf="M15").rules_hash != a.rules_hash and unit(tf="M15").setup_id == a.setup_id


def test_unit_is_hashable_frozen_and_rebuilds_from_its_dict():
    a = unit()
    assert hash(a) == hash(unit()) and a == unit() and len({a, unit(), unit(instrument="XAUUSD")}) == 2
    with pytest.raises(Exception):
        a.tf = "D1"
    b = U.Unit.from_dict(json.loads(json.dumps(a.to_dict(with_hash=True))))
    assert b == a and b.rules_hash == a.rules_hash
    assert a.exit == U.normalize_exit(None) and a.exit["stop"] == {"mode": "atr", "atr_len": 14, "mult": 1.5}          # the brief's default stop is written out


def test_checks_refuse_a_wrong_unit():
    with pytest.raises(ValueError):
        unit(htf="M15")                                                    # higher timeframe not longer than the chart
    with pytest.raises(ValueError):
        unit(htf=None)                                                     # component b says H4 but the unit has no higher timeframe
    d = copy.deepcopy(BASE)
    d["entry"]["state"]["comp"] = "zzz"
    with pytest.raises(ValueError):
        U.Unit.from_dict(d)
    d = copy.deepcopy(BASE)
    d["components"][0]["role"] = "oracle"
    with pytest.raises(ValueError):
        U.Unit.from_dict(d)
    with pytest.raises(ValueError):
        U.normalize_exit({"stop": {"mode": "own_fixed"}})
    with pytest.raises(ValueError):
        U.normalize_exit({"nonsense": 1})
    d = copy.deepcopy(BASE)
    d["unit_id"] = "S000000000000|EURUSD|H1"
    with pytest.raises(ValueError):
        U.Unit.from_dict(d)


def test_the_indicators_and_keys_of_the_example_exist():
    unit().validate(check_indicators=True)
    d = copy.deepcopy(BASE)
    d["components"][0]["keys"] = ["no_such_key"]
    with pytest.raises(ValueError):
        U.Unit.from_dict(d).validate(check_indicators=True)


def _write_list(tmp_path, units, **over):
    d = {"schema": U.SCHEMA, "list_id": "test", "level": "L0", "addendum": "none", "n_units": len(units), "units": [u.to_dict(with_hash=True) for u in units]}
    d.update(over)
    p = tmp_path / "list.json"
    p.write_text(json.dumps(d, indent=1), encoding="utf-8")
    return p


def test_frozen_list_checks_the_sha256_before_anything_else(tmp_path):
    p = _write_list(tmp_path, [unit(), unit(instrument="XAUUSD")])
    sha = U.sha256_file(p)
    units, header, got = U.load_unit_list(p, sha)
    assert [u.instrument for u in units] == ["EURUSD", "XAUUSD"] and got == sha and header["list_id"] == "test" and header["n_units"] == 2
    with pytest.raises(U.UnitListError):
        U.load_unit_list(p, "0" * 64)
    p.write_text(p.read_text() + " ")                                      # one byte changed: refused with the old hash
    with pytest.raises(U.UnitListError):
        U.load_unit_list(p, sha)


def test_frozen_list_refuses_wrong_counts_schema_and_duplicates(tmp_path):
    p = _write_list(tmp_path, [unit()], n_units=2)
    with pytest.raises(U.UnitListError):
        U.load_unit_list(p, U.sha256_file(p))
    p = _write_list(tmp_path, [unit()], schema="other/9")
    with pytest.raises(U.UnitListError):
        U.load_unit_list(p, U.sha256_file(p))
    p = _write_list(tmp_path, [unit(), unit()], n_units=2)
    with pytest.raises(U.UnitListError):
        U.load_unit_list(p, U.sha256_file(p))
