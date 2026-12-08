# -*- coding: utf-8 -*-
"""Round five: the lead's second simulation (research/p3_exact_audit/audit_part2_resim.py) learned the pullback entry and the structure exit as its OWN plain loop. This test cuts the loop functions out of the
script's text (the script itself reads the command line when imported) and compares them with the kernel trade by trade on random candles, for every entry mode, the structure exit, both ways of the opposite signal,
the entry-hour test and the spread. The two codes were written separately: a disagreement is a bug in one of them."""
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_exact import kernel as K  # noqa: E402
from research.p3_exact import structure as STR  # noqa: E402

SRC = (MT5 / "research" / "p3_exact_audit" / "audit_part2_resim.py").read_text(encoding="utf-8")


def audit_ns():
    seg = SRC[SRC.index("def fin(x):"):SRC.index("def near(")]
    ns = {"np": np}
    exec(seg, ns)                                                      # noqa: S102 - the audit's own functions, read from the repository
    return ns


def bars(seed, n=400):
    r = np.random.default_rng(seed)
    c = 100 + np.cumsum(r.normal(0, 0.6, n))
    o = np.concatenate([[100.0], c[:-1]]) + r.normal(0, 0.15, n)
    h = np.maximum(o, c) + r.random(n) * 0.5
    l = np.minimum(o, c) - r.random(n) * 0.5
    sp = r.choice([0.0, 0.1, 0.2], n)
    return o, h, l, c, sp, r


def one(seed, em, L, opp, side_mode="both", ownx=False):
    ns = audit_ns()
    o, h, l, c, sp, r = bars(seed)
    n = len(o)
    atr = np.full(n, 1.2) + r.random(n) * 0.3
    warm = 20
    lo = (r.random(n) < 0.06)
    sh = (r.random(n) < 0.06)
    lo[: warm + 1] = False
    sh[: warm + 1] = False
    spc = np.roll(sp, -1)
    okc = r.random(n) > 0.1
    okp = r.random(n) > 0.1
    ex = {"sides": side_mode, "opposite_exits": opp, "stop": {"mode": "atr", "atr_len": 14, "mult": 1.5}, "target": {"mode": "none"}, "max_bars": 0}
    qfl = qfs = None
    xq_l = xq_s = None
    if L:
        xq_l, xq_s = STR.exit_arrays(l, h, c, L)
        qfl, qfs = ns["swing_exit_flags"](h.tolist(), l.tolist(), c.tolist(), L)
        assert qfl == xq_l.tolist() and qfs == xq_s.tolist()           # the two swing codes agree
    z = np.zeros(n, bool)
    xo_l, xo_s = (r.random(n) < 0.05, r.random(n) < 0.05) if ownx else (z, z)         # R4: own exit marks (a state leaving the side, B's opposite mark in a pair) of random candles
    if ownx:
        xo_l, xo_s = xo_l.copy(), xo_s.copy()
        xo_l[: warm + 1] = False
        xo_s[: warm + 1] = False
    kw = {}
    if em:
        kw = dict(pb_mode=em["trigger"], pb_level=em["level"], pb_wait=em["wait"])
    kr = K.run(o, h, l, c, sp, okp, atr, lo, sh, xo_l, xo_s, fill_at="signal_close", stop_mult=1.5, sp_close=spc, ok_close=okc, opposite_exits=opp, allow_long=side_mode in ("both", "long"),
               allow_short=side_mode in ("both", "short"), xq_long=xq_l, xq_short=xq_s, **kw)
    nt = defaultdict(int)
    ns["PB_COUNT"].update({k: 0 for k in ns["PB_COUNT"]})
    ns["not_taken_"] = nt
    mine = ns["walk"](n, o.tolist(), h.tolist(), l.tolist(), c.tolist(), sp.tolist(), spc.tolist(), okc.tolist(), atr.tolist(), lo.tolist(), sh.tolist(), xo_l.tolist(), xo_s.tolist(), warm, ex, None, None, None, None, nt,
                      okp.tolist(), em, qfl, qfs)
    return kr, mine, ns["PB_COUNT"], nt


@pytest.mark.parametrize("em", [None, {"level": 0.5, "wait": 5, "trigger": "close_back"}, {"level": 0.3, "wait": 3, "trigger": "close_back"}, {"level": 0.5, "wait": 5, "trigger": "touch"},
                                {"level": 1.0, "wait": 1, "trigger": "touch"}, {"level": 0.7, "wait": 8, "trigger": "close_back"}])
@pytest.mark.parametrize("L,opp,sides,ownx", [(0, True, "both", False), (3, True, "both", False), (3, False, "both", True), (0, False, "long", True), (4, True, "short", False), (0, True, "both", True)])
def test_audit_loop_and_kernel_give_the_same_trades(em, L, opp, sides, ownx):
    total = 0
    for seed in range(8):
        kr, mine, pbc, nt = one(seed, em, L, opp, sides, ownx)
        assert len(mine) == len(kr["r"]), (seed, len(mine), len(kr["r"]))
        for i, m in enumerate(mine):
            sig, side, kx, fill, dist, px, reason = m
            assert (sig, side, kx) == (int(kr["sig_i"][i]), int(kr["side"][i]), int(kr["ix"][i])), (seed, i, m)
            assert reason == K.REASONS[int(kr["reason"][i])], (seed, i, m, K.REASONS[int(kr["reason"][i])])
            assert fill == pytest.approx(kr["fill"][i]) and dist == pytest.approx(kr["dist"][i]) and px == pytest.approx(kr["exit_px"][i]), (seed, i)
        total += len(mine)
        if em:
            s = kr["skips"]
            assert pbc["waits started"] == s["pullback_waits_started"] and pbc["missed"] == s["pullback_missed"] and pbc["cancelled"] == s["pullback_cancelled"]
            assert pbc["restarted"] == s["pullback_restarted"] and pbc["open at the end of the data"] == s["pullback_wait_open_at_data_end"]
        assert nt["signal on the last candle of the data"] == kr["skips"]["no_entry_bar_signal_on_last_bar"], seed
    assert total > 8                                                    # the comparison is not empty


# ---------------------------------------------------------------------------------------------------------------------------------------------------- round six: R4 / R5 hand-made cases through both codes
def _both(b, long_idx, xo_l=(), mode="close_back", w=5, warm=2):
    from collections import defaultdict as dd
    from test_p3_exact_mechanics import ev
    ns = audit_ns()
    n = len(b["o"])
    spc = np.roll(np.asarray(b["sp"], np.float64), -1)
    okc = np.ones(n, bool)
    em = {"level": 0.5, "wait": w, "trigger": mode}
    ex = {"sides": "both", "opposite_exits": True, "stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}, "target": {"mode": "none"}, "max_bars": 0}
    kr = K.run(b["o"], b["h"], b["l"], b["c"], b["sp"], b["ok"], b["atr"], ev(n, *long_idx), ev(n), ev(n, *xo_l), ev(n), fill_at="signal_close", stop_mult=1.0, sp_close=spc, ok_close=okc, pb_mode=mode, pb_level=0.5, pb_wait=w)
    nt = dd(int)
    ns["PB_COUNT"].update({k: 0 for k in ns["PB_COUNT"]})
    lo = ev(n, *long_idx).tolist()
    mine = ns["walk"](n, b["o"].tolist(), b["h"].tolist(), b["l"].tolist(), b["c"].tolist(), b["sp"].tolist(), spc.tolist(), okc.tolist(), np.asarray(b["atr"], np.float64).tolist(), lo, [False] * n,
                      ev(n, *xo_l).tolist(), [False] * n, warm, ex, None, None, None, None, nt, b["ok"].tolist(), em, None, None)
    return kr, mine, ns["PB_COUNT"], nt


@pytest.mark.parametrize("mode", ["close_back", "touch"])
def test_audit_loop_agrees_with_the_kernel_on_the_hand_made_cancel_and_last_candle_cases(mode):
    from test_p3_exact_mechanics import FLAT, mk
    n16 = FLAT + [100.0] * 4
    sig = {"o": 101.0, "h": 102.0, "l": 100.0, "c": 101.5}
    away = {"o": 103.0, "h": 103.1, "l": 102.9, "c": 103.0}
    back = {"o": 101.5, "h": 101.6, "l": 100.9, "c": 101.2}
    cancelled = mk(n16, {3: sig, 4: away, 5: away, 6: back, 9: {"l": 90.0}})
    kr, mine, pbc, nt = _both(cancelled, [3], xo_l=[5], mode=mode)
    assert len(mine) == 0 and len(kr["r"]) == 0 and pbc["cancelled"] == kr["skips"]["pullback_cancelled"] == 1
    kr, mine, pbc, nt = _both(cancelled, [3], mode=mode)
    assert len(mine) == len(kr["r"]) == 1 and pbc["cancelled"] == 0
    lastbar = mk(n16, {13: sig, 14: away, 15: back})
    kr, mine, pbc, nt = _both(lastbar, [13], mode=mode)
    assert len(mine) == len(kr["r"]) == 0 and nt["signal on the last candle of the data"] == kr["skips"]["no_entry_bar_signal_on_last_bar"] == 1
