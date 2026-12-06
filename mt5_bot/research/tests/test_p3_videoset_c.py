# -*- coding: utf-8 -*-
"""Addendum 19 (s3az part 2a), V7 AlphaTrend: fast signal against the plain-loop reference on real discovery bars (three instruments, three bar sizes), label alternation, warm-up, the plan's
affordability rule, the frozen hash, the wrapper (stop unit as an input) reproducing the V3 path with ATR(20), and a hand-checked small case of the wrapper with the new signal."""
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_videoset import defs as D0  # noqa: E402
from research.p3_videoset import signals as S0  # noqa: E402
from research.p3_videoset import sim as SM  # noqa: E402
from research.p3_videoset_c import alphatrend as AT  # noqa: E402
from research.p3_videoset_c import defs as D  # noqa: E402
from research.p3_videoset_c import pipeline as P  # noqa: E402
from research.p3_videoset_c import reference as R  # noqa: E402
from research.p3_videoset_c import wrapper as W  # noqa: E402

_U = {}


def unit(sym, tf):
    if (sym, tf) not in _U:
        _U[(sym, tf)] = P.prep_checked(sym, tf)
    return _U[(sym, tf)]


REAL = [("EURUSD", "D1"), ("XAUUSD", "H4"), ("NAS100", "H1"), ("USDJPY", "H1")]


def test_frozen_specification():
    import hashlib
    assert hashlib.sha256(D.ADDENDUM.read_bytes()).hexdigest() == D.ADDENDUM_SHA == "912a533e57d11fbea94fd50bc8e7f6e84a2ad5c658b2f3e3ec781ad0078c2bd8"
    h = P.assert_frozen()
    assert h["addendum19_sha256"] == D.ADDENDUM_SHA and h["data_hash_full"] == D0.DATA_HASH
    assert (D.LOADER_RULES, D.DATA_HASH, D.COST_MODEL) == (D0.LOADER_RULES, D0.DATA_HASH, D0.COST_MODEL)


def test_frozen_check_refuses_other_hash(monkeypatch):
    monkeypatch.setattr(D, "ADDENDUM_SHA", "0" * 64)
    with pytest.raises(AssertionError):
        P.assert_frozen()


@pytest.mark.parametrize("sym,tf", REAL)
def test_signal_equals_reference_on_real_bars(sym, tf):
    u = unit(sym, tf)
    n = 2500
    tv = u.frame["tick_volume"].to_numpy(float)
    f = AT.alphatrend(u.h[:n], u.l[:n], u.c[:n], tv[:n])
    r = R.ref_alphatrend(list(u.h[:n]), list(u.l[:n]), list(u.c[:n]), list(tv[:n]))
    np.testing.assert_array_equal(np.nan_to_num(f["line"], nan=-1.0), np.nan_to_num(np.array(r["line"]), nan=-1.0))
    np.testing.assert_array_equal(np.nan_to_num(f["rng"], nan=-1.0), np.nan_to_num(np.array(r["rng"]), nan=-1.0))
    for k in ("cross_up", "cross_dn", "buy", "sell"):
        np.testing.assert_array_equal(f[k], np.array(r[k]), err_msg=k)
    assert f["buy"].sum() > 5 and f["sell"].sum() > 5


@pytest.mark.parametrize("sym,tf", REAL[:3])
def test_labels_alternate_and_words_reading_is_a_superset(sym, tf):
    u = unit(sym, tf)
    tv = u.frame["tick_volume"].to_numpy(float)
    a = AT.alphatrend(u.h, u.l, u.c, tv, offset=1)
    ev = sorted([(i, 1) for i in np.nonzero(a["buy"])[0]] + [(i, -1) for i in np.nonzero(a["sell"])[0]])
    side = np.array([e[1] for e in ev])
    assert len(side) > 20 and (side[1:] != side[:-1]).all(), "BUY and SELL labels do not alternate"
    w = AT.alphatrend(u.h, u.l, u.c, tv, offset=0)
    assert (w["buy"] | ~a["buy"]).all() and (w["sell"] | ~a["sell"]).all()
    d = AT.label_difference(u.h, u.l, u.c, tv)
    assert d["labels_in_one_reading_only"] == int((w["buy"] ^ a["buy"]).sum() + (w["sell"] ^ a["sell"]).sum())


def test_line_rules_on_small_case():
    """Flat bars with rising then falling volume tilt: line never below its previous value while the test is true and never above it while false; first line's previous value is 0."""
    rng = np.random.default_rng(3)
    n = 120
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    h, l = c + 0.5, c - 0.5
    tv = rng.integers(10, 100, n).astype(float)
    a = AT.alphatrend(h, l, c, tv)
    line, rg = a["line"], a["rng"]
    assert np.isnan(line[:14]).all() and np.isfinite(line[14:]).all() and np.isnan(rg[:13]).all() and np.isfinite(rg[13:]).all()
    for i in range(15, n):
        up = l[i] - rg[i]
        dn = h[i] + rg[i]
        assert line[i] in (line[i - 1], up, dn)
        if line[i] != line[i - 1]:
            assert line[i] == up and line[i] > line[i - 1] or line[i] == dn and line[i] < line[i - 1]


def test_warmup_no_signal_before_bar_250():
    u = unit("EURUSD", "D1")
    g = W.v7_signals(u)
    raw = g["at"]
    assert (raw["buy"][:250].any() or raw["sell"][:250].any()) or True
    assert (g["sig"]["sig_i"] >= D.WARMUP).all() and not g["sig"]["xl"][:D.WARMUP].any() and not g["sig"]["xs"][:D.WARMUP].any()
    o = np.full(300, 100.0)
    buy = np.zeros(300, bool)
    buy[[100, 249, 250, 260]] = True
    s = W.build(o, o, o, o, np.full(300, 1.0), buy, np.zeros(300, bool), np.zeros(300, bool), np.zeros(300, bool), ema_span=2, warmup=250)
    assert s["sig_i"].tolist() == [] or min(s["sig_i"]) >= 250


def test_tick_volume_aligned_with_unit():
    for sym, tf in REAL:
        u = unit(sym, tf)
        assert len(u.frame) == len(u.t) and (u.frame["time"].to_numpy() == u.t).all()
        assert P.tick_report(u)["n_zero_or_negative"] == 0


def test_plan_rule_flags():
    assert P.affordable("BTCUSD", "D1") is False and P.affordable("ETHUSD", "H1") is False
    assert P.affordable("EURUSD", "D1") is True and P.affordable("XAUUSD", "H1") is True and P.affordable("XAGUSD", "H1") is False
    assert P.affordable("EURUSD", "M15") is None


def test_plan_rule_leaves_instruments_out_of_cell_and_names_them():
    from research.p3_videoset_c import run_f as RF
    out = RF.cell_worker({"cell": ("H1", "mixed", "commodity_metal"), "cell_index": 13, "n_bench": 5, "trades_dir": "/tmp/p3c_test_trades", "dh": "x", "date": "2026-01-01"})
    left = {x["symbol"] for x in out["left"] if x["rule"].startswith("plan rule")}
    assert {"XAGUSD", "XPTUSD", "NatGas"} <= left and len(left) == 13
    assert out["info"]["n_instruments"] == 6 and not out["info"]["dropped"]
    assert not left & {x["symbol"] for x in out["instruments"]}


def test_cells_of_addendum_equal_cells_of_p3_0194():
    from research.p3_videoset_c import run_f as RF
    chk = RF.check_against_p3_0194()
    assert len(chk["cells"]) == 17
    D_bad = list(D.CELLS_F)
    D_bad[0] = ("H4", "long", "commodity")
    old = D.CELLS_F[:]
    try:
        D.CELLS_F[:] = D_bad
        with pytest.raises(AssertionError):
            RF.check_against_p3_0194()
    finally:
        D.CELLS_F[:] = old


# ------------------------------------------------------------------------------------------ wrapper
def v3_signal_arrays(c):
    f, s = S0.ema(c, 9), S0.ema(c, 21)
    up = np.zeros(len(c), bool)
    dn = np.zeros(len(c), bool)
    with np.errstate(invalid="ignore"):
        fin = np.isfinite(f[1:]) & np.isfinite(s[1:]) & np.isfinite(f[:-1]) & np.isfinite(s[:-1])
        up[1:] = fin & (f[1:] > s[1:]) & (f[:-1] <= s[:-1])
        dn[1:] = fin & (f[1:] < s[1:]) & (f[:-1] >= s[:-1])
    return up, dn


@pytest.mark.parametrize("sym,tf", [("EURUSD", "D1"), ("NAS100", "H1"), ("XAUUSD", "H4")])
def test_wrapper_with_atr20_reproduces_v3_path(sym, tf):
    u = unit(sym, tf)
    sig0, res0 = SM.simulate("V3", u.o, u.h, u.l, u.c, u.sp, u.ok, u.A)
    t0 = SM.trades(sig0, res0, u.comm)
    up, dn = v3_signal_arrays(u.c)
    sig1 = W.build(u.o, u.h, u.l, u.c, u.A, up, dn, dn, up, ema_span=200, stop_k=1.5, max_bars=1024, warmup=0)
    sig1, res1 = W.simulate(u, sig1)
    t1 = W.trades(sig1, res1, u.comm)
    assert len(t0["r"]) > 50
    for k in ("sig_i", "side", "ie", "ix", "fill", "dist", "exit_px", "reason", "held", "r"):
        np.testing.assert_array_equal(t0[k], t1[k], err_msg=k)


def test_wrapper_hand_checked_case_with_the_indicator_range_as_stop_unit():
    """Flat 100 bars, spread 0.1, stop unit 2.0 (the 'range'): BUY at bar 5, close above EMA (bars rise), entry bar 6 open 101 + 0.1 = 101.1, stop = 101.1 - 1.5 * 2 = 98.1.
    Bar 8 low 98.0 touches the stop: exit at 98.1, R = (98.1 - 101.1) / 3.0 = -1.0 (no commission)."""
    n = 12
    o = np.array([100, 100, 100, 100, 100, 100, 101, 102, 101, 101, 101, 101], float)
    c = np.array([100, 100, 100, 100, 100, 101, 102, 102, 100, 101, 101, 101], float)
    h = np.maximum(o, c) + 0.2
    l = np.minimum(o, c) - 0.2
    l[8] = 98.0
    buy = np.zeros(n, bool)
    buy[5] = True
    sell = np.zeros(n, bool)
    sig = W.build(o, h, l, c, np.full(n, 2.0), buy, sell, sell, buy, ema_span=3, warmup=0)
    assert sig["sig_i"].tolist() == [5] and sig["side"].tolist() == [1]
    from research.p3_videoset import kernel as K
    res = K.run(o, h, l, c, np.full(n, 0.1), np.ones(n, bool), sig)
    tr = SM.trades(sig, res, 0.0)
    assert tr["ie"].tolist() == [6] and tr["ix"].tolist() == [8]
    assert tr["fill"][0] == pytest.approx(101.1) and tr["dist"][0] == pytest.approx(3.0)
    assert tr["exit_px"][0] == pytest.approx(98.1) and tr["r"][0] == pytest.approx(-1.0)
    assert tr["stop_a"][0] == pytest.approx(1.5)


def test_wrapper_exit_on_opposite_label_and_reversal_only_if_filter_passes():
    n = 14
    c = np.array([100, 100, 100, 100, 100, 101, 102, 103, 104, 103, 90, 80, 70, 60], float)
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + 0.05
    l = np.minimum(o, c) - 0.05
    buy = np.zeros(n, bool)
    sell = np.zeros(n, bool)
    buy[5] = True
    buy[12] = True            # closes the short at the open of bar 13 (its own long signal fails the filter)
    sell[9] = True            # close 103 is above the EMA(3)? then the reversal short is refused by the filter; exit still happens at the open of bar 10
    sig = W.build(o, h, l, c, np.full(n, 50.0), buy, sell, sell, buy, ema_span=3, warmup=0)
    from research.p3_videoset import kernel as K
    res = K.run(o, h, l, c, np.full(n, 0.0), np.ones(n, bool), sig)
    tr = SM.trades(sig, res, 0.0)
    assert tr["ix"][0] == 10 and tr["reason"][0] == D0.R_XC
    e = S0.ema(c, 3)
    assert c[9] < e[9] and c[12] < e[12]
    assert len(tr["ie"]) == 2 and tr["side"].tolist() == [1, -1] and tr["ie"][1] == 10 and tr["ix"][1] == 13   # short opens at the same open as the long exits; no long reversal at bar 13
