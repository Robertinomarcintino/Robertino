# -*- coding: utf-8 -*-
"""Cells, units and A / B boundaries of section 3az. Bars come only through the common loader (research.p3_search.harness.load_unit, discovery period, loader rules v5) via the programme's own
unit preparation (research.p3_search2.conv.prep_unit for H1 / H4 / D1, research.p3_m15.common.prep_unit_m15 for M15). Nothing is generated, filled or altered."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from research.common import dataloader as dl
from research.p3_atlas import common as C
from research.p3_search import harness as H
from research.p3_search2 import conv as V

from . import defs as D

MIN_CELL = C.MIN_GROUP


def sha256_file(p) -> str:
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def assert_frozen() -> dict:
    """The specification, the loader rules, the data hash, the cost model and the cell list must be the frozen ones."""
    a = sha256_file(D.ADDENDUM)
    assert a == D.ADDENDUM_SHA, "addendum 17 hash %s differs from the frozen one" % a
    assert H.loader_rules_version() == D.LOADER_RULES, "loader rules are %r" % H.loader_rules_version()
    dh = dl.data_hash(C.REPO, C.EXPORT)
    assert dh == D.DATA_HASH, "data hash %s" % dh
    assert dl.COST_MODEL == D.COST_MODEL, "cost model %s" % dl.COST_MODEL
    cl = sha256_file(D.CELL_LIST)
    return {"addendum17_sha256": a, "data_hash_full": dh, "cell_list_file_sha256": cl}


def parse_cell_list() -> list:
    """Cells of research/p3_macross/cell_list.txt: dicts tf, track, group, origin, n, symbols."""
    out = []
    for ln in D.CELL_LIST.read_text().splitlines():
        if not ln or ln.startswith("#"):
            continue
        tf, track, group, origin, n, syms = ln.split("|")
        out.append({"tf": tf, "track": track, "group": group, "origin": origin, "n": int(n), "symbols": syms.split(",")})
    return out


def logged_boundaries() -> dict:
    """{(tf, track, group): boundary_epoch} of the cells as the programme's run P3-0174 logged them (a cross-check, not an input)."""
    d = pd.read_csv(D.CELLS_LOGGED, comment="#")
    return {(r.tf, r.track, r.group): int(r.boundary_epoch) for r in d.itertuples()}


_UNIV = {}


def universe_row(symbol: str) -> dict:
    if "u" not in _UNIV:
        g = C.universe_table()
        _UNIV["u"] = {r["symbol"]: r for r in g.drop_duplicates("symbol").to_dict("records")}
    if symbol not in _UNIV["u"]:
        raise KeyError("%s is not in reports/universe_groups.csv" % symbol)
    return _UNIV["u"][symbol]


def prep(symbol: str, tf: str, period: str = "discovery", lock: dict = None):
    """Unit (arrays t, o, h, l, c, A, sp, ok, comm) of one instrument by the programme's own preparation. Raises on a unit the loader rules refuse (NoHistory etc.).
    ``period`` / ``lock``: only research/p3_exact passes them (period "exact": every bar before the sealed period, marker in ``lock``); the defaults are the earlier call, byte for byte."""
    row = universe_row(symbol)
    st, _ = C.cost_tables()
    kw = {} if period == "discovery" else {"period": period, "lock": lock}
    if tf == "M15":
        from research.p3_m15 import common as M15
        u = M15.prep_unit_m15(row, st, **kw)
    else:
        u = V.prep_unit(row, tf, st, **kw)
    assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s %s" % (symbol, tf)
    pr = u.frame.attrs.get("price_rule") or {}
    assert pr.get("rules_version") == D.LOADER_RULES, "%s %s: price rules %r" % (symbol, tf, pr.get("rules_version"))
    hi = dl.period_bounds(dl.track_of(row["file_name"]), "discovery", name=symbol)[1]
    if period == "discovery":
        assert int(u.t.max()) < hi <= dl.RECENT_DISCOVERY_END < dl.SEALED_FROM, "%s %s: bars beyond the discovery period of the unit's track" % (symbol, tf)
    else:
        assert int(u.t.max()) < dl.SEALED_FROM, "%s %s: bars at or after the sealed period" % (symbol, tf)
    return u


_CELLS = {}


def cell_state(tf: str, track: str, group: str, symbols: list) -> dict:
    """Prepare every instrument of a cell (D-034 rules). Returns {units: {symbol: Unit}, errors, n_ok, dropped, boundary, how, share}. A cell with fewer than 5 instruments left is dropped
    (D-034) exactly as in every earlier run of the programme."""
    key = (tf, track, group)
    if key in _CELLS:
        return _CELLS[key]
    units, errors = {}, []
    for s in symbols:
        try:
            units[s] = prep(s, tf)
        except H.NoHistory as e:
            errors.append({"tf": tf, "track": track, "group": group, "symbol": s, "error": "NoHistory (D-034): %s" % e})
        except Exception as e:                       # noqa: BLE001 - recorded, instrument skipped (rule 7)
            errors.append({"tf": tf, "track": track, "group": group, "symbol": s, "error": "%s: %s" % (type(e).__name__, e)})
    st = {"units": units, "errors": errors, "n_ok": len(units), "dropped": len(units) < MIN_CELL, "boundary": None, "how": None, "share": None, "boundary_matches_P3_0174": None}
    if units:
        bnd, share, how = H.cell_boundary("recent" if track == "mixed" else track, [u.t for u in units.values()])
        st.update(boundary=int(bnd), how=how, share=share)
        lg = logged_boundaries().get(key)
        st["boundary_matches_P3_0174"] = (lg == int(bnd)) if lg is not None else None
    if st["dropped"]:
        errors.append({"tf": tf, "track": track, "group": group, "symbol": "(cell)", "error": "cell dropped (D-034): %d instruments left, minimum %d" % (len(units), MIN_CELL)})
    _CELLS[key] = st
    return st


def own_bars_boundary(track: str, t: np.ndarray) -> tuple:
    """The programme's boundary rule applied to the instrument's own bars (used where no surviving cell of that bar size holds the instrument). (epoch, how, share)."""
    bnd, share, how = H.cell_boundary(track, [t])
    return int(bnd), how, share


def instrument_boundary(symbol: str, tf: str, unit, cells: list) -> tuple:
    """(boundary epoch, source text) for an instrument of block A: the boundary of the surviving cell of this bar size that holds it (cell list order); else the programme's rule on its own bars."""
    for c in cells:
        if c["tf"] == tf and symbol in c["symbols"]:
            st = cell_state(tf, c["track"], c["group"], c["symbols"])
            if not st["dropped"] and symbol in st["units"]:
                return st["boundary"], "cell %s %s:%s (%s)" % (tf, c["track"], c["group"], st["how"])
    track = dl.track_of(universe_row(symbol)["file_name"])
    bnd, how, share = own_bars_boundary(track, unit.t)
    return bnd, "no surviving %s cell holds %s: the programme's rule (%s, track %s) on its own bars" % (tf, symbol, how, track)


def cells_holding(symbol: str, tf: str, cells: list) -> list:
    return ["%s:%s%s" % (c["track"], c["group"], "" if not cell_state(tf, c["track"], c["group"], c["symbols"])["dropped"] else " (dropped, D-034)") for c in cells if c["tf"] == tf and symbol in c["symbols"]]
