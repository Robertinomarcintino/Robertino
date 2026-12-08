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


# ---------------------------------------------------------------------------------------------------------------------------------------------------- round six R3: part E (break-even, trail_band, r_multiple, the frames)
def frame_exit_rule(fid):
    """The normalised exit rule of a unit in frame ``fid`` (frames.apply_frame on a fixture unit that has an own exit mark and a state exit, so that the ONLY frames have something to drop)."""
    from research.p3_exact import frames as FR
    from research.p3_exact import units as U
    from test_p3_exact_round2 import fixture_unit
    d = fixture_unit().to_dict()
    d["exit"] = {"own_exits": [{"comp": "f", "key": "long", "closes": "short"}], "state_exits": []}
    d = FR.apply_frame(d, fid, band_warmup=lambda ind: 10, lines={ind: ("up", "dn") for ind in FR.TRAILING})
    return U.Unit.from_dict(d).exit


def frame_case(seed, ex, n=450):
    ns = audit_ns()
    o, h, l, c, sp, r = bars(seed, n)
    atr = np.full(n, 1.2) + r.random(n) * 0.4
    warm = 25
    lo = r.random(n) < 0.07
    sh = r.random(n) < 0.07
    lo[: warm + 1] = False
    sh[: warm + 1] = False
    xo_l = r.random(n) < 0.03
    xo_s = r.random(n) < 0.03
    if not ex["own_exits"] and not ex["state_exits"]:
        xo_l = xo_s = np.zeros(n, bool)                                  # ONLY frames drop the own exit marks
    xo_l[: warm + 1] = False
    xo_s[: warm + 1] = False
    spc = np.roll(sp, -1)
    okc = r.random(n) > 0.05
    okp = r.random(n) > 0.05
    st, tg = ex["stop"], ex["target"]
    mode = st["mode"]
    stl = sts = None
    if mode == "trail_band":                                             # a line near the price: some candles on the wrong side of the close, some undefined, so that every branch of the rule is used
        stl = c - 1.0 + r.normal(0, 1.2, n)
        sts = c + 1.0 + r.normal(0, 1.2, n)
        stl[r.random(n) < 0.05] = np.nan
        sts[r.random(n) < 0.05] = np.nan
    mult = float((st["init"] if mode == "trail_band" else st).get("mult", 1.5))
    kr = K.run(o, h, l, c, sp, okp, atr, lo, sh, xo_l, xo_s, fill_at="signal_close", sp_close=spc, ok_close=okc, opposite_exits=ex["opposite_exits"], stop_mode=mode, stop_mult=mult,
               trigger_r=float(st.get("trigger_r", 1.0)), target_r=float(tg.get("r", 0.0)), target_mode=tg["mode"], stop_long=stl, stop_short=sts)
    nt = defaultdict(int)
    mine = ns["walk"](n, o.tolist(), h.tolist(), l.tolist(), c.tolist(), sp.tolist(), spc.tolist(), okc.tolist(), atr.tolist(), lo.tolist(), sh.tolist(), xo_l.tolist(), xo_s.tolist(), warm, ex,
                      None if stl is None else stl.tolist(), None if sts is None else sts.tolist(), None, None, nt, okp.tolist(), None, None, None)
    return kr, mine


def test_audit_loop_covers_the_stop_modes_and_targets_of_part_e_and_the_45_frames_against_the_kernel():
    from research.p3_exact import frames as FR
    seen = {"breakeven": 0, "trail_band": 0, "r_multiple": 0, "trailing_stop": 0, "target": 0}
    ids = list(FR.ALL_FRAMES)
    assert len([f for f in ids if f in FR.FRAMES]) == 45
    for fid in ids:
        ex = frame_exit_rule(fid)
        total = 0
        for seed in range(6):
            kr, mine = frame_case(seed, ex)
            assert len(mine) == len(kr["r"]), (fid, seed, len(mine), len(kr["r"]))
            for i, m in enumerate(mine):
                sig, side, kx, fill, dist, px, reason = m
                assert (sig, side, kx) == (int(kr["sig_i"][i]), int(kr["side"][i]), int(kr["ix"][i])), (fid, seed, i, m)
                assert reason == K.REASONS[int(kr["reason"][i])], (fid, seed, i, m, K.REASONS[int(kr["reason"][i])])
                assert fill == pytest.approx(kr["fill"][i]) and dist == pytest.approx(kr["dist"][i]) and px == pytest.approx(kr["exit_px"][i]), (fid, seed, i)
                seen["trailing_stop"] += reason == "trailing_stop"
                seen["target"] += reason == "target"
            total += len(mine)
        assert total > 6, fid
        seen[ex["stop"]["mode"]] = seen.get(ex["stop"]["mode"], 0) + 1
        seen["r_multiple"] += ex["target"]["mode"] == "r_multiple"
    assert seen["breakeven"] == 3 and seen["trail_band"] == 36 and seen["r_multiple"] == 24                      # 3 stops x 2 targets + 9 bands x 2 targets
    assert seen["trailing_stop"] > 20 and seen["target"] > 20                  # the comparison used the moved stop and the target many times


def test_audit_break_even_trail_band_and_r_multiple_hand_worked():
    """Long, fill 100.0 (spread of the close 0), R = 2.0 (ATR 2 x 1.0). Break-even: candle 5 reaches 102.0 (high) -> stop = 100.0 from candle 6; candle 6 low 99.9 stops at 100.0, reason trailing_stop, R = 0.
    r_multiple 2: target 104.0. trail_band: the line of candle 4 (99.0, below the close 100.5, better than 98.0) is the stop from candle 5."""
    ns = audit_ns()
    n = 12
    o = [100.0] * n
    h = [100.1] * n
    l = [99.9] * n
    c = [100.0] * n
    sp = [0.0] * n
    okc = [True] * n
    atr = [2.0] * n
    lo = [False] * n
    lo[2] = True
    z = [False] * n
    base = {"sides": "both", "opposite_exits": True, "max_bars": 0}

    def go(ex, o_=o, h_=h, l_=l, c_=c, stl=None):
        return ns["walk"](n, o_, h_, l_, c_, sp, sp, okc, atr, lo, z, z, z, 0, {**base, **ex}, stl, stl, None, None, defaultdict(int), okc, None, None, None)

    h2 = list(h)
    h2[5] = 102.0
    l2 = list(l)
    l2[6] = 99.0
    o2 = list(o)
    o2[6] = 100.3                                                        # opens above the new stop (an open at or below it would be a gap stop)
    r = go({"stop": {"mode": "breakeven", "atr_len": 14, "mult": 1.0, "trigger_r": 1.0}, "target": {"mode": "none"}}, o_=o2, h_=h2, l_=l2)
    assert r == [(2, 1, 6, 100.0, 2.0, 100.0, "trailing_stop")]
    l3 = list(l)
    l3[5] = 97.9                                                         # the same candle reaches 102.0 AND 97.9: the first stop 98.0 is hit on that candle, the move to the fill price is for later candles only
    h3 = list(h)
    h3[5] = 102.0
    r = go({"stop": {"mode": "breakeven", "atr_len": 14, "mult": 1.0, "trigger_r": 1.0}, "target": {"mode": "none"}}, h_=h3, l_=l3)
    assert r == [(2, 1, 5, 100.0, 2.0, 98.0, "stop")]
    h4 = list(h)
    h4[8] = 104.5
    r = go({"stop": {"mode": "atr", "atr_len": 14, "mult": 1.0}, "target": {"mode": "r_multiple", "r": 2.0}}, h_=h4)
    assert r == [(2, 1, 8, 100.0, 2.0, 104.0, "target")]
    line = [float("nan")] * n
    line[4] = 99.0
    c4 = list(c)
    c4[4] = 100.5
    l4 = list(l)
    l4[7] = 98.9
    r = go({"stop": {"mode": "trail_band", "init": {"atr_len": 14, "mult": 1.0}, "comp": "t", "long_key": "up", "short_key": "dn"}, "target": {"mode": "none"}}, c_=c4, l_=l4, stl=line)
    assert r == [(2, 1, 7, 100.0, 2.0, 99.0, "trailing_stop")]
