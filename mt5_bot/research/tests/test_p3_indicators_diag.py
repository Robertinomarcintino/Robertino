"""Tests of the D4 diagnostic counting code (hand-built bars)."""
import sys
from pathlib import Path

import numpy as np

MT5 = Path(__file__).resolve().parents[2]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.p3_indicators import diag_breakout as D  # noqa: E402


def bars():
    o = np.full(40, 100.0); h = np.full(40, 101.0); l = np.full(40, 99.0); c = np.full(40, 100.0)
    h[:] = 101.0 - 0.01 * np.arange(40); l[:] = 99.0 + 0.01 * np.arange(40)   # no repeated highs / lows
    h[25], l[25], c[25] = 103.0, 98.0, 102.0                    # breaks the 20-bar high (101) and low (99) in one bar
    o[26], h[26], l[26], c[26] = 102.0, 105.0, 101.5, 104.0     # breaks the previous high (103) again
    c[29] = 103.0
    return o, h, l, c


def test_events_levels_and_repeat_rule():
    o, h, l, c = bars()
    A = np.full(40, 1.0)
    lg, sh = D.event_levels(o, h, l, A, "N20")
    assert np.nonzero(np.isfinite(lg))[0].tolist() == [25, 26] and abs(lg[25] - 100.95) < 1e-12 and lg[26] == 103.0
    assert np.nonzero(np.isfinite(sh))[0].tolist() == [25] and abs(sh[25] - 99.05) < 1e-12     # bar 26 does not touch the low
    assert np.nonzero(np.isfinite(D.drop_repeats(lg)))[0].tolist() == [25]        # bar 26 follows an event of the same side
    # nothing before 20 bars exist
    assert not np.isfinite(lg[:20]).any()
    # comparison lines: open + 0.5 A touched from below
    p5, s5 = D.event_levels(o, h, l, A, "P0.5")
    assert p5[25] == 100.5 and p5[3] == 100.5                      # high 100.97 >= 100.5
    assert s5[25] == 99.5
    p1, _ = D.event_levels(o, h, l, A, "P1.0")
    assert np.isnan(p1[3]) and p1[25] == 101.0                     # high 100.97 < 101.0; bar 25 high 103


def test_moves_and_shape():
    o, h, l, c = bars()
    A = np.full(40, 2.0)
    lg, sh = D.event_levels(o, h, l, A, "N20")
    m0 = D.moves(lg, 1, c, A, 0)
    assert m0[25] == (102.0 - lg[25]) / 2.0
    m4 = D.moves(lg, 1, c, A, 4)
    assert m4[25] == (c[29] - lg[25]) / 2.0
    ms = D.moves(sh, -1, c, A, 0)
    assert ms[25] == -(102.0 - sh[25]) / 2.0                          # short level 99, close 102: continuation negative
    assert np.isnan(D.moves(lg, 1, c, A, 39)[25])                   # beyond the data
    dep, rng = D.breakout_bar_shape(lg, 1, h, l, A)
    assert dep[25] == (lg[25] - 98.0) / 2.0 and rng[25] == 5.0 / 2.0
    assert np.isnan(dep[24])
    deps, _ = D.breakout_bar_shape(sh, -1, h, l, A)
    assert deps[25] == (103.0 - sh[25]) / 2.0


def test_summ_counts():
    s = D.summ([1.0, -1.0, 2.0], np.array([1, 1, 2]))
    assert s["n"] == 3 and abs(s["mean"] - 2 / 3) < 1e-12 and s["median"] == 1.0 and abs(s["share_pos"] - 2 / 3) < 1e-12
    assert D.summ([], np.array([]))["n"] == 0


def test_reeval_no_exit_in_fill_bar():
    n = 30
    o = np.full(n, 100.0); h = np.full(n, 100.0); l = np.full(n, 100.0); c = np.full(n, 100.0)
    nan = np.full(n, np.nan)
    # long filled at 102 in bar 5, stop 98; the fill bar's low is 97 (as run: stopped in the fill bar); bar 6 opens 99.5 and stays above
    o[5], h[5], l[5], c[5] = 100.0, 103.0, 97.0, 102.0
    o[6], h[6], l[6], c[6] = 99.5, 104.0, 99.0, 103.0
    px = D.reeval(o, h, l, c, nan, nan, 1, 5, 102.0, 98.0, np.nan, 5, False)
    assert px == c[9] or px == 100.0                                # no stop touched later: time exit at close of bar 9
    # next bar opens beyond the stop: exit at that open
    o[6], l[6] = 97.0, 96.0
    assert D.reeval(o, h, l, c, nan, nan, 1, 5, 102.0, 98.0, np.nan, 5, False) == 97.0
    # next bar touches the stop intrabar: exit at the stop
    o[6], l[6] = 99.0, 97.5
    assert D.reeval(o, h, l, c, nan, nan, 1, 5, 102.0, 98.0, np.nan, 5, False) == 98.0
    # channel trail applied at the fill bar's close: stop raised to 99.8, bar 6 low 99.0 exits at 99.8
    ecl = np.full(n, np.nan); ecl[5] = 99.8
    o[6], l[6] = 100.5, 99.0
    assert D.reeval(o, h, l, c, ecl, nan, 1, 5, 102.0, 98.0, np.nan, 256, True) == 99.8
    # short mirror
    o2, h2, l2, c2 = (-x for x in (o, l, h, c))
    assert D.reeval(o2, h2, l2, c2, nan, -ecl, -1, 5, -102.0, -98.0, np.nan, 256, True) == -99.8
