# -*- coding: utf-8 -*-
"""Units, specs, currency conversion and per-instrument arrays for the position structures (programme v1.9 s3g).

DISCOVERY DATA ONLY: bars come through the stage-1/2/3 loader (``research.p3_search2.conv.prep_unit``: D-034 history start,
D-035 spread test, per-track discovery clip). Nothing is generated, filled or altered. An instrument that cannot be put on
the event simulator (no specification, no conversion series for its currencies, a conversion series that starts after the
instrument does) is LEFT OUT AND LISTED (``skipped``), never repaired.
"""
from __future__ import annotations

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
from sim import event_sim as es  # noqa: E402
from sim import specs as SP  # noqa: E402

EXPORT_SMALL = Path(C.REPO) / C.EXPORT / "small"
ACCOUNT = "USD"
_SPECS = {}
_CONV_BARS = {}

# currency -> (pair symbol, base, quote) of the USD pair whose bars give the conversion into USD
CONV_PAIRS = {"EUR": ("EURUSD", "EUR", "USD"), "GBP": ("GBPUSD", "GBP", "USD"), "AUD": ("AUDUSD", "AUD", "USD"),
              "NZD": ("NZDUSD", "NZD", "USD"), "JPY": ("USDJPY", "USD", "JPY"), "CHF": ("USDCHF", "USD", "CHF"),
              "CAD": ("USDCAD", "USD", "CAD"), "SGD": ("USDSGD", "USD", "SGD"), "NOK": ("USDNOK", "USD", "NOK"),
              "SEK": ("USDSEK", "USD", "SEK"), "MXN": ("USDMXN", "USD", "MXN"), "PLN": ("USDPLN", "USD", "PLN"),
              "ZAR": ("USDZAR", "USD", "ZAR"), "HKD": ("USDHKD", "USD", "HKD"), "CNH": ("USDCNH", "USD", "CNH"),
              "CZK": ("USDCZK", "USD", "CZK"), "HUF": ("USDHUF", "USD", "HUF"), "THB": ("USDTHB", "USD", "THB")}


def specs_all() -> dict:
    if "s" not in _SPECS:
        _SPECS["s"] = SP.load_specs(EXPORT_SMALL)
    return _SPECS["s"]


def conversion_series(ccy: str, tf: str):
    """ConversionSeries of ``ccy`` into USD from real bars of its USD pair (H1 bars for H1/H4 cells, D1 bars for D1 cells),
    discovery period. Raises on a missing pair or one the loader refuses (track none)."""
    key = (ccy, "D1" if tf == "D1" else "H1")
    if key in _CONV_BARS:
        v = _CONV_BARS[key]
        if isinstance(v, Exception):
            raise v
        return v
    try:
        if ccy not in CONV_PAIRS:
            raise KeyError("no USD pair is defined for currency %s" % ccy)
        sym, base, quote = CONV_PAIRS[ccy]
        g = V.C.universe_table()
        row = g[g["symbol"] == sym]
        if not len(row):
            raise KeyError("pair %s is not in the universe" % sym)
        b = dl.load_bars(C.REPO, C.EXPORT, key[1], row.iloc[0]["file_name"], period="discovery")
        ser = es.ConversionSeries.from_bars(es.BarSeries(b["time"].to_numpy(), b["open"].to_numpy(), b["high"].to_numpy(),
                                                         b["low"].to_numpy(), b["close"].to_numpy()), ccy, base, quote, ACCOUNT)
        _CONV_BARS[key] = ser
        return ser
    except Exception as e:      # noqa: BLE001 - remembered, the instruments that need it are skipped and listed
        _CONV_BARS[key] = e
        raise


def stage1_cells(tfs) -> list:
    """[{tf, track, group, rows, dropped}] of the stage-1 cells on the given timeframes (28 cells in all), fixed order."""
    out = []
    keep = V.stage1_cell_set()
    for tf in tfs:
        out += V.cell_rows(tf, keep)
    return out


@dataclass
class CellUnits:
    tf: str
    track: str
    group: str
    units: list = field(default_factory=list)          # V.Unit that run on the event simulator
    skipped: list = field(default_factory=list)        # dicts: tf, track, group, symbol, error
    boundary: int = 0
    boundary_rule: str = ""
    conversions: dict = field(default_factory=dict)
    specs: dict = field(default_factory=dict)

    @property
    def name(self):
        return "%s:%s" % (self.track, self.group)


def prepare_cell(cell: dict, limit: int = 0) -> CellUnits:
    """Load the units of a stage-1 cell (D-034 / D-035), attach specifications and conversion series, drop what cannot run."""
    tf = cell["tf"]
    units, errors, bnd, how, _ = V.prep_cell(cell, limit=limit)
    out = CellUnits(tf, cell["track"], cell["group"])
    out.skipped = list(errors)
    if bnd is None:
        return out
    s1 = pd.read_csv(V.S1_CELLS_CSV, comment="#")
    r1 = s1[(s1["tf"] == tf) & (s1["track"] == cell["track"]) & (s1["group"] == cell["group"])]
    if len(r1) != 1:
        raise KeyError("cell %s %s %s is not a stage-1 cell" % (tf, cell["track"], cell["group"]))
    out.boundary, out.boundary_rule = int(r1.iloc[0]["boundary_epoch"]), "stage-1: " + str(r1.iloc[0]["boundary_rule"])
    if limit == 0 and int(bnd) != out.boundary:
        raise RuntimeError("boundary recomputed %s differs from stage-1 %s" % (bnd, out.boundary))
    sp = specs_all()
    keep = []
    for u in units:
        err = None
        spec = sp.get(u.symbol)
        if spec is None:
            err = "no symbol specification in symbols_static.tsv"
        else:
            try:
                need = {spec.currency_profit} - {ACCOUNT}
                mc = spec.currency_margin
                if mc != ACCOUNT and not (spec.calc_mode in (0, 5) and mc == spec.currency_base
                                          and (spec.currency_profit == ACCOUNT or mc in es.METAL_BASES)):
                    need.add(mc)                      # (margin in the base currency of a USD-profit symbol, or of a metal, is charged at the price)
                for ccy in sorted(need):
                    ser = out.conversions.get(ccy) or conversion_series(ccy, tf)
                    out.conversions[ccy] = ser
                    if int(ser.time[0]) > int(u.t[0]):
                        raise ValueError("conversion series for %s starts %s, after the first bar of %s (%s)"
                                         % (ccy, dl.epoch_text(ser.time[0], True), u.symbol, dl.epoch_text(u.t[0], True)))
            except Exception as e:      # noqa: BLE001 - recorded, instrument skipped (rule 7)
                err = "conversion: %s: %s" % (type(e).__name__, str(e)[:200])
        if err:
            out.skipped.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": u.symbol,
                                "error": "not run on the event simulator: " + err})
            continue
        if err is None:
            # D-046 (broken-bar rule) is the default of harness.load_unit; assert that this path really applied it
            assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s %s" % (u.symbol, tf)
        out.specs[u.symbol] = spec
        keep.append(u)
    out.units = keep
    if len(keep) < (C.MIN_GROUP if not limit else 1):
        out.skipped.append({"tf": tf, "track": cell["track"], "group": cell["group"], "symbol": "(cell)",
                            "error": "fewer than %d instruments left after the event-simulator checks; cell not run" % C.MIN_GROUP})
        out.units = []
    return out


def instruments(cu: CellUnits) -> dict:
    """{symbol: es.Instrument} for the event simulator (explicit spread per bar = the stage-3 D-035 effective spread)."""
    out = {}
    for u in cu.units:
        bars = es.BarSeries(u.t, u.o, u.h, u.l, u.c, spread=u.sp)
        out[u.symbol] = es.Instrument(cu.specs[u.symbol], bars)
    return out
