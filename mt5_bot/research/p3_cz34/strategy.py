# -*- coding: utf-8 -*-
"""CZ-3.4 on the event simulator (programme v1.27 s3u). One account per instrument (10,000 USD), orders at the close of the signal bar, fills at the next
open with spread, commission and financing of the cost model.

Management of an open position is written once, in the frame where the position is a long (``features.mirror_view``: prices negated for a short;
the source's short branch is the mirror of its long branch, checked line by line). ``ustop`` is the unified stop in that frame.

Definitions (``mode``): TV (the stop of unit 1 reaches the book only at the close of the fill bar), LIVE (stop from the fill), NOADD (LIVE without adds),
AA (LIVE, only A and A+ open), APLUS (LIVE, only A+ opens), ENTRY (unit 1, the script's first stop, target 2 R, 64 bars, nothing else).
Sizing: risk fractions of the script scaled so that A+ = 0.5%: A+ 0.50, A 0.40, B 0.30, C 0.16, add 0.225 (per cent of equity at the fill) over the
distance signal close -> first stop (adds: close -> safe stop, floor 0.45 ATR); lots rounded down; below the minimum lot = declined and counted."""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

from research.p3_cz34 import features as FT

RISK = {4: 0.0050, 3: 0.0040, 2: 0.0030, 1: 0.0016}
ADD_RISK = 0.00225
GRADE_NAME = {4: "A+", 3: "A", 2: "B", 1: "C"}
MODES = ("TV", "LIVE", "NOADD", "AA", "APLUS", "ENTRY")
MAX_UNITS = 3
PYR_GAP = 6
WICK = 0.65
ENTRY_BARS = 64
ENTRY_TARGET_R = 2.0


class _S:
    """State of one instrument (the script's var block)."""

    def __init__(self, cz):
        self.cz = cz
        self.f = cz.f
        self.u = cz.unit
        self.views = {}
        self.sig = set(np.nonzero((cz.f["gradeB"] > 0) | (cz.f["gradeS"] > 0))[0].tolist())
        self.lastPyr = -999
        self.reset()

    def reset(self):
        self.active = False
        self.side = 0
        self.sig_bar = -1
        self.fill_bar = None
        self.entry_close = math.nan
        self.sl0 = math.nan
        self.dist = math.nan
        self.grade = 0
        self.ustop = math.nan
        self.sent = None
        self.stage = "1"
        self.pushed = self.pulled = self.be = self.bos_ready = False
        self.anchor = math.nan
        self.peak = math.nan
        self.closing = False
        self.gid = None
        self.meta = None


def _nan(x):
    return x != x


def _fmax(a, b):
    return math.nan if (a != a or b != b) else (a if a > b else b)


def _fmin(a, b):
    return math.nan if (a != a or b != b) else (a if a < b else b)


class CZ34:
    def __init__(self, czunits: dict, mode: str, entries: dict | None = None, xcheck: tuple | None = None):
        assert mode in MODES, mode
        self.mode = mode
        self.tv = mode == "TV"
        self.adds = mode in ("TV", "LIVE", "AA", "APLUS")
        self.flip = mode != "ENTRY"
        self.min_grade = {"AA": 3, "APLUS": 4}.get(mode, 1)
        self.S = {s: _S(cz) for s, cz in czunits.items()}
        self.episodes = []                      # meta of every filled unit 1 (finished by ``on_end``)
        self.cnt = Counter()
        self.decl = Counter()                   # declines by grade and reason
        self.xcheck = xcheck                    # cross-check against the screening kernel only: (floor, skip) in units of ATR(20); signals outside are declined
        self.entries = entries                  # random benchmark: {symbol: {bar: (side, grade, dist_atr)}}; None = the script's own signals

    # ------------------------------------------------------------------ helpers
    def _view(self, S, side):
        v = S.views.get(side)
        if v is None:
            v = S.views[side] = FT.mirror_view(S.f, side)
        return v

    def _signal(self, S, j):
        """(side, grade, sl) of the signal at bar j, or None. The script tests the long entry first; ``sl < close`` is part of the entry condition."""
        f = S.f
        c = f["c"][j]
        gB, gS = int(f["gradeB"][j]), int(f["gradeS"][j])
        if gB >= self.min_grade and gB > 0:
            sl = f["slB"][j]
            if sl == sl and sl < c:
                return 1, gB, float(sl)
        if gS >= self.min_grade and gS > 0:
            sl = f["slS"][j]
            if sl == sl and sl > c:
                return -1, gS, float(sl)
        return None

    # ------------------------------------------------------------------ engine hook
    def on_bar(self, ctx, sym, j):
        S = self.S[sym]
        if S.active:
            pos = ctx.positions(sym)
            if pos:
                if self._manage(ctx, sym, S, j, pos) != "closed_at_close":
                    return
                self._finish(S)                           # ENTRY: the 64th bar was closed at its close; the bar is free for a new signal (kernel convention)
                pos = None
            if pos is None:
                pass
            elif ctx.pending_orders(sym):
                return                                    # unit 1 waits for the trade session
            else:
                self._finish(S)
        if j not in S.sig:
            return
        sg = self._signal(S, j)
        if sg is None:
            return
        self._enter(ctx, sym, S, j, *sg)

    def _finish(self, S):
        S.reset()

    # ------------------------------------------------------------------ entry
    def _enter(self, ctx, sym, S, j, side, grade, sl0):
        f = S.f
        c = float(f["c"][j])
        S.active, S.side, S.sig_bar, S.grade = True, side, j, grade
        S.entry_close, S.sl0, S.dist = c, sl0, side * (c - sl0)
        S.ustop = side * sl0
        S.sent = None
        S.stage = "1"
        S.peak = side * c
        S.gid = ctx.new_group()
        self.cnt["orders_unit1"] += 1
        meta = {"gid": S.gid, "symbol": sym, "side": side, "grade": grade, "sig_bar": j, "sig_time": int(f["t"][j]), "entry_close": c, "sl0": sl0,
                "dist": S.dist, "atr": float(f["atr"][j]), "atr20": float(S.u.A[j]), "adds": 0, "stage": "1", "flipped": False,
                "fill_bar": -1, "lots1": 0.0, "risk_money": math.nan, "fill_px": math.nan, "fill_stop_hit": False, "spring_lowered": 0,
                "profile": S.cz.profile, "group": S.cz.group}
        S.meta = meta
        self.episodes.append(meta)
        u = S.u

        def cb(od, px, o, sp, t, j2, S=S, meta=meta, side=side, grade=grade, sl0=sl0, sig_bar=j):
            if not bool(u.ok[j2]):
                self.decl[(grade, "entry_hour_fails_D035")] += 1
                meta["declined"] = "entry_hour_fails_D035"
                return None
            if self.mode == "ENTRY":
                dist = side * (px - sl0)
                if not dist > 0:
                    self.decl[(grade, "fill_beyond_stop")] += 1
                    meta["declined"] = "fill_beyond_stop"
                    return None
                if self.xcheck is not None and not (self.xcheck[0] * float(u.A[sig_bar]) <= dist <= self.xcheck[1] * float(u.A[sig_bar])):
                    self.decl[(grade, "crosscheck_outside_floor_skip")] += 1
                    meta["declined"] = "crosscheck"
                    return None
            else:
                dist = S.dist
            vpu = ctx.value_per_price_unit(sym, t)
            lots = ctx.floor_lots(sym, RISK[grade] * ctx.equity_at(t) / (dist * vpu))
            if lots <= 0:
                self.decl[(grade, "below_minimum_lot")] += 1
                meta["declined"] = "below_minimum_lot"
                return None
            meta.update(fill_bar=j2, lots1=lots, risk_money=lots * dist * vpu, fill_px=float(px), fill_dist=dist,
                        fill_stop_hit=bool((u.l[j2] <= sl0) if side > 0 else (u.h[j2] + u.sp[j2] >= sl0)))
            S.fill_bar = j2
            tp = None
            if self.mode == "ENTRY":
                tp = px + side * ENTRY_TARGET_R * dist
            sl = None if self.tv else sl0
            if sl is not None:
                S.sent = sl0
            return lots, sl, tp
        (ctx.buy if side > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, group_id=S.gid, cb=cb)

    # ------------------------------------------------------------------ management of an open position (bar j just closed)
    def _manage(self, ctx, sym, S, j, pos):
        if self.mode == "ENTRY":
            if S.fill_bar is not None and j - S.fill_bar + 1 >= ENTRY_BARS:
                for p in pos:
                    ctx.close(p.ticket, at_close=True)
                return "closed_at_close"
            return None
        side, f = S.side, S.f
        X = self._view(S, side)
        atr = float(f["atr"][j])
        lots = sum(p.lots for p in pos)
        avg = side * sum(p.entry_price * p.lots for p in pos) / lots          # frame of the long: negated for a short
        hi, lo, cl, op = X["high"][j], X["low"][j], X["close"][j], X["open"][j]
        rng = float(X["rng"][j])
        S.peak = _fmax(S.peak, hi)
        risk0 = S.dist
        entry = side * S.entry_close
        curR = (hi - entry) / risk0
        emaFU, emaFL, emaF = X["emaFU"][j], X["emaFL"][j], X["emaF"][j]
        tick = f["mintick"]
        # stage 2: break-even spring
        if not S.be:
            if curR >= 0.70:
                S.pushed = True
            if S.pushed and (lo <= S.peak - atr * 0.35 or lo <= emaFU) and lo > S.ustop:
                S.pulled = True
            ph = X["high"][j - 1] if j > 0 else math.nan
            if S.pulled and cl > op and (cl > ph or cl >= lo + rng * 0.65) and cl > entry + atr * 0.15:
                pl = X["low"][j - 1] if j > 0 else math.nan
                floor_ = _fmin(pl, lo) - atr * 0.25
                new = _fmax(avg + tick * 2, _fmin(floor_, cl - atr * 0.35))
                if new < S.ustop:
                    S.meta["spring_lowered"] += 1
                S.ustop = new
                S.be = True
                S.stage = "2"
        # stage 3: break of structure
        if bool(X["bos"][j]) and curR >= 0.80:
            S.bos_ready = True
            fl = X["floor"][j]
            ref = float(fl) if fl == fl else float(X["swL"][j])
            S.anchor = ref if _nan(S.anchor) else _fmax(S.anchor, ref)
            trail = _fmax(S.anchor - atr * WICK, emaFL - atr * (WICK * 0.75))
            if trail > S.ustop:
                S.ustop = trail
                S.stage = "3"
        # stage 4: confirmed higher low
        cp = X["cp"][j]
        if S.be and cp == cp and cp > avg and cl > emaF:
            hl = _fmin(cp, emaFL) - atr * WICK
            if hl > S.ustop:
                S.ustop = hl
                S.stage = "4"
        # stage 5: climax
        if S.be and curR >= 2.5 and bool(X["dualOB"][j]) and (hi - emaF) > atr * 3.2:
            pl = X["low"][j - 1] if j > 0 else math.nan
            cx = _fmax(emaFL, _fmin(pl, lo) - atr * 0.30)
            if cx > S.ustop:
                S.ustop = cx
                S.stage = "5"
        # adds on a retest after a break of structure
        if self.adds and len(pos) < MAX_UNITS and S.be and S.bos_ready and (bool(f["touchF"][j]) or bool(X["inSR"][j])) and bool(X["rej"][j]) \
                and not bool(f["chop"][j]) and j - S.lastPyr >= PYR_GAP:
            rec = float(X["rec"][j])
            anc = S.anchor if S.anchor == S.anchor else rec
            pyr_anchor = _fmin(rec, anc) - atr * WICK
            safe = _fmax(S.ustop, pyr_anchor)
            pyr_risk = _fmax(cl - safe, atr * 0.45)
            if safe == safe and pyr_risk == pyr_risk:
                self._add(ctx, sym, S, j, side, pyr_risk)
                S.ustop = safe
                S.bos_ready = False
                S.lastPyr = j
                S.meta["adds"] += 1
        # exit on a confirmed opposite A / A+ signal
        if self.flip and not S.closing and int(X["opp"][j]) >= 3:
            S.closing = True
            S.meta["flipped"] = True
            for p in pos:
                ctx.close(p.ticket)
        S.meta["stage"] = S.stage
        real = side * S.ustop
        if S.sent is None or real != S.sent:
            for p in pos:
                ctx.modify(p.ticket, sl=real)
            S.sent = real

    def _add(self, ctx, sym, S, j, side, pyr_risk):
        self.cnt["orders_add"] += 1
        u = S.u

        def cb(od, px, o, sp, t, j2, S=S, side=side, pyr_risk=pyr_risk):
            if not bool(u.ok[j2]):
                self.decl[(0, "add_entry_hour_fails_D035")] += 1
                return None
            vpu = ctx.value_per_price_unit(sym, t)
            lots = ctx.floor_lots(sym, ADD_RISK * ctx.equity_at(t) / (pyr_risk * vpu))
            if lots <= 0:
                self.decl[(0, "add_below_minimum_lot")] += 1
                return None
            return lots, side * S.ustop, None
        (ctx.buy if side > 0 else ctx.sell)(sym, ctx.spec(sym).volume_min, group_id=S.gid, cb=cb)
