# -*- coding: utf-8 -*-
"""Real bars for the engine, only through the earlier tracks' loaders (nothing is read directly, nothing generated or altered).

``research.p3_videoset.data.prep(symbol, tf)`` (-> research/p3_search2/conv.prep_unit / p3_m15) loads the DISCOVERY bars through ``dataloader.load_bars(..., period="discovery")`` with the history-start rules,
the D-046 / D-056 / D-057 / D-061 rules, the effective spread per bar and the entry-hour spread test (D-035) and the published round-trip commission.

Period ``exact`` (PLAN 11.2, decision D-138): ``prepare(symbol, tf, "exact", addendum_id)`` runs the SAME chain on every bar before the sealed period (``dataloader`` period ``exact``, released only by
gate.py's ``exact_open_<addendum_id>.json`` marker while no ``exact_spent_<addendum_id>.json`` exists). The optional ``period`` / ``lock`` arguments that the chain's functions got for this are inert for
"discovery" (research/p3_search/harness._period_kw). The spread, entry-hour, commission, history-start and data rules are those functions, unchanged: they see a longer series, and a rule that looks at
the whole series (history start after the last broken bar, after the last flagged D1 bar) therefore also sees the bars after the discovery period. Any other period raises PeriodNotAvailable.
``marker_dir`` is for tests only (a temporary marker folder); the runner's real path never passes it.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from research.common import dataloader as dl
from research.p3_atlas import common as C

from .engine import ChartData, VolumeMissing

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]


class PeriodNotAvailable(RuntimeError):
    pass


def close_costs(symbol: str, tf: str, t, with_slip: bool = True) -> tuple:
    """C10b: the spread, the entry-hour test and the stress slippage at the TIME OF THE CLOSE of every bar (open time + bar length), by the SAME functions the preparation uses for a bar that opens at
    that time (research/p3_search2/conv.effective_spread_d035 on the hour-of-week table of the instrument; for M15 with the H1 rule, as research/p3_m15/common.d035_spread_m15 does, and sim/costs stress_slip_price). Where the next bar opens exactly at that time its prepared values
    are these (the functions depend on the time only); where it does not (weekend, session break) the functions are still evaluated at the close time."""
    from research.p3_search import harness as H
    from research.p3_search2 import conv as V
    from .units import TF_SECONDS
    st, _ = C.cost_tables()
    tc = np.asarray(t, np.int64) + TF_SECONDS[tf]
    hourly, ov = H.hourly_table(st, symbol)
    pts, ok = V.effective_spread_d035(hourly, ov, tc, "H1" if tf == "M15" else tf)       # M15: the H1 rule, as research/p3_m15/common.d035_spread_m15 (I-058)
    sp = pts * st.points[symbol]
    slip = st.stress_slip_price(symbol, tc) if with_slip else None
    return np.asarray(sp, np.float64), np.asarray(ok, bool), slip


def chart_from_prepared(u, with_slip: bool = True, key: str = None) -> ChartData:
    """ChartData from a prepared unit of the earlier tracks (arrays t, o, h, l, c, sp, ok, comm, frame with tick_volume). Real data without a tick-volume column that is aligned bar for bar is an error
    (A3: no silent zeros; the engine hands the export's tick volume to the indicators bar for bar, PLAN 11.8)."""
    f = u.frame
    if f is None or "tick_volume" not in f.columns or len(f) != len(u.t) or not (f["time"].to_numpy(np.int64) == np.asarray(u.t, np.int64)).all():
        raise VolumeMissing("%s %s: the prepared bars have no tick-volume column aligned with the bars" % (u.symbol, u.tf))
    v = f["tick_volume"].to_numpy(np.float64)
    slip = None
    if with_slip:
        st, _ = C.cost_tables()
        slip = st.stress_slip_price(u.symbol, u.t)
    from research.p3_videoset import data as DT
    track = dl.track_of(DT.universe_row(u.symbol)["file_name"])
    sp_c, ok_c, slip_c = close_costs(u.symbol, u.tf, u.t, with_slip)
    return ChartData(symbol=u.symbol, tf=u.tf, t=np.asarray(u.t, np.int64), o=np.asarray(u.o, np.float64), h=np.asarray(u.h, np.float64), l=np.asarray(u.l, np.float64),
                     c=np.asarray(u.c, np.float64), sp=np.asarray(u.sp, np.float64), ok=np.asarray(u.ok, bool), comm=float(u.comm), v=v, track=track, slip=slip, sp_c=sp_c, ok_c=ok_c, slip_c=slip_c,
                     key=key or "%s|%s|discovery" % (u.symbol, u.tf))


def prepare(symbol: str, tf: str, period: str = "discovery", addendum_id: str = None, marker_dir=None) -> ChartData:
    """Bars of one instrument and bar size through the earlier tracks' preparation. period "discovery": as in the earlier tracks. period "exact": every bar before the sealed period, needs the
    gate's open marker of ``addendum_id`` (the loader refuses otherwise). ``marker_dir``: tests only."""
    from research.p3_videoset import data as DT
    if period == "discovery":
        return chart_from_prepared(DT.prep(symbol, tf))
    if period == dl.EXACT_PERIOD:
        if not addendum_id:
            raise PeriodNotAvailable("period 'exact' needs the addendum id")
        lock = {"candidate_id": addendum_id, "marker_dir": marker_dir}
        return chart_from_prepared(DT.prep(symbol, tf, period, lock), key="%s|%s|exact|%s" % (symbol, tf, addendum_id))
    raise PeriodNotAvailable("period %r is not available to this track (discovery or exact)" % (period,))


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
