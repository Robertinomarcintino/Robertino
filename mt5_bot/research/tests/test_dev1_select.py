# -*- coding: utf-8 -*-
"""DEV-1 list and choice on made-up trades (no market data)."""
import gzip
import json

import numpy as np
import pandas as pd
import pytest

from research.p3_exact import units as U
from research.p3_exact_audit import dev1_lists as L
from research.p3_exact_audit import dev1_select as D
from research.p3_exact_audit import recent1_select as R

DAY = 86400


def test_list_has_six_valid_units_and_v1_is_the_recent1_unit():
    h = L.build()
    assert h["n_units"] == 6 and len({u["unit_id"] for u in h["units"]}) == 6
    assert h["units"][0]["unit_id"] == L.BASE_ID
    for u in h["units"]:
        x = U.Unit.from_dict(u)
        assert x.exit["sides"] == "long" and x.instrument == "USDJPY" and x.tf == "H1"
    f1 = [U.Unit.from_dict(u) for u in h["units"][3:]]
    for x in f1:                                                    # the daily filter keeps the crossing-under exit
        assert x.htf == "D1" and x.entry["op"] == "gate" and x.exit["own_exits"] == [{"comp": "a", "key": "bearish_cross", "closes": "long"}]
    targets = [U.Unit.from_dict(u).exit for u in h["units"]]
    assert [t["target"]["mode"] for t in targets] == ["none", "r_multiple", "none"] * 2
    assert [t["stop"]["mode"] for t in targets] == ["atr", "atr", "breakeven"] * 2


def _trades(uid, t0, t1, n, r, fin=0.0):
    te = np.linspace(t0, t1 - 2 * DAY, n).astype(np.int64)
    rr = np.asarray(r, float) if np.ndim(r) else np.full(n, float(r))
    return pd.DataFrame({"unit_id": uid, "t_signal": te, "t_entry": te, "t_exit": te + DAY, "side": 1, "fill": 1.0, "exit_price": 1.0, "stop_distance": 0.01,
                         "r_before_commission": rr, "r_after_commission": rr, "exit_reason": "x", "zone": 3, "next_open_worse_r": 0.0, "financing_r": fin})


def _write(df, p):
    with gzip.open(p, "wt") as fh:
        fh.write("# footer\n")
        df.to_csv(fh, index=False)
    return p


def _alt(n, a, b):
    return np.where(np.arange(n) % 2 == 0, a, b).astype(float)


def test_evaluate_uses_the_development_window_net_of_financing_and_stress_for_t8(tmp_path):
    good = pd.concat([_trades("A", D.OLD[0], D.OLD[1], 300, -0.5),                               # old years: not in the choice
                      _trades("A", D.DEV[0], D.DEV[1], 600, _alt(600, 1.7, -0.5), fin=0.1)])      # net mean 0.5
    stress_ok = _trades("A", D.DEV[0], D.DEV[1], 600, _alt(600, 1.5, -0.6))
    stress_bad = _trades("A", D.DEV[0], D.DEV[1], 600, _alt(600, 1.0, -0.95))
    b = D.read_trades(_write(good, tmp_path / "b.csv.gz"))
    r = D.evaluate(b, D.read_trades(_write(stress_ok, tmp_path / "s.csv.gz")), "A")
    assert r["dev_trades"] == 600 and r["dev_mean_r"] == pytest.approx(0.5)
    assert r["T8"] and r["passes"] is True
    r2 = D.evaluate(b, D.read_trades(_write(stress_bad, tmp_path / "s2.csv.gz")), "A")
    assert not r2["T8"] and r2["passes"] is False and D.failed(r2) == "T8"
    o = D.old_totals(b, "A")
    assert o["old_trades"] == 300 and o["old_mean_r"] == pytest.approx(-0.5)


def test_too_few_trades_fail_and_a_unit_without_trades_does_not_crash(tmp_path):
    few = _trades("A", D.DEV[0], D.DEV[1], 200, _alt(200, 1.7, -0.5))
    b = D.read_trades(_write(few, tmp_path / "b.csv.gz"))
    r = D.evaluate(b, b, "A")
    assert r["passes"] is False and D.failed(r).startswith("trades 200 < 450")
    z = D.evaluate(b, b, "Z")
    assert z["dev_trades"] == 0 and z["passes"] is False


def test_choice_takes_the_best_weekly_score_among_passing_variants_only():
    rows = pd.DataFrame({"variant": [1, 2, 3, 4], "passes": [False, True, True, True], "dev_weekly_t": [9.0, 3.0, 4.0, 4.0]})
    c = D.choose(rows)
    assert list(c["chosen"]) == [False, False, True, False]            # 9.0 does not pass; tie 4.0 goes to the lower variant
    none = D.choose(rows.assign(passes=False))
    assert not none["chosen"].any()


def test_v1_must_equal_the_recent1_trades():
    uid = D.BASE_ID
    base = _trades(uid, D.DEV[0], D.DEV[1], 50, _alt(50, 1.0, -0.4), fin=0.05)
    base["net"] = base["r_after_commission"] - base["financing_r"]
    rec = {"names": np.array([uid], dtype=object), "u": np.zeros(50, np.int32), "te": base["t_entry"].to_numpy(np.int64),
           "tx": base["t_exit"].to_numpy(np.int64), "net": base["net"].to_numpy(float)}
    assert D.same_as_recent1(base, rec)
    rec2 = dict(rec, net=rec["net"] + np.r_[np.zeros(49), 0.01])
    assert not D.same_as_recent1(base, rec2)


def test_account_metrics_window_parameter_matches_the_default_on_check():
    te = np.array([R.CHECK[0] + k * 5 * DAY for k in range(60)], np.int64)
    net = _alt(60, 1.2, -0.5)
    a = R.account_metrics(te, te + DAY, net)
    b = R.account_metrics(te, te + DAY, net, R.CHECK)
    assert a == b
