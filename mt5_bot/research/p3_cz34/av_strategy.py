# -*- coding: utf-8 -*-
"""Study 3av (addendum 13): three kinds of entry x five kinds of exit on the CZ-3.4 port. Readings: ``readings_3av.txt`` (r1..r19).

``AV`` subclasses the port's ``CZ34`` and changes only what the addendum changes:
  entry E1 = the port's own signals; E2 / E3 = {bar: (side, first stop)} given by the caller (``entries``), grade-B risk (r6);
  exit  T1 = the port's management unchanged (mode NOADD), T2 = T1 with the stop moves of stage 2 switched off (r10), T3 = the 3u ENTRY definition (r11),
        T4 = trailing stop on the highest close less 3 ATR14 (r12), T5 = time exit after 20 completed bars (r13).
"T1c" is a test-only copy of the management with stage 2 on (it must reproduce T1 trade by trade)."""
from __future__ import annotations

import math
import zlib

import numpy as np

from research.p3_cz34 import strategy as ST

EXITS = ("T1", "T2", "T3", "T4", "T5")
ENTRIES = ("E1", "E2", "E3")
BASE_MODE = {"T1": "NOADD", "T1c": "NOADD", "T2": "NOADD", "T3": "ENTRY", "T4": "NOADD", "T5": "NOADD"}
RANDOM_RISK_GRADE = 2          # 0.30 % of equity, his grade B (r6)
FALLBACK_ATR = 1.5             # LEAD (addendum): first stop when his code gives none
TRAIL_ATR = 3.0                # LEAD: T4
TIME_BARS = 20                 # LEAD: T5
BREAKOUT_BARS = 20             # E3
N_DRAWS = 20
SEED = 20261204
TF_CODE = {"H1": 1, "H4": 2}
PART_CODE = {"A": 0, "B": 1}


# ------------------------------------------------------------------------------------------ entries
def first_stop(f, j, side):
    """(stop, used_fallback) for a signal at bar j on side +1 / -1 (r4): his stop at that bar, else close -/+ 1.5 x ATR14. (nan, True) without ATR14."""
    c = float(f["c"][j])
    sl = f["slB"][j] if side > 0 else f["slS"][j]
    if sl == sl and ((sl < c) if side > 0 else (sl > c)):
        return float(sl), False
    a = float(f["atr"][j])
    if not a == a:
        return math.nan, True
    return c - side * FALLBACK_ATR * a, True


def breakout_entries(f):
    """E3 (r8): {bar: (side, first stop)} for every completed bar that closes above the highest high of the 20 bars before it (long) / below the lowest low."""
    h, l, c = f["h"], f["l"], f["c"]
    n = len(c)
    out = {}
    if n <= BREAKOUT_BARS:
        return out
    from numpy.lib.stride_tricks import sliding_window_view
    hh = sliding_window_view(h[:-1], BREAKOUT_BARS).max(axis=1)          # hh[k] = max(h[k .. k+19]) -> for bar j = k + 20
    ll = sliding_window_view(l[:-1], BREAKOUT_BARS).min(axis=1)
    for j in range(BREAKOUT_BARS, n):
        side = 1 if c[j] > hh[j - BREAKOUT_BARS] else (-1 if c[j] < ll[j - BREAKOUT_BARS] else 0)
        if side == 0:
            continue
        sl, _ = first_stop(f, j, side)
        if sl == sl:
            out[j] = (side, sl)
    return out


def eligible_bars(cz):
    """Bars that a random entry may use (r7): a next bar exists, ATR14 is finite, the D-035 hour test passes at the fill bar."""
    u, f = cz.unit, cz.f
    n = len(u.t)
    idx = np.arange(n - 1)
    ok = np.isfinite(f["atr"][:n - 1]) & np.asarray(u.ok[1:n], bool)
    return idx[ok]


def random_entries(cz, tf, boundary, n_part, long_part, draw):
    """E2 (r7): {bar: (side, first stop)} of one draw. ``n_part`` / ``long_part``: {"A": N, "B": N} of E1 x T1 entries (all and long). Fill time = t[j + 1]."""
    u, f = cz.unit, cz.f
    el = eligible_bars(cz)
    tfill = u.t[el + 1]
    out = {}
    for part in ("A", "B"):
        N, L = int(n_part.get(part, 0)), int(long_part.get(part, 0))
        pool = el[(tfill < boundary) if part == "A" else (tfill >= boundary)]
        N = min(N, len(pool))
        if N <= 0:
            continue
        L = min(L, N)
        rng = np.random.default_rng(np.random.SeedSequence([SEED, zlib.crc32(cz.unit.symbol.encode()), TF_CODE[tf], PART_CODE[part], draw]))
        bars = np.sort(rng.choice(pool, size=N, replace=False))
        sides = np.array([1] * L + [-1] * (N - L))
        rng.shuffle(sides)
        for j, sd in zip(bars, sides):
            sl, _ = first_stop(f, int(j), int(sd))
            if sl == sl:
                out[int(j)] = (int(sd), sl)
    return out


# ------------------------------------------------------------------------------------------ strategy
class AV(ST.CZ34):
    def __init__(self, czunits: dict, exit_: str, entries: dict | None = None):
        """entries None = E1 (his signals). Otherwise {symbol: {bar: (side, first stop)}} (E2 / E3)."""
        assert exit_ in BASE_MODE, exit_
        super().__init__(czunits, BASE_MODE[exit_])
        self.exit = exit_
        self.flip = exit_ in ("T1", "T1c", "T2")          # r9
        self.adds = False
        self.ext = entries
        if entries is not None:
            for sym, S in self.S.items():
                S.sig = set(entries.get(sym, {}))

    # ---- entry
    def _signal(self, S, j):
        if self.ext is None:
            return super()._signal(S, j)
        e = self.ext[S.u.symbol].get(j)
        if e is None:
            return None
        return e[0], RANDOM_RISK_GRADE, e[1]

    def _enter(self, ctx, sym, S, j, side, grade, sl0):
        super()._enter(ctx, sym, S, j, side, grade, sl0)
        S.hc = -math.inf                                  # T4: highest close in the frame of the long
        S.meta["entry"] = "E1" if self.ext is None else "E23"
        S.meta["exit"] = self.exit

    # ---- management
    def _manage(self, ctx, sym, S, j, pos):
        x = self.exit
        if x in ("T1", "T3"):
            return super()._manage(ctx, sym, S, j, pos)            # the port, unchanged
        if x in ("T1c", "T2"):
            return self._manage_copy(ctx, sym, S, j, pos, stage2=(x == "T1c"))
        if x == "T5":
            if S.fill_bar is not None and j - S.fill_bar + 1 >= TIME_BARS:
                for p in pos:
                    ctx.close(p.ticket, at_close=True)
                return "closed_at_close"
            return None
        return self._manage_t4(ctx, sym, S, j, pos)

    def _send(self, ctx, S, pos):
        real = S.side * S.ustop
        if S.sent is None or real != S.sent:
            for p in pos:
                ctx.modify(p.ticket, sl=real)
            S.sent = real

    def _manage_t4(self, ctx, sym, S, j, pos):
        X = self._view(S, S.side)
        atr = float(S.f["atr"][j])
        S.hc = max(S.hc, float(X["close"][j]))
        cand = S.hc - TRAIL_ATR * atr
        if cand == cand and cand > S.ustop:
            S.ustop = cand
        S.meta["stage"] = S.stage
        self._send(ctx, S, pos)
        return None

    def _manage_copy(self, ctx, sym, S, j, pos, stage2: bool):
        """Copy of ``CZ34._manage`` (mode NOADD) with the two stop assignments of stage 2 switched off when ``stage2`` is False (r10). Everything else line by line as the port."""
        side, f = S.side, S.f
        X = self._view(S, side)
        atr = float(f["atr"][j])
        lots = sum(p.lots for p in pos)
        avg = side * sum(p.entry_price * p.lots for p in pos) / lots
        hi, lo, cl, op = X["high"][j], X["low"][j], X["close"][j], X["open"][j]
        rng = float(X["rng"][j])
        S.peak = ST._fmax(S.peak, hi)
        risk0 = S.dist
        entry = side * S.entry_close
        curR = (hi - entry) / risk0
        emaFU, emaFL, emaF = X["emaFU"][j], X["emaFL"][j], X["emaF"][j]
        tick = f["mintick"]
        if not S.be:
            if curR >= 0.70:
                S.pushed = True
            if S.pushed and (lo <= S.peak - atr * 0.35 or lo <= emaFU) and lo > S.ustop:
                S.pulled = True
            ph = X["high"][j - 1] if j > 0 else math.nan
            if S.pulled and cl > op and (cl > ph or cl >= lo + rng * 0.65) and cl > entry + atr * 0.15:
                pl = X["low"][j - 1] if j > 0 else math.nan
                floor_ = ST._fmin(pl, lo) - atr * 0.25
                new = ST._fmax(avg + tick * 2, ST._fmin(floor_, cl - atr * 0.35))
                if stage2:
                    if new < S.ustop:
                        S.meta["spring_lowered"] += 1
                    S.ustop = new
                    S.be = True
                    S.stage = "2"
                else:
                    S.be = True                                   # flag kept (stages 4 and 5 test it), the stop move and the label are off
        if bool(X["bos"][j]) and curR >= 0.80:
            S.bos_ready = True
            fl = X["floor"][j]
            ref = float(fl) if fl == fl else float(X["swL"][j])
            S.anchor = ref if ST._nan(S.anchor) else ST._fmax(S.anchor, ref)
            trail = ST._fmax(S.anchor - atr * ST.WICK, emaFL - atr * (ST.WICK * 0.75))
            if trail > S.ustop:
                S.ustop = trail
                S.stage = "3"
        cp = X["cp"][j]
        if S.be and cp == cp and cp > avg and cl > emaF:
            hl = ST._fmin(cp, emaFL) - atr * ST.WICK
            if hl > S.ustop:
                S.ustop = hl
                S.stage = "4"
        if S.be and curR >= 2.5 and bool(X["dualOB"][j]) and (hi - emaF) > atr * 3.2:
            pl = X["low"][j - 1] if j > 0 else math.nan
            cx = ST._fmax(emaFL, ST._fmin(pl, lo) - atr * 0.30)
            if cx > S.ustop:
                S.ustop = cx
                S.stage = "5"
        if self.flip and not S.closing and int(X["opp"][j]) >= 3:
            S.closing = True
            S.meta["flipped"] = True
            for p in pos:
                ctx.close(p.ticket)
        S.meta["stage"] = S.stage
        self._send(ctx, S, pos)
        return None
