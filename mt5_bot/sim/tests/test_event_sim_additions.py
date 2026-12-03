"""Additions to sim/event_sim.py for the position structures of programme v1.9 s3g (order callbacks, ``Context.reprice``,
fill-time sizing helpers, extra counters). Hand-computed: instrument contract 100, price 100, USD account, commission zero,
spread 0.02, volume 0.01..1000 step 0.01; 1 lot moves 100 USD per 1.00 of price."""
import math

import numpy as np
import pytest

from sim import event_sim as es
from sim import specs

T0 = 1483315200
SP = 0.02


def spec(**kw):
    base = dict(name="TST", contract_size=100.0, point=0.01, digits=2, tick_size=0.01, volume_min=0.01, volume_step=0.01,
                volume_max=1000.0, currency_base="TST", currency_profit="USD", currency_margin="USD", calc_mode=0,
                swap_mode=0, commission=specs.Commission("none", 0.0, True, "published"))
    base.update(kw)
    return specs.SymbolSpec(**base)


def sim(strategy, rows, cfg=None, **kw):
    a = np.asarray(rows, float)
    t = T0 + 3600 * np.arange(len(a), dtype=np.int64)
    inst = es.Instrument(spec(**kw), es.BarSeries(t, a[:, 0], a[:, 1], a[:, 2], a[:, 3], spread=np.full(len(a), SP)))
    return es.simulate(strategy, {"TST": inst}, config=cfg or es.SimConfig(close_open_at_end=True))


def flat(n, p=100.0):
    return [[p, p, p, p] for _ in range(n)]


def test_floor_lots_rounds_down_caps_at_the_maximum_and_returns_zero_below_the_minimum():
    got = {}

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 0:
                got.update(a=ctx.floor_lots(sym, 0.0399), b=ctx.floor_lots(sym, 0.0099), c=ctx.floor_lots(sym, 5000.0),
                           d=ctx.floor_lots(sym, 0.01), e=ctx.floor_lots(sym, 0.3))
    sim(S(), flat(3))
    assert got == {"a": 0.03, "b": 0.0, "c": 1000.0, "d": 0.01, "e": 0.3}


def test_value_per_price_unit_equity_at_and_counters_view():
    got = {}

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                got.update(v=ctx.value_per_price_unit(sym, ctx_t(ctx, i)), e=ctx.equity_at(ctx_t(ctx, i)), c=dict(ctx.counters))

    def ctx_t(ctx, i):
        return T0 + 3600 * (i + 1)
    sim(S(), flat(4))
    assert got["v"] == 100.0 and got["e"] == pytest.approx(10000.0)
    assert got["c"]["orders_placed"] == 0 and "declined_at_fill" in got["c"]


def test_lots_for_risk_at_sizes_on_equity_and_stop_distance_and_counts_the_caps():
    """0.25% of 10,000 = 25 USD; stop distance 0.5 => 50 USD per lot => 0.5 lots. 0.5% cap per episode: a second order of the
    same group at the same size would be 0.5% + 0.5% > 0.5%, so n_orders=2 at 0.5% each is refused (0.0) and counted."""
    got = {}

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                t = T0 + 3600 * 2
                got["one"] = ctx.lots_for_risk_at(sym, 0.5, 0.0025, 1, t)
                got["two_quarters"] = ctx.lots_for_risk_at(sym, 0.5, 0.0025, 1, t, n_orders=2)
                got["two_halves"] = ctx.lots_for_risk_at(sym, 0.5, 0.005, 1, t, n_orders=2)
                got["counters"] = dict(ctx.counters)
    sim(S(), flat(4))
    assert got["one"] == pytest.approx(0.5) and got["two_quarters"] == pytest.approx(0.5)
    assert got["two_halves"] == 0.0 and got["counters"]["rejected_episode_cap"] == 1


def test_margin_ok_true_for_a_small_position_false_when_the_margin_exceeds_equity():
    """Calc mode 0, leverage 30, margin currency USD: margin = lots x 100 / 30 = 3.33 USD per lot; 4000 lots need 13,333 > 10,000 equity."""
    got = {}

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                t = T0 + 3600 * 2
                got["small"] = ctx.margin_ok(sym, [(1, 1.0, 100.0)], t)
                got["huge"] = ctx.margin_ok(sym, [(1, 4000.0, 100.0)], t)
    sim(S(), flat(4), cfg=es.SimConfig(leverage=30.0), volume_max=10000.0)
    assert got == {"small": True, "huge": False}


def test_order_callback_runs_at_the_fill_for_market_orders_too_and_may_decline():
    seen = []

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                def cb(od, px, o, sp, t, j):
                    seen.append((px, o, sp, j))
                    return 0.1, 99.0, None
                ctx.buy(sym, 0.01, cb=cb)
                ctx.sell(sym, 0.01, cb=lambda *a: None)
    res = sim(S(), flat(5))
    assert seen == [(pytest.approx(100.02), 100.0, SP, 2)]            # buys at the ask of the open of the next bar
    assert len(res.tickets) == 1 and res.tickets.iloc[0]["lots"] == 0.1 and res.tickets.iloc[0]["sl_initial"] == 99.0
    assert res.counters["declined_at_fill"] == 1


def test_reprice_to_an_unreachable_price_keeps_the_order_standing_and_a_later_price_fills_it():
    class S:
        def __init__(self):
            self.o = None

        def on_bar(self, ctx, sym, i):
            if i == 0:
                self.o = ctx.buy_limit(sym, 0.1, 99.0)
            elif i == 1:
                ctx.reprice(self.o, -math.inf)
            elif i == 3:
                ctx.reprice(self.o, 99.5)

    rows = flat(8)
    rows[2] = [100.0, 100.0, 98.0, 99.0]           # would fill 99.0 but the order is unreachable then
    rows[5] = [100.0, 100.0, 99.0, 99.8]           # fills at 99.5 (ask low = 99.02 <= 99.5)
    res = sim(S(), rows)
    assert len(res.tickets) == 1 and res.tickets.iloc[0]["entry_price"] == pytest.approx(99.5)
    assert res.tickets.iloc[0]["entry_time"] == T0 + 3600 * 5


# ------------------------------------------------------------------------------------------------ metals (I-021)
def _margin_run(spec_kw, rows, conversions=None):
    """Opens 0.5 lot at bar 1 and reads the used margin at the close of bars 2..4 and the stop-out-free equity."""
    seen = []

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 1:
                ctx.buy(sym, 0.5)
            if i >= 2:
                seen.append(ctx._sim.used_margin(T0 + 3600 * (i + 1)))
    a = np.asarray(rows, float)
    t = T0 + 3600 * np.arange(len(a), dtype=np.int64)
    inst = es.Instrument(spec(**spec_kw), es.BarSeries(t, a[:, 0], a[:, 1], a[:, 2], a[:, 3], spread=np.full(len(a), SP)))
    res = es.simulate(S(), {"TST": inst}, conversions=conversions, config=es.SimConfig(close_open_at_end=True))
    return res, seen


def test_metal_quoted_in_usd_has_the_same_margin_and_result_as_a_currency_converted_at_its_own_price():
    """XAU-like (margin in XAU, profit USD, mode 5, 5% margin rate, contract 100): margin = lots x 100 x 0.05 x price. The same
    instrument declared with a margin currency 'ZZZ' whose conversion series is the instrument's own close gives the same margin
    path, the same ticket and the same net result."""
    px = [2000 + 5 * k for k in range(8)]
    rows = [[p, p + 3, p - 3, p + 1] for p in px]
    kw = dict(calc_mode=5, margin_rate_initial_buy=0.05, margin_rate_initial_sell=0.05)
    metal, m1 = _margin_run(dict(kw, currency_base="XAU", currency_margin="XAU"), rows)
    t = T0 + 3600 * np.arange(len(rows), dtype=np.int64)
    a = np.asarray(rows, float)
    ser = es.ConversionSeries("ZZZ", t + 3600, a[:, 3])           # at the close of bar i (= open of bar i+1): the instrument's own close
    synth, m2 = _margin_run(dict(kw, currency_base="USD", currency_margin="ZZZ"), rows, conversions={"ZZZ": ser})
    assert len(m1) == len(m2) == 6
    assert m1[0] == pytest.approx(0.5 * 100 * 0.05 * (rows[2][3]), rel=0.002)       # 0.5 lot x 100 x 5% x close of bar 2
    assert m1 == pytest.approx(m2, rel=1e-9)
    assert metal.tickets["net_pnl"].tolist() == pytest.approx(synth.tickets["net_pnl"].tolist())
    assert metal.tickets["entry_price"].tolist() == synth.tickets["entry_price"].tolist()


def test_metal_cross_margin_is_ounces_times_own_price_times_the_quote_currency_rate():
    """XAUEUR-like: 1 lot x 100 oz x 5% = 5 oz; price 2000 EUR; EUR -> USD 1.10: margin 5 x 2000 x 1.10 = 11,000 USD. No XAU series is needed,
    only the EUR series that converts the profit."""
    rows = [[2000.0, 2001.0, 1999.0, 2000.0]] * 6
    a = np.asarray(rows, float)
    t = T0 + 3600 * np.arange(len(a), dtype=np.int64)
    eur = es.ConversionSeries.from_bars(es.BarSeries(t, np.full(6, 1.1), np.full(6, 1.1), np.full(6, 1.1), np.full(6, 1.1)), "EUR", "EUR", "USD", "USD")
    sp = spec(calc_mode=5, margin_rate_initial_buy=0.05, margin_rate_initial_sell=0.05, currency_base="XAU", currency_margin="XAU", currency_profit="EUR")
    inst = es.Instrument(sp, es.BarSeries(t, a[:, 0], a[:, 1], a[:, 2], a[:, 3], spread=np.full(6, SP)))
    got = {}

    class S:
        def on_bar(self, ctx, sym, i):
            if i == 0:
                s = ctx._sim.by_name[sym]
                got["m"] = ctx._sim.margin_of(s, 1, 1.0, 2000.0, T0 + 3600)
    es.simulate(S(), {"TST": inst}, conversions={"EUR": eur})
    assert got["m"] == pytest.approx(11000.0)
    assert es.METAL_BASES == ("XAU", "XAG", "XPT", "XPD")
