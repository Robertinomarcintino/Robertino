# -*- coding: utf-8 -*-
"""s3ab: financing treatments of the pair tests (research/p3_pairs/financing_pct.py)."""
import dataclasses
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_pairs import financing_pct as FP  # noqa: E402
from research.p3_portfolio import universe as UV  # noqa: E402
from sim import specs as SP  # noqa: E402


def spec(name, mode, lo, sh, **kw):
    return SP.SymbolSpec(name=name, contract_size=kw.get("cs", 100.0), point=kw.get("point", 0.01), swap_mode=mode, swap_long=lo, swap_short=sh, swap_ratios=(0.0, 1.0, 1.0, 3.0, 1.0, 1.0, 0.0))


def test_table_is_the_old_spec_and_none_is_zero():
    s = spec("XAUUSD", 1, -69.55, 24.67)
    assert FP.fp_spec(s, "table") is s
    z = FP.fp_spec(s, "none")
    assert (z.swap_long, z.swap_short, z.swap_mode) == (0.0, 0.0, 1) and s.swap_long == -69.55
    assert SP.swap_amount(z, 1, 1.0, 1.0, 1800.0) == 0.0


def test_pct_metal_uses_night_fraction_of_the_price_of_the_day():
    s = spec("XAUUSD", 1, -69.55, 24.67)
    p = FP.fp_spec(s, "pct")
    assert p.swap_mode == 5
    # holding-cost sheet: XAUUSD hold_long_week_pct 0.27529 over 7 weighted nights -> fraction per night
    f = 0.275290 / 100.0 / 7.0
    amt = SP.swap_amount(p, 1, 2.0, 1.0, 1000.0, 1000.0)             # 2 lots x 100 oz at price 1000, one weighted night
    assert amt == pytest.approx(-f * 2.0 * 100.0 * 1000.0, rel=1e-3)
    assert SP.swap_amount(p, 1, 2.0, 3.0, 2000.0, 1000.0) == pytest.approx(-3.0 * f * 2.0 * 100.0 * 2000.0, rel=1e-3)     # triple night, price of the day
    sh = SP.swap_amount(p, -1, 1.0, 1.0, 1000.0, 1000.0)
    assert sh > 0                                                    # gold short earns in the sheet (hold_short_week_pct < 0)


def test_pct_equals_table_for_indices():
    s = spec("US500", 5, -6.43, 1.43, cs=1.0, point=0.1)
    p = FP.fp_spec(s, "pct")
    for d in (1, -1):
        assert SP.swap_amount(p, d, 1.0, 3.0, 5000.0, 4000.0) == pytest.approx(SP.swap_amount(s, d, 1.0, 3.0, 5000.0, 4000.0), rel=1e-6)


def test_missing_sheet_row_raises():
    with pytest.raises(KeyError):
        FP.fp_spec(spec("NOSUCH", 1, -1.0, 1.0), "pct")


def test_context_restores_old_behaviour():
    orig = UV.instruments
    with FP.treatment("pct"):
        assert UV.instruments is not orig
    assert UV.instruments is orig
    with pytest.raises(RuntimeError):
        with FP.treatment("none"):
            raise RuntimeError
    assert UV.instruments is orig


def _real():
    from research.p3_pairs import accounts as ACC
    from research.p3_pairs import pairs_def as P
    try:
        units, specs, conv, left, track_of, d051 = P.build_units()
    except Exception as e:      # noqa: BLE001
        pytest.skip("data not available: %s" % e)
    ok, _ = P.usable_pairs(units)
    pairs = [p for p in ok if p[0] == "metals"]
    return ACC, units, specs, conv, track_of, pairs, ACC.definition_universe(units, specs, conv, pairs, track_of, "t")


@pytest.mark.parametrize("tr", ["table", "pct"])
def test_event_level_financing_matches_the_simulator_ticket_by_ticket(tr):
    ACC, units, specs, conv, track_of, pairs, Un = _real()
    with FP.treatment(tr):
        fig, res, bk, ev = ACC.run_definition(Un, pairs, 60)
    t = res.tickets
    assert len(t) > 20
    U = {u.symbol: u for u in Un.units}
    from research.p3_pairs import part1 as P1
    worst = 0.0
    for _, r in t.iterrows():
        u, sp = U[r["symbol"]], FP.fp_spec(Un.specs[r["symbol"]], tr)
        bo, bx = int(np.searchsorted(u.t, r["entry_time"])), int(np.searchsorted(u.t, r["exit_time"]))
        pe = float(u.o[bo])
        lots0 = P1.REF / (pe * sp.contract_size * P1.conv_rate(conv, sp, u.t[bo]))
        f = FP.fin_leg(u, sp, conv, int(r["direction"]), bo, bx) * P1.REF / lots0 * r["lots"]
        worst = max(worst, abs(-f - r["swap"]))
    assert worst < 1e-6


def test_table_treatment_reproduces_the_logged_run_and_pct_changes_only_metals():
    ACC, units, specs, conv, track_of, pairs, Un = _real()
    with FP.treatment("table"):
        a = ACC.run_definition(Un, pairs, 60)[0]
    assert a["A_t"] == pytest.approx(-1.60545, abs=1e-5) and a["financing_usd"] == pytest.approx(811.142, abs=1e-2)     # P3-0095 S3R-n60-metals
    ind = [p for p in __import__("research.p3_pairs.pairs_def", fromlist=["x"]).usable_pairs(units)[0] if p[0] == "indices"]
    Ui = ACC.definition_universe(units, specs, conv, ind, track_of, "i")
    with FP.treatment("table"):
        x = ACC.run_definition(Ui, ind, 60)[0]
    with FP.treatment("pct"):
        y = ACC.run_definition(Ui, ind, 60)[0]
    assert x["A_t"] == pytest.approx(y["A_t"], abs=1e-9) and x["financing_usd"] == pytest.approx(y["financing_usd"], abs=1e-6)
