# -*- coding: utf-8 -*-
"""Recompute ONE unit's trades from the frozen list (G2). A run keeps the per-trade file of the classified units only; every other unit is reproducible from the frozen list, the code and the data.

    python -m research.p3_exact.rerun_unit --units LIST.json --sha256 HEX --unit-id ID [--period discovery|exact] [--addendum-id ID] [--out FILE.csv]

* The list's SHA-256 must equal --sha256 (else nothing is read); the unit id must be in the list.
* Period ``discovery`` (the default): the discovery bars, any time. Period ``exact``: zones 1 to 3, only while the gate's marker ``exact_open_<id>.json`` for --addendum-id is OPEN and belongs to this list
  (the same check as the runner's; it records nothing and spends nothing). The marker is open only inside a run, so the period ``exact`` is of use only there. No option names a marker folder.
* The rows have the columns of the run's per-trade file (tables/trades_*.csv.gz): times of signal, entry and exit, side, fill, exit price, stop distance, R before and after commission, exit reason, zone.
  Written to --out as CSV, or printed as a count line when --out is not given. Nothing is registered, no run ID is made.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MT5 = HERE.parents[1]
if str(MT5) not in sys.path:
    sys.path.insert(0, str(MT5))

from research.common import dataloader as dl  # noqa: E402
from tester import gate as G  # noqa: E402

from . import data as DATA  # noqa: E402
from . import engine as E  # noqa: E402
from . import run_level as RL  # noqa: E402
from . import units as U  # noqa: E402


def rerun(list_path, sha256: str, unit_id: str, *, period: str = "discovery", addendum_id: str = None, gate_state_dir=None, loader=None):
    """Returns (unit, UnitRun, chart, trade DataFrame)."""
    units, header, list_sha = U.load_unit_list(list_path, sha256)
    by = {u.unit_id: u for u in units}
    if unit_id not in by:
        raise KeyError("unit id %r is not in the list %s" % (unit_id, list_sha[:16]))
    unit = by[unit_id]
    if period == dl.EXACT_PERIOD:
        if not addendum_id:
            raise RL.ExactRefused("period 'exact' needs --addendum-id")
        try:
            om = G.exact_open_marker(gate_state_dir, addendum_id)
        except G.GateRefusal as e:
            raise RL.ExactRefused("%s (the exact period is open only inside a run)" % e)
        if om["list_sha256"] != list_sha:
            raise RL.ExactRefused("the unit list's SHA-256 is not the one of the exact marker for %s" % addendum_id)
        marker_dir = G.State(gate_state_dir).markers
        load = loader or (lambda sym, tf, per: DATA.prepare(sym, tf, per, addendum_id, marker_dir) if per == dl.EXACT_PERIOD else DATA.prepare(sym, tf, per))
    elif addendum_id:
        raise RL.ExactRefused("--addendum-id belongs to period 'exact'")
    else:
        load = loader or DATA.prepare
    chart = load(unit.instrument, unit.tf, period)
    htf = load(unit.instrument, unit.htf, period) if unit.htf else None
    run = E.run_unit(unit, chart, htf)
    return unit, run, chart, RL._trade_frame(unit, run, chart)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--units", required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--unit-id", required=True)
    ap.add_argument("--period", default="discovery", choices=["discovery", "exact"])
    ap.add_argument("--addendum-id", default=None)
    ap.add_argument("--out", default=None, help="CSV file for the trades (default: only a count line is printed)")
    a = ap.parse_args(argv)
    unit, run, chart, df = rerun(a.units, a.sha256, a.unit_id, period=a.period, addendum_id=a.addendum_id)
    if a.out:
        Path(a.out).write_text(df.to_csv(index=False, lineterminator="\n", float_format="%.9g"), encoding="utf-8")
    print("RERUN %s period=%s trades=%d warmup_end=%d%s" % (unit.unit_id, a.period, len(run.trades["r"]), run.warmup_end, " -> %s" % a.out if a.out else ""))
    return df


if __name__ == "__main__":
    main()
