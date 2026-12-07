# -*- coding: utf-8 -*-
"""Real bars for the engine, only through the earlier tracks' loaders (nothing is read directly, nothing generated or altered).

``research.p3_videoset.data.prep(symbol, tf)`` (-> research/p3_search2/conv.prep_unit / p3_m15) loads the DISCOVERY bars through ``dataloader.load_bars(..., period="discovery")`` with the history-start rules,
the D-046 / D-056 / D-057 / D-061 rules, the effective spread per bar and the entry-hour spread test (D-035) and the published round-trip commission. That preparation chain has no period argument: zones 2
and 3 can only be reached when the lead extends it (and the dataloader lock) under the plan's own logging; this module does not touch the locks. ``prepare(symbol, tf, period)`` therefore accepts
"discovery" only and says so for any other period; ``run_level.py`` also takes a ``unit_loader`` hook so that the lead can pass the extended loader without a change here.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from research.common import dataloader as dl
from research.p3_atlas import common as C

from .engine import ChartData

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]


class PeriodNotAvailable(RuntimeError):
    pass


def chart_from_prepared(u, with_slip: bool = True) -> ChartData:
    """ChartData from a prepared unit of the earlier tracks (arrays t, o, h, l, c, sp, ok, comm, frame with tick_volume)."""
    f = u.frame
    v = f["tick_volume"].to_numpy(np.float64) if (f is not None and "tick_volume" in f.columns and len(f) == len(u.t)) else None
    slip = None
    if with_slip:
        st, _ = C.cost_tables()
        slip = st.stress_slip_price(u.symbol, u.t)
    from research.p3_videoset import data as DT
    track = dl.track_of(DT.universe_row(u.symbol)["file_name"])
    return ChartData(symbol=u.symbol, tf=u.tf, t=np.asarray(u.t, np.int64), o=np.asarray(u.o, np.float64), h=np.asarray(u.h, np.float64), l=np.asarray(u.l, np.float64),
                     c=np.asarray(u.c, np.float64), sp=np.asarray(u.sp, np.float64), ok=np.asarray(u.ok, bool), comm=float(u.comm), v=v, track=track, slip=slip,
                     key="%s|%s|discovery" % (u.symbol, u.tf))


def prepare(symbol: str, tf: str, period: str = "discovery") -> ChartData:
    """Bars of one instrument and bar size through the earlier tracks' preparation (discovery only, see the module doc)."""
    if period != "discovery":
        raise PeriodNotAvailable("the earlier tracks' preparation chain loads the discovery period only; period %r needs the lead's extended loader (pass it as unit_loader)" % (period,))
    from research.p3_videoset import data as DT
    return chart_from_prepared(DT.prep(symbol, tf))


def data_hash() -> str:
    return dl.data_hash(C.REPO, C.EXPORT)


def code_hashes(files=None) -> dict:
    """SHA-256 of this package's files and of the earlier tracks' files that the engine reuses (names relative to the project root)."""
    names = sorted("research/p3_exact/%s" % p.name for p in HERE.glob("*.py"))
    names += ["research/p3_videoset/%s" % f for f in ("kernel.py", "control.py", "data.py", "defs.py", "sim.py")]
    names += ["research/p3_videoset_d/pine_ta.py", "research/p3_videoset_d/roles.py", "research/p3_search/mining.py", "research/p3_search2/conv.py", "research/p3_setups/sim/stats.py",
              "research/common/dataloader.py", "research/common/runlog.py", "sim/metrics.py", "sim/score.py", "sim/proof.py", "sim/costs.py"]
    if files:
        names += list(files)
    return {n: hashlib.sha256((MT5 / n).read_bytes()).hexdigest() for n in names}
