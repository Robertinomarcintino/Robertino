# -*- coding: utf-8 -*-
"""DEV-2 list and choice on made-up trades (no market data)."""
import numpy as np
import pandas as pd
import pytest

from research.p3_exact import units as U
from research.p3_exact_audit import dev1_lists as L1
from research.p3_exact_audit import dev2_lists as L
from research.p3_exact_audit import dev2_select as D


def test_list_has_four_units_control_is_dev1_v3_and_only_the_stop_differs():
    h = L.build()
    assert h["n_units"] == 4 and len({u["unit_id"] for u in h["units"]}) == 4
    assert h["units"][0]["unit_id"] == L.CONTROL_ID
    v3 = U.Unit.from_dict(L1.unit_dict("F0", "X2"))                  # DEV-1 V3, built the DEV-1 way
    assert v3.unit_id == L.CONTROL_ID
    stops = []
    for u in h["units"]:
        x = U.Unit.from_dict(u)
        assert x.instrument == "USDJPY" and x.tf == "H1" and x.exit["sides"] == "long" and x.exit["target"] == {"mode": "none"}
        assert x.components == v3.components and x.entry == v3.entry and x.htf is None
        stops.append((x.exit["stop"]["mode"], x.exit["stop"]["trigger_r"], x.exit["stop"].get("lock_r", 0.0), x.exit["stop"]["mult"]))
    assert stops == [("breakeven", 1.0, 0.0, 1.5), ("breakeven", 1.0, 0.25, 1.5), ("breakeven", 1.0, 0.5, 1.5), ("breakeven", 1.5, 0.5, 1.5)]


def _df(uid, te, tx, net):
    return pd.DataFrame({"unit_id": uid, "t_entry": np.asarray(te, np.int64), "t_exit": np.asarray(tx, np.int64), "net": np.asarray(net, float)})


def test_same_trades_needs_equal_times_and_net():
    a = _df("C", [1, 5, 9], [2, 6, 10], [0.5, -1.0, 2.0])
    assert D.same_trades(a, a.copy(), "C")
    assert not D.same_trades(a, _df("C", [1, 5, 9], [2, 7, 10], [0.5, -1.0, 2.0]), "C")
    assert not D.same_trades(a, _df("C", [1, 5, 9], [2, 6, 10], [0.5, -1.0, 2.1]), "C")
    assert not D.same_trades(a, _df("C", [1, 5], [2, 6], [0.5, -1.0]), "C")
    assert not D.same_trades(a, a, "missing")


def test_control_is_never_chosen_even_with_the_best_score():
    rows = pd.DataFrame({"variant": [0, 1, 2, 3], "passes": [True, True, False, True], "dev_weekly_t": [9.0, 3.0, 8.0, 3.0]})
    c = D.choose(rows)
    assert list(c["chosen"]) == [False, True, False, False]           # control excluded; 1 and 3 tie -> the lower number
    c = D.choose(rows.assign(passes=[True, False, False, False]))
    assert not c["chosen"].any()


def test_run_stops_when_the_control_differs(tmp_path, monkeypatch):
    base = _df(L.CONTROL_ID, [1, 5], [2, 6], [0.5, -1.0])
    monkeypatch.setattr(D.D1, "read_trades", lambda p: base)
    other = _df(L.CONTROL_ID, [1, 5], [2, 6], [0.5, -0.9])
    with pytest.raises(SystemExit, match="C0's trades differ"):
        D.run("P3-x", tmp_path, "footer", dev1=(other, base))
