# -*- coding: utf-8 -*-
"""Units of the CZ-3.4 test: chart bars through the stage-1 / M15 preparation (D-034, D-035, D-046, D-056, D-057, D-061 as the loader applies them),
higher-timeframe bars through the same loader (H4 = real H1 bars resampled by the loader; D1 = the instrument's own D1 file; W1 = real D1 bars
grouped by Monday-based weeks), the engine specification and the conversion series. D-051 is NOT applied (replaced by D-057 / D-061)."""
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

from research.p3_atlas import common as C  # noqa: E402
from research.p3_cz34 import features as FT  # noqa: E402
from research.p3_cz34 import profiles as PF  # noqa: E402
from research.p3_m15 import common as M  # noqa: E402
from research.p3_portfolio import universe as U  # noqa: E402
from research.p3_search import harness as H  # noqa: E402
from research.p3_search2 import conv as V  # noqa: E402
from research.p3_structures import data as D  # noqa: E402


@dataclass
class CZUnit:
    unit: object                    # conv.Unit (t, o, h, l, c, A = ATR(20), sp, ok, comm, frame)
    spec: object
    group: str
    profile: str
    profile_how: str
    f: dict = field(default_factory=dict)       # features (features.compute)
    htf_gap_share: float = 0.0
    mintick: float = 0.0


def htf_bars(file_name: str, tf: str):
    """(name, t, o, h, l, c) of the higher timeframe of ``tf`` from real bars through the loader."""
    name = FT.HTF_OF[tf]
    if name == "H4":
        b = H.load_unit(file_name, "H4")
        return name, *(b[k].to_numpy(np.int64 if k == "time" else np.float64) for k in ("time", "open", "high", "low", "close"))
    b = H.load_unit(file_name, "D1")
    arrs = tuple(b[k].to_numpy(np.int64 if k == "time" else np.float64) for k in ("time", "open", "high", "low", "close"))
    if name == "D1":
        return (name, *arrs)
    return (name, *FT.weekly_from_daily(*arrs))


def mintick_of(spec) -> float:
    return float(spec.tick_size if spec.tick_size and spec.tick_size > 0 else spec.point)


def prep(row: dict, tf: str, st, specs, conversions) -> CZUnit:
    """One instrument: raises on anything that stops it from running (caller lists it)."""
    u = M.prep_unit_m15(row, st) if tf == "M15" else V.prep_unit(row, tf, st)
    assert u.frame.attrs.get("broken_bar_rule") == "D-046", "D-046 not applied to %s" % row["symbol"]
    spec = specs.get(u.symbol)
    if spec is None:
        raise KeyError("no symbol specification in symbols_static.tsv")
    U._engine_ready(u, spec, tf, conversions)
    pname, how = PF.profile_of(u.symbol, row["group"])
    name, ht, ho, hh, hl, hc = htf_bars(row["file_name"], tf)
    hs = FT.htf_series(u.t, name, ht, ho, hh, hl, hc)
    v = u.frame["tick_volume"].to_numpy(np.float64) if "tick_volume" in u.frame.columns else np.zeros(len(u.t))
    mt = mintick_of(spec)
    f = FT.compute(u.t, u.o, u.h, u.l, u.c, v, hs, PF.multipliers(pname), mt)
    return CZUnit(u, spec, row["group"], pname, how, f, float(1.0 - hs["has_own_bar"].mean()), mt)
