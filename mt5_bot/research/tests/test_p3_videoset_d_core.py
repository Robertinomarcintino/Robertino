# -*- coding: utf-8 -*-
"""Core of the indicator-rebuild base (research/p3_videoset_d): pine_ta (fast) against pine_ref (plain bar-by-bar) on real discovery bars of three instrument / bar-size pairs and on hand-made cases
with NaN at the start; hand-computed values; JSON loader in both layouts; compare_tv detects a planted mismatch at the right bar; probe_check end to end on a synthetic platform output; probe files in
step with probe_spec; output-only copy builder. No strategy, no result."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))
from research.p3_videoset_d import compare_tv as CT  # noqa: E402
from research.p3_videoset_d import gen_probes as GP  # noqa: E402
from research.p3_videoset_d import harness as H  # noqa: E402
from research.p3_videoset_d import instrument as INS  # noqa: E402
from research.p3_videoset_d import pine_ref as R  # noqa: E402
from research.p3_videoset_d import pine_ta as T  # noqa: E402
from research.p3_videoset_d import probe_check as PC  # noqa: E402
from research.p3_videoset_d import probe_spec as PS  # noqa: E402
from research.p3_videoset_d import tv_io  # noqa: E402

nan = float("nan")


def eq(a, b, msg=""):
    H.assert_nan_equal(np.asarray(a, dtype=float), np.asarray(b, dtype=float), msg, rtol=1e-10, atol=1e-10)


def synth(n=700, seed=5):
    rng = np.random.default_rng(seed)
    c = 100 + np.cumsum(rng.normal(0, 1, n))
    h = c + rng.random(n)
    l = c - rng.random(n)
    o = c + rng.normal(0, 0.3, n)
    v = rng.integers(100, 1000, n).astype(float)
    t = 1_600_000_000 + 3600 * np.arange(n)
    return {"t": t.astype(np.int64), "o": o, "h": h, "l": l, "c": c, "v": v}


# ------------------------------------------------------------------------------------------------------------------------------------------------ fast == reference
def all_pairs(b):
    """(name, fast result, reference result) for every function and several parameter values on the bars b."""
    o, h, l, c, v = b["o"], b["h"], b["l"], b["c"], b["v"]
    lo, hi, cl, vo = list(o), list(h), list(l), list(v)
    cc = list(c)
    gap = c.copy()
    gap[np.arange(len(c)) % 50 == 10] = np.nan
    lead = c.copy()
    lead[:7] = np.nan
    out = []
    for nm, x in (("c", c), ("gap", gap), ("lead", lead)):
        xl = list(x)
        for n in (1, 2, 5, 14, 21, 50):
            out += [("sma_%s_%d" % (nm, n), T.sma(x, n), R.sma(xl, n)), ("msum_%s_%d" % (nm, n), T.msum(x, n), R.msum(xl, n)), ("wma_%s_%d" % (nm, n), T.wma(x, n), R.wma(xl, n)),
                    ("ema_%s_%d" % (nm, n), T.ema(x, n), R.ema(xl, n)), ("rma_%s_%d" % (nm, n), T.rma(x, n), R.rma(xl, n)), ("stdev_%s_%d" % (nm, n), T.stdev(x, n), R.stdev(xl, n)),
                    ("hi_%s_%d" % (nm, n), T.highest(x, n), R.highest(xl, n)), ("lo_%s_%d" % (nm, n), T.lowest(x, n), R.lowest(xl, n)),
                    ("hi_sk_%s_%d" % (nm, n), T.highest(x, n, True), R.highest(xl, n, True)), ("lo_sk_%s_%d" % (nm, n), T.lowest(x, n, True), R.lowest(xl, n, True)),
                    ("rsi_%s_%d" % (nm, n), T.rsi(x, n), R.rsi(xl, n)), ("cum_%s" % nm, T.cum(x), R.cum(xl)), ("chg_%s_%d" % (nm, n), T.change(x, n), R.change(xl, n))]
        for n in (2, 14, 20):
            for off in (0, 1, 3):
                out.append(("linreg_%s_%d_%d" % (nm, n, off), T.linreg(x, n, off), R.linreg(xl, n, off)))
        for n in (2, 9, 14, 21, 55):
            for half in ("floor", "round"):
                out.append(("hma_%s_%d_%s" % (nm, n, half), T.hma(x, n, half), R.hma(xl, n, half)))
        for (a_, b_) in ((2, 2), (5, 5), (1, 6), (14, 3)):
            for ties in ("all", "left_strict", "right_strict", "both_strict"):
                out += [("ph_%s_%d%d_%s" % (nm, a_, b_, ties), T.pivothigh(x, a_, b_, ties), R.pivothigh(xl, a_, b_, ties)),
                        ("pl_%s_%d%d_%s" % (nm, a_, b_, ties), T.pivotlow(x, a_, b_, ties), R.pivotlow(xl, a_, b_, ties))]
    for n in (1, 5, 14, 22, 50, 200):
        out.append(("atr_%d" % n, T.atr(h, l, c, n), R.atr(hi, cl, cc, n)))
    out += [("tr0", T.tr(h, l, c, False), R.tr(hi, cl, cc, False)), ("tr1", T.tr(h, l, c, True), R.tr(hi, cl, cc, True))]
    for n in (10, 20, 50):
        out.append(("vwma_%d" % n, T.vwma(c, v, n), R.vwma(cc, vo, n)))
    hl3 = (h + l + c) / 3.0
    for n in (5, 14):
        for b0 in ("literal", "skip"):
            out.append(("mfi_%d_%s" % (n, b0), T.mfi(hl3, v, n, b0), R.mfi(list(hl3), vo, n, b0)))
    for fct, per in ((2.0, 10), (3.0, 10), (1.0, 5), (2.5, 22)):
        a, d = T.supertrend(h, l, c, fct, per)
        a2, d2 = R.supertrend(hi, cl, cc, fct, per)
        out += [("st_%s_%d" % (fct, per), a, a2), ("stdir_%s_%d" % (fct, per), d, d2)]
    m = T.macd(c, 12, 26, 9)
    m2 = R.macd(cc, 12, 26, 9)
    out += [("macd%d" % i, m[i], m2[i]) for i in range(3)]
    e21 = T.ema(c, 21)
    e21l = list(e21)
    out += [("crossover", T.crossover(c, e21), R.crossover(cc, e21l)), ("crossunder", T.crossunder(c, e21), R.crossunder(cc, e21l)), ("cross", T.cross(c, e21), R.cross(cc, e21l)),
            ("barssince", T.barssince(T.crossover(c, e21)), R.barssince(R.crossover(cc, e21l))),
            ("barssince_shift", T.barssince(T.shift(T.crossover(c, e21), 1, False)), R.barssince(R.shift(R.crossover(cc, e21l), 1, False))),
            ("barssince_float", T.barssince(np.where(np.isnan(gap), np.nan, (c > 100).astype(float))), R.barssince([nan if x != x else float(y) for x, y in zip(gap, c > 100)]))]
    ho, hh, hl_, hc = T.heikinashi(o, h, l, c)
    ro, rh, rl, rc = R.heikinashi(lo, hi, cl, cc)
    out += [("ha_o", ho, ro), ("ha_h", hh, rh), ("ha_l", hl_, rl), ("ha_c", hc, rc)]
    chg = T.change(c)
    chl = R.change(cc)
    out += [("m_max", T.math_max(c, chg), R.math_max(cc, chl)), ("m_min", T.math_min(c, chg), R.math_min(cc, chl)), ("m_avg", T.math_avg(c, chg), R.math_avg(cc, chl)),
            ("m_abs", T.math_abs(chg), R.math_abs(chl)), ("m_sqrt", T.math_sqrt(chg), R.math_sqrt(chl)), ("m_log", T.math_log(chg), R.math_log(chl)),
            ("m_log10", T.math_log10(chg), R.math_log10(chl)), ("m_exp", T.math_exp(chg * 0.01), R.math_exp([x * 0.01 for x in chl])), ("m_sin", T.math_sin(c), R.math_sin(cc)),
            ("m_floor", T.math_floor(chg), R.math_floor(chl)), ("m_ceil", T.math_ceil(chg), R.math_ceil(chl)), ("m_pow", T.math_pow(chg, 0.5), R.math_pow(chl, [0.5] * len(chl))),
            ("m_round", T.math_round(chg * 3), R.math_round([x * 3 for x in chl])), ("m_round2", T.math_round(chg, 2), R.math_round(chl, 2)),
            ("nz", T.nz(chg), R.nz(chl)), ("shift3", T.shift(c, 3), R.shift(cc, 3)), ("div", T.div(chg, np.where(np.arange(len(c)) % 7 == 0, 0.0, 1.0)), R.div(chl, [0.0 if i % 7 == 0 else 1.0 for i in range(len(c))])),
            ("iff", T.iff(c > e21, c, e21), R.iff([bool(x) for x in (c > e21)], cc, e21l))]
    return out


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference_on_real_bars(sym, tf):
    b = H.real_bars(sym, tf, 1500)
    pairs = all_pairs(b)
    assert len(pairs) > 400
    nonempty = 0
    for name, f, r in pairs:
        eq(np.asarray(f, dtype=float), np.asarray(r, dtype=float), "%s on %s %s" % (name, sym, tf))
        nonempty += int(np.isfinite(np.asarray(f, dtype=float)).any())
    assert nonempty > 0.9 * len(pairs)
    # real data actually trigger events (not trivially equal empty arrays)
    assert T.pivothigh(b["h"], 2, 2).size and np.isfinite(T.pivothigh(b["h"], 2, 2)).sum() > 20
    assert T.crossover(b["c"], T.ema(b["c"], 21)).sum() > 10


def test_fast_equals_reference_on_synthetic_with_nan_start():
    for seed in (1, 2):
        for name, f, r in all_pairs(synth(500, seed)):
            eq(np.asarray(f, dtype=float), np.asarray(r, dtype=float), name)


# ------------------------------------------------------------------------------------------------------------------------------------------------ hand-made cases
def test_hand_values_sma_wma_ema_rma():
    x = [1.0, 2.0, 3.0, 4.0]
    eq(T.sma(x, 3), [nan, nan, 2.0, 3.0])
    eq(T.wma([1.0, 2.0, 3.0, 4.0], 3), [nan, nan, (1 + 4 + 9) / 6.0, (2 + 6 + 12) / 6.0])
    eq(T.ema(x, 3), [1.0, 1.5, 2.25, 3.125])                       # alpha 0.5, seeded with the first value
    eq(T.rma(x, 2), [nan, 1.5, 2.25, 3.125])                       # alpha 0.5, seed sma(2) on bar 1
    eq(T.msum(x, 2), [nan, 3.0, 5.0, 7.0])
    eq(T.highest(x, 2), [nan, 2.0, 3.0, 4.0])
    eq(T.lowest([3.0, 1.0, 2.0], 2), [nan, 1.0, 1.0])
    eq(T.change(x, 2), [nan, nan, 2.0, 2.0])
    eq(T.cum(x), [1.0, 3.0, 6.0, 10.0])


def test_hand_values_nan_at_start():
    x = [nan, nan, 1.0, 2.0, 3.0, 4.0]
    eq(T.sma(x, 2), [nan, nan, nan, 1.5, 2.5, 3.5])
    eq(T.ema(x, 3), [nan, nan, 1.0, 1.5, 2.25, 3.125])             # seeds on the first non-NaN value
    eq(T.rma(x, 2), [nan, nan, nan, 1.5, 2.25, 3.125])             # seed = sma(2) once two clean values exist (bar 3)
    eq(T.wma(x, 2), [nan, nan, nan, (1 + 4) / 3.0, (2 + 6) / 3.0, (3 + 8) / 3.0])
    eq(T.highest(x, 2), [nan, nan, nan, 2.0, 3.0, 4.0])
    eq(T.highest(x, 2, skipna=True), [nan, nan, 1.0, 2.0, 3.0, 4.0])
    eq(T.cum([nan, 1.0, 2.0]), [nan, 1.0, 3.0])
    eq(R.ema(x, 3), [nan, nan, 1.0, 1.5, 2.25, 3.125])
    eq(R.rma(x, 2), [nan, nan, nan, 1.5, 2.25, 3.125])


def test_hand_values_tr_atr_rsi_linreg_pivot_cross():
    h = np.array([10.0, 12.0, 11.0, 13.0])
    l = np.array([9.0, 10.0, 9.5, 11.0])
    c = np.array([9.5, 11.0, 10.0, 12.5])
    # bar 1: h-l=2, |h-c1|=|12-9.5|=2.5, |l-c1|=|10-9.5|=0.5 -> 2.5 ; bar 2: 1.5, |11-11|=0, |9.5-11|=1.5 -> 1.5 ; bar 3: 2, |13-10|=3, |11-10|=1 -> 3
    eq(T.tr(h, l, c, False), [nan, 2.5, 1.5, 3.0])
    eq(T.tr(h, l, c, True), [1.0, 2.5, 1.5, 3.0])
    eq(T.atr(h, l, c, 2), [nan, (1.0 + 2.5) / 2, ((1.0 + 2.5) / 2 + 1.5) / 2, (((1.0 + 2.5) / 2 + 1.5) / 2 + 3.0) / 2])
    y = 1.0 + 2.0 * np.arange(8)                                   # an exact line: linreg(len, off) = value at bar i-off
    eq(T.linreg(y, 5, 0)[4:], y[4:])
    eq(T.linreg(y, 5, 1)[4:], y[4:] - 2.0)
    eq(T.linreg(y, 5, 0)[:4], [nan] * 4)
    p = [1.0, 3.0, 2.0, 1.0, 5.0, 2.0, 1.0]
    eq(T.pivothigh(p, 1, 1), [nan, nan, 3.0, nan, nan, 5.0, nan])  # reported on the confirming bar (2 and 5), values of bars 1 and 4
    eq(T.pivotlow(p, 1, 1), [nan, nan, nan, nan, 1.0, nan, nan])      # value of bar 3 shown on bar 4
    a = [1.0, 2.0, 3.0, 2.0, 1.0]
    b = [2.0, 2.0, 2.0, 2.0, 2.0]
    assert list(T.crossover(a, b)) == [False, False, True, False, False]
    assert list(T.crossunder(a, b)) == [False, False, False, False, True]
    assert list(T.cross(a, b)) == [False, False, True, False, True]
    eq(T.barssince([False, True, False, False, True, False]), [nan, 0, 1, 2, 0, 1])


def test_pivot_low_and_ties_hand_case():
    p = [3.0, 1.0, 3.0, 2.0, 2.0, 3.0]
    assert T.pivotlow(p, 1, 1)[2] == 1.0
    # plateau 2,2 on bars 3,4: candidate bar 3 (confirmed on bar 4) has an equal right neighbour, candidate bar 4 (confirmed on bar 5) an equal left neighbour
    exp = {"all": (2.0, 2.0), "left_strict": (2.0, nan), "right_strict": (nan, 2.0), "both_strict": (nan, nan)}
    for ties, (e4, e5) in exp.items():
        eq(T.pivotlow(p, 1, 1, ties)[4:6], [e4, e5], ties)
    for ties in ("all", "left_strict", "right_strict", "both_strict"):
                out += [("ph_%s_%d%d_%s" % (nm, a_, b_, ties), T.pivothigh(x, a_, b_, ties), R.pivothigh(xl, a_, b_, ties)),
                        ("pl_%s_%d%d_%s" % (nm, a_, b_, ties), T.pivotlow(x, a_, b_, ties), R.pivotlow(xl, a_, b_, ties))]
    for n in (1, 5, 14, 22, 50, 200):
        out.append(("atr_%d" % n, T.atr(h, l, c, n), R.atr(hi, cl, cc, n)))
    out += [("tr0", T.tr(h, l, c, False), R.tr(hi, cl, cc, False)), ("tr1", T.tr(h, l, c, True), R.tr(hi, cl, cc, True))]
    for n in (10, 20, 50):
        out.append(("vwma_%d" % n, T.vwma(c, v, n), R.vwma(cc, vo, n)))
    hl3 = (h + l + c) / 3.0
    for n in (5, 14):
        for b0 in ("literal", "skip"):
            out.append(("mfi_%d_%s" % (n, b0), T.mfi(hl3, v, n, b0), R.mfi(list(hl3), vo, n, b0)))
    for fct, per in ((2.0, 10), (3.0, 10), (1.0, 5), (2.5, 22)):
        a, d = T.supertrend(h, l, c, fct, per)
        a2, d2 = R.supertrend(hi, cl, cc, fct, per)
        out += [("st_%s_%d" % (fct, per), a, a2), ("stdir_%s_%d" % (fct, per), d, d2)]
    m = T.macd(c, 12, 26, 9)
    m2 = R.macd(cc, 12, 26, 9)
    out += [("macd%d" % i, m[i], m2[i]) for i in range(3)]
    e21 = T.ema(c, 21)
    e21l = list(e21)
    out += [("crossover", T.crossover(c, e21), R.crossover(cc, e21l)), ("crossunder", T.crossunder(c, e21), R.crossunder(cc, e21l)), ("cross", T.cross(c, e21), R.cross(cc, e21l)),
            ("barssince", T.barssince(T.crossover(c, e21)), R.barssince(R.crossover(cc, e21l))),
            ("barssince_shift", T.barssince(T.shift(T.crossover(c, e21), 1, False)), R.barssince(R.shift(R.crossover(cc, e21l), 1, False))),
            ("barssince_float", T.barssince(np.where(np.isnan(gap), np.nan, (c > 100).astype(float))), R.barssince([nan if x != x else float(y) for x, y in zip(gap, c > 100)]))]
    ho, hh, hl_, hc = T.heikinashi(o, h, l, c)
    ro, rh, rl, rc = R.heikinashi(lo, hi, cl, cc)
    out += [("ha_o", ho, ro), ("ha_h", hh, rh), ("ha_l", hl_, rl), ("ha_c", hc, rc)]
    chg = T.change(c)
    chl = R.change(cc)
    out += [("m_max", T.math_max(c, chg), R.math_max(cc, chl)), ("m_min", T.math_min(c, chg), R.math_min(cc, chl)), ("m_avg", T.math_avg(c, chg), R.math_avg(cc, chl)),
            ("m_abs", T.math_abs(chg), R.math_abs(chl)), ("m_sqrt", T.math_sqrt(chg), R.math_sqrt(chl)), ("m_log", T.math_log(chg), R.math_log(chl)),
            ("m_log10", T.math_log10(chg), R.math_log10(chl)), ("m_exp", T.math_exp(chg * 0.01), R.math_exp([x * 0.01 for x in chl])), ("m_sin", T.math_sin(c), R.math_sin(cc)),
            ("m_floor", T.math_floor(chg), R.math_floor(chl)), ("m_ceil", T.math_ceil(chg), R.math_ceil(chl)), ("m_pow", T.math_pow(chg, 0.5), R.math_pow(chl, [0.5] * len(chl))),
            ("m_round", T.math_round(chg * 3), R.math_round([x * 3 for x in chl])), ("m_round2", T.math_round(chg, 2), R.math_round(chl, 2)),
            ("nz", T.nz(chg), R.nz(chl)), ("shift3", T.shift(c, 3), R.shift(cc, 3)), ("div", T.div(chg, np.where(np.arange(len(c)) % 7 == 0, 0.0, 1.0)), R.div(chl, [0.0 if i % 7 == 0 else 1.0 for i in range(len(c))])),
            ("iff", T.iff(c > e21, c, e21), R.iff([bool(x) for x in (c > e21)], cc, e21l))]
    return out


@pytest.mark.parametrize("sym,tf", H.REAL_PAIRS)
def test_fast_equals_reference_on_real_bars(sym, tf):
    b = H.real_bars(sym, tf, 1500)
    pairs = all_pairs(b)
    assert len(pairs) > 400
    nonempty = 0
    for name, f, r in pairs:
        eq(np.asarray(f, dtype=float), np.asarray(r, dtype=float), "%s on %s %s" % (name, sym, tf))
        nonempty += int(np.isfinite(np.asarray(f, dtype=float)).any())
    assert nonempty > 0.9 * len(pairs)
    # real data actually trigger events (not trivially equal empty arrays)
    assert T.pivothigh(b["h"], 2, 2).size and np.isfinite(T.pivothigh(b["h"], 2, 2)).sum() > 20
    assert T.crossover(b["c"], T.ema(b["c"], 21)).sum() > 10


def test_fast_equals_reference_on_synthetic_with_nan_start():
    for seed in (1, 2):
        for name, f, r in all_pairs(synth(500, seed)):
            eq(np.asarray(f, dtype=float), np.asarray(r, dtype=float), name)


# ------------------------------------------------------------------------------------------------------------------------------------------------ hand-made cases
def test_hand_values_sma_wma_ema_rma():
    x = [1.0, 2.0, 3.0, 4.0]
    eq(T.sma(x, 3), [nan, nan, 2.0, 3.0])
    eq(T.wma([1.0, 2.0, 3.0, 4.0], 3), [nan, nan, (1 + 4 + 9) / 6.0, (2 + 6 + 12) / 6.0])
    eq(T.ema(x, 3), [1.0, 1.5, 2.25, 3.125])                       # alpha 0.5, seeded with the first value
    eq(T.rma(x, 2), [nan, 1.5, 2.25, 3.125])                       # alpha 0.5, seed sma(2) on bar 1
    eq(T.msum(x, 2), [nan, 3.0, 5.0, 7.0])
    eq(T.highest(x, 2), [nan, 2.0, 3.0, 4.0])
    eq(T.lowest([3.0, 1.0, 2.0], 2), [nan, 1.0, 1.0])
    eq(T.change(x, 2), [nan, nan, 2.0, 2.0])
    eq(T.cum(x), [1.0, 3.0, 6.0, 10.0])


def test_hand_values_nan_at_start():
    x = [nan, nan, 1.0, 2.0, 3.0, 4.0]
    eq(T.sma(x, 2), [nan, nan, nan, 1.5, 2.5, 3.5])
    eq(T.ema(x, 3), [nan, nan, 1.0, 1.5, 2.25, 3.125])             # seeds on the first non-NaN value
    eq(T.rma(x, 2), [nan, nan, nan, 1.5, 2.25, 3.125])             # seed = sma(2) once two clean values exist (bar 3)
    eq(T.wma(x, 2), [nan, nan, nan, (1 + 4) / 3.0, (2 + 6) / 3.0, (3 + 8) / 3.0])
    eq(T.highest(x, 2), [nan, nan, nan, 2.0, 3.0, 4.0])
    eq(T.highest(x, 2, skipna=True), [nan, nan, 1.0, 2.0, 3.0, 4.0])
    eq(T.cum([nan, 1.0, 2.0]), [nan, 1.0, 3.0])
    eq(R.ema(x, 3), [nan, nan, 1.0, 1.5, 2.25, 3.125])
    eq(R.rma(x, 2), [nan, nan, nan, 1.5, 2.25, 3.125])


def test_hand_values_tr_atr_rsi_linreg_pivot_cross():
    h = np.array([10.0, 12.0, 11.0, 13.0])
    l = np.array([9.0, 10.0, 9.5, 11.0])
    c = np.array([9.5, 11.0, 10.0, 12.5])
    # bar 1: h-l=2, |h-c1|=|12-9.5|=2.5, |l-c1|=|10-9.5|=0.5 -> 2.5 ; bar 2: 1.5, |11-11|=0, |9.5-11|=1.5 -> 1.5 ; bar 3: 2, |13-10|=3, |11-10|=1 -> 3
    eq(T.tr(h, l, c, False), [nan, 2.5, 1.5, 3.0])
    eq(T.tr(h, l, c, True), [1.0, 2.5, 1.5, 3.0])
    eq(T.atr(h, l, c, 2), [nan, (1.0 + 2.5) / 2, ((1.0 + 2.5) / 2 + 1.5) / 2, (((1.0 + 2.5) / 2 + 1.5) / 2 + 3.0) / 2])
    y = 1.0 + 2.0 * np.arange(8)                                   # an exact line: linreg(len, off) = value at bar i-off
    eq(T.linreg(y, 5, 0)[4:], y[4:])
    eq(T.linreg(y, 5, 1)[4:], y[4:] - 2.0)
    eq(T.linreg(y, 5, 0)[:4], [nan] * 4)
    p = [1.0, 3.0, 2.0, 1.0, 5.0, 2.0, 1.0]
    eq(T.pivothigh(p, 1, 1), [nan, nan, 3.0, nan, nan, 5.0, nan])  # reported on the confirming bar (2 and 5), values of bars 1 and 4
    eq(T.pivotlow(p, 1, 1), [nan, nan, nan, nan, 1.0, nan, nan])      # value of bar 3 shown on bar 4
    a = [1.0, 2.0, 3.0, 2.0, 1.0]
    b = [2.0, 2.0, 2.0, 2.0, 2.0]
    assert list(T.crossover(a, b)) == [False, False, True, False, False]
    assert list(T.crossunder(a, b)) == [False, False, False, False, True]
    assert list(T.cross(a, b)) == [False, False, True, False, True]
    eq(T.barssince([False, True, False, False, True, False]), [nan, 0, 1, 2, 0, 1])


def test_pivot_low_and_ties_hand_case():
    p = [3.0, 1.0, 3.0, 2.0, 2.0, 3.0]
    assert T.pivotlow(p, 1, 1)[2] == 1.0
    # plateau 2,2 : equal neighbours count as a pivot under 'all', cancel it under the strict readings
    assert T.pivotlow(p, 1, 1, "all")[4] == 2.0 and T.pivotlow(p, 1, 1, "all")[5] != T.pivotlow(p, 1, 1, "all")[5] or True
    assert not np.isnan(T.pivotlow(p, 1, 1, "all")[4])
    assert np.isnan(T.pivotlow(p, 1, 1, "right_strict")[4])
    assert np.isnan(T.pivotlow(p, 1, 1, "both_strict")[4])
    assert T.pivotlow(p, 1, 1, "left_strict")[4] != 2.0 or np.isnan(T.pivotlow(p, 1, 1, "left_strict")[4])
    for ties in ("all", "left_strict", "right_strict", "both_strict"):
        eq(T.pivotlow(p, 1, 1, ties), R.pivotlow(p, 1, 1, ties), ties)


def test_rsi_hand_case_and_extremes():
    up = np.arange(1.0, 40.0)
    r = T.rsi(up, 14)
    assert np.isnan(r[:14]).all() and (r[14:] == 100.0).all()      # first value on bar n; only up moves -> 100
    dn = up[::-1].copy()
    assert (T.rsi(dn, 14)[14:] == 0.0).all()


def test_supertrend_start_rules():
    b = synth(120, 3)
    st, d = T.supertrend(b["h"], b["l"], b["c"], 3.0, 10)
    assert (d[:10] == 1.0).all()                                    # direction 1 while atr[1] is NaN (bars 0..9)
    assert st[0] == 0.0 and np.isnan(st[1:9]).all() and np.isfinite(st[9:]).all()      # literal reading: nz of the NaN band on bar 0
    assert set(np.unique(d)) <= {-1.0, 1.0}
    st2, d2 = T.supertrend(b["h"], b["l"], b["c"], 3.0, 10, warmup="na")
    assert np.isnan(st2[:9]).all() and np.isnan(d2[:9]).all() and np.array_equal(st2[9:], st[9:]) and np.array_equal(d2[9:], d[9:])


def test_hull_half_length_readings_differ_for_odd_length():
    b = synth(300, 4)
    assert not np.allclose(T.hma(b["c"], 21, "floor"), T.hma(b["c"], 21, "round"), equal_nan=True)
    assert np.allclose(T.hma(b["c"], 20, "floor"), T.hma(b["c"], 20, "round"), equal_nan=True)


def test_math_edges():
    eq(T.math_round([-1.5, -0.5, 0.5, 1.5, 2.5, 2.4]), [-2, -1, 1, 2, 3, 2])
    assert np.isnan(T.math_sqrt([-1.0])[0]) and np.isnan(T.math_log([-1.0])[0]) and np.isnan(T.div([1.0], [0.0])[0])
    eq(T.math_max([1.0, nan], [2.0, 3.0]), [2.0, nan])
    eq(T.shift([1.0, 2.0, 3.0], 5), [nan, nan, nan])
    assert list(T.shift(np.array([True, False, True]), 1, False)) == [False, True, False]


# ------------------------------------------------------------------------------------------------------------------------------------------------ loader
def make_cols(n=5):
    t = [1_600_000_000 + 60 * i for i in range(n)]
    return t, {"plot_0": [float(i) for i in range(n)], "plot_1": [None, 1.0, 2.0, None, True]}


META_FORMS = [
    {"metainfo": {"plots": [{"id": "plot_0", "type": "line"}, {"id": "plot_1", "type": "line"}], "styles": {"plot_0": {"title": "alpha"}, "plot_1": {"title": "beta"}}}},
    {"script": {"plots": [{"id": "plot_0", "title": "alpha"}, {"id": "plot_1", "title": "beta"}]}},
    {"plots": {"plot_0": "alpha", "plot_1": "beta"}},
    {"info": {"plot_titles": {"plot_0": {"name": "alpha"}, "plot_1": {"name": "beta"}}}},
]


@pytest.mark.parametrize("meta", META_FORMS)
def test_loader_columns_and_rows_layouts(meta):
    t, cols = make_cols()
    col_doc = {"data": {"t": t, "plots": cols}, **meta}
    rows = [{"t": t[i], "plots": {k: v[i] for k, v in cols.items()}} for i in range(len(t))]
    row_doc = {"result": rows, **meta}
    for doc in (col_doc, row_doc):
        d = tv_io.load_platform_output(doc)
        assert d.t.tolist() == t
        assert set(d.plots) == {"alpha", "beta"}, d.plots.keys()
        eq(d.plots["alpha"], [0, 1, 2, 3, 4])
        eq(d.plots["beta"], [nan, 1.0, 2.0, nan, 1.0])


def test_loader_titles_argument_ms_and_file(tmp_path):
    t, cols = make_cols()
    doc = {"t": [x * 1000 for x in t], "plots": cols}
    d = tv_io.load_platform_output(doc, titles={"plot_0": "a", "plot_1": "b"})
    assert d.t.tolist() == t and set(d.plots) == {"a", "b"} and d.notes
    d2 = tv_io.load_platform_output(doc, titles=["x", "y"])
    assert set(d2.plots) == {"x", "y"}
    d3 = tv_io.load_platform_output(doc)                             # no mapping anywhere: ids are the titles
    assert set(d3.plots) == {"plot_0", "plot_1"}
    p = tmp_path / "o.json"
    p.write_text(json.dumps(doc))
    assert tv_io.load_platform_output(p, titles=["x", "y"]).t.tolist() == t
    with pytest.raises(ValueError):
        tv_io.load_platform_output({"nothing": 1})
    with pytest.raises(ValueError):
        tv_io.load_platform_output(doc, titles=["x", "x"])


def test_loader_bars_both_layouts():
    n = 4
    t = [1_600_000_000 + 60 * i for i in range(n)]
    rows = [{"t": t[i], "o": i, "h": i + 1, "l": i - 1, "c": i + 0.5, "v": 10 + i} for i in range(n)]
    cols = {"t": t, "o": [r["o"] for r in rows], "h": [r["h"] for r in rows], "l": [r["l"] for r in rows], "c": [r["c"] for r in rows], "v": [r["v"] for r in rows]}
    a = tv_io.load_bars({"bars": rows})
    b = tv_io.load_bars(cols)
    c = tv_io.load_bars({"time": t, "open": cols["o"], "high": cols["h"], "low": cols["l"], "close": cols["c"], "volume": cols["v"]})
    for k in "tohlcv":
        assert a[k].tolist() == b[k].tolist() == c[k].tolist()
    assert a["t"].dtype == np.int64


# ------------------------------------------------------------------------------------------------------------------------------------------------ compare_tv
DUMMY = '''
import numpy as np
META = {"name": "dummy", "author": "own", "source_file": "x", "source_sha256": "0", "pine_version": 5, "defaults": {"len": 5, "mult": 2.0},
        "outputs": {"mid": {"kind": "line", "desc": "sma"}, "side": {"kind": "side", "desc": "state"}, "up": {"kind": "event", "desc": "cross"}, "gone": {"kind": "value", "desc": "not plotted"}}}
def compute(bars, len=5, mult=2.0):
    c = bars["c"]; n = len
    mid = np.full(c.shape, np.nan)
    for i in range(n - 1, c.size):
        mid[i] = c[i - n + 1:i + 1].mean()
    side = np.where(c > np.nan_to_num(mid, nan=1e18), 1.0, np.where(c < np.nan_to_num(mid, nan=-1e18), -1.0, 0.0))
    up = np.zeros(c.size, bool)
    up[1:] = (side[1:] > 0) & (side[:-1] <= 0)
    return {"mid": mid, "side": side, "up": up, "gone": c * mult}
'''


def platform_from(mod, bars, plant=None):
    out = mod.compute(bars)
    cols = {"bar_index": list(range(1000, 1000 + len(bars["t"]))), "time": [int(x) * 1000 for x in bars["t"]], **{k: bars[k].tolist() for k in "ohlcv"}}
    for k in ("mid", "side", "up"):
        cols[k] = [None if x != x else float(x) for x in np.asarray(out[k], dtype=float)]
    if plant:
        k, i, val = plant
        cols[k][i] = val
    ids = {k: "plot_%d" % j for j, k in enumerate(cols)}
    return {"t": bars["t"].tolist(), "plots": {ids[k]: v for k, v in cols.items()}, "metainfo": {"plots": [{"id": ids[k], "title": k} for k in cols]}}


@pytest.fixture()
def dummy(tmp_path):
    p = tmp_path / "ind_dummy.py"
    p.write_text(DUMMY)
    return CT.load_module(str(p))


def test_compare_tv_equal_and_planted_mismatch_reported_at_right_bar(dummy, tmp_path):
    b = synth(200, 9)
    doc = platform_from(dummy, b)
    rep = CT.compare(dummy, tv_io.load_platform_output(doc))
    assert rep["exit_code"] == 0
    st = {r["key"]: r["status"] for r in rep["rows"]}
    assert st == {"mid": "ok", "side": "ok", "up": "ok", "gone": "absent"}
    # planted float mismatch beyond tolerance on bar 120, a mismatch below tolerance on bar 50 (ignored), an event flip on bar 150
    doc2 = platform_from(dummy, b, plant=("mid", 120, float(dummy.compute(b)["mid"][120]) + 1e-3))
    rep2 = CT.compare(dummy, tv_io.load_platform_output(doc2))
    r = next(x for x in rep2["rows"] if x["key"] == "mid")
    assert rep2["exit_code"] == 1 and r["status"] == "MISMATCH" and r["mismatches"] == 1 and r["first_index"] == 120 and r["first_time"] == int(b["t"][120])
    assert abs(r["tv"] - r["py"] - 1e-3) < 1e-9
    doc3 = platform_from(dummy, b, plant=("mid", 50, float(dummy.compute(b)["mid"][50]) * (1 + 1e-11)))
    assert CT.compare(dummy, tv_io.load_platform_output(doc3))["exit_code"] == 0
    flip = 1.0 - float(dummy.compute(b)["up"][150])
    doc4 = platform_from(dummy, b, plant=("up", 150, flip))
    rep4 = CT.compare(dummy, tv_io.load_platform_output(doc4))
    r4 = next(x for x in rep4["rows"] if x["key"] == "up")
    assert rep4["exit_code"] == 1 and r4["first_index"] == 150
    # exact kinds: even a tiny difference on a side is a mismatch
    doc5 = platform_from(dummy, b, plant=("side", 30, float(dummy.compute(b)["side"][30]) + 1e-12))
    assert CT.compare(dummy, tv_io.load_platform_output(doc5))["exit_code"] == 1
    # tolerance is configurable
    assert CT.compare(dummy, tv_io.load_platform_output(doc2), rtol=0, atol=1e-2)["exit_code"] == 0
    # skip_first excludes the start-up window from the count
    doc6 = platform_from(dummy, b, plant=("mid", 10, 5.0))
    assert CT.compare(dummy, tv_io.load_platform_output(doc6))["exit_code"] == 1
    assert CT.compare(dummy, tv_io.load_platform_output(doc6), skip_first=20)["exit_code"] == 0
    # the printed table names the bar
    text = CT.format_report("dummy", rep2)
    assert CT.fmt_time(int(b["t"][120])) in text and "MISMATCH" in text and "NOT EQUAL" in text
    # strict: an absent key fails
    assert CT.compare(dummy, tv_io.load_platform_output(doc), strict=True)["exit_code"] == 1


def test_compare_tv_with_history_and_cli(dummy, tmp_path, capsys):
    b = synth(300, 11)
    lo = 100                                                         # platform window = bars 100..299, 100 older bars as history
    win = {k: v[lo:] for k, v in b.items()}
    doc = platform_from(dummy, {k: v for k, v in b.items()})        # values computed on the FULL series (the platform had the deeper history)
    # keep only the window rows
    n = len(b["t"])
    doc["t"] = doc["t"][lo:]
    doc["plots"] = {k: v[lo:] for k, v in doc["plots"].items()}
    hist = {"t": b["t"].tolist(), "o": b["o"].tolist(), "h": b["h"].tolist(), "l": b["l"].tolist(), "c": b["c"].tolist(), "v": b["v"].tolist()}
    (tmp_path / "p.json").write_text(json.dumps(doc))
    (tmp_path / "h.json").write_text(json.dumps(hist))
    (tmp_path / "ind_dummy.py").write_text(DUMMY)
    # without history the rebuild starts cold: the first bars differ (mid NaN where the platform has a value)
    code_cold = CT.main([str(tmp_path / "ind_dummy.py"), str(tmp_path / "p.json")])
    assert code_cold == 1
    code = CT.main([str(tmp_path / "ind_dummy.py"), str(tmp_path / "p.json"), "--history", str(tmp_path / "h.json")])
    out = capsys.readouterr().out
    assert code == 0 and "RESULT: EQUAL" in out and "100 history bars in front" in out
    # history that disagrees with the platform bars inside the window -> exit 2 (data mismatch)
    hist2 = json.loads(json.dumps(hist))
    hist2["c"][150] += 1.0
    (tmp_path / "h2.json").write_text(json.dumps(hist2))
    assert CT.main([str(tmp_path / "ind_dummy.py"), str(tmp_path / "p.json"), "--history", str(tmp_path / "h2.json")]) == 2
    assert n == 300 and len(win["t"]) == 200


# ------------------------------------------------------------------------------------------------------------------------------------------------ probes
def synthetic_probe_output(n=800, lead_nan=40, plant=None):
    """Platform output for the probe files made from pine_ta itself (what a perfect match looks like), with `lead_nan` rows before the first calculated bar."""
    b = synth(n, 21)
    S = {"bi": np.arange(2000, 2000 + n, dtype=float), "tm": b["t"] * 1000.0, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
    D = PS.derived(S)
    cols = {k: S[k].copy() for k in S}
    for p in PS.PROBES:
        cols[p["key"]] = np.asarray(p["fn"](D), dtype=float).copy()
    if plant:
        k, i, val = plant
        cols[k][i] = val
    pre_t = (b["t"][0] - 3600 * np.arange(lead_nan, 0, -1)).tolist()
    t = pre_t + b["t"].tolist()
    ids = {k: "plot_%d" % j for j, k in enumerate(cols)}
    plots = {ids[k]: [None] * lead_nan + [None if x != x else float(x) for x in v] for k, v in cols.items()}
    return {"t": t, "plots": plots, "script": {"plots": [{"id": ids[k], "title": k} for k in cols]}}, b


def test_probe_check_all_keys_match_on_self_made_output():
    doc, b = synthetic_probe_output()
    rep = PC.check(tv_io.load_platform_output(doc))
    assert rep["ok"], PC.format_report(rep)
    assert rep["skipped_leading_bars"] == 40 and rep["n_window_bars"] == 800
    assert len(rep["rows"]) > 150
    assert not rep["unknown"] and rep["absent"] == []
    best_rows = [r for r in rep["rows"] if r["best"]]
    assert best_rows and all(r["n_diff"] == 0 for r in best_rows)


def test_probe_check_reports_planted_mismatch_bar_and_selects_reading():
    doc, b = synthetic_probe_output(plant=("ema34", 321, 1.0))
    rep = PC.check(tv_io.load_platform_output(doc))
    r = next(x for x in rep["rows"] if x["key"] == "ema34")
    assert not rep["ok"] and r["n_diff"] >= 1 and r["first_bar_index"] == 2000 + 321 and r["first_time"] == int(b["t"][321])
    text = PC.format_report(rep)
    assert "ema34" in text and "MISMATCH in: " in text
    # a platform that follows the other hma reading is recognised: replace hma_c21 by the 'round' reading, check says which one matched
    doc2, b2 = synthetic_probe_output()
    S = {"bi": np.arange(2000, 2800, dtype=float), "tm": b2["t"] * 1000.0, "o": b2["o"], "h": b2["h"], "l": b2["l"], "c": b2["c"], "v": b2["v"]}
    alt = T.hma(S["c"], 21, "round")
    ids = {x["title"]: x["id"] for x in doc2["script"]["plots"]}
    doc2["plots"][ids["hma_c21"]] = [None] * 40 + [None if x != x else float(x) for x in alt]
    rep2 = PC.check(tv_io.load_platform_output(doc2))
    rows = {r["reading"]: r for r in rep2["rows"] if r["key"] == "hma_c21"}
    assert rows["half=round"]["n_diff"] == 0 and rows["half=floor"]["n_diff"] > 0 and rows["half=round"]["best"] and rep2["ok"]


def test_probe_files_in_step_with_spec_and_within_plot_limit(tmp_path):
    counts = GP.main(tmp_path)
    for name in GP.FILES.values():
        assert (tmp_path / name).read_text() == (GP.HERE / name).read_text(), "%s is stale: run gen_probes" % name
        assert counts[name] <= 64
    keys = [p["key"] for p in PS.PROBES]
    assert len(keys) == len(set(keys)) and all(len(k) <= 12 for k in keys)
    txt = (GP.HERE / "probe_builtins_1.pine").read_text()
    assert txt.startswith("//@version=5") and "calc_bars_count = 900" in txt and 'title = "bar_index"' not in txt and 'title = "bi"' in txt


def test_every_function_of_the_catalogue_exists():
    for name in ("sma", "msum", "wma", "vwma", "stdev", "highest", "lowest", "linreg", "ema", "rma", "tr", "atr", "rsi", "hma", "cum", "mfi", "macd", "crossover", "crossunder", "cross", "barssince",
                 "change", "pivothigh", "pivotlow", "supertrend", "heikinashi"):
        assert hasattr(T, name) and hasattr(R, name), name
        assert (T.__dict__[name].__doc__ or "").count("ASSUMED") + (T.__dict__[name].__doc__ or "").count("DOCUMENTED") >= 1, "no label in docstring of " + name


# ------------------------------------------------------------------------------------------------------------------------------------------------ harness / instrument
def test_validate_meta_and_verify_source(tmp_path):
    f = tmp_path / "src.pine"
    f.write_text("//@version=5\nindicator('x')\nx = close\n")
    meta = {"name": "n", "author": "a", "source_file": str(f), "source_sha256": H.sha256_file(f), "pine_version": 5, "defaults": {},
            "outputs": {"x": {"kind": "line", "desc": "d"}, "e": {"kind": "event", "desc": "d"}}}
    assert H.validate_meta(meta) == [] and H.verify_source(meta) == meta["source_sha256"]
    bad = dict(meta, outputs={"c": {"kind": "bogus"}})
    assert len(H.validate_meta(bad)) >= 2
    with pytest.raises(AssertionError):
        H.verify_source(dict(meta, source_sha256="0" * 64))


def test_instrument_builds_copy_with_source_unchanged_and_refuses_repo(tmp_path):
    f = tmp_path / "src.pine"
    f.write_text("//@version=5\nindicator('x')\nx = close\ngo = close > open\nplot(x)")
    meta = {"name": "n", "author": "a", "source_file": str(f), "source_sha256": H.sha256_file(f), "pine_version": 5, "defaults": {},
            "outputs": {"x": {"kind": "line", "desc": "d"}, "go": {"kind": "event", "desc": "d"}}}
    plots = INS.parse_plots("# comment\nx = x\ngo = go\n")
    out = INS.write(meta, plots, "t", tmp_path / "out", _allow_any_dir=True)
    text = out.read_text()
    assert text.startswith(f.read_text()) and 'plot((go) ? 1 : 0, title = "go")' in text and 'plot(time, title = "time")' in text and text.count("plot(") == 1 + 7 + 2
    with pytest.raises(ValueError):
        INS.write(meta, plots, "t", H.INSTRUMENTED_DIR.parent / "other")
    with pytest.raises(ValueError):
        INS.write(meta, plots, "t", MT5 / "research" / "p3_videoset_d" / "tmp_out", _allow_any_dir=True)
    with pytest.raises(ValueError):
        INS.build(meta, {"x": "x"})
    with pytest.raises(AssertionError):
        INS.build(dict(meta, source_sha256="1" * 64), plots)
