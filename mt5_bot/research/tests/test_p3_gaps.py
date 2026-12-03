"""Gap rules and gap map (programme v1.27 s3t): gap detection at the 0.1 A edge, band edges, INSIDE/OUTSIDE at the edge, trend relation, fill on the gap day,
FADE target and stop, FOLLOW stop floor and cap, G1 / G5 exits, stop-first on D1, no-look-ahead twin tests, mirror symmetry, eligibility, H1 break events,
part-A guard of the descriptive part, small real-data smoke run."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

MT5 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MT5))

from research.p3_gaps import gapmap as GM  # noqa: E402
from research.p3_gaps import gaps as G  # noqa: E402
from research.p3_gaps import kernel as KG  # noqa: E402
from research.p3_gaps import lib as L  # noqa: E402
from research.p3_setups.sim import core  # noqa: E402

DAY = 86400
J = 30                       # gap bar in the hand-made series


def flat(n=40):
    """Flat D1 bars: open = close = 100, range 99..101, so A (Wilder ATR 14) is exactly 2 from bar 13 on."""
    return (np.full(n, 100.0), np.full(n, 101.0), np.full(n, 99.0), np.full(n, 100.0))


def gap_at(open_t, n=40, h=None, l=None, c=None, j=J):
    o, hh, ll, cc = flat(n)
    o[j] = open_t
    hh[j] = open_t + 0.5 if h is None else h
    ll[j] = open_t - 0.5 if l is None else l
    cc[j] = open_t if c is None else c
    return o, hh, ll, cc


def ga(o, h, l, c):
    A = G.atr14(h, l, c)
    e50, e200 = G.emas(c)
    return G.gap_arrays(o, h, l, c, A, e50, e200)


def test_atr_of_the_flat_series_is_two():
    o, h, l, c = flat()
    assert np.allclose(G.atr14(h, l, c)[13:], 2.0)


@pytest.mark.parametrize("op,direction", [(100.2, 1), (100.19, 0), (99.8, -1), (99.81, 0), (100.0, 0)])
def test_gap_detection_at_the_edge_of_a_tenth_of_A(op, direction):
    g = ga(*gap_at(op))
    assert g["dir"][J] == direction


@pytest.mark.parametrize("g_abs,band", [(0.2, 0), (0.49, 0), (0.5, 1), (0.99, 1), (1.0, 2), (1.99, 2), (2.0, 3), (3.99, 3), (4.0, 4), (9.0, 4)])
@pytest.mark.parametrize("sgn", [1, -1])
def test_band_edges_both_directions(g_abs, band, sgn):
    g = ga(*gap_at(100.0 + sgn * g_abs))
    assert g["dir"][J] == sgn and g["band"][J] == band


def test_inside_outside_at_the_edge_of_the_previous_range():
    # previous bar range 99..101, so the open at 101.0 is still inside, 101.02 is outside
    assert ga(*gap_at(101.0))["loc"][J] == 0
    assert ga(*gap_at(101.02))["loc"][J] == 1
    assert ga(*gap_at(99.0))["loc"][J] == 0
    assert ga(*gap_at(98.98))["loc"][J] == 1


def rising(n=260):
    c = 100.0 + 0.1 * np.arange(n)
    return c.copy(), c + 1.0, c - 1.0, c.copy()


def test_trend_relation_with_against_neutral():
    o, h, l, c = rising()
    j = 250
    o[j] = c[j - 1] + 2.0                                       # gap up in an up trend
    assert ga(o, h, l, c)["rel"][j] == 0                        # WITH
    o2, h2, l2, c2 = rising()
    o2[j] = c2[j - 1] - 2.0
    assert ga(o2, h2, l2, c2)["rel"][j] == 1                    # gap down in an up trend: AGAINST
    o3, h3, l3, c3 = flat(260)
    o3[j] = 102.0
    assert ga(o3, h3, l3, c3)["rel"][j] == 2                    # no trend: NEUTRAL
    # the EMAs are not defined before 200 bars: NEUTRAL
    o4, h4, l4, c4 = rising(150)
    o4[140] = c4[139] + 2.0
    assert ga(o4, h4, l4, c4)["rel"][140] == 2


def test_run_in_types():
    o, h, l, c = flat()
    c[J - 1] = 100.0 + 3.0                                       # close[t-1] - close[t-6] = 3 >= 1 A (A = 2) -> but close of t-1 also moves A; use sign only
    h[J - 1] = 103.5
    l[J - 1] = 99.0
    o[J] = c[J - 1] + 1.0                                        # gap up after a rise
    g = ga(o, h, l, c)
    assert g["dir"][J] == 1 and g["runin"][J] == 0                # continuation
    o[J] = c[J - 1] - 1.0
    g = ga(o, h, l, c)
    assert g["dir"][J] == -1 and g["runin"][J] == 1               # gap down after a rise: reversal
    o2, h2, l2, c2 = flat()
    o2[J] = 101.0
    assert ga(o2, h2, l2, c2)["runin"][J] == 2                    # plain


def test_fill_offsets_same_day_later_day_never_and_short_tail():
    o, h, l, c = gap_at(101.0, n=60)
    h[J], l[J] = 101.5, 99.9                                      # gap up, day 0 low 99.9 <= close[t-1] = 100 -> filled on the gap day
    d = ga(o, h, l, c)
    f, half = G.fill_offsets(o, h, l, c, d["dir"], d["c_prev"])
    assert f[J] == 0 and half[J] == 0
    o, h, l, c = gap_at(101.0, n=60, l=100.6, h=101.5)
    l[J + 1:] = 100.8
    l[J + 3] = 99.5                                               # filled on day 3
    d = ga(o, h, l, c)
    f, half = G.fill_offsets(o, h, l, c, d["dir"], d["c_prev"])
    assert f[J] == 3 and half[J] == 3                             # the middle (100.5) is first reached on day 3 as well
    o, h, l, c = gap_at(101.0, n=60, l=100.6, h=101.5)
    l[J + 1:] = 100.2                                             # never reaches 100 within 20 bars, half (100.5) reached on day 1
    d = ga(o, h, l, c)
    f, half = G.fill_offsets(o, h, l, c, d["dir"], d["c_prev"])
    assert f[J] == -1 and half[J] == 1
    o, h, l, c = gap_at(101.0, n=45)
    d = ga(o, h, l, c)
    f, _ = G.fill_offsets(o, h, l, c, d["dir"], d["c_prev"])
    assert f[J] == -2                                             # 45 - 30 = 15 < 20 bars of data: dropped


def test_fill_gap_down_uses_the_high():
    o, h, l, c = gap_at(99.0, n=60, h=99.4, l=98.5)
    h[J + 1:] = 99.6
    h[J + 2] = 100.0
    d = ga(o, h, l, c)
    f, _ = G.fill_offsets(o, h, l, c, d["dir"], d["c_prev"])
    assert f[J] == 2


# ------------------------------------------------------------------ kernel
def run(o, h, l, c, side, kind, A, cprev, maxb, j=J, sp=0.0):
    n = len(o)
    return KG.run_arrays(o, h, l, c, np.full(n, sp), np.ones(n, bool), [j], [side], [kind], [A], [cprev], [maxb])


def test_fade_target_is_the_previous_close_and_the_stop_is_one_A():
    o, h, l, c = gap_at(101.0, h=101.5, l=99.5, c=100.2)           # gap up, FADE = short, target 100, stop 103
    r = run(o, h, l, c, -1, 0, 2.0, 100.0, 1)
    assert r.status[0] == core.ST_OK and r.reason[0] == core.RS_TARGET and r.exit_px[0] == 100.0
    assert r.dist[0] == pytest.approx(2.0) and r.fill[0] == 101.0
    o, h, l, c = gap_at(101.0, h=103.2, l=100.5, c=102.0)          # stop hit, target not
    r = run(o, h, l, c, -1, 0, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(103.0)


def test_fade_gap_down_long_target_and_stop():
    o, h, l, c = gap_at(99.0, h=100.3, l=98.5, c=99.5)
    r = run(o, h, l, c, 1, 0, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_TARGET and r.exit_px[0] == pytest.approx(100.0) and r.fill[0] == 99.0
    o, h, l, c = gap_at(99.0, h=99.4, l=96.8, c=97.5)
    r = run(o, h, l, c, 1, 0, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(97.0)


def test_stop_first_on_d1_when_stop_and_target_are_both_inside_the_bar():
    o, h, l, c = gap_at(101.0, h=103.5, l=99.5, c=100.0)
    r = run(o, h, l, c, -1, 0, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_STOP                             # the stop is taken first


def test_fade_without_touch_exits_at_the_close_of_the_gap_day_g1():
    o, h, l, c = gap_at(101.0, h=101.6, l=100.4, c=100.8)
    r = run(o, h, l, c, -1, 0, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_TIME and r.i_exit[0] == J and r.exit_px[0] == pytest.approx(100.8)


def test_g5_holds_five_bars_and_exits_at_the_close_of_the_fifth():
    o, h, l, c = gap_at(101.0, h=101.6, l=100.4, c=100.8)
    for k in range(1, 6):
        o[J + k], h[J + k], l[J + k], c[J + k] = 100.9, 101.2, 100.6, 100.9 + 0.01 * k
    r = run(o, h, l, c, -1, 0, 2.0, 100.0, 5)
    assert r.reason[0] == core.RS_TIME and r.i_exit[0] == J + 4
    r1 = run(o, h, l, c, -1, 0, 2.0, 100.0, 1)
    assert r1.i_exit[0] == J


def test_follow_stop_at_previous_close_with_floor_and_cap():
    # gap up 1.5 (r = 0.75): stop at close[t-1] = 100, distance 1.5 (floor 0.5 A = 1 not binding)
    o, h, l, c = gap_at(101.5, h=102.0, l=100.9, c=101.8)
    r = run(o, h, l, c, 1, 1, 2.0, 100.0, 1)
    assert r.dist[0] == pytest.approx(1.5) and not r.floored[0]
    # gap up 0.5 (r = 0.25): distance 0.5 < floor 1.0: floored to 0.5 A
    o, h, l, c = gap_at(100.5, h=101.0, l=100.2, c=100.8)
    r = run(o, h, l, c, 1, 1, 2.0, 100.0, 1)
    assert r.dist[0] == pytest.approx(1.0) and r.floored[0]
    # gap up 10 (5 A): cap 4 A = 8
    o, h, l, c = gap_at(110.0, h=110.5, l=109.5, c=110.2)
    r = run(o, h, l, c, 1, 1, 2.0, 100.0, 1)
    assert r.dist[0] == pytest.approx(8.0)
    # the stop is hit
    o, h, l, c = gap_at(101.5, h=102.0, l=99.5, c=100.5)
    r = run(o, h, l, c, 1, 1, 2.0, 100.0, 1)
    assert r.reason[0] == core.RS_STOP and r.exit_px[0] == pytest.approx(100.0)


def test_follow_gap_down_is_short():
    o, h, l, c = gap_at(98.5, h=99.0, l=98.0, c=98.2)
    r = run(o, h, l, c, -1, 1, 2.0, 100.0, 1)
    assert r.status[0] == core.ST_OK and r.dist[0] == pytest.approx(1.5) and r.exit_px[0] == pytest.approx(98.2)


def test_spread_is_paid_on_the_buy_side():
    o, h, l, c = gap_at(99.0, h=100.3, l=98.5, c=99.5)
    r = run(o, h, l, c, 1, 0, 2.0, 100.0, 1, sp=0.1)
    assert r.fill[0] == pytest.approx(99.1)


def test_one_position_per_definition_blocks_an_overlapping_signal():
    o, h, l, c = gap_at(101.0, h=101.6, l=100.4, c=100.8)
    o[J + 1], h[J + 1], l[J + 1], c[J + 1] = 101.5, 102.0, 101.0, 101.4
    n = len(o)
    r = KG.run_arrays(o, h, l, c, np.zeros(n), np.ones(n, bool), [J, J + 1], [-1, -1], [0, 0], [2.0, 2.0], [100.0, 100.0], [5, 1])
    assert r.status[0] == core.ST_OK and r.status[1] == core.ST_BLOCKED


# ------------------------------------------------------------------ definitions
def test_144_definitions_unique_ids():
    ds = L.definitions()
    assert len(ds) == 144 and len(set(ds)) == 144
    ids = {L.variant_id(d, "D1", "long", "index") for d in ds}
    assert len(ids) == 144


def test_select_rows_applies_band_location_and_relation():
    ev = pd.DataFrame({"j": [1, 2, 3, 4], "dir": [1, 1, -1, 1], "band": [1, 1, 2, 4], "loc": [0, 1, 0, 1], "rel": [0, 1, 1, 2],
                       "runin": [0, 0, 0, 0], "A": 1.0, "cprev": 1.0})
    assert list(L.select_rows(ev, ("FADE", "B1", "any", "any", "G1"))["j"]) == [1, 2]
    assert list(L.select_rows(ev, ("FADE", "B1", "INSIDE", "any", "G1"))["j"]) == [1]
    assert list(L.select_rows(ev, ("FADE", "B1", "OUTSIDE", "AGAINST", "G1"))["j"]) == [2]
    assert list(L.select_rows(ev, ("FOLLOW", "B2", "any", "WITH", "G5"))["j"]) == []
    assert list(L.select_rows(ev, ("FOLLOW", "B4", "any", "any", "G5"))["j"]) == [4]


def test_signal_sides_fade_and_follow():
    ev = pd.DataFrame({"j": [1, 2], "dir": [1, -1], "A": 1.0, "cprev": 1.0})
    assert list(L.signal_args(ev, ("FADE", "B1", "any", "any", "G1"), "D1")["side"]) == [-1, 1]
    assert list(L.signal_args(ev, ("FOLLOW", "B1", "any", "any", "G5"), "D1")["side"]) == [1, -1]
    assert list(L.signal_args(ev, ("FOLLOW", "B1", "any", "any", "G5"), "D1")["maxb"]) == [5, 5]
    assert list(L.signal_args(ev, ("FOLLOW", "B1", "any", "any", "G5"), "H1")["maxb"]) == [32, 32]


# ------------------------------------------------------------------ no look-ahead, mirror
def test_no_lookahead_bar_t_and_later_do_not_change_the_gap_attributes_of_t():
    n = 260
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(0.05, 0.6, n))
    o = c + rng.normal(0, 0.3, n)
    h = np.maximum(o, c) + rng.uniform(0.1, 0.5, n)
    l = np.minimum(o, c) - rng.uniform(0.1, 0.5, n)
    base = ga(o, h, l, c)
    for t in (220, 240, 255):
        o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy()
        h2[t:] += 7.0                                            # everything but the open of bar t and earlier is changed
        l2[t:] -= 7.0
        c2[t:] += rng.normal(0, 5, n - t)
        o2[t + 1:] += 3.0
        twin = ga(o2, h2, l2, c2)
        for k in ("dir", "band", "loc", "rel", "runin"):
            assert twin[k][t] == base[k][t], k
        assert twin["A_prev"][t] == base["A_prev"][t] and twin["r"][t] == base["r"][t]
        assert twin["c_prev"][t] == base["c_prev"][t]


def test_twin_test_is_not_vacuous_changing_the_previous_bar_changes_attributes():
    o, h, l, c = rising()
    t = 250
    o[t] = c[t - 1] + 2.0
    a = ga(o, h, l, c)
    c2 = c.copy()
    c2[t - 1] -= 5.0
    b = ga(o, h, l, c2)
    assert a["r"][t] != b["r"][t]


def test_mirror_symmetry():
    o, h, l, c = rising()
    j = 250
    o[j] = c[j - 1] + 2.0
    a = ga(o, h, l, c)
    m = ga(400 - o, 400 - l, 400 - h, 400 - c)
    assert a["dir"][j] == -m["dir"][j] and a["band"][j] == m["band"][j] and a["loc"][j] == m["loc"][j]
    assert a["rel"][j] == m["rel"][j] and a["runin"][j] == m["runin"][j]


# ------------------------------------------------------------------ eligibility
def test_eligibility_by_instrument_year():
    t = np.array([pd.Timestamp("2010-06-01").value // 10**9, pd.Timestamp("2011-06-01").value // 10**9, pd.Timestamp("2012-06-01").value // 10**9,
                  pd.Timestamp("2013-06-01").value // 10**9], np.int64)
    elig = pd.DataFrame({"symbol": ["X", "X", "X", "Y"], "year": [2010, 2011, 2012, 2010], "share_open_eq_prev_close": [0.19, 0.20, 0.05, 0.0]})
    ok, tab = G.eligible_mask(t, "X", elig)
    assert list(ok) == [True, False, True, False]                  # 0.20 excluded, 2013 missing = excluded
    assert list(tab["used"]) == [True, False, True, False]


# ------------------------------------------------------------------ H1 break events
class U:
    pass


def h1_world():
    d1 = pd.DataFrame({"time": np.arange(40) * DAY, "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0})
    base = 30 * DAY
    hours = np.r_[np.arange(0, 6), np.arange(18, 24)]               # a 12-hour break after hour 5
    t = base + hours * 3600
    u = U()
    u.t = t.astype(np.int64)
    n = len(t)
    u.o, u.h, u.l, u.c = np.full(n, 100.0), np.full(n, 100.5), np.full(n, 99.5), np.full(n, 100.0)
    u.o[6:] = 101.0
    u.h[6:] = 101.5
    u.l[6:] = 100.6
    u.c[6:] = 101.0
    return u, d1


def test_h1_gap_is_the_first_bar_after_a_break_of_more_than_six_hours():
    u, d1 = h1_world()
    ev, same, yrs = L.h1_events(u, d1, tick=0.01)
    assert len(ev) == 1 and ev["j0"][0] == 6 and ev["dir"][0] == 1
    assert ev["band"][0] == 2                                     # g = 1.0 = 0.5 A: band index 2 = B2 [0.5, 1)
    assert ev["A"][0] == pytest.approx(2.0)
    assert not same[0]


def test_h1_break_not_longer_than_six_hours_is_no_gap():
    u, d1 = h1_world()
    u.t = u.t.copy()
    u.t[6:] -= 8 * 3600                                            # break of 4 hours
    ev, _, _ = L.h1_events(u, d1, tick=0.01)
    assert len(ev) == 0


# ------------------------------------------------------------------ part-A guard of the descriptive part
def d1_frame_long(n=120):
    t = np.arange(n) * DAY
    o, h, l, c = flat(n)
    o[60] = 101.0
    return pd.DataFrame({"time": t, "open": o, "high": h, "low": l, "close": c})


def elig_for(symbol="X", share=0.0):
    return pd.DataFrame({"symbol": symbol, "year": [1970], "share_open_eq_prev_close": share})


def test_assert_part_a_fails_when_a_part_b_bar_is_present():
    with pytest.raises(AssertionError):
        GM.assert_part_a(np.array([1, 2, 10]), 10, "x")
    GM.assert_part_a(np.array([1, 2, 9]), 10, "x")


def test_gap_records_use_part_a_only_and_ignore_part_b_changes():
    b = d1_frame_long()
    bnd = 110 * DAY
    rec, _ = GM.d1_gap_records(b, "X", elig_for(), bnd)
    b2 = b.copy()
    b2.loc[110:, ["open", "high", "low", "close"]] *= 3.0           # part B changed: the records must not change
    rec2, _ = GM.d1_gap_records(b2, "X", elig_for(), bnd)
    pd.testing.assert_frame_equal(rec, rec2)
    assert (rec["t"] < bnd).all() and len(rec) == 1


def test_gap_record_filled_day_and_control_are_defined():
    b = d1_frame_long(160)
    rec, _ = GM.d1_gap_records(b, "X", elig_for(), 150 * DAY)
    assert rec["fill"].iloc[0] == 0 and rec["band"].iloc[0] == 2    # open 101 = 0.5 A: band 2 (B2); the low 99 of the gap bar fills the gap


def test_small_real_data_smoke_run(tmp_path):
    from research.p3_atlas import common as C
    try:
        C.universe_table()
        from research.p3_gaps import run_gapmap as R
        from research.p3_gaps import run_gaprules as R2
    except Exception as e:                                          # noqa: BLE001
        pytest.skip("export not available: %s" % e)
    R.main(["--limit", "1", "--out", str(tmp_path / "a"), "--nproc", "1"])
    t = tmp_path / "a" / "tables"
    cells = pd.read_csv(t / "gm_cells.csv", comment="#")
    assert len(cells) > 0 and (cells["boundary_epoch"] > 0).all()
    assert not list((tmp_path / "a").rglob("registry*"))
    R2.main(["--limit", "1", "--out", str(tmp_path / "b"), "--nproc", "1", "--n-sets", "5"])
    c = pd.read_csv(tmp_path / "b" / "tables" / "gr_counts.csv", comment="#")
    assert int(c[c["scope"] == "all"]["tested"].iloc[0]) % 144 == 0
    assert (tmp_path / "b" / "runs").exists()
