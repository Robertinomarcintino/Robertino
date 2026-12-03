# -*- coding: utf-8 -*-
"""Strategies of programme v1.9 s3g on the event simulator (``sim/event_sim.py``).

Q1 two-sided entry, Q2 adding to winners, Q3 scaling into stretched prices. Decisions are taken in ``on_bar`` at the CLOSE of
bar i from data up to bar i (levels: values "at the close of bar i" = element i+1 of the level arrays, which by construction
use bars <= i only). Entries are market or pending orders that the simulator fills; sizes and stops that depend on the fill
price or on the equity at the fill are set by order callbacks at the moment of the fill (the open of the fill bar may be used
where the definition says "at the open"). Every numbered decision is listed in DECISIONS (also written to findings.md).
"""
from __future__ import annotations

import math
from collections import Counter
from types import SimpleNamespace

import numpy as np

INF = float("inf")
CAP_EPISODES_Q3 = 8
MAX_UNITS_Q2 = 4

DECISIONS = [
    "Stop levels, targets and trails are changed at the close of a bar and act from the next bar (engine convention); a stop moved after an add is therefore active from the bar after the add's fill bar.",
    "A = ATR(20) Wilder of the timeframe, value at the close of the bar before the fill bar (= the decision bar for orders placed at its close). Ad = ATR(20) Wilder of server days (daily bars grouped from the unit's own bars, as s3d) at the previous completed server day; constant within a server day.",
    "Time exits at 'at most N bars' use the stage-3 convention: the bar of the first fill is bar 1; the position is closed at the CLOSE of bar N (market-on-close). 'Closed at the next open' (Q1 24 bars, Q3 X2) is a market close at the open of the next bar.",
    "D-035 (H1 spread-hour test): an entry that would fill in a bar whose hour fails the test is not taken. Orders for that bar are not placed (stop entries and ladders are made unreachable for that bar, market entries are skipped). Exits and stops are never blocked.",
    "Fill conventions are the event simulator's: buy at ask = bid + spread, sell at bid; a stop entry fills at max(price, open + spread); a limit fills AT its price even when the bar opens through it (conservative, no price improvement); a target fills at its price; a stop fills at the stop or at the open when the bar opens beyond it.",
    "Sizing uses the account equity at the moment of the fill (current equity at the fill bar's open, marks at the previous closes) and the distance from the actual fill price to the stop, in price units (spread and commission are costs, not part of the stop distance, except Q1 where the long leg's distance includes its spread).",
    "Episode id: one group per instrument that is reused; an episode runs from the first fill until the instrument is flat. One episode per instrument at a time for every structure.",
    "R of an episode = net result (after spread, commission, swap) / planned risk at the first fill: Q1 sum of both legs' stop risks (0.5% of equity); Q2 the first unit's stop risk (0.125% or 0.5%); Q3 the loss of the full ladder at the X1 stop sized at the first fill (0.5% of equity; X0b five times that). Q2 also reports net result as % of the equity at the first fill.",
    "Q1 (both sides): trigger price = open of the trigger bar (bid). Long stop = open - d, short stop = open + d, d in A. Equal lots for both legs, sized on the long leg whose fill-to-stop distance is d + spread, so each leg risks at most 0.25%. If either leg would fail the risk or margin check, neither is opened (trigger skipped and counted). TC counts as fired when its condition holds while flat and 12 bars have passed since the last fired TC (a fired trigger skipped by a cap or by the spread test still counts as the last trigger; 'within 12 bars' = fewer than 13 bars apart).",
    "Q1 R1: the trailing stop applies to the runner only (once the other leg is stopped); stop = max(current stop, highest close since the trigger bar - 2 A) for a long (mirror for a short), A at the latest close. Q1 R2: the stop goes to the runner's fill price and the target is entry + 4 d. 'At most 64 bars' runs from the trigger bar. 24 bars without a stop: both legs closed at the open of the next bar.",
    "Q1: 'both legs stopped' is counted from the ticket exit reasons (both 'sl'); a runner stopped by its trailing stop in profit also counts as stopped; the share of episodes where both legs ended at a loss is reported next to it.",
    "Q2 stop entries (I9 / I10): a buy stop at the highest high of the previous N bars and a sell stop at the lowest low of the previous N bars while flat, recomputed each bar; the first to fill cancels the other. Stop 2 A from the actual fill. Channel trail EC: stop = max(stop, lowest low of the previous 10 bars (20 for B2)) for a long, mirror for a short, each bar close, never loosened; max 256 bars from the first fill (s3f EC).",
    "Q2 B3 = S13 signals of research/p3_setups/signals with no filter: market entry at the next open, structural stop (signal bar low - 0.5 A) measured from the actual fill, floor 0.5 A, skipped when the stop is more than 4 A from the bid open (stage-3 rule); the same EC trail (10 bars) and 256-bar limit.",
    "Q2 adds: one stop order at last fill price +/- g A (A at the latest close), re-priced every bar; one add can fill per bar; at most 4 units. At each add every unit's stop is set to newest fill -/+ 2 A (A of the bar before the fill) but never loosened; the channel trail keeps working on all units (the stops of all units are the better of the two).",
    "Q2 units are sized at 0.125% (adds: 0.125% each at 2 A from their fill) or, for the comparison without adds, 0.125% and 0.5% at the base entry; the engine's episode cap (0.5%) and portfolio cap (4%) apply at every fill; a fill that would break a cap is declined and counted (an add that is declined can be tried again on later bars).",
    "Q3 ladder: all four rungs of both sides are standing limit orders recomputed every bar (O and Ad at the previous close); a first fill on one side makes the other side unreachable until the episode ends; each rung fills at most once per episode; a rung declined for margin is placed again. Origin NaN (new week for O2, warm-up): no new orders; open positions keep their last target.",
    "Q3 sizing: equal units, lots = equity at the first fill x 0.5% / (14 Ad x value per price unit) rounded down (the full ladder La or Lb stopped 2 Ad beyond the last rung loses 14 Ad per unit-set); X0a same lots, X0b five times those lots. X1 stop fixed at the first fill: O - (k_last + 2) Ad for a long. X2 closes everything at the next open when the episode is 240 bars old (first fill bar = bar 1).",
    "Q3 limit of 8 open episodes on the account: a first fill that would be the ninth is declined and counted; consecutive bars of declined fills on one instrument count as one skipped episode (events are also reported).",
    "Q3 target: every open unit carries a target at O, re-set each bar close to the origin value of the next bar; when several units fill in one bar the ladder prices of that bar's O and Ad are used for sizing; fills of a bar do not test the target in that bar (engine rule).",
    "Data end: positions still open at the last bar of an instrument are closed at its close (reason 'end') and kept in the episode statistics, flagged; the number is reported.",
]


class Skips(Counter):
    pass


def alive(o):
    return o is not None and o.status in ("queued", "working")


class Slot:
    """One standing pending order whose price is recomputed every bar. ``make(price)`` places a new order."""
    __slots__ = ("order", "px", "make")

    def __init__(self, make=None):
        self.order = None
        self.px = None
        self.make = make


def set_price(ctx, slot, price, make=None):
    """Standing order at ``price`` (a finite price or +-inf = unreachable): re-price if alive, else place a new one
    (never placed at an unreachable price)."""
    o = slot.order
    if o is not None and (o.status == "working" or o.status == "queued"):
        if price != slot.px:
            ctx.reprice(o, price)
            slot.px = price
    else:
        if price == INF or price == -INF:
            slot.order = None
            return
        slot.order = (make or slot.make)(ctx, price)
        slot.px = price


class Base:
    """Shared bookkeeping: per-symbol group ids, skip counters, per-episode records keyed by (symbol, first fill time)."""

    def __init__(self, ua: dict):
        self.ua = ua
        self.gid = {}
        self.skips = Skips()
        self.eps = {}
        self.last_bump = {}
        self.floor_min = 0.0              # largest account floating loss seen at a bar close (negative USD)
        self.floor_min_pct = 0.0

    def bump(self, reason, sym, j):
        """Count a declined fill: ``reason`` counts every declined bar; ``reason + '_runs'`` counts runs of consecutive bars on one symbol
        (a standing order that is declined stays in place and is declined again on every bar the price keeps touching it)."""
        self.skips[reason] += 1
        k = (reason, sym)
        if j - self.last_bump.get(k, -10 ** 9) > 1:
            self.skips[reason + "_runs"] += 1
        self.last_bump[k] = j

    def group(self, ctx, sym):
        g = self.gid.get(sym)
        if g is None:
            g = self.gid[sym] = ctx.new_group()
        return g

    def sized(self, ctx, sym, D, frac, t, gid, n_orders=1):
        """(lots, reason): lots risking ``frac`` of equity at stop distance D, reason in ok / min_volume / total_cap /
        episode_cap when 0."""
        c = ctx.counters
        b = (c["skipped_min_volume"], c["rejected_total_cap"], c["rejected_episode_cap"])
        lots = ctx.lots_for_risk_at(sym, D, frac, gid, t, n_orders)
        if lots > 0:
            return lots, "ok"
        if c["skipped_min_volume"] > b[0]:
            return 0.0, "min_volume"
        if c["rejected_total_cap"] > b[1]:
            return 0.0, "total_cap"
        return 0.0, "episode_cap"


# ============================================================================================================ Q1
Q1_TRIGGERS = ("TA", "TB", "TC")
Q1_D = (0.5, 1.0)
Q1_RUNNERS = ("R1", "R2")


class Q1(Base):
    def __init__(self, ua, trigger, dmult, runner):
        super().__init__(ua)
        self.trigger, self.dmult, self.runner = trigger, float(dmult), runner
        self.st = {}
        self.hour_target = {"TA": 9, "TB": 16}.get(trigger)

    def state(self, sym):
        s = self.st.get(sym)
        if s is None:
            s = self.st[sym] = SimpleNamespace(active=False, orders=None, j0=-1, d_dist=0.0, hc=-INF, lc=INF, runner_seen=False,
                                               closing=False, last_tc=-10 ** 9, t0=0)
        return s

    def on_bar(self, ctx, sym, i):
        u, st = self.ua[sym], self.state(sym)
        if st.orders is not None:
            if any(o.status in ("queued", "working") for o in st.orders):
                return                                             # waiting for the trade session
            st.orders = None
        pos = ctx.positions(sym)
        if st.active:
            if not pos:
                st.active = False
            else:
                self.manage(ctx, u, st, pos, i)
                return
        if pos:
            return
        j = i + 1
        if j >= u.n:
            return
        if self.trigger == "TC":
            if not (u.tc()[i] and j - st.last_tc >= 13):
                return
            st.last_tc = j
        else:
            if u.hour()[j] != self.hour_target:
                return
        if not u.ok[j]:
            self.skips["spread_hour"] += 1
            return
        A = u.A[i]
        if not (A > 0):
            self.skips["no_atr"] += 1
            return
        self.open_pair(ctx, sym, u, st, self.dmult * float(A))

    # ---------------------------------------------------------------- entry
    def open_pair(self, ctx, sym, u, st, d_dist):
        gid = self.group(ctx, sym)
        pair = SimpleNamespace(declined=False, lots=0.0)
        spec_vmin = ctx.spec(sym).volume_min

        def cb_long(od, px, o, sp, t, j):
            D = d_dist + sp
            lots, why = self.sized(ctx, sym, D, 0.0025, t, gid, n_orders=2)
            if lots == 0.0:
                pair.declined = True
                self.skips["skip_" + why] += 1
                return None
            if not ctx.margin_ok(sym, [(1, lots, px), (-1, lots, o)], t):
                pair.declined = True
                self.skips["skip_margin"] += 1
                return None
            pair.lots = lots
            st.active, st.j0, st.d_dist, st.t0 = True, j, d_dist, t
            st.hc, st.lc, st.runner_seen, st.closing = -INF, INF, False, False
            self.eps[(sym, t)] = {"j0": j, "d_dist": d_dist, "A_over_d": d_dist, "trigger": self.trigger, "equity0": ctx.equity_at(t),
                                  "planned_risk": lots * (2.0 * d_dist + sp) * ctx.value_per_price_unit(sym, t)}
            return lots, o - d_dist, None

        def cb_short(od, px, o, sp, t, j):
            if pair.declined:
                return None
            return pair.lots, o + d_dist, None

        o1 = ctx.buy(sym, spec_vmin, group_id=gid, cb=cb_long)
        o2 = ctx.sell(sym, spec_vmin, group_id=gid, cb=cb_short)
        st.orders = [o1, o2]

    # ---------------------------------------------------------------- management
    def manage(self, ctx, u, st, pos, i):
        c = float(u.c[i])
        st.hc = max(st.hc, c)
        st.lc = min(st.lc, c)
        n = i - st.j0 + 1
        if len(pos) >= 2:
            if n >= 24 and not st.closing:
                st.closing = True
                for p in pos:
                    ctx.close(p.ticket)
            return
        p = pos[0]
        d = p.direction
        A = float(u.A[i])
        if not st.runner_seen:
            st.runner_seen = True
            if self.runner == "R2":
                ctx.modify(p.ticket, sl=p.entry_price, tp=p.entry_price + d * 4.0 * st.d_dist)
        if self.runner == "R1" and A > 0:
            new = (st.hc - 2.0 * A) if d > 0 else (st.lc + 2.0 * A)
            if (d > 0 and new > p.sl) or (d < 0 and new < p.sl):
                ctx.modify(p.ticket, sl=new)
        if n >= 64:
            ctx.close(p.ticket, at_close=True)


# ============================================================================================================ Q2
Q2_BASES = ("B1", "B2", "B3")
CHANNEL_ENTRY = {"B1": 20, "B2": 55}
CHANNEL_EXIT = {"B1": 10, "B2": 20, "B3": 10}
MAX_BARS_Q2 = 256


class Q2(Base):
    """base in B1/B2/B3; ``step`` = g in A for adds (None = no adds); ``frac`` = risk per unit."""

    def __init__(self, ua, base, step, frac):
        super().__init__(ua)
        self.base, self.step, self.frac = base, step, float(frac)
        self.st = {}

    def state(self, sym):
        s = self.st.get(sym)
        if s is None:
            s = self.st[sym] = SimpleNamespace(d=0, j0=-1, n_units=0, last_fill=0.0, newest_stop=0.0, move=False,
                                               buy=Slot(), sell=Slot(), add=Slot(), sig=None, t0=0)
        return s

    def on_bar(self, ctx, sym, i):
        u, st = self.ua[sym], self.state(sym)
        pos = ctx.positions(sym)
        if st.sig is not None:
            if alive(st.sig):
                return
            st.sig = None
        if st.d != 0:
            if not pos:
                self.end(ctx, st)
            else:
                pos = self.manage(ctx, u, st, pos, i)
                if pos:
                    return
        if pos:
            return
        j = i + 1
        if j >= u.n:
            return
        if self.base == "B3":
            self.signal_entry(ctx, sym, u, st, i)
        else:
            self.stop_entries(ctx, sym, u, st, i)

    def end(self, ctx, st):
        for s in (st.add, st.buy, st.sell):
            if alive(s.order):
                ctx.cancel(s.order)
            s.order, s.px = None, None
        st.d, st.n_units, st.move = 0, 0, False

    # ---------------------------------------------------------------- flat: entries
    def stop_entries(self, ctx, sym, u, st, i):
        j = i + 1
        n = CHANNEL_ENTRY[self.base]
        hh, ll, A = u.hh(n)[i], u.ll(n)[i], u.A[i]
        gid = self.group(ctx, sym)
        vmin = ctx.spec(sym).volume_min
        if u.ok[j] and np.isfinite(hh) and np.isfinite(ll) and A > 0:
            pb, ps = float(hh), float(ll)
        else:
            pb, ps = INF, -INF                  # the entry hour fails the spread test (or no channel yet): nothing can fill
        set_price(ctx, st.buy, pb, lambda c, p: c.buy_stop(sym, vmin, p, group_id=gid, cb=self.cb_base(c, sym, u, st, gid)))
        set_price(ctx, st.sell, ps, lambda c, p: c.sell_stop(sym, vmin, p, group_id=gid, cb=self.cb_base(c, sym, u, st, gid)))

    def cb_base(self, ctx, sym, u, st, gid):
        def cb(od, px, o, sp, t, j):
            d = od.d
            if st.d != 0:
                return None
            Ap = float(u.A[j - 1])
            if not (Ap > 0):
                return None
            D = 2.0 * Ap
            return self.fill_first(ctx, sym, u, st, gid, d, px, D, D, t, j)
        return cb

    def fill_first(self, ctx, sym, u, st, gid, d, px, D, stop_dist, t, j):
        lots, why = self.sized(ctx, sym, D, self.frac, t, gid)
        if lots == 0.0:
            self.bump("skip_" + why, sym, j)
            return None
        if not ctx.margin_ok(sym, [(d, lots, px)], t):
            self.bump("skip_margin", sym, j)
            return None
        st.d, st.j0, st.n_units, st.last_fill, st.move, st.t0 = d, j, 1, px, False, t
        planned = lots * D * ctx.value_per_price_unit(sym, t)
        self.eps[(sym, t)] = {"j0": j, "planned_risk": planned, "equity0": ctx.equity_at(t), "adds": 0}
        return lots, px - d * stop_dist, None

    def signal_entry(self, ctx, sym, u, st, i):
        j = i + 1
        row = u.s13().get(i)
        if row is None:
            return
        side, S, Asig = row
        if not u.ok[j]:
            self.skips["spread_hour"] += 1
            return
        gid = self.group(ctx, sym)
        vmin = ctx.spec(sym).volume_min

        def cb(od, px, o, sp, t, jj):
            if st.d != 0:
                return None
            d = od.d
            if d * (o - S) > 4.0 * Asig:
                self.skips["skip_stop_beyond_4A"] += 1
                return None
            D = max(d * (px - S), 0.5 * Asig)
            return self.fill_first(ctx, sym, u, st, gid, d, px, D, D, t, jj)

        st.sig = (ctx.buy if side > 0 else ctx.sell)(sym, vmin, group_id=gid, cb=cb)

    # ---------------------------------------------------------------- open: stops, adds, time limit
    def manage(self, ctx, u, st, pos, i):
        d = st.d
        for s, slot in ((1, st.buy), (-1, st.sell)):
            if s != d and alive(slot.order):
                ctx.cancel(slot.order)
                slot.order, slot.px = None, None
        n = i - st.j0 + 1
        if n >= MAX_BARS_Q2:
            for p in pos:
                ctx.close(p.ticket, at_close=True)
            self.end(ctx, st)
            return []
        level = None
        if st.move:
            level = st.newest_stop
            st.move = False
        N = CHANNEL_EXIT[self.base]
        L = (u.ll(N)[i] if d > 0 else u.hh(N)[i])
        if np.isfinite(L):
            L = float(L)
            if level is None or (d > 0 and L > level) or (d < 0 and L < level):
                level = L
        if level is not None:
            for p in pos:
                if p.sl is None or (d > 0 and level > p.sl) or (d < 0 and level < p.sl):
                    ctx.modify(p.ticket, sl=level)
        if self.step is not None and st.n_units < MAX_UNITS_Q2:
            self.refresh_add(ctx, u, st, i)
        return pos

    def refresh_add(self, ctx, u, st, i):
        j = i + 1
        d = st.d
        A = u.A[i]
        sym = u.name
        gid = self.gid[sym]
        vmin = ctx.spec(sym).volume_min
        if j < u.n and u.ok[j] and A > 0:
            price = st.last_fill + d * self.step * float(A)
        else:
            price = INF if d > 0 else -INF
        set_price(ctx, st.add, price, lambda c, p: (c.buy_stop if d > 0 else c.sell_stop)(
            sym, vmin, p, group_id=gid, cb=self.cb_add(c, sym, u, st, gid)))

    def cb_add(self, ctx, sym, u, st, gid):
        def cb(od, px, o, sp, t, j):
            d = od.d
            if st.d != d or st.n_units >= MAX_UNITS_Q2:
                return None
            Ap = float(u.A[j - 1])
            if not (Ap > 0):
                return None
            D = 2.0 * Ap
            lots, why = self.sized(ctx, sym, D, self.frac, t, gid)
            if lots == 0.0:
                self.bump("add_skip_" + why, sym, j)
                return None
            if not ctx.margin_ok(sym, [(d, lots, px)], t):
                self.bump("add_skip_margin", sym, j)
                return None
            st.n_units += 1
            st.last_fill = px
            st.newest_stop = px - d * D
            st.move = True
            self.eps[(sym, st.t0)]["adds"] += 1
            return lots, px - d * D, None
        return cb


# ============================================================================================================ Q3
Q3_LADDERS = {"La": (1.5, 2.5, 3.5, 4.5), "Lb": (2.0, 3.0, 4.0, 5.0)}
Q3_EXITS = ("X0a", "X0b", "X1", "X2")
Q3C_EXITS = ("X1c", "X2c")       # programme v1.16 s3l: ladder frozen at the first fill
Q3_AGE_X2 = 240
LADDER_UNITS = 14.0           # sum over the 4 rungs of (distance of the rung to the X1 stop) in Ad: 5 + 4 + 3 + 2 for La and Lb


def dead_price(side):
    """A price at which a standing ladder order can never fill: buy limit -inf, sell limit +inf."""
    return -INF if side > 0 else INF


class Q3(Base):
    def __init__(self, ua, origin, ladder, exit_):
        super().__init__(ua)
        self.origin, self.ladder, self.ks, self.exit = origin, ladder, Q3_LADDERS[ladder], exit_
        self.frozen_ladder = exit_ in ("X1c", "X2c")          # rung prices fixed at the first fill
        self.has_stop = exit_ in ("X1", "X2", "X1c", "X2c")
        self.time_close = exit_ in ("X2", "X2c")
        self.mult = 5.0 if exit_ == "X0b" else 1.0
        self.st = {}
        self.lists = {}
        self.n_active = 0
        self.skip_events = 0
        self.skip_runs = 0
        self.rung_decl_margin = 0

    def state(self, ctx, sym):
        s = self.st.get(sym)
        if s is None:
            u = self.ua[sym]
            q = u.q3()
            self.lists[sym] = (q[self.origin].tolist(), q["Ad"].tolist(), u.ok.tolist())
            gid = self.group(ctx, sym)
            vmin = ctx.spec(sym).volume_min
            s = self.st[sym] = SimpleNamespace(dir=0, j0=-1, lots=0.0, S=None, consumed=[False] * 4, t0=0, closing=False,
                                               last_skip_j=-10 ** 9, slots={1: [], -1: []}, fro=None)
            for side in (1, -1):
                for k in range(4):
                    s.slots[side].append(Slot(lambda c, p, side=side, k=k: (c.buy_limit if side > 0 else c.sell_limit)(
                        sym, vmin, p, group_id=gid, cb=self.cb_rung(c, sym, s, gid, k))))
        return s

    def on_bar(self, ctx, sym, i):
        st = self.state(ctx, sym)
        if self.n_active:
            fl = ctx.equity - ctx.balance
            if fl < self.floor_min:
                self.floor_min = fl
                self.floor_min_pct = fl / ctx.balance if ctx.balance > 0 else 0.0
        j = i + 1
        pos = None
        if st.dir != 0:
            pos = ctx.positions(sym)
            if not pos:
                self.n_active -= 1
                st.dir, st.consumed, st.closing, st.S = 0, [False] * 4, False, None
            elif st.closing:
                return
            elif self.time_close and i - st.j0 + 1 >= Q3_AGE_X2:
                st.closing = True
                for p in pos:
                    ctx.close(p.ticket)
                for side in (1, -1):
                    for slot in st.slots[side]:
                        set_price(ctx, slot, dead_price(side))
                return
        if j >= self.ua[sym].n:
            return
        Ol, Adl, okl = self.lists[sym]
        O, Ad = Ol[j], Adl[j]
        valid = okl[j] and O == O and Ad == Ad and Ad > 0
        for side in ((1, -1) if st.dir == 0 else (st.dir,)):
            slots = st.slots[side]
            for k in range(4):
                if st.dir == side and st.consumed[k]:
                    continue
                if self.frozen_ladder and st.dir != 0:
                    # X1c / X2c: the remaining rungs stay at the prices of the first-fill bar (spread-hour rule still applies)
                    set_price(ctx, slots[k], st.fro[k] if okl[j] else dead_price(side))
                else:
                    set_price(ctx, slots[k], (O - side * self.ks[k] * Ad) if valid else dead_price(side))
        if pos and O == O:
            for p in pos:
                if p.tp != O:
                    ctx.modify(p.ticket, tp=O)

    def cb_rung(self, ctx, sym, st, gid, k):
        u = self.ua[sym]

        def cb(od, px, o, sp, t, j):
            d = od.d
            if st.dir != 0 and st.dir != d:
                return None
            Ol, Adl, okl = self.lists[sym]
            O, Ad = Ol[j], Adl[j]
            if st.dir == 0:
                if self.n_active >= CAP_EPISODES_Q3:
                    self.skip_events += 1
                    if j - st.last_skip_j > 1:
                        self.skip_runs += 1
                    st.last_skip_j = j
                    return None
                if not (O == O and Ad == Ad and Ad > 0):
                    return None
                vpp = ctx.value_per_price_unit(sym, t)
                lots = ctx.floor_lots(sym, 0.005 * ctx.equity_at(t) / (LADDER_UNITS * Ad * vpp))
                if lots == 0.0:
                    self.bump("skip_min_volume", sym, j)
                    return None
                if self.mult != 1.0:
                    lots = ctx.floor_lots(sym, lots * self.mult)
                if not ctx.margin_ok(sym, [(d, lots, px)], t):
                    self.bump("skip_margin", sym, j)
                    return None
                st.dir, st.j0, st.lots, st.t0, st.closing = d, j, lots, t, False
                st.S = (O - d * (self.ks[3] + 2.0) * Ad) if self.has_stop else None
                st.fro = [O - d * kk * Ad for kk in self.ks]
                st.consumed = [False] * 4
                self.n_active += 1
                self.eps[(sym, t)] = {"j0": j, "planned_risk": lots * LADDER_UNITS * Ad * vpp,
                                      "equity0": ctx.equity_at(t), "stop": st.S, "lots": lots, "O0": O, "Ad0": Ad}
                for slot in st.slots[-d]:
                    set_price(ctx, slot, dead_price(-d))
            elif not ctx.margin_ok(sym, [(d, st.lots, px)], t):
                self.rung_decl_margin += 1
                return None
            st.consumed[k] = True
            return st.lots, st.S, (O if O == O else None)
        return cb


# ============================================================================================================ Q5 (programme v1.17 s3m)
Q5_BASES = ("B3", "B4", "B1")
Q5_ADDS = ("safe", "equal", "none")
MAX_ADDS_Q5 = 3
MAX_BARS_Q5 = 256
SWING_BUF = 0.25
RISK_Q5 = 0.005
CHANNEL_Q5 = 20

DECISIONS_Q5Q7 = [
    "Q5 swings and break of structure (BOS): swing high / low of 7 bars, known 3 bars later (s3c, `signals.swings`); the arrays used by the strategies are built so that element i is read only from bar i + 3 on. BOS = a close above the latest KNOWN swing high that has not been broken before; each swing can be broken once, a newer swing replaces the older one as 'latest' (also when it is lower). Short side = mirror image (a close below the latest known unbroken swing low).",
    "Q5 trend filter for B4 is the s3c one (`trend_ok` of the signal module: close above the EMA20 of bars 24 times longer and that EMA rising; last completed higher bar only).",
    "Q5 initial stop: B3 = S13 structural stop as Q2 (signal bar low - 0.5 A); B4 = latest known swing low - 0.25 A at the BOS bar; B1 = latest known swing low - 0.25 A at the close before the fill bar; all with floor 0.5 A measured from the actual fill, skipped when the stop is more than 4 A away (B3 and B4 measured from the bid open as stage 3, B1 stop entry from the fill price). A signal with no known swing is skipped and counted. First unit sized at 0.5% of equity at its stop (R = this risk); the engine's 0.5% / 4% caps apply.",
    "Q5 break-even step: once a bar CLOSES at least 1 R in profit (R measured in price as the first unit's stop distance from the first fill, not in dollars of the whole position), the stop of all units moves to the first fill price if that is higher than the stop; it acts from the next bar and is tested once per episode.",
    "Q5 trail: when a swing low becomes known (bar i-3 at the close of bar i) the stop of all units goes to that swing low - 0.25 A (A at the close of bar i) if that is higher than the stop; never loosened; no target; at most 256 bars from the first fill (bar of first fill = bar 1, closed at the close of bar 256). A BOS after the last fill (bar of the BOS >= bar of the last fill) adds one unit at the next open, at most 3 adds; at that bar close the stop of all units is FIRST moved to the latest known swing low - 0.25 A (if higher; queued before the add order, so the engine applies it before the add fills). An add is an entry: the spread-hour test applies, one declined add is not retried (the BOS is used up).",
    "Q5 safe add: largest volume, not above the first unit's, such that the whole position closed at the new stop S gives at least zero before commission and financing, computed from the ACTUAL fill prices (asks) of all units and the actual fill price of the add (so the entry spreads are inside; stricter than 'before costs'): lots <= sum(lots_k (S - fill_k)) / (add fill - S), rounded down to the volume step; no add when that is below the minimum volume or when the add fills at or below S. Safe adds are not tested against the engine's 0.5% / 4% caps (the position cannot lose at S); they are tested against margin. Equal add: the first unit's volume, tested by the engine's caps with the risk of the add measured to the new stop, and by margin. Reasons for declined adds are counted per declined bar and per run (add_skip_*).",
    "Q5 classification of episodes with adds that ended at a loss (net < 0), in this order: gap (a stop filled below its level, at the open), time (closed by the 256-bar limit), data end, costs (result before commission and financing >= 0, spread included in the fills), unsafe size (result before costs < 0 without a gap: only possible with equal adds or an add filled when the stop was already breached). The number of lost episodes in which at least one add was declined (by the caps, minimum volume, margin, or because it could not be made safe) is reported next to it as 'cap'.",
    "Q7 recovery hedge: unit sized so that the hard-stop loss of the basket (price units: 4 z for L = 2, 11 z for L = 3, 20 z for L = 4 per unit, from the legs 1, 2, 4, 8 units with the target distance T = 2 z) is 0.5% of equity at the fill of leg 1, rounded down; E = actual fill price of leg 1 (the ask for a long); leg 1 has target E + T and stop E - z - T, leg 2 (2 units, stop order at E - z) has target E - z - T and stop E + T, leg 3 (4 units, stop order at E) target E + T and stop E - z - T, leg 4 (8 units, stop order at E - z) target E - z - T and stop E + T (the stop of a leg is the opposite target level, which is the hard stop of the basket once the last allowed leg is open). Short side = mirror image.",
    "Q7 legs 2 to 4 are stop orders that are placed at the close of the bar in which the previous leg filled (a buy stop at E cannot be placed in advance while price sits at E) and fill by the engine's rules (a stop fills at the worse of its price and the open); the spread-hour test applies to leg 1 only; a leg declined by the margin check is counted, is not retried, and the basket keeps its levels (its worst case then stays below the planned one). All legs are closed when any of them reaches a target or stop: the legs have their levels as engine targets / stops, and when at a bar close fewer tickets are open than legs were filled the rest is closed at that bar's close (counted as 'split_close'; it happens when the ask touches a short leg's level before the bid touches a long leg's).",
    "Q7 limit of 8 open baskets at once on the account (0.5% each = the 4% rule), one basket per instrument; a first leg that would be the ninth basket is declined and counted. Time: at most 256 bars from the first fill, then every leg is closed at the next open and pending legs are cancelled. R of an episode = net result / planned worst case (0.5% of equity at the fill of leg 1). The largest margin used is the largest of used margin (plus the margin of a leg at its fill) over bar closes and leg fills, in USD and as a share of equity at that moment.",
    "Q7 end classification of a basket: by time (closed by the 256-bar limit), at the data end, otherwise by the sign of its result before commission and financing: target (> 0) or hard stop (<= 0). The number of legs filled is the number of tickets.",
]


def better(d, new, cur):
    """True when ``new`` is a tighter stop than ``cur`` for side d (never loosen)."""
    return cur is None or (d > 0 and new > cur) or (d < 0 and new < cur)


class Q5(Base):
    """base in B3 / B4 / B1; ``be`` break-even step on / off; ``adds`` in safe / equal / none."""

    def __init__(self, ua, base, be, adds):
        super().__init__(ua)
        self.base, self.be, self.adds = base, bool(be), adds
        self.st = {}

    def state(self, sym):
        s = self.st.get(sym)
        if s is None:
            s = self.st[sym] = SimpleNamespace(d=0, j0=-1, t0=0, units=[], stop=None, D1=0.0, ep1=0.0, lots1=0.0, n_adds=0, last_fill_j=-1,
                                               be_done=False, buy=Slot(), sell=Slot(), sig=None, rec=None)
        return s

    def on_bar(self, ctx, sym, i):
        u, st = self.ua[sym], self.state(sym)
        pos = ctx.positions(sym)
        if st.sig is not None:
            if alive(st.sig):
                return
            st.sig = None
        if st.d != 0:
            if not pos:
                self.end(ctx, st)
            else:
                pos = self.manage(ctx, u, st, pos, i)
                if pos:
                    return
        if pos:
            return
        j = i + 1
        if j >= u.n:
            return
        if self.base == "B1":
            self.stop_entries(ctx, sym, u, st, i)
        else:
            self.signal_entry(ctx, sym, u, st, i)

    def end(self, ctx, st):
        for s in (st.buy, st.sell):
            if alive(s.order):
                ctx.cancel(s.order)
            s.order, s.px = None, None
        st.d, st.units, st.stop, st.rec, st.n_adds, st.be_done = 0, [], None, None, 0, False

    # ---------------------------------------------------------------- flat: entries
    def fill_first(self, ctx, sym, st, gid, d, px, D, t, j):
        lots, why = self.sized(ctx, sym, D, RISK_Q5, t, gid)
        if lots == 0.0:
            self.bump("skip_" + why, sym, j)
            return None
        if not ctx.margin_ok(sym, [(d, lots, px)], t):
            self.bump("skip_margin", sym, j)
            return None
        st.d, st.j0, st.t0, st.units, st.stop, st.D1, st.ep1, st.lots1 = d, j, t, [(lots, px)], px - d * D, D, px, lots
        st.n_adds, st.last_fill_j, st.be_done = 0, j, False
        st.rec = self.eps[(sym, t)] = {"j0": j, "planned_risk": lots * D * ctx.value_per_price_unit(sym, t), "equity0": ctx.equity_at(t),
                                       "adds": 0, "adds_declined": 0, "stop_final": st.stop}
        return lots, st.stop, None

    def signal_entry(self, ctx, sym, u, st, i):
        j = i + 1
        if self.base == "B3":
            row = u.s13().get(i)
            if row is None:
                return
            side, S, Asig = row
        else:
            q = u.q5()
            A = float(u.A[i])
            if q["bos_up"][i] and q["trend_up"][i]:
                side, sw = 1, float(q["SL"][i])
            elif q["bos_dn"][i] and q["trend_dn"][i]:
                side, sw = -1, float(q["SH"][i])
            else:
                return
            if not (A > 0) or sw != sw:
                self.skips["skip_no_swing_or_atr"] += 1
                return
            S, Asig = sw - side * SWING_BUF * A, A
        if not u.ok[j]:
            self.skips["spread_hour"] += 1
            return
        gid = self.group(ctx, sym)
        vmin = ctx.spec(sym).volume_min

        def cb(od, px, o, sp, t, jj):
            if st.d != 0:
                return None
            d = od.d
            if d * (o - S) > 4.0 * Asig:
                self.skips["skip_stop_beyond_4A"] += 1
                return None
            return self.fill_first(ctx, sym, st, gid, d, px, max(d * (px - S), 0.5 * Asig), t, jj)

        st.sig = (ctx.buy if side > 0 else ctx.sell)(sym, vmin, group_id=gid, cb=cb)

    def stop_entries(self, ctx, sym, u, st, i):
        j = i + 1
        hh, ll, A = u.hh(CHANNEL_Q5)[i], u.ll(CHANNEL_Q5)[i], u.A[i]
        gid = self.group(ctx, sym)
        vmin = ctx.spec(sym).volume_min
        if u.ok[j] and np.isfinite(hh) and np.isfinite(ll) and A > 0:
            pb, ps = float(hh), float(ll)
        else:
            pb, ps = INF, -INF
        cb = self.cb_stop_entry(ctx, sym, u, st, gid)
        set_price(ctx, st.buy, pb, lambda c, p: c.buy_stop(sym, vmin, p, group_id=gid, cb=cb))
        set_price(ctx, st.sell, ps, lambda c, p: c.sell_stop(sym, vmin, p, group_id=gid, cb=cb))

    def cb_stop_entry(self, ctx, sym, u, st, gid):
        def cb(od, px, o, sp, t, j):
            if st.d != 0:
                return None
            d = od.d
            Ap = float(u.A[j - 1])
            q = u.q5()
            sw = float(q["SL"][j - 1] if d > 0 else q["SH"][j - 1])
            if not (Ap > 0) or sw != sw:
                self.skips["skip_no_swing_or_atr"] += 1
                return None
            S = sw - d * SWING_BUF * Ap
            if d * (px - S) > 4.0 * Ap:
                self.skips["skip_stop_beyond_4A"] += 1
                return None
            return self.fill_first(ctx, sym, st, gid, d, px, max(d * (px - S), 0.5 * Ap), t, j)
        return cb

    # ---------------------------------------------------------------- open: break-even, trail, adds, time limit
    def manage(self, ctx, u, st, pos, i):
        d = st.d
        for slot in (st.buy, st.sell):
            if alive(slot.order):
                ctx.cancel(slot.order)
            slot.order, slot.px = None, None
        if i - st.j0 + 1 >= MAX_BARS_Q5:
            for p in pos:
                ctx.close(p.ticket, at_close=True)
            self.end(ctx, st)
            return []
        q = u.q5()
        A, c = float(u.A[i]), float(u.c[i])
        new = st.stop
        if self.be and not st.be_done and d * (c - st.ep1) >= st.D1:
            st.be_done = True
            if better(d, st.ep1, new):
                new = st.ep1
        sw = float(q["newL"][i] if d > 0 else q["newH"][i])
        if sw == sw and A > 0:
            cand = sw - d * SWING_BUF * A
            if better(d, cand, new):
                new = cand
        add = False
        if self.adds != "none" and st.n_adds < MAX_ADDS_Q5 and i >= st.last_fill_j and (q["bos_up"][i] if d > 0 else q["bos_dn"][i]):
            lat = float(q["SL"][i] if d > 0 else q["SH"][i])
            if lat == lat and A > 0:
                cand = lat - d * SWING_BUF * A
                if better(d, cand, new):
                    new = cand
            add = True
        if better(d, new, st.stop):
            for p in pos:
                ctx.modify(p.ticket, sl=new)
            st.stop = new
            st.rec["stop_final"] = new
        if add:
            j = i + 1
            if j >= u.n or not u.ok[j]:
                self.skips["add_skip_spread_hour"] += 1
            else:
                sym = u.name
                st.sig = (ctx.buy if d > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, group_id=self.gid[sym], cb=self.cb_add(ctx, sym, st, self.gid[sym]))
        return pos

    def cb_add(self, ctx, sym, st, gid):
        def cb(od, px, o, sp, t, j):
            d = od.d
            if st.d != d or not st.units or st.n_adds >= MAX_ADDS_Q5:
                return None

            def decline(reason):
                self.bump(reason, sym, j)
                st.rec["adds_declined"] += 1
                return None
            if not ctx.positions(sym):               # the position was stopped (e.g. at a weekend gap) before the add could fill
                return decline("add_skip_stopped_out")
            S = st.stop
            a = d * (px - S)
            if not a > 0:
                return decline("add_skip_gap")
            if self.adds == "safe":
                P = sum(l * d * (S - ep) for l, ep in st.units)
                lots = ctx.floor_lots(sym, min(st.lots1, P / a)) if P > 0 else 0.0
                if lots == 0.0:
                    return decline("add_skip_safe_none")
            else:
                frac = st.lots1 * a * ctx.value_per_price_unit(sym, t) / ctx.equity_at(t) * (1.0 + 1e-9)
                lots, why = self.sized(ctx, sym, a, frac, t, gid)
                if lots == 0.0:
                    return decline("add_skip_" + why)
                lots = min(lots, st.lots1)
            if not ctx.margin_ok(sym, [(d, lots, px)], t):
                return decline("add_skip_margin")
            st.units.append((lots, px))
            st.n_adds += 1
            st.last_fill_j = j
            st.rec["adds"] += 1
            return lots, S, None
        return cb


# ============================================================================================================ Q7
Q7_TRIGGERS = ("B3", "B4")
Q7_ZONES = (1.0, 2.0)
Q7_LEGS = (2, 3, 4)
Q7_WORST = {2: 4.0, 3: 11.0, 4: 20.0}      # hard-stop loss of the basket in z per unit lot (derived in DECISIONS_Q5Q7)
MAX_BARS_Q7 = 256
CAP_BASKETS = 8
RISK_Q7 = 0.005


class Q7(Base):
    """trigger in B3 / B4, zone z in A, leg limit L in 2 / 3 / 4."""

    def __init__(self, ua, trigger, zone, legs):
        super().__init__(ua)
        self.trigger, self.zone, self.L = trigger, float(zone), int(legs)
        self.st = {}
        self.n_active = 0
        self.margin_max = 0.0
        self.margin_max_pct = 0.0

    def state(self, sym):
        s = self.st.get(sym)
        if s is None:
            s = self.st[sym] = SimpleNamespace(d=0, j0=-1, t0=0, E=0.0, z=0.0, U=0.0, Lo=0.0, ul=0.0, n_legs=0, pend=None, sig=None,
                                               closing=False, no_more=False, rec=None, placed=0)
        return s

    def note_margin(self, ctx, sym, extra=None):
        sim = ctx._sim
        s = sim.by_name[sym]
        t = ctx.now if extra is None else extra[3]
        m = sim.used_margin(t)
        if extra is not None:
            d, lots, px, _ = extra
            m += sim.margin_of(s, d, lots, px, t)
        eq = sim.equity(t)
        if m > self.margin_max:
            self.margin_max = m
            self.margin_max_pct = m / eq if eq > 0 else float("inf")

    def on_bar(self, ctx, sym, i):
        u, st = self.ua[sym], self.state(sym)
        if self.n_active:
            self.note_margin(ctx, sym)
        pos = ctx.positions(sym)
        if st.sig is not None:
            if alive(st.sig):
                return
            st.sig = None
        if st.d != 0:
            if not pos:
                self.end(ctx, st)
            elif st.closing:
                return
            elif len(pos) < st.n_legs:
                self.skips["split_close"] += 1
                for p in pos:
                    ctx.close(p.ticket, at_close=True)
                self.end(ctx, st)
            else:
                if i - st.j0 + 1 >= MAX_BARS_Q7:
                    st.closing = True
                    if alive(st.pend):
                        ctx.cancel(st.pend)
                    for p in pos:
                        ctx.close(p.ticket)
                else:
                    self.place_next(ctx, u, st, i)
                return
        if ctx.positions(sym):
            return
        j = i + 1
        if j >= u.n:
            return
        self.trigger_entry(ctx, sym, u, st, i)

    def end(self, ctx, st):
        if alive(st.pend):
            ctx.cancel(st.pend)
        self.n_active -= 1
        st.d, st.n_legs, st.pend, st.closing, st.no_more, st.rec, st.placed = 0, 0, None, False, False, None, 0

    # ---------------------------------------------------------------- trigger and leg 1
    def trigger_entry(self, ctx, sym, u, st, i):
        j = i + 1
        if self.trigger == "B3":
            row = u.s13().get(i)
            if row is None:
                return
            side = row[0]
        else:
            q = u.q5()
            if q["bos_up"][i] and q["trend_up"][i]:
                side = 1
            elif q["bos_dn"][i] and q["trend_dn"][i]:
                side = -1
            else:
                return
        A = float(u.A[i])
        if not (A > 0):
            self.skips["no_atr"] += 1
            return
        if not u.ok[j]:
            self.skips["spread_hour"] += 1
            return
        z = self.zone * A
        gid = self.group(ctx, sym)
        vmin = ctx.spec(sym).volume_min
        W = Q7_WORST[self.L]

        def cb(od, px, o, sp, t, jj):
            if st.d != 0:
                return None
            if self.n_active >= CAP_BASKETS:
                self.bump("skip_total_cap", sym, jj)
                return None
            d = od.d
            vpp = ctx.value_per_price_unit(sym, t)
            ul = ctx.floor_lots(sym, RISK_Q7 * ctx.equity_at(t) / (W * z * vpp))
            if ul == 0.0:
                self.bump("skip_min_volume", sym, jj)
                return None
            if ul * 2 ** (self.L - 1) > ctx.spec(sym).volume_max + 1e-9:
                self.bump("skip_volume_max", sym, jj)
                return None
            if not ctx.margin_ok(sym, [(d, ul, px)], t):
                self.bump("skip_margin", sym, jj)
                return None
            T = 2.0 * z
            st.d, st.j0, st.t0, st.E, st.z, st.ul = d, jj, t, px, z, ul
            st.U, st.Lo = px + d * T, px - d * (z + T)
            st.n_legs, st.pend, st.closing, st.no_more, st.placed = 1, None, False, False, 1
            self.n_active += 1
            st.rec = self.eps[(sym, t)] = {"j0": jj, "planned_risk": ul * W * z * vpp, "equity0": ctx.equity_at(t), "legs_declined": 0,
                                           "E": px, "z": z, "unit": ul, "U": st.U, "Lo": st.Lo}
            self.note_margin(ctx, sym, (d, ul, px, t))
            return ul, st.Lo, st.U
        st.sig = (ctx.buy if side > 0 else ctx.sell)(sym, vmin, group_id=gid, cb=cb)

    # ---------------------------------------------------------------- legs 2 .. L
    def place_next(self, ctx, u, st, i):
        if st.no_more or st.n_legs >= self.L or st.n_legs < 1 or alive(st.pend) or st.placed > st.n_legs:
            return
        k = st.n_legs + 1
        sym = u.name
        d0 = st.d
        dirk = d0 if k % 2 == 1 else -d0
        lots = round(st.ul * 2 ** (k - 1), 8)
        price = st.E if k % 2 == 1 else st.E - d0 * st.z
        tp, sl = (st.U, st.Lo) if k % 2 == 1 else (st.Lo, st.U)
        gid = self.gid[sym]

        def cb(od, px, o, sp, t, j):
            if st.d == 0 or st.closing or st.n_legs != k - 1:
                return None
            if not ctx.margin_ok(sym, [(dirk, lots, px)], t):
                self.bump("leg_declined_margin", sym, j)
                st.no_more = True
                st.rec["legs_declined"] += 1
                return None
            st.n_legs = k
            self.note_margin(ctx, sym, (dirk, lots, px, t))
            return lots, sl, tp
        st.placed = k
        st.pend = (ctx.buy_stop if dirk > 0 else ctx.sell_stop)(sym, lots, price, group_id=gid, cb=cb)
