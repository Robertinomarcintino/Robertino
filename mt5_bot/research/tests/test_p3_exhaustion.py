"""Confirmed exhaustion S15 (programme v1.21 s3p): X conditions, the four entry variants, fills and cancellations, TM exit, 4 A skip per entry
reference, mirrored short side, twin-series no-look-ahead for every entry variant, one-position rule, small real-data smoke run.
Hand-made bars except the last test."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_exhaustion import kernel as KX  # noqa: E402
from research.p3_exhaustion import lib as L  # noqa: E402
from research.p3_exhaustion import signals as SG  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402

N = 140
X = 30


def scene(**over):
    """Flat bars at 100 (O=C=100, H=100.5, L=99.5), A = 1, EMA20 = 100, volume 100, except the candle X = bar 30:
    O 98.5, H 99.0, L 97.5, C 98.9 (range 1.5 A, stretch 2.5 A, close above the midpoint 98.25, lowest low of the window)."""
    o, h, l, c = (np.full(N, v) for v in (100.0, 100.5, 99.5, 100.0))
    o[X], h[X], l[X], c[X] = 98.5, 99.0, 97.5, 98.9
    d = {"o": o, "h": h, "l": l, "c": c, "A": np.ones(N), "ema": np.full(N, 100.0), "v": np.full(N, 100.0), "trend": np.ones(N, bool)}
    d.update(over)
    return d


def after(d, k, o=None, h=None, l=None, c=None):
    """Set the bar X+k; unspecified fields are quiet values inside (97.6, 99.1): O 98.9, H 99.0, L 98.6, C 98.9."""
    i = X + k
    d["o"][i], d["h"][i], d["l"][i], d["c"][i] = (98.9 if o is None else o, 99.0 if h is None else h, 98.6 if l is None else l,
                                                     98.9 if c is None else c)
    return d


def quiet(d, upto=12):
    for k in range(1, upto):
        after(d, k)
    return d


def flags(d):
    return SG.x_flags(d["o"], d["h"], d["l"], d["c"], d["A"], d["ema"], d["v"])


def rows(d):
    return SG.rows_long(d["o"], d["h"], d["l"], d["c"], d["A"], d["ema"], d["v"], d["trend"])


def row(df, entry):
    r = df[(df["entry"] == entry) & (df["x_idx"] == X)]               # the candle X only (a bar that breaks its low can be an X itself)
    return r.iloc[0] if len(r) else None


# ------------------------------------------------------------------------------------------------ X conditions
def test_x_baseline_fires_once_with_d2_only():
    f = flags(scene())
    assert np.nonzero(f["is_x"])[0].tolist() == [X]
    assert f["d2"][X] and not f["d3"][X]


@pytest.mark.parametrize("low,high,expect", [(98.0, 99.0, True), (98.001, 99.0, False)])
def test_stretch_d2_boundary(low, high, expect):
    d = scene()
    d["l"][X], d["h"][X], d["c"][X] = low, high + 0.5, high + 0.4        # keep range >= 1.5, close in the upper half
    assert bool(flags(d)["d2"][X]) is expect                              # EMA20 - low >= 2 A: exactly 2.0 counts


def test_stretch_d3_boundary():
    for low, expect in ((97.0, True), (97.001, False)):
        d = scene()
        d["l"][X], d["h"][X], d["c"][X] = low, low + 1.6, low + 1.5
        assert bool(flags(d)["d3"][X]) is expect


@pytest.mark.parametrize("high,expect", [(99.0, True), (98.999, False)])
def test_range_1_5_a_boundary(high, expect):
    d = scene()
    d["h"][X], d["c"][X] = high, 98.9
    assert bool(flags(d)["is_x"][X]) is expect


def test_low_must_be_the_lowest_of_20_bars_including_x_ties_allowed():
    d = scene()
    d["l"][X - 19] = 97.4                                                # inside the 20-bar window (bars 11..30)
    assert not flags(d)["is_x"][X]
    d["l"][X - 19] = 97.5                                                # tie
    assert flags(d)["is_x"][X]
    d["l"][X - 20], d["l"][X - 19] = 97.0, 99.5                           # bar 10 is outside the window
    assert flags(d)["is_x"][X]


def test_close_in_upper_half_midpoint_counts():
    d = scene()
    d["c"][X] = 98.25
    assert flags(d)["is_x"][X]
    d["c"][X] = 98.2499
    assert not flags(d)["is_x"][X]


def test_volume_v1_is_twice_the_mean_of_the_20_bars_before_x():
    d = scene()
    d["v"][X] = 200.0
    assert flags(d)["v1"][X]
    d["v"][X] = 199.9
    assert not flags(d)["v1"][X]
    d["v"][X] = 200.0
    d["v"][X - 1] = 110.0                                                # mean of the 20 before X rises to 100.5: 200 < 201
    assert not flags(d)["v1"][X]
    d["v"][X] = 2000.0
    assert flags(d)["v1"][X] and flags(d)["is_x"][X]                      # V0 candles are unaffected by the volume
    d["v"][X] = 1.0
    assert flags(d)["is_x"][X] and not flags(d)["v1"][X]


# ------------------------------------------------------------------------------------------------ signal rows
def test_rows_of_the_four_entries_and_their_prices():
    d = quiet(scene())
    after(d, 2, c=99.3, h=99.4)                                          # confirms N2 on bar X+2 (close above 99.1)
    r = rows(d)
    n0, n1, n2, n3 = (row(r, e) for e in SG.ENTRIES)
    assert n0.i_sig == X and n0.entry_type == "market" and n0.stop_price == pytest.approx(97.25)
    assert n1.i_sig == X and n1.entry_type == "stop" and n1.entry_price == pytest.approx(99.1) and n1.expire_bars == 3
    assert n2.i_sig == X + 2 and n2.entry_type == "market"
    assert n3.i_sig == X + 2 and n3.entry_type == "limit" and n3.entry_price == pytest.approx(99.0) and n3.expire_bars == 6


@pytest.mark.parametrize("k,expect", [(1, True), (2, True), (3, True), (4, False)])
def test_n2_confirmation_on_bars_1_2_3_but_not_4(k, expect):
    d = quiet(scene())
    after(d, k, c=99.3, h=99.4)
    r = rows(d)
    assert (row(r, "N2") is not None) is expect and (row(r, "N3") is not None) is expect
    if expect:
        assert row(r, "N2").i_sig == X + k


def test_n2_close_must_exceed_the_trigger_strictly():
    d = quiet(scene())
    after(d, 1, c=99.1, h=99.2)
    assert row(rows(d), "N2") is None


def test_n2_uses_the_first_confirming_bar():
    d = quiet(scene())
    after(d, 2, c=99.3, h=99.4)
    after(d, 3, c=99.5, h=99.6)
    assert row(rows(d), "N2").i_sig == X + 2


def test_n2_needs_no_bar_since_x_below_the_low_of_x_including_the_confirming_bar():
    d = quiet(scene())
    after(d, 1, l=97.4)
    after(d, 2, c=99.3, h=99.4)
    assert row(rows(d), "N2") is None
    d = quiet(scene())
    after(d, 2, c=99.3, h=99.4, l=97.4)                                  # the confirming bar itself trades below low X
    assert row(rows(d), "N2") is None
    d = quiet(scene())
    after(d, 2, c=99.3, h=99.4, l=97.5)                                  # equal to the low: not below
    assert row(rows(d), "N2") is not None


def test_n1_expiry_follows_the_first_bar_below_the_low():
    d = quiet(scene())
    assert row(rows(d), "N1").expire_bars == 3
    after(d, 2, l=97.4)
    assert row(rows(d), "N1").expire_bars == 2                           # alive up to and including that bar (fill checked first)
    after(d, 2)
    after(d, 5, l=97.4)
    assert row(rows(d), "N1").expire_bars == 3


def test_n3_expiry_counts_from_the_n2_bar():
    d = quiet(scene())
    after(d, 1, c=99.3, h=99.4)
    assert row(rows(d), "N3").expire_bars == 6
    after(d, 4, l=97.4)                                                  # break 3 bars after the N2 bar
    assert row(rows(d), "N3").expire_bars == 3
    after(d, 4)
    after(d, 9, l=97.4)                                                  # break 8 bars after: capped at 6
    assert row(rows(d), "N3").expire_bars == 6


# ------------------------------------------------------------------------------------------------ kernel scenes
def run(d, entry, exit_="E1", sp=0.0, ema=None, skip_a=core.SKIP_A):
    r = rows(d)
    sf = r[(r["entry"] == entry) & (r["x_idx"] == X)].reset_index(drop=True)
    sa = KX.signal_arrays(sf)
    n = len(d["o"])
    swh, swl = core.swing_known(d["h"], d["l"])
    res = KX.run_arrays(d["o"], d["h"], d["l"], d["c"], np.full(n, sp), np.ones(n, bool), swh, swl, d["ema"] if ema is None else ema, sa, exit_,
                        skip_a=skip_a)
    return res


def test_n0_fills_the_next_open_and_reaches_the_target():
    d = quiet(scene())
    d["o"][X + 1] = 98.9
    after(d, 3, h=103.0, l=98.6)                                          # 2 R target: fill 98.9, stop 97.25 -> R 1.65, target 102.2
    res = run(d, "N0")
    assert res.status[0] == core.ST_OK and res.i_ent[0] == X + 1 and res.fill[0] == pytest.approx(98.9)
    assert res.reason[0] == core.RS_TARGET and res.i_exit[0] == X + 3


def test_n1_fills_at_the_order_price_when_touched():
    d = quiet(scene())
    after(d, 2, o=98.9, h=99.3, l=98.8, c=99.2)
    after(d, 3, h=104.0)
    res = run(d, "N1")
    assert res.status[0] == core.ST_OK and res.i_ent[0] == X + 2 and res.fill[0] == pytest.approx(99.1)
    assert res.reason[0] == core.RS_TARGET


def test_n1_fills_at_the_open_when_the_bar_opens_above_the_order():
    d = quiet(scene())
    after(d, 1, o=99.6, h=99.8, l=99.4, c=99.7)
    res = run(d, "N1")
    assert res.status[0] == core.ST_OK and res.i_ent[0] == X + 1 and res.fill[0] == pytest.approx(99.6)
    res = run(d, "N1", sp=0.05)                                           # plus the spread
    assert res.fill[0] == pytest.approx(99.65)


def test_n1_not_filled_after_an_earlier_bar_traded_below_the_low_of_x():
    d = quiet(scene())
    after(d, 1, l=97.4)                                                   # breaks the low, no fill (high 99.0 < 99.1)
    after(d, 2, o=98.9, h=99.5, l=98.8, c=99.4)                           # would have filled
    res = run(d, "N1")
    assert res.status[0] == core.ST_NOFILL
    d = quiet(scene())
    after(d, 2, l=97.4)                                                   # same but the break comes after the 3-bar window's fill chance
    after(d, 3, o=98.9, h=99.5, l=98.8, c=99.4)
    assert run(d, "N1").status[0] == core.ST_NOFILL
    d = quiet(scene())
    after(d, 4, o=98.9, h=99.5, l=98.8, c=99.4)                           # after the 3 bars: expired
    assert run(d, "N1").status[0] == core.ST_NOFILL


def test_fill_bar_touching_the_protective_stop_is_a_loss_and_not_a_win():
    d = quiet(scene())
    after(d, 1, o=98.9, h=103.0, l=97.0, c=102.0)                         # fills at 99.1, touches the stop 97.25 and the 2 R target
    res = run(d, "N1")
    assert res.status[0] == core.ST_OK and res.reason[0] == core.RS_STOP and res.i_exit[0] == X + 1
    assert res.exit_px[0] == pytest.approx(97.25) and res.exit_px[0] < res.fill[0]


def hi(d, k):
    """A bar that stays above the N3 limit 99.0 (never touches it, never trades below the low of X)."""
    return after(d, k, o=99.5, h=99.6, l=99.3, c=99.5)


def n3_scene(first_touch):
    """N2 confirmation on X+1; the limit 99.0 lives on X+2..X+7; bar X+first_touch is the first to touch it (quiet bars below the order price)."""
    d = quiet(scene(), 20)
    after(d, 1, c=99.3, h=99.4)
    for k in range(2, 12):
        hi(d, k)
    after(d, first_touch, o=99.2, h=99.3, l=98.9, c=99.1)
    after(d, first_touch + 1, h=103.0)
    return d


def test_n3_limit_fill_expiry_and_stop_in_the_break_bar():
    res = run(n3_scene(3), "N3")
    assert res.status[0] == core.ST_OK and res.i_ent[0] == X + 3 and res.fill[0] == pytest.approx(99.0)
    assert run(n3_scene(7), "N3").status[0] == core.ST_OK                  # the 6th bar after the N2 bar (X+7) still fills
    assert run(n3_scene(8), "N3").status[0] == core.ST_NOFILL              # the 7th is too late: expired
    assert run(n3_scene(2), "N3").i_ent[0] == X + 2                        # the bar right after the N2 bar


def test_n3_cancel_by_a_trade_below_the_low_fills_first_then_stops():
    d = n3_scene(9)
    after(d, 3, o=99.5, h=99.6, l=97.0, c=98.0)                           # falls through the limit and below the low of X
    res = run(d, "N3")
    assert row(rows(d), "N3").expire_bars == 2                            # alive up to and including that bar
    assert res.status[0] == core.ST_OK and res.fill[0] == pytest.approx(99.0) and res.reason[0] == core.RS_STOP and res.i_exit[0] == X + 3
    d = n3_scene(9)
    after(d, 2, o=99.5, h=99.6, l=99.3, c=99.5)
    after(d, 3, o=99.5, h=99.6, l=97.0, c=98.0)
    after(d, 4, o=99.2, h=99.3, l=98.9, c=99.1)                           # a later touch would fill, but the order is gone after the break bar
    res = run(d, "N3")
    assert res.i_ent[0] == X + 3                                          # taken (and stopped) in the break bar, not again later
    assert (res.status == core.ST_OK).sum() == 1


def test_tm_target_is_the_ema20_before_the_entry_and_stays_fixed():
    d = quiet(scene())
    ema = np.full(N, 100.0)
    ema[X + 1:] = 110.0                                                   # moves away after the entry bar's predecessor
    after(d, 1, o=98.9)
    after(d, 2, h=99.5)
    after(d, 3, h=100.2)                                                  # reaches 100.0, never the later EMA
    res = run(d, "N0", "TM", ema=ema)
    assert res.status[0] == core.ST_OK and res.reason[0] == core.RS_TARGET
    assert res.tgt_px[0] == pytest.approx(100.0) and res.exit_px[0] == pytest.approx(100.0) and res.i_exit[0] == X + 3


def test_tm_skipped_when_the_target_is_under_half_r():
    d = quiet(scene())
    ema = np.full(N, 99.5)                                                # gain 99.5 - 98.9 = 0.6 < 0.5 * 1.65
    assert run(d, "N0", "TM", ema=ema).status[0] == KX.ST_TMR
    ema = np.full(N, 99.8)                                                # 0.9 >= 0.825
    assert run(d, "N0", "TM", ema=ema).status[0] == core.ST_OK


def test_tm_time_exit_after_32_bars():
    d = quiet(scene(), 50)
    for k in range(1, 50):
        after(d, k, h=99.2, l=98.6, c=98.9)
    res = run(d, "N0", "TM")
    assert res.status[0] == core.ST_OK and res.reason[0] == core.RS_TIME and res.i_exit[0] - res.i_ent[0] + 1 == 32


def sig_frame(i, entry_type, price, stop, c_i=98.9, expire=3):
    return pd.DataFrame({"i_sig": [i], "side": [1], "entry_type": [entry_type], "entry_price": [price], "stop_price": [stop],
                         "expire_bars": [float(expire)], "A": [1.0]})


def run_sig(d, sf, exit_="E1"):
    n = len(d["o"])
    swh, swl = core.swing_known(d["h"], d["l"])
    return KX.run_arrays(d["o"], d["h"], d["l"], d["c"], np.zeros(n), np.ones(n, bool), swh, swl, d["ema"], KX.signal_arrays(sf), exit_)


def test_four_a_skip_uses_the_entry_reference_close_for_market_and_order_price_for_pending():
    d = quiet(scene())                                                    # close of X = 98.9, order price 99.1
    stop = 94.95                                                          # 3.95 A below the close, 4.15 A below the order
    assert run_sig(d, sig_frame(X, "market", np.nan, stop)).status[0] == core.ST_OK
    assert run_sig(d, sig_frame(X, "stop", 99.1, stop)).status[0] == core.ST_FAR
    assert run_sig(d, sig_frame(X, "stop", 99.1, 95.15)).status[0] != core.ST_FAR
    assert run_sig(d, sig_frame(X, "market", np.nan, 94.85)).status[0] == core.ST_FAR
    assert run_sig(d, sig_frame(X, "limit", 99.0, 94.95)).status[0] == core.ST_FAR       # 4.05 from the limit price
    assert run_sig(d, sig_frame(X, "limit", 99.0, 95.05)).status[0] != core.ST_FAR


def test_one_position_rule_blocks_overlapping_signals():
    d = quiet(scene(), 40)
    for k in range(1, 40):
        after(d, k, h=99.2, l=98.6)                                       # long trade that lives for a long time (no target, no stop)
    sf = pd.concat([sig_frame(X, "market", np.nan, 97.25), sig_frame(X + 2, "market", np.nan, 97.25),
                    sig_frame(X + 3, "stop", 99.15, 97.25)], ignore_index=True)
    res = run_sig(d, sf)
    assert res.status[0] == core.ST_OK and res.status[1] == core.ST_BLOCKED and res.status[2] == core.ST_BLOCKED
    d = quiet(scene(), 40)
    after(d, 1, h=99.0)
    sf = pd.concat([sig_frame(X, "stop", 99.1, 97.25, expire=3), sig_frame(X + 1, "market", np.nan, 97.25)], ignore_index=True)
    assert run_sig(d, sf).status[1] == core.ST_BLOCKED                  # a pending order also holds the instrument


# ------------------------------------------------------------------------------------------------ short side
def mirror(d):
    """Mirror about 100: every price p -> 200 - p; high and low swap."""
    m = dict(d)
    m["o"], m["h"], m["l"], m["c"] = 200 - d["o"], 200 - d["l"], 200 - d["h"], 200 - d["c"]
    m["ema"] = 200 - d["ema"]
    return m


def frame_of(d):
    return pd.DataFrame({"open": d["o"], "high": d["h"], "low": d["l"], "close": d["c"], "tick_volume": d["v"], "time": np.arange(len(d["o"])) * 3600})


def test_short_side_by_hand_prices():
    d = mirror(quiet(scene()))
    after_m = dict(d)
    f = frame_of(d)
    sig = SG.build(f, d["A"], d["ema"], np.zeros(N, bool), np.ones(N, bool))
    assert set(sig["side"]) == {-1}
    n0, n1 = row(sig, "N0"), row(sig, "N1")
    assert n0.stop_price == pytest.approx(102.75)                         # high of X' 102.5 + 0.25 A
    assert n1.entry_type == "stop" and n1.entry_price == pytest.approx(100.9) and n1.i_sig == X     # low of X' 101.0 - 0.1 A
    assert bool(n0.trend_ok)                                              # short side reads the swapped flag
    sig2 = SG.build(f, d["A"], d["ema"], np.ones(N, bool), np.zeros(N, bool))
    assert not row(sig2, "N0").trend_ok


def test_short_trades_mirror_long_trades_for_every_entry_and_exit():
    for entry, setup in (("N0", lambda d: None), ("N1", lambda d: after(d, 2, o=98.9, h=99.3, l=98.8, c=99.2)),
                         ("N2", lambda d: after(d, 2, c=99.3, h=99.4)), ("N3", lambda d: (after(d, 1, c=99.3, h=99.4), after(d, 3, o=99.2, h=99.3, l=98.9, c=99.1)))):
        for ex in ("E1", "E2", "E3", "TM"):
            d = quiet(scene(), 20)
            setup(d)
            after(d, 5, h=103.5, l=98.6, c=102.0)
            for k in range(6, 20):
                after(d, k, h=100.0 + (k % 3), l=99.0, c=99.5)
            long = run(d, entry, ex)
            dm = mirror(d)
            sig = SG.build(frame_of(dm), dm["A"], dm["ema"], np.zeros(N, bool), np.ones(N, bool))
            sf = sig[(sig["entry"] == entry) & (sig["x_idx"] == X)].reset_index(drop=True)
            n = N
            swh, swl = core.swing_known(dm["h"], dm["l"])
            short = KX.run_arrays(dm["o"], dm["h"], dm["l"], dm["c"], np.zeros(n), np.ones(n, bool), swh, swl, dm["ema"], KX.signal_arrays(sf), ex)
            assert short.status[0] == long.status[0], (entry, ex)
            if long.status[0] == core.ST_OK:
                assert short.fill[0] == pytest.approx(200 - long.fill[0]) and short.exit_px[0] == pytest.approx(200 - long.exit_px[0])
                assert short.i_ent[0] == long.i_ent[0] and short.i_exit[0] == long.i_exit[0] and short.reason[0] == long.reason[0]


# ------------------------------------------------------------------------------------------------ twin series, no look-ahead
def random_series(seed, n=1500):
    rng = np.random.default_rng(seed)
    r = rng.standard_t(3, n) * 0.8
    c = 100 + np.cumsum(r)
    o = np.r_[c[0], c[:-1]] + rng.normal(0, 0.1, n)
    h = np.maximum(o, c) + np.abs(rng.standard_t(3, n)) * 0.4
    l = np.minimum(o, c) - np.abs(rng.standard_t(3, n)) * 0.4
    v = rng.integers(50, 200, n).astype(float) * np.where(rng.random(n) < 0.1, 4, 1)
    return o, h, l, c, v


def frame_arrays(o, h, l, c, v):
    n = len(o)
    f = pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "tick_volume": v, "time": np.arange(n) * 3600})
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    A = pd.Series(tr).rolling(20, min_periods=20).mean().to_numpy()
    ema = pd.Series(c).ewm(span=20, adjust=False, min_periods=20).mean().to_numpy()
    return f, A, ema


def trades_of(series, seed_trend, entry, ex, upto=None):
    o, h, l, c, v = series
    f, A, ema = frame_arrays(o, h, l, c, v)
    up = np.random.default_rng(seed_trend).random(len(o)) < 0.5
    sig = SG.build(f, A, ema, up, ~up)
    sf = sig[sig["entry"] == entry]
    n = len(o)
    swh, swl = core.swing_known(h, l)
    res = KX.run_arrays(o, h, l, c, np.full(n, 0.02), np.ones(n, bool), swh, swl, ema, KX.signal_arrays(sf), ex)
    ok = res.status == core.ST_OK
    return res, ok, sf


@pytest.mark.parametrize("entry", SG.ENTRIES)
@pytest.mark.parametrize("ex", ["TM", "E1", "E3"])
def test_twin_series_no_look_ahead(entry, ex):
    T = 900
    total, same, checked = 0, 0, 0
    for seed in range(14):
        a = random_series(seed)
        b = tuple(np.r_[x[:T], y[T:]] for x, y in zip(a, random_series(seed + 100)))      # identical to bar T - 1, different afterwards
        ra, oka, sfa = trades_of(a, seed, entry, ex)
        rb, okb, sfb = trades_of(b, seed, entry, ex)
        # the trend flags differ after T too (same rng stream shape), so only trades fully decided before T are compared
        for res, ok, sf, name in ((ra, oka, sfa, "a"), (rb, okb, sfb, "b")):
            pass
        da = {(int(sfa.iloc[k].i_sig), int(sfa.iloc[k].side)): k for k in np.nonzero(oka & (ra.i_exit < T))[0]}
        db = {(int(sfb.iloc[k].i_sig), int(sfb.iloc[k].side)): k for k in np.nonzero(okb & (rb.i_exit < T))[0]}
        total += len(da)
        assert da.keys() == db.keys(), (entry, ex, seed)
        for key, k in da.items():
            j = db[key]
            assert ra.fill[k] == rb.fill[j] and ra.exit_px[k] == rb.exit_px[j] and ra.i_ent[k] == rb.i_ent[j] and ra.i_exit[k] == rb.i_exit[j]
            checked += 1
    assert checked > 5                                                    # the test is not vacuous


# ------------------------------------------------------------------------------------------------ real data
def test_small_real_data_smoke_run(tmp_path):
    from research.p3_atlas import common as C
    try:
        from research.p3_exhaustion import run_exhaustion as R
        C.cost_tables()
    except Exception as e:                                                # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "3", "--tfs", "D1", "--out", str(tmp_path), "--nproc", "1", "--n-sets", "10", "--no-registry"])
    t = pd.read_csv(tmp_path / "tables" / "x15_definitions.csv.gz", comment="#")
    assert (t.groupby("cell").size() == 128).all()
    assert set(t["entry"]) == set(SG.ENTRIES) and set(t["exit"]) == {"TM", "E1", "E2", "E3"}
    assert t["n_all"].fillna(0).sum() > 0
    assert len(L.definitions()) == 128
