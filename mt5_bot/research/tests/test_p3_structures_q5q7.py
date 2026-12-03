"""Structure pyramid Q5 and recovery hedge Q7 (programme v1.17 s3m): hand-built bar series on the event simulator, every scenario
computed in its comment. Instrument as in test_p3_structures: contract 100, price about 100, volume step 0.01, USD, commission zero,
spread 0 unless stated (a series without spread and without gaps: every stop and target fills at its level), account 10,000 USD,
leverage 1:30, ATR set explicitly (A = 1)."""
import numpy as np
import pandas as pd
import pytest

from research.p3_structures import arrays as AR
from research.p3_structures import evaluate as EV
from research.p3_structures import strategies as ST
from sim import event_sim as es
from test_p3_structures import (MON, Logged, flat_rows, mkunit, rows_with, run, rw_frame, unit_from_frame)

NAN = float("nan")


def with_q5(fn, n, bos_up=(), bos_dn=(), SL=None, SH=None, newL=None, newH=None, trend_up=True, trend_dn=False):
    """Hand-set swing / break-of-structure / trend arrays (replaces ``UA.q5``). SL, SH, newL, newH: {bar: value from this bar on} for SL / SH,
    {bar: value at this bar only} for newL / newH."""
    def arr(spec, hold):
        a = np.full(n, NAN)
        last = NAN
        for k in range(n):
            if hold and spec and k in spec:
                last = spec[k]
            if hold:
                a[k] = last
            elif spec and k in spec:
                a[k] = spec[k]
        return a

    def mk(ua):
        q = {"SL": arr(SL, True), "SH": arr(SH, True), "newL": arr(newL, False), "newH": arr(newH, False),
             "bos_up": np.isin(np.arange(n), list(bos_up)), "bos_dn": np.isin(np.arange(n), list(bos_dn)),
             "trend_up": np.full(n, bool(trend_up)), "trend_dn": np.full(n, bool(trend_dn))}
        for u in ua.values():
            u._m["q5"] = q
        return fn(ua)
    return mk


def rows_path(path, n_flat=20, p=100.0):
    """n_flat flat bars at p followed by bars (open, high, low, close)."""
    return flat_rows(n_flat, p) + [list(r) for r in path]


def q5(base="B4", be=0, adds="none"):
    return lambda ua: ST.Q5(ua, base, be, adds)


def logged(fn, log):
    return lambda ua: Logged(fn(ua), log)


# =================================================================================================== swings and break of structure
def test_bos_is_used_only_once_known_and_each_swing_breaks_once():
    """Bars 0-20 rise by 1 per bar (high = close + 0.5), the peak is bar 20 (high 105.5, close 105); bars 21-30 fall by 1; bars 31-41 rise by
    1. Swing high at bar 20 (7 bars, 3 each side) becomes known at bar 23: the latest known swing high is NaN before and 105.5 from
    bar 23 on. The first close above 105.5 is bar 41 (close 106 > 105.5; bars 31-40 close up to 105 at most): bos_up is True there and only
    there (a swing breaks once; later higher closes are not a break of structure)."""
    c = list(range(85, 106)) + list(range(104, 94, -1)) + list(range(96, 112))      # bars 0-20 up to 105, 21-30 down to 95, 31-46 up to 111
    rows = [[ci - 1, ci + 0.5, ci - 1.5, ci] for ci in c]
    rows[0] = [84.0, 85.5, 83.5, 85.0]
    u = mkunit(rows)
    q = AR.UA(u, "H1").q5()
    sh = q["SH"]
    assert np.isnan(sh[:23]).all() and sh[23] == pytest.approx(105.5) and np.allclose(sh[23:31], 105.5)
    first_close_above = next(i for i in range(23, len(c)) if c[i] > 105.5)
    assert first_close_above == 41 and list(np.flatnonzero(q["bos_up"])) == [41]
    assert not q["bos_up"][:41].any()


# =================================================================================================== Q5
def b4_rows(extra, n_flat=21):
    """flat bars 0-20 at 100, then the given path (bar 21 on). BOS at bar 20 with the latest swing low 98 -> entry at the open of bar 21."""
    return rows_path(extra, n_flat)


def test_q5_b4_entry_stop_behind_the_swing_first_unit_half_a_percent():
    """BOS up at bar 20 with trend up and latest known swing low 98.0, A = 1: stop = 98 - 0.25 = 97.75, entry at the open of bar 21 (100.0,
    spread 0), D = 2.25, lots = 0.5% x 10,000 / (2.25 x 100) = 0.222 -> 0.22, planned risk 0.22 x 2.25 x 100 = 49.50."""
    rows = b4_rows([(100.0, 100.5, 99.5, 100.0)] * 8)
    st, res, _ = run(with_q5(q5("B4"), len(rows), bos_up=[20], SL={0: 98.0}), [mkunit(rows, sp=0.0)], close_end=True)
    t = res.tickets.iloc[0]
    assert t["direction"] == 1 and t["entry_price"] == 100.0 and t["lots"] == 0.22 and t["sl_initial"] == pytest.approx(97.75)
    assert t["entry_bar_time"] == MON + 21 * 3600
    assert st.eps[("TST", MON + 21 * 3600)]["planned_risk"] == pytest.approx(49.5)


def test_q5_break_even_moves_the_stop_only_after_a_close_at_least_1r_in_profit():
    """Entry 100.0, D = 2.25, so 1 R = close at or above 102.25. Bar 22 trades up to 103 but closes at 102.0: no move. Bar 23 closes at
    102.30: the stop goes to the first fill price 100.0 (acts from bar 24; the modify is sent at the close of bar 23, not before). Bar 24
    trades down to 99.9: stopped at 100.0, net 0. Without the step the stop stays at 97.75 and the position is still open at bar 24."""
    path = [(100.0, 101.0, 100.0, 101.0), (101.0, 103.0, 101.0, 102.0), (102.0, 102.4, 102.0, 102.3), (102.3, 102.3, 99.9, 100.1),
            (100.1, 100.2, 100.0, 100.1), (100.1, 100.1, 97.0, 97.1)] + [(97.1, 97.1, 97.1, 97.1)] * 4
    rows = b4_rows(path)
    log = []
    st, res, _ = run(logged(with_q5(q5("B4", be=1), len(rows), bos_up=[20], SL={0: 98.0}), log), [mkunit(rows, sp=0.0)], close_end=True)
    mods = [(x[0], dict(x[3])["sl"]) for x in log if x[1] == "modify"]
    assert mods == [(23, 100.0)]
    t = res.tickets.iloc[0]
    assert t["exit_reason"] == "sl" and t["exit_price"] == 100.0 and t["exit_time"] == MON + 24 * 3600 and t["net_pnl"] == pytest.approx(0.0)
    st, res, _ = run(with_q5(q5("B4", be=0), len(rows), bos_up=[20], SL={0: 98.0}), [mkunit(rows, sp=0.0)], close_end=True)
    t = res.tickets.iloc[0]
    assert t["exit_price"] == pytest.approx(97.75) and t["exit_time"] == MON + 26 * 3600      # bar 26 trades down to 97.0


def b4_pyramid_path():
    """Rise 100 -> 103 (bars 21-24, BOS at bar 24), flat at 103 until bar 29, crash at bar 30 to 100.5."""
    return ([(100.0, 101.0, 100.0, 101.0), (101.0, 102.0, 101.0, 102.0), (102.0, 103.0, 102.0, 103.0), (103.0, 103.5, 102.9, 103.0)]
            + [(103.0, 103.2, 102.9, 103.0)] * 6 + [(103.0, 103.0, 100.5, 100.6)] + [(100.6, 100.7, 100.5, 100.6)] * 3)


def test_q5_safe_add_stop_moved_before_the_add_volume_not_above_the_first_unit_whole_position_not_negative_at_the_stop():
    """BOS at bar 24 with the latest known swing low 101.0 (A = 1): stop of the first unit (0.22 lots at 100.0, stop 97.75) goes to
    101.0 - 0.25 = 100.75 FIRST (the modify is sent before the buy order, at the close of bar 24), then one unit is added at the open of
    bar 25 (103.0). Safe volume = min(0.22, 0.22 x 0.75 / (103.0 - 100.75)) = 0.0733 -> 0.07 lots; its stop is 100.75. Bar 30 falls to
    100.5: all units stopped at 100.75: 0.22 x 0.75 x 100 - 0.07 x 2.25 x 100 = 16.50 - 15.75 = +0.75 >= 0."""
    rows = b4_rows(b4_pyramid_path())
    log = []
    fn = with_q5(q5("B4", be=0, adds="safe"), len(rows), bos_up=[20, 24], SL={0: 98.0, 24: 101.0})
    st, res, _ = run(logged(fn, log), [mkunit(rows, sp=0.0)], close_end=True)
    ops = [(x[0], x[1]) for x in log if x[0] == 24]
    assert ops == [(24, "modify"), (24, "buy")]                              # the stop moves before the add
    t = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert len(t) == 2 and list(t["lots"]) == [0.22, 0.07] and list(t["entry_price"]) == [100.0, 103.0]
    assert t.loc[1, "lots"] <= t.loc[0, "lots"] and t.loc[1, "sl_initial"] == pytest.approx(100.75)
    assert np.allclose(t["exit_price"], 100.75) and set(t["exit_reason"]) == {"sl"}
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(0.75)
    ept, miss = EV.episode_table(st.inner, res, boundary=MON + 10 ** 9)
    assert miss == 0 and ept.iloc[0]["adds"] == 1 and ept.iloc[0]["gross"] >= 0 and not bool(ept.iloc[0]["gap"])


@pytest.mark.parametrize("adds", ["safe", "equal"])
def test_q5_an_add_queued_while_the_position_is_stopped_at_the_next_open_gap_is_declined_not_filled_as_an_unrecorded_episode(adds):
    """Same path as the pyramid test, but bar 25 opens at 100.0, below the new stop 100.75: the first unit is stopped at the open and the
    add order of bar 24 must not open a new position (found in run P3-0072: weekend gaps, 'engine episodes without a strategy record')."""
    path = b4_pyramid_path()
    path[4] = (100.0, 100.2, 99.9, 100.0)
    rows = b4_rows(path)
    closed_at_night = dict(sessions_known=True, trade_sessions=(((7200, 86340),),) * 7)   # 00:00-02:00 closed: bars 24 and 25
    st, res, _ = run(with_q5(q5("B4", be=0, adds=adds), len(rows), bos_up=[20, 24], SL={0: 98.0, 24: 101.0}), [mkunit(rows, sp=0.0)], close_end=True,
                     spec_kw=closed_at_night)
    ept, miss = EV.episode_table(st, res, boundary=MON + 10 ** 9)
    assert miss == 0 and len(res.episodes) == 1 and len(res.tickets) == 1 and ept.iloc[0]["adds"] == 0 and ept.iloc[0]["adds_declined"] == 1


def test_q5_safe_add_is_skipped_when_the_whole_position_cannot_be_nonnegative_at_the_new_stop():
    """Latest swing low 99.0: new stop 98.75 is below the first fill (100.0): at the stop the position loses, so no safe add exists."""
    rows = b4_rows(b4_pyramid_path())
    fn = with_q5(q5("B4", be=0, adds="safe"), len(rows), bos_up=[20, 24], SL={0: 98.0, 24: 99.0})
    st, res, _ = run(fn, [mkunit(rows, sp=0.0)], close_end=True)
    assert len(res.tickets) == 1 and st.skips["add_skip_safe_none"] == 1
    assert st.eps[("TST", MON + 21 * 3600)]["adds"] == 0 and st.eps[("TST", MON + 21 * 3600)]["adds_declined"] == 1


def test_q5_equal_add_has_the_first_units_volume_and_the_engine_cap_declines_what_exceeds_half_a_percent():
    """Swing low 101.0 -> stop 100.75: the add (103.0) risks 0.22 x 2.25 x 100 = 49.50 <= 50 (the first unit's stop is above its entry: no
    open risk): filled with 0.22 lots; it is not safe: the whole position at the stop loses 16.50 - 49.50 = -33.00. Swing low 100.0 ->
    stop 99.75: the add would risk 0.22 x 3.25 x 100 = 71.5 > 50 plus the first unit's 5.5: the engine's episode cap declines it."""
    rows = b4_rows(b4_pyramid_path())
    st, res, _ = run(with_q5(q5("B4", 0, "equal"), len(rows), bos_up=[20, 24], SL={0: 98.0, 24: 101.0}), [mkunit(rows, sp=0.0)], close_end=True)
    t = res.tickets.sort_values("entry_time")
    assert list(t["lots"]) == [0.22, 0.22] and res.episodes.iloc[0]["net_pnl"] == pytest.approx(-33.0)
    ept, _ = EV.episode_table(st, res, boundary=MON + 10 ** 9)
    assert ept.iloc[0]["gross"] < 0 and not bool(ept.iloc[0]["gap"])
    s = EV.structure_stats(ept, "Q5")
    assert s["with_adds_lost"] == 1 and s["lost_unsafe_size"] == 1 and s["lost_gap"] == 0 and s["lost_costs"] == 0
    st, res, _ = run(with_q5(q5("B4", 0, "equal"), len(rows), bos_up=[20, 24], SL={0: 98.0, 24: 100.0}), [mkunit(rows, sp=0.0)], close_end=True)
    assert len(res.tickets) == 1 and st.skips["add_skip_episode_cap"] == 1 and st.eps[("TST", MON + 21 * 3600)]["adds_declined"] == 1


def test_q5_at_most_three_adds_and_one_add_per_break_of_structure_after_the_last_fill():
    """BOS at bars 24, 26, 28, 30, 32 with the swing low 101 raised by 0.5 each time: three adds are made (bars 25, 27, 29), the BOS at 30
    and 32 add nothing."""
    path = [(100.0, 101.0, 100.0, 101.0), (101.0, 102.0, 101.0, 102.0), (102.0, 103.0, 102.0, 103.0)] + [(103.0, 104.0 + k, 103.0, 103.0) for k in range(0, 14)]
    rows = b4_rows(path)
    st, res, _ = run(with_q5(q5("B4", 0, "equal"), len(rows), bos_up=[20, 24, 26, 28, 30, 32], SL={0: 98.0, 24: 100.0, 26: 100.5, 28: 101.0, 30: 101.5, 32: 102.0}),
                     [mkunit(rows, sp=0.0)], close_end=True)
    assert st.eps[("TST", MON + 21 * 3600)]["adds"] <= 3 and len(res.tickets) <= 4


def test_q5_the_stop_is_never_loosened_by_a_lower_swing():
    """After the stop reached 100.75 (swing low 101.0 at bar 24) a lower newly known swing low (99.0 at bar 26) must not move it down."""
    rows = b4_rows(b4_pyramid_path())
    log = []
    fn = with_q5(q5("B4", be=0, adds="none"), len(rows), bos_up=[20], SL={0: 98.0}, newL={24: 101.0, 26: 99.0})
    st, res, _ = run(logged(fn, log), [mkunit(rows, sp=0.0)], close_end=True)
    mods = [(x[0], dict(x[3])["sl"]) for x in log if x[1] == "modify"]
    assert mods == [(24, 100.75)]
    assert res.tickets.iloc[0]["exit_price"] == pytest.approx(100.75)


def test_q5_time_limit_closes_everything_at_the_close_of_bar_256():
    """First fill at bar 21 = bar 1: closed at the close of bar 276 (256th bar), reason moc."""
    rows = b4_rows([(100.0, 100.5, 99.5, 100.0)] * 300)
    st, res, _ = run(with_q5(q5("B4"), len(rows), bos_up=[20], SL={0: 98.0}), [mkunit(rows, sp=0.0)], close_end=True)
    t = res.tickets.iloc[0]
    assert t["exit_reason"] == "moc" and t["exit_time"] == MON + 276 * 3600 + 3599


def test_q5_b3_entry_uses_the_s13_stop_and_the_4a_cap():
    rows = b4_rows([(100.0, 100.5, 99.5, 100.0)] * 8)

    def go(stop):
        def mk(ua):
            ua["TST"]._m["s13"] = {20: (1, stop, 1.0)}
            ua["TST"]._m["q5"] = {k: np.full(len(rows), v) for k, v in (("SL", NAN), ("SH", NAN), ("newL", NAN), ("newH", NAN), ("bos_up", False), ("bos_dn", False),
                                                                          ("trend_up", True), ("trend_dn", False))}
            return ST.Q5(ua, "B3", 0, "none")
        return run(mk, [mkunit(rows, sp=0.0)], close_end=True)
    st, res, _ = go(98.0)
    assert res.tickets.iloc[0]["lots"] == 0.25 and res.tickets.iloc[0]["sl_initial"] == pytest.approx(98.0)      # 50 / (2 x 100)
    st, res, _ = go(95.0)
    assert len(res.tickets) == 0 and st.skips["skip_stop_beyond_4A"] == 1


def test_q5_b1_stop_entry_at_the_channel_high_stop_behind_the_known_swing():
    """20 bars (high 100.5, low 99.5); bar 20 trades up to 100.8 and fills the buy stop at 100.5. Latest known swing low 98.0, A = 1.0:
    stop 98 - 0.25 = 97.75, D = 2.75, lots = 50 / 275 = 0.18 (the stop is within 4 A)."""
    rows = [[100.0, 100.5, 99.5, 100.0]] * 20 + [[100.0, 100.8, 100.0, 100.7]] + [[100.7, 100.9, 100.6, 100.8]] * 4
    st, res, _ = run(with_q5(q5("B1"), len(rows), SL={0: 98.0}), [mkunit(rows, A=1.0, sp=0.0)], close_end=True)
    t = res.tickets.iloc[0]
    assert t["entry_price"] == pytest.approx(100.5) and t["sl_initial"] == pytest.approx(97.75) and t["lots"] == 0.18


def test_q5_no_add_reference_without_break_even_equals_a_plain_trail_run_of_the_same_entries():
    """Independent replay: the entries (bar, side, lots, stop) of the Q5 B4 run on a random walk are re-played by a small strategy that only
    trails the stop behind each newly known swing low - 0.25 A (swings from the signal module, not from UA.q5) and closes at the close of the
    256th bar. Same tickets (entry and exit time and price, volume, reason)."""
    from research.p3_setups import signals as SIG
    from sim.features import atr_wilder
    frame = rw_frame(4000, 17)
    unit = unit_from_frame(frame)
    st, res, ua = run(q5("B4", 0, "none"), [unit])
    base = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert len(base) >= 10
    entries = {int((r.entry_bar_time - MON) // 3600): (int(r.direction), float(r.lots), float(r.sl_initial)) for r in base.itertuples()}
    sh, sl, _ = SIG.swings(frame)
    A = atr_wilder(frame)

    class Replay:
        def __init__(self):
            self.j0, self.d, self.stop = None, 0, None

        def on_bar(self, ctx, sym, i):
            pos = ctx.positions(sym)
            if self.d and not pos:
                self.d = 0
            if self.d:
                n = i - self.j0 + 1
                if n >= 256:
                    for p in pos:
                        ctx.close(p.ticket, at_close=True)
                    self.d = 0
                    return
                v = (sl[i - 3] if self.d > 0 else sh[i - 3]) if i >= 3 else NAN
                if v == v:
                    cand = v - self.d * 0.25 * A[i]
                    if (self.d > 0 and cand > self.stop) or (self.d < 0 and cand < self.stop):
                        for p in pos:
                            ctx.modify(p.ticket, sl=cand)
                        self.stop = cand
                return
            e = entries.get(i + 1)
            if e is not None:
                d, lots, stop = e
                (ctx.buy if d > 0 else ctx.sell)(sym, lots, sl=stop)
                self.j0, self.d, self.stop = i + 1, d, stop
    res2 = run(lambda _ua: Replay(), [unit])[1]
    b = res2.tickets.sort_values("entry_time").reset_index(drop=True)
    cols = ["direction", "entry_time", "entry_price", "lots", "exit_time", "exit_price", "exit_reason", "net_pnl"]
    pd.testing.assert_frame_equal(base[cols], b[cols])


def test_q5_safe_adds_on_a_series_without_gaps_no_episode_with_an_add_ends_below_zero_before_costs():
    """Random walks that open at the previous close (no gaps between bars; spread 0.01 is inside the fill prices, which the safe volume uses):
    every episode that received an add and ended by a stop (not by the time limit, not by a gap of a stop above the market) has a result
    before commission and financing of at least zero, and the add volume never exceeds the first unit's."""
    n_add = n_chk = 0
    for seed in range(1, 9):
        u = unit_from_frame(rw_frame(4000, seed))
        st, res, _ = run(q5("B4", 0, "safe"), [u], close_end=True)
        ept, miss = EV.episode_table(st, res, boundary=MON + 10 ** 9)
        assert miss == 0
        tk = res.tickets
        for e in ept.itertuples():
            if e.adds == 0:
                continue
            n_add += 1
            t = tk[(tk["symbol"] == e.symbol) & (tk["entry_time"] >= e.t_entry) & (tk["exit_time"] <= e.t_exit)].sort_values("entry_time")
            assert (t["lots"].iloc[1:] <= t["lots"].iloc[0] + 1e-9).all()
            if e.gap or e.n_moc or e.data_end:
                continue
            n_chk += 1
            assert e.gross >= -1e-6, (seed, e)
    assert n_add >= 5 and n_chk >= 5, (n_add, n_chk)


# =================================================================================================== Q7
def q7(trig="B4", z=1.0, L=3):
    return lambda ua: ST.Q7(ua, trig, z, L)


def q7_rows(path, n_flat=21, p=100.0):
    """n_flat flat bars (0-20), the BOS bar is 20: leg 1 is bought at the open of bar 21 (100.0, spread 0). A = 1 so z = 1 and T = 2:
    upper level U = 102, lower level Lo = 97, leg 2 / 4 at 99, leg 3 at 100."""
    return flat_rows(n_flat, p) + [list(r) for r in path]


def go7(path, L, z=1.0, sp=0.0, cfg=None, n_flat=21):
    rows = q7_rows(path, n_flat)
    st, res, _ = run(with_q5(q7("B4", z, L), len(rows), bos_up=[n_flat - 1], SL={0: 98.0}), [mkunit(rows, sp=sp)], cfg=cfg, close_end=True)
    return st, res


# bars after the trigger: leg 1 fills at the open of bar 21 (path[0]); the rest as commented in each test
PATH_L2 = [(100.0, 100.0, 100.0, 100.0),            # bar 21: leg 1 filled at 100.0; leg 2 (sell stop 99.0) is placed at its close
           (100.0, 100.0, 99.0, 99.0),               # bar 22: low 99.0 fills leg 2 at 99.0
           (99.0, 102.0, 99.0, 102.0)]               # bar 23: high 102 = U: leg 1 target, leg 2 stop
PATH_L3 = [(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0),
           (99.0, 100.0, 99.0, 99.9),               # bar 23: leg 3 (buy stop at 100.0, 4 units) fills at 100.0
           (99.9, 99.9, 97.0, 97.0)]                # bar 24: low 97 = Lo: legs 1 and 3 stop, leg 2 target
PATH_L4 = [(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0), (99.0, 100.0, 99.0, 99.9),
           (99.9, 99.9, 99.0, 99.2),                # bar 24: leg 4 (sell stop at 99.0, 8 units) fills at 99.0
           (99.2, 102.0, 99.2, 102.0)]              # bar 25: high 102 = U: legs 1 and 3 target, legs 2 and 4 stop


@pytest.mark.parametrize("L,path,unit,units_z", [(2, PATH_L2, 0.12, 4), (3, PATH_L3, 0.04, 11), (4, PATH_L4, 0.02, 20)])
def test_q7_worst_case_of_a_basket_is_half_a_percent_of_equity_for_each_leg_limit(L, path, unit, units_z):
    """Gap-free, spread 0. Unit = 0.5% x 10,000 / (W z 100) rounded down: W = 4, 11, 20 for L = 2, 3, 4 (z = 1): 0.125 -> 0.12, 0.0455 -> 0.04,
    0.025 -> 0.02. The basket runs through all its legs and ends at the hard stop: loss = W z x unit x 100 = 48.00, 44.00, 40.00 = the planned
    worst case (0.48%, 0.44%, 0.40% of 10,000: 0.5% minus at most one volume step of W z x 0.01 x 100) = exactly -1 R."""
    st, res = go7(path, L)
    t = res.tickets.sort_values(["entry_time", "lots"]).reset_index(drop=True)
    assert len(t) == L and list(t["lots"]) == [round(unit * 2 ** k, 8) for k in range(L)]
    planned = st.eps[("TST", MON + 21 * 3600)]["planned_risk"]
    assert planned == pytest.approx(unit * units_z * 100) and planned <= 0.005 * 10000 and planned > 0.005 * 10000 - 0.01 * units_z * 100
    e = res.episodes.iloc[0]
    assert e["net_pnl"] == pytest.approx(-planned) and e["net_pnl"] / planned == pytest.approx(-1.0)
    assert t["exit_time"].nunique() == 1                             # every leg closed in the bar of the hard stop
    ept, miss = EV.episode_table(st, res, boundary=MON + 10 ** 9)
    s = EV.structure_stats(ept, "Q7")
    assert miss == 0 and s["share_hard_stop"] == 1.0 and s["share_%d_legs" % L] == 1.0


def test_q7_when_a_target_is_reached_every_leg_is_closed_in_that_bar():
    """L = 3, spread 0: legs 1 (0.04), 2 (0.08 sell) and 3 (0.16) open, then bar 24 reaches U = 102: legs 1 and 3 close at their target 102,
    leg 2 at its stop 102, all in bar 24: +2 x 0.04 x 100 - 3 x 0.08 x 100 + 2 x 0.16 x 100 = 8 - 24 + 32 = +16.00. L = 2: only leg 1 and leg 2
    on the way down to the lower target 97 instead: leg 1 stop at 97 (-3 x 0.12 x 100 = -36), leg 2 target 97 (+2 x 0.24 x 100 = +48): +12.00."""
    path = [(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0), (99.0, 100.0, 99.0, 99.9), (99.9, 102.0, 99.9, 102.0)]
    st, res = go7(path, 3)
    t = res.tickets
    assert len(t) == 3 and t["exit_time"].nunique() == 1 and (t["exit_time"] == MON + 24 * 3600).all()
    assert sorted(t["exit_reason"]) == ["sl", "tp", "tp"] and np.allclose(t["exit_price"], 102.0)
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(16.0)
    st, res = go7([(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0), (99.0, 99.0, 97.0, 97.0)], 2)
    t = res.tickets
    assert t["exit_time"].nunique() == 1 and sorted(t["exit_reason"]) == ["sl", "tp"] and res.episodes.iloc[0]["net_pnl"] == pytest.approx(12.0)


def test_q7_split_close_when_the_ask_touches_a_short_leg_level_before_the_bid_touches_the_long_target():
    """Spread 0.05: leg 1 at the ask 100.05 (U = 102.05), leg 2 sells at 99.05. Bar 23 has a bid high of 102.01: the ask 102.06 reaches leg
    2's stop 102.05, the bid does not reach leg 1's target: the strategy closes the remaining leg at the close of that same bar (reason moc)
    and counts a split close."""
    path = [(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0), (99.0, 102.01, 99.0, 101.5)]
    st, res = go7(path, 2, sp=0.05)
    t = res.tickets.sort_values("lots")
    assert st.skips["split_close"] == 1 and len(t) == 2
    assert (t["exit_time"] // 3600 == (MON // 3600 + 23)).all() and sorted(t["exit_reason"]) == ["moc", "sl"]


def test_q7_legs_are_stop_orders_that_fill_by_the_engine_rules_also_through_a_gap():
    """Leg 2 is a sell stop at 99.0: bar 22 opens at 98.5 (below it): fills at the open 98.5, not at 99.0. Leg 3 is a buy stop at E = 100.0
    placed at the close of the bar in which leg 2 filled."""
    path = [(100.0, 100.0, 100.0, 100.0), (98.5, 98.6, 98.4, 98.5), (98.5, 100.5, 98.5, 100.4), (100.4, 100.4, 100.4, 100.4)]
    st, res = go7(path, 3)
    t = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert t.loc[1, "entry_price"] == pytest.approx(98.5) and t.loc[1, "direction"] == -1
    assert t.loc[2, "entry_price"] == pytest.approx(100.0) and t.loc[2, "direction"] == 1 and t.loc[2, "entry_bar_time"] == MON + 23 * 3600


def test_q7_a_leg_declined_by_the_margin_check_is_counted_and_the_basket_keeps_its_hard_stop():
    """Leverage 0.002 (margin = lots x 100 / 0.002 USD): leg 1 (0.04) needs 2,000, leg 2 (0.08) 4,000 (6,000 in all), leg 3 (0.16) 8,000 > the
    equity: declined and counted, never retried; the basket (legs 1 and 2) goes on to the lower target 97: leg 1 stop (-12), leg 2 target (+16)."""
    cfg = es.SimConfig(leverage=0.002, close_open_at_end=True)
    path = [(100.0, 100.0, 100.0, 100.0), (100.0, 100.0, 99.0, 99.0), (99.0, 100.2, 99.0, 99.9), (99.9, 99.9, 97.0, 97.0)]
    st, res = go7(path, 3, cfg=cfg)
    assert st.skips["leg_declined_margin"] == 1 and len(res.tickets) == 2
    assert st.eps[("TST", MON + 21 * 3600)]["legs_declined"] == 1
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(4.0) and res.episodes.iloc[0]["net_pnl"] > -st.eps[("TST", MON + 21 * 3600)]["planned_risk"]
    assert st.margin_max > 0


def test_q7_time_limit_256_bars_closes_every_leg_at_the_next_open_and_cancels_the_pending_leg():
    """No leg beyond leg 1 fills (price flat at 100): the 256th bar is bar 276, leg 1 is closed at the open of bar 277 (reason market) and
    the standing sell stop of leg 2 is cancelled."""
    st, res = go7([(100.0, 100.5, 99.5, 100.0)] * 300, 3)
    t = res.tickets
    assert len(t) == 1 and t.iloc[0]["exit_reason"] == "market" and t.iloc[0]["exit_time"] == MON + 277 * 3600
    assert st.n_active == 0


def test_q7_b3_trigger_and_short_side_mirror_image():
    """Short: B3 signal at bar 20 (side -1), A = 1, L = 2, unit 0.12: leg 1 sells at 100.0 (target 98, stop 103), leg 2 buys 0.24 at the stop order
    101.0 (target 103, stop 98). Bar 22 trades up to 101: leg 2 fills; bar 23 falls to 98: leg 1's target and leg 2's stop, both at 98.0, in
    the same bar: +2 x 0.12 x 100 - 3 x 0.24 x 100 = 24 - 72 = -48 = the planned worst case."""
    rows = q7_rows([(100.0, 100.0, 100.0, 100.0), (100.0, 101.0, 100.0, 101.0), (101.0, 101.0, 98.0, 98.0)])

    def mk(ua):
        ua["TST"]._m["s13"] = {20: (-1, 0.0, 1.0)}
        return ST.Q7(ua, "B3", 1.0, 2)
    st, res, _ = run(mk, [mkunit(rows, sp=0.0)], close_end=True)
    t = res.tickets.sort_values("entry_time").reset_index(drop=True)
    assert list(t["direction"]) == [-1, 1] and t.loc[0, "entry_price"] == 100.0 and t.loc[1, "entry_price"] == pytest.approx(101.0)
    assert t.loc[0, "tp_initial"] == pytest.approx(98.0) and t.loc[0, "sl_initial"] == pytest.approx(103.0)
    assert t.loc[1, "tp_initial"] == pytest.approx(103.0) and t.loc[1, "sl_initial"] == pytest.approx(98.0)
    assert t["exit_time"].nunique() == 1 and np.allclose(t["exit_price"], 98.0)
    assert res.episodes.iloc[0]["net_pnl"] == pytest.approx(0.12 * 2 * 100 - 0.24 * 3 * 100)
