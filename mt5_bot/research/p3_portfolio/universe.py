# -*- coding: utf-8 -*-
"""Universes of the portfolio-level effects (programme v1.20 s3o). DISCOVERY DATA ONLY through ``harness.load_unit`` (D-046 asserted).

Rules written before any run: one instrument per underlying (metals: USD-quoted only; USDX not in index; "-24" copies of a share left out by
``conv.cell_rows``); Soybeans left out of L1 and L5 (roll gaps, v1.20); D-051 reverting-jump rule applied HERE (not in harness.py): on D1, for forex, index and
commodity instruments, a close-to-close move of at least 10% that is reversed by at least half on the next bar is a price-level error; the instrument's history
starts after its LAST such bar (the bar that jumps). Nothing is repaired or interpolated. An instrument that cannot run on the event simulator (no specification,
no conversion series) is left out and listed."""
from __future__ import annotations

import contextlib
import dataclasses
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from research.p3_atlas import common as C  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_structures import data as D  # noqa: E402
from sim import event_sim as es  # noqa: E402

JUMP = 0.10
D051_GROUPS = {"fx_major_minor", "fx_cross", "fx_exotic", "index", "commodity"}
METAL_NOT_USD = {"XAUAUD", "XAUEUR", "XAGEUR"}
NOT_INDEX = {"USDX"}
ROLL_LEFT_OUT = {"Soybeans": "contract-roll gaps a CFD holder does not earn (first trading day of July 2013 and 2014; v1.20)"}
SYSTEMATIC_EXCLUDE = {**{s: "second quote currency of a metal: one instrument per underlying, USD-quoted only (v1.20)" for s in METAL_NOT_USD},
                      "USDX": "dollar index is not an equity index (v1.20)"}
L1_UNIVERSES = {"fx_major_minor": ["fx_major_minor"], "fx_cross": ["fx_cross"], "index": ["index"], "commodity": ["commodity"],
                "all_long": ["commodity", "etf_us", "fx_cross", "fx_exotic", "fx_major_minor", "index", "share_us"]}


def reverting_jump_bars(c) -> np.ndarray:
    """D-051: indices t of bars whose close-to-close move is >= 10% of the previous close and is reversed by at least half of the move on the next bar."""
    c = np.asarray(c, np.float64)
    if len(c) < 3:
        return np.zeros(0, np.int64)
    mv = c[1:-1] - c[:-2]                      # move into bar t (t = 1..n-2)
    back = c[1:-1] - c[2:]                     # move back on bar t+1, same sign as the move if reversed
    big = np.abs(mv) >= JUMP * c[:-2]
    rev = back * np.sign(mv) >= 0.5 * np.abs(mv)
    return np.nonzero(big & rev)[0] + 1


def apply_d051(b: pd.DataFrame, name="unit") -> pd.DataFrame:
    """History starts after the last reverting-jump bar. Row slice only; attrs keep D-046 and get ``d051_cut`` (time of that bar or None)."""
    k = reverting_jump_bars(b["close"].to_numpy())
    attrs = dict(b.attrs)
    if not len(k):
        b.attrs.update(d051_cut=None)
        return b
    last = int(k[-1])
    cut = int(b["time"].iloc[last])
    out = b.iloc[last + 1:].reset_index(drop=True)
    if len(out) < 3:
        raise H.NoHistory("D-051: no bar after the last reverting jump of %s" % name)
    out.attrs.update(attrs)
    out.attrs.update(d051_cut=cut)
    return out


@contextlib.contextmanager
def d051_loader():
    """Inside the block ``harness.load_unit`` additionally applies D-051 to D1 units of forex / index / commodity groups. harness.py is not edited."""
    orig = H.load_unit
    g = C.universe_table()
    grp = dict(zip(g["file_name"], g["group"]))

    def patched(file_name, tf, *a, **k):
        b = orig(file_name, tf, *a, **k)
        if tf == "D1" and grp.get(file_name) in D051_GROUPS:
            b = apply_d051(b, file_name)
        assert b.attrs.get("broken_bar_rule") == "D-046"
        return b
    H.load_unit = patched
    try:
        yield
    finally:
        H.load_unit = orig


@dataclass
class Universe:
    name: str
    track: str
    tf: str
    rows: list = field(default_factory=list)       # candidate rows (symbol, file_name, group)
    units: list = field(default_factory=list)
    specs: dict = field(default_factory=dict)
    conversions: dict = field(default_factory=dict)
    skipped: list = field(default_factory=list)    # dicts: symbol, group, reason
    boundary: int = 0
    boundary_rule: str = ""
    d051: list = field(default_factory=list)       # dicts: symbol, last_jump_date, original_start, new_start


def candidate_rows(groups, track="long", extra_exclude=None):
    """(rows, left_out): stage-1 D1 cell rows of the groups with the systematic exclusions; left_out = dicts (symbol, group, reason)."""
    rows, left = [], []
    for c in V.cell_rows("D1"):
        if c["track"] != track or c["group"] not in groups:
            continue
        left += [{"symbol": d["symbol"], "group": c["group"], "reason": d["error"]} for d in c.get("dropped", [])]
        for r in c["rows"]:
            s = r["symbol"]
            if s in SYSTEMATIC_EXCLUDE:
                left.append({"symbol": s, "group": c["group"], "reason": SYSTEMATIC_EXCLUDE[s]})
            elif extra_exclude and s in extra_exclude:
                left.append({"symbol": s, "group": c["group"], "reason": extra_exclude[s]})
            else:
                rows.append({"symbol": s, "file_name": r["file_name"], "group": c["group"]})
    return rows, left


def _engine_ready(u, spec, tf, conversions):
    need = {spec.currency_profit} - {D.ACCOUNT}
    mc = spec.currency_margin
    if mc != D.ACCOUNT and not (spec.calc_mode in (0, 5) and mc == spec.currency_base and (spec.currency_profit == D.ACCOUNT or mc in es.METAL_BASES)):
        need.add(mc)
    for ccy in sorted(need):
        ser = conversions.get(ccy) or D.conversion_series(ccy, tf)
        conversions[ccy] = ser
        if int(ser.time[0]) > int(u.t[0]):
            raise ValueError("conversion series for %s starts after the first bar of %s" % (ccy, u.symbol))


def build(name, rows, left, track="long", tf="D1", limit=0, prep=None) -> Universe:
    """Load every candidate through the loader (D-046 asserted; D-051 for D1), attach specifications and conversion series."""
    U = Universe(name, track, tf, rows=list(rows), skipped=list(left))
    st, _ = C.cost_tables()
    sp = D.specs_all()
    ctx = d051_loader() if tf == "D1" else contextlib.nullcontext()
    with ctx:
        for r in (rows[:limit] if limit else rows):
            try:
                u = prep(r, st) if prep else V.prep_unit(r, tf, st)
                assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s" % r["symbol"]
                spec = sp.get(u.symbol)
                if spec is None:
                    raise KeyError("no symbol specification in symbols_static.tsv")
                _engine_ready(u, spec, tf, U.conversions)
            except Exception as e:      # noqa: BLE001 - left out and listed (rule 7)
                U.skipped.append({"symbol": r["symbol"], "group": r["group"], "reason": "%s: %s" % (type(e).__name__, str(e)[:160])})
                continue
            U.units.append(u)
            U.specs[u.symbol] = spec
            cut = u.frame.attrs.get("d051_cut")
            if cut:
                U.d051.append({"universe": name, "symbol": u.symbol, "group": r["group"], "last_jump_date": str(pd.Timestamp(cut, unit="s").date()),
                               "new_start": str(pd.Timestamp(int(u.t[0]), unit="s").date())})
    if U.units:
        U.boundary, _, U.boundary_rule = H.cell_boundary(track, [u.t for u in U.units])
    return U


def instruments(U: Universe, zero_cost: bool = False) -> dict:
    """{symbol: es.Instrument}. zero_cost: spread 0, commission 0, swap 0 (the account at zero cost, not counted)."""
    from sim import specs as SP
    out = {}
    for u in U.units:
        spec = U.specs[u.symbol]
        sp = u.sp
        if U.tf == "D1" and spec.sessions_known:
            # DECISION: a D1 bar opens at 00:00 server time, before the first trade-session second (00:01 for forex, 01:00 for indices), so the engine's session
            # check would leave every market order waiting for ever. D1 fills are at the bar's open price by the stage-3 convention: the specification's sessions are
            # not applied to D1 runs (sessions_known False = always open). No bar or price is changed.
            spec = dataclasses.replace(spec, sessions_known=False)
        if zero_cost:
            sp = np.zeros_like(u.sp)
            spec = dataclasses.replace(spec, commission=SP.Commission(kind="none", established=True), swap_long=0.0, swap_short=0.0)
        out[u.symbol] = es.Instrument(spec, es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=sp))
    return out
