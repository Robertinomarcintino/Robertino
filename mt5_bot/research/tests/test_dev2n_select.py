# -*- coding: utf-8 -*-
"""DEV-2N list and verdict on made-up trades (no market data)."""
import numpy as np
import pandas as pd
import pytest

from research.p3_exact import units as U
from research.p3_exact_audit import dev1_select as D1
from research.p3_exact_audit import dev2n_lists as L
from research.p3_exact_audit import dev2n_select as D

DAY = 86400


def test_list_is_v2_plus_sixteen_neighbours_one_parameter_each():
    h = L.build()
    assert h["n_units"] == 17 and len({u["unit_id"] for u in h["units"]}) == 17
    assert h["units"][0]["unit_id"] == L.V2_ID
    v2 = U.Unit.from_dict(h["units"][0])
    expect = {("bandwidth", 13.6), ("bandwidth", 18.4), ("rel_weight", 6.8), ("rel_weight", 9.2), ("start_bar", 21), ("start_bar", 29), ("lag", 1), ("lag", 3),
              ("atr_len", 12), ("atr_len", 16), ("stop_mult", 1.275), ("stop_mult", 1.725), ("trigger_r", 0.85), ("trigger_r", 1.15), ("lock_r", 0.425), ("lock_r", 0.575)}
    got = {(nb["param"], round(nb["value"], 6)) for nb in h["neighbours"].values()}
    assert got == {(p, round(v, 6)) for p, v in expect}
    for u in h["units"][1:]:
        x = U.Unit.from_dict(u)
        nb = h["neighbours"][x.unit_id]
        p = x.components[0].params
        st = x.exit["stop"]
        seen = {"bandwidth": p.get("bandwidth", 16.0), "rel_weight": p.get("rel_weight", 8.0), "start_bar": p.get("start_bar", 25), "lag": p.get("lag", 2),
                "atr_len": st["atr_len"], "stop_mult": st["mult"], "trigger_r": st["trigger_r"], "lock_r": st.get("lock_r", 0.0)}
        for k, base in L.BASE.items():
            assert seen[k] == pytest.approx(nb["value"] if k == nb["param"] else base), (nb, k)
        assert x.entry == v2.entry and x.exit["target"] == {"mode": "none"} and x.exit["sides"] == "long" and x.instrument == "USDJPY" and x.tf == "H1"


def _df(uid, te, tx, net):
    return pd.DataFrame({"unit_id": uid, "t_entry": np.asarray(te, np.int64), "t_exit": np.asarray(tx, np.int64), "net": np.asarray(net, float)})


def test_run_stops_when_the_control_differs(tmp_path, monkeypatch):
    base = _df(L.V2_ID, [1, 5], [2, 6], [0.5, -1.0])
    monkeypatch.setattr(D.D1, "read_trades", lambda p: base)
    other = _df(L.V2_ID, [1, 5], [2, 6], [0.5, -0.9])
    with pytest.raises(SystemExit, match="C0's trades differ"):
        D.run("P3-x", tmp_path, "footer", dev2=(other, base))


def test_equity_equals_the_one_inside_account_metrics():
    te = np.linspace(D1.DEV[0], D1.DEV[1] - 3 * DAY, 400).astype(np.int64)
    tx = te + DAY
    net = np.where(np.arange(400) % 3 == 0, 2.0, -0.6)
    eq = D.equity(te, tx, net, D1.DEV)
    am = D.R.account_metrics(te, tx, net, D1.DEV)
    assert eq.iloc[-1] - 10000.0 == pytest.approx(am["total_net_profit"], rel=1e-9, abs=1e-6)
    assert len(eq) == (D1.DEV[1] - D1.DEV[0]) // DAY
