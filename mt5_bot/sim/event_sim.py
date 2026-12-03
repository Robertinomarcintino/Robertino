"""Event-driven portfolio simulator (PLAN v1.3 sections 2, 5, 6 and 10). See SIMULATOR.md.

Conventions are those of ``sim/outcomes.py`` (bars are BID; times are raw server time; buys fill at
ask = bid + spread, sells at bid; long stop triggers when bid low <= stop, short stop when bid high +
spread >= stop; gap through a stop fills at the bar's open; targets fill at the target; stop wins over
target inside one bar; every fill worsened by the stress slippage in stress mode), extended with the
facts measured in bench run P2-0004 (commission on both deals, swap per midnight with weekday ratios,
orders outside the trade session are rejected / wait).

Public API:  ``simulate(strategy, instruments, conversions=None, config=None) -> SimResult``.
A strategy is any object with ``on_bar(ctx, symbol, i)`` (optionally ``on_start(ctx)``, ``on_end(ctx)``).
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import costs as _costs
from . import specs as _specs

UNCHANGED = object()          # sentinel for ctx.modify: leave this level as it is (None removes it)
INF = float("inf")


class SimulationError(RuntimeError):
    pass


class LookAheadError(IndexError):
    """A strategy tried to read a bar after the one that just closed."""


class MissingConversionError(KeyError):
    def __str__(self):
        return str(self.args[0])


class MissingSpreadError(ValueError):
    pass


# ============================================================================================ inputs
@dataclass
class BarSeries:
    """Bars of one series on the raw server-time axis. Prices are BID. ``spread`` (optional) is the
    explicit per-bar spread in PRICE units (ask - bid at the fill moment of that bar; NaN = unknown).
    ``first_tick_time`` (optional) is the epoch second of the first tick of each bar (default = bar
    open time): it decides whether an order sent at that bar is inside the trade session."""
    time: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    spread: np.ndarray | None = None
    first_tick_time: np.ndarray | None = None
    volume: np.ndarray | None = None

    def __post_init__(self):
        self.time = np.asarray(self.time, dtype=np.int64)
        for k in ("open", "high", "low", "close"):
            setattr(self, k, np.asarray(getattr(self, k), dtype=np.float64))
        n = len(self.time)
        for k in ("open", "high", "low", "close"):
            if len(getattr(self, k)) != n:
                raise ValueError("BarSeries.%s has a different length than time" % k)
        if n > 1 and not (np.diff(self.time) > 0).all():
            raise ValueError("BarSeries.time must be strictly increasing")
        if n and not (np.isfinite(self.open).all() and np.isfinite(self.high).all()
                      and np.isfinite(self.low).all() and np.isfinite(self.close).all()):
            raise ValueError("BarSeries prices must be finite (no NaN fill-in is allowed)")
        for k in ("spread", "first_tick_time", "volume"):
            v = getattr(self, k)
            if v is not None:
                v = np.asarray(v, dtype=np.float64)
                if len(v) != n:
                    raise ValueError("BarSeries.%s has a different length than time" % k)
                setattr(self, k, v)

    def __len__(self):
        return len(self.time)

    @classmethod
    def from_frame(cls, df, spread=None, first_tick_time=None):
        vol = df["tick_volume"].to_numpy() if "tick_volume" in df.columns else None
        return cls(df["time"].to_numpy(), df["open"].to_numpy(), df["high"].to_numpy(), df["low"].to_numpy(),
                   df["close"].to_numpy(), spread, first_tick_time, vol)


@dataclass
class Instrument:
    """One tradable symbol: its spec, the CLOCK series (decision timeframe), an optional finer PATH
    series (intrabar order of stops / targets / pending entries), the spread table (7x24 medians, used
    when the bars carry no explicit spread, and always for the stress slippage)."""
    spec: _specs.SymbolSpec
    clock: BarSeries
    path: BarSeries | None = None
    spread_table: "_costs.SpreadTable | None" = None
    clock_seconds: int | None = None

    @property
    def symbol(self):
        return self.spec.name


class ConversionSeries:
    """Account currency per unit of a currency, as a function of time (rate of the latest bar whose open
    time is <= t, taken at that bar's OPEN)."""

    def __init__(self, ccy: str, time, rate):
        self.ccy = ccy
        self.time = np.asarray(time, dtype=np.int64)
        self.rate = np.asarray(rate, dtype=np.float64)
        self._tl = self.time.tolist()
        self._rl = self.rate.tolist()

    @classmethod
    def from_bars(cls, bars: BarSeries, ccy: str, pair_base: str, pair_quote: str, account: str = "USD"):
        if pair_base == ccy and pair_quote == account:
            rate = bars.open
        elif pair_quote == ccy and pair_base == account:
            rate = 1.0 / bars.open
        else:
            raise ValueError("pair %s%s does not convert %s into %s" % (pair_base, pair_quote, ccy, account))
        return cls(ccy, bars.time, rate)

    def rate_at(self, t) -> float:
        i = bisect.bisect_right(self._tl, t) - 1
        if i < 0:
            raise MissingConversionError("conversion series for %s starts at %d, needed at %d"
                                         % (self.ccy, self._tl[0] if self._tl else -1, t))
        return self._rl[i]


METAL_BASES = ("XAU", "XAG", "XPT", "XPD")


@dataclass
class SimConfig:
    start_balance: float = 10_000.0
    account_currency: str = "USD"
    leverage: float = 30.0                 # only for calc mode 0 (forex with leverage)
    stress: bool = False                   # PLAN s5 stress case
    swap_stress_mult: float = 1.5
    stopout_level: float = 50.0            # percent margin level
    check_margin: bool = True
    risk_per_episode: float = 0.005        # PLAN s2
    risk_total: float = 0.04
    close_open_at_end: bool = False
    session_policy: str = "wait"           # default for orders: "wait" or "reject"


# ============================================================================================ strategy views
class BarView:
    """Read-only bars of one symbol up to and including index ``i``. Slicing arrays stops at i; indexing
    past the end raises IndexError (``at`` raises LookAheadError)."""
    __slots__ = ("_s", "i")

    def __init__(self, s, i):
        self._s = s
        self.i = i

    @property
    def n(self):
        return self.i + 1

    def __len__(self):
        return self.i + 1

    time = property(lambda self: self._s.ro_t[: self.i + 1])
    open = property(lambda self: self._s.ro_o[: self.i + 1])
    high = property(lambda self: self._s.ro_h[: self.i + 1])
    low = property(lambda self: self._s.ro_l[: self.i + 1])
    close = property(lambda self: self._s.ro_c[: self.i + 1])

    @property
    def volume(self):
        if self._s.ro_v is None:
            raise AttributeError("this series has no volume")
        return self._s.ro_v[: self.i + 1]

    def at(self, k):
        """(time, open, high, low, close) of bar k (negative = from the end); k beyond i raises."""
        if k < 0:
            k += self.i + 1
        if k > self.i or k < 0:
            raise LookAheadError("bar %d requested but only bars 0..%d have closed" % (k, self.i))
        s = self._s
        return s.t[k], s.o[k], s.h[k], s.l[k], s.c[k]


@dataclass(frozen=True)
class PositionView:
    ticket: int
    group_id: int
    symbol: str
    direction: int
    lots: float
    entry_price: float
    entry_time: int
    entry_bar_time: int
    entry_index: int
    sl: float | None
    tp: float | None
    swap: float


class Order:
    __slots__ = ("oid", "sym", "kind", "d", "lots", "price", "sl", "tp", "sl_dist", "tp_dist", "gid",
                 "policy", "waited", "risk_est", "status", "tag", "cb")

    def __repr__(self):
        return "Order(%s %s %s %s lots=%s price=%s gid=%s %s)" % (
            self.oid, self.kind, self.sym.name, "buy" if self.d > 0 else "sell", self.lots, self.price,
            self.gid, self.status)


class Context:
    """What a strategy sees and can do inside ``on_bar``. Orders take effect from the NEXT bar."""

    def __init__(self, sim):
        self._sim = sim
        self._s = None
        self._j = -1

    # ---- time and data
    @property
    def now(self):
        """Time of the decision: the close of the current clock bar (open + timeframe)."""
        return self._s.t[self._j] + self._s.tf

    @property
    def symbol(self):
        return self._s.name

    def bars(self, symbol=None) -> BarView:
        s = self._sim.by_name[symbol] if symbol is not None else self._s
        return BarView(s, self._j if s is self._s else s.cur)

    def next_bar_time(self, symbol=None):
        """Open time of the next clock bar (what an EA sees on the first tick of the new bar), or None at
        the end of the data. Time only, no prices."""
        s = self._sim.by_name[symbol] if symbol is not None else self._s
        k = (self._j if s is self._s else s.cur) + 1
        return s.t[k] if k < s.n else None

    def spec(self, symbol=None):
        return (self._sim.by_name[symbol] if symbol is not None else self._s).spec

    def is_trade_open(self, symbol, t):
        return _specs.is_trade_open(self._sim.by_name[symbol].spec, t)

    # ---- account
    @property
    def balance(self):
        return self._sim.balance

    @property
    def equity(self):
        return self._sim.equity(self.now)

    @property
    def used_margin(self):
        return self._sim.used_margin(self.now)

    @property
    def free_margin(self):
        return self.equity - self.used_margin

    def positions(self, symbol=None, group_id=None):
        return self._sim.position_views(symbol, group_id)

    def pending_orders(self, symbol=None):
        out = []
        for s in self._sim.syms:
            if symbol is None or s.name == symbol:
                out += [o for o in s.working]
                out += [op[1] for op in s.queue if op[0] == "order"] + [op[1] for op in s.waiting if op[0] == "order"]
        return out

    def new_group(self):
        return self._sim.new_gid()

    # ---- orders
    def _order(self, symbol, d, kind, lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb=None):
        return self._sim.place_order(self, symbol, d, kind, lots, price, sl, tp, sl_dist, tp_dist, group_id,
                                     session, tag, cb)

    def buy(self, symbol, lots, sl=None, tp=None, sl_dist=None, tp_dist=None, group_id=None, session=None, tag=None,
            cb=None):
        return self._order(symbol, 1, "market", lots, None, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def sell(self, symbol, lots, sl=None, tp=None, sl_dist=None, tp_dist=None, group_id=None, session=None, tag=None,
             cb=None):
        return self._order(symbol, -1, "market", lots, None, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def buy_stop(self, symbol, lots, price, sl=None, tp=None, group_id=None, session=None, tag=None,
                 sl_dist=None, tp_dist=None, cb=None):
        return self._order(symbol, 1, "stop", lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def sell_stop(self, symbol, lots, price, sl=None, tp=None, group_id=None, session=None, tag=None,
                  sl_dist=None, tp_dist=None, cb=None):
        return self._order(symbol, -1, "stop", lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def buy_limit(self, symbol, lots, price, sl=None, tp=None, group_id=None, session=None, tag=None,
                  sl_dist=None, tp_dist=None, cb=None):
        return self._order(symbol, 1, "limit", lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def sell_limit(self, symbol, lots, price, sl=None, tp=None, group_id=None, session=None, tag=None,
                   sl_dist=None, tp_dist=None, cb=None):
        return self._order(symbol, -1, "limit", lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb)

    def cancel(self, order):
        self._sim.queue_op(self._s_of_order(order), ("cancel", order))

    def _s_of_order(self, order):
        return order.sym

    def reprice(self, order, price):
        """Change the price of a pending order (applies from the next bar; ignored once the order has filled or been
        cancelled). ``+-inf`` makes it unreachable without cancelling it (price levels recomputed every bar)."""
        if order.kind == "market":
            raise ValueError("a market order has no price")
        self._sim.queue_op(order.sym, ("reprice", order, price))

    def modify(self, ticket, sl=UNCHANGED, tp=UNCHANGED):
        """Change stop / target of an open ticket (None removes). Applies from the next bar."""
        p = self._sim.pos_by_ticket.get(ticket)
        if p is None:
            raise KeyError("no open ticket %r" % (ticket,))
        self._sim.queue_op(p.sym, ("modify", ticket, sl, tp))

    def close(self, ticket, lots=None, at_close=False, session=None):
        """Close a ticket (``lots`` None = all) at the next bar's open. ``at_close=True`` closes NOW at the
        close of the bar that just ended (market-on-close, the convention of outcomes.py time exits)."""
        p = self._sim.pos_by_ticket.get(ticket)
        if p is None:
            raise KeyError("no open ticket %r" % (ticket,))
        if lots is not None and (lots <= 0 or lots > p.lots + 1e-9):
            raise ValueError("close lots %r outside 0..%r" % (lots, p.lots))
        if at_close:
            self._sim.close_at_bar_close(self._s, self._j, p, lots)
        else:
            self._sim.queue_op(p.sym, ("close", ticket, lots, session or self._sim.cfg.session_policy, "market"))

    def close_group(self, group_id, at_close=False):
        for p in list(self._sim.pos_by_ticket.values()):
            if p.gid == group_id:
                self.close(p.ticket, at_close=at_close)

    # ---- sizing and risk
    def open_risk(self, group_id=None):
        return self._sim.open_risk(self.now, group_id)

    def equity_at(self, t):
        """Account equity at time ``t`` (marks are the last processed bar closes)."""
        return self._sim.equity(t)

    def value_per_price_unit(self, symbol, t):
        """Account currency per 1.0 of price per lot at time ``t`` (contract size x conversion of the profit currency)."""
        s = self._sim.by_name[symbol]
        return s.spec.contract_size * self._sim.conv(s, t)

    def floor_lots(self, symbol, raw_lots):
        """``raw_lots`` rounded DOWN to the volume step and capped at the maximum; 0.0 when below the minimum (no counter)."""
        spec = self._sim.by_name[symbol].spec
        lots = round(min(math.floor(raw_lots / spec.volume_step + 1e-9) * spec.volume_step, spec.volume_max), 8)
        return lots if lots >= spec.volume_min - 1e-12 else 0.0

    @property
    def counters(self):
        return self._sim.counters

    def lots_for_risk_at(self, symbol, stop_distance, risk_fraction, group_id, t, n_orders=1):
        """As ``lots_for_risk`` but at time ``t`` (the fill time handed to an order callback) and for ``n_orders`` orders of
        that size at once (the caps are checked on n_orders x lots x risk per lot)."""
        return self._sim.lots_core(self._sim.by_name[symbol], t, stop_distance, risk_fraction, group_id, n_orders)

    def margin_ok(self, symbol, legs, t):
        """True if the account could open ``legs`` = [(direction, lots, price), ...] on ``symbol`` at time ``t`` (the margin
        check of a fill, applied to all legs together)."""
        return self._sim.margin_ok(self._sim.by_name[symbol], legs, t)

    def lots_for_risk(self, symbol, stop_distance, risk_fraction=0.005, group_id=None, price=None):
        """Lots risking ``risk_fraction`` of CURRENT equity over ``stop_distance`` (price units), rounded
        DOWN to the volume step. Returns 0.0 (and counts it) when below the minimum volume
        ("skipped_min_volume") or when the episode (0.5%) or total (4%) open-risk cap would be exceeded
        ("rejected_risk_cap")."""
        return self._sim.lots_for_risk(self, symbol, stop_distance, risk_fraction, group_id)


# ============================================================================================ results
@dataclass
class SimResult:
    tickets: pd.DataFrame
    episodes: pd.DataFrame
    equity: pd.Series
    costs: dict
    counters: dict
    balance: float
    open_positions: pd.DataFrame
    meta: dict

    def summary(self):
        return {"episodes": len(self.episodes), "tickets": len(self.tickets), "balance": self.balance,
                "net_pnl": float(self.episodes["net_pnl"].sum()) if len(self.episodes) else 0.0,
                "commission_established": self.meta["commission_established"], "counters": dict(self.counters)}


class _Pos:
    __slots__ = ("ticket", "gid", "sym", "d", "lots", "ep", "et", "ebt", "ei", "sl", "tp", "sl0", "tp0",
                 "comm_in", "spr_in", "slip_in", "swap_acc", "next_mid", "legs", "skip_tp", "ep_id", "risk0")


class _Sym:
    pass


# ============================================================================================ the simulator
class Simulation:
    def __init__(self, strategy, instruments, conversions=None, config: SimConfig | None = None):
        self.strategy = strategy
        self.cfg = config or SimConfig()
        if isinstance(instruments, dict):
            instruments = list(instruments.values())
        if not instruments:
            raise ValueError("no instruments")
        self.conversions = dict(conversions or {})
        self.acct = self.cfg.account_currency
        self.balance = float(self.cfg.start_balance)
        self.syms = []
        self.by_name = {}
        for k, inst in enumerate(instruments):
            if inst.symbol in self.by_name:
                raise ValueError("duplicate symbol %s" % inst.symbol)
            s = self._prepare(k, inst)
            self.syms.append(s)
            self.by_name[s.name] = s
        self.pos_by_ticket = {}
        self.next_ticket = 1
        self.next_oid = 1
        self.next_gid = 1
        self.groups = {}          # gid -> current episode record
        self.group_seq = {}
        self.ticket_rows = []
        self.episode_rows = []
        self.daily = {}
        self.cur_day = None
        self.costs = {"spread": 0.0, "commission": 0.0, "swap": 0.0, "slippage": 0.0}
        self.counters = {k: 0 for k in (
            "orders_placed", "orders_filled", "rejected_session", "waited_session", "rejected_margin",
            "rejected_risk_cap", "skipped_min_volume", "stop_outs", "cancelled", "negative_equity_days",
            "rejected_episode_cap", "rejected_total_cap", "declined_at_fill")}
        self.ctx = Context(self)
        self.last_t = 0

    # ------------------------------------------------------------------------------ preparation
    def _prepare(self, k, inst: Instrument):
        spec, clock, path, tab = inst.spec, inst.clock, inst.path, inst.spread_table
        s = _Sym()
        s.idx, s.inst, s.spec, s.name = k, inst, spec, spec.name
        n = len(clock)
        if n == 0:
            raise ValueError("%s: empty clock series" % s.name)
        s.n = n
        tf = inst.clock_seconds
        if tf is None:
            d = np.diff(clock.time)
            if len(d) == 0:
                raise ValueError("%s: cannot infer the clock timeframe from one bar" % s.name)
            vals, cnt = np.unique(d, return_counts=True)
            tf = int(vals[np.argmax(cnt)])
        s.tf = tf
        s.t, s.o, s.h, s.l, s.c = (clock.time.tolist(), clock.open.tolist(), clock.high.tolist(),
                                   clock.low.tolist(), clock.close.tolist())

        def ro(a):
            if a is None:
                return None
            v = a.view()
            v.flags.writeable = False
            return v
        s.ro_t, s.ro_o, s.ro_h, s.ro_l, s.ro_c, s.ro_v = (ro(clock.time), ro(clock.open), ro(clock.high),
                                                          ro(clock.low), ro(clock.close), ro(clock.volume))
        s.ftt = (clock.first_tick_time.astype(np.int64).tolist() if clock.first_tick_time is not None else s.t)
        s.profit_ccy = spec.currency_profit
        if s.profit_ccy != self.acct and s.profit_ccy not in self.conversions:
            raise MissingConversionError(
                "%s: profit currency %s has no conversion series into %s (provide conversions={'%s': "
                "ConversionSeries})" % (s.name, s.profit_ccy, self.acct, s.profit_ccy))
        # spreads
        s.spread_model = "none"
        if clock.spread is not None:
            sp = clock.spread
            s.spread_model = "explicit"
        elif tab is not None:
            if s.name not in tab.tables:
                raise SimulationError("spread table has no rows for %s" % s.name)
            sp = tab.spread_price(s.name, clock.time, spec.point)
            s.spread_model = "table"
        else:
            sp = np.zeros(n)
        s.sp = sp.tolist()
        if self.cfg.stress:
            if tab is None or s.name not in tab.tables:
                raise SimulationError("stress mode needs a spread table with rows for %s (median spread by hour)"
                                      % s.name)
            slip = tab.stress_slip_price(s.name, clock.time, spec.point)
        else:
            slip = np.zeros(n)
        s.slip = slip.tolist()
        # path
        s.has_path = path is not None and len(path) > 0
        if s.has_path:
            pt = path.time
            ps = np.searchsorted(pt, clock.time, side="left")
            pe = np.searchsorted(pt, clock.time + tf, side="left")
            s.ps, s.pe = ps.tolist(), pe.tolist()
            s.pt, s.po, s.ph, s.pl = pt.tolist(), path.open.tolist(), path.high.tolist(), path.low.tolist()
            if path.spread is not None:
                psp = path.spread
            elif tab is not None:
                psp = tab.spread_price(s.name, pt, spec.point)
            else:
                cidx = np.clip(np.searchsorted(clock.time, pt, side="right") - 1, 0, n - 1)
                psp = sp[cidx]
            s.psp = psp.tolist()
            if self.cfg.stress:
                pslip = tab.stress_slip_price(s.name, pt, spec.point)
            else:
                pslip = np.zeros(len(pt))
            s.pslip = pslip.tolist()
            # extended range per clock bar for the conservative "can anything trigger" pre-check
            hi_ext, lo_ext, spmax = clock.high.copy(), clock.low.copy(), np.nan_to_num(sp, nan=0.0).copy()
            ne = pe > ps
            if ne.any():
                starts = ps[ne]
                hi_ext[ne] = np.maximum(hi_ext[ne], np.maximum.reduceat(path.high, starts))
                lo_ext[ne] = np.minimum(lo_ext[ne], np.minimum.reduceat(path.low, starts))
                spmax[ne] = np.maximum(spmax[ne], np.maximum.reduceat(np.nan_to_num(psp, nan=0.0), starts))
            s.hi_ext, s.lo_ext, s.spmax = hi_ext.tolist(), lo_ext.tolist(), spmax.tolist()
        s.positions, s.working, s.queue, s.waiting = [], [], [], []
        s.cur = -1
        s.mark = s.c[0]
        s.mark_sp = 0.0
        return s

    # ------------------------------------------------------------------------------ conversions
    def rate(self, ccy, t):
        if ccy == self.acct:
            return 1.0
        ser = self.conversions.get(ccy)
        if ser is None:
            raise MissingConversionError("no conversion series for currency %s into %s (needed at time %d)"
                                         % (ccy, self.acct, t))
        return ser.rate_at(t)

    def conv(self, s, t):
        return 1.0 if s.profit_ccy == self.acct else self.rate(s.profit_ccy, t)

    def margin_of(self, s, d, lots, price, t, maintenance=False):
        spec = s.spec
        rate = (spec.margin_rate_maintenance_buy if d > 0 else spec.margin_rate_maintenance_sell) if maintenance \
            else (spec.margin_rate_initial_buy if d > 0 else spec.margin_rate_initial_sell)
        if maintenance and rate == 0:
            rate = spec.margin_rate_initial_buy if d > 0 else spec.margin_rate_initial_sell
        mode = spec.calc_mode
        if mode == 0:
            amt = lots * spec.contract_size / self.cfg.leverage
        elif mode == 5:
            amt = lots * spec.contract_size * rate
        elif mode == 2:
            amt = lots * spec.contract_size * price * rate
        else:
            raise NotImplementedError("margin calc mode %d of %s is not implemented (supported: %s)"
                                      % (mode, spec.name, _specs.MARGIN_CALC_MODES_SUPPORTED))
        mc = spec.currency_margin
        if mc == self.acct:
            return amt
        if mode in (0, 5) and mc == spec.currency_base and spec.currency_profit == self.acct:
            return amt * price
        if mode in (0, 5) and mc == spec.currency_base and mc in METAL_BASES:
            # metal cross (XAUEUR, XAGAUD, ...): the margin is in ounces; its value is amt x the instrument's own price in the
            # quote currency, converted with the quote currency's series (the same one that converts the profit)
            return amt * price * self.conv(s, t)
        return amt * self.rate(mc, t)

    # ------------------------------------------------------------------------------ account state
    def equity(self, t):
        eq = self.balance
        for s in self.syms:
            if s.positions:
                cv = self.conv(s, t)
                bid, ask = s.mark, s.mark + s.mark_sp
                cs = s.spec.contract_size
                for p in s.positions:
                    eq += p.d * ((bid if p.d > 0 else ask) - p.ep) * cs * p.lots * cv + p.swap_acc
        return eq

    def used_margin(self, t, maintenance=False):
        m = 0.0
        for s in self.syms:
            for p in s.positions:
                m += self.margin_of(s, p.d, p.lots, s.mark, t, maintenance)
        return m

    def position_views(self, symbol=None, group_id=None):
        out = []
        for s in (self.syms if symbol is None else [self.by_name[symbol]] if symbol in self.by_name else []):
            for p in s.positions:
                if group_id is not None and p.gid != group_id:
                    continue
                out.append(PositionView(p.ticket, p.gid, s.name, p.d, p.lots, p.ep, p.et, p.ebt, p.ei, p.sl, p.tp,
                                        p.swap_acc))
        return out

    def new_gid(self):
        g = self.next_gid
        self.next_gid += 1
        return g

    # ------------------------------------------------------------------------------ risk and sizing
    def _pos_risk(self, s, p, cv):
        if p.sl is None:
            return INF
        return max(0.0, p.d * (p.ep - p.sl)) * s.spec.contract_size * p.lots * cv

    def open_risk(self, t, group_id=None):
        r = 0.0
        for s in self.syms:
            for p in s.positions:
                if group_id is None or p.gid == group_id:
                    r += self._pos_risk(s, p, self.conv(s, t))
            for od in s.working:
                if group_id is None or od.gid == group_id:
                    r += od.risk_est
            for op in s.queue + s.waiting:
                if op[0] == "order" and (group_id is None or op[1].gid == group_id):
                    r += op[1].risk_est
        return r

    def lots_for_risk(self, ctx, symbol, stop_distance, risk_fraction, group_id):
        return self.lots_core(self.by_name[symbol], ctx.now, stop_distance, risk_fraction, group_id, 1)

    def lots_core(self, s, t, stop_distance, risk_fraction, group_id, n_orders=1):
        spec = s.spec
        if stop_distance <= 0:
            raise ValueError("stop_distance must be > 0")
        eq = self.equity(t)
        per_lot = stop_distance * spec.contract_size * self.conv(s, t)
        raw = risk_fraction * eq / per_lot if eq > 0 else 0.0
        lots = math.floor(raw / spec.volume_step + 1e-9) * spec.volume_step
        lots = round(min(lots, spec.volume_max), 8)
        if lots < spec.volume_min - 1e-12:
            self.counters["skipped_min_volume"] += 1
            return 0.0
        new_risk = n_orders * lots * per_lot
        tol = 1e-9 * max(eq, 1.0)
        if group_id is not None and self.open_risk(t, group_id) + new_risk > self.cfg.risk_per_episode * eq + tol:
            self.counters["rejected_risk_cap"] += 1
            self.counters["rejected_episode_cap"] += 1
            return 0.0
        if self.open_risk(t) + new_risk > self.cfg.risk_total * eq + tol:
            self.counters["rejected_risk_cap"] += 1
            self.counters["rejected_total_cap"] += 1
            return 0.0
        if group_id is None and new_risk > self.cfg.risk_per_episode * eq + tol:
            self.counters["rejected_risk_cap"] += 1
            self.counters["rejected_episode_cap"] += 1
            return 0.0
        return lots

    def margin_ok(self, s, legs, t):
        if not self.cfg.check_margin:
            return True
        need = self.used_margin(t) + sum(self.margin_of(s, d, lots, px, t) for d, lots, px in legs)
        return self.equity(t) >= need - 1e-9

    # ------------------------------------------------------------------------------ order intake
    def queue_op(self, s, op):
        s.queue.append(op)

    def place_order(self, ctx, symbol, d, kind, lots, price, sl, tp, sl_dist, tp_dist, group_id, session, tag, cb=None):
        s = self.by_name[symbol]
        spec = s.spec
        k = lots / spec.volume_step
        if lots < spec.volume_min - 1e-12 or lots > spec.volume_max + 1e-12 or abs(k - round(k)) > 1e-6:
            raise ValueError("%s: volume %r not valid (min %r, step %r, max %r)"
                             % (symbol, lots, spec.volume_min, spec.volume_step, spec.volume_max))
        if sl is not None and sl_dist is not None or tp is not None and tp_dist is not None:
            raise ValueError("give either an absolute level or a distance, not both")
        if kind != "market" and price is None:
            raise ValueError("pending orders need a price")
        policy = session or self.cfg.session_policy
        if policy not in ("wait", "reject"):
            raise ValueError("session must be 'wait' or 'reject'")
        gid = group_id if group_id is not None else self.new_gid()
        if group_id is not None:
            self.next_gid = max(self.next_gid, group_id + 1)
            for s2 in self.syms:
                for p in s2.positions:
                    if p.gid == group_id and s2 is not s:
                        raise ValueError("group %r belongs to %s" % (group_id, s2.name))
        o = Order()
        o.oid, o.sym, o.kind, o.d, o.lots, o.price = self.next_oid, s, kind, d, lots, price
        o.sl, o.tp, o.sl_dist, o.tp_dist, o.gid, o.policy, o.waited, o.status, o.tag = (
            sl, tp, sl_dist, tp_dist, gid, policy, False, "queued", tag)
        o.cb = cb
        self.next_oid += 1
        cv = self.conv(s, ctx.now)
        ref = price if price is not None else s.mark
        if cb is not None:
            o.risk_est = 0.0              # sized and stopped at the fill by the callback; its risk counts once it is open
        elif sl_dist is not None:
            o.risk_est = sl_dist * spec.contract_size * lots * cv
        elif sl is not None:
            o.risk_est = abs(ref - sl) * spec.contract_size * lots * cv
        else:
            o.risk_est = INF
        self.counters["orders_placed"] += 1
        s.queue.append(("order", o))
        return o

    # ------------------------------------------------------------------------------ swap
    def accrue(self, s, p, t):
        nm = p.next_mid
        if nm > t:
            return
        spec = s.spec
        stress = self.cfg.stress
        while nm <= t:
            ratio = spec.swap_ratios[((nm // 86400 - 1) + 4) % 7]
            if ratio:
                amt = _specs.swap_amount(spec, p.d, p.lots, ratio, s.mark, p.ep, self.conv(s, nm))
                if stress and amt < 0:
                    amt *= self.cfg.swap_stress_mult
                p.swap_acc += amt
                self.costs["swap"] -= amt
            nm += 86400
        p.next_mid = nm

    # ------------------------------------------------------------------------------ fills
    def _session_ok(self, s, ft):
        return (not s.spec.sessions_known) or _specs.is_trade_open(s.spec, ft)

    def _open_position(self, s, od, px, t, sp, slip, j, via_pending):
        spec = s.spec
        cs = spec.contract_size
        cv = self.conv(s, t)
        lots = od.lots
        if self.cfg.check_margin:
            need = self.used_margin(t) + self.margin_of(s, od.d, lots, px, t)
            if self.equity(t) < need - 1e-9:
                self.counters["rejected_margin"] += 1
                od.status = "rejected_margin"
                return None
        comm = spec.commission.per_side(lots, cs, px, cv)
        p = _Pos()
        p.ticket, p.gid, p.sym, p.d, p.lots, p.ep, p.et = self.next_ticket, od.gid, s, od.d, lots, px, int(t)
        self.next_ticket += 1
        p.ebt, p.ei = s.t[j], j
        p.sl = od.sl if od.sl_dist is None else px - od.d * od.sl_dist
        p.tp = od.tp if od.tp_dist is None else px + od.d * od.tp_dist
        if od.sl_dist is None and od.sl is None:
            p.sl = None
        p.sl0, p.tp0 = p.sl, p.tp
        p.comm_in = comm
        p.spr_in = (sp * cs * lots * cv) if od.d > 0 else 0.0
        p.slip_in = slip * cs * lots * cv
        p.swap_acc = 0.0
        p.next_mid = (int(t) // 86400 + 1) * 86400
        p.legs = 0
        p.skip_tp = via_pending
        self.balance -= comm
        self.costs["commission"] += comm
        self.costs["spread"] += p.spr_in
        self.costs["slippage"] += p.slip_in
        # episode bookkeeping
        g = self.groups.get(p.gid)
        if g is None:
            seq = self.group_seq.get(p.gid, 0)
            self.group_seq[p.gid] = seq + 1
            g = {"episode_id": "G%d" % p.gid if seq == 0 else "G%d.%d" % (p.gid, seq), "symbol": s.name,
                 "direction": p.d, "entry_time": int(t), "exit_time": int(t), "n_open": 0, "n_tickets": 0,
                 "net": 0.0, "risk": 0.0, "max_lots": 0.0, "comm": 0.0, "swap": 0.0}
            self.groups[p.gid] = g
        g["n_open"] += 1
        g["n_tickets"] += 1
        p.ep_id = g["episode_id"]
        if p.sl is not None:
            p.risk0 = abs(px - p.sl) * cs * lots * cv
            g["risk"] += p.risk0
        else:
            p.risk0 = float("nan")
        g["max_lots"] = max(g["max_lots"], sum(q.lots for q in self.pos_by_ticket.values() if q.gid == p.gid) + lots)
        s.positions.append(p)
        self.pos_by_ticket[p.ticket] = p
        self.counters["orders_filled"] += 1
        od.status = "filled"
        return p

    def _close_leg(self, s, p, lots, px, t, reason, sp, slip):
        spec = s.spec
        cs = spec.contract_size
        self.accrue(s, p, t)
        cv = self.conv(s, t)
        full = lots >= p.lots - 1e-9
        if full:
            lots = p.lots
        frac = lots / p.lots
        profit = p.d * (px - p.ep) * cs * lots * cv
        comm_out = spec.commission.per_side(lots, cs, px, cv)
        comm_in, spr_in, slip_in, swap = p.comm_in * frac, p.spr_in * frac, p.slip_in * frac, p.swap_acc * frac
        spr_out = (sp * cs * lots * cv) if p.d < 0 else 0.0
        slip_out = slip * cs * lots * cv
        net = profit + swap - comm_in - comm_out
        self.balance += profit + swap - comm_out
        self.costs["commission"] += comm_out
        self.costs["spread"] += spr_out
        self.costs["slippage"] += slip_out
        p.legs += 1
        self.ticket_rows.append({
            "ticket": p.ticket, "leg": p.legs, "group_id": p.gid, "episode_id": p.ep_id, "symbol": s.name,
            "direction": p.d, "lots": lots, "entry_time": p.et, "entry_bar_time": p.ebt, "entry_price": p.ep,
            "exit_time": int(t), "exit_price": px, "exit_reason": reason, "sl_initial": p.sl0, "tp_initial": p.tp0,
            "gross_pnl": profit, "commission": comm_in + comm_out, "swap": swap, "spread_cost": spr_in + spr_out,
            "slippage_cost": slip_in + slip_out, "net_pnl": net})
        g = self.groups[p.gid]
        g["net"] += net
        g["comm"] += comm_in + comm_out
        g["swap"] += swap
        g["exit_time"] = int(t)
        if full:
            s.positions.remove(p)
            del self.pos_by_ticket[p.ticket]
            g["n_open"] -= 1
            if g["n_open"] == 0:
                self.episode_rows.append({
                    "episode_id": g["episode_id"], "symbol": g["symbol"], "entry_time": g["entry_time"],
                    "exit_time": g["exit_time"], "net_pnl": g["net"], "direction": g["direction"],
                    "risk_amount": g["risk"], "n_tickets": g["n_tickets"], "max_lots": g["max_lots"],
                    "commission": g["comm"], "swap": g["swap"]})
                del self.groups[p.gid]
        else:
            p.comm_in -= comm_in
            p.spr_in -= spr_in
            p.slip_in -= slip_in
            p.swap_acc -= swap
            p.lots -= lots

    def close_at_bar_close(self, s, j, p, lots):
        """Market-on-close: fill at the close of bar j (bid for longs, ask for shorts), time = last second of bar."""
        slip = s.slip[j]
        c = s.c[j]
        sp = s.sp[j]
        if p.d > 0:
            px = c - slip
        else:
            if sp != sp:
                raise MissingSpreadError("%s: spread unknown at bar %d" % (s.name, j))
            px = c + sp + slip
        self._close_leg(s, p, lots if lots is not None else p.lots, px, s.t[j] + s.tf - 1, "moc", sp if sp == sp else 0.0, slip)

    def _apply_cb(self, s, od, px, o, sp, t, j):
        """Order callback (strategy sizing / stop at the moment of the fill): ``cb(order, fill_price, bar_open, spread,
        time, bar_index)`` returns None to decline the fill, or ``(lots, sl, tp)`` (sl / tp absolute levels or None).
        It may read the account at the fill (``ctx.lots_for_risk_at``, ``ctx.margin_ok``) and the bar's own open."""
        r = od.cb(od, px, o, sp, t, j)
        if r is None:
            od.status = "declined"
            self.counters["declined_at_fill"] += 1
            return False
        lots, sl, tp = r
        spec = s.spec
        k = lots / spec.volume_step
        if lots < spec.volume_min - 1e-12 or lots > spec.volume_max + 1e-12 or abs(k - round(k)) > 1e-6:
            raise ValueError("%s: callback volume %r not valid (min %r, step %r, max %r)"
                             % (s.name, lots, spec.volume_min, spec.volume_step, spec.volume_max))
        od.lots, od.sl, od.tp, od.sl_dist, od.tp_dist = lots, sl, tp, None, None
        return True

    # ------------------------------------------------------------------------------ operations at a step
    def _exec_op(self, s, j, op, st):
        """Returns True when the op is finished, False when it must wait for the trade session."""
        tt, ft, o, hi, lo, sp, slip = st
        kind = op[0]
        if kind == "modify":
            p = self.pos_by_ticket.get(op[1])
            if p is not None:
                if op[2] is not UNCHANGED:
                    p.sl = op[2]
                if op[3] is not UNCHANGED:
                    p.tp = op[3]
            return True
        if kind == "reprice":
            od = op[1]
            if od in s.working:
                od.price = op[2]
            return True
        if kind == "cancel":
            od = op[1]
            if od in s.working:
                s.working.remove(od)
                od.status = "cancelled"
                self.counters["cancelled"] += 1
            return True
        if kind == "order":
            od = op[1]
            if od.kind != "market":
                od.status = "working"
                s.working.append(od)
                return True
            if not self._session_ok(s, ft):
                if od.policy == "reject":
                    self.counters["rejected_session"] += 1
                    od.status = "rejected_session"
                    return True
                if not od.waited:
                    od.waited = True
                    self.counters["waited_session"] += 1
                return False
            if sp != sp:
                raise MissingSpreadError("%s: spread unknown for the fill at bar %d (time %d)" % (s.name, j, tt))
            px = (o + sp + slip) if od.d > 0 else (o - slip)
            if od.cb is not None and not self._apply_cb(s, od, px, o, sp, ft, j):
                return True
            self._open_position(s, od, px, ft, sp, slip, j, False)
            return True
        if kind == "close":
            p = self.pos_by_ticket.get(op[1])
            if p is None:
                return True
            if not self._session_ok(s, ft):
                if op[3] == "reject":
                    self.counters["rejected_session"] += 1
                    return True
                return False
            if p.d > 0:
                px = o - slip
            else:
                if sp != sp:
                    raise MissingSpreadError("%s: spread unknown for the fill at bar %d (time %d)" % (s.name, j, tt))
                px = o + sp + slip
            self._close_leg(s, p, op[2] if op[2] is not None else p.lots, px, ft, op[4], sp if sp == sp else 0.0, slip)
            return True
        raise SimulationError("unknown op %r" % (kind,))

    def _check_working(self, s, j, st):
        tt, ft, o, hi, lo, sp, slip = st
        for od in list(s.working):
            d = od.d
            px = None
            if sp != sp:
                raise MissingSpreadError("%s: spread unknown at bar %d" % (s.name, j))
            if od.kind == "stop":
                if d > 0:
                    if hi + sp >= od.price:
                        px = max(od.price, o + sp) + slip
                elif lo <= od.price:
                    px = min(od.price, o) - slip
            else:
                if d > 0:
                    if lo + sp <= od.price:
                        px = od.price + slip
                elif hi >= od.price:
                    px = od.price - slip
            if px is not None:
                s.working.remove(od)
                if od.cb is not None and not self._apply_cb(s, od, px, o, sp, tt, j):
                    continue
                self._open_position(s, od, px, tt, sp if d > 0 else 0.0, slip, j, True)

    def _check_exits(self, s, st):
        tt, ft, o, hi, lo, sp, slip = st
        had_skip = False
        for p in list(s.positions):
            sl, tp = p.sl, p.tp
            if sl is None and tp is None:
                had_skip |= p.skip_tp
                continue
            fill = None
            reason = None
            if p.d > 0:
                if sl is not None and lo <= sl:
                    fill, reason = (o if o <= sl else sl) - slip, "sl"
                elif tp is not None and not p.skip_tp and hi >= tp:
                    fill, reason = tp - slip, "tp"
            else:
                if sp != sp:
                    raise MissingSpreadError("%s: spread unknown while a short with stop/target is open" % s.name)
                if sl is not None and hi + sp >= sl:
                    fill, reason = (o + sp if o + sp >= sl else sl) + slip, "sl"
                elif tp is not None and not p.skip_tp and lo + sp <= tp:
                    fill, reason = tp + slip, "tp"
            had_skip |= p.skip_tp
            if fill is not None:
                self._close_leg(s, p, p.lots, fill, tt, reason, sp, slip)
        if had_skip:
            for p in s.positions:
                p.skip_tp = False

    def _step(self, s, j, st, first):
        if s.waiting:
            w, s.waiting = s.waiting, []
            for op in w:
                if not self._exec_op(s, j, op, st):
                    s.waiting.append(op)
        if first and s.queue:
            q, s.queue = s.queue, []
            for op in q:
                if not self._exec_op(s, j, op, st):
                    s.waiting.append(op)
        if s.working:
            self._check_working(s, j, st)
        if s.positions:
            self._check_exits(s, st)

    def _may_trigger(self, s, j):
        hi, lo, sp = s.hi_ext[j], s.lo_ext[j], s.spmax[j]
        for p in s.positions:
            if p.d > 0:
                if (p.sl is not None and lo <= p.sl) or (p.tp is not None and hi >= p.tp):
                    return True
            elif (p.sl is not None and hi + sp >= p.sl) or (p.tp is not None and lo + sp <= p.tp):
                return True
        for od in s.working:
            if od.kind == "stop":
                if (od.d > 0 and hi + sp >= od.price) or (od.d < 0 and lo <= od.price):
                    return True
            elif (od.d > 0 and lo + sp <= od.price) or (od.d < 0 and hi >= od.price):
                return True
        return False

    # ------------------------------------------------------------------------------ one clock bar
    def _process(self, s, j):
        if s.positions or s.working or s.queue or s.waiting:
            if s.has_path and s.pe[j] > s.ps[j]:
                if s.queue or s.waiting or self._may_trigger(s, j):
                    ps, pe = s.ps[j], s.pe[j]
                    for k in range(ps, pe):
                        if k == ps:
                            st = (s.t[j], s.ftt[j], s.o[j], s.ph[k], s.pl[k], s.psp[k], s.pslip[k])
                        else:
                            tk = s.pt[k]
                            st = (tk, tk, s.po[k], s.ph[k], s.pl[k], s.psp[k], s.pslip[k])
                        self._step(s, j, st, k == ps)
            else:
                self._step(s, j, (s.t[j], s.ftt[j], s.o[j], s.h[j], s.l[j], s.sp[j], s.slip[j]), True)
        s.mark = s.c[j]
        sp = s.sp[j]
        s.mark_sp = sp if sp == sp else 0.0
        s.cur = j

    def _stopout_check(self, s, j, t):
        used = self.used_margin(t, maintenance=True)
        if used <= 0:
            return
        eq = self.equity(t)
        if eq / used * 100.0 < self.cfg.stopout_level:
            # worst floating result first
            worst, wv = None, INF
            bid, ask = s.mark, s.mark + s.mark_sp
            for s2 in self.syms:
                cv = self.conv(s2, t)
                for p in s2.positions:
                    if any(op[0] == "close" and op[1] == p.ticket for op in p.sym.queue):
                        continue
                    px = s2.mark if p.d > 0 else s2.mark + s2.mark_sp
                    v = p.d * (px - p.ep) * s2.spec.contract_size * p.lots * cv + p.swap_acc
                    if v < wv:
                        worst, wv = p, v
            if worst is not None:
                worst.sym.queue.append(("close", worst.ticket, None, "wait", "stopout"))
                self.counters["stop_outs"] += 1

    # ------------------------------------------------------------------------------ days
    def _snapshot(self, day, t):
        eq = self.equity(t)
        if eq < 0:
            self.counters["negative_equity_days"] += 1
            eq = 0.0
        self.daily[day] = eq

    def _new_day(self, day, t):
        if self.cur_day is not None:
            self._snapshot(self.cur_day, self.cur_day * 86400 + 86399)
            for s in self.syms:
                for p in s.positions:
                    self.accrue(s, p, t)
        self.cur_day = day

    # ------------------------------------------------------------------------------ main loop
    def run(self) -> SimResult:
        syms = self.syms
        times = np.concatenate([np.array(s.t, dtype=np.int64) for s in syms])
        sidx = np.concatenate([np.full(s.n, s.idx, dtype=np.int64) for s in syms])
        bidx = np.concatenate([np.arange(s.n, dtype=np.int64) for s in syms])
        order = np.lexsort((sidx, times))
        us, uj = sidx[order].tolist(), bidx[order].tolist()
        ctx = self.ctx
        strat = self.strategy
        on_bar = strat.on_bar
        if hasattr(strat, "on_start"):
            ctx._s, ctx._j = syms[0], 0
            strat.on_start(ctx)
        cur_day = None
        t = 0
        for u in range(len(us)):
            s = syms[us[u]]
            j = uj[u]
            t = s.t[j]
            day = t // 86400
            if day != cur_day:
                self._new_day(day, t)
                cur_day = day
            self._process(s, j)
            if s.positions:
                self._stopout_check(s, j, t + s.tf)
            ctx._s, ctx._j = s, j
            on_bar(ctx, s.name, j)
        self.last_t = t
        if self.cfg.close_open_at_end:
            for s in syms:
                for p in list(s.positions):
                    sp = s.mark_sp
                    px = s.mark if p.d > 0 else s.mark + sp
                    self._close_leg(s, p, p.lots, px, s.t[-1] + s.tf - 1, "end", sp, 0.0)
        if self.cur_day is not None:
            self._snapshot(self.cur_day, self.cur_day * 86400 + 86399)
        if hasattr(strat, "on_end"):
            strat.on_end(ctx)
        return self._result()

    # ------------------------------------------------------------------------------ outputs
    def _result(self) -> SimResult:
        tcols = ["ticket", "leg", "group_id", "episode_id", "symbol", "direction", "lots", "entry_time",
                 "entry_bar_time", "entry_price", "exit_time", "exit_price", "exit_reason", "sl_initial",
                 "tp_initial", "gross_pnl", "commission", "swap", "spread_cost", "slippage_cost", "net_pnl"]
        tickets = pd.DataFrame(self.ticket_rows, columns=tcols)
        ecols = ["episode_id", "symbol", "entry_time", "exit_time", "net_pnl", "direction", "risk_amount",
                 "n_tickets", "max_lots", "commission", "swap"]
        episodes = pd.DataFrame(self.episode_rows, columns=ecols)
        days = sorted(self.daily)
        idx = pd.DatetimeIndex(pd.to_datetime(np.array(days, dtype=np.int64) * 86400, unit="s"), name="date")
        equity = pd.Series([self.daily[d] for d in days], index=idx, name="equity", dtype=float)
        rows = []
        for s in self.syms:
            for p in s.positions:
                rows.append({"ticket": p.ticket, "group_id": p.gid, "symbol": s.name, "direction": p.d,
                             "lots": p.lots, "entry_time": p.et, "entry_price": p.ep, "sl": p.sl, "tp": p.tp,
                             "swap": p.swap_acc})
        costs = dict(self.costs)
        costs["swap_cost"] = costs.pop("swap")          # positive = paid, negative = received
        costs["total"] = costs["spread"] + costs["commission"] + costs["swap_cost"] + costs["slippage"]
        costs["currency"] = self.acct
        comm_est = {s.name: s.spec.commission_established for s in self.syms}
        meta = {
            "cost_model": _costs.COST_MODEL_VERSION, "stress": self.cfg.stress,
            "commission_established": all(comm_est.values()), "commission_established_by_symbol": comm_est,
            "commission_notice": ("commission established for all symbols" if all(comm_est.values()) else
                                  "commission NOT established for: %s (charged as 0)" %
                                  ", ".join(k for k, v in comm_est.items() if not v)),
            "spread_model": {s.name: s.spread_model for s in self.syms},
            "path_series": {s.name: bool(s.has_path) for s in self.syms},
            "sessions_known": {s.name: bool(s.spec.sessions_known) for s in self.syms},
            "start_balance": self.cfg.start_balance, "account_currency": self.acct,
            "n_clock_bars": {s.name: s.n for s in self.syms},
            "balance_includes_open_position_swap": False,
        }
        return SimResult(tickets, episodes, equity, costs, dict(self.counters), self.balance,
                         pd.DataFrame(rows), meta)


def simulate(strategy, instruments, conversions=None, config: SimConfig | None = None) -> SimResult:
    """Run ``strategy`` over ``instruments`` (dict or list of ``Instrument``). Deterministic."""
    return Simulation(strategy, instruments, conversions, config).run()
