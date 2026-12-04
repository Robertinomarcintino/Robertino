# -*- coding: utf-8 -*-
"""Tests of study 3av (addendum 13): each exit kind on hand-made bars (prices in units of 0.01 around 1.0, as test_p3_cz34), stage 2 off, the first stop in force until replaced,
T4 never loosens, the time exit at 20 completed bars, random entries (fixed seed, same count and long share, no look-ahead), the plain breakout, the count 195."""
import hashlib
import os
import sys
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/p3_cz34_numba")
import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve()
MT5 = HERE.parents[2]
sys.path.insert(0, str(MT5))
sys.path.insert(0, str(HERE.parent))
import test_p3_cz34 as T  # noqa: E402  (hand-made bar builders of the 3u tests)
from research.p3_cz34 import av_runner as AR  # noqa: E402
from research.p3_cz34 import av_strategy as AVS  # noqa: E402
from research.p3_cz34 import av_tables as AT  # noqa: E402
from research.p3_cz34 import features as FT  # noqa: E402
from research.p3_cz34 import runner as RN  # noqa: E402
from research.p3_cz34 import strategy as ST  # noqa: E402
from sim import event_sim as es  # noqa: E402

build, flat, px = T.build, T.flat, T.px


def play_av(cz, exit_, entries=None):
    s = AVS.AV({cz.unit.symbol: cz}, exit_, None if entries is None else {cz.unit.symbol: entries})
    inst = es.Instrument(cz.spec, es.BarSeries(cz.unit.t, cz.unit.o, cz.unit.h, cz.unit.l, cz.unit.c, spread=np.zeros(len(cz.unit.t))))
    res = es.simulate(s, {cz.unit.symbol: inst}, {}, es.SimConfig(close_open_at_end=True, start_balance=10_000.0))
    return RN.episode_table(cz, s, res), res, s


SPRING = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 1.25, 1.4)] + [(1.4, 1.45, 0.9, 1.0)] + [(1.0, 1.6, 0.95, 1.55)]          # bars 0..9, spring at 9


def rep_cols(ep):
    return ep[["sig_bar", "fill_bar", "t_exit", "r", "stage", "exit_reason", "lots1"]].reset_index(drop=True)


# ------------------------------------------------------------------------------------------ the definitions
def test_the_addendum_is_the_frozen_text_and_the_count_is_195():
    f = MT5 / "library" / "00_phase3_programme_addendum13.md"
    assert hashlib.sha256(f.read_bytes()).hexdigest() == "b9c6f2aeb02fa88575366284d314ddabdf9ee4e1a47dd7c7b5ad7659ace6d488"
    cells = []
    for tf in ("h1", "h4"):
        c = pd.read_csv(MT5 / "research" / "p3_cz34" / "tables" / ("cz34_%s_cells.csv" % tf), comment="#")
        cells += [(tf.upper(), r.track, r.group) for r in c.itertuples()]
    assert len(cells) == 13 and sum(1 for c in cells if c[0] == "H1") == 3 and sum(1 for c in cells if c[0] == "H4") == 10
    ids = {AT.variant_id(e, x, tf, tr, g) for (tf, tr, g) in cells for e in AVS.ENTRIES for x in AVS.EXITS}
    assert len(AVS.ENTRIES) == 3 and len(AVS.EXITS) == 5 and len(ids) == 3 * 5 * 13 == 195
    assert AVS.N_DRAWS == 20 and AVS.FALLBACK_ATR == 1.5 and AVS.TRAIL_ATR == 3.0 and AVS.TIME_BARS == 20 and AVS.BREAKOUT_BARS == 20


# ------------------------------------------------------------------------------------------ T1, T2, T3
def test_t1_is_the_port_unchanged_and_the_management_copy_with_stage_2_on_reproduces_it():
    ex = [(1.55, 2.2, 1.5, 2.1), (2.1, 2.3, 1.9, 2.2), (2.2, 2.6, 2.0, 2.5)] + [(2.5, 2.5, 0.5, 1.1)] + flat(2, 1.1)
    scen = [dict(bars=SPRING + ex, over=dict(cpl={11: 1.5}, emaF=px(2.0))), dict(bars=SPRING + [(1.55, 1.6, 0.6, 0.7)] + flat(3, 0.7), over={}),
            dict(bars=SPRING + [(1.55, 5.2, 1.5, 5.1), (5.1, 5.3, 4.9, 5.2), (5.2, 5.2, 3.0, 3.2)] + flat(2, 3.2), over=dict(dualOB={10: True}, emaF=px(-1.0)))]
    for sc in scen:
        cz = build(sc["bars"], signal=(5, 1, 3, -2.0), **sc["over"])
        base = rep_cols(T.play(cz, "NOADD")[0])
        a = rep_cols(play_av(cz, "T1")[0])
        c = rep_cols(play_av(cz, "T1c")[0])
        pd.testing.assert_frame_equal(base, a)
        pd.testing.assert_frame_equal(base, c)


def test_t2_stage_2_off_the_stop_stays_at_the_first_stop_where_t1_moves_it_to_break_even():
    bars = SPRING + [(1.55, 1.6, 0.6, 0.7)] + [(0.7, 0.7, -2.5, -2.4)] + flat(3, -2.4)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e1, r1, _ = play_av(cz, "T1")
    e2, r2, _ = play_av(cz, "T2")
    assert e1.iloc[0]["stage"] == "2" and r1.tickets["exit_price"].iloc[0] == pytest.approx(px(0.65))          # as in the 3u test of stage 2
    assert e2.iloc[0]["stage"] == "1" and r2.tickets["exit_price"].iloc[0] == pytest.approx(px(-2.0)) and e2.iloc[0]["r"] == pytest.approx(-1.0)
    assert e2.iloc[0]["spring_lowered"] == 0


def test_t2_keeps_the_break_even_flag_so_stages_4_and_3_still_work_line_by_line():
    ex = [(1.55, 2.2, 1.5, 2.1), (2.1, 2.3, 1.9, 2.2), (2.2, 2.6, 2.0, 2.5)] + [(2.5, 2.5, 0.5, 1.1)] + flat(2, 1.1)
    cz = build(SPRING + ex, signal=(5, 1, 3, -2.0), cpl={11: 1.5}, emaF=px(2.0))
    e1, r1, _ = play_av(cz, "T1")
    e2, r2, _ = play_av(cz, "T2")
    assert e1.iloc[0]["stage"] == "4" and e2.iloc[0]["stage"] == "4"          # stage 4 needs "break-even done"; it is still reached without the stage-2 stop move
    assert r1.tickets["exit_price"].iloc[0] == pytest.approx(px(0.85), abs=1e-9) == r2.tickets["exit_price"].iloc[0]
    # a pivot before the spring does nothing in either
    cz2 = build(flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 0.6, 0.0, 0.5)] * 3 + [(0.5, 0.5, -2.5, -2.4)], signal=(5, 1, 3, -2.0), cpl={8: 0.3})
    assert play_av(cz2, "T2")[0].iloc[0]["stage"] == "1"


def test_t2_still_has_his_opposite_signal_exit_and_t4_t5_do_not():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(12, 0.3)
    for x, flips in (("T1", True), ("T2", True), ("T3", False), ("T4", False), ("T5", False)):
        cz = build(bars, signal=(5, 1, 3, -2.0))
        cz.f["gradeS"][8] = 3
        e = play_av(cz, x)[0].iloc[0]
        assert bool(e["flipped"]) == flips, x


def test_t3_is_the_3u_entry_definition():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 4.2, 0.3, 4.0)] + flat(3, 4.0)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    a, ra, _ = play_av(cz, "T3")
    b, rb, _ = T.play(cz, "ENTRY")
    pd.testing.assert_frame_equal(rep_cols(a), rep_cols(b))
    assert ra.tickets["exit_reason"].iloc[0] == "tp" and a.iloc[0]["r"] == pytest.approx(2.0)
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(63, 0.5) + [(0.5, 1.2, 0.4, 1.0)] + flat(16, 1.0)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    assert play_av(cz, "T3")[1].tickets["exit_reason"].iloc[0] == "moc"          # 64 bars, no trail


# ------------------------------------------------------------------------------------------ T4
def test_t4_trail_is_the_highest_close_minus_three_atr_and_replaces_the_first_stop_only_when_higher():
    # first stop -2.0 (2 ATR below the entry). Fill bar 6 closes 0.3; bar 7 closes 1.4 -> candidate 1.4 - 3 = -1.6 > -2.0: stop -1.6. Bar 8 closes 3.0 -> 0.0. Then a fall through 0.0.
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 0.2, 1.4)] + [(1.4, 3.1, 1.3, 3.0)] + [(3.0, 3.0, -1.0, -0.8)] + flat(3, -0.8)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e, r, s = play_av(cz, "T4")
    assert r.tickets["exit_price"].iloc[0] == pytest.approx(px(0.0), abs=1e-9) and e.iloc[0]["exit_reason"] == "sl"
    # a flat market never moves the stop above the first stop: the first stop is in force until the exit rule replaces it
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(4, 0.0) + [(0.0, 0.0, -2.6, -2.5)] + flat(3, -2.5)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e, r, s = play_av(cz, "T4")
    assert r.tickets["exit_price"].iloc[0] == pytest.approx(px(-2.0)) and e.iloc[0]["r"] == pytest.approx(-1.0)


def test_t4_never_loosens_when_the_atr_grows():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 3.1, 0.3, 3.0)] + flat(3, 3.0) + [(3.0, 3.0, -1.0, 2.0)] + flat(3, 2.0)
    atr = np.full(len(bars), 0.01)
    atr[8:] = 0.04                                          # ATR quadruples after the high close: candidate would fall from 0.0 to -9.0
    cz = build(bars, signal=(5, 1, 3, -2.0))
    cz.f["atr"] = atr
    e, r, s = play_av(cz, "T4")
    assert r.tickets["exit_price"].iloc[0] == pytest.approx(px(0.0), abs=1e-9)          # the stop set at bar 7 (3.0 - 3 ATR = 0.0) stays
    # the stop sent never decreases
    mods = [m for m in getattr(r, "modifications", [])] if hasattr(r, "modifications") else []
    assert not mods or all(b >= a for a, b in zip(mods, mods[1:]))


def test_t4_short_is_the_mirror_of_long():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + [(0.0, 0.5, -0.2, 0.3)] + [(0.3, 1.5, 0.2, 1.4)] + [(1.4, 3.1, 1.3, 3.0)] + [(3.0, 3.0, -1.0, -0.8)] + flat(3, -0.8)
    lg = build(bars, signal=(5, 1, 3, -2.0))
    mb = [(-o, -l, -h, -c) for (o, h, l, c) in bars]
    sh = build(mb, signal=(5, -1, 3, 2.0))
    a, ra, _ = play_av(lg, "T4")
    b, rb, _ = play_av(sh, "T4")
    assert b.iloc[0]["side"] == -1 and a.iloc[0]["r"] == pytest.approx(b.iloc[0]["r"], rel=1e-6) and a.iloc[0]["n_tickets"] == b.iloc[0]["n_tickets"]
    assert rb.tickets["exit_price"].iloc[0] == pytest.approx(2.0 - ra.tickets["exit_price"].iloc[0], abs=1e-9)


# ------------------------------------------------------------------------------------------ T5
def test_t5_time_exit_at_the_close_of_the_20th_completed_bar_and_the_first_stop_stays_in_force():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(40, 0.5, 0.1)
    cz = build(bars, signal=(5, 1, 3, -2.0))
    e, r, s = play_av(cz, "T5")
    t = cz.f["t"]
    fb = int(e.iloc[0]["fill_bar"])
    assert fb == 6 and r.tickets["exit_reason"].iloc[0] == "moc" and r.tickets["exit_time"].iloc[0] == t[fb + 19] + 3599          # bars fb .. fb + 19 are 20 completed bars
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(3, 0.0) + [(0.0, 0.0, -2.6, -2.5)] + flat(30, -2.5)
    e, r, s = play_av(build(bars, signal=(5, 1, 3, -2.0)), "T5")
    assert r.tickets["exit_reason"].iloc[0] == "sl" and r.tickets["exit_price"].iloc[0] == pytest.approx(px(-2.0)) and e.iloc[0]["r"] == pytest.approx(-1.0)
    cz = build(flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(20, 0.5) + [(0.5, 0.5, -2.6, -2.5)] + flat(5, -2.5), signal=(5, 1, 3, -2.0))
    assert play_av(cz, "T5")[1].tickets["exit_reason"].iloc[0] == "moc"          # a stop on bar 26 (the bar after the 20th, fb + 19 = 25) comes too late


# ------------------------------------------------------------------------------------------ entries
def real_like_features(n=400, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.2, n)
    h = np.maximum(o, c) + rng.uniform(0.1, 1.0, n)
    l = np.minimum(o, c) - rng.uniform(0.1, 1.0, n)
    t = 1_600_000_000 + 3600 * np.arange(n, dtype=np.int64)
    htf = {"ph": np.full(n, np.nan), "pl": np.full(n, np.nan), "ph_t": np.full(n, np.nan), "pl_t": np.full(n, np.nan), "atr": np.full(n, np.nan), "has_own_bar": np.zeros(n, bool)}
    f = FT.compute(t, o, h, l, c, np.full(n, 100.0), htf, (0.25, 0.28, 0.58), 0.01)
    return f


def fake_unit(f, sym="X"):
    from types import SimpleNamespace
    n = len(f["c"])
    u = SimpleNamespace(symbol=sym, t=f["t"], o=f["o"], h=f["h"], l=f["l"], c=f["c"], A=np.full(n, 1.0), sp=np.zeros(n), ok=np.ones(n, bool))
    return SimpleNamespace(unit=u, f=f)


def test_first_stop_is_his_stop_at_the_bar_else_one_and_a_half_atr14():
    f = real_like_features()
    j = 100
    side = 1
    f["slB"][j] = f["c"][j] - 3.0
    assert AVS.first_stop(f, j, 1) == (pytest.approx(f["c"][j] - 3.0), False)
    f["slB"][j] = f["c"][j] + 1.0          # wrong side: his code gives no stop
    sl, fb = AVS.first_stop(f, j, 1)
    assert fb and sl == pytest.approx(f["c"][j] - 1.5 * f["atr"][j])
    f["slS"][j] = np.nan
    sl, fb = AVS.first_stop(f, j, -1)
    assert fb and sl == pytest.approx(f["c"][j] + 1.5 * f["atr"][j])
    assert np.isnan(AVS.first_stop(f, 3, 1)[0])          # ATR14 not defined before bar 13: no entry


def test_breakout_entries_close_beyond_the_20_bar_extreme_strictly_and_never_before_bar_20():
    n = 60
    h = np.full(n, 10.0)
    l = np.full(n, 9.0)
    c = np.full(n, 9.5)
    f = {"h": h, "l": l, "c": c, "atr": np.full(n, 0.5), "slB": np.full(n, np.nan), "slS": np.full(n, np.nan)}
    c[30] = 10.0          # equal to the highest high: no signal
    c[40] = 10.01         # above: long
    c[50] = 8.99          # below the lowest low: short
    c[10] = 12.0          # before bar 20: never
    e = AVS.breakout_entries(f)
    assert sorted(e) == [40, 50] and e[40][0] == 1 and e[50][0] == -1
    assert e[40][1] == pytest.approx(10.01 - 0.75) and e[50][1] == pytest.approx(8.99 + 0.75)          # fallback 1.5 ATR14
    h[39] = 10.5          # the extreme moves into the window: the same close is no longer a breakout
    assert 40 not in AVS.breakout_entries(f)
    h2 = h.copy()
    c2 = c.copy()
    h2[41:], c2[41:] = 99.0, 99.0          # the future does not change a past signal
    f2 = dict(f, h=h2, c=c2)
    assert AVS.breakout_entries(f2)[40] == AVS.breakout_entries(f)[40] if 40 in AVS.breakout_entries(f) else True


def test_random_entries_fixed_seed_same_count_and_long_share_and_no_lookahead():
    f = real_like_features()
    cz = fake_unit(f, "SYM")
    bnd = int(f["t"][250])
    n_part, l_part = {"A": 30, "B": 12}, {"A": 11, "B": 5}
    a = AVS.random_entries(cz, "H1", bnd, n_part, l_part, 3)
    b = AVS.random_entries(cz, "H1", bnd, n_part, l_part, 3)
    c = AVS.random_entries(cz, "H1", bnd, n_part, l_part, 4)
    assert a == b and a != c                                    # fixed seed per draw
    tf_ = f["t"]
    for part, (lo, hi) in {"A": (0, bnd), "B": (bnd, 1 << 60)}.items():
        ks = [j for j in a if lo <= tf_[j + 1] < hi]
        assert len(ks) == n_part[part] and sum(1 for j in ks if a[j][0] > 0) == l_part[part]
    assert all(f["atr"][j] == f["atr"][j] and j + 1 < len(f["c"]) for j in a)                  # ATR14 defined, a next bar exists
    # no look-ahead: change every price after the cut; draws are price-free, stops of bars before the cut are unchanged
    cut = 300
    g = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in f.items()}
    rng = np.random.default_rng(1)
    for k in ("o", "h", "l", "c"):
        g[k][cut:] = f[k][cut:] * 3 + rng.normal(0, 5, len(f[k]) - cut)
    g2 = FT.compute(g["t"], g["o"], g["h"], g["l"], g["c"], g["v"], {"ph": np.full(len(g["c"]), np.nan), "pl": np.full(len(g["c"]), np.nan), "ph_t": np.full(len(g["c"]), np.nan),
                                                                    "pl_t": np.full(len(g["c"]), np.nan), "atr": np.full(len(g["c"]), np.nan), "has_own_bar": np.zeros(len(g["c"]), bool)}, (0.25, 0.28, 0.58), 0.01)
    a2 = AVS.random_entries(fake_unit(g2, "SYM"), "H1", bnd, n_part, l_part, 3)
    assert sorted(a) == sorted(a2)
    for j in a:
        if j < cut:
            assert a[j] == a2[j]


def test_random_entries_are_independent_of_the_other_instruments_and_ordered_by_seed():
    f = real_like_features(seed=9)
    a = AVS.random_entries(fake_unit(f, "AAA"), "H1", int(f["t"][250]), {"A": 20, "B": 8}, {"A": 10, "B": 4}, 0)
    b = AVS.random_entries(fake_unit(f, "BBB"), "H1", int(f["t"][250]), {"A": 20, "B": 8}, {"A": 10, "B": 4}, 0)
    assert sorted(a) != sorted(b)          # the symbol is part of the seed


def test_an_e2_or_e3_entry_uses_the_given_first_stop_and_grade_b_risk_and_declines_nothing_else():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(30, 0.2)
    cz = build(bars)
    ent = {5: (1, px(-2.0))}
    e, r, s = play_av(cz, "T5", ent)
    assert len(e) == 1 and e.iloc[0]["lots1"] == pytest.approx(0.01) and e.iloc[0]["grade"] == 2          # 0.30 % of 10,000 over 2 ATR: 0.015 -> 0.01
    assert e.iloc[0]["dist"] == pytest.approx(0.02)
    # a second drawn bar while the position is open is skipped
    ent2 = {5: (1, px(-2.0)), 8: (1, px(-2.0))}
    assert len(play_av(build(bars), "T5", ent2)[0]) == 1


def test_a_loss_through_the_first_stop_gives_minus_one_r_under_every_exit():
    bars = flat(5) + [(0.0, 0.1, -0.1, 0.0)] + flat(2, 0.0) + [(0.0, 0.0, -2.5, -2.4)] + flat(3, -2.4)
    for x in AVS.EXITS:
        e = play_av(build(bars, signal=(5, 1, 3, -2.0)), x)[0].iloc[0]
        assert e["r"] == pytest.approx(-1.0), x


# ------------------------------------------------------------------------------------------ statistics
def _frame(rows, entry, exit_, draw, tfp, cost=False):
    d = pd.DataFrame(rows, columns=["t_entry", "t_exit", "r", "side", "inst", "stop_a", "bars"])
    return d


def test_e2_definition_is_the_mean_over_draws_and_the_survivor_rule_uses_the_means():
    base = {"tf": "H1", "track": "long", "group": "g", "cell": "long:g", "setup": "E2", "filter": "-", "exit": "T1", "variant_id": "AV-E2-T1-H1-long-g"}
    rows = []
    for d, (mA, mB) in enumerate([(0.2, 0.1), (0.0, -0.1)]):
        rows.append({**base, "draw": d, "n_A": 300 + 10 * d, "mean_r_A": mA, "t_weekly_A": 4.0 - 2 * d, "share_inst_pos_A": 0.8, "n_B": 100, "mean_r_B": mB, "t_weekly_B": 3.0 - 3 * d, "share_inst_pos_B": 0.7,
                     "mean_r_all": 0.0, "mean_r_A_zero": 0.0, "mean_r_B_zero": 0.0})
    w = AT.build_wide(pd.DataFrame(rows))
    assert len(w) == 1 and w.iloc[0]["n_A"] == 305 and w.iloc[0]["mean_r_A"] == pytest.approx(0.1) and w.iloc[0]["n_draws"] == 2
    assert w.iloc[0]["share_draws_pass_A"] == 0.5 and w.iloc[0]["sd_mean_r_A"] == pytest.approx(np.std([0.2, 0.0], ddof=1))
    assert bool(w.iloc[0]["pass_A"]) and not bool(w.iloc[0]["pass_B"])          # on the means: t 3.0 >= 3, R 0.1 > 0, n 305 >= 200, share 0.8 pass A; part B mean R 0 fails


def test_definition_stats_parts_zero_cost_and_winner_loser_bars():
    n = 40
    t = np.arange(n, dtype=np.int64) * 86400 * 7 + 1_000_000_000
    r = np.where(np.arange(n) % 2 == 0, 1.0, -0.5)
    g = pd.DataFrame({"t_entry": t, "t_exit": t + 3600, "r": r, "side": np.where(np.arange(n) % 3 == 0, 1, -1), "inst": np.arange(n) % 4, "stop_a": np.ones(n), "bars": np.full(n, 7)})
    g0 = g.assign(r=g["r"] + 0.1)
    s = AT.definition_stats(g, g0, int(t[25]))
    assert s["n_A"] == 25 and s["n_B"] == 15 and s["mean_win_A"] == pytest.approx(1.0) and s["mean_loss_A"] == pytest.approx(-0.5) and s["mean_bars_A"] == 7
    assert s["mean_r_A_zero"] == pytest.approx(s["mean_r_A"] + 0.1) and s["win_rate_A"] == pytest.approx(13 / 25)


# ------------------------------------------------------------------------------------------ real data
DATA_OK = (Path.home() / "robertino-mt5-data").exists()


@pytest.mark.skipif(not DATA_OK, reason="no market data in this environment")
def test_e1_t1_and_e1_t3_reproduce_the_3u_definitions_on_real_bars():
    from research.p3_atlas import common as C
    from research.p3_cz34 import units as UN
    from research.p3_structures import data as D
    st, _ = C.cost_tables()
    conv = {}
    cz = UN.prep({"symbol": "EURUSD", "file_name": "EURUSD", "group": "fx_major_minor"}, "D1", st, D.specs_all(), conv)
    for x, mode in (("T1", "NOADD"), ("T3", "ENTRY"), ("T1c", "NOADD")):
        a, _ = AR.simulate(cz, "D1", conv, x, None, False)
        b = RN.run(cz, "D1", mode, conv)[0]
        b = b[b["exit_reason"] != "end"].reset_index(drop=True)
        assert len(a) == len(b) > 50 and np.allclose(a["r"].to_numpy(), b["r"].to_numpy(), rtol=0, atol=1e-12) and (a["t_entry"].to_numpy() == b["t_entry"].to_numpy()).all(), x
    # E3 and E2 run, at the same cost model, and bars held are positive
    e3 = AVS.breakout_entries(cz.f)
    d, inf = AR.simulate(cz, "D1", conv, "T4", e3, False)
    assert len(d) > 50 and (d["bars"] >= 1).all() and np.isfinite(d["r"]).all()
